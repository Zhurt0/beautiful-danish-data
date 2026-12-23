# The planted child penalty at 100,000 people: the judgment

Run on 23 December 2026, as registered in `REGISTRATION.md` (section 7), by an AI assistant working for the owner. One thing was not as registered, and it concerns `kappa` only: the search that found it (see "What was run"). Words were added the same day after a review; they are listed at the end. No number here changed. The same for machines: `judgment.json` (a summary) and `judgment_T.json` (everything `check_planted.py` wrote, with the words of every structure check).

## Verdict

**Passed on all four judgment seeds.** On seeds 4, 5, 6 and 7 the absolute value of T is at most the tolerance of 0.01206, the pair is a pair (checks 2, 3, 4 and the exactness of the key hold), and the estimator and the generator are the registered ones. The stop rule does not apply.

The largest |T| is 0.0024 (seed 6), a fifth of the tolerance and less than one bootstrap standard error. The mean of T over the four seeds is +0.0011.

## What was run

- `kappa` 0.2329, the calibrated value (`planted_calibrated.json`), the same on all four seeds. It was set on the answer key of the published seed alone.
- **`kappa` was found by the search of `AMENDMENT_1.md`, not by the registered one**: bracket 0.2 to 0.2525 and a stop within 0.002 of the target, where the registration said 0.0 to 0.4 and 0.0005. The amendment was written after the development builds had been seen (the key's value and T at 0.2525) and committed before any calibration build. The key's value, 0.1933, is 0.0007 from the target: inside the registered acceptance of 0.005, but it would not have met the registered stop. Nothing was recalibrated after the judgment seeds were seen.
- Tolerance 0.012059, from `tolerance.json`, committed before the calibration and not recomputed.
- For each seed in turn: one null build and one planted build of 100,000 people, T with 500 bootstrap draws, the structure checks, then both builds deleted. Each judgment seed was built with the plant on once.
- Command, once per seed: `check_planted.py <scratch> --registration 100k --T <seed> --planted sandbox/planted_100k/planted_calibrated.json --judgment --keep`. `--keep` left the pair in place for a few minutes so that the numbers of the untargeted table could be taken from it before it was deleted; those numbers were not read before the verdict.

## T on each seed

T = [ a(null) - a(planted) - a(gaps) ] / c(planted) at event time 10. Coefficients in kroner.

| Seed | T | Bootstrap s.e. | a(null) | a(planted) | Change | a(gaps) | c(planted) | Women at year 10 | Key at year 10 (mothers) | |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | -0.00018 | 0.00273 | -13,474 | -78,345 | 64,871 | 64,936 | 365,083 | 8,766 | 0.1946 (3,695) | pass |
| 5 | +0.00049 | 0.00257 | -6,732 | -71,774 | 65,042 | 64,865 | 358,834 | 8,683 | 0.1978 (3,727) | pass |
| 6 | +0.00238 | 0.00286 | -7,914 | -74,038 | 66,124 | 65,271 | 358,928 | 8,743 | 0.2011 (3,679) | pass |
| 7 | +0.00165 | 0.00264 | -12,140 | -77,783 | 65,644 | 65,040 | 365,325 | 8,738 | 0.1958 (3,759) | pass |

"Change" is a(null) minus a(planted): what the plant did to the women's coefficient. a(gaps) is what the key's exact gaps do through the same regression. They differ by 65 to 853 kroner on a counterfactual of about 360,000.

## The pair on each seed

| Check | Seeds 4, 5, 6, 7 |
|---|---|
| 2: untouched registers byte-identical, wealth columns of IND identical | holds on all four |
| 3: same files, headers, PNR lists, stored types | holds on all four |
| 4: sorted wages by cell equal; every man's wages, income, tax and disposable income equal | holds on all four |
| 5: the key is exact (men and women without a load: 0 differences) | holds on all four |
| Estimator's hash as registered; generator files as registered | yes on all four |
| Both populations built to the end | yes on all four (770 to 892 seconds a build, peak memory 5.01 GB) |

Not counted on a judgment pair, and said:

- **Check 7 does not hold** on any pair: `sandbox/README.md` does not name the three entries of `planted.json`, because nothing planted is published. The registration puts this check at the release.
- **Check 5, the value**, belongs to the published seed (0.1933 there). On the judgment seeds the same `kappa` gives 0.1946, 0.1978, 0.2011 and 0.1958 on the key. Seed 6 is 0.0071 from the target of 0.194 (Kleven, Landais and Søgaard 2019, Figure 1 panel A, p. 190). The key's value moves from seed to seed by more than the calibration's stop distance.

## Described, not tested: the quantities of the closed test 6b

Tests 6 and 6b failed at 10,000 people and stay failed. The registration asks that their quantities be printed at this size with no tolerance and no verdict.

| Seed | Event study, planted | Event study, null | Paired | Key's plain ratio, same sample | Paired minus key |
|---|---|---|---|---|---|
| 4 | 0.1929 | +0.0176 | 0.1753 | 0.1878 | -0.0126 |
| 5 | 0.1733 | -0.0092 | 0.1825 | 0.1905 | -0.0079 |
| 6 | 0.1888 | +0.0053 | 0.1835 | 0.1895 | -0.0061 |
| 7 | 0.2085 | +0.0335 | 0.1750 | 0.1874 | -0.0125 |

The paired event-study penalty lies 0.006 to 0.013 below the key's plain ratio on all four seeds, as the diagnosis of the old tests said it would: the two are different quantities. T, which compares like with like, is within 0.0024 of zero.

## What this does and does not say

- It says the planted data carry the key's gaps through the benchmark's own estimator, on four populations that had not been built with the plant on.
- It does not say the event study's penalty equals the key's value or the paper's 0.194. On a single population the event study reads 0.17 to 0.21 at year 10 (column "Event study, planted"), because the penalty the event study reads with the switch off (-0.009 to +0.034) is added to it. That penalty is not chance: over the seven seeds built it averages +0.017 (standard error 0.006).
- **How much the test could have caught.** The tolerance of 0.01206 is 4.5 bootstrap standard errors of T (0.0027 on average on these seeds) and 6.6 to 6.8 percent of the planted gap as T sees it (a(gaps) / c(planted): 0.178, 0.181, 0.182, 0.178). With the counterfactual held fixed and each seed's own T as the starting point, a plant that carried the gaps up to 6.7 percent too weakly, or up to 5.3 percent too strongly, would still have passed on all four judgment seeds (6 percent too strongly would have failed on seeds 6 and 7).
- **The tolerance is a chosen rule of thumb.** Its formula, fixed before the judgment, adds the mean T of the development seeds (0.0036) to three standard errors (3 x 0.0028), so an offset of the size already seen is tolerated by construction.
- **T has a small excess that is not explained.** Over the seven pairs at `kappa` 0.2329 (three development, four judgment) T is +0.0021, +0.0072, +0.0031, -0.0002, +0.0005, +0.0024, +0.0017: mean +0.0024, standard error of the mean 0.0009, 2.6 standard errors from zero. On the four judgment seeds alone: mean +0.0011, standard error 0.0006. At 10,000 people the same quantity was -0.0049, also unexplained (`runs/research/recovery/VERDICT.md`): the opposite sign.
- **T is a narrower claim than the tests that failed, and easier to meet.** It was designed after them so that what sank them cancels. The quantity of test 6b on these four seeds, paired minus the key's plain ratio, is -0.0126 to -0.0061 (table above); the old test allowed 0.03. No verdict is drawn from that: the registration forbids running 6b as a test at this size, and tests 6 and 6b stay failed.
- **The plant moves wages among women; it removes none.** The key's value is a gap against what a mother would earn if she alone had no load, not a loss against the null population (`RESULTS.md`, "What the plant does to earnings").
- **What proves the order.** Git proves the order of the commits. That each judgment seed was built with the plant on once, and only after the tolerance and the calibration were committed, rests on `logs/judgment.log` (seed 4 started 13:42:55, after the calibration commit of 13:41:35; no restart) and on file times in the scratch folder, which are outside git and could be changed.
- This is the second registration of the same effect, designed after two failed tests and with their diagnosis in hand (`REGISTRATION.md`, section 1).

## Not done here

The untargeted table, and checks 1 to 5 and 7 on the published seed at the calibrated `kappa`. Nothing is released: `sandbox/planted.json` still says `"on": false`.

## Added after review, 23 December 2026

Reproduced from the stored extracts before writing: the tolerance (0.0036112 + 3 x 0.0028161 = 0.0120593), T on all seven pairs (equal to the stored values to seven decimals), the bootstrap standard error of seed 6 (0.0028595), the null penalties and their mean. Changed in this file: the first paragraph, the second bullet of "What was run", and "What this does and does not say" (the words "chance penalty" replaced; six bullets added). The verdict, the tolerance, `kappa` and every number in the tables are as they were. One of the added bullets first said that a plant "6 percent wrong would have passed"; that was too simple and is corrected (`RESULTS.md`, "Errata"). Full list: `RESULTS.md`, "Corrections after review".
