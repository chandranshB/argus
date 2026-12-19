"""Resilient HTTP client and request session manager with exponential backoff."""
import datetime as dt
import html
import itertools
import os
import re
import socket
import threading
import time
from email.utils import parsedate_to_datetime
from typing import Any, Callable, Optional
from urllib.parse import urlsplit

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from argus.config import TIMEOUT


class Client(requests.Session):
    """Session subclass handling transient socket drops and chunked read interruptions."""
    waits = (1, 3)  # seconds before 2nd and 3rd retry
    max_inline_cooldown = 60

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._cooldown_lock = threading.Lock()
        self._host_cooldowns: dict[str, float] = {}

    @staticmethod
    def _retry_after(value: Optional[str], fallback: float) -> float:
        if not value:
            return fallback
        try:
            return max(0.0, float(value))
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(value)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=dt.timezone.utc)
                return max(0.0, (retry_at - dt.datetime.now(dt.timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                return fallback

    @staticmethod
    def _cooldown_response(url: str, remaining: float) -> requests.Response:
        response = requests.Response()
        response.status_code = 429
        response.reason = "Too Many Requests"
        response.url = url
        response.headers["Retry-After"] = str(max(1, int(remaining) + 1))
        response._content = b""
        response._content_consumed = True
        return response

    def _wait_for_host(self, host: str, url: str) -> Optional[requests.Response]:
        while host:
            with self._cooldown_lock:
                remaining = self._host_cooldowns.get(host, 0.0) - time.time()
            if remaining <= 0:
                return None
            if remaining > self.max_inline_cooldown:
                return self._cooldown_response(url, remaining)
            time.sleep(remaining)
        return None

    def request(self, *a, **kw):
        url = str(a[1] if len(a) > 1 else kw.get("url") or "")
        host = urlsplit(url).netloc.lower()
        for attempt in range(3):
            w = self.waits[attempt] if attempt < len(self.waits) else None
            try:
                cooldown_response = self._wait_for_host(host, url)
                if cooldown_response is not None:
                    return cooldown_response
                r = super().request(*a, **kw)
                if getattr(r, "status_code", None) == 429:
                    wait_s = self._retry_after(r.headers.get("Retry-After"), 2 * (attempt + 1))
                    with self._cooldown_lock:
                        self._host_cooldowns[host] = max(
                            self._host_cooldowns.get(host, 0.0), time.time() + wait_s
                        )
                    if attempt < 2:
                        if wait_s > self.max_inline_cooldown:
                            return r
                        r.close()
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
    """Execute request callback and parse JSON body, retrying decode errors and transient failures."""
    for i in range(tries):
        try:
            r = call()
            r.raise_for_status()
            return r.json()
        except (ValueError, requests.exceptions.RequestException) as e:
            if isinstance(e, requests.exceptions.HTTPError) and e.response is not None and 400 <= e.response.status_code < 500 and e.response.status_code != 429:
                raise
            if isinstance(e, requests.exceptions.HTTPError) and e.response is not None and e.response.status_code == 429:
                e.response.close()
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
