# The planted child penalty at 100,000 people: results after the judgment

Written on 23 December 2026 by an AI assistant working for the owner, after the judgment passed (`JUDGMENT.md`). Corrected the same day after a review; what was changed is listed at the end, old words beside new. No number in this file changed. For machines: `results.json`. The registered table as the script printed it: `UNTARGETED_RESULTS.md` and `untargeted_results.json`. Rows, bands and readings are those of `REGISTRATION.md`, section 9, fixed before any planted population of this size existed and carried over from the closed registration.

When this was written nothing was released and `sandbox/planted.json` said `"on": false`. **Released in Datamark 1.0.0** (decided by the owner on 23 December 2026): the entries of `planted_calibrated.json` are in `sandbox/planted.json`, switched on for a build of 100,000 people only, and `sandbox/README.md` names the three entries, which was all that check 7 waited for. The text and the tables below are left as they were.

## What an event study reads on the published seed

The benchmark's event study (`child_penalty()` of `sandbox/loop/benchmarks/designs.py`, default arguments) on the planted files of seed 20080101, `kappa` 0.2329, at event time 10:

| | Value |
|---|---|
| **Event study, planted files** | **0.197, standard error 0.022** |
| The key's value (the calibrated number; 3,720 mothers, first births 2008 to 2015) | 0.1933 |
| The paper (Kleven, Landais and Søgaard 2019, Figure 1 panel A, p. 190) | 0.194 |
| The key's plain ratio on the event study's own sample (8,706 women) | 0.186 |
| The same event study with the switch off | 0.015 |
| Planted minus null | 0.182 |

- A user who runs the event study on the published-seed files reads 0.197. **That is not evidence that the event study recovers 0.194.** Two offsets of opposite sign nearly cancel:
  - With the switch off, the same event study already reads a penalty: +0.015 on this seed and **+0.017 on average over the seven seeds** (standard error 0.006, standard deviation 0.015, above zero on six of seven). That is a property of the generator, not luck on one seed. The fathers' long-run coefficient leans the same way (mean +0.010, standard error 0.004).
  - Planted minus null lies **0.018 below the key's value** on average (0.179 against 0.197 over the seven pairs).
  - On average: key 0.197, minus 0.018, plus 0.017, gives the mean reading of 0.196 (0.1955 before rounding). On the published seed: key 0.193, minus 0.012, plus 0.015, gives 0.197. Over the seven planted populations the reading is 0.173 to 0.209 (standard deviation 0.012).
- The standard error is computed here, not by `child_penalty()`: the square root of the sum of the squared standard errors of the women's and the men's coefficients (clustered by person), over the women's counterfactual. Women alone: 0.191 (0.011). Men alone: -0.005 (0.016).
- Planted minus null is 0.175 to 0.184 on the seven pairs, below the key's calibrated 0.193 to 0.201. They are different quantities (another sample, another denominator); T is the comparison that holds them equal, and it is within 0.0024 of zero on the judgment seeds.

## What the plant does to earnings: it moves wages among women

**The plant takes nothing out of the population. It reshuffles wages among women in the same five-year age group.** Wages are dealt by rank inside each cell of sex, age group and year, and check 4 holds: the sorted wages of every cell equal the null population's. The sum of wages is the same with the switch on and off. What mothers lose, other women in the same cell gain.

So "penalty 0.1933" is **not** a loss of 19 percent against the population without the plant. It is the key's gap: what a mother earns against what she would earn if **she alone** had no load and every other woman kept hers.

Women of the event-study sample on the published seed, `kappa` 0.2329; mean earnings (`ERHVERVSINDK_13`) in kroner, and the key's mean gap in wages:

