# Phase 1 report: how far is the sandbox from five papers' code?

21 December 2026. Measurement only: the generator, the data and the downloads are unchanged, and nothing is planted. A short summary of this report was added to the sandbox page afterwards, at Rentian's request.

## In short

- **Nothing here can run Stata, SAS or R**, so no paper's code was executed. (Later the same day three of the five were run in Stata on a local machine: see `DYNAMIC.md`.) Pass rate and liveness come from a parser that reads the code and checks what it finds against the sandbox files. Definitions are a language model's reading of the code, re-expressed in Python and run on the sandbox.
- **No script of the five papers would run to its end.** Every paper's build code stops early, most often on a file from before 2008 or on a variable under its older name. Between 28% and 67% of the statements that touch a register would run on their own.
- **Of 137 derived variables, 58 compute** (42%), and those that compute mostly behave: 56 are not degenerate, 2 break the code's own bounds, 1 is incoherent over time. A Reviewer found that many of the 58 compute only because the translation loads fewer columns than the paper's statement does.
- **About half the conditions never fire**: 139 of 289 are alive. The sandbox has no duplicates, no sentinel values and almost no missing values where the code expects them.
- **The four benchmark designs all run and all find nothing lasting**, which is right for a town with nothing planted: mothers' earnings dip for two years and nearly return, moving to a better-paying workplace pays nothing, job loss costs nothing, and nobody bunches at the top-tax threshold.
- **The largest single gap is the years before 2008.** All five papers ask for them; four go back to the 1980s.
- **My own fact parser was the weakest part.** A fresh Reviewer found 72 of 104 sampled facts correct. After a revision a second fresh Reviewer found 94 of 101 correct, but the parser still misses about one in five of the constraints, repairs and restrictions in the code (section 11).

Figures: `benchmarks/figures/`. Tables behind every number: the CSV and JSON files next to this report.

## 1. What can be run here

| | How the number is made | Verified or inferred |
|---|---|---|
| Pass rate, liveness | `facts.py` reads Stata and SAS code without running it; `harness.py` checks each fact against the sandbox files | The code side is static (read). The data side is run: every condition is evaluated on the sandbox. |
| Definitions, sample rows | One Extractor per paper (a language model) translated definitions to Python; `definitions.py` runs them on the sandbox | Run, but on a translation. A Reviewer checked 24 of 137 against the code. |
| Benchmarks | `benchmarks/designs.py`, written here, run on the published town and 20 seed towns | Run. |

Stata, SAS, R, Julia and Octave are not installed. Python 3.13 with pandas and numpy is.

## 2. Packages, split and the five papers

- **Packages:** 83 are on disk (two of the 85 linked zips are missing). By a scan of every code file, 34 contain build code from raw registers, 14 contain some, 35 none. Main language: Stata 66, SAS 6, R 4, Matlab 3, Julia 1, Python 1, none 2.
- **Split:** a paper is held out when the first 8 hex digits of the SHA-256 of its id, as a number, are divisible by 5. That gives 16 held-out papers, 4 of them with raw build code, and 30 training papers with raw build code. Held-out papers are fixed but not scored yet: the scoreboard covers the five training papers this phase asked for.
- **The five**, chosen for build code that leans on registers the sandbox has, and to cover both languages and the benchmark designs:

| Paper | Build code read | Registers | Why |
|---|---|---|---|
| andersen2020 | `1_Data.do` (Stata) | BEF, IND, UDDA, REAL | Nearly all on sandbox registers, years 2007 to 2018 |
| bertheau2023 | 43 files (Stata, SAS) | IDAN, IDAS, IDAP, IND, FIRM | Job loss; every person register is in the sandbox |
| humlum2025 | 72 files (SAS, Stata) | BEF, IDAP, IND, UDDA and five more | The largest build tree |
| jensen2025 | 10 files (Stata) | AKM, BEF, IDAN, IND, UDDA and five more | Mother and father links |
| kleven2019 | 7 files (SAS, Stata) | BEF, FAIN, IND, IDAP, RAS, UDDA | Child penalty; SAS |

## 3. Would the code run?

Static, from 10,036 statements in 134 files; 1,194 of them touch a register.

