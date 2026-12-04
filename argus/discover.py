"""Board slug harvester and ATS discovery CLI for Argus.

Probes candidate company slugs (derived from existing companies.json entries)
against newly added ATS endpoints and merges verified live boards into companies.json.
"""
import argparse
import gzip
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple

from argus.client import S
from argus.config import COMPANIES

CC_CDN = "https://data.commoncrawl.org"
CC_COLLINFO = "https://index.commoncrawl.org/collinfo.json"

CC_ATS: Dict[str, Tuple[str, re.Pattern, Set[str]]] = {
    "greenhouse": ("io,greenhouse,boards)", re.compile(r"boards\.greenhouse\.io/([a-zA-Z0-9][\w.-]{1,48})", re.I), {"embed", "jobs", "api", "v1", "assets", "static"}),
    "lever": ("co,lever,jobs)", re.compile(r"jobs\.lever\.co/([a-zA-Z0-9][\w.-]{1,48})", re.I), {"js", "api", "embed", "assets", "robots.txt", "sitemap.xml", "favicon.ico"}),
    "ashby": ("com,ashbyhq,jobs)", re.compile(r"jobs\.ashbyhq\.com/([a-zA-Z0-9][\w.-]{1,48})", re.I), {"api", "embed", "assets", "static", "common"}),
    "rippling": ("com,rippling,ats)", re.compile(r"ats\.rippling\.com/(?:[a-z]{2}-[A-Z]{2}/)?([a-zA-Z0-9][\w.-]{1,48})", re.I), {"api", "embed", "assets", "static", "_next"}),
    "smartrecruiters": ("com,smartrecruiters,jobs)", re.compile(r"jobs\.smartrecruiters\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?([a-zA-Z0-9][\w.-]{1,48})", re.I), {"api", "oneclick-ui", "sr-jobs", "assets", "static", "ui", "job", "jobs"}),
    "gem": ("com,gem,jobs)", re.compile(r"jobs\.gem\.com/([a-zA-Z0-9][\w.-]{1,48})", re.I), {"api", "embed", "assets", "static", "_next"}),
    "dover": ("com,dover,app)/apply/", re.compile(r"app\.dover\.com/(?:apply|jobs)/([a-zA-Z0-9][\w-]{1,48})", re.I), {"api", "assets", "static"}),
    "gupy": ("io,gupy,", re.compile(r"//([a-z0-9][\w-]{1,48})\.gupy\.io", re.I), {"www", "api", "portal", "assets"}),
}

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


def parse_cdx_slugs(cdx_lines: Iterable[str], ats: str) -> Set[str]:
    """Extract candidate ATS slugs from Common Crawl CDX lines."""
    spec = CC_ATS.get(ats)
    if not spec:
        return set()
    _, pat, skip = spec
    found: Set[str] = set()
    for line in cdx_lines:
        m = pat.search(line)
        if not m:
            continue
        slug = m.group(1).strip("/")
        if slug.lower() not in skip:
            found.add(slug)
    return found


def harvest_common_crawl(
    platforms: Iterable[str],
    crawls: int = 1,
    companies_path: Path = COMPANIES,
    dry_run: bool = False,
) -> Dict[str, int]:
    """Harvest ATS slugs from Common Crawl CDX cluster.idx ranges on CloudFront."""
    info = S.get(CC_COLLINFO, timeout=30).json()
    crawl_ids = sorted((c["id"] for c in info if str(c.get("id", "")).startswith("CC-MAIN-")), reverse=True)[:crawls]
    registry = json.loads(companies_path.read_text(encoding="utf-8"))
    added: Dict[str, int] = {}
    for cid in crawl_ids:
        idx_text = S.get(f"{CC_CDN}/cc-index/collections/{cid}/indexes/cluster.idx", timeout=120).text
        lines = idx_text.splitlines()
        for ats in platforms:
            if ats not in CC_ATS:
                continue
            prefix = CC_ATS[ats][0]
            board_map = registry.setdefault(ats, {})
            existing = {k.lower() for k in board_map}
            for line in lines:
                if not line.startswith(prefix):
                    continue
                parts = line.split("\t")
                if len(parts) < 4:
                    continue
                cdx_file, off, length = parts[1], int(parts[2]), int(parts[3])
                r = S.get(f"{CC_CDN}/cc-index/collections/{cid}/indexes/{cdx_file}",
                          headers={"Range": f"bytes={off}-{off + length - 1}"}, timeout=60)
                if r.status_code not in (200, 206):
                    continue
                cdx_lines = gzip.decompress(r.content).decode("utf-8", errors="ignore").splitlines()
                for slug in parse_cdx_slugs(cdx_lines, ats):
                    if slug.lower() not in existing:
                        existing.add(slug.lower())
                        board_map[slug] = slug.replace("-", " ").title()
                        added[ats] = added.get(ats, 0) + 1
    if added and not dry_run:
        companies_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return added


def main() -> None:
    parser = argparse.ArgumentParser(description="Discover live ATS boards and merge into companies.json")
    parser.add_argument("--ats", default=",".join(PROBES), help="Comma-separated ATS platforms to probe")
    parser.add_argument("--limit", type=int, default=100, help="Max candidate slugs to probe per ATS")
    parser.add_argument("--workers", type=int, default=16, help="Concurrent probe workers")
    parser.add_argument("--common-crawl", action="store_true", help="Harvest slugs from Common Crawl CDX index")
    parser.add_argument("--crawls", type=int, default=1, help="Number of recent Common Crawl snapshots to scan")
    parser.add_argument("--dry-run", action="store_true", help="Report discoveries without modifying companies.json")
    args = parser.parse_args()
    platforms = [p.strip() for p in args.ats.split(",") if p.strip()]
    if args.common_crawl:
        added = harvest_common_crawl(platforms, crawls=args.crawls, dry_run=args.dry_run)
        print(f"Common Crawl discovered {sum(added.values())} new boards: {added}")
        return
    found = discover_boards(platforms, limit=args.limit, workers=args.workers, dry_run=args.dry_run)
    total = sum(len(v) for v in found.values())
    print(f"Discovered {total} live boards across {len(found)} platforms.")
    for ats, boards in sorted(found.items()):
        print(f"  {ats}: {len(boards)} boards")


if __name__ == "__main__":
    main()
