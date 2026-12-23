# The new geography: what the check found

Run on 23 December 2026 with the generator of the commit that adds this file (version `0.12.0-dev`, seed 20080101, planted effect off). The bands are those of `sandbox/geo_tests.json` (`GEO_TESTS.md`), fixed before any of the new geography was built; none was moved. Every tested value is printed, pass or miss. The numbers are in `sandbox/geo_results.json`. A band is for 100,000 people, so only the full build is judged; the quick build of 10,000 is shown beside it and its verdict decides nothing.

## The two builds

| | Full: `DATAMARK_N=100000` | Quick: the default, 10,000 |
|---|---|---|
| Every check of the generator on, exit code | 0 | 0 |
| Wall time (`/usr/bin/time -l`) | 811 s (13.5 minutes) | 83 s |
| CPU time (user) | 580 s | 48 s |
| Peak memory (maximum resident set size) | 5.27 GiB | 0.78 GiB |
| People on 31 December 2008, 2016, 2025 | 100,093, 100,229, 99,356 | 10,020, 10,055, 9,958 |
| Agrees with replication code (conformance) | 86 of 92 | 86 of 92 |
| geo_check: pass, miss, not measured, of 138 tested values | 126, 12, 0 | 115, 23, 0 (against bands for 100,000) |
| … of the 6 said in advance to miss | 6 miss | 6 miss |

Both builds ran in a scratch copy of the generator on the external drive; wall time includes writing the files there. The 10,000 build and its Stata export ran during the first minutes of the 100,000 build. macOS reports a second memory figure, the peak memory footprint: 6.80 GiB for the full build and 0.76 GiB for the quick one. Between the two sizes no personal number and no family number is shared (BEF of every year: 11,761 and 117,990 PNR, 11,256 and 112,357 family numbers, 0 in both), and no property number in `REAL` has two loans in either. Workplace, firm and pension contract numbers were not compared.

## The misses of the full build (12)

| Measure | Year | Sandbox | Denmark | Band at 100,000 | Expected in advance |
|---|---|---|---|---|---|
| Share working outside the home municipality | 2016 | 51.0 | 43.1 | 38.1 to 48.1 | open |
| Share working outside the home municipality | 2025 (jobs 2023) | 54.6 | 44.7 | 39.6 to 49.9 | open |
| Share working across a region border | 2016 | 14.4 | 9.2 | 7.9 to 10.5 | open |
| Share working across a region border | 2025 (jobs 2023) | 16.1 | 9.8 | 8.5 to 11.2 | open |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2016 | 0.976 | — | at least 0.977 | open |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2025 (jobs 2023) | 0.974 | — | at least 0.980 | open |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2008 | 2,826 | 8,159 | 7,262 to 9,056 | miss |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2016 | 3,750 | 8,245 | 7,337 to 9,153 | miss |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2025 (jobs 2023) | 4,028 | 8,426 | 7,494 to 9,358 | miss |
| Denmark as a whole, share of immigrants and descendants | 2008 | 6.9 | 9.5 | 8.3 to 10.8 | miss |
| Denmark as a whole, share of immigrants and descendants | 2016 | 6.6 | 12.9 | 11.3 to 14.5 | miss |
| Denmark as a whole, share of immigrants and descendants | 2025 | 6.2 | 16.8 | 14.7 to 18.8 | miss |

Six of the twelve were said in advance to miss (the pairs of municipalities, and the national share of immigrants and descendants: nobody immigrates). The other six are all about where people work in the later years, were marked *open* in advance, and have one cause, which is a rule and not a fault in the code: people keep their job when they move home. Measured on the full build: of the main November jobs of people who lived in the same municipality on every 31 December since 2007, 42.7% were outside the home municipality in 2016 and 45.2% in 2023 (Denmark 43.1% and 44.7%), and 9.4% and 9.9% across a region border (Denmark 9.2% and 9.8%); of the jobs of everyone else, 63.4% and 60.5% were outside the home municipality and 21.9% and 19.9% across a region border. Nothing was changed to repair these misses and no band was moved. Everything about where people live, the ages inside the areas, the moves, where the jobs are, the large workplaces and where immigrants and descendants live passes at 100,000.