| Paper | Statements touching a register | Would run on their own | Share of all statements before the first failure in their script | First failing line (first script that fails, in file order) |
|---|---|---|---|---|
| andersen2020 | 199 | 67% | 7% | `1_Data.do:180`, file not found: IND 2007 |
| bertheau2023 | 108 | 32% | 79% | `00-00SastoStata_IDAS.sas:9`, file not found: IDAS 1980 to 2017 |
| humlum2025 | 531 | 51% | 53% | `023_workerctrls.sas:30`, variable not found: IND.QEFTLON |
| jensen2025 | 223 | 42% | 14% | `clean_1_parental_characteristics.do:11`, file not found: IND 1980 to 2008 |
| kleven2019 | 133 | 28% | 21% | `0a--DataGeneration-1---children.sas:27`, file not found: FAIN |

Errors by class, all five: file not found 291, variable not found 335, type mismatch 0, merge key not unique 0, no observations 0. The zeros are a limit of the parser, not good news (section 12). The 79% for bertheau2023 is high because most of its 43 scripts are analysis that never names a register.

## 4. Do the conditions fire?

Of 289 conditions the harness could evaluate, **139 are alive (48%)**: true for some sandbox rows, or years, and false for others. Another 103 could not be evaluated (a duplicate test on columns the parser could not follow, or a file the package made itself). Leaving out tests on the year, 54 of 93 are alive (58%).

| Dead because | Conditions | Papers | Examples |
|---|---|---|---|
| Year branch never reached | 92 | 4 | price index lines for 1980 to 2007; branches for the classifications before 2008 |
| Year branch always taken, so the other side never happens | 19 | 4 | `aar > 2007`; "from 2008" branches |
| Code value never present | 15 | 3 | CVRNR `"."` and `"    ."`; DISCO_KODE `"999999"`; industry 999999 and 990000; KOM 999; CIVST `"P"`; UDD 5130 and 5640; HF_VFRA 1 January 1970 |
| Key never duplicated | 13 | 3 | PNR in IND (4 tests), AKM (4), UDDA, BEF |
| Variable never missing | 8 | 3 | wages, CVRNR and LOENTIMER in IDAN; HFAUDD in UDDA; PNR and ALDER in BEF |
| Threshold never crossed | 3 | 2 | LOENTIMER above 3,500; job wages above 10 million; LOENMV below 0 |
| Subgroup empty because the town is small | 0 | 0 | none: every value that is absent from the published town is absent from all 20 seed towns |

"Threshold never crossed" and "always taken" are two classes I added to the brief's five, because a numeric cut-off is not a code value and a year test that every sandbox year passes is dead on its other side.

| Paper | Conditions | Alive | Not evaluable |
|---|---|---|---|
| andersen2020 | 67 | 62 | 33 |
| bertheau2023 | 103 | 34 | 18 |
| humlum2025 | 35 | 17 | 30 |
| jensen2025 | 40 | 10 | 8 |
| kleven2019 | 44 | 16 | 14 |

Each comparison is checked alone, not jointly with the others on its line.

## 5. Do the definitions make sense?

137 derived variables: andersen2020 27, bertheau2023 25, humlum2025 29, jensen2025 30, kleven2019 26. The Extractors left out about 295 more, listed in their files.

| Level | Pass | Fail | Cannot be judged |
|---|---|---|---|
| 1 Computes | 58 (42%) | 79 stop on something the sandbox lacks | 0 translation errors |
| 2 Not degenerate | 56 | 2 | |
| 3 Inside the code's own bounds | 30 | 2 | 26 have no bounds |
| 4 Coherent over time | 44 | 1 | 13 have one year or no year |
| 5 Near the published statistic | 4 | 4 | 50 have nothing comparable |

**Proposed tolerances.** Level 3: every value inside a hard bound (an assert or a floor), 95% inside a trimming band. Level 4: a stated rule holds for 99% of people or steps; otherwise a share moves at most 10 points a year, a mean or median at most 25%, a distribution at most 0.15 in total variation. Across papers: 90% equal for categories, correlation 0.9 for amounts. Level 5: a share within 10 points and within a factor of two, a level within 25%, both inside the paper's own sample. The table above was run with 10 points and 25% on all rows; the factor-of-two rule would also fail `finlit` (andersen2020), 0.026 against 0.060.