| Event time | Women | Null | Planted | Planted minus null | In percent | Key's mean gap |
|---|---|---|---|---|---|---|
| -5 | 5,446 | 132,626 | 141,588 | +8,962 | +6.8 | 0 |
| -4 | 5,878 | 148,851 | 160,433 | +11,581 | +7.8 | 0 |
| -3 | 6,325 | 167,624 | 181,556 | +13,932 | +8.3 | 0 |
| -2 | 6,838 | 185,880 | 202,445 | +16,565 | +8.9 | 0 |
| -1 | 7,304 | 205,036 | 224,668 | +19,632 | +9.6 | 0 |
| 0 | 7,818 | 122,562 | 123,211 | +650 | +0.5 | 20,435 |
| 1 | 7,881 | 170,387 | 166,356 | -4,031 | -2.4 | 29,189 |
| 2 | 8,017 | 216,184 | 208,202 | -7,982 | -3.7 | 36,584 |
| 3 | 8,115 | 235,476 | 224,662 | -10,814 | -4.6 | 41,720 |
| 4 | 8,219 | 248,260 | 235,864 | -12,396 | -5.0 | 46,986 |
| 5 | 8,253 | 261,425 | 247,426 | -13,999 | -5.4 | 51,602 |
| 6 | 8,352 | 271,172 | 256,382 | -14,790 | -5.5 | 56,443 |
| 7 | 8,462 | 280,629 | 265,746 | -14,883 | -5.3 | 59,125 |
| 8 | 8,563 | 289,784 | 274,818 | -14,966 | -5.2 | 61,578 |
| 9 | 8,655 | 296,409 | 281,863 | -14,546 | -4.9 | 63,640 |
| 10 | 8,706 | 302,775 | 288,026 | -14,749 | -4.9 | 65,833 |

- **At year 10 mothers earn 4.9 percent less than in the null population** (14,749 kr.), while the key's mean gap is 65,833 kr.
- **Women who are not yet mothers earn more than in the null population**: 6.8 percent five years before the first birth, rising to 9.6 percent (19,632 kr.) in the year before it.
- Over all rows of this sample earnings are 2.0 percent lower with the plant; the women outside it gain the rest.
- The women's coefficient at year 10 moves by 65,382 kr. (from -2,399 to -67,781), far more than mothers' mean earnings fall. The event study measures mothers against the year before birth and against women of the same age and year who are not yet mothers, and those women gained.

Computed from `T_rows_calibrated_seed_20080101_100000.csv.gz` (122,832 woman-years). Not registered, not judged: a description.

## The untargeted rows, published seed

| # | Result | Paper | Pass band | Published seed | Six other seeds | | Counts as |
|---|---|---|---|---|---|---|---|
| 1 | Participation penalty, year 10 | 0.130, Figure 1C, p. 190 | 0.065 to 0.260 | 0.0658 | 0.063 to 0.077 | **pass, by two mothers of 3,360** | the named test |
| 2 | Hours penalty among those working, year 10 | 0.097, Figure 1B, p. 190 | 0.049 to 0.194 | 0.070 | 0.060 to 0.074 | pass | the named test |
| 3 | Wage-rate penalty among those working, year 10 | 0.091, Figure 1D, p. 190 | 0.046 to 0.182 | 0.081 | 0.074 to 0.091 | pass | the named test |
| 4 | The three margins sum to more than the total (our sentence) | 0.097 + 0.130 + 0.091 = 0.318 (our sum of Figure 1 panels B to D, p. 190) against 0.194; footnote 7, p. 189, says the three do not sum to the total | 1.3 to 2.0 | 1.12 | 1.09 to 1.15 | **miss** | a test |
| 5 | Flat from year 3 (mean over the seven planted populations) | "very stable from around event time three", p. 189 | within 0.05 | 0.002 | -0.009 to 0.021 | pass | a test |
| 6 | Mothers, birth year | "almost 30 percent", p. 189 | 0.20 to 0.40 | 0.494 | 0.486 to 0.498 | **miss** | a test, expected to miss |
| 7 | Fathers, birth year | "no visible change", p. 189 | within 0.05 of zero | 0.137 | 0.133 to 0.147 | **miss** | a test, expected to miss |
| 8 | Step per child at year 10 | "7-10 percentage points per child", p. 191 | 0.07 to 0.10 | 0.096 | 0.094 to 0.098 | pass | weak: nearly mechanical |
| 9 | Fathers, long run | "essentially unaffected", p. 189 | within 2 s.e. of zero | -0.005 (s.e. 0.016) | 0.004 to 0.022 | pass | placebo for code |
| 10 to 12 | Women without children; public sector; divergence after year 10 | pp. 195, 194, 190 | | | | not scored | |

