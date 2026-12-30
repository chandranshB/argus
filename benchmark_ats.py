"""Read-only paired six-hour ATS audit. Run baseline, then compare after six hours."""
import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import requests

import scraper

ROOT = Path("scratch/ats-six-hour")
INTERVAL = 21600


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
    tmp.replace(path)


def delta(before, after):
    a = {j["id"]: j for j in before}
    b = {j["id"]: j for j in after}
    if len(a) != len(before) or len(b) != len(after):
        raise ValueError("duplicate IDs")
    return dict(new=sorted(b.keys() - a.keys(), key=str),
                removed=sorted(a.keys() - b.keys(), key=str),
                updated=sorted((k for k in a.keys() & b.keys() if a[k] != b[k]), key=str))


def crawl(key, slug, name, prior=None):
    observations = []
    original = requests.Session.request
    started = time.time()

    def meter(session, *args, **kwargs):
        try:
            r = original(session, *args, **kwargs)
            observations.append((r.status_code, len(r.content), bool(r.headers.get("ETag"))))
            return r
        except Exception:
            observations.append((0, 0, False))
            raise

    final_codes = []
    client_request = scraper.Client.request

    def track_final(session, *args, **kwargs):
        response = client_request(session, *args, **kwargs)
        final_codes.append(response.status_code)
        return response

    state = {"provider": key}

    def fetch():
        return scraper.ATS[key](slug, name)

    task = fetch
    if key in scraper.VALIDATED_ATS:
        task = scraper.validated_task(fetch, (prior or {}).get("state", {}), (prior or {}).get("jobs", []), state, force=prior is None)
    with patch.object(scraper.Client, "request", track_final), patch.object(requests.Session, "request", meter), patch.object(scraper, "stealth_get", scraper.S.get), patch.object(scraper, "stealth_post", scraper.S.post), patch.object(scraper, "browser_get", side_effect=RuntimeError("browser unavailable")), patch.object(scraper, "browser_sniff", side_effect=RuntimeError("browser unavailable")):
        jobs = task()
    # Workday verifies the unique count and raises on every failed final page.
    # Count intermediate 429s in the cost even when the client subsequently recovered.
    recovered = key == "workday" and final_codes and all(code == 200 for code in final_codes)
    if not observations or any(code == 0 or (code >= 400 and not (code == 429 and recovered))
                               for code, _, _ in observations):
        raise ValueError(f"unverified requests {sorted(set(r[0] for r in observations))}")
    delta([], jobs)
    return dict(start=started, seconds=round(time.time()-started, 2), jobs=jobs, state=state,
                throttles=sum(r[0] == 429 for r in observations), requests=len(observations), size=sum(r[1] for r in observations),
                tags=sum(r[2] for r in observations))


def worker(key, phase, slug, name):
    path = ROOT / f"{key}.baseline.json"
    if phase == "baseline":
        result = crawl(key, slug, name)
        result.update(slug=slug, name=name)
        write(path, result)
        return
    base = json.loads(path.read_text(encoding="utf8"))
    if time.time() - base["start"] < INTERVAL:
        raise ValueError("too early")
    args = key, base["slug"], base["name"]
    candidate = crawl(*args, prior=base)
    scraper.S.cookies.clear()
    full = crawl(*args)
    save_comparison(key, base, candidate, full, ROOT)


def save_comparison(key, base, candidate, full, directory):
    if candidate["start"] - base["start"] < INTERVAL:
        raise ValueError("too early")
    diff = delta(candidate["jobs"], full["jobs"])
    changes = delta(base["jobs"], full["jobs"])
    status = "different" if any(diff.values()) else "equal"
    if not full["jobs"] and not candidate["jobs"]:
        status = "empty-inconclusive"
    verdict = scraper.verdict(candidate["jobs"], None, len(base["jobs"]), 0)
    if verdict:
        status = "quarantined"
    write(directory / f"{key}.compare.json", dict(status=status, verdict=verdict, interval=candidate["start"]-base["start"],
          differences=diff, changes=changes, candidate=candidate, full=full,
          bytes_saved=full["size"]-candidate["size"], requests_saved=full["requests"]-candidate["requests"]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["baseline", "compare"])
    parser.add_argument("--worker", nargs=3)
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--alternate", type=int, default=0)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    if args.worker:
        key, slug, name = args.worker
        worker(key, args.phase, slug, name)
        return
    config = json.loads(Path("companies.json").read_text(encoding="utf8"))
    for key, entry in json.loads(Path("audit_boards.json").read_text(encoding="utf8")).items():
        config[key] = {entry[0]: entry[1]}
    files = {p.name: p.stat().st_size for p in scraper.DIR.glob("*.jsonl")}

    def run(key):
        boards = config.get(key, {})
        dest = ROOT / f"{key}.{args.phase}.json"
        if not boards or (dest.exists() and not args.refresh):
            return
        if args.phase == "compare":
            path = ROOT / f"{key}.baseline.json"
            if not path.exists():
                return
            baseline = json.loads(path.read_text(encoding="utf8"))
            if baseline.get("hosted"):
                print(key, "use the ATS network controls workflow for this hosted baseline", flush=True)
                return
            if (ROOT / f"{key}.baseline.error").exists() and baseline["slug"] not in boards:
                print(key, "outdated sample", flush=True)
                return
            due = baseline["start"] + INTERVAL
            if due > time.time():
                print(key, "due in", round(due-time.time()), flush=True)
                return

        def rank(slug):
            size = files.get(f"{key}_{slug}".replace("/", "_").replace(":", "_") + ".jsonl", 0)
            target = 3000 if key == "workday" else 12000
            return (not size, abs(size-target), str(slug))

        slug = sorted(boards, key=rank)[args.alternate % len(boards)]
        name = boards.get(slug, "") if isinstance(boards, dict) else ""
        cmd = [sys.executable, __file__, args.phase, "--worker", key, slug, name or ""]
        error = ROOT / f"{key}.{args.phase}.error"
        print("Starting", key, flush=True)
        try:
            p = subprocess.run(cmd, capture_output=True, timeout=900 if key in {"bytedance", "jibe", "amazon", "apple", "microsoft", "tiktok"} else 450)
            if p.returncode:
                raise ValueError(p.stderr.decode(errors="replace").splitlines()[-1][:220])
            error.unlink(missing_ok=True)
            print(key, "finished", flush=True)
        except (ValueError, subprocess.TimeoutExpired) as exc:
            error.write_text(str(exc), encoding="utf8")
            print(key, str(exc)[:100], flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, args.only or scraper.ATS))


if __name__ == "__main__":
    main()
