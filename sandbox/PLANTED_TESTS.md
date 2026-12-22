# The planted child penalty: what is tested, fixed before any planted run

Fixed on 22 December 2026, when the town was version 0.11.1 (commit `990f2fd`) and held no planting code. The same content, for machines, is in `planted_tests.json`. The town without the planted effect is pinned by `null_md5.json`.

The paper: Kleven, Landais and Søgaard (2019), Children and Gender Inequality: Evidence from Denmark, AEJ: Applied Economics 11(4): 181-209. Pages are journal pages of the article.

**One number is aimed at**: the long-run child penalty in earnings at event time 10, 0.194 (Figure 1 panel A, p. 190; equation (2), p. 188). Everything below is **not** aimed at.

Rules:

- Results are printed whether they pass or miss, and never stop the build.
- A term added later to repair a miss moves that result from this table to the table of calibrated numbers.
- The bands are not changed after the first planted run.
- A penalty is positive when mothers (or fathers) are lower. A band includes its two ends.

Every band is chosen, with no source. Where the plan left something open, the reading written here, before any run, is the one that counts; those rows are marked **AMBIGUOUS**.

How a row is measured:

- **K**: on the answer key (exact for the seed).
- **P**: the benchmark's event study on the planted town minus the same on the null town, same people and births, outcome and sample as stated; reported for the published seed, with the spread over four seed pairs.

## The untargeted results

| # | Result | Paper | Measured | Pass band | Counts as |
|---|---|---|---|---|---|
| 1 | Participation penalty, year 10 (any wages in the year) | 0.130, Figure 1C, p. 190 | K | 0.065 to 0.260 | the named test |
| 2 | Hours penalty among those working, year 10 (IDAN.LOENTIMER, all jobs) | 0.097, Figure 1B, p. 190 | P | 0.049 to 0.194 | the named test |
| 3 | Wage-rate penalty among those working, year 10 (wages / hours) | 0.091, Figure 1D, p. 190 | P | 0.046 to 0.182 | the named test |
| 4 | The three margins sum to more than the total | 0.318 against 0.194, footnote 7, p. 189 | from rows 1 to 3 | sum / total between 1.3 and 2.0 | a test |
| 5 | Flat from year 3: mean penalty of years 3 to 5 against years 8 to 10, earnings, planted town as a user sees it | "very stable from around event time three", p. 189 | event study, mean over the seed towns built | difference within 0.05 | a test |
| 6 | Mothers, birth year | "almost 30 percent", p. 189 | event study | 0.20 to 0.40 | a test, expected to miss |
| 7 | Fathers, birth year | "no visible change", p. 189 | event study | within 0.05 of zero | a test, expected to miss |
| 8 | Step per child at year 10 | "7-10 percentage points per child", p. 191 | K, by number of children | 0.07 to 0.10 | weak: nearly mechanical (0.194 / 2.03 children = 0.096, rough, from design A) |
| 9 | Fathers, long run | "essentially unaffected", p. 189 | event study | within 2 standard errors of zero | placebo for code, not evidence |
| 10 | Comparison with women without children | 20.6 percent, p. 195 | not scored |  | the planted number seen twice |
| 11 | Public sector | 12 percent, p. 194 | not scored |  | no mechanism: reported as absent |
| 12 | Wage rates diverge and hours converge after year 10 | in words, p. 190 | not scored |  | cannot appear: a step, and 18 years |

**The named test** (rows 1 to 3) passes if all three have the right sign and at least two lie in their band. The bands of rows 1 to 3 are half to double the paper's value. Rows 2 and 3: half of 0.097 is 0.0485 and half of 0.091 is 0.0455; the plan writes 0.049 and 0.046, and those are the bands.

## How each row is computed, and the readings

**Row 1.** On the answer key: mothers at event time 10, first births 2008 to 2015. **AMBIGUOUS.** The plan gives the key's formula for earnings only. Reading: (mothers with wages on the key - mothers with wages in the town) / mothers with wages on the key, where 'with wages' is LOENMV_13 > 0 in the year, on the same mothers and year as the calibrated number.

**Row 2.** The benchmark's event study on the planted town minus the same on the null town, same people and births; outcome: the year's LOENTIMER summed over all the person's IDAN jobs; sample: person-years with hours above zero. **AMBIGUOUS.** The band is judged on the published seed; the spread over four seed pairs is printed beside it and is not scored. 'Among those working' read as hours above zero in the year.

