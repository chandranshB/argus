"""Health, rate-limit, timeout, and yield diagnostics CLI for Argus."""
import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

from argus.config import COMPANIES, HEALTH


def summarize_health(health_path: Path = HEALTH) -> Dict[str, Any]:
    """Parse data/health.json (JSONL) and return structured counts of OK, rate limits, timeouts, and failures."""
    if not health_path.exists():
        return {"total": 0, "ok": 0, "failed": 0, "categories": {}, "top_failing": []}
    rows = [json.loads(line) for line in health_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ok_count = 0
    categories: Counter[str] = Counter()
    by_platform: Counter[Tuple[str, str]] = Counter()
    for r in rows:
        scope = str(r.get("b") or "")
        plat = scope.split(":")[0]
        why = r.get("why")
        if not why:
            ok_count += 1
            continue
        w = str(why)
        if "still running after" in w:
            cat = "timeout"
        elif "429" in w:
            cat = "rate_limit_429"
        elif "403" in w:
            cat = "waf_403"
        elif "404" in w:
            cat = "not_found_404"
        elif "empty answer" in w:
            cat = "empty_answer"
        elif "NameResolutionError" in w or "Failed to resolve" in w or "ConnectionError" in w:
            cat = "dns_or_conn"
        else:
            cat = "other_error"
        categories[cat] += 1
        by_platform[(plat, cat)] += 1
    top_failing: List[Tuple[str, str, int]] = [(p, c, n) for (p, c), n in by_platform.most_common(20)]
    return {
        "total": len(rows),
        "ok": ok_count,
        "failed": len(rows) - ok_count,
        "categories": dict(categories),
        "top_failing": top_failing,
    }


def main() -> None:
    reg = json.loads(COMPANIES.read_text(encoding="utf-8")) if COMPANIES.exists() else {}
    total_boards = sum(len(v) for v in reg.values())
    summary = summarize_health()
    print(f"Registry: {total_boards:,} boards across {len(reg)} ATS")
    print(f"Health: {summary['total']:,} tracked | {summary['ok']:,} OK | {summary['failed']:,} failing")
    if summary["categories"]:
        print("Failure breakdown:")
        for cat, cnt in sorted(summary["categories"].items(), key=lambda x: -x[1]):
            print(f"  {cat:18s}: {cnt:,}")
    if summary["top_failing"]:
        print("Top failing (platform, reason):")
        for plat, cat, cnt in summary["top_failing"]:
            print(f"  {cnt:6,d}x [{plat:16s}] {cat}")
    err_log = Path("data/errors.jsonl")
    if err_log.exists():
        err_lines = [line for line in err_log.read_text(encoding="utf-8").splitlines() if line.strip()]
        print(f"\nLatest run errors ({err_log}): {len(err_lines):,} logged")
        for sample in err_lines[:15]:
            print(f"  {sample}")


if __name__ == "__main__":
    main()