**The named test (rows 1 to 3: all of the right sign, at least two in band): pass**, three of three in band.

Six passes, three misses. The three misses are the three that were expected to miss before the first run.

## What each result is worth

- **Row 1, pass by two mothers of 3,360.** 3,139 of the 3,720 mothers have wages; 3,360 would without their own load. With 3,141 it would still pass; with 3,142 it would miss. The value is about half the paper's. This is the seed `kappa` was calibrated on. A miss on seed 4 (0.0627); 0.0660 on seed 1. The named test does not hang on it: rows 2 and 3 are enough.
- **Row 2, pass.** In band on all seven pairs, 0.021 above the lower end. Noise floor (fathers, planted minus null, same outcome): -0.004 on the published seed, -0.007 to +0.004 over the seven. Mean over the pairs 0.068 (standard error 0.002). Not a verdict noise could turn.
- **Row 3, pass.** In band on all seven pairs, 0.035 above the lower end. Noise floor +0.004 on the published seed, -0.003 to +0.010 over the seven. Mean 0.082 (standard error 0.002).
- **Rows 2 and 3, limits.** The paper's hours are capped pension hours and the population's `LOENTIMER` is another measure; both rows are among those working and carry selection. Being in a band of half to double is a weak statement.
- **Row 4, miss, expected.** (0.0658 + 0.0703 + 0.0806) / 0.1933 = 1.12; from the paper's figures (0.097 + 0.130 + 0.091) / 0.194 = 1.64. Both 0.318 and 1.64 are our arithmetic on Figure 1 (p. 190); the paper prints neither (`REGISTRATION_NOTE_1.md`). The population's margins multiply nearly exactly; the paper's overlap. A miss on all seven seeds.
- **Row 5, pass.** Worth little: a step per child is flat once the last child is born.
- **Row 6, miss, expected.** 0.494 against "almost 30 percent". With the switch off the mothers' drop in the birth year is 0.447 on the published seed (0.439 to 0.452 on the others), so the row would miss without the plant too: most of the drop is the generator's leave. **The plant adds 0.047 to it** (0.046 to 0.047 on all seven pairs). It is not true that the drop is the leave alone.
- **Row 7, miss, expected.** Fathers lose 0.137 in the birth year in this population, the same number with the switch off. The plant does not touch men.
- **Row 8, pass, nearly mechanical.** 1 child 0.093 (759 mothers), 2 children 0.191 (2,107), 3 children 0.289 (782), 4 children 0.380 (72). It says the code does what it says.
- **Row 9, pass, a placebo.** On the other seeds the fathers' long-run coefficient is 0.004 to 0.022, positive on six of seven, at most 1.5 standard errors.

## The extra row, reported and not judged: the paper's own kind of sample

Parents with a first birth in 2013 to 2015 and an IND row in each of the sixteen years. Not judged: it was not registered before the first planted population existed.

| Seed | Event study, planted | Event study, null | Paired | Key's plain ratio, same mothers | Key's gaps through the regression | Mothers | Fathers |
|---|---|---|---|---|---|---|---|
| 20080101 | +0.514 | +0.429 | 0.085 | 0.187 | 0.104 | 1,246 | 1,283 |
| 1 | -0.107 | -0.249 | 0.141 | 0.194 | 0.158 | 1,303 | 1,349 |
| 3 | +0.198 | +0.071 | 0.127 | 0.186 | 0.121 | 1,300 | 1,366 |
| 4 | -0.115 | -0.245 | 0.130 | 0.183 | 0.170 | 1,291 | 1,338 |
| 5 | +0.242 | +0.101 | 0.141 | 0.192 | 0.128 | 1,257 | 1,344 |
| 6 | -0.084 | -0.267 | 0.183 | 0.199 | 0.200 | 1,274 | 1,348 |
| 7 | +0.115 | -0.003 | 0.118 | 0.187 | 0.136 | 1,221 | 1,305 |