**Where definitions stop**, traced to the raw variable:

| What the sandbox lacks | Definitions stopped | Papers |
|---|---|---|
| BEF.PNRM, PNRF and EFALLE (mother, father and partner ids under older names) | 18 | andersen2020, humlum2025, kleven2019 |
| The project's own person file (`person1995` to `person2017`; its build code is not in the package) | 16 | humlum2025 |
| IDAP person variables (ALDERNOV, KON, PSTILL, ATPXX, wages, weeks unemployed) | 14 | bertheau2023, kleven2019, humlum2025 |
| Registers: RAS, FIRM, REAL, DREAM, KRAF, KRSI, and ASK (work injuries, not a Statistics Denmark register) | 11 | all five |
| Statistics Denmark's format tables (education levels and months, country groups, industry) | 10 | jensen2025, kleven2019, bertheau2023 |
| AKM.BESKST13, AKM.OMFANG, AKM.DISCO_ALLE_INDK_13 | 7 | jensen2025 |
| IND.ERHVERVSINDK_GL, IND.PERSONINDK | 3 | jensen2025, andersen2020 |

**Failures after computing:**

- `tenure` (bertheau2023) is counted from the first year of data, 2008 here and 1980 in the paper, so its mean climbs for years. Cause: no files before 2008.
- `fulltime` (bertheau2023): 0.54 against the paper's 0.81, but the paper's figure is for its matched sample.
- `known_parents` (kleven2019): the value 0 never occurs. Every child found has at least one parent on file.
- `yob` (jensen2025) and `event_time` (kleven2019) "break their bounds" only because the bound is a sample restriction and the function returns the variable before it (section 12).

**Level 5 inside the paper's sample.** The automatic comparison uses everyone the definition returns, which is the wrong population. Recomputed by hand for jensen2025 on people turning 30 in 2010 to 2017 (890 people), all six are close:

| Variable | Sandbox | Paper (Table 2) |
|---|---|---|
| Female | 0.494 | 0.492 |
| Married | 0.282 | 0.244 |
| Parent | 0.465 | 0.421 |
| Labour income, thousand kr. | 266.1 | 268.8 |
| Transfers, thousand kr. | 50.1 | 45.5 |
| Log hourly wage | 5.31 | 5.23 |

**Agreement across papers.** 92 concepts; 25 are defined by two or more papers; 11 could be compared, because both versions compute.

| Concept | Papers | Rows in common | Agreement |
|---|---|---|---|
| Mother link, father link | jensen2025, kleven2019 | 1,103 | 100% equal |
| Female | jensen2025, kleven2019 | 8,320 | 100% equal |
| Married | andersen2020, jensen2025 | 80,050 | 100% equal |
| Birth year | jensen2025, kleven2019 | 1,103 | 100% equal |
| Net wealth | andersen2020, humlum2025, kleven2019 | 43,753 to 82,722 | correlation 0.999 to 1.0 |
| Annual earnings | bertheau2023, jensen2025, kleven2019 | 29,211 to 33,343 | correlation 0.91 and 0.93 (different units and price years) |
| Student | humlum2025, kleven2019 | 42,447 | 95% equal |
| Has a child | jensen2025, kleven2019 | 8,320 | 80% equal |
| Number of children | jensen2025, kleven2019 | 8,320 | 73% equal |
| Age | andersen2020, kleven2019 | 46,737 | 0% equal: one year apart |

The last three are about the translations, not the town. kleven2019 can only see children born in the loop years it overlaps with. Its Extractor also read `bef<year>` as the population on 1 January, so the previous December's file, while andersen2020's read it as the same year's file. Which is right is a question for DST (section 13).

## 6. Rows surviving each paper's restrictions

| Paper | Result |
|---|---|
| kleven2019 | 60,123 person-years (2008 to 2013) → 46,939 aged 10 to 70 → 8,305 with a first child and both parents known → 8,231 in the window → **0** with all 16 event years. Needs earlier years, not scale. |
| andersen2020 | Stops at the first step: BEF.PNRM |
| bertheau2023 | Stops at IDAP.ALDERNOV; its Extractor reports that the job steps before it take 74,264 job rows to 53,335 person-years |
| humlum2025 | Stops at the first step: the work-injury register (ASK), which is not a Statistics Denmark register |
| jensen2025 | Stops at the first step: AKM.OMFANG |

