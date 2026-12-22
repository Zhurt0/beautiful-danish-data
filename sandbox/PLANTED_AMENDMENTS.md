# The planted child penalty: amendments to the tests

`PLANTED_TESTS.md`, `planted_tests.json` and `null_md5.json` stay as they were committed in `e91ea05`, before any planting code. Nothing in them is edited. What has changed since is written here, each amendment committed **before** the thing it fixes is run. The same content, for machines, is in `planted_amendments.json`.

Decided by the owner on 22 December 2026. Numbers about the town in this file were computed on 22 December 2026 by the pass that wrote it, on a pair of towns built on the published seed (20080101) with the generator of commit `fe40eb9` and the calibrated number (kappa 0.252539); they agree with what the builder and the reviewers reported. The pair was deleted afterwards.

## Amendment 1. Test 6 failed as written; test 6b

### Test 6, as written

> 6. Recovery: on the published seed, the paired estimate (planted minus null) of the earnings penalty at year 10, on the key's sample and LOENMV_13, is within 0.03 of the key's value (chosen). If it is not, the estimator and the key measure different things; do not publish until it is understood.

**Verdict: FAILED.**

| On the published seed (first births 2008 to 2015, `LOENMV_13`, no limit on age) | |
|---|---|
| Penalty at year 10, planted town | 0.0130 |
| Penalty at year 10, null town | -0.1311 |
| Paired estimate (planted minus null) | 0.1441 |
| The answer key's value | 0.1933 |
| Difference | -0.0492 (allowed: 0.03) |
| Mothers and fathers at year 10 | 371 and 379 |

**The reason.** The key's sample is first births 2008 to 2015, and the town ends in 2025. From 2015 on, every person-year of that sample lies at or after the birth: 2,324 rows in 2016 to 2025, none of them before the birth. The event study estimates its age and year dummies from those same rows, so the dummies are fitted to parents who already carry the effect and absorb part of it. The key has no such loss: it compares each mother with herself without her load.

**The diagnostic.** Take the exact effect for every mother of the sample (key wages minus wages, in the planted town) and put it through the regression of the event study. With event-time dummies only, the coefficient at year 10 is 0.1933 of the mean key wage (DKK 399,281): the key's value. With the age and year dummies added, as the event study has them, it is **0.1529**. So even with the effect known exactly, this regression returns 0.1529 of the 0.1933 on this sample. The shortfall belongs to the sample, not to the plant.

Test 6 keeps this result. It is not edited, not rerun on another sample under the same name, and `check_planted.py` goes on printing it as it was written.

### Test 6b, fixed here before it is run

**6b. Recovery on the benchmark's own sample.** For each of four seeds, the benchmark's event study as it stands is run on the planted town and on the null town of the same seed. The paired estimate at event time 10 must lie within 0.03 of the planted value that the answer key gives for that same sample at event time 10. It must hold on **each** of the four seeds.

Exactly:

