"""Resilient HTTP client and request session manager with exponential backoff."""
import datetime as dt
import html
import itertools
import os
import re
import socket
import threading
import time
from typing import Any, Callable, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from argus.config import TIMEOUT


class Client(requests.Session):
    """Session subclass handling transient socket drops and chunked read interruptions."""
    waits = (1, 3)  # seconds before 2nd and 3rd retry

    def request(self, *a, **kw):
        url = str(a[1] if len(a) > 1 else kw.get("url") or "")
        is_workday = "myworkdayjobs.com" in url
        for attempt in range(3):
            w = self.waits[attempt] if attempt < len(self.waits) else None
            try:
                r = super().request(*a, **kw)
                if getattr(r, "status_code", None) == 429 and attempt < 2:
                    if not is_workday:
                        rot = rotate_ip()
                        if rot:
                            kw["proxies"] = {"http": rot, "https": rot}
                    ra = r.headers.get("Retry-After")
                    wait_s = min(6, int(ra)) if ra and ra.isdigit() else 2 * (attempt + 1)
                    time.sleep(wait_s)
                    continue
                return r
            except (requests.exceptions.ChunkedEncodingError,
                    requests.exceptions.ConnectionError,
                    requests.exceptions.ReadTimeout) as exc:
                msg = str(exc)
                if "NameResolutionError" in msg or "Failed to resolve" in msg or w is None:
                    raise
                time.sleep(w)


# Global default scraper session singleton
S = Client()
S.headers["User-Agent"] = "argus-job-scraper"
S.headers["Accept-Encoding"] = "gzip, deflate"
S.mount(
    "https://",
    HTTPAdapter(
        pool_maxsize=128,
        max_retries=Retry(
            total=2,
            backoff_factor=1,
            status_forcelist=[500, 502, 503, 504],
            allowed_methods=None  # Retry POST requests as well (e.g., read-only Workday queries)
        ),
    ),
)


def body(call: Callable[[], requests.Response], tries: int = 3) -> Any:
    """Execute request callback and parse JSON body, retrying decode errors, 429s and 5xxs."""
    for i in range(tries):
        try:
            r = call()
            r.raise_for_status()
            return r.json()
        except (ValueError, requests.exceptions.RequestException) as e:
            if isinstance(e, requests.exceptions.HTTPError) and e.response is not None and 400 <= e.response.status_code < 500 and e.response.status_code != 429:
                raise
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def get(url: str, **kw) -> Any:
    """Convenience helper to fetch and parse JSON using the global session."""
    return body(lambda: S.get(url, timeout=TIMEOUT, **kw))


_STEALTH_SESSION = None
_PROXY_LOCK = threading.Lock()
_PROXY_CYCLE = None
_LAST_NEWNYM = 0.0


def _proxy_list() -> list[str]:
    raw = os.environ.get("ARGUS_PROXIES") or os.environ.get("ARGUS_PROXY") or os.environ.get("HTTPS_PROXY") or ""
    return [p.strip() for p in raw.split(",") if p.strip()]


def rotate_ip() -> Optional[str]:
    """Rotate proxy from ARGUS_PROXIES or request a new Tor circuit (SIGNAL NEWNYM) on TOR_CONTROL_PORT."""
    global _PROXY_CYCLE, _LAST_NEWNYM
    with _PROXY_LOCK:
        ctrl_port = os.environ.get("TOR_CONTROL_PORT")
        if ctrl_port and time.time() - _LAST_NEWNYM >= 5.0:
            try:
                host = os.environ.get("TOR_CONTROL_HOST", "127.0.0.1")
                pwd = os.environ.get("TOR_CONTROL_PASSWORD", "")
                with socket.create_connection((host, int(ctrl_port)), timeout=5) as sock:
                    sock.sendall(f'AUTHENTICATE "{pwd}"\r\nSIGNAL NEWNYM\r\nQUIT\r\n'.encode())
                _LAST_NEWNYM = time.time()
            except OSError:
                pass
        proxies = _proxy_list()
        if not proxies:
            return os.environ.get("TOR_PROXY") or None
        if _PROXY_CYCLE is None:
            _PROXY_CYCLE = itertools.cycle(proxies)
        return next(_PROXY_CYCLE)


