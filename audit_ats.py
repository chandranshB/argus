"""Inventory registered crawler request sites and optionally sample public JSON boards."""
import ast
import inspect
import json
import sys
from pathlib import Path
from unittest.mock import patch

import requests

import scraper

SINGLE = "greenhouse lever ashby recruitee workable pinpoint breezy gem hibob dvinci softgarden ninehire".split()


def inventory():
    config = json.loads(Path("companies.json").read_text(encoding="utf8"))
    print("| ATS | Boards | Request sites (static) | Strategy |")
    print("|---|---:|---|---|")
    for key, fn in scraper.ATS.items():
        tree = ast.parse(inspect.getsource(fn))
        calls = [ast.unparse(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)]
        sites = [c for c in calls if c in {"get", "collection_get", "S.get", "S.post", "stealth_get", "stealth_post", "browser_get", "browser_sniff", "hydrate_details", "pmap", "pcsx", "_applicantpro_like"}]
        strategy = "Keep traversal"
        if key in scraper.VALIDATED_ATS:
            strategy = "Revalidate via ETag only for complete collections"
        elif key == "join":
            strategy = "Read public listing pages and verify unique count"
        elif key in scraper.CAPPED:
            strategy = "Capped source, absence inconclusive"
        elif key in {"zoho", "jobscore", "bamboohr"}:
            strategy = "Validate feed structure before accepting zero jobs"
        elif key == "dover":
            strategy = "Check detail freshness separately"
        elif key in SINGLE:
            strategy = "Full JSON read"
        elif "pmap" in sites:
            strategy = "Keep parallel page or detail reads"
        elif any(isinstance(n, ast.While) or (isinstance(n, ast.For) and ast.unparse(n.iter).startswith("range(")) for n in ast.walk(tree)):
            strategy = "Keep loop, verify termination and completeness"
        print(f"| {key} | {len(config.get(key, []))} | {', '.join(sites) or 'Inspect helper'} | {strategy} |")


def sample():
    config = json.loads(Path("companies.json").read_text(encoding="utf8"))
    for key in SINGLE:
        boards = config.get(key, {})
        slug = next((b for b in boards if (scraper.DIR / f"{key}_{b}.jsonl").exists()), None)
        if not slug:
            print(key, "no sample")
            continue
        with patch.object(scraper, "get") as mock:
            mock.side_effect = StopIteration
            try:
                scraper.ATS[key](slug, "")
            except StopIteration:
                pass
            args, kwargs = mock.call_args
        try:
            with requests.Session() as session:
                first = session.get(*args, **kwargs, timeout=12)
                first.raise_for_status()
                first.json()
                tag = first.headers.get("ETag")
                size = len(first.content)
                if not tag:
                    print(key, slug, size, "no ETag", flush=True)
                    continue
                kwargs.setdefault("headers", {})["If-None-Match"] = tag
                check = session.get(*args, **kwargs, timeout=12)
                print(key, slug, size, check.status_code, len(check.content), flush=True)
        except (requests.RequestException, ValueError) as exc:
            print(key, slug, str(exc)[:110], flush=True)


if __name__ == "__main__":
    sample() if "--sample" in sys.argv else inventory()


