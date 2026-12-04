"""Board slug harvester and ATS discovery CLI for Argus.

Probes candidate company slugs (derived from existing companies.json entries)
against newly added ATS endpoints and merges verified live boards into companies.json.
"""
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

from argus.client import S
from argus.config import COMPANIES

PROBES: Dict[str, Callable[[str], Optional[str]]] = {
    "dover": lambda s: f"https://app.dover.com/api/v1/careers-page-slug/{s}",
    "hibob": lambda s: f"https://{s}.careers.hibob.com/api/job-ad",
    "homerun": lambda s: f"https://feed.homerun.co/{s}",
    "softgarden": lambda s: f"https://{s}.career.softgarden.de/jobs.feed.json",
    "traffit": lambda s: f"https://{s}.traffit.com/public/an/list/?limit=1",
    "gupy": lambda s: f"https://{s}.gupy.io/",
    "varbi": lambda s: f"https://{s}.varbi.com/en/what:jobs/",
    "jobylon": lambda s: f"https://emp.jobylon.com/feeds/{s}/",
}


def candidate_slugs(registry: Dict[str, Dict[str, str]], limit: int = 200) -> List[Tuple[str, str]]:
    """Extract unique normalized (slug, display_name) pairs from existing companies.json."""
    seen, out = set(), []
    for boards in registry.values():
        for slug, name in boards.items():
            clean = re.sub(r"[^a-z0-9-]", "", slug.lower().split("/")[0].split(".")[0])
            if len(clean) < 3 or clean in seen:
                continue
            seen.add(clean)
            out.append((clean, name or clean))
            if len(out) >= limit:
                return out
    return out


def probe_board(ats: str, slug: str) -> bool:
    """Return True if the ATS endpoint responds with HTTP 200 for `slug`."""
    builder = PROBES.get(ats)
    if not builder:
        return False
    url = builder(slug)
    headers = {"Referer": f"https://{slug}.careers.hibob.com/jobs"} if ats == "hibob" else {}
    try:
        r = S.get(url, headers=headers, timeout=8, allow_redirects=True)
        if r.status_code != 200:
            return False
        if ats == "homerun" and b"<feed" not in r.content[:256]:
            return False
        if ats == "gupy" and "__NEXT_DATA__" not in r.text:
            return False
        return True
    except Exception:
        return False


def discover_boards(
    platforms: Iterable[str],
    limit: int = 100,
    workers: int = 16,
    companies_path: Path = COMPANIES,
    dry_run: bool = False,
) -> Dict[str, Dict[str, str]]:
    """Probe candidate slugs across `platforms` and optionally update `companies_path`."""
    registry = json.loads(companies_path.read_text(encoding="utf-8"))
    candidates = candidate_slugs(registry, limit=limit)
    found: Dict[str, Dict[str, str]] = {}
    tasks = [
        (ats, slug, name)
        for ats in platforms
        if ats in PROBES
        for slug, name in candidates
        if slug not in registry.get(ats, {})
    ]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(probe_board, ats, slug): (ats, slug, name) for ats, slug, name in tasks}
        for fut in as_completed(futs):
            ats, slug, name = futs[fut]
            if fut.result():
                found.setdefault(ats, {})[slug] = name
    if found and not dry_run:
        for ats, boards in found.items():
            registry.setdefault(ats, {}).update(boards)
        companies_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description="Discover live ATS boards and merge into companies.json")
    parser.add_argument("--ats", default=",".join(PROBES), help="Comma-separated ATS platforms to probe")
    parser.add_argument("--limit", type=int, default=100, help="Max candidate slugs to probe per ATS")
    parser.add_argument("--workers", type=int, default=16, help="Concurrent probe workers")
    parser.add_argument("--dry-run", action="store_true", help="Report discoveries without modifying companies.json")
    args = parser.parse_args()
    platforms = [p.strip() for p in args.ats.split(",") if p.strip()]
    found = discover_boards(platforms, limit=args.limit, workers=args.workers, dry_run=args.dry_run)
    total = sum(len(v) for v in found.values())
    print(f"Discovered {total} live boards across {len(found)} platforms.")
    for ats, boards in sorted(found.items()):
        print(f"  {ats}: {len(boards)} boards")


if __name__ == "__main__":
    main()
