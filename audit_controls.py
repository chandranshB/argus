"""Run paired full-board controls for the five providers with local network failures."""
import argparse
import json
import sys
import time
from pathlib import Path

import requests

import scraper
from benchmark_ats import INTERVAL, crawl, delta, save_comparison, write

BOARDS = {
    "icims": [("careers-camris.icims.com", "CAMRIS International"),
              ("careers-peraton.icims.com", "Peraton"),
              ("careers-communitybankna.icims.com", "Community Bank")],
    "jibe": [("www.pepsicojobs.com", "PepsiCo"), ("careers.costco.com", "Costco"),
             ("careers.fedex.com", "FedEx")],
    "darwinbox": [("lighthouse.darwinbox.com", "Lighthouse"), ("emcure", "Emcure Pharmaceuticals"),
                  ("kevahrms", "S H Kelkar")],
    "pandape": [("infojobs", "InfoJobs"), ("gruporocvel", "Grupo Rocvel"),
                ("redeplusdesupermercados", "Rede Plus")],
    "wantedly": [("wantedly", "Wantedly"), ("mercari", "Mercari"), ("freee", "freee")],
}


def check(key, slug, name, baseline=None):
    if baseline is not None and time.time() - baseline["start"] < INTERVAL:
        raise ValueError("Hosted baseline is less than six hours old")
    first = crawl(key, slug, name, prior=baseline)
    if not first["jobs"] and baseline is None:
        return {"status": "empty"}
    time.sleep(2)
    scraper.S.cookies.clear()
    control = crawl(key, slug, name)
    diff = delta(first["jobs"], control["jobs"])
    if baseline is not None:
        save_comparison(key, baseline, first, control, Path("scratch/controls"))
    elif not any(diff.values()):
        first.update(slug=slug, name=name, hosted=True)
        write(Path(f"scratch/controls/{key}.baseline.json"), first)
    return {"status": "equal" if not any(diff.values()) else "different",
            "counts": [len(x["jobs"]) for x in (first, control)],
            "body_bytes": [x["size"] for x in (first, control)],
            "calls": [x["requests"] for x in (first, control)],
            "changes": {k: len(v) for k, v in diff.items()},
            "example": first["jobs"][0]["url"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("key", choices=BOARDS)
    args = parser.parse_args()
    scraper.TIMEOUT = (7, 20)
    results = {}
    path = Path(f"scratch/controls/{args.key}.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    prior = Path(f"scratch/prior/{args.key}.baseline.json")
    baseline = json.loads(prior.read_text(encoding="utf8")) if prior.exists() else None
    for slug, name in BOARDS[args.key]:
        if baseline is not None and baseline["slug"] != slug:
            continue
        scraper.S.cookies.clear()
        try:
            result = check(args.key, slug, name, baseline)
        except requests.HTTPError as e:
            result = {"status": f"HTTP {e.response.status_code}"}
        except Exception as e:
            result = {"status": type(e).__name__, "detail": str(e)[:180]}
        results[slug] = result
        write(path, results)
        print(json.dumps([args.key, slug, result], ensure_ascii=True), flush=True)
        if result["status"] == "equal":
            return
        if result["status"] == "HTTP 429":
            break
    sys.exit(1)


if __name__ == "__main__":
    main()