## Small municipalities and the largest misses (full build)

- pop_largest_miss 2008: Kalundborg 0.93 against 0.90; Aalborg 3.53 against 3.56; Odense 3.38 against 3.41; Aarhus 5.47 against 5.49; Frederiksberg 1.74 against 1.72; Greve 0.89 against 0.87
- pop_outside 2008: none
- pop_fewest 2008: Læsø 40; Fanø 56; Samsø 69
- pop_largest_miss 2016: Aarhus 5.78 against 5.84; Odense 3.44 against 3.49; Ringkøbing-Skjern 0.97 against 0.99; Gentofte 1.34 against 1.32; Brøndby 0.63 against 0.62; Syddjurs 0.75 against 0.73
- pop_outside 2016: none
- pop_fewest 2016: Læsø 35; Fanø 59; Samsø 68
- pop_largest_miss 2025: Copenhagen 11.08 against 11.15; Aarhus 6.21 against 6.28; Odense 3.52 against 3.54; Vejle 2.02 against 2.05; Herlev 0.55 against 0.53; Lyngby-Taarbæk 0.99 against 0.97
- pop_outside 2025: none
- pop_fewest 2025: Læsø 29; Fanø 58; Samsø 64

## Every value

Quick: the value in the build of 10,000, and in brackets its verdict when only the noise part of the band is widened to that size.

