# The planted child penalty at 100,000 people: what the population shows

Written by `measure_planted.py --registration 100k` on 2026-12-23; do not edit. Rows and bands: `registration.json`, fixed before any planted population of this size existed. Published seed 20080101; other seeds [1, 3, 4, 5, 6, 7].

**Tests 6 and 6b failed at 10,000 people and stay failed. This is a second registration of the same planted effect, designed after them and with their diagnosis in hand (sandbox/planted_100k/REGISTRATION.md, sections 1 and 7). The statistic T that passed here asks a narrower question than those tests did and was built to be free of what made them fail; it is no verdict on them.** Words about the paper in row 4 are those of `registration_note_1.json`, a dated correction beside the registration; the registration's own are kept in `untargeted_results.json`.

Aimed at: the earnings penalty at year 10, 0.194. On the answer key of the published seed with kappa 0.2329: 0.1933 (3720 mothers).

Not aimed at:

| # | Result | Paper | Pass band | Published seed | Other seeds | Noise floor (fathers) | |
|---|---|---|---|---|---|---|---|
| 1 | Participation penalty, year 10 (any wages in the year) | 0.130 (Figure 1C, p. 190) | 0.065 to 0.260 | 0.066 | 0.063 to 0.077 |  | pass |
| 2 | Hours penalty among those working, year 10 (IDAN.LOENTIMER, all jobs) | 0.097 (Figure 1B, p. 190) | 0.049 to 0.194 | 0.070 | 0.060 to 0.074 | -0.004 | pass |
| 3 | Wage-rate penalty among those working, year 10 (wages / hours) | 0.091 (Figure 1D, p. 190) | 0.046 to 0.182 | 0.081 | 0.074 to 0.091 | +0.004 | pass |
| 4 | The three margins sum to more than the total | 0.097 + 0.130 + 0.091 = 0.318, our sum of Figure 1 panels B to D, against 0.194 in panel A; the paper says only that the three do not sum up to the total (Figure 1, p. 190; footnote 7, p. 189) | sum / total between 1.3 and 2.0 | 1.121 | 1.091 to 1.147 |  | miss |
| 5 | Flat from year 3: mean penalty of years 3 to 5 against years 8 to 10, earnings, planted town as a user sees it | very stable from around event time three (p. 189) | difference within 0.05 | 0.002 | -0.009 to 0.021 |  | pass |
| 6 | Mothers, birth year | almost 30 percent (p. 189) | 0.20 to 0.40 | 0.494 | 0.486 to 0.498 |  | miss |
| 7 | Fathers, birth year | no visible change (p. 189) | within 0.05 of zero | 0.137 | 0.133 to 0.147 |  | miss |
| 8 | Step per child at year 10 | 7-10 percentage points per child (p. 191) | 0.07 to 0.10 | 0.096 | 0.094 to 0.098 |  | pass |
| 9 | Fathers, long run | essentially unaffected (p. 189) | within 2 standard errors of zero | -0.005 | 0.004 to 0.022 |  | pass |
| 10 | Comparison with women without children | 20.6 percent (p. 195) |  |  |  |  | not scored |
| 11 | Public sector | 12 percent (p. 194) |  |  |  |  | not scored |
| 12 | Wage rates diverge and hours converge after year 10 | in words (p. 190) |  |  |  |  | not scored |
| B | The earnings penalty at year 10 on the paper's own kind of sample: a balanced panel | first childbirths 1985 to 2003, parents observed in every year from five years before to ten years after the birth (p. 186); 0.194 (Figure 1 panel A, p. 190) | | 0.085 | 0.118 to 0.183 | | reported, not judged |

The named test (rows 1 to 3: all three of the right sign and at least two in their band): **pass** (3 of the right sign, 3 in band).

- Row 1: 3139 of the 3720 mothers have wages; 3360 would without their own load.
- Row 2: penalty 0.1001 in the planted population, 0.0298 in the null population; 6898 mothers at year 10; noise floor (fathers, planted minus null): -0.0038; mean over the 7 pairs built 0.0676 (standard error 0.0018).
- Row 3: penalty 0.0730 in the planted population, -0.0076 in the null population; 6898 mothers at year 10; noise floor (fathers, planted minus null): +0.0036; mean over the 7 pairs built 0.0824 (standard error 0.0020).
- Row 4: (0.0658 + 0.0703 + 0.0806) / 0.1933; from the paper's figures: (0.097 + 0.130 + 0.091) / 0.194 = 0.318 / 0.194 = 1.64, our sum and our ratio of Figure 1, panels A to D (p. 190); the paper prints neither 0.318 nor the ratio, and its footnote 7 (p. 189) says only that the three penalties do not sum up to the overall one.
- Row 5: mean of the 7 planted populations built (seeds [20080101, 1, 3, 4, 5, 6, 7]); published seed alone 0.0089.
- Row 8: 1 child: 0.093 (759 mothers); 2 children: 0.191 (2107 mothers); 3 children: 0.289 (782 mothers); 4 children: 0.380 (72 mothers).
- Row 9: standard error 0.0159; two standard errors 0.0319.
- Row 10: not measured.
- Row 11: absent: the population has no mechanism for it.
- Row 12: cannot appear: the effect is a step per child, and the population has 18 years.
- Row B: event study 0.5136 in the planted population, 0.4290 in the null population, paired 0.0845; the key's plain ratio on the same 1246 mothers 0.1872; the key's gaps through the same regression 0.1045; 1283 fathers.

Limits:

- The paper's hours are capped pension hours; the town's are LOENTIMER with a different cap that binds for about a quarter of mothers' jobs. Even a perfect town would not give 0.097 and 0.091. Participation is the cleanest row.
- Rows 2 and 3 are measured among those working, so they carry selection: the mothers pushed out of work are those with low potential.
- The plan's expectation, written before any run and not a result: participation low but possibly in band, hours in band, wage rate uncertain because of the cap, row 4 a miss (the town's margins multiply nearly exactly), row 5 a pass, rows 6 and 7 misses.
