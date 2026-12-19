"""Unit tests for newly added ATS and feed crawlers."""
import html
import json
import unittest
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from unittest.mock import MagicMock, patch

import requests

import argus.client
import scraper


class TestNewCrawlers(unittest.TestCase):
    @patch("scraper.get")
    def test_himalayas_stops_at_recent_job_cap(self, mock_get):
        def listing(number):
            return {
                "guid": f"https://himalayas.app/jobs/{number}",
                "companyName": "Acme",
                "title": f"Role {number}",
                "applicationLink": f"https://example.test/{number}",
            }

        mock_get.side_effect = [
            {"jobs": [listing(i) for i in range(20)], "nextCursor": "next"},
            {"jobs": [listing(i) for i in range(20, 40)], "nextCursor": "more"},
        ]
        with patch.object(scraper, "HIM_CAP", 40):
            jobs = scraper.himalayas()

        self.assertEqual(len(jobs), 40)
        self.assertEqual(mock_get.call_count, 2)

    @patch("scraper.get")
    def test_himalayas_rejects_repeated_cursor(self, mock_get):
        def listing(number):
            return {
                "guid": f"https://himalayas.app/jobs/{number}",
                "companyName": "Acme",
                "title": f"Role {number}",
                "applicationLink": f"https://example.test/{number}",
            }

        mock_get.side_effect = [
            {"jobs": [listing(1)], "nextCursor": "repeat"},
            {"jobs": [listing(2)], "nextCursor": "repeat"},
        ]
        with patch.object(scraper, "HIM_CAP", 40):
            with self.assertRaisesRegex(RuntimeError, "repeated pagination cursor"):
                scraper.himalayas()
        self.assertEqual(mock_get.call_count, 2)

    def test_lane_queue_rotation_fairly_schedules_each_provider(self):
        tasks = [
            ("workday:new-a", lambda: []),
            ("workday:new-b", lambda: []),
            ("workday:old-a", lambda: []),
            ("workday:old-b", lambda: []),
            ("remotive", lambda: []),
        ]
        open_n = {"workday:old-a": 20, "workday:old-b": 10}

        def workday_order(slot):
            return [
                task[0] for task in scraper.rotate_lane_tasks(tasks, open_n, {"remotive"}, slot)
                if task[0].startswith("workday:")
            ]

        self.assertEqual(workday_order(0), [
            "workday:new-a", "workday:new-b", "workday:old-a", "workday:old-b"
        ])
        self.assertEqual(workday_order(1), [
            "workday:new-b", "workday:new-a", "workday:old-b", "workday:old-a"
        ])

    def test_client_respects_429_cooldown_without_nested_retries(self):
        retry_at = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=20), usegmt=True)
        date_delay = scraper.Client._retry_after(retry_at, 0)
        self.assertGreaterEqual(date_delay, 19)
        self.assertLessEqual(date_delay, 20)

        def response(status, content=b"", retry_after="2"):
            result = requests.Response()
            result.status_code = status
            result.url = "https://jobs.example.test/api"
            result.headers["Retry-After"] = retry_after
            result._content = content
            result.raw = MagicMock()
            return result

        for client_type, parse_body in (
            (scraper.Client, scraper.body),
            (argus.client.Client, argus.client.body),
        ):
            with self.subTest(client=client_type.__module__):
                client = client_type()
                clock = [100.0]
                sleeps = []

                def fake_sleep(seconds, clock=clock, sleeps=sleeps):
                    sleeps.append(seconds)
                    clock[0] += seconds

                with patch("time.time", side_effect=lambda clock=clock: clock[0]), \
                     patch("time.sleep", side_effect=fake_sleep), \
                     patch.object(requests.Session, "request", side_effect=[
                         response(429), response(200, b'{"ok": true}')
                     ]) as request:
                    self.assertEqual(parse_body(lambda client=client: client.get("https://jobs.example.test/api")), {"ok": True})
                self.assertEqual(request.call_count, 2)
                self.assertEqual(sleeps, [2])

                client = client_type()
                with patch("time.sleep"), patch.object(requests.Session, "request", side_effect=[
                    response(429, retry_after="0"),
                    response(429, retry_after="0"),
                    response(429, retry_after="0"),
                ]) as request:
                    with self.assertRaises(requests.exceptions.HTTPError):
                        parse_body(lambda client=client: client.get("https://jobs.example.test/api"))
                self.assertEqual(request.call_count, 3)

                client = client_type()
                with patch("time.time", return_value=100.0), \
                     patch("time.sleep") as sleep, \
                     patch.object(requests.Session, "request", return_value=response(429, retry_after="3600")) as request:
                    with self.assertRaises(requests.exceptions.HTTPError):
                         parse_body(lambda client=client: client.get("https://jobs.example.test/api"))
                    with self.assertRaises(requests.exceptions.HTTPError):
                         parse_body(lambda client=client: client.get("https://jobs.example.test/api"))
                self.assertEqual(request.call_count, 1)
                sleep.assert_not_called()

    @patch("scraper.get")
    def test_hireology_parser(self, mock_get):
        mock_get.return_value = {
            "count": 1,
            "data": [{
                "id": 101,
                "name": "Service Technician",
                "organization": {"name": "Test Auto Group"},
                "locations": [{"city": "Austin", "state": "TX"}],
                "job_description": "<p>Looking for a technician with 3+ years experience.</p>",
                "employment_status": "Full Time",
                "job_family": {"name": "Service"},
                "remote": False,
                "created_at": "2026-10-01T12:00:00Z",
                "career_site_url": "https://careers.hireology.com/testauto/101/description",
                "compensation": {
                    "comp_range_min": "60000",
                    "comp_range_max": "90000",
                    "is_comp_range": True
                }
            }]
        }
        jobs = scraper.hireology("testauto", "Test Auto Group")
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "hireology:testauto:101")
        self.assertEqual(j["title"], "Service Technician")
        self.assertEqual(j["company"], "Test Auto Group")
        self.assertEqual(j["location"], "Austin, TX")
        self.assertEqual(j["pay"], [60000, 90000, "USD"])
        self.assertFalse(j["remote"])

    @patch("scraper.body")
    @patch.object(scraper.S, "get")
    def test_feishu_parser(self, mock_s_get, mock_body):
        mock_s_get.return_value.text = '<script id="js-websiteInfo">{"website_info": {"path": "index"}}</script>'
        mock_body.return_value = {
            "code": 0,
            "data": {
                "count": 1,
                "job_post_list": [{
                    "id": 7701584,
                    "title": "Autonomous Driving Algorithm Engineer",
                    "city_list": [{"name": "Shanghai"}],
                    "job_function": {"name": "R&D"},
                    "description": "Develop perception models.",
                    "requirement": "PyTorch proficiency.",
                    "publish_time": 1794200000000
                }]
            }
        }
        jobs = scraper.feishu("nio", "NIO")
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "feishu:nio:7701584")
        self.assertEqual(j["title"], "Autonomous Driving Algorithm Engineer")
        self.assertEqual(j["company"], "NIO")
        self.assertEqual(j["location"], "Shanghai")
        self.assertIn("nio.jobs.feishu.cn", j["url"])

    @patch("scraper.body")
    def test_beisen_parser(self, mock_body):
        mock_body.return_value = {
            "Count": 1,
            "Data": [{
                "JobAdId": 270531,
                "JobAdName": "Robotics System Engineer",
                "LocNames": ["Suzhou"],
                "Duty": "Design robot hardware architecture.",
                "PostDate": "2026-11-01T10:00:00"
            }]
        }
        jobs = scraper.beisen("dreame", "Dreame")
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "beisen:dreame:270531")
        self.assertEqual(j["title"], "Robotics System Engineer")
        self.assertEqual(j["company"], "Dreame")
        self.assertEqual(j["location"], "Suzhou")

    @patch("scraper.get")
    def test_tencent_parser(self, mock_get):
        mock_get.return_value = {
            "Data": {
                "Count": 1,
                "Posts": [{
                    "PostId": "20917053",
                    "RecruitPostName": "Game AI Engineer",
                    "LocationName": "Shenzhen",
                    "BGName": "IEG",
                    "Responsibility": "Build intelligent agents.",
                    "LastUpdateTime": "2026年11月09日",
                    "PostURL": "http://careers.tencent.com/jobdesc.html?postId=20917053"
                }]
            }
        }
        jobs = scraper.tencent("tencent", "Tencent")
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "tencent:tencent:20917053")
        self.assertEqual(j["title"], "Game AI Engineer")
        self.assertEqual(j["company"], "Tencent")
        self.assertEqual(j["posted"], "2026-11-09")

    @patch("scraper.get")
    def test_arbeitsagentur_feed(self, mock_get):
        mock_get.return_value = {
            "ergebnisliste": [{
                "referenznummer": "10000-98765",
                "stellenangebotsTitel": "Softwareentwickler Java (m/w/d)",
                "firma": "Siemens AG",
                "stellenlokationen": [{"ort": "München"}],
                "datumErsteVeroeffentlichung": "2026-11-05"
            }]
        }
        jobs = scraper.arbeitsagentur()
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "arbeitsagentur:10000-98765")
        self.assertEqual(j["title"], "Softwareentwickler Java (m/w/d)")
        self.assertEqual(j["company"], "Siemens")
        self.assertEqual(j["location"], "München")

    @patch("scraper.body")
    def test_mycareersfuture_feed(self, mock_body):
        mock_body.return_value = {
            "results": [{
                "uuid": "01784e6b",
                "title": "Cloud Infrastructure Architect",
                "postedCompany": {"name": "Grab Holdings"},
                "salary": {"minimum": 10000, "maximum": 15000, "type": {"salaryType": "Monthly"}},
                "metadata": {"originalPostingDate": "2026-11-01"}
            }]
        }
        jobs = scraper.mycareersfuture()
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "mycareersfuture:01784e6b")
        self.assertEqual(j["title"], "Cloud Infrastructure Architect")
        self.assertEqual(j["company"], "Grab Holdings")
        self.assertEqual(j["pay"], [120000, 180000, "SGD"])

    @patch("scraper.get")
    def test_freehire_feed(self, mock_get):
        mock_get.return_value = {
            "data": [{
                "public_slug": "lead-backend-engineer-acme-12345",
                "title": "Lead Backend Engineer",
                "company": "Acme Corp",
                "cities": ["San Francisco"],
                "work_mode": "remote",
                "posted_at": "2026-11-02",
                "description": "Golang and Kubernetes microservices.",
                "enrichment": {
                    "salary_min": 180000,
                    "salary_max": 240000,
                    "salary_currency": "USD"
                }
            }]
        }
        jobs = scraper.freehire()
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "freehire:lead-backend-engineer-acme-12345")
        self.assertEqual(j["title"], "Lead Backend Engineer")
        self.assertEqual(j["company"], "Acme")
        self.assertTrue(j["remote"])
        self.assertEqual(j["pay"], [180000, 240000, "USD"])


    @patch("scraper.body")
    def test_baidu_parser(self, mock_body):
        mock_body.return_value = {
            "status": 200,
            "data": {
                "total": 1,
                "list": [{
                    "postId": "baidu-post-001",
                    "name": "AI Platform Engineer",
                    "orgName": "Platform and Content Group",
                    "workPlace": "Beijing",
                    "publishDate": "2026-11-01",
                    "workContent": "Build large-scale AI distributed training platform.",
                    "serviceCondition": "Proficiency in Python and PyTorch required.",
                }]
            }
        }
        jobs = scraper.baidu("baidu", "Baidu")
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "baidu:baidu:baidu-post-001")
        self.assertEqual(j["title"], "AI Platform Engineer")
        self.assertEqual(j["company"], "Baidu")
        self.assertEqual(j["team"], "Platform and Content Group")
        self.assertEqual(j["location"], "Beijing")
        self.assertEqual(j["posted"], "2026-11-01")
        self.assertEqual(j["url"], "https://talent.baidu.com/jobs/social-detail/baidu-post-001")

    @patch.object(scraper.S, "get")
    def test_yc_parser(self, mock_get):
        mock_resp = unittest.mock.MagicMock()
        mock_resp.status_code = 200
        waas_data = {
            "props": {
                "company": {
                    "name": "Acme Startup",
                    "description": "Building next-gen AI tools with Python.",
                    "jobs": [{
                        "id": 999123,
                        "title": "Senior AI Systems Engineer",
                        "location": "San Francisco, CA / Remote (US)",
                        "jobType": "Full-time",
                        "salaryRange": "$180K - $220K"
                    }]
                }
            }
        }
        mock_resp.text = f'<div id="app" data-page="{html.escape(json.dumps(waas_data))}">'
        mock_get.return_value = mock_resp

        jobs = scraper.yc("acme", "Acme Startup")
        self.assertGreaterEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "yc:acme:999123")
        self.assertEqual(j["title"], "Senior AI Systems Engineer")
        self.assertEqual(j["company"], "Acme Startup")
        self.assertTrue(j["remote"])
        self.assertEqual(j["pay"], [180000, 220000, "USD"])
        self.assertEqual(j["url"], "https://www.workatastartup.com/jobs/999123")

    @patch.object(scraper.S, "get")
    def test_jibe_parser(self, mock_get):
        mock_resp = unittest.mock.MagicMock()
        mock_resp.ok = True
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "jobs": [{
                "id": "item-123",
                "data": {
                    "slug": "484313",
                    "req_id": "REQ-484313",
                    "title": "Network VEND Coordinator",
                    "full_location": "Dallas, Texas",
                    "posted_date": "2026-11-20T01:39:00+0000",
                    "employment_type": "FULL_TIME",
                    "description": "Requires 3+ years experience in Python and AWS.",
                    "remote": False,
                    "category": "Supply Chain",
                    "apply_url": "https://uscareers-pepsico.icims.com/jobs/484313/login"
                }
            }]
        }
        mock_get.return_value = mock_resp
        jobs = scraper.jibe("pepsico", "PepsiCo")
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "jibe:pepsico:484313")
        self.assertEqual(j["title"], "Network VEND Coordinator")
        self.assertEqual(j["company"], "PepsiCo")
        self.assertEqual(j["location"], "Dallas, Texas")
        self.assertEqual(j["team"], "Supply Chain")
        self.assertFalse(j["remote"])
        self.assertEqual(j["posted"], "2026-11-20")
        self.assertIn("python", j["skills"])
        self.assertIn("aws", j["skills"])

    @patch.object(scraper.S, "get")
    def test_talentbrew_parser(self, mock_get):
        mock_resp = unittest.mock.MagicMock()
        mock_resp.ok = True
        mock_resp.status_code = 200
        mock_resp.text = '''
        <section id="search-results-list">
            <ul>
                <li class="search-results-list__item">
                    <a class="search-results-list__job-link" data-job-id="103718173632" href="/job/oakland/expert-business-analyst/29673/103718173632">
                        <h2>Expert Business Analyst</h2>
                    </a>
                    <span class="job-location">Oakland, CA</span>
                </li>
            </ul>
        </section>
        '''
        mock_get.return_value = mock_resp
        jobs = scraper.talentbrew("jobs.pge.com", "PG&E")
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual(j["id"], "talentbrew:jobs.pge.com:103718173632")
        self.assertEqual(j["title"], "Expert Business Analyst")
        self.assertEqual(j["company"], "PG&E")
        self.assertEqual(j["location"], "Oakland, CA")
        self.assertFalse(j["remote"])

    def test_paycom_mantle_jwt_parser(self):
        cfg = {
            "sessionJWT": "Bearer test-jwt",
            "libConfig": json.dumps({"atsPortalMantleServiceUrl": "https://portal.paycom.test/"}),
        }
        html_resp = MagicMock(ok=True, text=f"<script>var configsFromHost = {json.dumps(cfg)};</script>")
        api_payload = {
            "jobPostingPreviewsCount": 1,
            "jobPostingPreviews": [{
                "jobId": 9012,
                "jobTitle": "Senior Controls Engineer",
                "positionType": "Full Time",
                "remoteType": "Remote",
                "locations": "Chicago, IL",
                "description": "Python and PLC automation with 3+ years experience.",
                "postedOn": "2026-11-10",
            }],
        }
        with patch.object(scraper.S, "get", return_value=html_resp), patch("scraper.body", return_value=api_payload):
            jobs = scraper.paycom("TESTKEY", "TestCo")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "paycom:TESTKEY:9012")
        self.assertEqual(jobs[0]["company"], "TestCo")
        self.assertTrue(jobs[0]["remote"])
        self.assertEqual(jobs[0]["posted"], "2026-11-10")

    @patch.object(scraper.S, "get")
    def test_paylocity_pagedata_parser(self, mock_get):
        pd = {
            "CompanyName": "Intentsify",
            "Jobs": [{
                "JobId": 2381833,
                "JobTitle": "Staff Backend Engineer",
                "LocationName": "Remote, US",
                "PublishedDate": "2026-11-12T10:00:00Z",
                "Description": "Rust and Python.",
                "HiringDepartment": "Engineering",
                "IsRemote": True,
                "IndeedRemoteType": 1,
            }],
        }
        mock_get.return_value = MagicMock(ok=True, text=f"<script>window.pageData = {json.dumps(pd)};</script>")
        jobs = scraper.paylocity("guid-1", "")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "paylocity:guid-1:2381833")
        self.assertEqual(jobs[0]["company"], "Intentsify")
        self.assertTrue(jobs[0]["remote"])
        self.assertEqual(jobs[0]["team"], "Engineering")

    @patch.object(scraper.S, "get")
    def test_betterteam_turbostream_parser(self, mock_get):
        # React Router v7 turbo-stream array; note bool False must not resolve to arr[0]
        arr = [
            {"_1": 2},
            "loaderData",
            {"_3": 4},
            "routes/CareersPage",
            {"_5": 6},
            "jobs",
            [7],
            {"_8": 9, "_10": 11, "_12": 13, "_14": False, "_15": 16},
            "title", "Internal Audit Manager",
            "slug", "internal-audit-manager",
            "type", "Fulltime",
            "isRemote",
            "location",
            {"_17": 18, "_19": 20},
            "city", "Los Angeles",
            "state", "California",
        ]
        encoded = json.dumps(json.dumps(arr))
        mock_get.return_value = MagicMock(ok=True, text=f"<script>window.__reactRouterContext.streamController.enqueue({encoded});</script>")
        jobs = scraper.betterteam("99ranchmarket.betterteam.com", "99 Ranch")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "betterteam:99ranchmarket.betterteam.com:internal-audit-manager")
        self.assertEqual(jobs[0]["location"], "Los Angeles, California")
        self.assertFalse(jobs[0]["remote"])

    def test_join_graphql_pagination(self):
        nd = {
            "props": {"pageProps": {"pageData": {
                "company": {"id": 42},
                "jobs": {
                    "items": [{"idParam": f"p{i}", "title": f"Role {i}"} for i in range(5)],
                    "pagination": {"total": 7},
                },
            }}}
        }
        gql_resp = MagicMock(ok=True)
        gql_resp.json.return_value = {
            "data": {"publicJobs": {
                "items": [{"idParam": f"g{i}", "title": f"GQL Role {i}", "workplaceType": "REMOTE"} for i in range(7)],
                "pageInfo": {"page": 1, "pageCount": 1, "pageSize": 100, "rowCount": 7},
            }}
        }
        html_resp = MagicMock(text=f'<script id="__NEXT_DATA__">{json.dumps(nd)}</script>')
        with patch.object(scraper.S, "get", return_value=html_resp), patch.object(scraper.S, "post", return_value=gql_resp):
            jobs = scraper.join("zielfoto", "Zielfoto")
        self.assertEqual(len(jobs), 7)
        self.assertEqual(jobs[0]["id"], "join:zielfoto:g0")

    @patch.object(scraper.S, "get")
    def test_rippling_v1_board_api(self, mock_get):
        resp = MagicMock(ok=True)
        resp.json.return_value = [{
            "uuid": "abc-123",
            "name": "Robotics Engineer",
            "department": {"label": "Hardware"},
            "workLocation": {"label": "Devens, MA"},
            "url": "https://ats.rippling.com/vulcan/jobs/abc-123",
        }]
        mock_get.return_value = resp
        jobs = scraper.rippling("vulcan", "Vulcan")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "rippling:vulcan:abc-123")
        self.assertEqual(jobs[0]["team"], "Hardware")

    @patch.object(scraper.S, "post")
    def test_ultipro_preserves_lowercase_jobboard_scope(self, mock_post):
        resp = MagicMock(ok=True)
        resp.json.return_value = {
            "opportunities": [{
                "Id": "opp-1",
                "Title": "Field Tech",
                "JobCategoryName": "Ops",
                "Locations": [{"Address": {"City": "Austin", "State": {"Code": "TX"}, "Country": {"Name": "USA"}}}],
            }]
        }
        mock_post.return_value = resp
        jobs = scraper.ultipro("ten1/jobboard/guid1", "Tenant One")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "ultipro:ten1/jobboard/guid1:opp-1")
        self.assertIn("/JobBoard/guid1/", mock_post.call_args.args[0])

    def test_csod_multi_site_id_fallback(self):
        ctx_html = MagicMock(ok=True, text='<script>csod.context = {"token": "tok", "cultureID": 1, "cultureName": "en-US"};</script>')

        def fake_post(url, headers=None, json=None, timeout=None):
            sid = json["careerSiteId"]
            r = MagicMock(ok=True)
            if sid == 2:
                r.json.return_value = {"data": {"requisitions": [{"requisitionId": "555", "displayJobTitle": "Site Engineer"}]}}
            else:
                r.json.return_value = {"data": {"requisitions": []}}
            return r

        with patch.object(scraper.S, "get", return_value=ctx_html), patch.object(scraper.S, "post", side_effect=fake_post):
            jobs = scraper.csod("strabag", "Strabag")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "csod:strabag:555")
        self.assertIn("/careersite/2/", jobs[0]["url"])

    @patch.object(scraper.S, "get")
    def test_avature_steps_by_actual_page_size(self, mock_get):
        seen_offsets = []

        def fake_get(url, timeout=None):
            seen_offsets.append(url)
            r = MagicMock(ok=True)
            if "jobOffset=0" in url:
                r.text = "".join(f'<a href="/careers/JobDetail/slug/{i}">Role {i}</a>' for i in range(1, 13))
            elif "jobOffset=12" in url:
                r.text = '<a href="/careers/JobDetail/slug/13">Role 13</a>'
            else:
                r.text = ""
            return r

        mock_get.side_effect = fake_get
        jobs = scraper.avature("bloomberg", "Bloomberg")
        self.assertEqual(len(jobs), 13)
        self.assertTrue(any("jobOffset=12" in u for u in seen_offsets))

    def test_oracle_and_phenom_partitioning_over_10k(self):
        # Oracle > 10000 partitions via facetsList
        def fake_get(url, params=None):
            finder = (params or {}).get("finder", "")
            if "selectedCategoriesFacet=c1" in finder:
                return {"items": [{"TotalJobsCount": 1, "requisitionList": [{"Id": "o1", "Title": "Oracle Eng"}]}]}
            if "selectedCategoriesFacet=c2" in finder:
                return {"items": [{"TotalJobsCount": 1, "requisitionList": [{"Id": "o2", "Title": "Oracle PM"}]}]}
            return {"items": [{"TotalJobsCount": 11000, "categoriesFacet": [{"Id": "c1", "TotalCount": 6000}, {"Id": "c2", "TotalCount": 5000}]}]}

        with patch("scraper.get", side_effect=fake_get):
            ojobs = scraper.oracle("acme.fa.us2.oraclecloud.com/CX", "Acme")
        self.assertEqual({j["id"] for j in ojobs}, {"oracle:acme.fa.us2.oraclecloud.com/CX:o1", "oracle:acme.fa.us2.oraclecloud.com/CX:o2"})

    @patch.object(scraper.S, "get")
    def test_trakstar_hire_uses_p_pagination_param(self, mock_get):
        seen_urls = []

        def fake_get(url, params=None, timeout=None):
            seen_urls.append((url, params))
            r = MagicMock(ok=True)
            if not params:
                r.text = ''.join(f'<a href="/jobs/j{i}">Role {i}</a>' for i in range(1, 26)) + "next_page_url: '?p=2'"
            else:
                r.text = '<a href="/jobs/j26">Role 26</a>'
            return r

        mock_get.side_effect = fake_get
        jobs = scraper.trakstar_hire("whiteoak", "White Oak")
        self.assertEqual(len(jobs), 26)
        self.assertEqual(seen_urls, [("https://whiteoak.hire.trakstar.com/", None), ("https://whiteoak.hire.trakstar.com/", {"p": 2})])

    @patch("scraper.get")
    def test_aidevboard_follows_total_pages(self, mock_get):
        def fake_get(url, params=None):
            if params["page"] == 1:
                return {"jobs": [{"id": "a1", "company_name": "Acme", "title": "ML Eng"}], "total_pages": 2, "has_next": True}
            return {"jobs": [{"id": "a2", "company_name": "Acme", "title": "AI Eng"}], "total_pages": 2, "has_next": False}

        mock_get.side_effect = fake_get
        jobs = scraper.aidevboard()
        self.assertEqual({j["id"] for j in jobs}, {"aidevboard:a1", "aidevboard:a2"})

    @patch("scraper.body")
    def test_mycareersfuture_partitions_over_10k_without_418(self, mock_body):
        import itertools
        seq = itertools.count(1)

        def fake_body(fn):
            n = next(seq)
            if n == 1:
                return {"total": 12000, "results": [{"uuid": "u0", "title": "Root Job"}]}
            return {"total": 1, "results": [{"uuid": f"u{n}", "title": "Cat Job"}]}

        mock_body.side_effect = fake_body
        jobs = scraper.mycareersfuture()
        self.assertEqual(len(jobs), 43)
        self.assertTrue(all(j["id"].startswith("mycareersfuture:u") for j in jobs))

    @patch.object(scraper.S, "get")
    def test_talentbrew_single_page_total_pages(self, mock_get):
        resp = MagicMock(ok=True, text='<section id="search-results-list" data-total-pages="1"><a href="/job/p/role/99"><h2>Role 99</h2></a></section>')
        mock_get.return_value = resp
        jobs = scraper.talentbrew("jobs.example.com", "Example")
        self.assertEqual([j["id"] for j in jobs], ["talentbrew:jobs.example.com:99"])

    def test_teamtailor_show_more_past_100(self):
        rss_items = "".join(
            f'<item><guid>g{i}</guid><title>Role {i}</title><link>https://career.ex.com/jobs/{i}-role</link></item>'
            for i in range(1, 101)
        )
        rss_xml = f"<rss><channel>{rss_items}</channel></rss>".encode()
        stream_p2 = '<turbo-stream action="append"><template><li><a href="https://career.ex.com/jobs/101-staff-eng">Staff Eng</a><div><span>Eng</span><span>Remote</span></div></li></template></turbo-stream>'

        def fake_get(url, params=None, headers=None, timeout=None):
            if url.endswith("/jobs.rss"):
                return MagicMock(ok=True, content=rss_xml)
            if (params or {}).get("page") == 2:
                return MagicMock(ok=True, text=stream_p2)
            return MagicMock(ok=True, text="")

        with patch.object(scraper.S, "get", side_effect=fake_get):
            jobs = scraper.teamtailor("career.ex.com", "Ex")
        self.assertEqual(len(jobs), 101)
        self.assertEqual(jobs[-1]["id"], "teamtailor:career.ex.com:101")
        self.assertTrue(jobs[-1]["remote"])

    def test_taleo_faceted_search_rest_and_dot_host(self):
        fs_html = "<script>config: { 'fs/FacetedSearchSettings': { queryString: 'portal=8140753014' } }</script>"
        seen_urls = []

        def fake_get(url, timeout=None):
            seen_urls.append(url)
            if "default.ftl" in url:
                return MagicMock(ok=True, url="https://textron.taleo.net/careersection/textron/default.ftl", text=fs_html)
            return MagicMock(ok=True, url=url, text="")

        def fake_post(url, json=None, headers=None, timeout=None):
            seen_urls.append(url)
            return MagicMock(ok=True, json=lambda: {
                "pagingData": {"currentPageNo": 1, "pageSize": 25, "totalCount": 1},
                "requisitionList": [{
                    "jobId": "1546790", "linkedColumn": 0, "locationsColumns": [1],
                    "column": ["Project Manager", '["US-Massachusetts-Wilmington"]'],
                }],
            })

        with patch.object(scraper.S, "get", side_effect=fake_get), patch.object(scraper.S, "post", side_effect=fake_post):
            jobs = scraper.taleo("textron.taleo.net", "Textron")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "taleo:textron.taleo.net:1546790")
        self.assertTrue(all(".taleo.net.taleo.net" not in u for u in seen_urls))

    def test_dover_and_hibob_and_homerun(self):
        def fake_get(url, params=None, headers=None, timeout=None):
            if "careers-page-slug/acme" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {"id": "cid-1"})
            if "/careers-page/cid-1/jobs" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "results": [{"id": "j1", "title": "Founding Engineer", "is_published": True, "workplace_type": "REMOTE",
                                 "locations": [{"location_option": {"display_name": "Remote, US"}}]}],
                    "next": None,
                })
            if "careers.hibob.com/api/job-ad" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "jobAdDetails": [{"id": "b1", "title": "Product Designer", "site": "London", "country": "UK",
                                      "workspaceType": "remote", "description": "<p>Design things</p>", "publishedAt": "2026-12-01T00:00:00Z"}]
                })
            if "feed.homerun.co/acme" in url:
                xml = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>https://acme.homerun.co/jobs/42</id><title>Ops Lead</title><link rel="alternate" href="https://acme.homerun.co/jobs/42"/><location><name>Amsterdam</name></location><type><name>Full-time</name></type><updated>2026-12-01T10:00:00Z</updated><content>Manage ops</content></entry></feed>'
                return MagicMock(ok=True, raise_for_status=lambda: None, content=xml)
            raise AssertionError(f"unexpected url: {url}")

        with patch.object(scraper.S, "get", side_effect=fake_get):
            d_jobs = scraper.dover("acme", "Acme")
            b_jobs = scraper.hibob("acme", "Acme")
            h_jobs = scraper.homerun("acme", "Acme")
        self.assertEqual([j["id"] for j in d_jobs], ["dover:acme:j1"])
        self.assertTrue(d_jobs[0]["remote"])
        self.assertEqual([j["id"] for j in b_jobs], ["hibob:acme:b1"])
        self.assertEqual(b_jobs[0]["country"], "United Kingdom")
        self.assertEqual([j["id"] for j in h_jobs], ["homerun:acme:42"])

    def test_dvinci_traffit_softgarden_keka_gupy(self):
        def fake_get(url, params=None, headers=None, timeout=None):
            if "jobPublication/list.json" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: [
                    {"id": 99, "position": "Java Dev", "jobPublicationURL": "https://acme.dvinci-hr.com/p/99",
                     "jobOpening": {"createdDate": "2026-12-01", "company": {"name": "Acme GmbH"},
                                    "locations": [{"address": {"city": "Berlin"}, "country": {"name": "Germany"}}]}}
                ])
            if "traffit.com/public/an/list/" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: [
                    {"id": 77, "title": "QA Engineer", "city": "Warsaw", "remote": True, "created_at": "2026-12-01"}
                ])
            if "jobs.feed.json" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "results": [{"identifier": "sg1", "title": "Data Analyst", "hiringOrganization": {"name": "Acme AG"},
                                 "jobLocation": [{"address": {"addressLocality": "Munich", "addressCountry": "DE"}}],
                                 "datePosted": "2026-12-01"}]
                })
            if "careerportalinfo" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {"id": "org-1"})
            if "embedjobs/default/active/org-1" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: [
                    {"id": "k1", "title": "Backend Engineer", "jobLocations": [{"city": "Bengaluru", "countryName": "India"}],
                     "departmentName": "Engineering", "jobType": "Full-Time"}
                ])
            if "acme.gupy.io" in url:
                html = '<script id="__NEXT_DATA__" type="application/json">{"props":{"pageProps":{"company":{"name":"Acme BR"},"jobs":[{"id":321,"name":"DevOps","city":"Sao Paulo","country":"Brazil","workplaceType":"remote","publishedDate":"2026-12-01"}]}}}</script>'
                return MagicMock(ok=True, raise_for_status=lambda: None, text=html)
            raise AssertionError(f"unexpected url: {url}")

        with patch.object(scraper.S, "get", side_effect=fake_get):
            self.assertEqual(scraper.dvinci("acme", "Acme")[0]["id"], "dvinci:acme:99")
            self.assertEqual(scraper.traffit("acme", "Acme")[0]["id"], "traffit:acme:77")
            self.assertEqual(scraper.softgarden("acme", "Acme")[0]["id"], "softgarden:acme:sg1")
            self.assertEqual(scraper.keka("acme", "Acme")[0]["id"], "keka:acme:k1")
            self.assertEqual(scraper.gupy("acme", "Acme")[0]["id"], "gupy:acme:321")

    def test_darwinbox_and_tiktok(self):
        def fake_post(url, headers=None, json=None, timeout=None):
            if "darwinbox" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "message": [{"id": "db1", "title": "SRE", "city": "Hyderabad", "country": "India", "is_remote": 0}]
                })
            if "lifeattiktok" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "data": {"count": 1, "job_post_list": [
                        {"id": "tt1", "title": "ML Engineer", "city_info": {"en_name": "San Jose", "parent": {"en_name": "United States"}},
                         "job_category": {"en_name": "R&D"}, "recruit_type": {"en_name": "Regular"}, "publish_time": 1796000000}
                    ]}
                })
            raise AssertionError(f"unexpected post: {url}")

        with patch.object(scraper.S, "post", side_effect=fake_post):
            self.assertEqual(scraper.darwinbox("acme", "Acme")[0]["id"], "darwinbox:acme:db1")
            self.assertEqual(scraper.tiktok("tiktok", "TikTok")[0]["id"], "tiktok:tiktok:tt1")

    def test_new_global_and_regional_feeds(self):
        def fake_get(url, params=None, headers=None, timeout=None):
            if "jobs.workable.com/api/v1/jobs" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "jobs": [{"id": "wm1", "title": "Sales Rep", "company": {"title": "WorldVia"},
                              "location": {"city": "Austin", "countryName": "United States"}, "workplace": "remote"}],
                    "nextPageToken": None,
                })
            if "aws.api.mercor.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "listings": [{"listingId": "m1", "title": "AI Trainer", "location": "Remote", "rateMin": 60, "rateMax": 80, "payRateFrequency": "hourly"}]
                })
            if "seek.com.au" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "data": [{"id": "sk1", "title": "Courier", "advertiser": {"description": "NSW Health"},
                              "locations": [{"label": "Sydney NSW"}], "listingDate": "2026-12-04T00:00:00Z"}]
                })
            if "api.bdjobs.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "data": [{"Jobid": "bd1", "jobTitle": "Software Dev", "companyName": "Acme BD", "location": "Dhaka"}]
                })
            if "python.org/jobs/feed/rss" in url:
                xml = b"<rss><channel><item><title>Python Dev at Acme</title><link>https://www.python.org/jobs/1/</link><pubDate>Thu, 04 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"
                return MagicMock(ok=True, raise_for_status=lambda: None, content=xml)
            if "search_by_date" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "hits": [{"objectID": "999", "title": "Ask HN: Who is hiring? (December 2026)"}]
                })
            if "hn.algolia.com/api/v1/items/999" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "children": [{"id": 1001, "text": "Acme AI | Backend Engineer | San Francisco / Remote<p>Python, Postgres", "created_at": "2026-12-01T16:00:00Z"}]
                })
            raise AssertionError(f"unexpected get: {url}")

        def fake_post(url, headers=None, json=None, timeout=None):
            if "CSEKHVMS53" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "nbHits": 1, "hits": [{"objectID": "wt1", "name": "Data Eng", "slug": "data-eng", "organization": {"name": "Shape It", "slug": "shape-it"},
                                           "offices": [{"city": "Paris", "country": "France"}], "remote": "fulltime", "published_at": "2026-12-04T10:00:00Z"}]
                })
            if "europa.eu/eures" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "jvs": [{"id": "eu1", "title": "Mechanic", "employer": {"name": "PISO"}, "locationMap": {"BE": ["BE242"]}, "creationDate": 1796000000000}]
                })
            if "W6KM1UDIB3" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "nbHits": 1, "hits": [{"objectID": "80k1", "title": "AI Policy Advisor", "company_name": "SecureBio", "url_external": "https://example.org/1", "posted_at": 1796000000}]
                })
            raise AssertionError(f"unexpected post: {url}")

        with patch.object(scraper.S, "get", side_effect=fake_get), patch.object(scraper.S, "post", side_effect=fake_post):
            self.assertEqual(scraper.workable_marketplace()[0]["id"], "workable_marketplace:wm1")
            self.assertEqual(scraper.mercor()[0]["id"], "mercor:m1")
            self.assertEqual(scraper.seek()[0]["id"], "seek:sk1")
            self.assertEqual(scraper.bdjobs()[0]["id"], "bdjobs:bd1")
            self.assertEqual(len(scraper.pythonorg()), 1)
            self.assertEqual(scraper.hnhiring()[0]["id"], "hnhiring:1001")
            self.assertEqual(scraper.welcometothejungle()[0]["id"], "welcometothejungle:wt1")
            self.assertEqual(scraper.eures()[0]["id"], "eures:eu1")
            self.assertEqual(scraper.eightythousandhours()[0]["id"], "eightythousandhours:80k1")

    def test_enterprise_gov_eu_ats_and_jsonld(self):
        ld_html = '<script type="application/ld+json">{"@type":"JobPosting","identifier":{"value":"ld1"},"title":"Cloud Architect","url":"https://careers.acme.com/jobs/ld1","hiringOrganization":{"name":"Acme"},"jobLocation":{"address":{"addressLocality":"Zurich","addressCountry":"CH"}},"datePosted":"2026-12-01","description":"Require 4+ years experience in AWS and Python."}</script>'

        def fake_get(url, params=None, headers=None, timeout=None):
            if "governmentjobs.com" in url:
                return MagicMock(ok=True, text=ld_html if (params or {}).get("page") == 1 else "")
            if "recruitingbypaycor.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text=ld_html)
            if "rexx-recruitment.com" in url or "umantis.com" in url or "talent-soft.com" in url or "careers.acme.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text=ld_html)
            if "varbi.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='<a href="/en/what:job/jobID:88">Security Engineer</a>')
            if "emp.jobylon.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='[{"id": 77, "title": "Frontend Dev", "company": {"name": "Acme"}, "locations": [{"city": "Stockholm"}], "urls": {"ad": "https://emp.jobylon.com/jobs/77"}}]', json=lambda: [{"id": 77, "title": "Frontend Dev", "company": {"name": "Acme"}, "locations": [{"city": "Stockholm"}], "urls": {"ad": "https://emp.jobylon.com/jobs/77"}}])
            if "jobbank.gc.ca" in url:
                html_doc = '<article id="article-jb1"><span class="noctitle">Nurse</span><li class="business">Ottawa Hosp</li><li class="location">Location Ottawa, ON</li></article>'
                return MagicMock(ok=True, text=html_doc if (params or {}).get("page") == 1 else "")
            raise AssertionError(f"unexpected get: {url}")

        def fake_post(url, headers=None, json=None, timeout=None):
            if "ProcessSortAndShowMoreJobs" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "Jobs": {"Job": [{"JobId": "br1", "Questions": [{"QuestionName": "reqid", "Value": "BR100"}, {"QuestionName": "jobtitle", "Value": "Systems Eng"}, {"QuestionName": "location", "Value": "Seattle, WA"}]}]}
                })
            if "LoadSearchResults" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "totalCount": 1, "opportunities": [{"Id": "ukg1", "Title": "Analyst", "Locations": [{"Address": {"City": "Austin", "State": {"Code": "TX"}, "Country": {"Code": "US"}}}]}]
                })
            raise AssertionError(f"unexpected post: {url}")

        with patch.object(scraper.S, "get", side_effect=fake_get), patch.object(scraper.S, "post", side_effect=fake_post):
            self.assertEqual(scraper.brassring("sjobs.brassring.com?partnerid=1&siteid=2", "Acme")[0]["id"], "brassring:sjobs.brassring.com?partnerid=1&siteid=2:BR100")
            self.assertEqual(scraper.neogov("sacramento", "Sacramento")[0]["id"], "neogov:sacramento:ld1")
            self.assertEqual(scraper.ukg("rec.ultipro.com/T/G", "Acme")[0]["id"], "ukg:rec.ultipro.com/T/G:ukg1")
            self.assertEqual(scraper.paycor("123", "Acme")[0]["id"], "paycor:123:ld1")
            self.assertEqual(scraper.rexx("acme", "Acme")[0]["id"], "rexx:acme:ld1")
            self.assertEqual(scraper.varbi("acme", "Acme")[0]["id"], "varbi:acme:88")
            self.assertEqual(scraper.jobylon("acme", "Acme")[0]["id"], "jobylon:acme:77")
            self.assertEqual(scraper.umantis("acme", "Acme")[0]["id"], "umantis:acme:ld1")
            self.assertEqual(scraper.talentsoft("acme", "Acme")[0]["id"], "talentsoft:acme:ld1")
            j_ld = scraper.jsonld("careers.acme.com", "Acme")
            self.assertEqual(j_ld[0]["id"], "jsonld:careers.acme.com:ld1")
            self.assertEqual(j_ld[0]["years"], 4)
            self.assertIn("python", j_ld[0]["skills"])
            self.assertEqual(scraper.jobbankca()[0]["id"], "jobbankca:jb1")

    def test_stealth_feeds_and_hydration_and_discovery(self):
        def fake_stealth(url, params=None, headers=None, timeout=None):
            if "jobs.uber.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {
                    "totalPages": 1, "jobs": [{"id": "ub1", "title": "Staff Eng", "location": {"city": "San Francisco", "countryName": "United States"}}]
                })
            if "builtin.com" in url:
                return MagicMock(ok=True, text='<a data-id="job-card-title" href="/job/backend-eng/12345">Backend Eng</a>' if (params or {}).get("page") == 1 else "")
            if "naukri.com" in url:
                return MagicMock(ok=True, json=lambda: {"jobDetails": [{"jobId": "nk1", "title": "SDE 2", "companyName": "Flipkart", "placeholders": [{"type": "location", "label": "Bengaluru"}]}]})
            if "bayt.com" in url:
                return MagicMock(ok=True, text='<li data-job-id="by1"><h2><a href="/en/job/by1/">PM</a></h2><span class="jb-company">Careem</span></li>' if (params or {}).get("page") == 1 else "")
            if "hellowork.com" in url:
                return MagicMock(ok=True, text='<li data-id-storage-target="item" data-id-storage-item-id="hw1"><a href="/emplois/hw1.html">Dev</a></li>' if (params or {}).get("p") == 1 else "")
            if "google.com/search" in url:
                return MagicMock(ok=True, text='<div data-share-url="https://example.com/g1"><div role="heading">SWE</div><div class="vNEEBe">Google</div><div class="Qk80Jf">Mountain View</div></div>')
            raise AssertionError(f"unexpected stealth_get: {url}")

        with patch.object(scraper, "stealth_get", side_effect=fake_stealth):
            self.assertEqual(scraper.uber()[0]["id"], "uber:ub1")
            self.assertEqual(scraper.builtin()[0]["id"], "builtin:12345")
            self.assertEqual(scraper.naukri()[0]["id"], "naukri:nk1")
            self.assertEqual(scraper.bayt()[0]["id"], "bayt:by1")
            self.assertEqual(scraper.hellowork()[0]["id"], "hellowork:hw1")
            self.assertEqual(scraper.googlejobs()[0]["company"], "Google")

        # Test unseen-only hydration
        j_list = [scraper.job("dover", "dover:acme", "j1", "Acme", "ML Eng", "https://app.dover.com/apply/acme/j1")]
        hydrated = scraper.hydrate_details(j_list, "dover:acme", lambda j: "Requires 5+ years experience in Python and Kubernetes.")
        self.assertEqual(hydrated[0]["years"], 5)
        self.assertIn("python", hydrated[0]["skills"])

        # Test board discovery helper
        import argus.discover
        with patch.object(argus.discover.S, "get", return_value=MagicMock(status_code=200, content=b"<feed></feed>", text="__NEXT_DATA__")):
            self.assertTrue(argus.discover.probe_board("dover", "acme"))
            self.assertTrue(argus.discover.probe_board("homerun", "acme"))

    def test_international_ats_feeds_and_browser_tier(self):
        def fake_get(url, params=None, headers=None, timeout=None):
            if "applitrack.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='<a href="default.aspx?AppliTrackJobId=10">Math Teacher</a>')
            if "greetinghr.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='<script id="__NEXT_DATA__" type="application/json">{"props":{"pageProps":{"dehydratedState":{"queries":[{"state":{"data":[{"id":"g1","title":"PM","place":"Seoul"}]}}]}}}}</script>')
            if "herp.careers" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='<a href="/v1/acme/h1">SWE</a>')
            if "hiringthing.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='<a href="/job/ht1">Designer</a>')
            if "hrmos.co" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='<a href="/pages/acme/jobs/hm1">SRE</a>')
            if "api.ninehire.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: [{"id": "nh1", "title": "QA"}])
            if "onlyfy.jobs" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='<script type="application/ld+json">{"@type":"JobPosting","identifier":"on1","title":"Dev"}</script>')
            if "pandape.infojobs.com.br" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='<a href="/Detail/pd1">Analista</a>')
            if "peopleadmin.com" in url:
                return MagicMock(ok=True, text='<a href="/postings/90">Professor</a>' if (params or {}).get("page") == 1 else "")
            if "open.talentio.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='<a href="/r/1/c/acme/pages/100">Engineer</a>')
            if "wantedly.com/api/v1/projects" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {"data": [{"id": "wl1", "title": "iOS Dev"}]} if (params or {}).get("page") == 1 else {"data": []})
            if "wintalent.cn" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, text='<a href="/job/wt1">Java Dev</a>')
            if "jobs.ch/api" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {"documents": [{"job_id": "jc1", "title": "Architect", "company_name": "SBB"}]} if (params or {}).get("page") == 1 else {"documents": []})
            if "thehub.io" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {"hasNextPage": False, "docs": [{"_id": "th1", "title": "CTO", "company": {"name": "Nordic"}}]})
            if "programathor.com.br" in url:
                return MagicMock(ok=True, text='<a href="/jobs/55"><h3>Fullstack</h3></a>' if (params or {}).get("page") == 1 else "")
            if "brightermonday.co.ke" in url or "jobberman.com" in url:
                return MagicMock(ok=True, text='<a data-cy="listing-title" href="/listings/dev-77">Accountant</a>' if (params or {}).get("page") == 1 else "")
            if "emploitic.com" in url:
                xml = b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://www.emploitic.com/offres/eng-1</loc></url></urlset>'
                return MagicMock(ok=True, raise_for_status=lambda: None, content=xml)
            if "jobs.cz" in url:
                return MagicMock(ok=True, text='<article class="SearchResultCard"><h2><a href="/rpd/88">Tester</a></h2></article>' if (params or {}).get("page") == 1 else "")
            if "google.com/about/careers" in url:
                return MagicMock(ok=True, text='<a href="jobs/results/999">Staff SWE</a>' if (params or {}).get("page") == 1 else "")
            raise AssertionError(f"unexpected get: {url}")

        def fake_stealth(url, params=None, headers=None, timeout=None):
            if "infojobs.net" in url:
                return MagicMock(ok=True, text='<script type="application/ld+json">{"@type":"JobPosting","identifier":"ij1","title":"DevOps"}</script>')
            if "tesla.com" in url:
                return MagicMock(ok=True, text='{"listings":[{"id":"ts1","t":"Autopilot Eng","l":"Palo Alto"}]}', json=lambda: {"listings": [{"id": "ts1", "t": "Autopilot Eng", "l": "Palo Alto"}]})
            if "getmanfred.com" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: [{"id": "mf1", "position": "Rust Dev", "company": {"name": "Manfred"}}])
            if "wanted.co.kr" in url:
                return MagicMock(ok=True, raise_for_status=lambda: None, json=lambda: {"data": [{"id": "wd1", "position": "Backend", "company": {"name": "Kakao"}}]})
            raise AssertionError(f"unexpected stealth: {url}")

        with patch.object(scraper.S, "get", side_effect=fake_get), \
             patch.object(scraper, "stealth_get", side_effect=fake_stealth), \
             patch.object(scraper, "browser_sniff", return_value=[{"data": {"job_search": {"all_jobs": [{"id": "mt1", "title": "Research Scientist", "locations": ["Menlo Park"]}]}}}]), \
             patch.object(scraper, "browser_get", return_value='<script id="__NEXT_DATA__" type="application/json">{"props":{"pageProps":{"apolloState":{"data":{"JobListing:1":{"id":"wf1","title":"Founding Eng","remote":true}}}}}}</script>'):
            self.assertEqual(scraper.applitrack("dist1", "Dist1")[0]["id"], "applitrack:dist1:10")
            self.assertEqual(scraper.greeting("acme", "Acme")[0]["id"], "greeting:acme:g1")
            self.assertEqual(scraper.herp("acme", "Acme")[0]["id"], "herp:acme:h1")
            self.assertEqual(scraper.hiringthing("acme", "Acme")[0]["id"], "hiringthing:acme:ht1")
            self.assertEqual(scraper.hrmos("acme", "Acme")[0]["id"], "hrmos:acme:hm1")
            self.assertEqual(scraper.ninehire("acme", "Acme")[0]["id"], "ninehire:acme:nh1")
            self.assertEqual(scraper.onlyfy("acme", "Acme")[0]["id"], "onlyfy:acme:on1")
            self.assertEqual(scraper.pandape("acme", "Acme")[0]["id"], "pandape:acme:pd1")
            self.assertEqual(scraper.peopleadmin("acme", "Acme")[0]["id"], "peopleadmin:acme:90")
            self.assertEqual(scraper.talentio("acme", "Acme")[0]["id"], "talentio:acme:100")
            self.assertEqual(scraper.wantedly("acme", "Acme")[0]["id"], "wantedly:acme:wl1")
            self.assertEqual(scraper.wintalent("wintalent.cn", "Acme")[0]["id"], "wintalent:wintalent.cn:jobwt1")
            self.assertEqual(scraper.jobsch()[0]["id"], "jobsch:jc1")
            self.assertEqual(scraper.manfred()[0]["id"], "manfred:mf1")
            self.assertEqual(scraper.thehub()[0]["id"], "thehub:th1")
            self.assertEqual(scraper.wanted()[0]["id"], "wanted:wd1")
            self.assertEqual(scraper.programathor()[0]["id"], "programathor:55")
            self.assertEqual(scraper.brightermonday()[0]["id"], "brightermonday:77")
            self.assertEqual(scraper.jobberman()[0]["id"], "jobberman:77")
            self.assertEqual(scraper.emploitic()[0]["id"], "emploitic:eng-1")
            self.assertEqual(scraper.jobs_cz()[0]["id"], "jobs_cz:88")
            self.assertEqual(scraper.infojobs_es()[0]["id"], "infojobs_es:ij1")
            self.assertEqual(scraper.google()[0]["id"], "google:999")
            self.assertEqual(scraper.meta()[0]["id"], "meta:mt1")
            self.assertEqual(scraper.tesla()[0]["id"], "tesla:ts1")
            self.assertEqual(scraper.wellfound()[0]["id"], "wellfound:wf1")

        import argus.discover
        self.assertEqual(argus.discover.parse_cdx_slugs(
            ["io,greenhouse,boards)/stripe/jobs/123 20261201 https://boards.greenhouse.io/stripe/jobs/123",
             "io,greenhouse,boards)/embed/foo 20261201 https://boards.greenhouse.io/embed/foo"],
            "greenhouse",
        ), {"stripe"})

        import tempfile
        from pathlib import Path

        import argus.diagnose
        with tempfile.TemporaryDirectory() as tmp:
            hp = Path(tmp) / "health.json"
            hp.write_text(
                '{"b":"greenhouse:stripe","strikes":0,"last_ok":"2026-12-05"}\n'
                '{"b":"workday:foo","strikes":1,"why":"still running after 3600s"}\n'
                '{"b":"naukri","strikes":1,"why":"429 Too Many Requests"}\n',
                encoding="utf-8",
            )
            s = argus.diagnose.summarize_health(hp)
            self.assertEqual(s["ok"], 1)
            self.assertEqual(s["categories"]["timeout"], 1)
            self.assertEqual(s["categories"]["rate_limit_429"], 1)

        import os

        import argus.client
        with patch.dict(os.environ, {"ARGUS_PROXIES": "http://p1:8080,http://p2:8080"}):
            argus.client._PROXY_CYCLE = None
            self.assertEqual(argus.client.rotate_ip(), "http://p1:8080")
            self.assertEqual(argus.client.rotate_ip(), "http://p2:8080")

        import io
        from contextlib import redirect_stdout

        import argus.storage
        with tempfile.TemporaryDirectory() as tmp:
            jdir = Path(tmp)
            (jdir / "greenhouse_acme.jsonl").write_text('{"id":"greenhouse:acme:1","title":"Eng","closed_at":null}\n{bad json\n', encoding="utf-8")
            buf = io.StringIO()
            with patch("argus.storage.DIR", jdir), redirect_stdout(buf):
                db = argus.storage.load({"greenhouse:acme"})
            self.assertEqual(len(db), 1)
            self.assertIn("json_errors=1", buf.getvalue())

        import argus.consolidate
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data" / "shards" / "shard-0").mkdir(parents=True)
            (root / "data" / "jobs").mkdir(parents=True)
            (root / "data" / "shards" / "shard-0" / "errors.jsonl").write_text('{"ts":"2026-12-05","scope":"workday:x","why":"error: 429"}\n', encoding="utf-8")
            cwd = Path.cwd()
            try:
                os.chdir(root)
                with patch("argus.consolidate.DIR", root / "data" / "jobs"), patch("argus.consolidate.HEALTH", root / "data" / "health.json"):
                    argus.consolidate.consolidate_shards()
                err_txt = (root / "data" / "errors.jsonl").read_text(encoding="utf-8")
                self.assertIn("workday:x", err_txt)
            finally:
                os.chdir(cwd)


if __name__ == "__main__":
    unittest.main()