- **The event study** is `child_penalty()` of `sandbox/loop/benchmarks/designs.py` with its default arguments, as the file stands in commit `fe40eb9`. The source of `child_penalty`, `answer_key`, `people`, `ols` and `dummies` is pinned by a hash in `planted_amendments.json`; the test fails if they have been changed.
- **Outcome:** `ERHVERVSINDK_13` of IND, in kroner, zeros and negative values included.
- **Sample:** every first birth. A parent is any person of BEF who is the `MOR_ID` or the `FAR_ID` of at least one person of BEF; the event year is the calendar year of the earliest `FOED_DAG` among those children, with no limit on the year of the birth. Kept: parents aged 20 to 45 at the birth (event year minus the parent's year of birth, both ends included), and their IND person-years of 2008 to 2025 at event times -5 to 10. The panel is unbalanced.
- **Estimate:** separately for men and for women, least squares of the outcome on a dummy for each event time (-1 left out), for each age and for each year, and a constant. The penalty at an event time is (men's coefficient - women's coefficient) / the women's counterfactual, which is the mean prediction of the women's regression without the event-time dummies.
- **Paired estimate:** the penalty at event time 10 in the planted town minus the penalty at event time 10 in the null town (`DATAMARK_PLANT=0`), same seed.
- **The key's value for that same sample:** over the women of the sample at event time 10 in the planted town, sum of gap / (sum of `ERHVERVSINDK_13` + sum of gap), where gap is `LOENMV_13_WITHOUT_HER_LOAD - LOENMV_13` from the answer key, and 0 for a woman-year the key does not list. No regression.
- **Tolerance:** |paired estimate - key's value| at most 0.03, as in test 6.
- **Kappa:** the value to be released, the same on all four seeds. As calibrated it is 0.252539.

**Stop rule. If test 6b fails on any one of the four seeds, the plant is not released.**

If kappa, the planting code of `generate.py` or the event study is changed after 6b has been run on a seed, that result no longer stands and the seed has been seen: a new amendment with new unseen seeds is then needed.

### The four seeds

The test is judged only on seeds whose planted town nobody has built or looked at.

Seeds known to build: 1 3 4 5 6 7 8 11 12 14 16 17 18 19 21 23 24 25 26 27.

Seen with the effect on, from the build logs and scripts under `runs/scratch_plant` and `runs/review/v012`:

| Seed | Seen by |
|---|---|
| 20080101 (published) | the builder (14 calibration builds, the provisional results), all three reviewers (folders `honesty`, `purpose`, `code`), the pass that worked in the folder `verify`, and the pass that wrote this file, to test the code of 6b |
| 1 | the reviewer in the folder `code` and the pass in the folder `verify` (key value, hours and wage rate are quoted in the findings) |
| 3 | the reviewer in the folder `code` and the pass in the folder `verify` (key value is quoted in the findings) |

The four lowest numbers that remain:

**Seeds 4, 5, 6 and 7.**

Still unseen and not used: 8 11 12 14 16 17 18 19 21 23 24 25 26 27.

### The published seed: reported, does not count

On the published seed the value of 6b was seen before this test was written: by the builder, when it looked for the reason of test 6, and by the reviewers. It is reported here and **does not count**.

| Published seed, test 6b | |
|---|---|
| Penalty at year 10, planted town | 0.1300 |
| Penalty at year 10, null town | -0.0639 |
| Paired estimate | 0.1939 |
| The key's value for this sample | 0.1976 |
| Difference | -0.0037 |
| Mothers at year 10 (of them with a load) and fathers | 862 (770) and 845 |

In round figures: 0.194 against 0.198.

### Running it

```
python3 sandbox/check_planted.py <scratch folder> --6b 4 5 6 7 --planted <the calibrated planted.json>
```

One seed can be given alone. A seed other than 4, 5, 6, 7 or the published one is refused. Results are written to `sandbox/planted_6b_results.json`. The towns of the four seeds are deleted after the test unless `--keep` is given.

`check_planted.py` refuses to build a planted town of seed 4, 5, 6 or 7 for anything but test 6b until 6b has a result for that seed. `measure_planted.py` lists seeds 1, 3, 4 and 5 for the untargeted table and builds through the same function, so it stops at 4 and 5 until 6b has been run on them. Run 6b first.

## Amendment 2. Planted and null town are paired in IND only

No band and no verdict rule is changed by this amendment.

**What the reviewers found** (findings C-C1 and B-P5): `PLANTED_TESTS.md` measures rows 2 and 3 as "the benchmark's event study on the planted town minus the same on the null town, same people and births". The people and births are the same. The jobs are not.

**Checked, and it holds.**

- In the code (`generate.py`, commit `fe40eb9`): `jobs()` goes through everyone with wages in one loop and takes every draw from one stream, `RJ`: who leaves a workplace, which one they join, the days, a second job, and the noise of pay per hour in `hourly()`. The plant changes which women have wages and how much, so the number and order of the draws change, and everyone after the first such woman gets other draws, men included. Hours are wages divided by that pay per hour.
- On the published seed: of 74,048 man-years in IND, `LOENMV_13` differs between the two towns in none. Of 48,844 man-years with a job in IDAN in both towns, total `LOENTIMER` is the same in 11,725, or 24.0%.

**What follows.** Men's wages, total income, tax and disposable income are identical in the two towns. Their hours, workplaces and pay per hour are a new draw, and so are the mothers'. "Planted minus null" is therefore paired for wages and unpaired for hours and for wages per hour. The values of rows 2 and 3, and of row 4 which is built from them, carry noise that the pairing does not remove.

**What stays.** The bands of rows 2, 3 and 4; how each row is read; that rows 2 and 3 are judged on the published seed; the named test.

**From now on:**

1. Rows 2 and 3 are each printed together with the **fathers' coefficient** for the same outcome: the men's coefficient at event time 10 in the same event study, as a share of the men's counterfactual, planted town minus null town, same seed. The plant does not touch men, so this difference is noise from the redraw. It is the noise floor.
2. Rows 2 and 3 are each printed with the **mean and standard error** of the paired estimate over the seed pairs built (standard deviation over the pairs, divided by the square root of their number).
3. The page says in words when a verdict cannot be told from noise.

For point 3, a verdict is said to be one that cannot be told from noise when the distance from the published seed's value to the nearer end of the band is smaller than the absolute value of the fathers' coefficient for that outcome on the published seed. This wording rule was chosen by the pass that wrote this amendment, after the published seed's values had been seen. It changes no verdict, only the sentence beside it, and the owner may replace it.

What has been seen on the published seed:

| Row | Paired estimate (planted, null) | Band | Distance to the nearer end | Fathers, planted minus null |
|---|---|---|---|---|
| 2, hours | 0.0519 (0.1125, 0.0606) | 0.049 to 0.194 | 0.0029 | -0.0087 |
| 3, wage rate | 0.1430 (0.0398, -0.1032) | 0.046 to 0.182 | 0.0390 | +0.0251 |
| for comparison: wages (`LOENMV_13`) | | | | +0.0000 |

**Not done in this commit:** `measure_planted.py`, `PLANTED_RESULTS.md`, the README and the page are unchanged. The printing described above is still to be written.