**This sample does not work here.** The event study on it reads anything from -0.12 to +0.51 on a single population, with the switch on or off, while the key's plain ratio on the same mothers is a steady 0.18 to 0.20. With three birth years the regression cannot tell year from event time, as the registration expected. A user who copies the paper's balanced design onto these files will not find 0.194, and that is the design's doing on 18 years of data, not the plant's.

## Every pair: the earnings penalty at year 10

| Seed | Key (calibrated sample) | Event study, planted | s.e. | Event study, null | Paired | Key's plain ratio, event-study sample | T | Bootstrap s.e. |
|---|---|---|---|---|---|---|---|---|
| 20080101 (published) | 0.1933 | 0.1966 | 0.0222 | +0.0150 | 0.1816 | 0.1860 | +0.00210 | 0.00259 |
| 1 (development) | 0.1982 | 0.2075 | 0.0203 | +0.0301 | 0.1775 | 0.1884 | +0.00724 | 0.00278 |
| 3 (development) | 0.1961 | 0.2008 | 0.0209 | +0.0230 | 0.1778 | 0.1881 | +0.00314 | 0.00294 |
| 4 (judgment) | 0.1946 | 0.1929 | 0.0202 | +0.0176 | 0.1753 | 0.1878 | -0.00018 | 0.00273 |
| 5 (judgment) | 0.1978 | 0.1733 | 0.0209 | -0.0092 | 0.1825 | 0.1905 | +0.00049 | 0.00257 |
| 6 (judgment) | 0.2011 | 0.1888 | 0.0204 | +0.0053 | 0.1835 | 0.1895 | +0.00238 | 0.00286 |
| 7 (judgment) | 0.1958 | 0.2085 | 0.0206 | +0.0335 | 0.1750 | 0.1874 | +0.00165 | 0.00264 |

- T on seeds 20080101, 1 and 3 is at the calibrated `kappa` and is a description: they are development seeds. Seed 1 stands at +0.0072, 2.6 of its standard errors, inside the tolerance of 0.0121 that applies to judgment seeds only. T is above zero on six of the seven pairs: **mean +0.0024, standard error of the mean 0.0009, 2.6 standard errors from zero**. The planted data move the women's coefficient by about one per cent more than the key's gaps do. This excess is **not explained**, and it has the **opposite sign** to the same quantity at 10,000 people (-0.0049, "not explained", `runs/research/recovery/VERDICT.md`). On the four judgment seeds alone the mean is +0.0011 (standard error 0.0006).
- The tolerance of 0.0121 is 4.5 bootstrap standard errors of T (about 0.0027) and 6.6 to 6.8 percent of the planted gap as T sees it (a(gaps) over c(planted), 0.178 to 0.182 on the judgment seeds). **With the counterfactual held fixed and each seed's own T as the starting point, a plant that carried the gaps up to 6.7 percent too weakly, or up to 5.3 percent too strongly, would still have passed on all four judgment seeds** (6 percent too strongly would have failed on seeds 6 and 7). The formula adds the offset seen on the development seeds (0.0036) to three standard errors, so an offset of that size is tolerated by construction. It is a chosen rule of thumb, fixed before the judgment, not a derived bound.
- With the switch off the event study reads a penalty of +0.015 on the published seed and -0.009 to +0.034 on the others: mean +0.017, standard error 0.006, positive on six of seven. It is systematic in this generator, not chance, and it is the main reason a single event study differs from the key.

## Every pair: the untargeted rows

