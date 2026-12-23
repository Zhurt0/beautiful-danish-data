# The planted child penalty at 100,000 people: a new registration

Fixed on 23 December 2026, before any planted population of 100,000 people was built. The same content, for machines, is in `registration.json`; the scripts read their rules from there. Neither file is edited after this commit. What changes later is written in a dated amendment beside them, committed before the thing it changes is run.

Written by an AI assistant working for the owner, on the owner's instruction to register anew at 100,000 people.

## 1. What this is, said openly

This is the **second** registration of the same planted effect. The first, at 10,000 people, is closed, and its record is not edited:

- `sandbox/PLANTED_TESTS.md`, `planted_tests.json`, `null_md5.json`: the tests, fixed before any planting code existed.
- `sandbox/PLANTED_AMENDMENTS.md`, `planted_amendments.json`: test 6 **failed** as written; test 6b was written in its place.
- `sandbox/planted_6b_results.json`: test 6b **failed** on two of its four seeds (4 and 7). By its stop rule the plant was not released. That stands.
- `sandbox/GEO_NOTE.md`: the generator then got a new geography, the 10,000 files changed, and the registration was closed.

This registration was **designed after those two failures and with their diagnosis in hand**. Three independent diagnoses and a judge's pass (`runs/research/recovery/VERDICT.md`, outside the repository) found the planted data sound and the tests at fault: they compared the event study's own regression and denominator with the key's plain ratio, the null town's chance penalty did not cancel, and the tolerance of 0.03 stood against a standard error of the test itself of about 0.018. The statistic below is the one that verdict recommends, and it was computed on seven seeds of the old 10,000 population before being proposed (mean -0.0049, standard deviation 0.0044, bootstrap standard error per seed 0.0084 to 0.0099; the verdict's figures, not recomputed here). A reader should weigh it as a test chosen with that knowledge.

What is new, and what makes it a test at all: the population is another one (100,000 people, the new geography, every file different), the judgment seeds have never been built with the plant on at this size, and the tolerance follows from a formula fixed here, before the numbers that go into it exist.

It does **not** claim that the benchmark's child penalty equals the answer key. It asks one thing: do the planted data carry the key's gaps through the benchmark's own estimator?

## 2. Size, seed, generator

| | |
|---|---|
| People at the start | 100,000 (`DATAMARK_N=100000`) |
| Published seed | 20080101 |
| Generator | commit `623fcd0` ("Words for 100,000 people spread over Denmark (draft, not published)"), version string `0.12.0-dev` |
| Pinned | the sha256 of `generate.py`, of every input it reads, and of `loop/seeds.py` and `loop/sbdata.py` are in `registration.json`; if one changes, the scripts measure nothing under this registration |
| Null files | `null_md5.json`: the md5 of all 295 CSVs of the published seed with the switch off (`DATAMARK_PLANT=0`), built on 23 December 2026 in 768 seconds |

A change to the generator, to an input, or to the event study after this commit ends this registration as the new geography ended the first.

## 3. The mechanism and the one calibrated number

Unchanged from the plan (`runs/research/calibrated_plan.md`, section 3) and from the code as it stood for the first registration:

- load = the number of her children born up to the year, at most 4, for women; 0 for men;
- effective potential = potential minus `kappa` times load, used in place of potential in exactly three places: who has wages, the earnings rank, pay per hour. Potential itself is never changed.

One number is calibrated: `kappa`. The value found at 10,000 people (0.252539) is **not** carried over.

**The target** is the long-run child penalty in earnings at event time 10, **0.194** (Kleven, Landais and Søgaard 2019, Figure 1 panel A, p. 190; equation (2), p. 188). It is set **on the answer key** of the published seed: sum of (wages without her own load minus wages) over sum of wages without her own load, among mothers ten years after a first birth in 2008 to 2015. No regression is involved.

How: `calibrate_planted.py --registration 100k`, bisection from the bracket 0.0 to 0.4, stopped within 0.0005 of the target or after 14 builds, the closest step kept; accepted if the key's value is within 0.005 of the target. The result goes to `planted_calibrated.json`. `kappa` is never set, moved or chosen by looking at T, at an event study or at a judgment seed.

## 4. The recovery statistic T

For one seed, with a null population (switch off) and a planted population (same seed, same people and births):

**T = [ a(null) - a(planted) - a(gaps) ] / c(planted)**, at event time 10, where

- **a(.)** is the women's coefficient at event time 10 of the benchmark's event study, `child_penalty()` of `sandbox/loop/benchmarks/designs.py`, with its default arguments;
- **a(null)**, **a(planted)**: that event study on the null and on the planted population;
- **a(gaps)**: the same regression on the key's exact gaps: for every person-year of IND, `LOENMV_13_WITHOUT_HER_LOAD - LOENMV_13` from the answer key, and 0 where the key lists nothing;
- **c(planted)**: the women's counterfactual in the planted population: the mean, over the women's rows at event time 10, of what the regression predicts without the event-time dummies.

In one line: the estimator applied to the planted data, against the same estimator applied to the key's exact gaps, in kroner, then divided once. The null population's chance penalty cancels because the difference is taken in kroner before dividing, and the men are the same in both populations, so they drop out; the code checks that they are.

The estimator, stated from the code (commit `623fcd0`; the source of `child_penalty`, `answer_key`, `people`, `ols` and `dummies` is pinned by a hash, which is the same hash as for test 6b):

- **Outcome:** `ERHVERVSINDK_13` of IND, in kroner, zeros and negative values included.
- **Sample:** a parent is any person of BEF who is the `MOR_ID` or `FAR_ID` of at least one person of BEF; the event year is the calendar year of the earliest `FOED_DAG` among those children, with no limit on the year of the birth. Kept: parents aged 20 to 45 at the birth (event year minus the parent's year of birth, both ends included), and their IND person-years of 2008 to 2025 at event times -5 to 10. Unbalanced.
- **Regression:** for women, least squares of the outcome on a dummy for each event time (-1 left out), for each age, for each year, and a constant.

One thing the code has to do differently from the sentence above. `child_penalty()` cannot be run on the gaps alone: it divides the men's coefficients by the men's counterfactual, and men have no gap. So it is run on the planted population with the outcome `ERHVERVSINDK_13 + gap`, and a(gaps) is that coefficient minus a(planted). Least squares is linear in the outcome, so this is the regression on the gaps; the code also runs the regression on the gaps alone on the same rows and stops if the two differ by a hundredth of a krone.

**Sign.** T below zero: the planted data moved the women's coefficient by less than the key's gaps do through the same regression.

**Bootstrap standard error.** 500 draws. A draw takes as many women as the sample has, with replacement; every row of a woman is weighted by the number of times she is drawn; the three coefficients and the counterfactual are recomputed by weighted least squares and T from them. The standard error is the standard deviation of T over the draws. Random numbers: `numpy.random.default_rng([20261223, seed])`.

## 5. Seeds

**Development seeds: 20080101 (the published seed), 1 and 3.** Anything may be looked at on them, at any `kappa`. Nothing seen on them is a test.

**Judgment seeds: 4, 5, 6 and 7.** The rule: the four lowest numbers from 4 upward whose starting population passes the generator's checks at 100,000 people. Tested on 23 December 2026 with `seed_start.py`: the start of the null build only (no year run, nothing planted), with the conditions `generate.checks()` puts on a BEF file. Seeds 4, 5, 6 and 7 all pass.

- No planted population of seeds 4 to 7 has been built at this size. I looked for one: no answer key file under `runs/scratch_scale`, `runs/research/scale`, `runs/scratch_plant` or `runs/review`, and no log line of a planted build under the first three. Their starts were built without the plant, for the test above. Nothing else of them has been built by this pass.
- At 10,000 people, seeds 4 to 7 were the seeds of test 6b, with the old generator. Those were other populations: every file differs since the new geography. The numbers are the same, the people are not.
- `check_planted.py` refuses a planted build of a judgment seed except by the judgment itself, once, and only when the tolerance is committed.
- If a judgment seed's **null** build is stopped by the generator's checks, the seed is replaced by the next lowest number from 8 upward that passes, decided from null builds only and written in a dated amendment before any planted build of the replacement. If its **planted** build is stopped, that counts as a failure of the seed.
- Forecasts of the old 6b difference for unseen seeds of the old population exist (`runs/research/recovery/estimator/summary.txt`). They concern other populations and do not forecast T.

## 6. The tolerance: a formula, fixed now

**tolerance = the smaller of 0.02 and ( |mean of T over the three development seeds| + 3 x the mean of their three bootstrap standard errors )**

with T and its standard error computed exactly as in section 4, on each development seed, at 100,000 people, with `kappa` 0.2525. That is the 10,000 value rounded to four decimals, used only to measure noise; it is not calibrated for this size (`planted_development.json`).

- The number follows mechanically: `check_planted.py --registration 100k --tolerance` reads the three results and writes `tolerance.json` with every input, once. It is not recomputed after the calibration and never after a judgment seed has been built with the plant on.
- The cap of 0.02 is the tolerance the verdict gave as its example for 850 mothers at 10,000 people. A test at ten times the size is not to be looser than that.
- Why this form: a sound plant's T on a new seed is the systematic offset plus noise of about one standard error. The mean on the development seeds stands for the offset, three standard errors for the noise. The choice of 3, of the mean of the three standard errors and of the cap is mine, made before any of the numbers existed at this size.

## 7. The judgment and the stop rule

On each of the four judgment seeds, at the calibrated `kappa`, the same on all four: one null build, one planted build, T.

**It passes if, on each of the four seeds, |T| is at most the tolerance,** the two populations are a pair (checks 2, 3, 4 and the exactness of the key in section 8 hold), and the estimator and generator are the registered ones.

**Stop rule. If any one of the four fails, the plant is not released at this size, and there is no further recovery test for this version of the generator.**

Whatever the outcome, a page that shows this plant also shows: tests 6 and 6b as failed at 10,000; that this is a second registration made after them; and the quantities of test 6b at this size (the paired event-study penalty against the key's plain ratio), printed as a description with no tolerance and no verdict.

Not to be done (from the verdict, carried over): retune `kappa` to make T or a paired estimate hit; widen the tolerance afterwards; rerun the judgment on other seeds or drop a seed; choose seeds knowing their results; change the estimator and keep the name; run test 6 or 6b as a test at this size.

## 8. Acceptance tests carried over

From `PLANTED_TESTS.md`. These stop the release.

1. Switch off: every CSV of the published seed has the md5 in `null_md5.json`.
2. Switch on: BEF, UDDA, DOD, LMDB, KRSI, KRAF, KRKO, KRAN, T_TUMOR, UDFK and REAL are byte-identical to the null population; so is every wealth column of IND.
3. Same file list, same headers, same list of PNR in every IND file; stored types and the comparison with replication code unchanged. (The kinds of value column by column are not compared at this size.)
4. In every sex and age cell and year the sorted list of `LOENMV_13` equals the null population's. Every man's `LOENMV_13`, total income, tax and `DISPON_13` equals the null population's.
5. Answer key: key wages equal actual wages for every man and every woman with load 0; at the calibrated `kappa` the value at year 10 is within 0.005 of the target.
6. Tests 6 and 6b are **not** carried over. They stay failed. T stands in their place.
7. `planted.json` is complete for every entry; no planted literal in `generate.py`; every entry id appears in the README.
8. Both populations build to the end, so the generator's own checks pass.
9. This file was committed before any planted population of 100,000 people was built and before `kappa` has a value at this size.

Checks 2 to 5 and 7 are computed on every pair that `check_planted.py --T` builds and stored with its result. All must hold on the published seed at the calibrated `kappa` before a release. On 23 December 2026 check 7 does not hold: the README does not name the entries, because nothing planted is published.

## 9. The untargeted rows, carried over

The twelve rows of `PLANTED_TESTS.md`, with the same paper values, the same bands (rows 1 to 3: half to double the paper's value) and the same readings. They are judged at the calibrated `kappa`, never on the development builds. Results are printed whether they pass or miss and never stop a build.

| # | Result | Paper | Measured | Pass band | Counts as |
|---|---|---|---|---|---|
| 1 | Participation penalty, year 10 | 0.130, Figure 1C, p. 190 | key | 0.065 to 0.260 | the named test |
| 2 | Hours penalty among those working, year 10 | 0.097, Figure 1B, p. 190 | paired event study | 0.049 to 0.194 | the named test |
| 3 | Wage-rate penalty among those working, year 10 | 0.091, Figure 1D, p. 190 | paired event study | 0.046 to 0.182 | the named test |
| 4 | The three margins sum to more than the total | 0.318 against 0.194, footnote 7, p. 189 | rows 1 to 3 | sum / total between 1.3 and 2.0 | a test |
| 5 | Flat from year 3: years 3 to 5 against 8 to 10 | "very stable from around event time three", p. 189 | event study, mean over the planted populations built | difference within 0.05 | a test |
| 6 | Mothers, birth year | "almost 30 percent", p. 189 | event study | 0.20 to 0.40 | a test, expected to miss |
| 7 | Fathers, birth year | "no visible change", p. 189 | event study | within 0.05 of zero | a test, expected to miss |
| 8 | Step per child at year 10 | "7-10 percentage points per child", p. 191 | key | 0.07 to 0.10 | weak: nearly mechanical |
| 9 | Fathers, long run | "essentially unaffected", p. 189 | event study | within 2 standard errors of zero | placebo for code |
| 10 | Comparison with women without children | 20.6 percent, p. 195 | not scored | | |
| 11 | Public sector | 12 percent, p. 194 | not scored | | |
| 12 | Wage rates diverge and hours converge after year 10 | in words, p. 190 | not scored | | |

**The named test** (rows 1 to 3) passes if all three have the right sign and at least two lie in their band.

Readings at this size, where the old wording named towns or seeds:

- Rows 1 to 4 and 6 to 9 are judged on the published seed. Beside them are printed the development seeds 1 and 3 and, after the judgment, the four judgment seeds; those are not scored.
- Row 5 is the mean over the planted populations built: the published seed, seeds 1 and 3, and the four judgment seeds once judged.
- **Beside rows 2 and 3, the fathers' coefficient as the noise floor** (Amendment 2 of the closed registration): for the same outcome, the fathers' penalty at year 10 in the planted population minus the same in the null population. The plant does not touch men's wages; their hours and pay per hour are a new draw of the job stream, so this difference is noise. Also printed: the mean and standard error over the pairs built. A verdict is said to be one that cannot be told from noise when the nearer end of the band is closer than the fathers' coefficient.
- **An extra row, reported and not judged: the paper's own kind of sample.** The paper uses first births 1985 to 2003 with parents observed in every year from five before to ten after (p. 186). Here: parents with a first birth in 2013, 2014 or 2015, the only birth years with all sixteen event times inside 2008 to 2025, who have an IND row in each of those years; no limit on age. Printed: the event study on both populations, their difference, the key's plain ratio and the key's gaps through the same regression. It is not judged because it was not registered before the first planted town existed. With three birth years, year and event time are told apart only through age at birth, so it is expected to be noisy.

Expected to miss, as written before the first run and carried over: row 4 (the margins multiply nearly exactly), rows 6 and 7 (the birth year).

**Seen before.** These rows were measured at 10,000 people on the old population (`runs/scratch_plant`; Amendment 2 shows rows 2 and 3 on the published seed). The bands are carried over unchanged with that knowledge.

The limits printed with the table are those of `PLANTED_TESTS.md`: the paper's hours are capped pension hours and the population's are not the same measure; rows 2 and 3 carry selection.

## 10. What has been seen at the moment of this commit

- At 100,000 people: one null build of the published seed (the md5 list) and the starts of seeds 4 to 7 without the plant. **No planted population.**
- At 20,000 people, to test the code, with the plant on at `kappa` 0.2525: the development seeds 20080101, 1 and 3. T came out at -0.0069, +0.0046 and +0.0030, with bootstrap standard errors of 0.0064 to 0.0066 (about 1,700 women at year 10). The untargeted table was printed on the same three pairs, and two steps of the calibration were run on the published seed (`kappa` 0.4 and 0.2). Another size, development seeds, a test of the code; said here because it was seen.
- No judgment seed has been built with the plant on at any size since the new geography.

## 11. Order of work from here

1. This commit.
2. Development seeds at 100,000 with `kappa` 0.2525: T and its standard error; `tolerance.json`; commit.
3. Calibration on the published seed; `planted_calibrated.json`; commit.
4. The judgment: seeds 4, 5, 6, 7, once.
5. The untargeted table (`measure_planted.py --registration 100k`).

```
python3 sandbox/check_planted.py <scratch> --registration 100k --null --reuse
python3 sandbox/check_planted.py <scratch> --registration 100k --T 20080101 1 3 --planted sandbox/planted_100k/planted_development.json
python3 sandbox/check_planted.py <scratch> --registration 100k --tolerance
python3 sandbox/calibrate_planted.py <scratch> --registration 100k --write
python3 sandbox/check_planted.py <scratch> --registration 100k --T 4 5 6 7 --planted sandbox/planted_100k/planted_calibrated.json --judgment
python3 sandbox/measure_planted.py <scratch> --registration 100k
```

A build at 100,000 people takes about 13 minutes and one runs at a time. The published site and the released files are not touched by any of this.
