# How the new geography is judged

Fixed on 2026-12-23, before any of the new geography was built (generator at commit `a682119`). Made by `sandbox/geo_check.py --freeze`; the numbers are in `sandbox/geo_tests.json`, and this page is that file in words. Do not edit either: a band is not moved after a run, and a miss is printed in the README with its number.

Run the check with `python3 sandbox/geo_check.py [folder of CSVs] [--out result.json]`. It prints pass or miss for every row below, writes a JSON of the results, and never stops a build.

## The rule

Every measure is taken for 2008, 2016 and 2025. People: BEF on 31 December against the published 1 January of the next year. Jobs: November of the year; the last comparison uses the last year that has both IDAN and IDAS (today 2023), and a band is fixed for each of 2023, 2024 and 2025. Moves: the year.

**Band = 3 × the sampling noise at 100,000 people + an allowance.**

- **Noise.** For a share: √(deff × p(1−p) / cell), where the cell is the number of people, jobs or movers the share rests on at 100,000 and deff is a design effect measured on the sandbox (people come in households, movers in groups). For a measure that is not a share (a correlation, the largest miss) it is simulated 400 times: whole households, or single jobs, placed at random by the published shares; the 1st or 99th percentile is used.
- **Allowance.** Set by hand (STYLISED). For every level (a share, a rate, a ratio): 10% of the published value. For people in the wrong municipality: 0.5 points. For the largest miss: 0.1 points. For a correlation: 1 − r may be 2 times what noise alone gives (one exception, jobs by municipality of the workplace: at least 0.98). Municipalities outside their own band: 2.
- **Other sizes.** The bands are for 100,000 people. On smaller files the script prints a second verdict with the noise part widened to that size; it is a help while developing and decides nothing.
- **Expected.** *pass*: meant to pass. *open*: may miss, for the reason given. *miss*: said here, in advance, to miss.

Measured on the generator for the noise (the published 10,000 files, old geography): people-weighted mean household size 2.72, 2.52, 2.41 (2008, 2016, 2025); design effect of the share aged 18 to 29 1.33, 1.35, 1.33, aged 67 or more 1.59, 1.62, 1.67, of the mean age 1.74, 1.77, 1.81, of origin 1.15, 1.21, 1.20, of movers 2.25, 2.08, 2.03; main November jobs expected at 100,000: 50,669, 48,543, 53,091.

## Said in advance to miss

- **Pairs of different municipalities with at least one commuter, of 9,506.** Said in advance: it must miss. The sandbox's 48,543 main jobs (2016, at 100,000) cannot fill the pairs that 2,799,157 employed people fill: by chance alone the sandbox fills the number given in the JSON as expected_at_100000_by_chance, far below the published count. Pair flows are not to be used.
- **Denmark as a whole, share of immigrants and descendants.** Said in advance: it must miss in 2016 and 2025, and by more each year. Nobody immigrates or emigrates in the sandbox, so the share cannot rise as the published one does (9.5% in 2008, 16.8% in 2025); in the 10,000 files it starts low as well (6.2%). Where the immigrants there are live is tested by the next rows, which are set against the sandbox's own level.

May miss (*open*):

- Share aged 67 or more in the five municipalities and the five regions. 2025 may miss: the sandbox as a whole has more old people than Denmark by then (nobody immigrates), measured 20.1% against 18.8% aged 67 or more in the 10,000 files.
- Share working outside the home municipality. May miss in the later years: people keep their job when they move home, so the share can drift up after 2008.
- Share working across a region border. May miss in the later years for the same reason, and more easily: 35% of the published moves between municipalities cross a region border (2016) and the job stays behind.
- Correlation of the 9,506 home-to-work flows between different municipalities. May miss: the band is made from single jobs, and jobs come in whole workplaces; a workplace is chosen by its free places inside the published row; the job stays when the home moves.

## The measures

The column "before" is the same script on the published 10,000 files with the old geography. **It is the starting point, not a test**: those files are a tenth of the size the bands are made for.

### Where people live: the 98 municipalities (BEF on 31 December against FOLK1A on the next 1 January)

| Measure | Year | Denmark | Band at 100,000 | 3 × noise | Allowance | Expected | Before (10,000, old geography) |
|---|---|---|---|---|---|---|---|
| Correlation of the 98 municipalities' shares of the population | 2008 | — | at least 0.9970 | 1st pct 0.99852 | × 2 on 1 − r | pass | 0.9902 (miss) |
| Correlation of the 98 municipalities' shares of the population | 2016 | — | at least 0.9976 | 1st pct 0.99881 | × 2 on 1 − r | pass | 0.9903 (miss) |
| Correlation of the 98 municipalities' shares of the population | 2025 | — | at least 0.9979 | 1st pct 0.99895 | × 2 on 1 − r | pass | 0.9883 (miss) |
| People in the wrong municipality (half the sum of the 98 absolute misses of the shares) | 2008 | 0.00 | at most 2.78 | 2.28 (99th pct) | 0.50 | pass | 5.85 (miss) |
| People in the wrong municipality (half the sum of the 98 absolute misses of the shares) | 2016 | 0.00 | at most 2.63 | 2.13 (99th pct) | 0.50 | pass | 6.04 (miss) |
| People in the wrong municipality (half the sum of the 98 absolute misses of the shares) | 2025 | 0.00 | at most 2.64 | 2.14 (99th pct) | 0.50 | pass | 6.77 (miss) |
| Largest miss of one municipality's share | 2008 | 0.00 | at most 0.48 | 0.38 (99th pct) | 0.10 | pass | 0.62 (miss) |
| Largest miss of one municipality's share | 2016 | 0.00 | at most 0.47 | 0.37 (99th pct) | 0.10 | pass | 0.83 (miss) |
| Largest miss of one municipality's share | 2025 | 0.00 | at most 0.46 | 0.36 (99th pct) | 0.10 | pass | 1.54 (miss) |
| Municipalities with nobody | 2008 | 0 | at most 0 | 0 | 0 | pass | 1 (miss) |
| Municipalities with nobody | 2016 | 0 | at most 0 | 0 | 0 | pass | 1 (miss) |
| Municipalities with nobody | 2025 | 0 | at most 0 | 0 | 0 | pass | 0 (pass) |
| Municipalities outside their own band (3 sd of noise + a tenth of their expected people) | 2008 | 0 | at most 2 | 0 | 2 | pass | 0 (pass) |
| Municipalities outside their own band (3 sd of noise + a tenth of their expected people) | 2016 | 0 | at most 2 | 0 | 2 | pass | 0 (pass) |
| Municipalities outside their own band (3 sd of noise + a tenth of their expected people) | 2025 | 0 | at most 2 | 0 | 2 | pass | 0 (pass) |