def stealth_session():
    """Return a TLS-impersonating session (curl_cffi if installed, else requests.Session) with optional proxy."""
    global _STEALTH_SESSION
    if _STEALTH_SESSION is not None:
        return _STEALTH_SESSION
    proxies_list = _proxy_list()
    proxy = proxies_list[0] if proxies_list else (os.environ.get("HTTP_PROXY") or None)
    proxies = {"http": proxy, "https": proxy} if proxy else None
    try:
        from curl_cffi import requests as cf_requests  # type: ignore
        sess = cf_requests.Session(impersonate="chrome")
        if proxies:
            sess.proxies.update(proxies)
        _STEALTH_SESSION = sess
        return _STEALTH_SESSION
    except ImportError:
        if proxies:
            S.proxies.update(proxies)
        _STEALTH_SESSION = S
        return S


def _stealth_req(method: str, url: str, **kw):
    kw.setdefault("timeout", TIMEOUT)
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"}
    if "headers" in kw and isinstance(kw["headers"], dict):
        headers.update(kw["headers"])
    kw["headers"] = headers
    sess = stealth_session()
    resp = sess.request(method, url, **kw)
    if getattr(resp, "status_code", 200) in (403, 429):
        rot = rotate_ip()
        if rot:
            kw["proxies"] = {"http": rot, "https": rot}
            resp = sess.request(method, url, **kw)
    return resp


def stealth_get(url: str, **kw):
    """GET request using TLS-impersonating session with automatic Tor/proxy rotation on 403/429."""
    return _stealth_req("GET", url, **kw)


def stealth_post(url: str, **kw):
    """POST request using TLS-impersonating session with automatic Tor/proxy rotation on 403/429."""
    return _stealth_req("POST", url, **kw)


def browser_get(url: str, wait_ms: int = 2500) -> str:
    """Render a JS-heavy page in headless Chromium (via Playwright) and return final HTML."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError as exc:
        raise RuntimeError("playwright is not installed; run `pip install playwright && playwright install chromium`") from exc
    proxy = os.environ.get("ARGUS_PROXY") or os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
    launch_kw: dict[str, Any] = {"headless": True}
    if proxy:
        launch_kw["proxy"] = {"server": proxy}
    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kw)
        try:
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(wait_ms)
            return page.content()
        finally:
            browser.close()


def browser_sniff(url: str, match_substring: str, wait_ms: int = 4000) -> list[Any]:
    """Open `url` in headless Chromium and capture JSON XHR/Fetch payloads matching `match_substring`."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError as exc:
        raise RuntimeError("playwright is not installed; run `pip install playwright && playwright install chromium`") from exc
    proxy = os.environ.get("ARGUS_PROXY") or os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
    launch_kw: dict[str, Any] = {"headless": True}
    if proxy:
        launch_kw["proxy"] = {"server": proxy}
    captured: list[Any] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kw)
        try:
            page = browser.new_page()

            def _on_response(resp):
                try:
                    if match_substring in resp.url and resp.status == 200:
                        ct = (resp.headers or {}).get("content-type", "")
                        if "json" in ct or "javascript" in ct or match_substring in resp.url:
                            captured.append(resp.json())
                except Exception:
                    pass

            page.on("response", _on_response)
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(wait_ms)
            return captured
        finally:
            browser.close()


def text(h: Optional[str]) -> str:
    """Convert HTML (possibly entity-escaped) into clean, unescaped plain text."""
    return html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(h or "")))


def day(v: Any) -> Optional[str]:
    """Parse epoch milliseconds, epoch seconds, or ISO date strings into YYYY-MM-DD."""
    if not v:
        return None
    if isinstance(v, (int, float)) or str(v).isdigit():
        v = float(v)
        v = v / 1000 if v > 1e11 else v
        return dt.datetime.fromtimestamp(v, dt.timezone.utc).date().isoformat()
    return str(v)[:10]
