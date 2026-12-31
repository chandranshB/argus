import html
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import scraper


class SchedulingTests(unittest.TestCase):
    def fetch(self, response, history, cached, force=False):
        state = {"provider": "lever"}
        task = scraper.validated_task(lambda: scraper.lever("example", "Company"), history, cached, state, force)
        with patch.object(scraper.S, "get", return_value=response) as request:
            jobs = task()
        return jobs, state, request.call_args.kwargs["headers"]

    def test_revalidate_and_close(self):
        full = Mock(status_code=200, headers={"ETag": '"one"'})
        full.json.return_value = [{"id": "1", "text": "Developer"}]
        cached, history, _ = self.fetch(full, {}, [])
        unchanged = Mock(status_code=304)
        jobs, state, headers = self.fetch(unchanged, history, cached)
        self.assertEqual(headers["If-None-Match"], '"one"')
        self.assertTrue(state["hit"])
        self.assertEqual(jobs, cached)
        unchanged.json.assert_not_called()
        for rows, force in [([], False), (cached, True)]:
            self.assertEqual(self.fetch(full, history, rows, force)[2], {})
        full.json.return_value = [{"id": "1", "text": "Lead"}]
        self.assertEqual(self.fetch(full, history, cached)[0][0]["title"], "Lead")
        full.json.return_value = []
        jobs, _, _ = self.fetch(full, history, cached)
        db = scraper.merge({}, {"lever:example": cached}, "2026-12-01")
        db = scraper.merge(db, {"lever:example": jobs}, "2026-12-02")
        self.assertEqual(db["lever:example:1"]["closed_at"], "2026-12-02")

    def test_invalid_payload(self):
        bad = Mock(status_code=200, headers={})
        bad.json.return_value = {"error": "unavailable"}
        with self.assertRaises(ValueError):
            self.fetch(bad, {}, [])

    def test_short_pages(self):
        first = {"totalFound": 2, "content": [{"id": "1", "name": "Developer"}]}
        second = {"totalFound": 2, "content": [{"id": "2", "name": "Lead"}]}
        with patch.object(scraper, "get", side_effect=[first, second]) as get:
            self.assertEqual(len(scraper.smartrecruiters("example", "Company")), 2)
            self.assertEqual(get.call_args.kwargs["params"]["offset"], 1)
        for incomplete in [first, {"totalFound": 2, "content": []}]:
            with patch.object(scraper, "get", side_effect=[first, incomplete]), self.assertRaises(ValueError):
                scraper.smartrecruiters("example", "Company")

    def test_invalid_collections_do_not_close_jobs(self):
        with patch.object(scraper, "get", return_value={"error": "failed"}), self.assertRaises(ValueError):
            scraper.bamboohr("example", "Company")
        for crawler in (scraper.zoho, scraper.jobscore):
            with patch.object(scraper.S, "get", return_value=Mock(content=b"<error/>")), self.assertRaises(ValueError):
                crawler("example", "Company")

    def test_multi_page_validator_cannot_cover_later_pages(self):
        for provider, container, count, title in [
            ("smartrecruiters", "content", "totalFound", "name"),
            ("hireology", "data", "count", "name"),
        ]:
            state = {"provider": provider}
            pages = []
            for i in (1, 2):
                page = Mock(status_code=200, headers={"ETag": '"page"'})
                page.json.return_value = {container: [{"id": i, title: "Lead"}], count: 2}
                pages.append(page)
            with patch.object(scraper.S, "get", side_effect=pages):
                fn = scraper.ATS[provider]
                jobs = scraper.validated_task(lambda fn=fn: fn("example", "Company"), {}, [], state)()
            self.assertEqual(len(jobs), 2)
            self.assertNotIn("open_ids", state)

    def test_feed_conditional_request(self):
        state = {"provider": "personio"}
        response = Mock(status_code=200, headers={"ETag": '"version"'}, content=b"<workzag-jobs/>")
        with patch.object(scraper.S, "get", side_effect=[response, Mock(status_code=304)]):
            def fetch():
                return scraper.personio("example", "Example")

            rows = scraper.validated_task(fetch, {}, [], state)()
            next_state = {"provider": "personio"}
            self.assertEqual(scraper.validated_task(fetch, state, rows, next_state)(), [])
            self.assertTrue(next_state["hit"])

    def test_join_island_pagination(self):
        def page(number, job_id):
            data = {"pageData": {"jobs": {"items": [{"idParam": job_id, "title": "Lead"}],
                                          "pagination": {"page": number, "pageCount": 2, "total": 2}}}}
            return Mock(text=f'<script type="application/json" id="island-page-data">{json.dumps(data)}</script>')

        with patch.object(scraper.S, "get", side_effect=[page(1, "a"), page(2, "b")]):
            jobs = scraper.join("example", "Company")
            self.assertEqual(jobs[1]["url"], "https://join.com/companies/example/b")
        with patch.object(scraper.S, "get", side_effect=[page(1, "a"), page(2, "a")]), self.assertRaises(ValueError):
            scraper.join("example", "Company")

    def test_yc_profile_job_postings(self):
        data = {"props": {"company": {"name": "Acme"}, "jobPostings": [{"id": 7, "title": "Engineer"}]}}
        response = Mock(status_code=200, text=f'<div data-page="{html.escape(json.dumps(data))}">')
        with patch.object(scraper.S, "get", return_value=response):
            self.assertEqual([job["id"] for job in scraper.yc("acme", "")], ["yc:acme:7"])

    def test_benchmark_differences(self):
        from benchmark_ats import delta
        before = [{"id": "1"}, {"id": "2", "title": "Lead"}]
        after = [{"id": "2", "title": "Manager"}, {"id": "3"}]
        self.assertEqual(delta(before, after), {"new": ["3"], "updated": ["2"], "removed": ["1"]})
        with self.assertRaises(ValueError):
            delta(before, after + after)

    def test_moka_rejects_invalid_or_missing_data(self):
        for data in ["invalid", {}, None]:
            with patch.object(scraper, "body", return_value={"data": data}), self.assertRaises(ValueError):
                scraper.moka("example/123", "Example")

    def test_failed_pages_cannot_be_accepted_as_closures(self):
        import requests
        for crawler in (scraper.jibe, scraper.icims):
            with patch.object(scraper.S, "get", side_effect=requests.ConnectionError("offline")), self.assertRaises(requests.ConnectionError):
                crawler("example", "Example")
        with patch.object(scraper, "body", return_value={"total": 1, "jobPostings": []}), patch.object(scraper.time, "sleep"), self.assertRaises(ValueError):
            scraper.workday("example.wd1.myworkdayjobs.com/jobs", "Example")
        response = Mock(status_code=200)
        response.json.return_value = {"data": {"count": 2, "positions": [
            {"id": "1", "name": "Engineer", "standardizedLocations": ["Seattle"]}]}}
        with patch.object(scraper.S, "get", return_value=response), patch.object(scraper.time, "sleep"), self.assertRaises(ValueError):
            scraper.microsoft("microsoft.com", "Microsoft")

    def test_recovered_workday_throttle_counts_both_calls(self):
        import requests

        from benchmark_ats import crawl

        limited = Mock(status_code=429, headers={"Retry-After": "0"}, content=b"retry")
        success = Mock(status_code=200, headers={}, content=b"ok")
        success.json.return_value = {"total": 1, "jobPostings": [{"externalPath": "/job/1", "title": "Engineer"}]}
        with patch.object(requests.Session, "send", side_effect=[limited, success]), patch.object(scraper.time, "sleep"):
            result = crawl("workday", "example.wd1.myworkdayjobs.com/jobs", "Example")
        self.assertEqual((result["requests"], result["throttles"], result["size"]), (2, 1, 7))

    def test_provider_markup(self):
        cases = [
            (scraper.rexx, '<a href="/Engineer-j123.html">Engineer</a>'),
            (scraper.onlyfy, '<a href="/en/job/123">Engineer</a>'),
            (scraper.hrmos, '<a href="/pages/example/jobs/123"><h2>Engineer</h2>Unrelated description</a>'),
            (scraper.herp, '<a href="/v1/example/requisition-groups/222">Department</a><a href="/v1/example/123">Engineer</a>'),
            (scraper.applitrack, '<table><tr><td>Engineer</td><td><span class="title2">JobID: 123</span></td></tr></table>'),
        ]
        for crawler, markup in cases:
            with self.subTest(provider=crawler.__name__), patch.object(scraper.S, "get", return_value=Mock(text=markup)):
                self.assertEqual([j["title"] for j in crawler("example", "Company")], ["Engineer"])

    def test_nested_job_identifiers(self):
        with patch.object(scraper, "get", return_value={"items": [{"advertPublishId": 7, "title": "Analyst"}]}):
            self.assertEqual(scraper.traffit("example", "Example")[0]["id"], "traffit:example:7")
        item = {"title": "Analyst", "identifier": {"value": 8}}
        with patch.object(scraper, "get", return_value={"numberOfItems": 1, "dataFeedElement": [{"item": item}]}):
            self.assertEqual(scraper.softgarden("example", "Example")[0]["id"], "softgarden:example:8")

    def test_pandape_direct_vacancies_and_pagination(self):
        pages = [
            Mock(text='<a href="/detail/1">Designer</a><a rel="next" href="/Vacancies?page=2">Next</a>'),
            Mock(text='<a href="/Detail/2">Analyst</a>'),
        ]
        with patch.object(scraper.S, "get", side_effect=pages) as get:
            jobs = scraper.pandape("example", "Example")
        self.assertTrue(get.call_args_list[0].args[0].endswith("/Vacancies"))
        self.assertEqual([row["title"] for row in jobs], ["Designer", "Analyst"])

    def test_invalid_network_responses(self):
        with patch.object(scraper, "body", return_value={"message": "not available"}), self.assertRaises(ValueError):
            scraper.darwinbox("example", "Example")
        with patch.object(scraper, "get", return_value={"data": None}), self.assertRaises(ValueError):
            scraper.wantedly("example", "Example")
        with patch.object(scraper.S, "get", return_value=Mock(text="<html></html>")), self.assertRaises(ValueError):
            scraper.pandape("example", "Example")

    def test_shard_entry_point_writes_results(self):
        original = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                root = Path("data")
                root.mkdir()
                config = Path("companies.json")
                config.write_text('{"lever": ["example"]}', encoding="utf8")
                full = Mock(status_code=200, headers={"ETag": '"v1"'})
                full.json.return_value = [{"id": "7", "text": "Engineer"}]
                with (
                    patch.multiple(scraper, COMPANIES=config, HEALTH=root / "health.json", DIR=root / "jobs"),
                    patch("sys.argv", ["scraper.py", "--ats-only", "--shard", "0", "--total-shards", "2"]),
                    patch.object(scraper.S, "get", return_value=full),
                    patch.object(scraper.os, "_exit") as exit_run,
                ):
                    scraper.main()
                    exit_run.assert_called_once_with(0)
                    artifact = root / "shards/shard-0"
                    row = json.loads((artifact / "lever_example.jsonl").read_text(encoding="utf8"))
                    self.assertEqual(row["id"], "lever:example:7")
                    health = json.loads((artifact / "health.json").read_text(encoding="utf8"))
                    self.assertEqual(health["etag"], '"v1"')
            finally:
                os.chdir(original)

    def test_hosted_comparison_requires_six_hours(self):
        from benchmark_ats import INTERVAL, save_comparison

        base = {"start": 10, "jobs": [{"id": "old"}]}
        current = {"start": 10 + INTERVAL, "jobs": [{"id": "new"}], "size": 12, "requests": 1}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                save_comparison("example", base, dict(current, start=15), current, Path(tmp))
            save_comparison("example", base, current, current, Path(tmp))
            pair = json.loads((Path(tmp) / "example.compare.json").read_text(encoding="utf8"))
            self.assertEqual(pair["status"], "equal")
            self.assertEqual(pair["changes"]["removed"], ["old"])
            self.assertEqual(pair["changes"]["new"], ["new"])

    def test_teamtailor_rechecks_removed_jobs_despite_etag(self):
        from benchmark_ats import crawl

        prior = {"jobs": [{"id": "teamtailor:test:old"}], "state": {"etag": '"stale"'}}
        response = Mock(status_code=200, headers={"ETag": '"stale"'}, content=b"<rss><channel/></rss>")
        with patch("requests.Session.send", return_value=response) as send:
            result = crawl("teamtailor", "test", "Test", prior)
        self.assertNotIn("teamtailor", scraper.VALIDATED_ATS)
        self.assertNotIn("If-None-Match", send.call_args.args[0].headers)
        self.assertEqual(result["jobs"], [])