### Ages inside the areas (BEF on 31 December against FOLK1A on the next 1 January)

| Measure | Year | Denmark | Band at 100,000 | 3 × noise | Allowance | Expected | Before (10,000, old geography) |
|---|---|---|---|---|---|---|---|
| Denmark as a whole, share aged 18 to 29 | 2008 | 13.9 | reported only |  |  |  | 13.7 |
| Denmark as a whole, share aged 18 to 29 | 2016 | 15.8 | reported only |  |  |  | 14.8 |
| Denmark as a whole, share aged 18 to 29 | 2025 | 15.4 | reported only |  |  |  | 14.6 |
| Copenhagen, share aged 18 to 29 | 2008 | 24.4 | 20.5 to 28.4 | 1.53 | 2.44 | pass | 14.5 (miss) |
| Copenhagen, share aged 18 to 29 | 2016 | 26.4 | 22.3 to 30.6 | 1.50 | 2.64 | pass | 17.7 (miss) |
| Copenhagen, share aged 18 to 29 | 2025 | 24.9 | 21.0 to 28.8 | 1.42 | 2.49 | pass | 16.6 (miss) |
| Aarhus, share aged 18 to 29 | 2008 | 23.2 | 18.9 to 27.5 | 1.97 | 2.32 | pass | 21.8 (pass) |
| Aarhus, share aged 18 to 29 | 2016 | 26.4 | 21.8 to 31.1 | 2.01 | 2.64 | pass | 22.5 (pass) |
| Aarhus, share aged 18 to 29 | 2025 | 27.5 | 22.8 to 32.2 | 1.95 | 2.75 | pass | 22.4 (miss) |
| Aalborg, share aged 18 to 29 | 2008 | 18.6 | 14.5 to 22.7 | 2.25 | 1.86 | pass | 23.4 (miss) |
| Aalborg, share aged 18 to 29 | 2016 | 22.6 | 18.0 to 27.3 | 2.40 | 2.26 | pass | 25.1 (pass) |
| Aalborg, share aged 18 to 29 | 2025 | 21.5 | 17.1 to 26.0 | 2.32 | 2.15 | pass | 23.0 (pass) |
| Odense, share aged 18 to 29 | 2008 | 18.5 | 14.3 to 22.6 | 2.30 | 1.85 | pass | 19.3 (pass) |
| Odense, share aged 18 to 29 | 2016 | 22.6 | 17.9 to 27.3 | 2.47 | 2.26 | pass | 23.5 (pass) |
| Odense, share aged 18 to 29 | 2025 | 22.0 | 17.4 to 26.6 | 2.41 | 2.20 | pass | 22.7 (pass) |
| Esbjerg, share aged 18 to 29 | 2008 | 14.1 | 10.1 to 18.2 | 2.64 | 1.41 | pass | 10.9 (pass) |
| Esbjerg, share aged 18 to 29 | 2016 | 15.6 | 11.2 to 20.0 | 2.82 | 1.56 | pass | 16.1 (pass) |
| Esbjerg, share aged 18 to 29 | 2025 | 13.9 | 9.8 to 18.1 | 2.74 | 1.39 | pass | 16.4 (pass) |
| Region Hovedstaden, share aged 18 to 29 | 2008 | 15.6 | 13.3 to 17.9 | 0.72 | 1.56 | pass | 15.0 (pass) |
| Region Hovedstaden, share aged 18 to 29 | 2016 | 17.7 | 15.2 to 20.3 | 0.75 | 1.77 | pass | 16.5 (pass) |
| Region Hovedstaden, share aged 18 to 29 | 2025 | 17.4 | 15.0 to 19.9 | 0.73 | 1.74 | pass | 15.6 (pass) |
| Region Sjælland, share aged 18 to 29 | 2008 | 10.8 | 8.9 to 12.8 | 0.88 | 1.08 | pass | 11.1 (pass) |
| Region Sjælland, share aged 18 to 29 | 2016 | 12.5 | 10.3 to 14.7 | 0.96 | 1.25 | pass | 11.0 (pass) |
| Region Sjælland, share aged 18 to 29 | 2025 | 12.0 | 9.9 to 14.2 | 0.94 | 1.20 | pass | 11.9 (pass) |
| Region Syddanmark, share aged 18 to 29 | 2008 | 12.8 | 10.8 to 14.9 | 0.78 | 1.28 | pass | 12.4 (pass) |
| Region Syddanmark, share aged 18 to 29 | 2016 | 14.5 | 12.2 to 16.8 | 0.84 | 1.45 | pass | 14.7 (pass) |
| Region Syddanmark, share aged 18 to 29 | 2025 | 13.7 | 11.5 to 15.9 | 0.83 | 1.37 | pass | 14.8 (pass) |
| Region Midtjylland, share aged 18 to 29 | 2008 | 14.7 | 12.4 to 17.0 | 0.81 | 1.47 | pass | 14.5 (pass) |
| Region Midtjylland, share aged 18 to 29 | 2016 | 16.5 | 14.0 to 19.0 | 0.86 | 1.65 | pass | 14.9 (pass) |
| Region Midtjylland, share aged 18 to 29 | 2025 | 16.4 | 13.9 to 18.9 | 0.85 | 1.64 | pass | 14.3 (pass) |
| Region Nordjylland, share aged 18 to 29 | 2008 | 13.6 | 11.1 to 16.2 | 1.15 | 1.36 | pass | 13.9 (pass) |
| Region Nordjylland, share aged 18 to 29 | 2016 | 15.7 | 12.9 to 18.6 | 1.26 | 1.57 | pass | 15.0 (pass) |
| Region Nordjylland, share aged 18 to 29 | 2025 | 14.9 | 12.2 to 17.7 | 1.24 | 1.49 | pass | 15.7 (pass) |
| Denmark as a whole, share aged 67 or more | 2008 | 13.6 | reported only |  |  |  | 13.6 |
| Denmark as a whole, share aged 67 or more | 2016 | 16.8 | reported only |  |  |  | 17.0 |
| Denmark as a whole, share aged 67 or more | 2025 | 18.8 | reported only |  |  |  | 20.1 |
| Copenhagen, share aged 67 or more | 2008 | 9.1 | 7.0 to 11.1 | 1.12 | 0.91 | open | 11.8 (miss) |
| Copenhagen, share aged 67 or more | 2016 | 8.9 | 6.9 to 10.8 | 1.06 | 0.89 | open | 14.0 (miss) |
| Copenhagen, share aged 67 or more | 2025 | 9.6 | 7.5 to 11.6 | 1.08 | 0.96 | open | 18.7 (miss) |
| Aarhus, share aged 67 or more | 2008 | 10.7 | 8.0 to 13.3 | 1.58 | 1.07 | open | 12.1 (pass) |
| Aarhus, share aged 67 or more | 2016 | 12.5 | 9.6 to 15.4 | 1.65 | 1.25 | open | 14.8 (pass) |
| Aarhus, share aged 67 or more | 2025 | 13.7 | 10.7 to 16.8 | 1.68 | 1.37 | open | 15.4 (pass) |
| Aalborg, share aged 67 or more | 2008 | 13.3 | 9.8 to 16.8 | 2.15 | 1.33 | open | 12.5 (pass) |
| Aalborg, share aged 67 or more | 2016 | 15.4 | 11.6 to 19.3 | 2.27 | 1.54 | open | 15.6 (pass) |
| Aalborg, share aged 67 or more | 2025 | 16.8 | 12.7 to 20.8 | 2.36 | 1.68 | open | 13.6 (pass) |
| Odense, share aged 67 or more | 2008 | 12.9 | 9.4 to 16.4 | 2.17 | 1.29 | open | 11.1 (pass) |
| Odense, share aged 67 or more | 2016 | 14.9 | 11.1 to 18.6 | 2.30 | 1.49 | open | 9.7 (miss) |
| Odense, share aged 67 or more | 2025 | 16.2 | 12.2 to 20.2 | 2.40 | 1.62 | open | 15.1 (pass) |
| Esbjerg, share aged 67 or more | 2008 | 13.2 | 9.1 to 17.3 | 2.81 | 1.32 | open | 14.6 (pass) |
| Esbjerg, share aged 67 or more | 2016 | 17.1 | 12.2 to 22.0 | 3.20 | 1.71 | open | 14.7 (pass) |
| Esbjerg, share aged 67 or more | 2025 | 20.6 | 15.0 to 26.3 | 3.59 | 2.06 | open | 14.9 (miss) |
| Region Hovedstaden, share aged 67 or more | 2008 | 12.8 | 10.8 to 14.8 | 0.73 | 1.28 | open | 12.6 (pass) |
| Region Hovedstaden, share aged 67 or more | 2016 | 14.8 | 12.6 to 17.0 | 0.77 | 1.48 | open | 14.5 (pass) |
| Region Hovedstaden, share aged 67 or more | 2025 | 15.7 | 13.4 to 18.1 | 0.78 | 1.57 | open | 16.6 (pass) |
| Region Sjælland, share aged 67 or more | 2008 | 14.4 | 11.8 to 16.9 | 1.09 | 1.44 | open | 13.8 (pass) |
| Region Sjælland, share aged 67 or more | 2016 | 19.2 | 16.0 to 22.4 | 1.25 | 1.92 | open | 18.0 (pass) |
| Region Sjælland, share aged 67 or more | 2025 | 21.8 | 18.3 to 25.3 | 1.34 | 2.18 | open | 25.0 (pass) |
| Region Syddanmark, share aged 67 or more | 2008 | 14.5 | 12.1 to 16.8 | 0.90 | 1.45 | open | 14.8 (pass) |
| Region Syddanmark, share aged 67 or more | 2016 | 18.1 | 15.3 to 21.0 | 1.01 | 1.81 | open | 16.4 (pass) |
| Region Syddanmark, share aged 67 or more | 2025 | 20.8 | 17.6 to 24.0 | 1.09 | 2.08 | open | 20.5 (pass) |
| Region Midtjylland, share aged 67 or more | 2008 | 12.8 | 10.7 to 14.9 | 0.84 | 1.28 | open | 13.0 (pass) |
| Region Midtjylland, share aged 67 or more | 2016 | 16.1 | 13.6 to 18.7 | 0.93 | 1.61 | open | 18.6 (pass) |
| Region Midtjylland, share aged 67 or more | 2025 | 18.5 | 15.6 to 21.3 | 0.99 | 1.85 | open | 21.0 (pass) |
| Region Nordjylland, share aged 67 or more | 2008 | 14.7 | 11.9 to 17.5 | 1.31 | 1.47 | open | 15.6 (pass) |
| Region Nordjylland, share aged 67 or more | 2016 | 18.3 | 15.0 to 21.5 | 1.46 | 1.83 | open | 21.1 (pass) |
| Region Nordjylland, share aged 67 or more | 2025 | 21.1 | 17.4 to 24.8 | 1.59 | 2.11 | open | 22.6 (pass) |
| Correlation of the mean age over the municipalities expecting 500 people or more | 2008 | — | at least 0.546 | 1st pct 0.7732 | × 2 on 1 − r | pass | 0.168 (miss) |
| Correlation of the mean age over the municipalities expecting 500 people or more | 2016 | — | at least 0.712 | 1st pct 0.8562 | × 2 on 1 − r | pass | 0.270 (miss) |
| Correlation of the mean age over the municipalities expecting 500 people or more | 2025 | — | at least 0.784 | 1st pct 0.8921 | × 2 on 1 − r | pass | 0.441 (miss) |