bertheau2023 will need scale even when it runs: its Extractor, with stand-in age and sex, found one workplace with a mass layoff and 21 displaced workers under the paper's thresholds (workplaces above 49 workers). That is a rehearsal, not a result.

## 7. The ten largest gaps

Paper counts are out of the five. The last column is from the Phase 0 scan of the 30 training packages with raw build code.

| # | Gap | Papers blocked | Statements | Training packages |
|---|---|---|---|---|
| 1 | Files before the sandbox's first year (2007 for IND and UDDA; back to 1980 otherwise) | 5 | 41 loads, each of which stops its script | at least 20 of 26 that name a year |
| 2 | Variables that today's registers have and the sandbox does not: 24, led by UDDA.IGINSTNR (141 statements), BEF.FOEDREG_KODE (21), IND.REVAL (15), IDAP.KON (10), IDAP.ATPXX (8), IND.INDESTPI (8) | 5 | 258 | |
| 3 | Variable names that ended between 2001 and 2013: 16, led by AKM.BESKST, AKM.DISCO_ALLE_INDK_13, IDAP.PSTILL, IDAN.ANSDAGE, IND.ERHVERVSINDK_GL. The Extractors add BEF.PNRM, PNRF and EFALLE, which the parser's variable list does not know. | 5 | 77 | |
| 4 | Statistics Denmark's format tables | 4 | 10 definitions stop; 4 more use a substitute | |
| 5 | REAL (mortgages) | 1 | 60 | 1 |
| 6 | Courses and grades: VEUV, UDFK | 1 | 60 | UDFK 4 |
| 7 | RAS | 1 | 51 | 5 |
| 8 | Crime registers KRAF, KRSI, KRKO | 1 | 35 | KRSI 7, KRAF 5 |
| 9 | FAIN (population before 1986) | 2 | 16 | 7 |
| 10 | FIRM | 2 | 4 | |

Next: VNDS (12 statements), LPR (10), DREAM (4 training packages).

## 8. Mother, father and classmates

**Mother and father are there and hold together** (run on the published town):

- MOR_ID is filled for 95% of everyone ever in BEF and FAR_ID for 94%; 68% and 63% point at a person in the town (the rest are parents who died or were never in it).
- Of children under 18 in 2015, 99.6% have their mother in BEF that year and 94.5% their father; 98% live in the mother's family and 68% in the father's.
- Mothers are 15 to 48 at the birth (median 30), fathers 15 to 54 (median 32). Every mother is a woman and every father a man. A maternal grandmother is known for 7,444 people and is in the town for 3,890.
- Four of the five papers use the links, and jensen2025 and kleven2019 agree on them for every child.

Two problems. The generator's own check fails on 7 of 34 seeds with "implausible father" in the first BEF file, so the published seed passes partly by luck. And two papers ask for the links as PNRM and PNRF.

**Classmates are not there.** The sandbox has no school, class or institution identifier. Of the training packages, 10 name a school register or a school identifier in code (UDFK in 7, UDG in 2) and 9 use an institution number. None of the five papers builds classmates; humlum2025 comes nearest, grouping students by institution (IGINSTNR) and reading grades from UDFK. This is recorded as a gap, to be built when patches are allowed: an institution number in UDDA and a grades file with school and class for the cohorts of school age (about 120 children per birth year).

## 9. Four benchmark designs, baseline