**Row 3.** As row 2; outcome: wages divided by hours. **AMBIGUOUS.** The plan does not name the columns. Reading: IND.LOENMV_13 divided by the hours of row 2, for person-years with both above zero (the paper's code divides the same wage variable by its hours). Judged on the published seed, as row 2.

**Row 4.** (Town's value of row 1 + row 2 + row 3) / the town's earnings penalty at year 10. **AMBIGUOUS.** The plan does not say which total. Reading: the earnings penalty at year 10 on the answer key (the value reached by the calibration), published seed. The paper's ratio 0.318 / 0.194 = 1.64 is arithmetic on the two numbers of the footnote.

**Row 5.** The benchmark's event study of earnings on the planted town alone (not minus the null town); mean of the estimates at event times 3, 4, 5 minus the mean at 8, 9, 10; averaged over the seed towns built. **AMBIGUOUS.** 'Within 0.05' read as an absolute difference of at most 0.05. The event study is the benchmark's own (sandbox/loop/benchmarks/designs.py, child_penalty), with its outcome and sample as they stand when the tests are run. 'The seed towns built' read as the published seed and the four further seeds of the paired comparison.

**Row 6.** The benchmark's event study of earnings, mothers, event time 0, planted town. **AMBIGUOUS.** The plan does not say which towns. Reading: the published seed's planted town as a user sees it; the spread over seeds is printed and not scored.

**Row 7.** The benchmark's event study of earnings, fathers, event time 0, planted town. **AMBIGUOUS.** As row 6. 'Within 0.05 of zero' read as an absolute value of at most 0.05.

**Row 8.** On the answer key: the earnings penalty at event time 10 by the mother's number of children born by then (1 to 4, as the load counts them). **AMBIGUOUS.** The plan does not say how one step is taken from up to four groups. Reading: the slope of a line through the origin fitted to (number of children, penalty of that group), each group weighted by its mothers; every group's penalty and count are printed.

**Row 9.** The benchmark's event study of earnings, fathers, planted town. **AMBIGUOUS.** 'Long run' read as event time 10, as for the mothers; the standard error is the event study's own for that coefficient; published seed.

Rows 10 to 12 are reported and not scored.

## Limits, printed with the table

- The paper's hours are capped pension hours; the town's are LOENTIMER with a different cap that binds for about a quarter of mothers' jobs. Even a perfect town would not give 0.097 and 0.091. Participation is the cleanest row.
- Rows 2 and 3 are measured among those working, so they carry selection: the mothers pushed out of work are those with low potential.
- The plan's expectation, written before any run and not a result: participation low but possibly in band, hours in band, wage rate uncertain because of the cap, row 4 a miss (the town's margins multiply nearly exactly), row 5 a pass, rows 6 and 7 misses.

## Acceptance tests

These stop the release.

- [ ] 1. Switch off: every CSV has the md5 in null_md5.json.
- [ ] 2. Switch on: BEF, UDDA, DOD, LMDB, KRSI, KRAF, KRKO, KRAN, T_TUMOR, UDFK and REAL are byte-identical to the null town; so is every wealth column of IND.
- [ ] 3. Same file list, same headers in the same order, same type of every column as the null town; same PNR set in every BEF and IND file. conformance.py passes unchanged.
- [ ] 4. In every sex and age cell and year the sorted list of LOENMV_13 equals the null town's. Every man's LOENMV_13, total income, tax and DISPON_13 equals the null town's.
- [ ] 5. Answer key: key wages equal actual wages for every man and every woman with load 0; the value at year 10 is within 0.005 of the target.
- [ ] 6. Recovery: on the published seed, the paired estimate (planted minus null) of the earnings penalty at year 10, on the key's sample and LOENMV_13, is within 0.03 of the key's value (chosen). If it is not, the estimator and the key measure different things; do not publish until it is understood.
- [ ] 7. planted.json is complete for every entry; no planted literal in generate.py; every entry id appears in the README.
- [ ] 8. All existing identity checks pass (generate.checks, more_registers.checks).
- [ ] 9. This file was committed before the commit that adds kappa's value (visible in git log).

Looked at by eye, not by machine:

- [ ] the figure
- [ ] women's wage percentiles by age against the null town
- [ ] the fit table beside the null town's (women's hourly pay may fall, because lowering mothers' pay per hour is not offset)
- [ ] the share of mothers with neither wages nor transfers, since the transfer scores are untouched