### Where people work (main November job in IDAN, workplace in IDAS; against PEND100 of the same year; last year: the last with both files)

| Measure | Year | Denmark | Band at 100,000 | 3 × noise | Allowance | Expected | Before (10,000, old geography) |
|---|---|---|---|---|---|---|---|
| Share working outside the home municipality | 2008 | 39.1 | 34.5 to 43.6 | 0.65 | 3.91 | open | 84.5 (miss) |
| Share working outside the home municipality | 2016 | 43.1 | 38.1 to 48.1 | 0.67 | 4.31 | open | 87.6 (miss) |
| Share working outside the home municipality | 2023 (jobs) | 44.7 | 39.6 to 49.9 | 0.65 | 4.47 | open | 89.1 (miss) |
| Share working outside the home municipality | 2024 (jobs) | 45.1 | 39.9 to 50.2 | 0.65 | 4.51 | open |  |
| Share working outside the home municipality | 2025 | 45.4 | 40.2 to 50.5 | 0.65 | 4.54 | open |  |
| Share working across a region border | 2008 | 8.0 | 6.9 to 9.2 | 0.36 | 0.80 | open | 44.0 (miss) |
| Share working across a region border | 2016 | 9.2 | 7.9 to 10.5 | 0.39 | 0.92 | open | 51.2 (miss) |
| Share working across a region border | 2023 (jobs) | 9.8 | 8.5 to 11.2 | 0.39 | 0.98 | open | 52.9 (miss) |
| Share working across a region border | 2024 (jobs) | 9.9 | 8.6 to 11.3 | 0.39 | 0.99 | open |  |
| Share working across a region border | 2025 | 10.1 | 8.7 to 11.5 | 0.39 | 1.01 | open |  |
| Copenhagen, jobs located there per employed resident | 2008 | 1.24 | 1.05 to 1.44 | 0.070 | 0.124 | pass | 0.56 (miss) |
| Copenhagen, jobs located there per employed resident | 2016 | 1.19 | 1.01 to 1.37 | 0.065 | 0.119 | pass | 0.55 (miss) |
| Copenhagen, jobs located there per employed resident | 2023 (jobs) | 1.17 | 0.99 to 1.34 | 0.059 | 0.117 | pass | 0.55 (miss) |
| Copenhagen, jobs located there per employed resident | 2024 (jobs) | 1.18 | 1.00 to 1.35 | 0.059 | 0.118 | pass |  |
| Copenhagen, jobs located there per employed resident | 2025 | 1.18 | 1.01 to 1.36 | 0.059 | 0.118 | pass |  |
| Aarhus, jobs located there per employed resident | 2008 | 1.15 | 0.95 to 1.36 | 0.089 | 0.115 | pass | 1.21 (pass) |
| Aarhus, jobs located there per employed resident | 2016 | 1.16 | 0.95 to 1.36 | 0.088 | 0.116 | pass | 1.15 (pass) |
| Aarhus, jobs located there per employed resident | 2023 (jobs) | 1.15 | 0.95 to 1.34 | 0.081 | 0.115 | pass | 0.70 (miss) |
| Aarhus, jobs located there per employed resident | 2024 (jobs) | 1.14 | 0.95 to 1.33 | 0.080 | 0.114 | pass |  |
| Aarhus, jobs located there per employed resident | 2025 | 1.14 | 0.94 to 1.33 | 0.079 | 0.114 | pass |  |
| Aalborg, jobs located there per employed resident | 2008 | 1.09 | 0.87 to 1.30 | 0.108 | 0.109 | pass | 0.57 (miss) |
| Aalborg, jobs located there per employed resident | 2016 | 1.09 | 0.87 to 1.31 | 0.108 | 0.109 | pass | 0.52 (miss) |
| Aalborg, jobs located there per employed resident | 2023 (jobs) | 1.05 | 0.85 to 1.25 | 0.098 | 0.105 | pass | 0.40 (miss) |
| Aalborg, jobs located there per employed resident | 2024 (jobs) | 1.05 | 0.85 to 1.25 | 0.098 | 0.105 | pass |  |
| Aalborg, jobs located there per employed resident | 2025 | 1.05 | 0.85 to 1.26 | 0.098 | 0.105 | pass |  |
| Odense, jobs located there per employed resident | 2008 | 1.09 | 0.87 to 1.31 | 0.111 | 0.109 | pass | 1.18 (pass) |
| Odense, jobs located there per employed resident | 2016 | 1.09 | 0.87 to 1.32 | 0.114 | 0.109 | pass | 0.85 (miss) |
| Odense, jobs located there per employed resident | 2023 (jobs) | 1.08 | 0.87 to 1.30 | 0.106 | 0.108 | pass | 0.78 (miss) |
| Odense, jobs located there per employed resident | 2024 (jobs) | 1.07 | 0.86 to 1.29 | 0.105 | 0.107 | pass |  |
| Odense, jobs located there per employed resident | 2025 | 1.06 | 0.85 to 1.27 | 0.103 | 0.106 | pass |  |
| Esbjerg, jobs located there per employed resident | 2008 | 1.07 | 0.83 to 1.32 | 0.138 | 0.107 | pass | 0.89 (pass) |
| Esbjerg, jobs located there per employed resident | 2016 | 1.09 | 0.83 to 1.34 | 0.146 | 0.109 | pass | 0.39 (miss) |
| Esbjerg, jobs located there per employed resident | 2023 (jobs) | 1.07 | 0.83 to 1.32 | 0.141 | 0.107 | pass | 0.44 (miss) |
| Esbjerg, jobs located there per employed resident | 2024 (jobs) | 1.07 | 0.82 to 1.32 | 0.141 | 0.107 | pass |  |
| Esbjerg, jobs located there per employed resident | 2025 | 1.06 | 0.82 to 1.31 | 0.141 | 0.106 | pass |  |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2008 | — | at least 0.9800 | 1st pct 0.99931 | floor 0.98 | pass | 0.3861 (miss) |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2016 | — | at least 0.9800 | 1st pct 0.99939 | floor 0.98 | pass | 0.3813 (miss) |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2023 (jobs) | — | at least 0.9800 | 1st pct 0.99951 | floor 0.98 | pass | 0.3471 (miss) |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2024 (jobs) | — | at least 0.9800 | 1st pct 0.99945 | floor 0.98 | pass |  |
| Correlation over the 98 municipalities of jobs by municipality of the workplace | 2025 | — | at least 0.9800 | 1st pct 0.99950 | floor 0.98 | pass |  |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2008 | — | at least 0.977 | 1st pct 0.9884 | × 2 on 1 − r | open | 0.217 (miss) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2016 | — | at least 0.977 | 1st pct 0.9886 | × 2 on 1 − r | open | 0.216 (miss) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2023 (jobs) | — | at least 0.980 | 1st pct 0.9900 | × 2 on 1 − r | open | 0.193 (miss) |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2024 (jobs) | — | at least 0.980 | 1st pct 0.9899 | × 2 on 1 − r | open |  |
| Correlation of the 9,506 home-to-work flows between different municipalities | 2025 | — | at least 0.980 | 1st pct 0.9899 | × 2 on 1 − r | open |  |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2008 | 8159 | 7262 to 9056 | 80.9 | 815.9 | miss | 1979 (miss) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2016 | 8245 | 7337 to 9153 | 83.6 | 824.5 | miss | 1925 (miss) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2023 (jobs) | 8426 | 7494 to 9358 | 89.3 | 842.6 | miss | 2104 (miss) |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2024 (jobs) | 8427 | 7497 to 9357 | 87.6 | 842.7 | miss |  |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2025 | 8426 | 7498 to 9354 | 85.9 | 842.6 | miss |  |
| Share of main November jobs at workplaces of 100 or more | 2008 | 36.0 | 31.8 to 40.3 | 0.64 | 3.60 | pass | 35.2 (pass) |
| Share of main November jobs at workplaces of 100 or more | 2016 | 36.0 | 31.8 to 40.3 | 0.65 | 3.60 | pass | 35.4 (pass) |
| Share of main November jobs at workplaces of 100 or more | 2023 (jobs) | 36.0 | 31.8 to 40.2 | 0.63 | 3.60 | pass | 32.6 (pass) |
| Share of main November jobs at workplaces of 100 or more | 2024 (jobs) | 36.0 | 31.8 to 40.2 | 0.63 | 3.60 | pass |  |
| Share of main November jobs at workplaces of 100 or more | 2025 | 36.0 | 31.8 to 40.2 | 0.63 | 3.60 | pass |  |

