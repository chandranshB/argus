"""Run paired full-board controls for the five providers with local network failures."""
import argparse
import json
import sys
import time
from pathlib import Path

import requests

import scraper
from benchmark_ats import crawl, delta, write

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


def check(key, slug, name):
    first = crawl(key, slug, name)
    if not first["jobs"]:
        return {"status": "empty"}
    time.sleep(2)
    scraper.S.cookies.clear()
    control = crawl(key, slug, name)
    diff = delta(first["jobs"], control["jobs"])
    return {"status": "equal" if not any(diff.values()) else "different",
            "counts": [len(x["jobs"]) for x in (first, control)],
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
    for slug, name in BOARDS[args.key]:
        if args.key in {"wantedly", "pandape"}:
            url = (f"https://www.wantedly.com/companies/{slug}/projects" if args.key == "wantedly"
                   else f"https://{slug}.pandape.infojobs.com.br/Vacancies")
            try:
                from bs4 import BeautifulSoup

                page = requests.get(url, timeout=15)
                soup = BeautifulSoup(page.content, "html.parser")
                links = [a["href"] for a in soup.select("a[href]") if "/detail/" in a["href"].lower() or "/projects/" in a["href"]]
                print(json.dumps([slug, page.status_code, len(links), links[:2], soup.get_text(" ", strip=True)[:240]]), flush=True)
            except requests.RequestException as e:
                print(type(e).__name__, flush=True)
        scraper.S.cookies.clear()
        try:
            result = check(args.key, slug, name)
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
