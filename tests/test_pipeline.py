"""Unit tests for pipeline orchestration, scrape guard verdicts, and company analytics."""
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import scraper
from argus.consolidate import company_stats, consolidate_shards
from argus.normalize import url_of


class TestPipeline(unittest.TestCase):
    def test_queue_batches_prioritize_never_and_least_recently_attempted_boards(self):
        tasks = [
            ("greenhouse:recent", lambda: []),
            ("greenhouse:never", lambda: []),
            ("greenhouse:older", lambda: []),
        ]
        open_n = {task[0]: 10 for task in tasks}
        health = {
            "greenhouse:recent": {"last_attempted_at": "2026-12-19T12:00:00+00:00"},
            "greenhouse:older": {"last_attempted_at": "2026-12-19T06:00:00+00:00"},
        }

        ordered = scraper.prioritize_tasks(tasks, open_n, health, set())

        self.assertEqual(
            [task[0] for task in ordered],
            ["greenhouse:never", "greenhouse:older", "greenhouse:recent"],
        )

    def test_run_all_does_not_report_cancelled_queued_tasks_as_attempts(self):
        started = threading.Event()
        release = threading.Event()

        def block():
            started.set()
            release.wait(timeout=2)
            return []

        try:
            results, unfinished = scraper.run_all(
                [("testbatch:first", block), ("testbatch:queued", lambda: [])],
                budget=0.1,
            )
        finally:
            release.set()

        self.assertTrue(started.is_set())
        self.assertEqual([result[0] for result in results], ["testbatch:first"])
        self.assertIsInstance(results[0][2], TimeoutError)
        self.assertCountEqual(unfinished, ["testbatch:first", "testbatch:queued"])

    def test_workday_shard_partition_keeps_shared_host_together(self):
        tasks = [
            ("greenhouse:one", lambda: []),
            ("workday:ensign.wd1.myworkdayjobs.com/site-a", lambda: []),
            ("lever:two", lambda: []),
            ("workday:ensign.wd1.myworkdayjobs.com/site-b", lambda: []),
            ("workday:pennant.wd1.myworkdayjobs.com/site-a", lambda: []),
            ("ashby:three", lambda: []),
            ("workday:ensign.wd1.myworkdayjobs.com/site-c", lambda: []),
            ("workday:pennant.wd1.myworkdayjobs.com/site-b", lambda: []),
            ("greenhouse:four", lambda: []),
            ("workday:other.wd1.myworkdayjobs.com/site-a", lambda: []),
        ]
        shards = scraper.partition_tasks(tasks, 2)

        self.assertEqual(sum(map(len, shards)), len(tasks))
        for host in ("ensign.wd1.myworkdayjobs.com", "pennant.wd1.myworkdayjobs.com"):
            host_shards = {
                shard_index
                for shard_index, shard in enumerate(shards)
                for task in shard
                if task[0].startswith(f"workday:{host}/")
            }
            self.assertEqual(len(host_shards), 1)
        self.assertEqual([len(shard) for shard in shards], [5, 5])

    def test_url_of_derivation(self):
        cases = [
            ("greenhouse:stripe:123", "https://job-boards.greenhouse.io/stripe/jobs/123"),
            ("lever:netflix:456", "https://jobs.lever.co/netflix/456/apply"),
            ("ashby:openai:789", "https://jobs.ashbyhq.com/openai/789/application"),
            ("smartrecruiters:visa:abc", "https://jobs.smartrecruiters.com/visa/abc"),
            ("workday:myworkdayjobs.com/acme:/job/123", "https://myworkdayjobs.com/acme/job/123"),
            ("apple:apple:200313970", "https://jobs.apple.com/en-us/details/200313970"),
            ("catsone:brainsworkgroup:9549/jobs/123", "https://brainsworkgroup.catsone.com/careers/9549/jobs/123"),
            ("talentlyft:bornfight:tNLagN", "https://bornfight.talentlyft.com/o/tNLagN"),
            ("jobadder:84381/eq8-recruit:619389", "https://clientapps.jobadder.com/84381/eq8-recruit/619389"),
            ("jobsoid:demo:135389", "https://demo.jobsoid.com/apply/135389"),
            ("tribepad:twinkl:1624", "https://twinkl.tribepad.com/members/modules/job/detail.php?record=1624"),
            ("applicantstack:gnostech:a27b9ukxyj7o", "https://gnostech.applicantstack.com/x/detail/a27b9ukxyj7o"),
            ("factorial:shippypro:324080", "https://shippypro.factorial.com/job_posting/324080"),
            ("hireology:1sthonda:170046", "https://careers.hireology.com/1sthonda/170046/description"),
            ("feishu:nio.jobs.feishu.cn:7701584319294802217", "https://nio.jobs.feishu.cn/position/7701584319294802217/detail"),
            ("moka:yokagames/41939:47456813", "https://app.mokahr.com/social-recruitment/yokagames/41939/job/47456813"),
            ("beisen:dreame:270531872", "https://dreame.zhiye.com/social/jobs"),
            ("tencent:tencent:2091705378583789568", "https://careers.tencent.com/jobdesc.html?postId=2091705378583789568"),
            ("bytedance:bytedance:7703453567793252661", "https://jobs.bytedance.com/experienced/position/7703453567793252661/detail"),
            ("netease:netease:79807", "https://hr.163.com/position/detail?id=79807"),
            ("jd:jd:225775", "https://zhaopin.jd.com/web/job/job_detail/225775"),
            ("unitree:unitree:2060189838933491712", "https://www.unitree.com/cn/position/2060189838933491712"),
            ("baidu:baidu:7d8ebd32", "https://talent.baidu.com/jobs/social-detail/7d8ebd32"),
            ("baidu:baidu:7d8ebd32", "https://talent.baidu.com/jobs/social-detail/7d8ebd32"),
            ("arbeitsagentur:10000:12345", "https://www.arbeitsagentur.de/jobsuche/jobdetail/12345"),
            ("mycareersfuture:sg:01784e6b", "https://www.mycareersfuture.gov.sg/job/01784e6b"),
            ("yc:instawork:81975", "https://www.workatastartup.com/jobs/81975"),
            ("jibe:pepsico:484313", "https://pepsico.jibeapply.com/jobs/484313"),
            ("talentbrew:careers.unitedhealthgroup.com:103717209136", "https://careers.unitedhealthgroup.com/job/103717209136"),
            ("dover:acme:abc-123", "https://app.dover.com/apply/acme/abc-123"),
            ("hibob:acme:job-1", "https://acme.careers.hibob.com/jobs/job-1"),
            ("homerun:acme:42", "https://acme.homerun.co/42"),
            ("dvinci:acme.dvinci-hr.com:99", "https://acme.dvinci-hr.com/jobPublication/99"),
            ("traffit:acme:77", "https://acme.traffit.com/public/an/77"),
            ("softgarden:acme:1001", "https://acme.career.softgarden.de/job/1001"),
            ("darwinbox:acme:555", "https://acme.darwinbox.in/ms/candidate/careers/job/555"),
            ("keka:acme:888", "https://acme.keka.com/careers/jobdetails/888"),
            ("gupy:acme:321", "https://acme.gupy.io/jobs/321"),
            ("tiktok:tiktok:771136", "https://lifeattiktok.com/search/771136"),
            ("brassring:sjobs.brassring.com:1234", "https://sjobs.brassring.com/TGnewUI/Search/home/HomeWithPreLoad?PageType=JobDetail&jobId=1234"),
            ("neogov:sacramento:555", "https://www.governmentjobs.com/careers/sacramento/jobs/555"),
            ("ukg:recruiting.ultipro.com/TEN/GUID:999", "https://recruiting.ultipro.com/TEN/GUID/OpportunityDetail?opportunityId=999"),
            ("paycor:12345:678", "https://recruitingbypaycor.com/career/JobIntroduction.action?clientId=12345&id=678"),
            ("rexx:acme.rexx-recruitment.com:42", "https://acme.rexx-recruitment.com/job/42"),
            ("varbi:acme:88", "https://acme.varbi.com/en/what:job/jobID:88"),
            ("jobylon:acme:77", "https://emp.jobylon.com/jobs/77"),
            ("umantis:jobs.acme.com:11", "https://jobs.acme.com/Vacancies/11/Description"),
            ("talentsoft:acme:22", "https://acme.talent-soft.com/job/job_22.aspx"),
            ("jsonld:careers.acme.com:role-1", "https://careers.acme.com/role-1"),
            ("applitrack:dist1:10", "https://www.applitrack.com/dist1/onlineapp/default.aspx?AppliTrackJobId=10"),
            ("greeting:acme:20", "https://acme.career.greetinghr.com/o/20"),
            ("herp:acme:30", "https://herp.careers/v1/acme/30"),
            ("hiringthing:acme:40", "https://acme.hiringthing.com/job/40"),
            ("hrmos:acme:50", "https://hrmos.co/pages/acme/jobs/50"),
            ("ninehire:acme:60", "https://acme.ninehire.site/job_posting/60"),
            ("onlyfy:acme:70", "https://acme.onlyfy.jobs/job/70"),
            ("pandape:acme:80", "https://acme.pandape.infojobs.com.br/Detail/80"),
            ("peopleadmin:acme:90", "https://acme.peopleadmin.com/postings/90"),
            ("talentio:acme:100", "https://open.talentio.com/r/1/c/acme/pages/100"),
            ("wantedly:acme:110", "https://www.wantedly.com/projects/110"),
            ("wintalent:jobs.acme.cn:120", "https://jobs.acme.cn/120"),
            ("workatastartup:123", None),
            ("freehire:abc", None),
            ("remotive:7", None),  # Non-derivable feed URL
            ("aidevboard:123", None),
            ("larajobs:456", None),
            ("fourdayweek:789", None),
            ("nodesk:abc", None),
            ("remotepython:def", None),
            ("nofluffjobs:123", None),
            ("landingjobs:456", None),
            ("cryptocurrencyjobs:789", None),
            ("cryptojobslist:abc", None),
            ("golangprojects:def", None),
        ]
        for jid, expected in cases:
            with self.subTest(jid=jid):
                self.assertEqual(url_of(jid), expected)

    def test_scrape_guard_verdict(self):
        verdict = scraper.verdict
        # Healthy board
        self.assertIsNone(verdict([1] * 50, None, 50, 0))
        self.assertIsNone(verdict([1] * 10, None, 0, 0))

        # Errors are always distrusted
        self.assertTrue(verdict(None, RuntimeError("timeout"), 50, 5).startswith("error"))

        # Empty answers distrusted until patience runs out
        self.assertEqual(verdict([], None, 10, 0), "empty answer")
        self.assertIsNone(verdict([], None, 10, 2))  # Believed after 2 strikes

        # Large drops distrusted initially
        self.assertTrue(verdict([1] * 5, None, 50, 0).startswith("dropped"))
        self.assertIsNone(verdict([1] * 5, None, 50, 2))

    def test_company_stats_ranking(self):
        jobs = [
            {"company": "Acme", "level": "junior", "years": 1},
            {"company": "Acme", "level": "intern", "years": 0},
            {"company": "Acme", "level": "junior", "years": 2},
            {"company": "Acme", "level": "mid", "years": 3},
            {"company": "Acme", "level": "senior", "years": 7},
        ]
        stats = company_stats(jobs, min_roles=5)
        self.assertEqual(len(stats), 1)
        s = stats[0]
        self.assertEqual(s["company"], "Acme")
        self.assertEqual(s["open_roles"], 5)
        self.assertEqual(s["fresher_roles"], 3)
        self.assertEqual(s["fresher_share"], 0.6)
        self.assertEqual(s["junior_asking_3plus"], 0)
        self.assertEqual(s["years_stated_share"], 1.0)

    def test_rolebase_backward_compatibility(self):
        import rolebase
        import rolebase.config
        import rolebase.ghost
        import rolebase.normalize
        import rolebase.storage
        self.assertEqual(rolebase.__version__, "2.0.0")
        self.assertEqual(rolebase.normalize.clean_company("Argus LLC"), "Argus")

    def test_trakstar_hire_consolidate_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            jobs_dir = root / "jobs"
            jobs_dir.mkdir()
            (jobs_dir / "trakstar_hire_acme.jsonl").write_text(
                json.dumps({"id": "trakstar_hire:acme:1", "title": "Engineer", "company": "Acme", "closed_at": None}) + "\n",
                encoding="utf-8",
            )
            cwd = Path.cwd()
            try:
                import os
                os.chdir(root)
                with patch("argus.consolidate.DIR", jobs_dir), patch("argus.consolidate.HEALTH", root / "health.json"):
                    (root / "data").mkdir(exist_ok=True)
                    consolidate_shards()
                import pyarrow.parquet as pq

                boards = pq.read_table(root / "data" / "pulse.parquet", columns=["board"]).to_pydict()["board"]
                self.assertIn("trakstar_hire:acme", boards)
                self.assertNotIn("trakstar:hire_acme", boards)
            finally:
                os.chdir(cwd)

    def test_companies_registry_clean(self):
        data = json.loads(Path("companies.json").read_text(encoding="utf-8"))
        self.assertEqual(set(data) - set(scraper.ATS), set())
        ora = data.get("oracle", {})
        self.assertEqual([s for s in ora if "." not in s], [])
        self.assertEqual([s for s in data.get("icims", {}) if "." not in s], [])
        self.assertEqual([s for s in data.get("paylocity", {}) if s.isdigit()], [])

    def test_adp_pagination_and_workday_pod_lock_and_dayforce_403_fallback(self):
        import requests

        import scraper

        # Workday lock serializes the same tenant host, but lets distinct tenants run concurrently
        self.assertIs(
            scraper._wd_host_lock("acme.wd5.myworkdayjobs.com"),
            scraper._wd_host_lock("acme.wd5.myworkdayjobs.com"),
        )
        self.assertIsNot(
            scraper._wd_host_lock("acme.wd5.myworkdayjobs.com"),
            scraper._wd_host_lock("beta.wd5.myworkdayjobs.com"),
        )

        # ADP pagination fetches past 20-item page cap using $skip=21
        page1 = {
            "jobRequisitions": [{"itemID": f"j{i}", "requisitionTitle": f"Role {i}"} for i in range(1, 21)],
            "meta": {"totalNumber": 22},
        }
        page2 = {
            "jobRequisitions": [{"itemID": f"j{i}", "requisitionTitle": f"Role {i}"} for i in range(21, 23)],
            "meta": {"totalNumber": 22},
        }
        seen_urls = []

        def fake_get(u, **kw):
            seen_urls.append(u)
            return page2 if "$skip=21" in u else page1

        with patch.object(scraper, "get", side_effect=fake_get):
            jobs = scraper.adp("cid123", "Acme")
        self.assertEqual(len(jobs), 22)
        self.assertTrue(any("$skip=21" in u for u in seen_urls))

        # Dayforce 403 falls back to HTML JSON-LD if stealth_get also fails
        err_resp = requests.Response()
        err_resp.status_code = 403
        http_403 = requests.exceptions.HTTPError(response=err_resp)
        html_ok = requests.Response()
        html_ok.status_code = 200
        html_ok._content = (
            b'<script type="application/ld+json">'
            b'{"@type":"JobPosting","title":"Nurse","url":"https://jobs.dayforcehcm.com/1"}'
            b'</script>'
        )
        with patch.object(scraper, "get", side_effect=http_403), \
             patch.object(scraper, "stealth_get", side_effect=RuntimeError("blocked")), \
             patch.object(scraper.S, "get", return_value=html_ok):
            df_jobs = scraper.dayforce("acme/portal", "Acme")
        self.assertEqual(len(df_jobs), 1)
        self.assertEqual(df_jobs[0]["title"], "Nurse")

        wd_429 = requests.Response()
        wd_429.status_code = 429
        http_429 = requests.exceptions.HTTPError(response=wd_429)
        with patch.object(scraper, "body", side_effect=http_429), \
             patch.object(scraper, "stealth_post") as stealth:
            with self.assertRaises(requests.exceptions.HTTPError):
                scraper.workday("acme.wd5.myworkdayjobs.com/site", "Acme")
        stealth.assert_not_called()


if __name__ == "__main__":
    unittest.main()