### Moves between municipalities (people in another municipality on 31 December than a year before; against BEV107 and FLY55 of the year)

| Measure | Year | Denmark | Band at 100,000 | 3 × noise | Allowance | Expected | Before (10,000, old geography) |
|---|---|---|---|---|---|---|---|
| People who moved to another municipality, per 100 people | 2008 | 5.01 | 4.19 to 5.83 | 0.318 | 0.501 | pass | 6.26 (miss) |
| People who moved to another municipality, per 100 people | 2016 | 5.62 | 4.74 to 6.51 | 0.324 | 0.562 | pass | 6.46 (pass) |
| People who moved to another municipality, per 100 people | 2025 | 5.55 | 4.68 to 6.42 | 0.319 | 0.555 | pass | 6.79 (miss) |
| … of whom across a region border | 2008 | 36.1 | 29.4 to 42.7 | 3.05 | 3.61 | pass | 78.0 (miss) |
| … of whom across a region border | 2016 | 34.9 | 28.6 to 41.1 | 2.75 | 3.49 | pass | 79.7 (miss) |
| … of whom across a region border | 2025 | 33.5 | 27.5 to 39.6 | 2.71 | 3.35 | pass | 76.8 (miss) |

### Immigrants and descendants (IE_TYPE 2 and 3 in BEF on 31 December against FOLK1C on the next 1 January)