| Seed | 1 Participation | 2 Hours | Floor | 3 Rate | Floor | 4 Sum / total | 5 Flat | 6 Mothers, birth year | 7 Fathers, birth year | 8 Step | 9 Fathers, long run (s.e.) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 20080101 | 0.0658 | 0.0703 | -0.0038 | 0.0806 | +0.0036 | 1.121 | +0.0089 | 0.494 | 0.137 | 0.0957 | -0.0051 (0.0159) |
| 1 | 0.0660 | 0.0652 | +0.0017 | 0.0873 | -0.0028 | 1.103 | -0.0006 | 0.493 | 0.140 | 0.0965 | +0.0108 (0.0148) |
| 3 | 0.0702 | 0.0738 | -0.0063 | 0.0798 | +0.0086 | 1.141 | -0.0085 | 0.491 | 0.134 | 0.0971 | +0.0039 (0.0146) |
| 4 | 0.0627 | 0.0708 | -0.0048 | 0.0800 | +0.0088 | 1.098 | -0.0079 | 0.494 | 0.133 | 0.0938 | +0.0186 (0.0143) |
| 5 | 0.0761 | 0.0596 | +0.0040 | 0.0910 | -0.0018 | 1.147 | +0.0207 | 0.486 | 0.143 | 0.0960 | +0.0222 (0.0145) |
| 6 | 0.0768 | 0.0681 | -0.0009 | 0.0745 | +0.0035 | 1.091 | +0.0067 | 0.498 | 0.147 | 0.0983 | +0.0148 (0.0141) |
| 7 | 0.0720 | 0.0655 | -0.0065 | 0.0834 | +0.0101 | 1.128 | -0.0051 | 0.489 | 0.145 | 0.0967 | +0.0038 (0.0148) |

Only the published seed is scored. "Floor" is the fathers' coefficient for the same outcome, planted minus null.

## The acceptance checks on the published seed, at the calibrated `kappa`

| Check | |
|---|---|
| 1: switch off, 295 CSVs against `null_md5.json` | holds: 0 differ |
| 2: untouched registers byte-identical (144 files), wealth columns of IND (18 of 18) | holds |
| 3: same files, headers, PNR lists, stored types | holds |
| 4: sorted wages in 504 cells; 742,848 man-years | holds: 0 differ |
| 5: the key is exact (742,848 man-years and 258,585 years of women without a load) | holds: 0 differ |
| 5: the value, 0.1933 against 0.194 | holds (within 0.005) |
| 7: `planted.json` complete, no literal in `generate.py`, ids in the README | **does not hold**: `sandbox/README.md` does not name `kleven2019_child_penalty`, `kleven2019_women_only`, `kleven2019_per_child` |
| 8: both populations build to the end | holds |

Check 7 is the one thing in the way of a release that is not a decision: the README has to name the three entries.

## How this was made

