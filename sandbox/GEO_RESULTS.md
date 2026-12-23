# The new geography: what the check found, after the review

Run on 23 December 2026 with the generator of the commit that adds this version of the file, "Geography: fixes after review" (version `0.12.0-dev`, planted effect off). The bands are those of `sandbox/geo_tests.json` (`GEO_TESTS.md`), fixed before any of the new geography was built; none was moved, and this script stops if one differs from the first results. Every tested value is printed, pass or miss. The numbers are in `sandbox/geo_results.json`. A band is for 100,000 people, so only the full build is judged; the quick build of 10,000 and a second seed at 100,000 are shown beside it and their verdicts decide nothing.

The first build with the new geography (commit `e926e37`) was reviewed, and the review found faults the registered measures do not see. The generator was changed (the list is under "What the review changed"), so these are the results of another population than the first results: then 126 of 138 tested values passed, now 132.

## The builds

| | Full: `DATAMARK_N=100000`, seed 20080101 | Second seed: 100,000, seed 20080107 | Quick: the default, 10,000 (`sandbox/out`) |
|---|---|---|---|
| Every check of the generator on, exit code | 0 | 0 | 0 |
| Wall time (`/usr/bin/time -l`) | 881 s | 992 s | 270 s |
| CPU time (user) | 589 s | 604 s | 49 s |
| Peak memory (maximum resident set size) | 5.12 GiB | 5.13 GiB | 0.82 GiB |
| Peak memory footprint | 6.83 GiB | 6.86 GiB | 0.76 GiB |
| People on 31 December 2008, 2016, 2025 | 100,093, 100,210, 99,351 | 100,049, 100,220, 99,338 | 10,020, 10,039, 9,968 |
| Agrees with replication code (conformance) | 86 of 92 | 86 of 92 | 86 of 92 |
| geo_check: pass, miss, not measured, of 138 tested values | 132, 6, 0 | 132, 6, 0 | 119, 19, 0 |
| … of the 6 said in advance to miss | 6 miss | 6 miss | 6 miss |
| Kept the job after a move to another municipality; looked for a new one (all years) | 13,297; 31,759 | 13,333; 32,058 | 1,388; 3,108 |
| Places added to a full workplace (all years); of them because no place was left in the country | 4,790; 0 | 5,152; 0 | 1,177; 0 |