| Measure | Year | Denmark | Band at 100,000 | 3 × noise | Allowance | Expected | Before (10,000, old geography) |
|---|---|---|---|---|---|---|---|
| Denmark as a whole, share of immigrants and descendants | 2008 | 9.5 | 8.3 to 10.8 | 0.30 | 0.95 | miss | 6.2 (miss) |
| Denmark as a whole, share of immigrants and descendants | 2016 | 12.9 | 11.3 to 14.5 | 0.35 | 1.29 | miss | 6.0 (miss) |
| Denmark as a whole, share of immigrants and descendants | 2025 | 16.8 | 14.7 to 18.8 | 0.39 | 1.68 | miss | 5.6 (miss) |
| Capital municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 1.70 | 1.43 to 1.97 | 0.100 | 0.170 | pass | 1.17 (miss) |
| Capital municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 1.57 | 1.31 to 1.82 | 0.097 | 0.157 | pass | 1.06 (miss) |
| Capital municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 1.53 | 1.28 to 1.79 | 0.098 | 0.153 | pass | 1.06 (miss) |
| Capital municipalities, share of immigrants and descendants | 2008 | 16.2 | reported only |  |  |  | 7.2 |
| Capital municipalities, share of immigrants and descendants | 2016 | 20.2 | reported only |  |  |  | 6.3 |
| Capital municipalities, share of immigrants and descendants | 2025 | 25.8 | reported only |  |  |  | 5.9 |
| Metropolitan municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 1.25 | 1.00 to 1.49 | 0.125 | 0.125 | pass | 1.11 (pass) |
| Metropolitan municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 1.13 | 0.90 to 1.36 | 0.121 | 0.113 | pass | 0.98 (pass) |
| Metropolitan municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 1.01 | 0.79 to 1.23 | 0.117 | 0.101 | pass | 0.80 (pass) |
| Metropolitan municipalities, share of immigrants and descendants | 2008 | 11.9 | reported only |  |  |  | 6.8 |
| Metropolitan municipalities, share of immigrants and descendants | 2016 | 14.6 | reported only |  |  |  | 5.9 |
| Metropolitan municipalities, share of immigrants and descendants | 2025 | 17.0 | reported only |  |  |  | 4.5 |
| Provincial municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 0.79 | 0.63 to 0.94 | 0.074 | 0.079 | pass | 0.86 (pass) |
| Provincial municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 0.82 | 0.66 to 0.98 | 0.078 | 0.082 | pass | 0.97 (pass) |
| Provincial municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 0.81 | 0.65 to 0.97 | 0.081 | 0.081 | pass | 1.06 (miss) |
| Provincial municipalities, share of immigrants and descendants | 2008 | 7.5 | reported only |  |  |  | 5.3 |
| Provincial municipalities, share of immigrants and descendants | 2016 | 10.5 | reported only |  |  |  | 5.8 |
| Provincial municipalities, share of immigrants and descendants | 2025 | 13.6 | reported only |  |  |  | 5.9 |
| Commuter municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 0.57 | 0.44 to 0.70 | 0.075 | 0.057 | pass | 1.02 (miss) |
| Commuter municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 0.64 | 0.49 to 0.79 | 0.083 | 0.064 | pass | 0.99 (miss) |
| Commuter municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 0.67 | 0.52 to 0.83 | 0.089 | 0.067 | pass | 1.01 (miss) |
| Commuter municipalities, share of immigrants and descendants | 2008 | 5.5 | reported only |  |  |  | 6.3 |
| Commuter municipalities, share of immigrants and descendants | 2016 | 8.3 | reported only |  |  |  | 5.9 |
| Commuter municipalities, share of immigrants and descendants | 2025 | 11.3 | reported only |  |  |  | 5.6 |
| Rural municipalities, share of immigrants and descendants as a multiple of the whole country's | 2008 | 0.59 | 0.47 to 0.72 | 0.066 | 0.059 | pass | 0.86 (miss) |
| Rural municipalities, share of immigrants and descendants as a multiple of the whole country's | 2016 | 0.65 | 0.51 to 0.79 | 0.074 | 0.065 | pass | 0.97 (miss) |
| Rural municipalities, share of immigrants and descendants as a multiple of the whole country's | 2025 | 0.70 | 0.55 to 0.86 | 0.083 | 0.070 | pass | 0.96 (miss) |
| Rural municipalities, share of immigrants and descendants | 2008 | 5.6 | reported only |  |  |  | 5.3 |
| Rural municipalities, share of immigrants and descendants | 2016 | 8.4 | reported only |  |  |  | 5.8 |
| Rural municipalities, share of immigrants and descendants | 2025 | 11.8 | reported only |  |  |  | 5.4 |
| Correlation of that share over the municipalities expecting 500 people or more | 2008 | — | at least 0.905 | 1st pct 0.9526 | × 2 on 1 − r | pass | 0.097 (miss) |
| Correlation of that share over the municipalities expecting 500 people or more | 2016 | — | at least 0.847 | 1st pct 0.9237 | × 2 on 1 − r | pass | -0.008 (miss) |
| Correlation of that share over the municipalities expecting 500 people or more | 2025 | — | at least 0.838 | 1st pct 0.9188 | × 2 on 1 − r | pass | -0.019 (miss) |

