# The planted child penalty at 100,000 people: results after the judgment

Written on 23 December 2026 by an AI assistant working for the owner, after the judgment passed (`JUDGMENT.md`). For machines: `results.json`. The registered table as the script printed it: `UNTARGETED_RESULTS.md` and `untargeted_results.json`. Rows, bands and readings are those of `REGISTRATION.md`, section 9, fixed before any planted population of this size existed and carried over from the closed registration.

Nothing is released. `sandbox/planted.json` says `"on": false`, the version and the download files are unchanged.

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

- A user who runs the event study on the published-seed files reads 0.197. It is close to 0.194, and part of that is luck: the null population of this seed has a chance penalty of 0.015, which is added to it. Over the seven planted populations built the reading is 0.173 to 0.209 (mean 0.196, standard deviation 0.012).
- The standard error is computed here, not by `child_penalty()`: the square root of the sum of the squared standard errors of the women's and the men's coefficients (clustered by person), over the women's counterfactual. Women alone: 0.191 (0.011). Men alone: -0.005 (0.016).
- Planted minus null is 0.175 to 0.184 on the seven pairs, below the key's calibrated 0.193 to 0.201. They are different quantities (another sample, another denominator); T is the comparison that holds them equal, and it is within 0.0024 of zero on the judgment seeds.

## The untargeted rows, published seed

| # | Result | Paper | Pass band | Published seed | Six other seeds | | Counts as |
|---|---|---|---|---|---|---|---|
| 1 | Participation penalty, year 10 | 0.130, Figure 1C, p. 190 | 0.065 to 0.260 | 0.0658 | 0.063 to 0.077 | **pass, by 0.0008** | the named test |
| 2 | Hours penalty among those working, year 10 | 0.097, Figure 1B, p. 190 | 0.049 to 0.194 | 0.070 | 0.060 to 0.074 | pass | the named test |
| 3 | Wage-rate penalty among those working, year 10 | 0.091, Figure 1D, p. 190 | 0.046 to 0.182 | 0.081 | 0.074 to 0.091 | pass | the named test |
| 4 | The three margins sum to more than the total | 0.318 against 0.194, footnote 7, p. 189 | 1.3 to 2.0 | 1.12 | 1.09 to 1.15 | **miss** | a test |
| 5 | Flat from year 3 (mean over the seven planted populations) | "very stable from around event time three", p. 189 | within 0.05 | 0.002 | -0.009 to 0.021 | pass | a test |
| 6 | Mothers, birth year | "almost 30 percent", p. 189 | 0.20 to 0.40 | 0.494 | 0.486 to 0.498 | **miss** | a test, expected to miss |
| 7 | Fathers, birth year | "no visible change", p. 189 | within 0.05 of zero | 0.137 | 0.133 to 0.147 | **miss** | a test, expected to miss |
| 8 | Step per child at year 10 | "7-10 percentage points per child", p. 191 | 0.07 to 0.10 | 0.096 | 0.094 to 0.098 | pass | weak: nearly mechanical |
| 9 | Fathers, long run | "essentially unaffected", p. 189 | within 2 s.e. of zero | -0.005 (s.e. 0.016) | 0.004 to 0.022 | pass | placebo for code |
| 10 to 12 | Women without children; public sector; divergence after year 10 | pp. 195, 194, 190 | | | | not scored | |

**The named test (rows 1 to 3: all of the right sign, at least two in band): pass**, three of three in band.

Six passes, three misses. The three misses are the three that were expected to miss before the first run.

## What each result is worth

- **Row 1, pass, thin.** 3,139 of the 3,720 mothers have wages; 3,360 would without their own load. The value is 0.0008 above the lower end of the band and about half the paper's. On seed 4 it is 0.0627, below the band. The named test does not hang on it: rows 2 and 3 are enough.
- **Row 2, pass.** In band on all seven pairs, 0.021 above the lower end. Noise floor (fathers, planted minus null, same outcome): -0.004 on the published seed, -0.007 to +0.004 over the seven. Mean over the pairs 0.068 (standard error 0.002). Not a verdict noise could turn.
- **Row 3, pass.** In band on all seven pairs, 0.035 above the lower end. Noise floor +0.004 on the published seed, -0.003 to +0.010 over the seven. Mean 0.082 (standard error 0.002).
- **Rows 2 and 3, limits.** The paper's hours are capped pension hours and the population's `LOENTIMER` is another measure; both rows are among those working and carry selection. Being in a band of half to double is a weak statement.
- **Row 4, miss, expected.** (0.0658 + 0.0703 + 0.0806) / 0.1933 = 1.12; the paper's 0.318 / 0.194 = 1.64. The population's margins multiply nearly exactly; the paper's overlap. A miss on all seven seeds.
- **Row 5, pass.** Worth little: a step per child is flat once the last child is born.
- **Row 6, miss, expected.** 0.49 against "almost 30 percent". The drop in the birth year is there with the switch off too (0.259 at event time 0 on the published seed's null population): it is the generator's leave, not the plant.
- **Row 7, miss, expected.** Fathers lose 0.14 in the birth year in this population. The plant does not touch men.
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

- T on seeds 20080101, 1 and 3 is at the calibrated `kappa` and is a description: they are development seeds. Seed 1 stands at +0.0072, 2.6 of its standard errors, inside the tolerance of 0.0121 that applies to judgment seeds only. T is above zero on six of the seven pairs (mean +0.0024): the planted data move the women's coefficient by about one per cent more than the key's gaps do. Small, and with a sign.
- The null population's chance penalty is +0.015 on the published seed and -0.009 to +0.034 on the others, positive on six of seven (mean 0.017). It is the main reason a single event study differs from the key.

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
- The small extracts are in `runs/scratch_plant100k/extracts/` (outside the repository).

## To be shown with the plant, by the registration

Tests 6 and 6b failed at 10,000 people and stay failed. This is a second registration, made after them and with their diagnosis in hand. The quantities of test 6b at this size are in `JUDGMENT.md` and in the table of every pair above (columns "Paired" and "Key's plain ratio"), as a description with no verdict.