All three builds ran in copies of the generator on the external drive (the quick one in the repository itself); wall time includes writing the files there, and other work ran on the machine at the same time (during the full build two builds of 10,000; during the second seed the Stata export and the packaging of the full build and the repository's 10,000 build), so the wall times are upper bounds: the CPU time is the steadier figure. The first build took 811 s wall, 580 s CPU and 5.27 GiB. The full build was exported to Stata (552.7 s wall, 4 processes, 293 register files and `kom.dta`) and packed (`package.py --all`, 824.5 s wall, 18 zips; `shasum -a 256 -c SHA256SUMS`: 19 of 19 lines OK). **Where the builds are.** The full build's zips, `manifest.json` and `SHA256SUMS` are in `runs/scratch_scale/keep_stage2/` on the drive, outside the repository; they replaced the candidates of the first build, and nothing was uploaded. SHA-256 of the two zips with everything: `88b3cd44aef7b8ff…` (CSV: `datamark-v0.12.0-dev-100k-all-csv.zip`) and `5083d4d0fd61391f…` (Stata); the full values of all 18 are in that folder's `SHA256SUMS`. The quick build is `sandbox/out` and `sandbox/out_stata` in the repository (git-ignored, as always), built twice with the same files; its zips in `files/sandbox` are `dst-sandbox-v0.12.0-dev.zip` (SHA-256 `480eb3dabf09823b…`) and `dst-sandbox-v0.12.0-dev-stata.zip` (`d467989b87e625e4…`), neither committed. Until this commit `sandbox/out` held the files of 0.11.1, so the first results could not be checked against it. `build.py` was not run: the page of the site still describes the released 0.11.1, and `data/sandbox.json` (which now describes the quick build in the working folder) was not committed. The second seed's files were deleted after the checks. Personal and family numbers of the quick and the full build were not compared again.

## The misses of the full build (6)

| Measure | Year | Sandbox | Denmark | Band at 100,000 | Expected in advance | First build | Second seed |
|---|---|---|---|---|---|---|---|
| Pairs of different municipalities with at least one commuter, of 9,506 | 2008 | 2,642 | 8,159 | 7,262 to 9,056 | miss | 2,826 (miss) | 2,645 (miss) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2016 | 2,754 | 8,245 | 7,337 to 9,153 | miss | 3,750 (miss) | 2,733 (miss) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2025 (jobs 2023) | 2,907 | 8,426 | 7,494 to 9,358 | miss | 4,028 (miss) | 2,979 (miss) |
| Denmark as a whole, share of immigrants and descendants | 2008 | 6.9 | 9.5 | 8.3 to 10.8 | miss | 6.9 (miss) | 6.9 (miss) |
| Denmark as a whole, share of immigrants and descendants | 2016 | 6.6 | 12.9 | 11.3 to 14.5 | miss | 6.6 (miss) | 6.6 (miss) |
| Denmark as a whole, share of immigrants and descendants | 2025 | 6.2 | 16.8 | 14.7 to 18.8 | miss | 6.2 (miss) | 6.3 (miss) |

Verdicts that differ from the first build (6):

| Measure | Year | Denmark | Band at 100,000 | First build | Now |
|---|---|---|---|---|---|
| Share working outside the home municipality | 2016 | 43.1 | 38.1 to 48.1 | 51.0 (miss) | 41.8 (pass) |
| Share working outside the home municipality | 2025 (jobs 2023) | 44.7 | 39.6 to 49.9 | 54.6 (miss) | 44.4 (pass) |
| Share working across a region border | 2016 | 9.2 | 7.9 to 10.5 | 14.4 (miss) | 8.7 (pass) |
| Share working across a region border | 2025 (jobs 2023) | 9.8 | 8.5 to 11.2 | 16.1 (miss) | 9.7 (pass) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2016 | — | at least 0.977 | 0.976 (miss) | 0.9901 (pass) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2025 (jobs 2023) | — | at least 0.980 | 0.974 (miss) | 0.990 (pass) |

Verdicts of the second seed that differ from the full build (0): none.

## What the review changed

The numbers are the full build's unless said; "first build" is the 100,000 build of `e926e37`.

1. **A move home no longer keeps the job whatever the distance** (`work_geo.keeps_job`). Somebody who moves to another municipality keeps the job with the chance min(1, b/a), a and b being the shares of the old and the new home's employed residents who work in the job's municipality in the published table; otherwise they look for a job from the new home, first where the new row has a larger share than the old one. No number is set by hand. Over the 18 years 13,297 people kept the job after such a move and 31,759 looked for a new one. In the first build everybody kept it, and the people whose home changed in the year and who kept the job were 93.3% outside the home municipality in 2023; that drift was behind six misses.
2. **A resident who draws the home municipality always gets a job there** (`work_geo.choose_workplace`); if every place there is taken, a workplace gets one place more (4,790 places in 18 years, none because the whole country was full). Before, a full municipality was left out of the draw, home included, and whoever was pushed out stayed out for as long as the job lasted. The review asked that the effect of free places and of kept jobs be measured apart before a cause is named: the table "Where people work, by what happened to the job and the home" below does that. In the first build new jobs of people whose home had not changed were 47.9% outside the home municipality in 2023 where their rows give 45.0% (free places: +2.9 points), and kept jobs of people whose home changed in the year 93.3% where the rows give 45.1% (kept jobs). Now the two are 44.2% against 44.6% and 85.0% against 51.6% (those who keep a job after a move are by construction mostly the ones who already worked outside both homes; with the movers who took a new job, 36.0%, all people whose home changed are at 47.9% against 45.1% by the rows).
3. **Workplaces of 100 or more are spread over the municipalities by themselves** (`work_geo.workplace_kom`), each municipality by its published share of jobs; one that fits nowhere goes only where it is at most a third of the municipality's published jobs and the large ones together stay within half (both STYLISED), and one that fits nowhere within those is not opened: its jobs go to smaller workplaces. A smaller workplace also goes first where it is at most a third of the published jobs. In the first build one workplace had more than half of the jobs in 20 municipalities in 2023 (16 of them with 300 jobs or more); now in 2 (Fanø and Læsø, 14 and 13 jobs). The price: large workplaces are smaller (93 hold 34.3% of the jobs in 2023; 73 held 35.1%), and in a small build most are not opened at all: 8.1% of jobs at workplaces of 100 or more in the quick build of 10,000, 7.3 jobs per workplace against 10.4 in Denmark. The registered measure of large workplaces is for 100,000 and passes there.
4. **Relatives start near each other** (`where.kin`, `where.settle`): at the start a household is drawn near its parents, children and a child's other parent who are placed already, by the nearness the table of moves gives. No published figure on relatives is used. Of the people aged 35 to 49 who do not live with their mother, 18.5% start in her municipality and 50.3% in another region (first build: 2.0% and 77.1%, the same as two strangers). It fades with the years, because a move knows no family: 8.0% and 59.4% in 2025.
5. **Every member of a household that moves counts against the published moves of his or her own age band** (`where.who_moves`), the children too; the eight factors are found by iterative proportional fitting. Children under 18 were 16.0% of the changes of municipality in 2020 to 2025 in the first build, against 13.5% of the published moves; now 12.3%.
6. **`BOP_VFRA` is never before `FOED_DAG`** (`generate.move`): a child born later in the year than its household's move has lived there since birth. The first build had 6,355 such rows of BEF, and the published files of 0.11.1 have 560 (104 children): the fault is older than the geography. Now 0 in all three builds. The date of a yearly move is drawn from the stream of where people live.
7. **No workplace has more main jobs at the end of November than places**: the place of somebody who leaves after November is not given away before they leave, a full workplace is never drawn, and `generate.jobs` stops the build otherwise. All three builds ran with that check.
8. **Not changed.** The education and income tilt of the groups of municipalities (`EDU_PULL`, `INC_PULL`) was not recalibrated: the table at the end of the next section shows where it stands (the metropolitan group is 6.1 points short of higher education in 2025). The lives are not separate from the geography: a partner is drawn by where people live, so every number in `where.py` is part of the population (`sandbox/loop/geo_streams.py`: after `SHORT_SD` 0.5 -> 0.6 at 10,000 people, 116 of 1,835 deaths are the same); that is now said in the code and the README instead of repaired. Stata storage types are still chosen by the values of each file (see the last section). No new measure was registered: the measures of the next section have no band.

## Reading the misses

All six misses of the full build were said in advance to miss: the number of pairs of municipalities with a commuter (a sandbox of 100,000 has about 52,000 jobs for 9,506 pairs) and the national share of immigrants and descendants (nobody immigrates). The second seed misses the same six and no other. The six misses of the first build that were marked *open* (work outside the home municipality and across a region border in 2016 and 2023, and the correlation of the flows) now pass; the share working outside the home municipality is a little BELOW the published one after 2008 (41.8% against 43.1% in 2016, 44.4% against 44.7% in 2023), where it was far above. Nothing was tuned to a band and no band was moved.

## Measures without a band (`geo_extra.py`)

The review found faults that the registered measures do not see. `sandbox/geo_extra.py` measures them on any folder of CSVs. None of these has a band, none was registered before a build, none is judged: they are printed so that the next registration can take its measures from them. "First build" is the 100,000 build of commit `e926e37`, measured with the same script on its candidate files before they were replaced. Published figures are computed from `geography.json` (PEND100, FLY66) or are the dashboard's Denmark column (`calibration.json`).

### Where people work, by what happened to the job and the home

Main November jobs. "By the rows" is what the published home-to-work rows give for the same people (each worker's own home municipality), so the difference between the two is the sandbox's own doing. A job is new if the person's main workplace is not last year's; the home changed if the municipality on 31 December is not last year's.

| Year | Group | First build: jobs; outside home municipality (by the rows); across a region (by the rows) | Full build: jobs; outside home municipality (by the rows); across a region (by the rows) | Second seed: jobs; outside home municipality (by the rows); across a region (by the rows) | Quick (10,000): jobs; outside home municipality (by the rows); across a region (by the rows) |
|---|---|---|---|---|---|
| 2008 | all | 50,817; 39.8 (39.0); 8.8 (8.0) | 50,828; 38.8 (39.0); 8.0 (8.0) | 50,814; 39.2 (39.0); 7.9 (7.9) | 5,088; 38.7 (39.2); 7.3 (8.0) |
| 2016 | all | 48,532; 51.0 (43.1); 14.4 (9.2) | 48,532; 41.8 (43.1); 8.7 (9.1) | 48,518; 41.8 (43.2); 8.7 (9.1) | 4,864; 40.9 (43.2); 8.7 (9.2) |
| 2016 | kept job, home changed | 2,137; 93.5 (43.1); 41.6 (9.1) | 681; 86.3 (50.0); 23.4 (9.3) | 697; 86.2 (50.3); 22.7 (9.4) | 63; 82.5 (51.8); 23.8 (11.4) |
| 2016 | kept job, home the same | 34,802; 49.8 (43.1); 13.7 (9.2) | 34,504; 40.7 (43.1); 8.3 (9.2) | 34,876; 41.2 (43.2); 8.4 (9.1) | 3,524; 40.0 (43.5); 8.4 (9.1) |
| 2016 | new job, home changed | 1,038; 55.7 (42.7); 18.8 (9.4) | 2,375; 35.8 (42.0); 6.4 (9.1) | 2,419; 33.5 (42.0); 6.5 (9.4) | 236; 36.0 (44.7); 6.8 (10.2) |
| 2016 | new job, home the same | 10,555; 46.0 (43.0); 10.9 (9.1) | 10,972; 43.7 (42.9); 9.4 (9.0) | 10,526; 42.7 (42.9); 9.2 (9.2) | 1,041; 42.8 (41.5); 9.0 (9.1) |
| 2023 | all | 52,310; 54.6 (44.8); 16.1 (9.9) | 52,410; 44.4 (44.9); 9.7 (9.9) | 52,364; 44.1 (44.9); 9.6 (9.9) | 5,249; 44.3 (45.1); 9.2 (9.9) |
| 2023 | kept job, home changed | 2,330; 93.3 (45.1); 41.5 (9.9) | 805; 85.0 (51.6); 21.2 (9.7) | 846; 84.8 (52.2); 23.1 (9.6) | 80; 83.8 (58.4); 15.0 (14.7) |
| 2023 | kept job, home the same | 37,937; 54.3 (44.7); 15.8 (9.8) | 38,185; 44.1 (44.9); 9.5 (9.9) | 38,307; 43.7 (45.0); 9.4 (9.9) | 3,724; 44.0 (45.2); 8.8 (9.9) |
| 2023 | new job, home changed | 1,021; 53.6 (45.0); 16.9 (9.6) | 2,511; 36.0 (43.0); 7.0 (9.7) | 2,459; 36.5 (43.7); 7.7 (10.0) | 253; 34.4 (44.7); 5.5 (9.5) |
| 2023 | new job, home the same | 11,022; 47.9 (45.0); 11.5 (10.0) | 10,909; 44.2 (44.6); 10.1 (9.9) | 10,752; 43.9 (44.6); 9.7 (9.7) | 1,192; 44.5 (44.0); 10.7 (9.9) |

Published for the whole country: 2008: 39.1% outside the home municipality, 8.0% across a region border; 2016: 43.1% outside the home municipality, 9.2% across a region border; 2023: 44.7% outside the home municipality, 9.8% across a region border.

### Islands, and the Great Belt (2023)

| | Published | First build | Full build | Second seed | Quick (10,000) |
|---|---|---|---|---|---|
| Bornholm: employed residents who work elsewhere, % (of how many) | 6.4 | 21.5 (302) | 5.6 (305) | 7.0 (300) | 0.0 (30) |
| Ærø: employed residents who work elsewhere, % (of how many) | 12.4 | 48.9 (45) | 2.0 (50) | 15.0 (40) | 28.6 (7) |
| Samsø: employed residents who work elsewhere, % (of how many) | 13.9 | 43.8 (32) | 18.2 (22) | 6.1 (33) | 50.0 (2) |
| Læsø: employed residents who work elsewhere, % (of how many) | 12.0 | 41.7 (12) | 14.3 (14) | 16.7 (12) | 100.0 (1) |
| Fanø: employed residents who work elsewhere, % (of how many) | 47.6 | 62.1 (29) | 60.9 (23) | 57.1 (28) | 100.0 (2) |
| Langeland: employed residents who work elsewhere, % (of how many) | 32.7 | 58.3 (96) | 30.4 (92) | 36.3 (91) | 30.0 (10) |
| Bornholm: jobs held by non-residents, % | 5.6 | 19.7 | 6.5 | 7.3 | 11.8 |
| Live east of the Great Belt, work in Nord- or Midtjylland: people (the table at this size) | | 766 (216) | 243 (217) | 231 (217) | 19 (22) |
| Live in Nord- or Midtjylland, work east of the Great Belt: people (the table at this size) | | 685 (388) | 348 (389) | 342 (388) | 29 (39) |

### Workplaces inside a municipality

| Year | | First build | Full build | Second seed | Quick (10,000) |
|---|---|---|---|---|---|
| 2008 | Workplaces with a main November job | 4,928 | 4,936 | 4,926 | 686 |
| 2008 | … of 100 or more | 64 | 90 | 89 | 3 |
| 2008 | Municipalities with a workplace of 100 or more | 50 | 61 | 61 | 2 |
| 2008 | Municipalities where one workplace has more than half of the jobs | 22 | 0 | 0 | 23 |
| 2008 | … more than 80% | 3 | 0 | 0 | 8 |
| 2008 | … of them municipalities with 300 jobs or more | 17 | 0 | 0 | 0 |
| 2008 | Jobs at workplaces of 100 or more: the four municipalities with the most jobs / the country, % | 42.6 / 35.0 | 47.2 / 33.8 | 48.2 / 33.9 | 29.3 / 7.7 |
| 2008 | The four municipalities with the most jobs: share of jobs / share of workplaces, % | 25.6 / 25.3 | 26.1 / 25.1 | 26.2 / 25.2 | 26.2 / 3.9 |
| 2016 | Workplaces with a main November job | 4,695 | 4,733 | 4,721 | 642 |
| 2016 | … of 100 or more | 62 | 79 | 81 | 4 |
| 2016 | Municipalities with a workplace of 100 or more | 49 | 54 | 59 | 2 |
| 2016 | Municipalities where one workplace has more than half of the jobs | 20 | 1 | 3 | 24 |
| 2016 | … more than 80% | 6 | 0 | 0 | 4 |
| 2016 | … of them municipalities with 300 jobs or more | 15 | 0 | 0 | 0 |
| 2016 | Jobs at workplaces of 100 or more: the four municipalities with the most jobs / the country, % | 40.5 / 34.9 | 45.4 / 32.1 | 47.2 / 33.4 | 37.6 / 11.1 |
| 2016 | The four municipalities with the most jobs: share of jobs / share of workplaces, % | 28.1 / 28.6 | 27.9 / 27.3 | 28.0 / 26.9 | 29.6 / 6.2 |
| 2023 | Workplaces with a main November job | 5,060 | 5,095 | 5,092 | 719 |
| 2023 | … of 100 or more | 73 | 93 | 87 | 3 |
| 2023 | Municipalities with a workplace of 100 or more | 49 | 62 | 58 | 2 |
| 2023 | Municipalities where one workplace has more than half of the jobs | 20 | 2 | 3 | 33 |
| 2023 | … more than 80% | 4 | 0 | 1 | 4 |
| 2023 | … of them municipalities with 300 jobs or more | 16 | 0 | 0 | 0 |
| 2023 | Jobs at workplaces of 100 or more: the four municipalities with the most jobs / the country, % | 42.7 / 35.1 | 43.7 / 34.3 | 45.6 / 34.2 | 27.6 / 8.1 |
| 2023 | The four municipalities with the most jobs: share of jobs / share of workplaces, % | 29.5 / 26.9 | 29.3 / 28.4 | 29.1 / 27.5 | 29.5 / 11.0 |

The municipalities where one workplace has more than half of the jobs, full build 2023: Fanø 78.6% of 14; Læsø 53.8% of 13.

### Relatives who do not live together

No published figure is used here or in the generator: the repository has none. Percent in the same municipality; percent in another region (of how many).

| Year | Who | First build | Full build | Second seed | Quick (10,000) |
|---|---|---|---|---|---|
| 2008 | Aged 18 to 24, not living with the mother | 20.9; 56.6 (4,805) | 32.5; 36.7 (4,793) | 31.6; 36.9 (4,774) | 33.8; 36.3 (482) |
| 2008 | Aged 25 to 34, not living with the mother | 3.2; 76.5 (9,954) | 19.8; 48.2 (9,954) | 20.4; 47.5 (9,899) | 18.1; 48.7 (1,017) |
| 2008 | Aged 35 to 49, not living with the mother | 2.0; 77.1 (15,077) | 18.5; 50.3 (15,077) | 18.1; 50.5 (14,972) | 15.8; 51.2 (1,533) |
| 2008 | Aged 50 to 64, not living with the mother | 1.7; 77.7 (6,726) | 17.1; 52.5 (6,726) | 17.2; 51.3 (6,491) | 17.6; 53.0 (677) |
| 2008 | Children under 18 whose parents are in different families: the two parents | 8.5; 70.2 (4,827) | 20.9; 51.0 (4,827) | 20.2; 50.7 (4,713) | 18.9; 50.9 (497) |
| 2016 | Aged 18 to 24, not living with the mother | 30.1; 34.5 (6,547) | 32.0; 33.8 (6,633) | 31.8; 31.9 (6,593) | 32.8; 33.1 (659) |
| 2016 | Aged 25 to 34, not living with the mother | 10.8; 60.6 (10,141) | 13.5; 52.4 (10,160) | 13.8; 51.7 (10,126) | 12.9; 53.3 (1,015) |
| 2016 | Aged 35 to 49, not living with the mother | 2.1; 77.2 (13,478) | 12.9; 54.0 (13,510) | 13.0; 54.3 (13,513) | 12.5; 54.5 (1,364) |
| 2016 | Aged 50 to 64, not living with the mother | 1.6; 77.5 (6,721) | 14.3; 53.8 (6,768) | 13.9; 54.0 (6,800) | 13.1; 54.1 (697) |
| 2016 | Children under 18 whose parents are in different families: the two parents | 23.4; 50.9 (6,362) | 26.2; 44.8 (6,129) | 26.9; 44.0 (5,958) | 24.8; 45.1 (605) |
| 2025 | Aged 18 to 24, not living with the mother | 35.3; 31.2 (6,094) | 35.1; 30.1 (6,081) | 35.9; 29.5 (6,165) | 34.8; 32.1 (635) |
| 2025 | Aged 25 to 34, not living with the mother | 10.8; 54.0 (11,841) | 11.1; 54.5 (11,919) | 11.4; 53.4 (11,990) | 9.5; 54.2 (1,202) |
| 2025 | Aged 35 to 49, not living with the mother | 4.4; 70.5 (12,512) | 8.0; 59.4 (12,639) | 8.1; 59.6 (12,523) | 8.0; 59.0 (1,257) |
| 2025 | Aged 50 to 64, not living with the mother | 1.9; 77.5 (7,022) | 11.2; 55.7 (7,048) | 10.0; 57.3 (6,957) | 8.8; 61.1 (684) |
| 2025 | Children under 18 whose parents are in different families: the two parents | 23.2; 46.6 (5,587) | 24.3; 46.8 (5,443) | 23.7; 47.1 (5,438) | 24.7; 45.9 (558) |

### Dates

Rows of BEF (all years) where `BOP_VFRA` is before `FOED_DAG`: First build: 6,355 of 1,900,960; Full build: 0 of 1,901,100; Second seed: 0 of 1,900,627; Quick (10,000): 0 of 190,233.

### Changes of municipality by age

The share of each age band of FLY66 among the people whose municipality on 31 December differs from the year before, and the band's share of the published moves between municipalities of the period. The two are not the same event (the table counts every move, the files one change a year, and a child born in the year cannot change), so equal shares are not expected to the decimal.

| Period | Age | Published moves, % | First build, % | Full build, % | Second seed, % | Quick (10,000), % |
|---|---|---|---|---|---|---|
| 2008-2013 | 0-17 | 15.7 | 17.5 | 14.8 | 15.2 | 15.3 |
| 2008-2013 | 18-20 | 14.0 | 14.5 | 14.0 | 13.8 | 13.1 |
| 2008-2013 | 21-24 | 19.9 | 17.4 | 19.4 | 18.9 | 19.6 |
| 2008-2013 | 25-29 | 15.1 | 14.2 | 14.7 | 14.8 | 14.7 |
| 2008-2013 | 30-39 | 16.2 | 16.2 | 16.4 | 16.6 | 17.8 |
| 2008-2013 | 40-49 | 9.1 | 9.6 | 9.8 | 9.7 | 8.9 |
| 2008-2013 | 50-66 | 7.9 | 8.1 | 8.4 | 8.5 | 8.4 |
| 2008-2013 | 67+ | 2.3 | 2.5 | 2.5 | 2.5 | 2.2 |
| 2014-2019 | 0-17 | 13.7 | 16.2 | 12.4 | 12.8 | 12.3 |
| 2014-2019 | 18-20 | 11.9 | 12.5 | 12.0 | 11.9 | 12.5 |
| 2014-2019 | 21-24 | 21.0 | 18.7 | 20.4 | 20.3 | 20.2 |
| 2014-2019 | 25-29 | 17.1 | 15.5 | 16.5 | 16.5 | 16.6 |
| 2014-2019 | 30-39 | 15.5 | 15.3 | 15.9 | 16.0 | 15.2 |
| 2014-2019 | 40-49 | 8.3 | 8.5 | 8.9 | 8.7 | 8.0 |
| 2014-2019 | 50-66 | 9.3 | 9.7 | 10.4 | 10.3 | 11.4 |
| 2014-2019 | 67+ | 3.2 | 3.6 | 3.5 | 3.5 | 3.8 |
| 2020-2025 | 0-17 | 13.5 | 16.0 | 12.3 | 12.2 | 11.9 |
| 2020-2025 | 18-20 | 9.1 | 10.1 | 9.3 | 9.4 | 10.4 |
| 2020-2025 | 21-24 | 19.5 | 17.0 | 18.9 | 19.0 | 18.7 |
| 2020-2025 | 25-29 | 17.8 | 16.2 | 17.2 | 17.1 | 17.2 |
| 2020-2025 | 30-39 | 17.1 | 16.2 | 16.9 | 16.9 | 16.4 |
| 2020-2025 | 40-49 | 7.8 | 7.9 | 8.3 | 8.3 | 8.6 |
| 2020-2025 | 50-66 | 10.9 | 11.8 | 12.3 | 12.2 | 11.9 |
| 2020-2025 | 67+ | 4.2 | 4.7 | 4.9 | 5.0 | 4.9 |

### Education and income by group of municipalities

From each build's dashboard file: the sandbox less Denmark, mean over the years 2008 to 2025, and the two values in 2025 (sandbox / Denmark). Higher education in percent of people aged 15 to 69, disposable income in thousand kr. The two strengths behind this (`EDU_PULL`, `INC_PULL` in `where.py`) were not changed after the review. The first build's dashboard file was not kept; the review measured on it, as means over the years: disposable income +4.82 thousand kr. in the capital group and -4.15 in the metropolitan group, higher education -4.49 points in the metropolitan group (those three figures are the review's, not measured again here).

| Measure, group | First build: mean difference; 2025 | Full build: mean difference; 2025 | Second seed: mean difference; 2025 | Quick (10,000): mean difference; 2025 |
|---|---|---|---|---|
| Disposable income, Capital municipalities | — | +0.81; 339.6 / 338.8 | -0.09; 337.8 / 338.8 | +0.33; 347.4 / 338.8 |
| Disposable income, Commuter municipalities | — | -2.53; 291.9 / 296.8 | -3.27; 292.8 / 296.8 | -1.75; 298.0 / 296.8 |
| Disposable income, Metropolitan municipalities | — | -0.96; 283.3 / 282.6 | +1.02; 282.9 / 282.6 | +2.28; 287.7 / 282.6 |
| Disposable income, Provincial municipalities | — | -2.19; 292.5 / 292.5 | -2.46; 290.8 / 292.5 | +0.13; 287.7 / 292.5 |
| Disposable income, Rural municipalities | — | -4.58; 262.2 / 268.9 | -3.86; 266.4 / 268.9 | -10.07; 247.3 / 268.9 |
| Higher education, Capital municipalities | — | +0.33; 48.5 / 50.0 | -0.14; 48.0 / 50.0 | +0.84; 50.5 / 50.0 |
| Higher education, Commuter municipalities | — | +1.72; 32.6 / 32.0 | +0.88; 32.0 / 32.0 | +0.60; 31.9 / 32.0 |
| Higher education, Metropolitan municipalities | — | -3.74; 38.7 / 44.8 | -3.48; 38.7 / 44.8 | -2.57; 38.9 / 44.8 |
| Higher education, Provincial municipalities | — | +1.68; 33.8 / 33.8 | +1.08; 33.0 / 33.8 | +1.51; 32.1 / 33.8 |
| Higher education, Rural municipalities | — | -0.42; 24.8 / 26.4 | +0.29; 25.8 / 26.4 | -1.45; 24.4 / 26.4 |

## Small municipalities and the largest misses (full build)

- pop_largest_miss 2008: Frederiksberg 1.76 against 1.72; Copenhagen 9.38 against 9.41; Odense 3.38 against 3.41; Gentofte 1.29 against 1.27; Køge 1.05 against 1.03; Lemvig 0.38 against 0.40
- pop_outside 2008: none
- pop_fewest 2008: Læsø 38; Fanø 60; Samsø 76
- pop_largest_miss 2016: Aarhus 5.81 against 5.84; Kalundborg 0.87 against 0.85; Odense 3.47 against 3.49; Copenhagen 10.50 against 10.48; Aalborg 3.67 against 3.69; Lyngby-Taarbæk 0.98 against 0.96
- pop_outside 2016: none
- pop_fewest 2016: Læsø 32; Fanø 57; Samsø 66
- pop_largest_miss 2025: Aarhus 6.23 against 6.28; Aalborg 3.72 against 3.75; Randers 1.65 against 1.67; Gentofte 1.26 against 1.25; Copenhagen 11.13 against 11.15; Frederiksberg 1.75 against 1.76
- pop_outside 2025: none
- pop_fewest 2025: Læsø 28; Fanø 54; Samsø 63

## Every value

Quick: the value in the build of 10,000, and in brackets its verdict when only the noise part of the band is widened to that size. Second seed: its value and its verdict against the same band.

| Measure | Year | Denmark | Band at 100,000 | Expected | Full (100,000) | Verdict | Second seed | Quick (10,000) |
|---|---|---|---|---|---|---|---|---|
| Correlation of the 98 municipalities' shares of the population | 2008 | — | at least 0.9970 | pass | 1.0000 | pass | 1.0000 (pass) | 0.9995 (pass) |
| Correlation of the 98 municipalities' shares of the population | 2016 | — | at least 0.9976 | pass | 1.0000 | pass | 1.0000 (pass) | 0.9996 (pass) |
| Correlation of the 98 municipalities' shares of the population | 2025 | — | at least 0.9979 | pass | 1.0000 | pass | 1.0000 (pass) | 0.9997 (pass) |
| People in the wrong municipality (half the sum of the 98 absolute misses of the shares) | 2008 | 0.0 | at most 2.8 | pass | 0.3 | pass | 0.4 (pass) | 1.3 (pass) |
| People in the wrong municipality (half the sum of the 98 absolute misses of the shares) | 2016 | 0.0 | at most 2.6 | pass | 0.3 | pass | 0.3 (pass) | 1.2 (pass) |
| People in the wrong municipality (half the sum of the 98 absolute misses of the shares) | 2025 | 0.0 | at most 2.6 | pass | 0.3 | pass | 0.4 (pass) | 1.2 (pass) |
| Largest miss of one municipality's share | 2008 | 0.00 | at most 0.48 | pass | 0.04 | pass | 0.06 (pass) | 0.10 (pass) |
| Largest miss of one municipality's share | 2016 | 0.00 | at most 0.47 | pass | 0.03 | pass | 0.05 (pass) | 0.27 (pass) |
| Largest miss of one municipality's share | 2025 | 0.00 | at most 0.46 | pass | 0.05 | pass | 0.14 (pass) | 0.11 (pass) |
| Municipalities with nobody | 2008 | 0 | at most 0 | pass | 0 | pass | 0 (pass) | 0 (pass) |
| Municipalities with nobody | 2016 | 0 | at most 0 | pass | 0 | pass | 0 (pass) | 0 (pass) |
| Municipalities with nobody | 2025 | 0 | at most 0 | pass | 0 | pass | 0 (pass) | 0 (pass) |
| Municipalities outside their own band (3 sd of noise + a tenth of their expected people) | 2008 | 0 | at most 2 | pass | 0 | pass | 0 (pass) | 0 (pass) |
| Municipalities outside their own band (3 sd of noise + a tenth of their expected people) | 2016 | 0 | at most 2 | pass | 0 | pass | 0 (pass) | 0 (pass) |
| Municipalities outside their own band (3 sd of noise + a tenth of their expected people) | 2025 | 0 | at most 2 | pass | 0 | pass | 0 (pass) | 0 (pass) |
| Denmark as a whole, share aged 18 to 29 | 2008 | 13.9 | reported only | pass | 13.7 | reported | 13.7 | 13.7 |
| Denmark as a whole, share aged 18 to 29 | 2016 | 15.8 | reported only | pass | 14.8 | reported | 14.8 | 14.8 |
| Denmark as a whole, share aged 18 to 29 | 2025 | 15.4 | reported only | pass | 14.6 | reported | 14.6 | 14.5 |
| Copenhagen, share aged 18 to 29 | 2008 | 24.4 | 20.5 to 28.4 | pass | 23.6 | pass | 23.3 (pass) | 22.3 (pass) |
| Copenhagen, share aged 18 to 29 | 2016 | 26.4 | 22.3 to 30.6 | pass | 24.3 | pass | 24.4 (pass) | 23.6 (pass) |
| Copenhagen, share aged 18 to 29 | 2025 | 24.9 | 21.0 to 28.8 | pass | 22.8 | pass | 21.9 (pass) | 20.6 (pass) |
| Aarhus, share aged 18 to 29 | 2008 | 23.2 | 18.9 to 27.5 | pass | 23.0 | pass | 22.6 (pass) | 20.4 (pass) |
| Aarhus, share aged 18 to 29 | 2016 | 26.4 | 21.8 to 31.1 | pass | 25.3 | pass | 25.0 (pass) | 22.8 (pass) |
| Aarhus, share aged 18 to 29 | 2025 | 27.5 | 22.8 to 32.2 | pass | 26.3 | pass | 26.8 (pass) | 24.2 (pass) |
| Aalborg, share aged 18 to 29 | 2008 | 18.6 | 14.5 to 22.7 | pass | 17.9 | pass | 17.4 (pass) | 19.1 (pass) |
| Aalborg, share aged 18 to 29 | 2016 | 22.6 | 18.0 to 27.3 | pass | 21.5 | pass | 21.1 (pass) | 17.3 (pass) |
| Aalborg, share aged 18 to 29 | 2025 | 21.5 | 17.1 to 26.0 | pass | 20.8 | pass | 20.4 (pass) | 20.5 (pass) |
| Odense, share aged 18 to 29 | 2008 | 18.5 | 14.3 to 22.6 | pass | 17.6 | pass | 17.8 (pass) | 18.3 (pass) |
| Odense, share aged 18 to 29 | 2016 | 22.6 | 17.9 to 27.3 | pass | 21.2 | pass | 20.7 (pass) | 21.0 (pass) |
| Odense, share aged 18 to 29 | 2025 | 22.0 | 17.4 to 26.6 | pass | 21.2 | pass | 21.1 (pass) | 19.3 (pass) |
| Esbjerg, share aged 18 to 29 | 2008 | 14.1 | 10.1 to 18.2 | pass | 14.0 | pass | 13.8 (pass) | 11.1 (pass) |
| Esbjerg, share aged 18 to 29 | 2016 | 15.6 | 11.2 to 20.0 | pass | 15.4 | pass | 14.5 (pass) | 16.2 (pass) |
| Esbjerg, share aged 18 to 29 | 2025 | 13.9 | 9.8 to 18.1 | pass | 13.4 | pass | 13.2 (pass) | 13.4 (pass) |
| Region Hovedstaden, share aged 18 to 29 | 2008 | 15.6 | 13.3 to 17.9 | pass | 15.4 | pass | 15.4 (pass) | 15.2 (pass) |
| Region Hovedstaden, share aged 18 to 29 | 2016 | 17.7 | 15.2 to 20.3 | pass | 16.2 | pass | 16.1 (pass) | 17.0 (pass) |
| Region Hovedstaden, share aged 18 to 29 | 2025 | 17.4 | 15.0 to 19.9 | pass | 15.7 | pass | 15.7 (pass) | 15.9 (pass) |
| Region Sjælland, share aged 18 to 29 | 2008 | 10.8 | 8.9 to 12.8 | pass | 11.0 | pass | 11.0 (pass) | 12.2 (pass) |
| Region Sjælland, share aged 18 to 29 | 2016 | 12.5 | 10.3 to 14.7 | pass | 11.5 | pass | 12.0 (pass) | 12.9 (pass) |
| Region Sjælland, share aged 18 to 29 | 2025 | 12.0 | 9.9 to 14.2 | pass | 11.8 | pass | 12.0 (pass) | 12.9 (pass) |
| Region Syddanmark, share aged 18 to 29 | 2008 | 12.8 | 10.8 to 14.9 | pass | 12.6 | pass | 12.7 (pass) | 12.5 (pass) |
| Region Syddanmark, share aged 18 to 29 | 2016 | 14.5 | 12.2 to 16.8 | pass | 13.7 | pass | 13.4 (pass) | 13.5 (pass) |
| Region Syddanmark, share aged 18 to 29 | 2025 | 13.7 | 11.5 to 15.9 | pass | 13.5 | pass | 13.2 (pass) | 13.5 (pass) |
| Region Midtjylland, share aged 18 to 29 | 2008 | 14.7 | 12.4 to 17.0 | pass | 14.5 | pass | 14.4 (pass) | 13.6 (pass) |
| Region Midtjylland, share aged 18 to 29 | 2016 | 16.5 | 14.0 to 19.0 | pass | 15.9 | pass | 16.0 (pass) | 14.7 (pass) |
| Region Midtjylland, share aged 18 to 29 | 2025 | 16.4 | 13.9 to 18.9 | pass | 15.8 | pass | 16.0 (pass) | 14.4 (pass) |
| Region Nordjylland, share aged 18 to 29 | 2008 | 13.6 | 11.1 to 16.2 | pass | 13.1 | pass | 13.2 (pass) | 13.9 (pass) |
| Region Nordjylland, share aged 18 to 29 | 2016 | 15.7 | 12.9 to 18.6 | pass | 15.1 | pass | 15.1 (pass) | 13.4 (pass) |
| Region Nordjylland, share aged 18 to 29 | 2025 | 14.9 | 12.2 to 17.7 | pass | 14.5 | pass | 14.6 (pass) | 15.1 (pass) |
| Denmark as a whole, share aged 67 or more | 2008 | 13.6 | reported only | pass | 13.6 | reported | 13.6 | 13.6 |
| Denmark as a whole, share aged 67 or more | 2016 | 16.8 | reported only | pass | 17.2 | reported | 17.2 | 17.2 |
| Denmark as a whole, share aged 67 or more | 2025 | 18.8 | reported only | pass | 20.1 | reported | 20.1 | 20.0 |
| Copenhagen, share aged 67 or more | 2008 | 9.1 | 7.0 to 11.1 | open | 9.2 | pass | 9.2 (pass) | 8.9 (pass) |
| Copenhagen, share aged 67 or more | 2016 | 8.9 | 6.9 to 10.8 | open | 9.3 | pass | 9.5 (pass) | 9.9 (pass) |
| Copenhagen, share aged 67 or more | 2025 | 9.6 | 7.5 to 11.6 | open | 10.7 | pass | 10.8 (pass) | 10.7 (pass) |
| Aarhus, share aged 67 or more | 2008 | 10.7 | 8.0 to 13.3 | open | 10.7 | pass | 10.9 (pass) | 10.9 (pass) |
| Aarhus, share aged 67 or more | 2016 | 12.5 | 9.6 to 15.4 | open | 12.9 | pass | 13.2 (pass) | 13.5 (pass) |
| Aarhus, share aged 67 or more | 2025 | 13.7 | 10.7 to 16.8 | open | 14.9 | pass | 14.7 (pass) | 14.2 (pass) |
| Aalborg, share aged 67 or more | 2008 | 13.3 | 9.8 to 16.8 | open | 13.4 | pass | 13.9 (pass) | 12.9 (pass) |
| Aalborg, share aged 67 or more | 2016 | 15.4 | 11.6 to 19.3 | open | 16.1 | pass | 15.7 (pass) | 15.7 (pass) |
| Aalborg, share aged 67 or more | 2025 | 16.8 | 12.7 to 20.8 | open | 18.3 | pass | 18.0 (pass) | 18.4 (pass) |
| Odense, share aged 67 or more | 2008 | 12.9 | 9.4 to 16.4 | open | 12.8 | pass | 13.2 (pass) | 11.4 (pass) |
| Odense, share aged 67 or more | 2016 | 14.9 | 11.1 to 18.6 | open | 15.4 | pass | 15.6 (pass) | 16.4 (pass) |
| Odense, share aged 67 or more | 2025 | 16.2 | 12.2 to 20.2 | open | 17.3 | pass | 17.0 (pass) | 18.1 (pass) |
| Esbjerg, share aged 67 or more | 2008 | 13.2 | 9.1 to 17.3 | open | 13.7 | pass | 13.0 (pass) | 15.4 (pass) |
| Esbjerg, share aged 67 or more | 2016 | 17.1 | 12.2 to 22.0 | open | 17.7 | pass | 17.3 (pass) | 16.7 (pass) |
| Esbjerg, share aged 67 or more | 2025 | 20.6 | 15.0 to 26.3 | open | 21.9 | pass | 21.8 (pass) | 23.7 (pass) |
| Region Hovedstaden, share aged 67 or more | 2008 | 12.8 | 10.8 to 14.8 | open | 12.7 | pass | 12.7 (pass) | 12.2 (pass) |
| Region Hovedstaden, share aged 67 or more | 2016 | 14.8 | 12.6 to 17.0 | open | 15.1 | pass | 15.2 (pass) | 14.7 (pass) |
| Region Hovedstaden, share aged 67 or more | 2025 | 15.7 | 13.4 to 18.1 | open | 16.9 | pass | 16.7 (pass) | 15.9 (pass) |
| Region Sjælland, share aged 67 or more | 2008 | 14.4 | 11.8 to 16.9 | open | 14.4 | pass | 14.5 (pass) | 14.2 (pass) |
| Region Sjælland, share aged 67 or more | 2016 | 19.2 | 16.0 to 22.4 | open | 19.9 | pass | 19.8 (pass) | 18.9 (pass) |
| Region Sjælland, share aged 67 or more | 2025 | 21.8 | 18.3 to 25.3 | open | 23.7 | pass | 24.1 (pass) | 23.1 (pass) |
| Region Syddanmark, share aged 67 or more | 2008 | 14.5 | 12.1 to 16.8 | open | 14.6 | pass | 14.5 (pass) | 15.0 (pass) |
| Region Syddanmark, share aged 67 or more | 2016 | 18.1 | 15.3 to 21.0 | open | 18.5 | pass | 18.5 (pass) | 18.7 (pass) |
| Region Syddanmark, share aged 67 or more | 2025 | 20.8 | 17.6 to 24.0 | open | 22.3 | pass | 22.0 (pass) | 22.6 (pass) |
| Region Midtjylland, share aged 67 or more | 2008 | 12.8 | 10.7 to 14.9 | open | 12.9 | pass | 12.9 (pass) | 13.4 (pass) |
| Region Midtjylland, share aged 67 or more | 2016 | 16.1 | 13.6 to 18.7 | open | 16.3 | pass | 16.6 (pass) | 17.6 (pass) |
| Region Midtjylland, share aged 67 or more | 2025 | 18.5 | 15.6 to 21.3 | open | 19.4 | pass | 19.7 (pass) | 20.6 (pass) |
| Region Nordjylland, share aged 67 or more | 2008 | 14.7 | 11.9 to 17.5 | open | 14.8 | pass | 14.8 (pass) | 14.9 (pass) |
| Region Nordjylland, share aged 67 or more | 2016 | 18.3 | 15.0 to 21.5 | open | 18.8 | pass | 18.2 (pass) | 18.7 (pass) |
| Region Nordjylland, share aged 67 or more | 2025 | 21.1 | 17.4 to 24.8 | open | 22.3 | pass | 22.4 (pass) | 22.1 (pass) |
| Correlation of the mean age over the municipalities expecting 500 people or more | 2008 | — | at least 0.546 | pass | 0.969 | pass | 0.980 (pass) | 0.768 (pass) |
| Correlation of the mean age over the municipalities expecting 500 people or more | 2016 | — | at least 0.712 | pass | 0.981 | pass | 0.982 (pass) | 0.789 (pass) |
| Correlation of the mean age over the municipalities expecting 500 people or more | 2025 | — | at least 0.784 | pass | 0.987 | pass | 0.987 (pass) | 0.822 (pass) |
| Share working outside the home municipality | 2008 | 39.1 | 34.5 to 43.6 | open | 38.8 | pass | 39.2 (pass) | 38.7 (pass) |
| Share working outside the home municipality | 2016 | 43.1 | 38.1 to 48.1 | open | 41.8 | pass | 41.8 (pass) | 40.9 (pass) |
| Share working outside the home municipality | 2025 (jobs 2023) | 44.7 | 39.6 to 49.9 | open | 44.4 | pass | 44.1 (pass) | 44.3 (pass) |
| Share working across a region border | 2008 | 8.0 | 6.9 to 9.2 | open | 8.0 | pass | 7.9 (pass) | 7.4 (pass) |
| Share working across a region border | 2016 | 9.2 | 7.9 to 10.5 | open | 8.7 | pass | 8.7 (pass) | 8.7 (pass) |
| Share working across a region border | 2025 (jobs 2023) | 9.8 | 8.5 to 11.2 | open | 9.7 | pass | 9.6 (pass) | 9.2 (pass) |
| Copenhagen, jobs located there per employed resident | 2008 | 1.24 | 1.05 to 1.44 | pass | 1.17 | pass | 1.18 (pass) | 1.18 (pass) |
| Copenhagen, jobs located there per employed resident | 2016 | 1.19 | 1.01 to 1.37 | pass | 1.17 | pass | 1.18 (pass) | 1.23 (pass) |
| Copenhagen, jobs located there per employed resident | 2025 (jobs 2023) | 1.17 | 0.99 to 1.34 | pass | 1.17 | pass | 1.18 (pass) | 1.22 (pass) |
| Aarhus, jobs located there per employed resident | 2008 | 1.15 | 0.95 to 1.36 | pass | 1.15 | pass | 1.17 (pass) | 1.15 (pass) |
| Aarhus, jobs located there per employed resident | 2016 | 1.16 | 0.95 to 1.36 | pass | 1.17 | pass | 1.15 (pass) | 1.26 (pass) |
| Aarhus, jobs located there per employed resident | 2025 (jobs 2023) | 1.15 | 0.95 to 1.34 | pass | 1.16 | pass | 1.13 (pass) | 1.12 (pass) |
| Aalborg, jobs located there per employed resident | 2008 | 1.09 | 0.87 to 1.30 | pass | 1.08 | pass | 1.11 (pass) | 1.14 (pass) |
| Aalborg, jobs located there per employed resident | 2016 | 1.09 | 0.87 to 1.31 | pass | 1.07 | pass | 1.06 (pass) | 1.10 (pass) |
| Aalborg, jobs located there per employed resident | 2025 (jobs 2023) | 1.05 | 0.85 to 1.25 | pass | 1.04 | pass | 1.04 (pass) | 1.08 (pass) |
| Odense, jobs located there per employed resident | 2008 | 1.09 | 0.87 to 1.31 | pass | 1.10 | pass | 1.08 (pass) | 1.07 (pass) |
| Odense, jobs located there per employed resident | 2016 | 1.09 | 0.87 to 1.32 | pass | 1.05 | pass | 1.10 (pass) | 1.17 (pass) |
| Odense, jobs located there per employed resident | 2025 (jobs 2023) | 1.08 | 0.87 to 1.30 | pass | 1.09 | pass | 1.09 (pass) | 1.11 (pass) |
| Esbjerg, jobs located there per employed resident | 2008 | 1.07 | 0.83 to 1.32 | pass | 1.05 | pass | 1.03 (pass) | 1.12 (pass) |
| Esbjerg, jobs located there per employed resident | 2016 | 1.09 | 0.83 to 1.34 | pass | 1.07 | pass | 1.07 (pass) | 1.16 (pass) |
| Esbjerg, jobs located there per employed resident | 2025 (jobs 2023) | 1.07 | 0.83 to 1.32 | pass | 1.10 | pass | 1.11 (pass) | 1.01 (pass) |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2008 | — | at least 0.980 | pass | 0.9998 | pass | 0.9998 (pass) | 0.9983 (pass) |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2016 | — | at least 0.980 | pass | 0.9995 | pass | 0.9994 (pass) | 0.9979 (pass) |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2025 (jobs 2023) | — | at least 0.980 | pass | 0.9996 | pass | 0.9996 (pass) | 0.9969 (pass) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2008 | — | at least 0.977 | open | 0.9906 | pass | 0.989 (pass) | 0.914 (pass) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2016 | — | at least 0.977 | open | 0.9901 | pass | 0.989 (pass) | 0.914 (pass) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2025 (jobs 2023) | — | at least 0.980 | open | 0.990 | pass | 0.9910 (pass) | 0.920 (pass) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2008 | 8,159 | 7,262 to 9,056 | miss | 2,642 | **MISS** | 2,645 (miss) | 893 (miss) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2016 | 8,245 | 7,337 to 9,153 | miss | 2,754 | **MISS** | 2,733 (miss) | 880 (miss) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2025 (jobs 2023) | 8,426 | 7,494 to 9,358 | miss | 2,907 | **MISS** | 2,979 (miss) | 955 (miss) |
| Share of main November jobs at workplaces of 100 or more | 2008 | 36.0 | 31.8 to 40.3 | pass | 33.8 | pass | 33.9 (pass) | 7.7 (miss) |
| Share of main November jobs at workplaces of 100 or more | 2016 | 36.0 | 31.8 to 40.3 | pass | 32.1 | pass | 33.4 (pass) | 11.1 (miss) |
| Share of main November jobs at workplaces of 100 or more | 2025 (jobs 2023) | 36.0 | 31.8 to 40.2 | pass | 34.3 | pass | 34.2 (pass) | 8.1 (miss) |
| People who moved to another municipality, per 100 people | 2008 | 5.01 | 4.19 to 5.83 | pass | 4.69 | pass | 4.86 (pass) | 4.67 (pass) |
| People who moved to another municipality, per 100 people | 2016 | 5.62 | 4.74 to 6.51 | pass | 5.31 | pass | 5.36 (pass) | 5.12 (pass) |
| People who moved to another municipality, per 100 people | 2025 | 5.55 | 4.68 to 6.42 | pass | 5.43 | pass | 5.23 (pass) | 5.12 (pass) |
| … of whom across a region border | 2008 | 36.1 | 29.4 to 42.7 | pass | 37.8 | pass | 39.1 (pass) | 36.4 (pass) |
| … of whom across a region border | 2016 | 34.9 | 28.6 to 41.1 | pass | 36.6 | pass | 36.5 (pass) | 37.7 (pass) |
| … of whom across a region border | 2025 | 33.5 | 27.5 to 39.6 | pass | 35.2 | pass | 34.9 (pass) | 36.0 (pass) |
| Denmark as a whole, share of immigrants and descendants | 2008 | 9.5 | 8.3 to 10.8 | miss | 6.9 | **MISS** | 6.9 (miss) | 6.1 (miss) |
| Denmark as a whole, share of immigrants and descendants | 2016 | 12.9 | 11.3 to 14.5 | miss | 6.6 | **MISS** | 6.6 (miss) | 5.8 (miss) |
| Denmark as a whole, share of immigrants and descendants | 2025 | 16.8 | 14.7 to 18.8 | miss | 6.2 | **MISS** | 6.3 (miss) | 5.5 (miss) |
| Capital municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 1.70 | 1.43 to 1.97 | pass | 1.66 | pass | 1.67 (pass) | 1.59 (pass) |
| Capital municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 1.57 | 1.31 to 1.82 | pass | 1.55 | pass | 1.56 (pass) | 1.51 (pass) |
| Capital municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 1.53 | 1.28 to 1.79 | pass | 1.46 | pass | 1.48 (pass) | 1.38 (pass) |
| Capital municipalities, share of immigrants and descendants | 2008 | 16.2 | reported only | pass | 11.4 | reported | 11.5 | 9.8 |
| Capital municipalities, share of immigrants and descendants | 2016 | 20.2 | reported only | pass | 10.3 | reported | 10.4 | 8.8 |
| Capital municipalities, share of immigrants and descendants | 2025 | 25.8 | reported only | pass | 9.1 | reported | 9.3 | 7.6 |
| Metropolitan municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 1.25 | 1.00 to 1.49 | pass | 1.22 | pass | 1.21 (pass) | 1.15 (pass) |
| Metropolitan municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 1.13 | 0.90 to 1.36 | pass | 1.09 | pass | 1.10 (pass) | 0.94 (pass) |
| Metropolitan municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 1.01 | 0.79 to 1.23 | pass | 0.99 | pass | 1.00 (pass) | 0.96 (pass) |
| Metropolitan municipalities, share of immigrants and descendants | 2008 | 11.9 | reported only | pass | 8.4 | reported | 8.3 | 7.1 |
| Metropolitan municipalities, share of immigrants and descendants | 2016 | 14.6 | reported only | pass | 7.2 | reported | 7.3 | 5.5 |
| Metropolitan municipalities, share of immigrants and descendants | 2025 | 17.0 | reported only | pass | 6.2 | reported | 6.2 | 5.3 |
| Provincial municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 0.79 | 0.63 to 0.94 | pass | 0.79 | pass | 0.79 (pass) | 0.80 (pass) |
| Provincial municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 0.82 | 0.66 to 0.98 | pass | 0.83 | pass | 0.81 (pass) | 0.83 (pass) |
| Provincial municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 0.81 | 0.65 to 0.97 | pass | 0.83 | pass | 0.82 (pass) | 0.77 (pass) |
| Provincial municipalities, share of immigrants and descendants | 2008 | 7.5 | reported only | pass | 5.4 | reported | 5.4 | 4.9 |
| Provincial municipalities, share of immigrants and descendants | 2016 | 10.5 | reported only | pass | 5.5 | reported | 5.4 | 4.8 |
| Provincial municipalities, share of immigrants and descendants | 2025 | 13.6 | reported only | pass | 5.2 | reported | 5.1 | 4.3 |
| Commuter municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 0.57 | 0.44 to 0.70 | pass | 0.61 | pass | 0.60 (pass) | 0.71 (pass) |
| Commuter municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 0.64 | 0.49 to 0.79 | pass | 0.66 | pass | 0.67 (pass) | 0.77 (pass) |
| Commuter municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 0.67 | 0.52 to 0.83 | pass | 0.74 | pass | 0.72 (pass) | 0.81 (pass) |
| Commuter municipalities, share of immigrants and descendants | 2008 | 5.5 | reported only | pass | 4.2 | reported | 4.1 | 4.4 |
| Commuter municipalities, share of immigrants and descendants | 2016 | 8.3 | reported only | pass | 4.4 | reported | 4.4 | 4.5 |
| Commuter municipalities, share of immigrants and descendants | 2025 | 11.3 | reported only | pass | 4.6 | reported | 4.5 | 4.5 |
| Rural municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 0.59 | 0.47 to 0.72 | pass | 0.62 | pass | 0.62 (pass) | 0.63 (pass) |
| Rural municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 0.65 | 0.51 to 0.79 | pass | 0.67 | pass | 0.65 (pass) | 0.71 (pass) |
| Rural municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 0.70 | 0.55 to 0.86 | pass | 0.75 | pass | 0.74 (pass) | 0.88 (pass) |
| Rural municipalities, share of immigrants and descendants | 2008 | 5.6 | reported only | pass | 4.3 | reported | 4.3 | 3.9 |
| Rural municipalities, share of immigrants and descendants | 2016 | 8.4 | reported only | pass | 4.4 | reported | 4.3 | 4.2 |
| Rural municipalities, share of immigrants and descendants | 2025 | 11.8 | reported only | pass | 4.7 | reported | 4.6 | 4.9 |
| Correlation of that share over the municipalities expecting 500 people or more | 2008 | — | at least 0.905 | pass | 0.9950 | pass | 0.9968 (pass) | 0.854 (pass) |
| Correlation of that share over the municipalities expecting 500 people or more | 2016 | — | at least 0.847 | pass | 0.984 | pass | 0.986 (pass) | 0.757 (pass) |
| Correlation of that share over the municipalities expecting 500 people or more | 2025 | — | at least 0.838 | pass | 0.983 | pass | 0.9901 (pass) | 0.721 (pass) |

## Names, headers and types against the published 10,000 files

Compared with the published files of version 0.11.1 (a copy of `sandbox/out` and `sandbox/out_stata` as they stood before this commit, kept in `runs/scratch_scale/fix/published011`), for the full and for the quick build:

- **File names:** the same 295 CSVs (and `README.md`) and the same 293 Stata files (with `kom.dta`). Nothing is only in one.
- **CSV headers:** identical in every file. `variables.csv` is byte for byte the same, so every variable is stored as the same kind (text, number, date).
- **Stata variables:** the same names in the same order in every file (3,991 variables compared). Text is text, a whole number is a whole number and a decimal number a decimal number everywhere: no variable changed kind in either build (in the first build `gf_oms` in the 15 FIRM files had become `double`, because the largest turnover was above what `long` holds; with smaller large workplaces it is `long` again).
- **Stata storage widths do differ, and this is not new.** `export_stata.py` gives each whole-number variable the smallest type that holds the values of that file, so the width follows the data; the published files already differ from year to year in the same way. Full build against published: 32 variables in single files have another whole-number width (`afg_afgald` in KRAF, `afg_boedeblb` in KRAF, `afg_bstrflgd` in KRAF, `alder_amr` in RAS, `alder` in BEF, `pantakt` in IND, `sig_sigtald` in KRSI). Quick build against published: 13 (`afg_bstrflgd` in KRAF, `alder_amr` in RAS, `alder` in BEF, `v_diagnosealder` in T_TUMOR). The review asked that the storage types be pinned and the exported schema tested. That was NOT done: a fixed type per variable needs a table committed with the release (and a choice between the smallest type and the 8-byte numbers of the real SAS files), which is the owner's to decide with the release.
- Stata 18 opened `bef2023`, `idan2023`, `idas2023`, `ind2023`, `firm2022` and `kom` of the full build and merged the first four on `pnr` and `lbnr` (52,410 main jobs, all matched); `bop_vfra >= foed_dag` holds for every row of `bef2023`. `check_package.py` on the quick build: 36 of 36 tests pass.