| Measure | Year | Denmark | Band at 100,000 | Expected | Full (100,000) | Verdict | Quick (10,000) |
|---|---|---|---|---|---|---|---|
| Correlation of the 98 municipalities' shares of the population | 2008 | — | at least 0.9970 | pass | 1.0000 | pass | 0.9995 (pass) |
| Correlation of the 98 municipalities' shares of the population | 2016 | — | at least 0.9976 | pass | 1.0000 | pass | 0.9995 (pass) |
| Correlation of the 98 municipalities' shares of the population | 2025 | — | at least 0.9979 | pass | 1.0000 | pass | 0.9996 (pass) |
| People in the wrong municipality (half the sum of the 98 absolute misses of the shares) | 2008 | 0.0 | at most 2.8 | pass | 0.3 | pass | 1.3 (pass) |
| People in the wrong municipality (half the sum of the 98 absolute misses of the shares) | 2016 | 0.0 | at most 2.6 | pass | 0.3 | pass | 1.4 (pass) |
| People in the wrong municipality (half the sum of the 98 absolute misses of the shares) | 2025 | 0.0 | at most 2.6 | pass | 0.4 | pass | 1.3 (pass) |
| Largest miss of one municipality's share | 2008 | 0.00 | at most 0.48 | pass | 0.03 | pass | 0.15 (pass) |
| Largest miss of one municipality's share | 2016 | 0.00 | at most 0.47 | pass | 0.05 | pass | 0.15 (pass) |
| Largest miss of one municipality's share | 2025 | 0.00 | at most 0.46 | pass | 0.07 | pass | 0.17 (pass) |
| Municipalities with nobody | 2008 | 0 | at most 0 | pass | 0 | pass | 0 (pass) |
| Municipalities with nobody | 2016 | 0 | at most 0 | pass | 0 | pass | 0 (pass) |
| Municipalities with nobody | 2025 | 0 | at most 0 | pass | 0 | pass | 0 (pass) |
| Municipalities outside their own band (3 sd of noise + a tenth of their expected people) | 2008 | 0 | at most 2 | pass | 0 | pass | 0 (pass) |
| Municipalities outside their own band (3 sd of noise + a tenth of their expected people) | 2016 | 0 | at most 2 | pass | 0 | pass | 0 (pass) |
| Municipalities outside their own band (3 sd of noise + a tenth of their expected people) | 2025 | 0 | at most 2 | pass | 0 | pass | 0 (pass) |
| Denmark as a whole, share aged 18 to 29 | 2008 | 13.9 | reported only | pass | 13.7 | reported | 13.7 |
| Denmark as a whole, share aged 18 to 29 | 2016 | 15.8 | reported only | pass | 14.8 | reported | 14.7 |
| Denmark as a whole, share aged 18 to 29 | 2025 | 15.4 | reported only | pass | 14.6 | reported | 14.6 |
| Copenhagen, share aged 18 to 29 | 2008 | 24.4 | 20.5 to 28.4 | pass | 23.8 | pass | 24.1 (pass) |
| Copenhagen, share aged 18 to 29 | 2016 | 26.4 | 22.3 to 30.6 | pass | 24.7 | pass | 23.3 (pass) |
| Copenhagen, share aged 18 to 29 | 2025 | 24.9 | 21.0 to 28.8 | pass | 22.4 | pass | 21.8 (pass) |
| Aarhus, share aged 18 to 29 | 2008 | 23.2 | 18.9 to 27.5 | pass | 22.8 | pass | 21.9 (pass) |
| Aarhus, share aged 18 to 29 | 2016 | 26.4 | 21.8 to 31.1 | pass | 25.5 | pass | 25.7 (pass) |
| Aarhus, share aged 18 to 29 | 2025 | 27.5 | 22.8 to 32.2 | pass | 26.2 | pass | 24.9 (pass) |
| Aalborg, share aged 18 to 29 | 2008 | 18.6 | 14.5 to 22.7 | pass | 18.2 | pass | 17.6 (pass) |
| Aalborg, share aged 18 to 29 | 2016 | 22.6 | 18.0 to 27.3 | pass | 22.2 | pass | 19.6 (pass) |
| Aalborg, share aged 18 to 29 | 2025 | 21.5 | 17.1 to 26.0 | pass | 20.7 | pass | 17.6 (pass) |
| Odense, share aged 18 to 29 | 2008 | 18.5 | 14.3 to 22.6 | pass | 18.3 | pass | 16.9 (pass) |
| Odense, share aged 18 to 29 | 2016 | 22.6 | 17.9 to 27.3 | pass | 20.8 | pass | 21.8 (pass) |
| Odense, share aged 18 to 29 | 2025 | 22.0 | 17.4 to 26.6 | pass | 21.0 | pass | 21.8 (pass) |
| Esbjerg, share aged 18 to 29 | 2008 | 14.1 | 10.1 to 18.2 | pass | 13.6 | pass | 15.2 (pass) |
| Esbjerg, share aged 18 to 29 | 2016 | 15.6 | 11.2 to 20.0 | pass | 14.4 | pass | 15.1 (pass) |
| Esbjerg, share aged 18 to 29 | 2025 | 13.9 | 9.8 to 18.1 | pass | 13.3 | pass | 13.0 (pass) |
| Region Hovedstaden, share aged 18 to 29 | 2008 | 15.6 | 13.3 to 17.9 | pass | 15.4 | pass | 15.6 (pass) |
| Region Hovedstaden, share aged 18 to 29 | 2016 | 17.7 | 15.2 to 20.3 | pass | 16.2 | pass | 16.0 (pass) |
| Region Hovedstaden, share aged 18 to 29 | 2025 | 17.4 | 15.0 to 19.9 | pass | 15.9 | pass | 15.6 (pass) |
| Region Sjælland, share aged 18 to 29 | 2008 | 10.8 | 8.9 to 12.8 | pass | 11.0 | pass | 11.2 (pass) |
| Region Sjælland, share aged 18 to 29 | 2016 | 12.5 | 10.3 to 14.7 | pass | 11.5 | pass | 12.6 (pass) |
| Region Sjælland, share aged 18 to 29 | 2025 | 12.0 | 9.9 to 14.2 | pass | 11.4 | pass | 12.2 (pass) |
| Region Syddanmark, share aged 18 to 29 | 2008 | 12.8 | 10.8 to 14.9 | pass | 12.8 | pass | 12.4 (pass) |
| Region Syddanmark, share aged 18 to 29 | 2016 | 14.5 | 12.2 to 16.8 | pass | 13.5 | pass | 13.5 (pass) |
| Region Syddanmark, share aged 18 to 29 | 2025 | 13.7 | 11.5 to 15.9 | pass | 13.3 | pass | 14.1 (pass) |
| Region Midtjylland, share aged 18 to 29 | 2008 | 14.7 | 12.4 to 17.0 | pass | 14.3 | pass | 14.5 (pass) |
| Region Midtjylland, share aged 18 to 29 | 2016 | 16.5 | 14.0 to 19.0 | pass | 16.0 | pass | 16.0 (pass) |
| Region Midtjylland, share aged 18 to 29 | 2025 | 16.4 | 13.9 to 18.9 | pass | 15.9 | pass | 15.1 (pass) |
| Region Nordjylland, share aged 18 to 29 | 2008 | 13.6 | 11.1 to 16.2 | pass | 13.3 | pass | 12.4 (pass) |
| Region Nordjylland, share aged 18 to 29 | 2016 | 15.7 | 12.9 to 18.6 | pass | 15.3 | pass | 14.0 (pass) |
| Region Nordjylland, share aged 18 to 29 | 2025 | 14.9 | 12.2 to 17.7 | pass | 14.5 | pass | 14.3 (pass) |
| Denmark as a whole, share aged 67 or more | 2008 | 13.6 | reported only | pass | 13.6 | reported | 13.6 |
| Denmark as a whole, share aged 67 or more | 2016 | 16.8 | reported only | pass | 17.2 | reported | 17.2 |
| Denmark as a whole, share aged 67 or more | 2025 | 18.8 | reported only | pass | 20.0 | reported | 20.3 |
| Copenhagen, share aged 67 or more | 2008 | 9.1 | 7.0 to 11.1 | open | 9.0 | pass | 8.0 (pass) |
| Copenhagen, share aged 67 or more | 2016 | 8.9 | 6.9 to 10.8 | open | 9.5 | pass | 9.7 (pass) |
| Copenhagen, share aged 67 or more | 2025 | 9.6 | 7.5 to 11.6 | open | 10.5 | pass | 11.0 (pass) |
| Aarhus, share aged 67 or more | 2008 | 10.7 | 8.0 to 13.3 | open | 10.9 | pass | 10.5 (pass) |
| Aarhus, share aged 67 or more | 2016 | 12.5 | 9.6 to 15.4 | open | 13.1 | pass | 11.5 (pass) |
| Aarhus, share aged 67 or more | 2025 | 13.7 | 10.7 to 16.8 | open | 14.6 | pass | 14.4 (pass) |
| Aalborg, share aged 67 or more | 2008 | 13.3 | 9.8 to 16.8 | open | 13.3 | pass | 12.1 (pass) |
| Aalborg, share aged 67 or more | 2016 | 15.4 | 11.6 to 19.3 | open | 16.0 | pass | 15.3 (pass) |
| Aalborg, share aged 67 or more | 2025 | 16.8 | 12.7 to 20.8 | open | 17.5 | pass | 19.6 (pass) |
| Odense, share aged 67 or more | 2008 | 12.9 | 9.4 to 16.4 | open | 12.5 | pass | 13.1 (pass) |
| Odense, share aged 67 or more | 2016 | 14.9 | 11.1 to 18.6 | open | 15.4 | pass | 15.6 (pass) |
| Odense, share aged 67 or more | 2025 | 16.2 | 12.2 to 20.2 | open | 17.0 | pass | 18.2 (pass) |
| Esbjerg, share aged 67 or more | 2008 | 13.2 | 9.1 to 17.3 | open | 13.4 | pass | 13.2 (pass) |
| Esbjerg, share aged 67 or more | 2016 | 17.1 | 12.2 to 22.0 | open | 17.3 | pass | 17.6 (pass) |
| Esbjerg, share aged 67 or more | 2025 | 20.6 | 15.0 to 26.3 | open | 21.9 | pass | 23.2 (pass) |
| Region Hovedstaden, share aged 67 or more | 2008 | 12.8 | 10.8 to 14.8 | open | 12.6 | pass | 12.2 (pass) |
| Region Hovedstaden, share aged 67 or more | 2016 | 14.8 | 12.6 to 17.0 | open | 15.1 | pass | 14.7 (pass) |
| Region Hovedstaden, share aged 67 or more | 2025 | 15.7 | 13.4 to 18.1 | open | 16.8 | pass | 17.5 (pass) |
| Region Sjælland, share aged 67 or more | 2008 | 14.4 | 11.8 to 16.9 | open | 14.5 | pass | 15.0 (pass) |
| Region Sjælland, share aged 67 or more | 2016 | 19.2 | 16.0 to 22.4 | open | 19.7 | pass | 20.7 (pass) |
| Region Sjælland, share aged 67 or more | 2025 | 21.8 | 18.3 to 25.3 | open | 23.2 | pass | 24.6 (pass) |
| Region Syddanmark, share aged 67 or more | 2008 | 14.5 | 12.1 to 16.8 | open | 14.6 | pass | 14.9 (pass) |
| Region Syddanmark, share aged 67 or more | 2016 | 18.1 | 15.3 to 21.0 | open | 18.6 | pass | 18.9 (pass) |
| Region Syddanmark, share aged 67 or more | 2025 | 20.8 | 17.6 to 24.0 | open | 21.9 | pass | 22.1 (pass) |
| Region Midtjylland, share aged 67 or more | 2008 | 12.8 | 10.7 to 14.9 | open | 12.9 | pass | 12.7 (pass) |
| Region Midtjylland, share aged 67 or more | 2016 | 16.1 | 13.6 to 18.7 | open | 16.3 | pass | 15.7 (pass) |
| Region Midtjylland, share aged 67 or more | 2025 | 18.5 | 15.6 to 21.3 | open | 19.5 | pass | 19.0 (pass) |
| Region Nordjylland, share aged 67 or more | 2008 | 14.7 | 11.9 to 17.5 | open | 14.8 | pass | 15.4 (pass) |
| Region Nordjylland, share aged 67 or more | 2016 | 18.3 | 15.0 to 21.5 | open | 18.9 | pass | 20.1 (pass) |
| Region Nordjylland, share aged 67 or more | 2025 | 21.1 | 17.4 to 24.8 | open | 22.6 | pass | 22.9 (pass) |
| Correlation of the mean age over the municipalities expecting 500 people or more | 2008 | — | at least 0.546 | pass | 0.980 | pass | 0.712 (pass) |
| Correlation of the mean age over the municipalities expecting 500 people or more | 2016 | — | at least 0.712 | pass | 0.985 | pass | 0.795 (pass) |
| Correlation of the mean age over the municipalities expecting 500 people or more | 2025 | — | at least 0.784 | pass | 0.989 | pass | 0.889 (pass) |
| Share working outside the home municipality | 2008 | 39.1 | 34.5 to 43.6 | open | 39.8 | pass | 43.9 (pass) |
| Share working outside the home municipality | 2016 | 43.1 | 38.1 to 48.1 | open | 51.0 | **MISS** | 57.7 (miss) |
| Share working outside the home municipality | 2025 (jobs 2023) | 44.7 | 39.6 to 49.9 | open | 54.6 | **MISS** | 62.7 (miss) |
| Share working across a region border | 2008 | 8.0 | 6.9 to 9.2 | open | 8.8 | pass | 10.8 (miss) |
| Share working across a region border | 2016 | 9.2 | 7.9 to 10.5 | open | 14.4 | **MISS** | 17.7 (miss) |
| Share working across a region border | 2025 (jobs 2023) | 9.8 | 8.5 to 11.2 | open | 16.1 | **MISS** | 22.7 (miss) |
| Copenhagen, jobs located there per employed resident | 2008 | 1.24 | 1.05 to 1.44 | pass | 1.13 | pass | 1.43 (pass) |
| Copenhagen, jobs located there per employed resident | 2016 | 1.19 | 1.01 to 1.37 | pass | 1.16 | pass | 1.74 (miss) |
| Copenhagen, jobs located there per employed resident | 2025 (jobs 2023) | 1.17 | 0.99 to 1.34 | pass | 1.17 | pass | 1.27 (pass) |
| Aarhus, jobs located there per employed resident | 2008 | 1.15 | 0.95 to 1.36 | pass | 1.14 | pass | 1.44 (pass) |
| Aarhus, jobs located there per employed resident | 2016 | 1.16 | 0.95 to 1.36 | pass | 1.19 | pass | 1.30 (pass) |
| Aarhus, jobs located there per employed resident | 2025 (jobs 2023) | 1.15 | 0.95 to 1.34 | pass | 1.16 | pass | 1.72 (miss) |
| Aalborg, jobs located there per employed resident | 2008 | 1.09 | 0.87 to 1.30 | pass | 1.08 | pass | 1.19 (pass) |
| Aalborg, jobs located there per employed resident | 2016 | 1.09 | 0.87 to 1.31 | pass | 1.06 | pass | 1.21 (pass) |
| Aalborg, jobs located there per employed resident | 2025 (jobs 2023) | 1.05 | 0.85 to 1.25 | pass | 1.07 | pass | 1.11 (pass) |
| Odense, jobs located there per employed resident | 2008 | 1.09 | 0.87 to 1.31 | pass | 1.07 | pass | 1.58 (miss) |
| Odense, jobs located there per employed resident | 2016 | 1.09 | 0.87 to 1.32 | pass | 1.07 | pass | 1.07 (pass) |
| Odense, jobs located there per employed resident | 2025 (jobs 2023) | 1.08 | 0.87 to 1.30 | pass | 1.06 | pass | 1.62 (miss) |
| Esbjerg, jobs located there per employed resident | 2008 | 1.07 | 0.83 to 1.32 | pass | 1.09 | pass | 0.99 (pass) |
| Esbjerg, jobs located there per employed resident | 2016 | 1.09 | 0.83 to 1.34 | pass | 1.09 | pass | 1.12 (pass) |
| Esbjerg, jobs located there per employed resident | 2025 (jobs 2023) | 1.07 | 0.83 to 1.32 | pass | 1.10 | pass | 1.14 (pass) |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2008 | — | at least 0.980 | pass | 0.9997 | pass | 0.9966 (pass) |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2016 | — | at least 0.980 | pass | 0.9995 | pass | 0.988 (pass) |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2025 (jobs 2023) | — | at least 0.980 | pass | 0.9997 | pass | 0.986 (pass) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2008 | — | at least 0.977 | open | 0.989 | pass | 0.925 (pass) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2016 | — | at least 0.977 | open | 0.976 | **MISS** | 0.869 (pass) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2025 (jobs 2023) | — | at least 0.980 | open | 0.974 | **MISS** | 0.831 (pass) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2008 | 8,159 | 7,262 to 9,056 | miss | 2,826 | **MISS** | 917 (miss) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2016 | 8,245 | 7,337 to 9,153 | miss | 3,750 | **MISS** | 1,188 (miss) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2025 (jobs 2023) | 8,426 | 7,494 to 9,358 | miss | 4,028 | **MISS** | 1,406 (miss) |
| Share of main November jobs at workplaces of 100 or more | 2008 | 36.0 | 31.8 to 40.3 | pass | 35.0 | pass | 33.6 (pass) |
| Share of main November jobs at workplaces of 100 or more | 2016 | 36.0 | 31.8 to 40.3 | pass | 34.9 | pass | 34.2 (pass) |
| Share of main November jobs at workplaces of 100 or more | 2025 (jobs 2023) | 36.0 | 31.8 to 40.2 | pass | 35.1 | pass | 34.3 (pass) |
| People who moved to another municipality, per 100 people | 2008 | 5.01 | 4.19 to 5.83 | pass | 4.92 | pass | 4.85 (pass) |
| People who moved to another municipality, per 100 people | 2016 | 5.62 | 4.74 to 6.51 | pass | 5.73 | pass | 5.61 (pass) |
| People who moved to another municipality, per 100 people | 2025 | 5.55 | 4.68 to 6.42 | pass | 5.63 | pass | 5.61 (pass) |
| … of whom across a region border | 2008 | 36.1 | 29.4 to 42.7 | pass | 36.9 | pass | 33.5 (pass) |
| … of whom across a region border | 2016 | 34.9 | 28.6 to 41.1 | pass | 36.5 | pass | 36.7 (pass) |
| … of whom across a region border | 2025 | 33.5 | 27.5 to 39.6 | pass | 35.4 | pass | 35.6 (pass) |
| Denmark as a whole, share of immigrants and descendants | 2008 | 9.5 | 8.3 to 10.8 | miss | 6.9 | **MISS** | 6.1 (miss) |
| Denmark as a whole, share of immigrants and descendants | 2016 | 12.9 | 11.3 to 14.5 | miss | 6.6 | **MISS** | 5.9 (miss) |
| Denmark as a whole, share of immigrants and descendants | 2025 | 16.8 | 14.7 to 18.8 | miss | 6.2 | **MISS** | 5.5 (miss) |
| Capital municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 1.70 | 1.43 to 1.97 | pass | 1.68 | pass | 1.61 (pass) |
| Capital municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 1.57 | 1.31 to 1.82 | pass | 1.56 | pass | 1.47 (pass) |
| Capital municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 1.53 | 1.28 to 1.79 | pass | 1.47 | pass | 1.41 (pass) |
| Capital municipalities, share of immigrants and descendants | 2008 | 16.2 | reported only | pass | 11.5 | reported | 9.9 |
| Capital municipalities, share of immigrants and descendants | 2016 | 20.2 | reported only | pass | 10.3 | reported | 8.7 |
| Capital municipalities, share of immigrants and descendants | 2025 | 25.8 | reported only | pass | 9.1 | reported | 7.7 |
| Metropolitan municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 1.25 | 1.00 to 1.49 | pass | 1.22 | pass | 1.21 (pass) |
| Metropolitan municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 1.13 | 0.90 to 1.36 | pass | 1.07 | pass | 1.11 (pass) |
| Metropolitan municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 1.01 | 0.79 to 1.23 | pass | 0.99 | pass | 1.07 (pass) |
| Metropolitan municipalities, share of immigrants and descendants | 2008 | 11.9 | reported only | pass | 8.4 | reported | 7.4 |
| Metropolitan municipalities, share of immigrants and descendants | 2016 | 14.6 | reported only | pass | 7.1 | reported | 6.6 |
| Metropolitan municipalities, share of immigrants and descendants | 2025 | 17.0 | reported only | pass | 6.2 | reported | 5.9 |
| Provincial municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 0.79 | 0.63 to 0.94 | pass | 0.78 | pass | 0.83 (pass) |
| Provincial municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 0.82 | 0.66 to 0.98 | pass | 0.83 | pass | 0.84 (pass) |
| Provincial municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 0.81 | 0.65 to 0.97 | pass | 0.83 | pass | 0.89 (pass) |
| Provincial municipalities, share of immigrants and descendants | 2008 | 7.5 | reported only | pass | 5.3 | reported | 5.1 |
| Provincial municipalities, share of immigrants and descendants | 2016 | 10.5 | reported only | pass | 5.5 | reported | 5.0 |
| Provincial municipalities, share of immigrants and descendants | 2025 | 13.6 | reported only | pass | 5.2 | reported | 4.9 |
| Commuter municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 0.57 | 0.44 to 0.70 | pass | 0.59 | pass | 0.57 (pass) |
| Commuter municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 0.64 | 0.49 to 0.79 | pass | 0.66 | pass | 0.75 (pass) |
| Commuter municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 0.67 | 0.52 to 0.83 | pass | 0.71 | pass | 0.69 (pass) |
| Commuter municipalities, share of immigrants and descendants | 2008 | 5.5 | reported only | pass | 4.0 | reported | 3.5 |
| Commuter municipalities, share of immigrants and descendants | 2016 | 8.3 | reported only | pass | 4.3 | reported | 4.4 |
| Commuter municipalities, share of immigrants and descendants | 2025 | 11.3 | reported only | pass | 4.4 | reported | 3.8 |
| Rural municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 0.59 | 0.47 to 0.72 | pass | 0.62 | pass | 0.68 (pass) |
| Rural municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 0.65 | 0.51 to 0.79 | pass | 0.67 | pass | 0.67 (pass) |
| Rural municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 0.70 | 0.55 to 0.86 | pass | 0.76 | pass | 0.73 (pass) |
| Rural municipalities, share of immigrants and descendants | 2008 | 5.6 | reported only | pass | 4.3 | reported | 4.1 |
| Rural municipalities, share of immigrants and descendants | 2016 | 8.4 | reported only | pass | 4.4 | reported | 4.0 |
| Rural municipalities, share of immigrants and descendants | 2025 | 11.8 | reported only | pass | 4.7 | reported | 4.0 |
| Correlation of that share over the municipalities expecting 500 people or more | 2008 | — | at least 0.905 | pass | 0.9957 | pass | 0.856 (pass) |
| Correlation of that share over the municipalities expecting 500 people or more | 2016 | — | at least 0.847 | pass | 0.984 | pass | 0.764 (pass) |
| Correlation of that share over the municipalities expecting 500 people or more | 2025 | — | at least 0.838 | pass | 0.984 | pass | 0.773 (pass) |

