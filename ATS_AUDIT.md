# ATS retrieval audit

## December 31 paired results

**91 of 103 provider samples matched on every normalized field with at least one job.** Two differed on repeated full reads, one was empty, five failed during comparison and four had no usable baseline. The [per-provider table](ATS_BASELINES.md) records times, calls, decoded bytes and ID differences for each completed pair. Intervals were 30,811 to 35,571 seconds (8 h 34 min to 9 h 53 min). These observations exceed the six-hour minimum and cannot estimate exact six-hour savings.

- Across 94 completed pairs, 47,420 of 47,462 control records matched exactly. There were 42 missing IDs, 18 extra IDs and no changed fields among shared IDs. The later controls contained 186 additions, 117 edits and 175 removals relative to baseline. Listing disappearance alone does not establish a closure.
- The 91 nonempty matching pairs used 1,108 calls per side and 1,513,280 fewer decoded bytes than the 295,305,552-byte controls (0.51%). Nine matching HTTP 304 responses accounted for 1,512,798 bytes. The rest can reflect response variability. All nine reused collections were unchanged in the controls, so changed-board validation remains limited.
- Across all pairs the candidate used 1,135 calls and 308,430,473 bytes versus 1,138 calls and 309,980,998 bytes. All three fewer calls occurred in a mismatched NEOGOV sample and do not count as savings.
- [Pandapé on GitHub Actions](https://github.com/chandranshB/argus/actions/runs/52899337521) used [the original InfoJobs baseline](https://github.com/chandranshB/argus/actions/runs/52825234365). Both later reads agreed on the same two IDs and all fields, using 35,311 bytes each.

### Discrepancies and retries

Teamtailor returned HTTP 304 on Huel while the unconditional control returned 11 of the previous 15 listings. The candidate would have retained four missing listings. Conditional reuse is now disabled for this provider. Two subsequent unconditional reads matched on all 11 records. The table uses the corrected retest.

BrassRing returned 8 missing and 25 extra IDs on the first pair and 15 missing and 18 extra on repeat, despite 22 calls on each side of the repeat. NEOGOV missed 13 on the first pair and 27 on repeat. On the repeat the candidate stopped after four calls while the control took seven. Both providers already used full traversal without ETags. The results show unstable page coverage. Changes between requests and ordering or pagination instability cannot be separated by this test. The table uses the latest pairs.

Microsoft rejected 1,855 unique IDs against 1,863 advertised. Workday returned HTTP 429. ApplicantPro and iSolved repeatedly returned HTTP 503. NetEase failed without a usable HTTP response. Paycor returned no listings on either read. Fresh public checks also reproduced the four access failures documented below. None of these ten cases establishes parity. No production job files were updated by the benchmark.

## Earlier immediate measurements


One public board per sampled provider. An immediate second GET was sent only when the first response supplied an ETag. Sizes are decoded body bytes excluding headers. Compression and fleet-wide hit rates remain unmeasured.

| Provider | Board | First body | Conditional response | Repeat body |
|---|---|---:|---|---:|
| Greenhouse | 10alabs | 370532 | 304 | 0 |
| Lever | 100ms | 101003 | 304 | 0 |
| Ashby | 0g | 90829 | 304 | 0 |
| Pinpoint | 5starnutrition | 185059 | 304 | 0 |
| Breezy | 021-strategic | 4034 | 304 | 0 |
| Recruitee | bigcartel | 13 | No ETag | Unmeasured |
| Workable | 1-resource-group | 178673 | No ETag | Unmeasured |
| Gem | 11x-ai | 79093 | No ETag | Unmeasured |

Five conditional responses avoided 751457 decoded body bytes and saved zero HTTP requests. A changed collection requires a full read so removals can be reconciled. Run `python audit_ats.py --sample` to repeat. Use `--force-refresh` on scraper runs to ignore stored validators. Shard logs count 304 responses and reused postings.

## Coverage and limitations

The inventory is a static scan of 103 registered functions. 32 have no production boards and use separate audit selections. It lists direct request sites and selected helpers, including fallback paths. It does not establish endpoint completeness or delta support. Run `python audit_ats.py` to regenerate the table. The earlier immediate-repeat experiment used eight live samples. The separate six-hour experiment is described below.

Keep multi-page retrieval until a provider supplies a complete change stream with removals or a validator covering every page. Test late-page updates, deletions, duplicate pages and response truncation against full snapshots before enabling incremental retrieval. Capped feeds and disappearing postings between scheduled runs remain gaps. Dover uses the public listing only because its detail endpoint returned HTTP 401. Description-only edits cannot be verified.

## GitHub Actions network checks

[The first hosted run](https://github.com/chandranshB/argus/actions/runs/52824322435) repeated local connectivity failures. [The second run](https://github.com/chandranshB/argus/actions/runs/52824779012) tested alternate boards and the direct Pandapé listing page. The matrix was intentionally allowed to finish each provider independently. Individual failures leave the overall workflow red.

| Provider | Observed result |
|---|---|
| iCIMS | CAMRIS, Peraton and Community Bank failed DNS resolution. [The provider reported taking its systems offline on December 17](https://www.icims.com/wp-content/uploads/2026/12/ICIMS-Customer-FAQs-updated-Dec-28-at-8pm-ET.pdf). No live comparison was possible. |
| Jibe | PepsiCo and Costco timed out while connecting. FedEx returned HTTP 403. The cause remains unconfirmed. |
| Darwinbox | Gravita, Emcure, S H Kelkar and Lighthouse returned HTTP 403 across the initial and subsequent checks. The [paginated request](https://github.com/chandranshB/argus/actions/runs/52825234365) also failed. |
| Wantedly | The public pages and API requests for Wantedly, Mercari and freee returned HTTP 403. Company IDs remain unverified. |
| Pandapé | The old ListVacancies request returned 404. The direct Vacancies page returned two distinct InfoJobs listings. Two immediate full parses agreed on every normalized field. The local machine received HTTP 403. |

The Pandapé baseline is stored in the control-pandape artifact of run 52825234365. For a hosted comparison, dispatch ATS network controls with the provider and the earlier baseline run ID after six hours. The run uses a read-only token and retains public job observations for seven days. A fresh baseline can be collected by leaving the run ID blank. Check the artifact status and changes independently of the workflow status. Two matching reads of one parser cannot establish that an employer published no other vacancies.

## Six-hour experiment

See [the per-provider baseline table](ATS_BASELINES.md). Each configured provider has one selected board. Some failed or empty samples were retried with another configured board. Baseline selection favors a nonempty stored file around 12 KB, or 3 KB on Workday. This sample cannot estimate fleet-wide savings.

Run the following from the repository root with the project dependencies installed, including cryptography for Moka.

1. Run `python benchmark_ats.py baseline` to fill missing samples. Existing baseline files are retained.
2. Run `python benchmark_ats.py compare` at least six hours later. The runner checks each board separately and skips any board that is still too early. Rerun to fill pending boards.
3. Run `python report_ats.py` to print the status table. Raw results stay under the ignored scratch/ats-six-hour directory. No production job or health files are written.

The control uses the same crawler with conditional requests disabled. Field-by-field comparisons ignore list order between jobs. Report differences separately from observed changes. Sequential reads can disagree if a posting changes between them. The runner uses ordinary HTTP with no browser or proxy rotation. Unrecovered HTTP errors invalidate the sample. Request counts exclude redirects and retries inside the transport adapter. Stored validators do not count as savings until a conditional read actually succeeds.

### Accuracy findings

- JOIN moved listings to island-page-data. The original parser returned zero on tuev-seminare. The corrected parser recovered all nine advertised jobs over two public pages and checks the total before accepting the board.
- Y Combinator returned jobPostings directly under props on hylight. Reading that field recovered 11 jobs from a previously empty result.
- Hireology now handles missing employment type and checks the final unique count. SmartRecruiters and Hireology only retain validators when page one contains all advertised rows. Teamtailor always refreshes its RSS feed after the paired test exposed stale results.
- Moka returned zero without the cryptography dependency. The same board returned 55 postings with the dependency installed.

## Additional employer samples

The [audit-only selections](audit_boards.json) supplement companies.json without changing production coverage. The [baseline table](ATS_BASELINES.md) reports all attempts. These employer sources were checked individually. The generic JSON-LD sample is one posting from the Softgarden board. UKG overlaps the existing UltiPro tenant. Do not add these counts together as unique openings.

| Provider | Employer source | Baseline scope |
|---|---|---|
| dover | [ko-br](https://jobs.dover.com/ko-br) | Nonempty sample |
| traffit | [StratsLab](https://stratslab.traffit.com/career/) | Nonempty sample |
| dvinci | [Kreiskliniken Reutlingen](https://kreiskliniken-reutlingen-karriere.dvinci-hr.com/de/jobs) | Nonempty sample |
| softgarden | [Bäcker Bachmeier](https://bachmeier.career.softgarden.de/) | Nonempty sample |
| darwinbox | [Gravita Group](https://gravita.darwinbox.in/ms/candidate/careers) | Listing API returned 403 |
| keka | [University Living](https://universityliving.keka.com/careers/api/embedjobs/293c29ff-14fe-497b-a04a-a8e67ed0ed81) | Nonempty sample |
| gupy | [Youcom](https://youcom.gupy.io/) | Nonempty sample |
| tiktok | [TikTok](https://lifeattiktok.com/) | Nonempty sample |
| ukg | [Security National Bank](https://recruiting2.ultipro.com/sec1007scnc/JobBoard/6c5645ab-257e-4ebc-94b5-e7ca5dcc66ec/) | Same employer as UltiPro control |
| neogov | [City of Seattle](https://www.governmentjobs.com/careers/seattle) | Nonempty sample |
| hrmos | [BizReach](https://hrmos.co/pages/hrmos/jobs) | Nonempty sample |
| varbi | [Stockholm University](https://su.varbi.com/en/) | Nonempty sample |
| homerun | [Homerun](https://homerun.homerun.co/) | Nonempty sample |
| brassring | [Infosys](https://sjobs.brassring.com/tgnewui/search/home/homewithpreload?partnerid=25633&siteid=5439) | Nonempty sample |
| rexx | [Hauraton](https://hauraton-portal.rexx-recruitment.com/) | Nonempty sample |
| jobylon | [Jobylon](https://www.jobylon.com/careers) | Nonempty sample |
| talentsoft | [ALTEN](https://alten-career.talent-soft.com/stelle/stellenliste.aspx?showSearchUrl=1) | Nonempty sample |
| hiringthing | [Snail Games USA](https://snail-games-usa-inc.hiringthing.com/) | Nonempty sample |
| ninehire | [Delivus](https://delivus.ninehire.site/recruit) | Nonempty sample |
| onlyfy | [MEYLE AG](https://meyle-ag.onlyfy.jobs/en) | Nonempty sample |
| pandape | [InfoJobs](https://infojobs.pandape.infojobs.com.br/Vacancies) | Two listings on GitHub Actions |
| talentio | [talentbook](https://open.talentio.com/r/1/c/talentbook/homes/2041) | Nonempty sample |
| wintalent | [China Resources Bank](https://crc.wintalent.cn/wt/crcbank/mobweb/v8/position/list?brandCode=1&recruitType=1&request_locale=en) | Nonempty sample |
| herp | [HERP](https://herp.careers/v1/herpinc) | Nonempty sample |
| peopleadmin | [University of Portland](https://uportland.peopleadmin.com/postings/search) | Nonempty sample |
| applitrack | [Intermediate School District 917](https://www.applitrack.com/isd917/OnlineApp/JobPostings/view.asp?all=1&embed=1) | Nonempty sample |
| wantedly | [Wantedly](https://www.wantedly.com/companies/wantedly/projects) | HTTP 403, company ID unverified |
| jsonld | [Bachmeier](https://bachmeier.career.softgarden.de/jobs/62191814/Thekenkraft-m-w-d-Teilzeit-Vollzeit-in-Bad-F%C3%BCssing/) | One posting only |
| hibob | [HiBob](https://hibob-e360.careers.hibob.com/) | Nonempty sample |
| umantis | [VP Bank](https://recruitingapp-2813.umantis.com/Jobs/All) | Nonempty sample |
| greeting | [Doodlin](https://www.doodlin.co.kr/ko/career) | Nonempty sample |
| paycor | [Allied Benefit Systems](https://recruitingbypaycor.com/career/CareerHome.action?clientId=8a7883c684c013150184e3fff5d20e11) | Employer explicitly reported no open jobs |

### Previously failed providers

- Microsoft returned 1,857 distinct listings over 187 requests after serialized pagination. The crawler now checks the unique count against the total on the same run. The baseline predates this guard.
- Workday returned five openings on 3i after two throttled attempts. The meter retains the cost of every attempt. Only a successful final response for each request and a matching unique listing count qualify for this exception. A failed partition now fails the board.
- The CAMRIS iCIMS host failed DNS resolution. PepsiCo's Jibe endpoint timed out. Failed requests now propagate to the scraper's failure handling, preserving prior listings.
- The initial local count of 5,371 rows across 28 nonempty new samples measures parsed rows before deduplication. A six-hour comparison is still required. Some parsers can share blind spots with their full controls.


## Registry
| ATS | Boards | Request sites (static) | Strategy |
|---|---:|---|---|
| greenhouse | 9224 | get | Revalidate via ETag only for complete collections |
| lever | 3883 | get | Revalidate via ETag only for complete collections |
| ashby | 5598 | get | Revalidate via ETag only for complete collections |
| smartrecruiters | 5693 | get | Revalidate via ETag only for complete collections |
| workday | 7732 | pmap, S.post, stealth_post | Capped source, absence inconclusive |
| microsoft | 1 | pcsx | Keep traversal |
| eightfold | 13 | pcsx | Capped source, absence inconclusive |
| amazon | 1 | pmap, get, get | Keep parallel page or detail reads |
| apple | 1 | S.get, pmap, S.post | Capped source, absence inconclusive |
| teamtailor | 19 | S.get, S.get | Always refresh RSS and overflow pages |
| personio | 5486 | collection_get | Revalidate via ETag only for complete collections |
| recruitee | 8 | get | Full JSON read |
| oracle | 917 | get, pmap, pmap, pmap | Capped source, absence inconclusive |
| workable | 88 | get | Full JSON read |
| phenom | 24 | pmap, pmap, pmap, pmap, S.post | Capped source, absence inconclusive |
| pinpoint | 548 | get | Revalidate via ETag only for complete collections |
| breezy | 2529 | get | Revalidate via ETag only for complete collections |
| bamboohr | 8390 | get | Validate feed structure before accepting zero jobs |
| rippling | 2616 | S.get, S.get | Keep traversal |
| join | 16692 | S.get, S.get, S.post | Read public listing pages and verify unique count |
| adp | 10582 | get, stealth_get | Keep loop, verify termination and completeness |
| jazzhr | 4789 | collection_get | Revalidate via ETag only for complete collections |
| jobvite | 558 | S.get, S.get | Keep loop, verify termination and completeness |
| trakstar_hire | 1498 | S.get | Keep loop, verify termination and completeness |
| jobscore | 220 | collection_get | Revalidate via ETag only for complete collections |
| zoho | 4254 | collection_get | Revalidate via ETag only for complete collections |
| icims | 1744 | S.get | Keep loop, verify termination and completeness |
| ultipro | 3216 | S.post | Keep loop, verify termination and completeness |
| dayforce | 1785 | get, stealth_get, S.get, S.get | Keep traversal |
| paylocity | 6215 | get, S.get | Keep traversal |
| paycom | 6471 | S.get, S.post | Keep loop, verify termination and completeness |
| applicantpro | 2429 | _applicantpro_like | Keep traversal |
| isolved | 3174 | _applicantpro_like | Keep traversal |
| betterteam | 3491 | collection_get | Revalidate via ETag only for complete collections |
| gohire | 1998 | S.get, S.get | Keep loop, verify termination and completeness |
| freshteam | 884 | S.get | Keep loop, verify termination and completeness |
| gem | 1804 | get | Full JSON read |
| recooty | 144 | collection_get | Revalidate via ETag only for complete collections |
| csod | 459 | S.get, S.post | Keep loop, verify termination and completeness |
| taleo | 17 | S.get, S.get, S.post, S.post | Keep loop, verify termination and completeness |
| bullhorn | 4 | S.get | Keep loop, verify termination and completeness |
| successfactors | 17 | S.get, S.get | Keep loop, verify termination and completeness |
| avature | 5 | S.get | Keep loop, verify termination and completeness |
| recruiterflow | 4 | S.get | Keep traversal |
| manatal | 2 | S.get | Keep loop, verify termination and completeness |
| loxo | 1 | collection_get | Revalidate via ETag only for complete collections |
| careerplug | 9 | S.get | Keep loop, verify termination and completeness |
| comeet | 8 | S.get | Keep traversal |
| crelate | 4 | S.get | Keep traversal |
| clearcompany | 2 | get | Keep traversal |
| pageup | 28 | S.get, S.get | Keep loop, verify termination and completeness |
| catsone | 1 | S.get | Keep traversal |
| talentlyft | 1 | S.get | Keep loop, verify termination and completeness |
| jobadder | 4 | S.get | Keep traversal |
| jobsoid | 1 | S.get | Keep traversal |
| tribepad | 1 | S.get | Keep loop, verify termination and completeness |
| applicantstack | 4 | S.get | Keep traversal |
| factorial | 1 | S.get, S.get | Keep traversal |
| hireology | 2108 | get | Revalidate via ETag only for complete collections |
| feishu | 77 | S.get, S.post | Keep loop, verify termination and completeness |
| moka | 81 | S.post | Keep loop, verify termination and completeness |
| beisen | 5 | S.post | Keep loop, verify termination and completeness |
| tencent | 1 | get | Keep loop, verify termination and completeness |
| bytedance | 1 | S.post | Keep loop, verify termination and completeness |
| netease | 1 | S.post | Keep loop, verify termination and completeness |
| jd | 1 | S.post | Keep loop, verify termination and completeness |
| unitree | 1 | get | Keep traversal |
| baidu | 1 | S.post | Keep loop, verify termination and completeness |
| yc | 1472 | S.get, S.get | Keep traversal |
| jibe | 1 | S.get | Keep loop, verify termination and completeness |
| talentbrew | 3 | S.get, S.get, S.get | Capped source, absence inconclusive |
| dover | 0 | get, get | Check detail freshness separately |
| hibob | 0 | get | Full JSON read |
| homerun | 0 | S.get | Keep traversal |
| dvinci | 0 | get | Full JSON read |
| traffit | 0 | get | Keep loop, verify termination and completeness |
| softgarden | 0 | get | Revalidate via ETag only for complete collections |
| darwinbox | 0 | S.post | Keep traversal |
| keka | 0 | get, get | Keep traversal |
| gupy | 0 | collection_get | Revalidate via ETag only for complete collections |
| tiktok | 0 | S.post | Keep loop, verify termination and completeness |
| brassring | 0 | S.post | Keep loop, verify termination and completeness |
| neogov | 0 | S.get | Keep loop, verify termination and completeness |
| ukg | 0 | S.post | Keep loop, verify termination and completeness |
| paycor | 0 | collection_get | Revalidate via ETag only for complete collections |
| rexx | 0 | S.get | Keep traversal |
| varbi | 0 | S.get | Keep traversal |
| jobylon | 0 | collection_get, collection_get | Revalidate via ETag only for complete collections |
| umantis | 0 | S.get | Keep traversal |
| talentsoft | 0 | S.get, S.get | Keep loop, verify termination and completeness |
| jsonld | 0 | collection_get | Revalidate via ETag only for complete collections |
| applitrack | 0 | S.get | Keep traversal |
| greeting | 0 | S.get, S.get | Keep traversal |
| herp | 0 | S.get | Keep traversal |
| hiringthing | 0 | collection_get | Revalidate via ETag only for complete collections |
| hrmos | 0 | S.get | Keep traversal |
| ninehire | 0 | get, S.get | Full JSON read |
| onlyfy | 0 | S.get | Keep traversal |
| pandape | 0 | S.get, S.get | Keep traversal |
| peopleadmin | 0 | S.get | Keep loop, verify termination and completeness |
| talentio | 0 | collection_get | Revalidate via ETag only for complete collections |
| wantedly | 0 | get | Keep loop, verify termination and completeness |
| wintalent | 0 | S.get, S.get | Keep loop, verify termination and completeness |