## What each band rests on

- **Correlation of the 98 municipalities' shares of the population.** Noise simulated: the sandbox's own households of that year (repeated to make 100,000 people) placed whole and at random by the published shares, 400 times; the 1st percentile of the correlation is the noise figure. Allowance: 1 minus the correlation may be 2 times that (STYLISED).
- **People in the wrong municipality (half the sum of the 98 absolute misses of the shares).** Noise simulated: the sandbox's own households of that year (repeated to make 100,000 people) placed whole and at random by the published shares, 400 times; the 99th percentile is the noise figure (the mean is in the JSON). A rule that fills the municipality furthest below its size does better than chance, so this is generous. Allowance 0.5 points (STYLISED). The plan proposed: at most 2.5% in each year.
- **Largest miss of one municipality's share.** Noise simulated: the sandbox's own households of that year (repeated to make 100,000 people) placed whole and at random by the published shares, 400 times; the 99th percentile of the largest miss. Allowance 0.1 points (STYLISED). The six largest misses are printed.
- **Municipalities with nobody.** No noise allowed: the smallest municipality (Læsø) expects the number of people given in the JSON as fewest_expected, and a rule that fills shortages cannot leave it empty. The three smallest counts are printed. The plan proposed: none empty in any year; the fewest at least 20.
- **Municipalities outside their own band (3 sd of noise + a tenth of their expected people).** Each municipality's own band is 3 x sqrt(deff x expected x (1 - share)) + 10% of expected, where expected is its published share of the people in the files and deff is the people-weighted mean household size measured in the same files (whole households are placed). By chance alone about 0.3 of 98 would be outside 3 sd. Allowance: 2 municipalities (STYLISED). The band of each municipality follows the size of the files, so this count needs no rescaling.
- **Denmark as a whole, share aged 18 to 29.** Reported, not tested: it is not about the map. It shows how far the whole sandbox has drifted from the country's ages (nobody immigrates), which every area inherits.
- **Share aged 18 to 29 (the five municipalities and the five regions).** Noise: sqrt(deff x p(1-p) / people of the area at 100,000), p the published share, deff measured on the 10,000 files (how alike the people of one household are in this respect). Allowance: 10% of the published share (STYLISED); it also has to hold the drift of the whole sandbox's ages. The plan proposed: Copenhagen: within 3 points.
- **Denmark as a whole, share aged 67 or more.** Reported, not tested: it is not about the map. It shows how far the whole sandbox has drifted from the country's ages (nobody immigrates), which every area inherits.
- **Share aged 67 or more (the five municipalities and the five regions).** Noise: sqrt(deff x p(1-p) / people of the area at 100,000), p the published share, deff measured on the 10,000 files (how alike the people of one household are in this respect). Allowance: 10% of the published share (STYLISED); it also has to hold the drift of the whole sandbox's ages.
- **Correlation of the mean age over the municipalities expecting 500 people or more.** Over the municipalities whose published size gives 500 people or more at 100,000 (STYLISED; their number is in the JSON): in a smaller one the mean age of so few people is mostly noise. The mean age is computed from the five-year bands on both sides (the middle of the band; 92 for 90 or more, STYLISED). Noise simulated: every municipality's expected people at 100,000, divided by the design effect of the mean age measured on the 10,000 files if it is above 1, drawn from its published bands, 400 times; the 1st percentile. Allowance: 1 minus the correlation may be 2 times that (STYLISED). The plan proposed: at least 0.8, over all 98.
- **Share working outside the home municipality.** Noise: sqrt(p(1-p) / main jobs at 100,000); the jobs per person are those of the 10,000 files. Allowance: 10% of the published share (STYLISED). Both sides: people living and working in the 98 municipalities. The published table counts everyone employed, the sandbox measure the employees with a main job in November (the self-employed have no workplace in IDAS). The plan proposed: within 5 points.
- **Share working across a region border.** Noise as above. Allowance: 10% of the published share (STYLISED), which is tighter than the plan's proposal. Both sides: people living and working in the 98 municipalities. The published table counts everyone employed, the sandbox measure the employees with a main job in November (the self-employed have no workplace in IDAS). The plan proposed: within 3 points.
- **Jobs located there per employed resident (the five municipalities).** Noise: ratio x sqrt(1/jobs there + 1/employed residents) at 100,000, as if each job were placed alone. Jobs come in whole workplaces, which is lumpier; a rule that puts each new workplace where jobs are most short has to keep that inside the allowance. Allowance: 10% of the published ratio (STYLISED). The plan proposed: Copenhagen: within 0.15.
- **Correlation over the 98 municipalities of jobs by municipality of the workplace.** Noise simulated: the main jobs expected at 100,000, each drawn alone from the published home-to-work table, 400 times; the 1st percentile is in the JSON and is very close to 1. Jobs come in whole workplaces, which single jobs do not show, so here the allowance is not 2 times the noise but a floor set by hand: at least 0.98 (STYLISED; the plan's proposal). The plan proposed: at least 0.98.
- **Correlation of the 9,506 home-to-work flows between different municipalities.** Noise simulated: the main jobs expected at 100,000, each drawn alone from the published home-to-work table, 400 times; the 1st percentile. Allowance: 1 minus the correlation may be 2 times that (STYLISED). The correlation is carried by the few large flows around Copenhagen and Aarhus.
- **Pairs of different municipalities with at least one commuter, of 9,506.** Published: the pairs that are not empty in PEND100. Noise: the standard deviation of the simulated count (simulated: the main jobs expected at 100,000, each drawn alone from the published home-to-work table, 400 times). Allowance: 10% of the published count (STYLISED).
- **Share of main November jobs at workplaces of 100 or more.** Published: jobs by size of workplace, ERHV3A, 2018 onwards pooled (sandbox/calibration.json, workplace_size), the same value for every year. Noise: sqrt(p(1-p) / main jobs at 100,000), as if each job were placed alone; the published mean size of a workplace of 100 or more is 270 jobs, so the number of such workplaces is small and the allowance has to hold that. Allowance: 10% of the published share (STYLISED). Not about the map; it is here because the new geography lifts the cap on the size of a workplace. The plan proposed: within 2 points.
- **People who moved to another municipality, per 100 people.** Noise: sqrt(deff x movers at 100,000) with deff the people-weighted mean size of the groups that moved together, measured on the 10,000 files. Allowance: 10% of the published rate (STYLISED). Published: moves into a municipality from another one in the year (BEV107, B05) per 100 people on 1 January (FOLK1A). The published number counts moves, the sandbox measure people: someone who moves twice in a year, or moves and dies, is counted differently. The plan proposed: within 0.5.
- **… of whom across a region border.** Published: moves from region to region (FLY55) over all moves between municipalities (BEV107). Noise: sqrt(deff x q(1-q) / movers at 100,000), deff as above. Allowance: 10% of the published share (STYLISED). The plan proposed: within 8 points.
- **Denmark as a whole, share of immigrants and descendants.** Noise: sqrt(deff x p(1-p) / 100,000), deff measured on the 10,000 files (a household is mostly of one origin). Allowance: 10% of the published share (STYLISED). The plan proposed: the level is reported, not tested.
- **Share of immigrants and descendants as a multiple of the whole country's (the five groups of municipalities).** Sandbox: the group's share over the sandbox's own national share; published: the same from FOLK1C. Noise: ratio x sqrt(deff x (1-p) / (people of the group at 100,000 x p)), p the share the group would have at the sandbox's own level in the 10,000 files. Allowance: 10% of the published ratio (STYLISED).
- **Share of immigrants and descendants (the five groups of municipalities).** Reported, not tested: it carries the national level, which must miss.
- **Correlation of that share over the municipalities expecting 500 people or more.** Over the municipalities whose published size gives 500 people or more at 100,000 (STYLISED; their number is in the JSON). Noise simulated: each one's expected people divided by the design effect, drawn with its published share scaled to the sandbox's own level, 400 times; the 1st percentile. Allowance: 1 minus the correlation may be 2 times that (STYLISED). The plan proposed: at least 0.7.

## Where the published numbers come from

| Table | What | Updated | Address | Held in |
|---|---|---|---|---|
| FOLK1A | people by municipality and five-year age band on 1 January; names and regions of the municipalities | 2026-11-10 | https://www.statbank.dk/FOLK1A | `sandbox/geography.json` |
| PEND100 | employed people at the end of November by municipality of residence and of the workplace | 2026-11-26 | https://www.statbank.dk/PEND100 | `sandbox/geography.json` |
| FOLK1C | people of Danish origin, immigrants and descendants by municipality on 1 January | 2026-11-10 | https://www.statbank.dk/FOLK1C | `sandbox/geography.json` |
| ERHV3A | workplaces and jobs by size of workplace (2018 onwards, all years pooled) | 2026-11-26 | https://www.statbank.dk/ERHV3A | `sandbox/calibration.json` |
| FOLK1A | people by single year of age on 1 January 2009, 2017 and 2026 in the country, the five regions and the five largest municipalities | 2026-11-10 | https://www.statbank.dk/FOLK1A | `sandbox/geo_tests.json` (fetched by `--freeze`) |
| BEV107 | moves into every municipality from another one, by year (B05, internal migration into) | 2026-02-12 | https://www.statbank.dk/BEV107 | `sandbox/geo_tests.json` (fetched by `--freeze`) |
| FLY55 | moves from one region to another, by year | 2026-02-17 | https://www.statbank.dk/FLY55 | `sandbox/geo_tests.json` (fetched by `--freeze`) |

## Set by hand (STYLISED), for the README

- 3 standard deviations of noise in every band.
- The allowance of a level: 10% of the published value.
- The allowance of people in the wrong municipality: 0.5 points; of the largest miss of one municipality's share: 0.1 points.
- A correlation may fall short of 1 by 2 times what noise alone gives (1st percentile of 400 simulations, seed 20261223).
- At most 2 municipalities outside their own band; a municipality's own band is 3 sd + a tenth of its expected people.
- The correlations of the mean age and of origin are over municipalities expecting 500 people or more at 100,000.
- The correlation of jobs by municipality of the workplace has a floor of 0.98 instead of the rule.
- People of 90 or more count as 92 when a mean age is computed from five-year bands.
- The choice of the measures, of the years 2008, 2016 and 2025, of the five largest municipalities (by people on 1 January 2008), of the age groups 18 to 29 and 67 or more.

## The before, in short

On the published 10,000 files (people: 2008 10,020, 2016 9,983, 2025 9,883; job year 2023), against the bands for 100,000: 67 pass, 71 miss, 0 not measured. With the noise part widened to 10,000 people: 93 pass, 45 miss. Not a test.
