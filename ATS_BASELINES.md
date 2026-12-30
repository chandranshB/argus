# Paired ATS benchmark

One selected board per configured provider. A baseline records normalized postings, application-level HTTP calls and decoded body bytes. An ETag means the next run can try revalidation. It does not establish savings. An empty baseline is inconclusive unless the employer explicitly confirms it. Fixture names refer to tests/test_new_crawlers.py.

The second pass runs no sooner than six hours after each baseline. It compares every normalized field against an unconditional crawl of that board. A removal is an ID missing from the control relative to baseline. A matching control cannot detect omissions shared by both reads, and capped feeds may omit open jobs.

| ATS | Board or fixture | Jobs | Calls | Body bytes | ETag stored | Status |
|---|---|---:|---:|---:|---|---|
| greenhouse | jobsatphamily | 25 | 1 | 361830 | Yes | Awaiting comparison |
| lever | telligen | 9 | 1 | 119488 | Yes | Awaiting comparison |
| ashby | distyl | 25 | 1 | 370127 | Yes | Awaiting comparison |
| smartrecruiters | Assent | 17 | 1 | 23819 | Yes | Awaiting comparison |
| workday | 3i.wd103.myworkdayjobs.com/intern_career | 5 | 3 | 58425 | No | Awaiting comparison (2 recovered 429s) |
| microsoft | microsoft.com | 1857 | 187 | 4077752 | No | Awaiting comparison |
| eightfold | whirlpool.eightfold.ai/whirlpool.com | 236 | 24 | 195349 | No | Awaiting comparison |
| amazon | jobs | 20373 | 222 | 188526810 | No | Awaiting comparison |
| apple | apple | 5316 | 340 | 11643219 | No | Awaiting comparison |
| teamtailor | huel | 15 | 1 | 143149 | Yes | Awaiting comparison |
| personio | kinderhut | 27 | 1 | 287372 | Yes | Awaiting comparison |
| recruitee | bitfinex | 9 | 1 | 304849 | No | Awaiting comparison |
| oracle | fa-exox-saasfaprod1.fa.ocs.oraclecloud.com/CX | 42 | 1 | 100514 | No | Awaiting comparison |
| workable | tutoredbyteachers | 19 | 1 | 83691 | No | Awaiting comparison |
| phenom | careers.southwestair.com | 34 | 1 | 106250 | No | Awaiting comparison |
| pinpoint | migso-pcubed | 21 | 1 | 181498 | Yes | Awaiting comparison |
| breezy | advanced-nursing-concepts-llc | 17 | 1 | 21900 | Yes | Awaiting comparison |
| bamboohr | jrandco | 46 | 1 | 15635 | No | Awaiting comparison |
| rippling | north-point-hospitality | 18 | 1 | 12363 | No | Awaiting comparison |
| join | tuev-seminare | 9 | 2 | 293580 | No | Awaiting comparison |
| adp | 4c94dc48-a723-4e7d-b89f-fdea125cb3da | 20 | 1 | 42184 | No | Awaiting comparison |
| jazzhr | comfortkeepersvictoria | 14 | 1 | 105853 | No | Awaiting comparison |
| jobvite | internetbrands | 44 | 1 | 70207 | No | Awaiting comparison |
| trakstar_hire | exotel | 38 | 2 | 262198 | No | Awaiting comparison |
| jobscore | roanokecollege | 18 | 1 | 140381 | Yes | Awaiting comparison |
| zoho | africanmanagers.zohorecruit.com | 22 | 1 | 858705 | No | Awaiting comparison |
| icims | careers-camris.icims.com | - | - | - | - | DNS failure |
| ultipro | sec1007scnc/jobboard/6c5645ab-257e-4ebc-94b5-e7ca5dcc66ec | 21 | 1 | 43254 | No | Awaiting comparison |
| dayforce | farrow/candidateportal | 7 | 1 | 30595 | No | Awaiting comparison |
| paylocity | 251f13f5-5837-4403-bb96-0ef14fb8c041 | 23 | 1 | 37979 | No | Awaiting comparison |
| paycom | B4C156E8B3D7C8CB8466A651DF09D472 | 33 | 2 | 247770 | No | Awaiting comparison |
| applicantpro | opc | 21 | 2 | 34419 | No | Awaiting comparison |
| isolved | peaden | 36 | 2 | 46962 | No | Awaiting comparison |
| betterteam | river-edge.betterteam.com | 39 | 1 | 37314 | No | Awaiting comparison |
| gohire | jRWvpJls | 39 | 4 | 93078 | No | Awaiting comparison |
| freshteam | psgsonscharities | 68 | 1 | 157271 | No | Awaiting comparison |
| gem | instrumental-inc- | 31 | 1 | 421693 | No | Awaiting comparison |
| recooty | appjaxx | 41 | 1 | 289209 | No | Awaiting comparison |
| csod | juniatalent | 15 | 7 | 10667 | No | Awaiting comparison |
| taleo | dddsystems | 16 | 3 | 57744 | No | Awaiting comparison |
| bullhorn | 41/DJVM1 | 56 | 1 | 341141 | No | Awaiting comparison |
| successfactors | careers.aflac.com | 40 | 3 | 223850 | No | Awaiting comparison |
| avature | bloomberg | 269 | 24 | 2324402 | No | Awaiting comparison |
| recruiterflow | scaleup-jobopportunities | 10 | 1 | 48884 | No | Awaiting comparison |
| manatal | manatal | 32 | 1 | 213171 | No | Awaiting comparison |
| loxo | loxo | 7 | 1 | 25623 | Yes | Awaiting comparison |
| careerplug | take5oilchange | 38 | 2 | 199249 | No | Awaiting comparison |
| comeet | 59.004/954414C02550414C4AA01BFC12A81BFC2550 | 19 | 1 | 30603 | No | Awaiting comparison |
| crelate | enhancerecruiting | 32 | 1 | 122646 | No | Awaiting comparison |
| clearcompany | cf48ff22-f52b-3490-d624-b98f50812821 | 2 | 1 | 13710 | No | Awaiting comparison |
| pageup | 887 | 5 | 1 | 13103 | No | Awaiting comparison |
| catsone | brainsworkgroup | 29 | 1 | 91367 | No | Awaiting comparison |
| talentlyft | bornfight | 4 | 1 | 1085 | No | Awaiting comparison |
| jobadder | 84381/eq8-recruit | 7 | 1 | 18129 | No | Awaiting comparison |
| jobsoid | demo | 10 | 1 | 45507 | No | Awaiting comparison |
| tribepad | twinkl | 14 | 2 | 138075 | No | Awaiting comparison |
| applicantstack | intellectsolutions | 20 | 1 | 17144 | No | Awaiting comparison |
| factorial | shippypro | 3 | 1 | 31762 | No | Awaiting comparison |
| hireology | donbeyerautogroup | 37 | 1 | 174971 | Yes | Awaiting comparison |
| feishu | zeron.jobs.feishu.cn | 34 | 2 | 289251 | No | Awaiting comparison |
| moka | biren/44726 | 55 | 2 | 39944 | No | Awaiting comparison |
| beisen | sany | 36 | 1 | 109332 | No | Awaiting comparison |
| tencent | tencent | 1880 | 19 | 3197377 | No | Awaiting comparison |
| bytedance | bytedance | 9297 | 186 | 49497753 | No | Awaiting comparison |
| netease | netease | 2344 | 24 | 3926201 | No | Awaiting comparison |
| jd | jd | 1071 | 22 | 2245777 | No | Awaiting comparison |
| unitree | unitree | 27 | 1 | 43598 | No | Awaiting comparison |
| baidu | baidu | 2194 | 110 | 3633036 | No | Awaiting comparison |
| yc | hylight | 11 | 2 | 191900 | No | Awaiting comparison |
| jibe | www.pepsicojobs.com | - | - | - | - | Request failed without a response |
| talentbrew | jobs.pge.com | 92 | 7 | 4189092 | No | Awaiting comparison |
| dover | ko-br | 4 | 2 | 3902 | No | Awaiting comparison |
| hibob | hibob-e360 | 98 | 1 | 782321 | No | Awaiting comparison |
| homerun | homerun | 3 | 1 | 20847 | No | Awaiting comparison |
| dvinci | kreiskliniken-reutlingen-karriere | 59 | 1 | 1131022 | No | Awaiting comparison |
| traffit | stratslab | 4 | 1 | 37756 | No | Awaiting comparison |
| softgarden | bachmeier | 59 | 1 | 189362 | Yes | Awaiting comparison |
| darwinbox | gravita | - | - | - | - | HTTP 403 |
| keka | universityliving/293c29ff-14fe-497b-a04a-a8e67ed0ed81 | 14 | 1 | 78240 | No | Awaiting comparison |
| gupy | youcom | 66 | 1 | 369391 | Yes | Awaiting comparison |
| tiktok | tiktok | 3539 | 36 | 15902038 | No | Awaiting comparison |
| brassring | sjobs.brassring.com?partnerid=25633&siteid=5439 | 1019 | 22 | 14149917 | No | Awaiting comparison |
| neogov | seattle | 48 | 7 | 426421 | No | Awaiting comparison |
| ukg | recruiting2.ultipro.com/sec1007scnc/6c5645ab-257e-4ebc-94b5-e7ca5dcc66ec | 21 | 1 | 43254 | No | Awaiting comparison |
| paycor | 8a7883c684c013150184e3fff5d20e11 | 0 | 1 | 29016 | Yes | Employer confirms no openings |
| rexx | hauraton-portal | 7 | 1 | 20826 | No | Awaiting comparison |
| varbi | su | 32 | 1 | 145572 | No | Awaiting comparison |
| jobylon | company/6 | 1 | 1 | 6383 | Yes | Awaiting comparison |
| umantis | recruitingapp-2813 | 8 | 1 | 79664 | No | Awaiting comparison |
| talentsoft | alten-career.talent-soft.com/stelle/stellenliste.aspx?showSearchUrl=1 | 97 | 10 | 732389 | No | Awaiting comparison |
| jsonld | bachmeier.career.softgarden.de/jobs/62191814/Thekenkraft-m-w-d-Teilzeit-Vollzeit-in-Bad-F%C3%BCssing/ | 1 | 1 | 235263 | Yes | Awaiting comparison |
| applitrack | isd917 | 30 | 1 | 499914 | No | Awaiting comparison |
| greeting | www.doodlin.co.kr/ko/career | 4 | 1 | 147690 | No | Awaiting comparison |
| herp | herpinc | 65 | 1 | 543587 | No | Awaiting comparison |
| hiringthing | snail-games-usa-inc | 4 | 1 | 14075 | Yes | Awaiting comparison |
| hrmos | hrmos | 74 | 1 | 396220 | No | Awaiting comparison |
| ninehire | delivus | 3 | 2 | 223934 | No | Awaiting comparison |
| onlyfy | meyle-ag | 10 | 1 | 60584 | No | Awaiting comparison |
| pandape | infojobs | 2 | 1 | 35311 | No | Hosted immediate reads matched, six-hour check pending |
| peopleadmin | uportland | 82 | 4 | 273485 | No | Awaiting comparison |
| talentio | talentbook/2041 | 1 | 1 | 34279 | Yes | Awaiting comparison |
| wantedly | wantedly | - | - | - | - | HTTP 403 |
| wintalent | crc.wintalent.cn/wt/crcbank/mobweb/v8/position/list?brandCode=1&recruitType=1&request_locale=en | 18 | 2 | 181946 | No | Awaiting comparison |