- The judgment pairs (seeds 4 to 7) were measured when they were built and then deleted; their numbers were read after the verdict. The published seed and seeds 1 and 3 were built again at the calibrated `kappa` (six builds), measured and deleted. Seven pairs, fourteen builds, one at a time.
- `measure_planted.py` got an option `--extracts <folder>` so that the registered table is made from numbers taken off pairs already built, instead of building the four judgment pairs a second time. The functions that measure (`one()`, `balanced()`) are unchanged.
- The small extracts are in `runs/scratch_plant100k/extracts/` (outside the repository). Their sha256 are in `extracts_sha256.json`, made after the fact: it pins them from now on and proves nothing about before. `measure_planted.py` now reads an extract only if its hash is the pinned one and the record of its pair names the registered estimator and generator.
- **`kappa` was not found by the registered search.** The registration said: bisection in 0.0 to 0.4, stop within 0.0005 of the target. `AMENDMENT_1.md` changed that to the bracket 0.2 to 0.2525 and a stop within 0.002. It was written after the development builds had been seen (the key's value and T at `kappa` 0.2525) and committed before any calibration build. The value kept, 0.1933, is 0.0007 from the target: inside the registered acceptance of 0.005, but it would **not** have ended the registered search. Nothing was recalibrated after the judgment seeds were seen. T hardly depends on it: +0.0019 at 0.2525 and +0.0021 at 0.2329 on the published seed.
- **What proves the order.** Git proves the order of the commits: registration 11:09, tolerance 12:34, amendment 12:46, calibration 13:41, judgment 16:02, results 17:44. That no planted population of 100,000 was built before the registration, and that each judgment seed was built once, rests on the build logs and on file times in the scratch folder, which are outside git and could be changed. The logs are copied into `logs/` (one line of `dev_T.log` had a home folder in it, replaced by `<user>`; before the release the remaining local folders were replaced by `<scratch>`, and each log so edited says it in its first line). The tolerance formula was fixed after T had been seen at 20,000 people on the same three development seeds (-0.0069, +0.0046, +0.0030; `logs/codetest20k_log2.txt` has the first and third, `logs/codetest20k_dev_T.json` all three); `REGISTRATION.md`, section 10, says so.

## To be shown with the plant, by the registration

Tests 6 and 6b failed at 10,000 people and stay failed. This is a second registration, made after them and with their diagnosis in hand. The quantities of test 6b at this size are in `JUDGMENT.md` and in the table of every pair above (columns "Paired" and "Key's plain ratio"), as a description with no verdict.

**T is a narrower claim than the tests that failed, and easier to meet.** Tests 6 and 6b asked whether a paired estimate equals the key's value. T asks only whether the planted data carry the key's gaps through one regression with one denominator; it was designed after the failures so that what sank them cancels. The two comparisons belong side by side:

| | Seeds 4 to 7 (judgment) | All seven pairs |
|---|---|---|
| T (the registered test; tolerance 0.0121) | -0.0002 to +0.0024 | -0.0002 to +0.0072 |
| Paired minus the key's plain ratio (the quantity of 6b; described, no verdict) | -0.0126 to -0.0061 | -0.0126 to -0.0044 |

The old test 6b allowed 0.03 at 10,000 people. No verdict is drawn from that here: the registration forbids running 6b as a test at this size, and the old tests stay failed.

The same words now stand at the head of `UNTARGETED_RESULTS.md` and in `untargeted_results.json`, `results.json`, `judgment.json`, `calibration.json` and `planted_calibrated.json` (`earlier_tests`, or the start of `what`), so that a page built from any of them carries them.

**Words the README entry must carry when it names the plant** (it does not name it yet; that is the release step, and check 7 waits for it): wages are redistributed among women within cells of sex and age; the total of wages is unchanged; mothers at year 10 earn about 5 percent less than in the population without the plant, and women before a first birth about 10 percent more; 0.193 is the gap against what a mother would earn if she alone had no load.

## Corrections after review, 23 December 2026

A review by a second AI pass and by Codex (`runs/review/planted100k_review.md`, outside the repository) found the record overstated in places. Each point was reproduced from the stored extracts before anything was changed. **No registered, calibrated or judged number changed**: not the registration, the tolerance, `kappa`, T or any row's value or verdict. No script mistake that changes a reported number was found. Two numbers in the hand-written text were wrong and are under "Errata" below; the words changed are these.

| Where | It said | It says now | Why |
|---|---|---|---|
| Event study, first bullet | "part of that is luck ... a chance penalty of 0.015" | the null reading is +0.017 on average (standard error 0.006); the paired estimate lies 0.018 below the key; the two nearly cancel; 0.197 is not evidence of recovery | the null penalty is systematic (2.95 standard errors from zero over seven seeds) |
| New section on what the plant does | nothing | wages are reshuffled among women; table by event time; mothers -4.9 percent at year 10, not-yet-mothers +9.6 percent at year -1 | a reader would take "penalty 0.1933" as a 19 percent loss against the null population |
| Row 1 | "pass, by 0.0008" | "pass by two mothers of 3,360"; a miss on seed 4 | the unit that shows how thin |
| Row 4 | "0.318 against 0.194, footnote 7, p. 189" | 0.318 is our sum of Figure 1 panels B to D; the footnote gives no number | the paper prints neither 0.318 nor the ratio (`REGISTRATION_NOTE_1.md`) |
| Row 6 | "(0.259 at event time 0 on the published seed's null population): it is the generator's leave, not the plant" | null mothers' drop 0.447; the plant adds 0.047 | 0.259 is the null population's combined penalty (the men's coefficient minus the women's, over the women's counterfactual: (98,984 - 41,610) / 221,546), not the mothers' drop; unlike quantities were compared, and the claim that the plant adds nothing was wrong |
| T, every pair | "Small, and with a sign." | mean +0.0024, standard error 0.0009, unexplained, opposite in sign to 10,000 | said without its standard error |
| Tolerance | not put in context | 4.5 standard errors of T, 6.6 to 6.8 percent of the gap; a rule of thumb | "passed" needs what the test could have caught |
| Null penalty | "chance penalty" | systematic, mean +0.017 (0.006) | as above. `REGISTRATION.md` (sections 1 and 4) also says "chance penalty"; it is frozen and keeps its words. T does not depend on the word: the null coefficient is subtracted in kroner whether it is chance or not |
| How this was made | the search for `kappa` not mentioned | Amendment 1's search, written after the development builds were seen; would not have met the registered stop | "as registered" was not quite true for `kappa` |
| How this was made | order of builds not discussed | what git proves and what rests on logs; logs copied to `logs/` | limits of the proof |
| To be shown with the plant | T and 6b not side by side | table of both; T is the narrower, easier claim | fairness to the failed tests |

### Errata

| Where | Old | New | Reason |
|---|---|---|---|
| Row 6, the birth-year drop with the switch off, published seed (this file, and `rows` in `results.json`) | 0.259 | **0.447** | 0.259 is the combined penalty, women against men; the row is the mothers' own drop. With the like quantity the plant adds 0.047 (0.494 - 0.447), so "not from the plant" was wrong. The table printed by the script always had 0.494 and is not affected |
| What the test could have caught (this file, `JUDGMENT.md`, `results.json`, `judgment.json`; first version of these corrections, commit `636f899`) | "6 percent wrong would have passed" | **up to 6.7 percent too weak or 5.3 percent too strong** | the first version divided the tolerance by the gap and forgot that T does not start at zero: on seed 6 T is already +0.0024 |

The first round of corrections (`636f899`) left the old words of rows 1, 4 and 6 in `rows` of `results.json`, among them the wrong 0.259. They are corrected now, with the old words kept beside them (`before_the_correction`).

Scripts, changed for what they enforce from now on (no reported number depends on these changes; `UNTARGETED_RESULTS.md` was written again from the same extracts and differs only in its head and in the words of row 4):

- `measure_planted.py`: the head of the table and `untargeted_results.json` carry the failed tests; row 4's words come from `registration_note_1.json`; extracts are read only if pinned and if their pair's record names the registered estimator and generator; nothing is measured if the generator or the event study differs from the registration. Rows are judged only if the whole `planted.json` given equals `planted_calibrated.json`, and a population found in the scratch folder must have been built with that same file (before, `kappa` alone was compared).
- `check_planted.py`: a judgment needs the whole of `planted_calibrated.json`, not `kappa` alone, and the registered event study; the `planted.json` inside a built population must equal the one given; each attempt at a judgment seed is written to `judgment_attempts.json` before the build, and a second attempt is refused. The judgment of seeds 4 to 7 was run before these checks existed; `logs/judgment.log` shows each seed built once.
- `calibrate_planted.py`: the steps of a search are kept per size with the seed, target, sample, generator and `planted.json` they were built from, and are refused if those differ; builds no longer sit inside `assert`. An old steps file without that information is taken only by `--write-steps`, at the registered size, and only if it is the pinned file of the search that was run. The search at 100,000 that was run used the old shared file in its own folder; its five steps all carry 3,720 mothers and the target 0.194.

Not done: the README does not name the plant (the release step); nothing was rebuilt; the closed record at 10,000 people, which has row 4's wording too, is not edited.
