# Paired ATS benchmark

One selected board per configured provider. A baseline records normalized postings, application-level HTTP calls and decoded body bytes. An ETag means the next run can try revalidation. It does not establish savings. An empty baseline is inconclusive unless the employer explicitly confirms it. Fixture names refer to tests/test_new_crawlers.py.

The second pass runs no sooner than six hours after each baseline. It compares every normalized field against an unconditional crawl of that board. A removal is an ID missing from the control relative to baseline. A matching control cannot detect omissions shared by both reads, and capped feeds may omit open jobs.

| ATS | Board or fixture | Jobs | Calls | Body bytes | ETag stored | Status |
|---|---|---:|---:|---:|---|---|
| greenhouse | jobsatphamily | 25 | 1 | 361830 | Yes | equal |
| lever | telligen | 9 | 1 | 119488 | Yes | equal |
| ashby | distyl | 25 | 1 | 370127 | Yes | equal |
| smartrecruiters | Assent | 17 | 1 | 23819 | Yes | equal |
| workday | 3i.wd103.myworkdayjobs.com/intern_career | 5 | 3 | 58425 | No | Failed: requests.exceptions.HTTPError: 429 Client Error: Too Many Requests |
| microsoft | microsoft.com | 1857 | 187 | 4077752 | No | Failed: ValueError: Incomplete microsoft collection: got 1855 of 1863 |
| eightfold | whirlpool.eightfold.ai/whirlpool.com | 236 | 24 | 195349 | No | equal |
| amazon | jobs | 20373 | 222 | 188526810 | No | equal |
| apple | apple | 5316 | 340 | 11643219 | No | equal |
| teamtailor | huel | 15 | 1 | 143149 | Yes | equal (retest, see ATS_AUDIT.md) |
| personio | kinderhut | 27 | 1 | 287372 | Yes | equal |
| recruitee | bitfinex | 9 | 1 | 304849 | No | equal |
| oracle | fa-exox-saasfaprod1.fa.ocs.oraclecloud.com/CX | 42 | 1 | 100514 | No | equal |
| workable | tutoredbyteachers | 19 | 1 | 83691 | No | equal |
| phenom | careers.southwestair.com | 34 | 1 | 106250 | No | equal |
| pinpoint | migso-pcubed | 21 | 1 | 181498 | Yes | equal |
| breezy | advanced-nursing-concepts-llc | 17 | 1 | 21900 | Yes | equal |
| bamboohr | jrandco | 46 | 1 | 15635 | No | equal |
| rippling | north-point-hospitality | 18 | 1 | 12363 | No | equal |
| join | tuev-seminare | 9 | 2 | 293580 | No | equal |
| adp | 4c94dc48-a723-4e7d-b89f-fdea125cb3da | 20 | 1 | 42184 | No | equal |
| jazzhr | comfortkeepersvictoria | 14 | 1 | 105853 | No | equal |
| jobvite | internetbrands | 44 | 1 | 70207 | No | equal |
| trakstar_hire | exotel | 38 | 2 | 262198 | No | equal |
| jobscore | roanokecollege | 18 | 1 | 140381 | Yes | equal |
| zoho | africanmanagers.zohorecruit.com | 22 | 1 | 858705 | No | equal |
| icims | careers-camris.icims.com | - | - | - | - | DNS failure |
| ultipro | sec1007scnc/jobboard/6c5645ab-257e-4ebc-94b5-e7ca5dcc66ec | 21 | 1 | 43254 | No | equal |
| dayforce | farrow/candidateportal | 7 | 1 | 30595 | No | equal |
| paylocity | 251f13f5-5837-4403-bb96-0ef14fb8c041 | 23 | 1 | 37979 | No | equal |
| paycom | B4C156E8B3D7C8CB8466A651DF09D472 | 33 | 2 | 247770 | No | equal |
| applicantpro | opc | 21 | 2 | 34419 | No | Failed: requests.exceptions.RetryError: HTTPSConnectionPool(host='opc.applicantpro.com', port=443) |
| isolved | peaden | 36 | 2 | 46962 | No | Failed: requests.exceptions.RetryError: HTTPSConnectionPool(host='peaden.isolvedhire.com', port=44 |
| betterteam | river-edge.betterteam.com | 39 | 1 | 37314 | No | equal |
| gohire | jRWvpJls | 39 | 4 | 93078 | No | equal |
| freshteam | psgsonscharities | 68 | 1 | 157271 | No | equal |
| gem | instrumental-inc- | 31 | 1 | 421693 | No | equal |
| recooty | appjaxx | 41 | 1 | 289209 | No | equal |
| csod | juniatalent | 15 | 7 | 10667 | No | equal |
| taleo | dddsystems | 16 | 3 | 57744 | No | equal |
| bullhorn | 41/DJVM1 | 56 | 1 | 341141 | No | equal |
| successfactors | careers.aflac.com | 40 | 3 | 223850 | No | equal |
| avature | bloomberg | 269 | 24 | 2324402 | No | equal |
| recruiterflow | scaleup-jobopportunities | 10 | 1 | 48884 | No | equal |
| manatal | manatal | 32 | 1 | 213171 | No | equal |
| loxo | loxo | 7 | 1 | 25623 | Yes | equal |
| careerplug | take5oilchange | 38 | 2 | 199249 | No | equal |
| comeet | 59.004/954414C02550414C4AA01BFC12A81BFC2550 | 19 | 1 | 30603 | No | equal |
| crelate | enhancerecruiting | 32 | 1 | 122646 | No | equal |
| clearcompany | cf48ff22-f52b-3490-d624-b98f50812821 | 2 | 1 | 13710 | No | equal |
| pageup | 887 | 5 | 1 | 13103 | No | equal |
| catsone | brainsworkgroup | 29 | 1 | 91367 | No | equal |
| talentlyft | bornfight | 4 | 1 | 1085 | No | equal |
| jobadder | 84381/eq8-recruit | 7 | 1 | 18129 | No | equal |
| jobsoid | demo | 10 | 1 | 45507 | No | equal |
| tribepad | twinkl | 14 | 2 | 138075 | No | equal |
| applicantstack | intellectsolutions | 20 | 1 | 17144 | No | equal |
| factorial | shippypro | 3 | 1 | 31762 | No | equal |
| hireology | donbeyerautogroup | 37 | 1 | 174971 | Yes | equal |
| feishu | zeron.jobs.feishu.cn | 34 | 2 | 289251 | No | equal |
| moka | biren/44726 | 55 | 2 | 39944 | No | equal |
| beisen | sany | 36 | 1 | 109332 | No | equal |
| tencent | tencent | 1880 | 19 | 3197377 | No | equal |
| bytedance | bytedance | 9297 | 186 | 49497753 | No | equal |
| netease | netease | 2344 | 24 | 3926201 | No | Failed: ValueError: unverified requests [0] |
| jd | jd | 1071 | 22 | 2245777 | No | equal |
| unitree | unitree | 27 | 1 | 43598 | No | equal |
| baidu | baidu | 2194 | 110 | 3633036 | No | equal |
| yc | hylight | 11 | 2 | 191900 | No | equal |
| jibe | www.pepsicojobs.com | - | - | - | - | Request failed without a response |
| talentbrew | jobs.pge.com | 92 | 7 | 4189092 | No | equal |
| dover | ko-br | 4 | 2 | 3902 | No | equal |
| hibob | hibob-e360 | 98 | 1 | 782321 | No | equal |
| homerun | homerun | 3 | 1 | 20847 | No | equal |
| dvinci | kreiskliniken-reutlingen-karriere | 59 | 1 | 1131022 | No | equal |
| traffit | stratslab | 4 | 1 | 37756 | No | equal |
| softgarden | bachmeier | 59 | 1 | 189362 | Yes | equal |
| darwinbox | gravita | - | - | - | - | HTTP 403 |
| keka | universityliving/293c29ff-14fe-497b-a04a-a8e67ed0ed81 | 14 | 1 | 78240 | No | equal |
| gupy | youcom | 66 | 1 | 369391 | Yes | equal |
| tiktok | tiktok | 3539 | 36 | 15902038 | No | equal |
| brassring | sjobs.brassring.com?partnerid=25633&siteid=5439 | 1019 | 22 | 14149917 | No | different (retest, see ATS_AUDIT.md) |
| neogov | seattle | 48 | 7 | 426421 | No | different (retest, see ATS_AUDIT.md) |
| ukg | recruiting2.ultipro.com/sec1007scnc/6c5645ab-257e-4ebc-94b5-e7ca5dcc66ec | 21 | 1 | 43254 | No | equal |
| paycor | 8a7883c684c013150184e3fff5d20e11 | 0 | 1 | 29016 | Yes | empty-inconclusive |
| rexx | hauraton-portal | 7 | 1 | 20826 | No | equal |
| varbi | su | 32 | 1 | 145572 | No | equal |
| jobylon | company/6 | 1 | 1 | 6383 | Yes | equal |
| umantis | recruitingapp-2813 | 8 | 1 | 79664 | No | equal |
| talentsoft | alten-career.talent-soft.com/stelle/stellenliste.aspx?showSearchUrl=1 | 97 | 10 | 732389 | No | equal |
| jsonld | bachmeier.career.softgarden.de/jobs/62191814/Thekenkraft-m-w-d-Teilzeit-Vollzeit-in-Bad-F%C3%BCssing/ | 1 | 1 | 235263 | Yes | equal |
| applitrack | isd917 | 30 | 1 | 499914 | No | equal |
| greeting | www.doodlin.co.kr/ko/career | 4 | 1 | 147690 | No | equal |
| herp | herpinc | 65 | 1 | 543587 | No | equal |
| hiringthing | snail-games-usa-inc | 4 | 1 | 14075 | Yes | equal |
| hrmos | hrmos | 74 | 1 | 396220 | No | equal |
| ninehire | delivus | 3 | 2 | 223934 | No | equal |
| onlyfy | meyle-ag | 10 | 1 | 60584 | No | equal |
| pandape | infojobs | 2 | 1 | 35311 | No | equal |
| peopleadmin | uportland | 82 | 4 | 273485 | No | equal |
| talentio | talentbook/2041 | 1 | 1 | 34279 | Yes | equal |
| wantedly | wantedly | - | - | - | - | HTTP 403 |
| wintalent | crc.wintalent.cn/wt/crcbank/mobweb/v8/position/list?brandCode=1&recruitType=1&request_locale=en | 18 | 2 | 181946 | No | equal |

## Paired results

All intervals are actual seconds since the initial observation. The minimum wait is six hours. Changes show additions, edits and removals in the later control relative to baseline. Differences show missing IDs, changed records and extra IDs in the candidate relative to that control. Matched counts require identical normalized records. Calls and decoded bytes are candidate / full. Savings are full minus candidate and can reflect live page variation. A 304 marks conditional reuse.

| ATS | Seconds | Matched | Changes (+/edit/-) | Differences (missing/edit/extra) | 304 | Calls | Calls saved | Bytes | Bytes saved |
|---|---:|---:|---|---|---|---:|---:|---:|---:|
| greenhouse | 35245.6 | 25 | 0/0/0 | 0/0/0 | True | 1/1 | 0 | 0/361830 | 361830 |
| lever | 35245.7 | 9 | 0/0/0 | 0/0/0 | True | 1/1 | 0 | 0/119488 | 119488 |
| ashby | 35245.6 | 25 | 0/0/0 | 0/0/0 | True | 1/1 | 0 | 0/370127 | 370127 |
| smartrecruiters | 35154.0 | 17 | 0/0/0 | 0/0/0 | True | 1/1 | 0 | 0/23819 | 23819 |
| eightfold | 35246.0 | 234 | 1/2/3 | 0/0/0 | False | 24/24 | 0 | 194411/194411 | 0 |
| amazon | 35246.1 | 20400 | 116/10/89 | 0/0/0 | False | 223/223 | 0 | 188627453/188627454 | 1 |
| apple | 35247.1 | 5314 | 0/80/2 | 0/0/0 | False | 340/340 | 0 | 11639246/11639241 | -5 |
| teamtailor | 35303.8 | 11 | 0/0/4 | 0/0/0 | False | 1/1 | 0 | 106735/106735 | 0 |
| personio | 35188.7 | 27 | 0/0/0 | 0/0/0 | True | 1/1 | 0 | 0/287372 | 287372 |
| recruitee | 35259.9 | 9 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 304849/304849 | 0 |
| oracle | 35260.4 | 42 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 100514/100514 | 0 |
| workable | 35261.6 | 19 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 83691/83691 | 0 |
| phenom | 35263.5 | 41 | 7/0/0 | 0/0/0 | False | 1/1 | 0 | 127334/127334 | 0 |
| pinpoint | 35264.5 | 21 | 0/0/0 | 0/0/0 | True | 1/1 | 0 | 0/181498 | 181498 |
| breezy | 35264.7 | 17 | 0/0/0 | 0/0/0 | True | 1/1 | 0 | 0/21900 | 21900 |
| bamboohr | 35202.3 | 46 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 15635/15635 | 0 |
| rippling | 35259.6 | 18 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 12363/12363 | 0 |
| join | 35030.6 | 9 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 293580/293580 | 0 |
| adp | 35260.2 | 20 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 42184/42184 | 0 |
| jazzhr | 35261.1 | 14 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 105853/105853 | 0 |
| jobvite | 35261.6 | 43 | 0/0/1 | 0/0/0 | False | 1/1 | 0 | 69866/69866 | 0 |
| trakstar_hire | 35216.2 | 38 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 262198/262198 | 0 |
| jobscore | 35224.3 | 18 | 0/0/0 | 0/0/0 | True | 1/1 | 0 | 0/140381 | 140381 |
| zoho | 35267.8 | 22 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 858705/858705 | 0 |
| ultipro | 35269.6 | 21 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 43254/43254 | 0 |
| dayforce | 35270.1 | 7 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 30595/30595 | 0 |
| paylocity | 35268.7 | 23 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 37979/37979 | 0 |
| paycom | 35269.0 | 33 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 247783/247786 | 3 |
| betterteam | 35280.8 | 39 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 37314/37314 | 0 |
| gohire | 35282.2 | 39 | 0/0/0 | 0/0/0 | False | 4/4 | 0 | 93078/93078 | 0 |
| freshteam | 35285.1 | 68 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 157253/157313 | 60 |
| gem | 35284.1 | 31 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 421693/421693 | 0 |
| recooty | 35286.1 | 41 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 289209/289209 | 0 |
| csod | 35285.9 | 15 | 0/0/0 | 0/0/0 | False | 7/7 | 0 | 10668/10666 | -2 |
| taleo | 35286.7 | 16 | 0/0/0 | 0/0/0 | False | 3/3 | 0 | 57744/57744 | 0 |
| bullhorn | 35288.6 | 56 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 341141/341141 | 0 |
| successfactors | 35287.9 | 40 | 0/0/0 | 0/0/0 | False | 3/3 | 0 | 223850/223850 | 0 |
| avature | 35290.3 | 267 | 0/0/2 | 0/0/0 | False | 24/24 | 0 | 2318206/2318185 | -21 |
| recruiterflow | 35291.2 | 10 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 48884/48884 | 0 |
| manatal | 35291.9 | 32 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 213171/213171 | 0 |
| loxo | 35224.7 | 7 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 25623/25623 | 0 |
| careerplug | 35295.6 | 38 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 199248/199248 | 0 |
| comeet | 35297.5 | 19 | 0/2/0 | 0/0/0 | False | 1/1 | 0 | 30611/30611 | 0 |
| crelate | 35298.3 | 32 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 122646/122646 | 0 |
| clearcompany | 35299.5 | 2 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 13710/13710 | 0 |
| pageup | 35301.0 | 6 | 1/0/0 | 0/0/0 | False | 1/1 | 0 | 14688/14688 | 0 |
| catsone | 35302.7 | 29 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 91367/91367 | 0 |
| talentlyft | 35303.1 | 4 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 1085/1085 | 0 |
| jobadder | 35305.2 | 7 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 18129/18129 | 0 |
| jobsoid | 35303.8 | 10 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 45507/45507 | 0 |
| tribepad | 35307.1 | 14 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 138074/138074 | 0 |
| applicantstack | 35307.1 | 20 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 17144/17144 | 0 |
| factorial | 35308.4 | 3 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 31762/31762 | 0 |
| hireology | 35247.2 | 37 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 174971/174971 | 0 |
| feishu | 35309.1 | 34 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 289186/289280 | 94 |
| moka | 34856.0 | 55 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 39944/39944 | 0 |
| beisen | 35310.4 | 36 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 109332/109332 | 0 |
| tencent | 35311.9 | 1875 | 2/16/7 | 0/0/0 | False | 19/19 | 0 | 3189417/3189417 | 0 |
| bytedance | 34990.5 | 9277 | 7/1/27 | 0/0/0 | False | 186/186 | 0 | 49387390/49387390 | 0 |
| jd | 35360.1 | 1074 | 3/0/0 | 0/0/0 | False | 22/22 | 0 | 2250723/2250723 | 0 |
| unitree | 35380.0 | 27 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 43598/43598 | 0 |
| baidu | 35380.3 | 2182 | 3/0/15 | 0/0/0 | False | 110/110 | 0 | 3613994/3613994 | 0 |
| yc | 35283.5 | 11 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 191651/191971 | 320 |
| talentbrew | 35571.0 | 92 | 1/2/1 | 0/0/0 | False | 7/7 | 0 | 4168620/4168620 | 0 |
| dover | 33615.1 | 4 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 3902/3902 | 0 |
| hibob | 33732.5 | 97 | 0/0/1 | 0/0/0 | False | 1/1 | 0 | 773372/773372 | 0 |
| homerun | 33975.1 | 3 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 20847/20847 | 0 |
| dvinci | 33986.6 | 59 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 1131022/1131022 | 0 |
| traffit | 33741.6 | 4 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 37756/37756 | 0 |
| softgarden | 33123.2 | 59 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 189362/189362 | 0 |
| keka | 33747.0 | 14 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 78240/78240 | 0 |
| gupy | 33128.7 | 70 | 5/0/1 | 0/0/0 | False | 1/1 | 0 | 370777/370777 | 0 |
| tiktok | 33994.9 | 3537 | 3/4/5 | 0/0/0 | False | 36/36 | 0 | 15895078/15895078 | 0 |
| brassring | 34141.4 | 1015 | 25/0/14 | 15/0/18 | False | 22/22 | 0 | 14320492/14214042 | -106450 |
| neogov | 33729.9 | 30 | 12/0/3 | 27/0/0 | False | 4/7 | 3 | 288693/432388 | 143695 |
| ukg | 33393.3 | 21 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 43254/43254 | 0 |
| paycor | 33187.6 | 0 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 29016/29016 | 0 |
| rexx | 33803.5 | 7 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 20826/20826 | 0 |
| varbi | 33700.5 | 32 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 145572/145572 | 0 |
| jobylon | 33196.2 | 1 | 0/0/0 | 0/0/0 | True | 1/1 | 0 | 0/6383 | 6383 |
| umantis | 33704.8 | 8 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 79539/79539 | 0 |
| talentsoft | 33820.5 | 97 | 0/0/0 | 0/0/0 | False | 10/10 | 0 | 732389/732389 | 0 |
| jsonld | 33202.1 | 1 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 235263/235263 | 0 |
| applitrack | 33712.3 | 30 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 499138/499137 | -1 |
| greeting | 33628.8 | 4 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 147690/147690 | 0 |
| herp | 33829.3 | 65 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 543587/543587 | 0 |
| hiringthing | 33213.3 | 4 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 14075/14075 | 0 |
| hrmos | 33834.6 | 74 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 396220/396220 | 0 |
| ninehire | 33829.1 | 3 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 223933/223933 | 0 |
| onlyfy | 33831.9 | 10 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 60584/60584 | 0 |
| pandape | 30810.9 | 2 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 35311/35311 | 0 |
| peopleadmin | 34045.0 | 82 | 0/0/0 | 0/0/0 | False | 4/4 | 0 | 273484/273485 | 1 |
| talentio | 33221.6 | 1 | 0/0/0 | 0/0/0 | False | 1/1 | 0 | 34279/34279 | 0 |
| wintalent | 33316.7 | 18 | 0/0/0 | 0/0/0 | False | 2/2 | 0 | 181913/181945 | 32 |