All four run. Each uses every event in 2008 to 2025 and states its adapted thresholds on the figure. Twenty seed towns were used (the first twenty that pass the generator's checks).

**Child penalty** (`child_penalty_published.png`, `child_penalty_seeds.png`)

| Years since birth | −5 | −3 | −1 | 0 | 1 | 2 | 5 | 10 |
|---|---|---|---|---|---|---|---|---|
| Mothers observed | 529 | 610 | 720 | 770 | 775 | 801 | 827 | 862 |
| Fathers observed | 540 | 633 | 738 | 790 | 797 | 804 | 838 | 845 |
| Mothers' earnings, published town | −1% | +2% | 0 | −44% | −26% | −11% | −4% | −2% |
| Mothers' earnings, seed average | +1% | +1% | 0 | −45% | −27% | −12% | −6% | −4% |

Fathers lose about 15% in the birth year and nothing after. The gap between fathers and mothers in years 5 to 10 is −0.3% in the published town and +4.3% on average across seeds (from −9% to +17%; standard deviation 7.6 points). The paper reports 19.4% at year 10 (its Figure 1, as read by the Extractor). The generator gives mothers leave in the birth year and half of it the year after, fathers less than a third of it in the birth year, and nothing lasting; the 4% that remains on average is probably the leave for later children (inferred from the generator's code, not tested). For the design to find something it needs a lasting fall in mothers' hours, participation and wage rate after a first child.

**Firm movers** (`firm_movers_published.png`, `firm_movers_seeds.png`). 5,930 moves; moves in each cell, from the quarter of workplace pay left (rows) to the one joined (columns):

| From \ to | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| 1 (lowest) | 397 | 370 | 368 | 381 |
| 2 | 427 | 334 | 366 | 368 |
| 3 | 355 | 331 | 309 | 367 |
| 4 (highest) | 408 | 352 | 394 | 403 |

Moving from the lowest to the highest quarter raises wages by 4.4% (±1.5) and moving the other way by 4.7% (±1.3); the seed averages are 5.0% and 5.3%. Wage levels before the move are the same whatever quarter is left. The generator has no workplace pay premium and does not sort people across workplaces by pay: the median workplace has two of the town's workers, so its "pay level" is mostly its workers' own noise. The premium can be planted at this size; the two-way fixed-effects decomposition needs scale.

**Job loss** (`job_loss_published.png`, `job_loss_seeds.png`). 331 job losers and 4,027 others in the published town; 293 to 636 job losers across seeds.

| Years since the loss | −5 | −3 | −1 | 0 | 2 | 5 | 10 |
|---|---|---|---|---|---|---|---|
| Job losers observed | 297 | 331 | 331 | 329 | 322 | 266 | 112 |
| Earnings, published town | −5% | 0 | −4% | −4% | −7% | −15% | −18% |
| Earnings, seed average | −5% | 0 | 0% | −1% | −2% | −4% | −4% |

No drop at the loss in any town. The published town drifts down to −18% (standard error 5), which the seed average does not, so it is a feature of that one town: a user would see something the generator does not contain. Prescriptions do not move (5.9 a year before; seed average within 0.14 of zero throughout). The generator lacks a spell without work after a workplace shrinks, lower pay in the next job, and any response of prescriptions.

**Bunching** (`bunching_published.png`, `bunching_seeds.png`). 13,426 wage-earner years within DKK 50,000 of the threshold; per DKK 2,500 bin from 239 to 477 (all 40 counts are in `benchmarks/results/published.json`). Excess mass b = −0.82 (standard error 0.51) in the published town and −0.41 on average across seeds (from −1.25 to 0.51). Incomes are drawn smoothly and nobody responds to the threshold. Bins of DKK 1,000, as in the paper, would hold about 130 people each: fine bins need scale. Thresholds are the Ministry of Taxation's published series for 2008 to 2024 (`benchmarks/top_tax.csv`); 2025 is left out because that series stops at 2024.

## 10. Cost

- **One build:** 30 to 33 seconds and about 545 MB of memory, so four at a time here. Twenty seeds take under three minutes; the four designs take 4 seconds a town.
- **Seeds:** 27 of 34 pass the generator's own checks.
- **Repository:** sandbox builds are 245 MB of the 296 MB of file contents in the history (83%). Past builds, versions 0.1 to 0.5, are 179 MB (60%).
- **Accounting identities:** job wages in IDAN add up to LOENMV_13 in IND for all 141,803 person-years; earnings, personal income and net wealth each equal the sum of their parts in every row.
- **StatBank dashboard over 20 seeds:** what survives averaging is births 0.5 per 1,000 too low, deaths 0.7 too high, people aged 65 or more 0.6 points too many, disposable income 1% low. The published town's extra point of higher education does not survive (seed average −0.03).

## 11. What a language model resolved, and what was checked

| Resolved by | What | Checked |
|---|---|---|
| Deterministic parser | 2,190 facts: 1,918 references, 231 repairs, 36 restrictions, 5 constraints | Two Reviewer passes, below |
| Language model (five Extractors) | 137 definitions, their bounds and published numbers, the sample steps, the Python translations | One Reviewer pass on 24 definitions from four papers; bertheau2023 was not reviewed |
| Me, by hand | The four benchmark designs; the jensen2025 comparison in section 5 | Run; figures inspected |

**First Reviewer, parser version 1:** 72 of 104 facts correct (restrictions 19 of 20, constraints 6 of 10, repairs 14 of 25, references 33 of 49); 22 of 32 liveness rows correct. In ten windows of code it found 83 constraints, repairs and restrictions, of which the parser had 41 with the right role, 19 as plain references and 23 not at all, with SAS worst (humlum2025: 1 of 14).

**What I changed (version 2):** no guessing among registers; files the package made itself are marked and no longer count as raw; two-sided tests on the year are kept whole and assignments to the year are not read as tests; SAS lists, `where`, subsetting `if`, `nodupkey`, `first.` and Stata `bys ...: keep if _n==1` are read; `put()` is not a repair; blanks inside quotes are kept; file years are cut to the year branch they sit in.

**Second Reviewer, parser version 2** (fresh context, new sample): 94 of 101 facts correct, 4 wrong, 3 unclear (restrictions 27 of 30, constraints 5 of 6, repairs 22 of 24, references 40 of 41); 29 of 33 liveness rows correct. In the same ten windows it found 76 constraints, repairs and restrictions, of which the parser had 61 with the right role, 3 as plain references and 12 not at all. What it still found wrong: a 1:m merge read as a constraint on the register; rows on a temp file from another script labelled as raw; a rename carried from one year branch into the next; filters on the output of a SAS summary step read as repairs on the register; a numeric cut-off labelled as a code value; age filters on BEF missed when FAIN and BEF are read in one step.

**After the second review** I fixed those six and reran everything. These last fixes, and two additions made while the Reviewer was working (the form of a missing-value test, and tests for "not missing"), have not been reviewed: 7 of the 101 sampled rows already differed from the table it was drawn from. Every number in sections 3, 4 and 7 comes from this final table.

**Definitions Reviewer:** all 24 translations follow the code (same variables, codes, thresholds and order); all 24 pointers are right; all 9 published numbers are in the PDFs where stated. But of the 13 sampled definitions that compute, only 5 would compute if the paper's own statement were run: 4 load fewer columns than the paper's statement, which lists a variable the sandbox lacks; 2 skip the years before 2008 instead of stopping (one of them, `has_child`, changes values); 2 use the sandbox's own table of education levels in place of Statistics Denmark's.

### Verified and inferred

| Verified by running it here | Inferred, or read by a language model |
|---|---|
| Everything in sections 8, 9 and 10 | That a statement "would run" (section 3): read from the code, never executed |
| Each condition's count of rows on the sandbox (section 4) | Which register a variable belongs to, where the parser followed a rename or a saved file |
| Each definition's result on the sandbox, given its translation | That each translation is what the paper's code does (24 of 137 reviewed) |
| The jensen2025 figures in section 5 | The published numbers of the 113 definitions not reviewed |
| The split, the scan counts, the top-tax thresholds (fetched from the Ministry's pages) | kleven2019's reading of the file date; the 8% labour market contribution for years before 2026 |

## 12. Where the measurement may mislead

- **The pass rate is optimistic about what it sees and blind to much.** It finds no type mismatch, yet the Extractors list several by reading: FAMILIE_ID, PNR, HFAUDD, UDD, KOM, PSTILL and BESKST13 are text in the projects' files and numbers in the sandbox, or the reverse. The parser loses a variable once it is renamed and saved to a file.
- **"Computes" is too generous.** A translation that asks only for the columns it needs runs where the paper's statement would stop. From the reviewed sample, perhaps 4 in 10 of the 58 would survive the paper's own statement.
- **Level 5 compares the wrong population**, and level 3 treats a sample restriction as a bound. Both need a field in the definitions table saying which rows the number is about.
- **Liveness counts lines, not ideas.** 92 of the 150 dead conditions are tests on years the sandbox never reaches, and the second Reviewer traced 56 of them to two price index tables written as one line per year. Without year tests the picture is 54 of 93 alive.
- **Repairs on files the code has already changed are not evidence about the register.** The parser now marks package-made files, but a drop after a merge of package files still reads as a repair on the register, and at the second review 86 of 246 repairs named no register at all.
- **The parser still misses things.** Conditions written through macro variables, variables that several loaded registers share, and one side of a two-part condition are lost or read alone.
- **Five papers are few.** Paper counts of 1 or 2 in section 7 say little; the scan of 30 training packages is the better guide to what blocks most.
- **Stata abbreviations are not resolved** (`beskst` for `beskst13`).

## 13. Recommendations on the open decisions

**Targets for 1.0.** Do not set them on today's numbers. First trust the instrument: parser precision above 90% on a fresh sample, and "computes" redefined to load what the paper's statement loads. Then, as a first proposal on the five training papers: half of register statements run on their own; the first failure in each script lies beyond the load of the sandbox's own registers; 60% of definitions compute and 90% of those pass levels 2 to 4; liveness without year tests above 75%.

**Extra towns for download.** Yes, but after the seed check is fixed: 7 of 34 seeds fail today. The job-loss figure shows why users need them: one town can drift 18% by chance. Five to ten towns with non-colliding identifiers would cost about 33 MB each as release assets.

**2.0.** Not yet. Nothing in section 7 needs scale; the gaps are years, names and registers. The needs-scale list so far: the two-way fixed-effects decomposition, bins of DKK 1,000 at the tax threshold, bertheau2023's workplaces above 49 workers, and large workplaces generally.

**Years before 2008.** Yes, and first. All five papers need them, at least 20 of 26 training packages name a file before 2008, and with them come FAIN and the older variable names, which are gaps 3 and 9. Only **three** first-birth cohorts (2013, 2014 and 2015) fit a window of five years before and ten after inside 2008 to 2025: 120 mothers and 127 fathers in the published town, against 787 and 803 with any first birth in those years. kleven2019's balanced sample is empty for that reason. The earliest file each paper reads is 2007 (andersen2020), 1987 (humlum2025) and 1980 (the other three). Files from 1995 would give 16 cohorts with the full window; files from 1980 would give 31 and cover all five papers.

**Clean and quirky downloads.** Offer both, and make the quirky one the default for testing code. The evidence is section 4: 39 conditions are dead because the sandbox has no duplicate, no missing value, none of the odd code values and no extreme values, and every one of them is code a researcher has to write. Keep the clean build for teaching.

**Replication code licences.** Point to the code by default. By a keyword scan of licence files, 53 of the 83 packages carry none, so their code can only be pointed to; 26 carry one that names CC BY and a BSD licence, 2 MIT, 1 BSD, 1 other, and for those the code could be quoted with attribution once someone has read each licence in full. Of the five, only jensen2025 and kleven2019 have one. The translations stay out of the public repository until you decide.

**A concept library.** Worth publishing, as pointers and descriptions in our own words, which need no licence: 92 concepts, 25 of them defined by two or more papers. Wait until each definition has been reviewed; today 24 of 137 have.

**A names-and-types check at DST.** Yes; it would settle more than any other single step. The five papers already raise specific questions that only a real schema can answer: whether mother and father ids are PNRM and PNRF or MOR_ID and FAR_ID in files before 2017; whether `bef<year>` is the population at the start or the end of the year; which of PNR, FAMILIE_ID, HFAUDD, UDD and KOM are text; when IDAP switches from PSTILL to PSOC_STATUS_KODE (the code says 2014, the documentation 2008); and what the format tables are called. A script that prints only file names, variable names and storage types, with no values, is the version to ask Statistics Denmark about.

## How to run it again

```
python3 sandbox/loop/seeds.py <scratch folder> 1 2 3 ...     # seed towns, outside the repository
python3 -I sandbox/loop/facts.py <folder with the zips> <replication_links.csv>
python3 sandbox/loop/harness.py <scratch folder>             # pass rate, liveness, gaps
python3 sandbox/loop/definitions.py                          # needs sandbox/loop/local/ from the private repository
python3 sandbox/loop/benchmarks/run.py <scratch folder> && python3 sandbox/loop/benchmarks/figures.py
```

The packages, the Extractors' files and the Reviewers' verdicts are in the private repository, branch `claude/sandbox-loop`, folder `sandbox-loop/`.