## Names, headers and types against the published 10,000 files

Compared with the published files of version 0.11.1 (`sandbox/out` and `sandbox/out_stata` as they stood before this commit), for the full and for the quick build:

- **File names:** the same 295 CSVs (and `README.md`) and the same 293 Stata files and `kom.dta`. Nothing is only in one.
- **CSV headers:** identical in every file. `variables.csv` is byte for byte the same, so every variable is stored as the same kind (text, number, date).
- **Stata variables:** the same names in the same order in every file (3,991 variables compared). Text is text and a number is a number everywhere.
- **Stata storage types do differ, and this is not new.** `export_stata.py` gives each whole-number variable the smallest type that holds the values of that file, so the type follows the data; the published files already differ from year to year in the same way. Full build against published: 30 variables in single files have another whole-number width (`alder` in BEF, `alder_amr` in RAS, `pantakt` in IND, `afg_boedeblb` and `afg_bstrflgd` in KRAF), and `gf_oms` in the 15 FIRM files is `double` where it was `long`, because the largest turnover is now 3.55 billion, above what `long` holds. Quick build against published: 23 variables with another width (`alder`, `alder_amr`, `afg_boedeblb`, `afg_bstrflgd`), and `kon_afgtypko` in `krko2025` is `byte` where it was `double` (the published file has a missing value there, the new one has none). No string became a number or a number a string. Whether the export should fix one storage type per variable is open; it was not changed here.
- Three of the full build's Stata files were opened in Stata 18 (`bef2008`, `firm2022`, `idan2023`).
