"""Build the live audit table from local measurements without changing production data."""
import ast
import json
from pathlib import Path

import scraper
from benchmark_ats import ROOT


def fixture_names():
    tests = ast.parse(Path("tests/test_new_crawlers.py").read_text(encoding="utf8"))
    return {node.func.attr: test.name for test in ast.walk(tests)
            if isinstance(test, ast.FunctionDef) and test.name.startswith("test_")
            for node in ast.walk(test) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute) and ast.unparse(node.func.value) == "scraper"}


def report():
    config = json.loads(Path("companies.json").read_text(encoding="utf8"))
    samples = json.loads(Path("audit_boards.json").read_text(encoding="utf8"))
    fixtures = fixture_names()
    print("# Paired ATS benchmark\n")
    print("One selected board per configured provider. A baseline records normalized postings, application-level HTTP calls and decoded body bytes. An ETag means the next run can try revalidation. It does not establish savings. An empty baseline is inconclusive unless the employer explicitly confirms it. Fixture names refer to tests/test_new_crawlers.py.\n")
    print("The second pass runs no sooner than six hours after each baseline. It compares every normalized field against an unconditional crawl of that board. A removal is an ID missing from the control relative to baseline. A matching control cannot detect omissions shared by both reads, and capped feeds may omit open jobs.\n")
    print("| ATS | Board or fixture | Jobs | Calls | Body bytes | ETag stored | Status |")
    print("|---|---|---:|---:|---:|---|---|")
    results = []
    for key in scraper.ATS:
        base = ROOT / f"{key}.baseline.json"
        err = ROOT / f"{key}.baseline.error"
        compare = ROOT / f"{key}.compare.json"
        if base.exists() and not (key in samples and err.exists() and json.loads(base.read_text(encoding="utf8"))["slug"] != samples[key][0]):
            r = json.loads(base.read_text(encoding="utf8"))
            status = "Awaiting comparison" if r["jobs"] else "Empty baseline"
            if key == "paycor" and not r["jobs"]:
                status = "Employer confirms no openings"
            if r.get("throttles"):
                status += f" ({r['throttles']} recovered 429s)"
            if err.exists():
                status = "Previous baseline retained, refresh failed"
            if r.get("hosted"):
                status = "Hosted immediate reads matched, six-hour check pending"
            if compare.exists():
                pair = json.loads(compare.read_text(encoding="utf8"))
                status = pair["status"]
                if key in {"teamtailor", "brassring", "neogov"}:
                    status += " (retest, see ATS_AUDIT.md)"
                results.append((key, pair))
            elif (ROOT / f"{key}.compare.error").exists():
                message = (ROOT / f"{key}.compare.error").read_text(encoding="utf8")
                status = "Failed: " + ("timeout" if "timed out after" in message else message.split(" for url:")[0][:90])
            print(f"| {key} | {r['slug']} | {len(r['jobs'])} | {r['requests']} | {r['size']} | {'Yes' if r['state'].get('etag') else 'No'} | {status} |")
        elif not config.get(key) and key not in samples:
            print(f"| {key} | {fixtures.get(key, 'No direct fixture')} | - | - | - | - | No configured board |")
        else:
            error = err.read_text(encoding="utf8") if err.exists() else "Pending"
            reason = "HTTP 429" if "429" in error else "DNS failure" if "NameResolutionError" in error else error[:65]
            if "unverified requests [0]" in error:
                reason = "Request failed without a response"
            if "timed out after" in error:
                reason = "Timeout"
            if "403" in error:
                reason = "HTTP 403"
            slug = samples.get(key, ["-"])[0]
            print(f"| {key} | {slug} | - | - | - | - | {reason} |")

    if not results:
        return
    print("\n## Paired results\n")
    print("All intervals are actual seconds since the initial observation. The minimum wait is six hours. Changes show additions, edits and removals in the later control relative to baseline. Differences show missing IDs, changed records and extra IDs in the candidate relative to that control. Matched counts require identical normalized records. Calls and decoded bytes are candidate / full. Savings are full minus candidate and can reflect live page variation. A 304 marks conditional reuse.\n")
    print("| ATS | Seconds | Matched | Changes (+/edit/-) | Differences (missing/edit/extra) | 304 | Calls | Calls saved | Bytes | Bytes saved |")
    print("|---|---:|---:|---|---|---|---:|---:|---:|---:|")
    for key, pair in results:
        def counts(group, result=pair):
            return "/".join(str(len(result[group][k])) for k in ("new", "updated", "removed"))

        hit = pair["candidate"]["state"].get("hit", False)
        a, b = pair["candidate"], pair["full"]
        matched = len(b["jobs"]) - len(pair["differences"]["new"]) - len(pair["differences"]["updated"])
        print(f"| {key} | {pair['interval']:.1f} | {matched} | {counts('changes')} | {counts('differences')} | {hit} | "
              f"{a['requests']}/{b['requests']} | {pair['requests_saved']} | {a['size']}/{b['size']} | {pair['bytes_saved']} |")


if __name__ == "__main__":
    report()
