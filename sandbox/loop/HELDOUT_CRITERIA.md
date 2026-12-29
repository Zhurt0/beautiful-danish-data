# Held-out papers: how they will be scored

Written 22 December 2026, before any calibration and before any planting code. `heldout_criteria.json` holds the same content per paper in a fixed shape. The held-out papers are those marked so in `split.csv`.

Marks. **(paper)**: read by me, with the PDF page of the copy named. **(computed)**: counted by me on `sandbox/out` with two scratch scripts that are not kept. **(rough)**: arithmetic, not a result. **(chosen)**: a band set here, with no source.

## What to know before reading

- **Count: 1 testable now, 1 testable in part, 14 not testable**, of 16.
- **The town counted is version 0.11.1, the null baseline** (commit `990f2fd`, pinned by `sandbox/null_md5.json`). The counts were first made on a working build and were made again on the committed baseline when this file was added to the repository: every count came out the same. They size the samples; the criteria do not depend on them.
- **Four papers have no PDF in the papers repository**: bjerrenielsen2024, he2025, serena2025, taubinsky2026. For three I read an earlier open version (named in each entry) and for one only the abstract. All four are not testable for reasons that do not depend on the number.
- **Most copies in the repository are working papers**, so the pages are those of the working paper, not of the journal. Each entry names the copy.
- **No test statistic was computed.** I counted people only, so that the criteria are fixed without knowing how the town scores.
- **Page numbers are PDF pages** of the copy named.

- **Added 25 December 2026, jensen2026aer:** from version 1.1 the files have a cause-of-death register, `DODSAASG`. Its `D_STATDATO` was known from this paper's code when the register was designed, so a match on it does not count as a blind success. The variable is in because the official documentation recommends it for counts over time. The entries below are as written on 22 December.
- **Added 26 December 2026, serena2025 and other held-out papers:** from version 1.2 the files have the patient register for 2008 to 2018 (`LPR_ADM`, `LPR_DIAG`, `LPR_BES`, `SYIN`, `SYHB`). What six held-out papers load from it was known when it was designed and decided nothing; `LPR_BES` is loaded by no open paper and is in because the documentation and the published number of visits call for it. A match on these files does not count as a blind success.
- **Added 27 December 2026, serena2025, simonsen2025, jensen2026aer, ahammer2026:** from version 1.2 the files have the health insurance register, `SSSY`, 2008 to 2025. That these held-out papers load it was known when it was designed and decided nothing; what they do with it was not listed. A match on it does not count as a blind success.
- **Added 27 December 2026, jensen2026aer and foged2023jpube:** from version 1.2 the files have the homes: `ADRESSE_ID` in `BEF`, `BEFADR`, `BEFBOP`, `FLYT` and `BOL200812`. That held-out papers load `BEFADR` and `BEFBOP` was known when they were designed and decided nothing. After the register was built, lines of these two that name `ADRESSE_ID` or these files were seen in a search over all packages; nothing was changed because of them. A match on these names does not count as a blind success.
- **Added 27 December 2026, jensen2026aer and bingley2019:** from version 1.2 the files have `FAIK`, `FTDB2012`, `DAGI` and `BUA2015`. That two held-out papers load some of these was known from a count when they were designed and decided nothing; no code of theirs was opened for them. A match on these names does not count as a blind success.
- **Added 27 December 2026, two held-out papers:** from version 1.2 the files have the grades of upper secondary school (`UDG`, `UDGK`) and courses for adults (`VEUV`). That one held-out paper loads `UDG` and one `VEUV` was known when they were designed, not which, and decided nothing. A match on them does not count as a blind success.
- **Added 27 December 2026, five held-out papers:** from version 1.2 the files have psychiatry (`PSYK_ADM`, `PSYK_DIAG`, `PSYK_PERS`) and the medical birth register (`MFR`, `MFR_NYFOEDTE`). That five held-out papers load `PSYK_ADM`, one of them `PSYK_DIAG`, one `PSYK_PERS` and one `MFR` was known when they were designed and decided nothing; open papers read `PSYK_ADM`, `PSYK_DIAG` and `MFR`, and `PSYK_PERS` is in because the published number of visits calls for it. A match on these files does not count as a blind success.
- **Added 28 December 2026, two held-out papers:** from version 1.2 the files have the pay statistics (`LON`, `LONN`), the key from person to firm (`FIDA`) and the months of work of `DREAM`, without its weeks. That two held-out papers load `LON` and `LONN`, one of them `FIDA` and the other `DREAM`, was known when they were designed and decided nothing; open papers read all four. A match on these files does not count as a blind success.

## Summary

| Paper | Core result | Class | Reason or sample |
|---|---|---|---|
| alstadsaeter2019 | 0.30 (top 0.01%); 0.03 (average) | not testable | missing data: leaked bank files, amnesties, audits |
| arendt2025 | -0.090 (s.e. 0.025) | not testable | years before 2008; no permit or language-test register; about 1 person at the town's scale (rough) |
| bagger2014 | about 0.5 (share of wage growth, high education) | not testable | years before 2008 (1985-2003); a structural estimate |
| bingley2019 | 0.189 (s.e. 0.0034; 95% interval 0.183 to 0.196) | testable in part | side table only; 158 brother pairs (computed) |
| bjerrenielsen2024 | no number read | not testable | missing registers: addresses, attendance zones, enrolment |
| bruze2024 | +46,800 DKK a year (26.0%) | not testable | missing register: court records of debt relief |
| cosar2015 | about -0.30 | not testable | not register data; 1995-1996 |
| foged2016 | +0.010 to +0.018 log points per percentage point | not testable | years before 2008 (1991-2008); dispersal policy absent |
| he2025 | 0.31 (slides of an earlier version, not the article) | not testable | sample too small: 72 managers seen in two firms (computed); no citable published number |
| heinesen2026 | about 2,200 USD a year (Denmark); correlation 0.65 | not testable | missing register: applications and cutoffs; half the result is Norwegian |
| jakobsen2020 | about +0.30 after 8 years | not testable | reform of 1989; tax abolished 1997 |
| jensen2026aer | -0.02 (sons), -0.03 (daughters) at year 5 | not testable | sample too small: 300 sons, 304 daughters, standard error near 3.8 points against an effect of 2 to 3; no cause of death |
| johannesen2026 | 0.206 against 0.116: difference 0.090 | testable now | 636 and 177 people (computed); every variable present for 2014-2018 |
| kleven2014aej | 0.05 (wage earners) | not testable | reforms of 1987 to 2004; data 1980-2005 |
| serena2025 | -0.027 percentage points (-20%) (2021 working paper, not the article) | not testable | missing registers: health insurance, hospital, psychiatric |
| taubinsky2026 | -0.655 (s.e. 0.139) (December 2024 draft, not the article) | not testable | missing data: the survey of expectations |

## The two criteria that are fixed

### bingley2019

Sample: men with both FAR_ID and MOR_ID; the first two sons of the same father and mother; pair dropped if born less than 1 year or more than 15 years apart; each brother has at least 5 consecutive years of LOENMV_13 > 0 at ages 25 to 51 within 2008-2025. Outcome: log LOENMV_13, the top and bottom 0.5% of each year dropped, residual from a pooled regression on year dummies and a quadratic in age, then the person's mean residual. Estimator: brother correlation = family variance / (family + individual variance) from a mixed model with a family random effect, REML. Pass: positive and between 0.095 and 0.378 (half to double the paper's 0.189; chosen). The paper's own interval (0.183 to 0.196) is reported beside it but is not the criterion: the town's standard error is about 0.077 (rough: (1 - 0.19^2) / sqrt(158)), eleven times the interval's half-width. The elasticity 0.076 is reported, not scored.

### johannesen2026

Follow the package's sample code (SubPackageA). Years y = 2014 to 2018. Age = y - birth year - 1; born before 1960; age 60 or more. Single: E_FAELLE_ID empty in BEF of year y and of year y-1. Income = PERINDKIALT_13 - OFF_OVERFORSEL_13 in IND of year y; low income: below 66,494 (2014), 67,464 (2015), 68,360 (2016), 69,852 (2017), 71,420 (2018) DKK. Liquid wealth = BANKAKT + KURSAKT + OBLAKT + PANTAKT in IND of year y-1 (the code carries wealth forward one year). Threshold T = 80,343 (2014), 81,515 (2015), 82,600 (2016), 84,300 (2017), 86,000 (2018) DKK, all from the package's public file NominalValuesExport.csv. Statistic: share of person-years with 0.5 T <= liquid wealth < T among age 65+ minus the same share among age 60-64, both low income. Estimator: difference of two proportions, standard error clustered by person. Pass: positive and between 0.045 and 0.180 (half to double the paper's 0.090; chosen, the paper gives no interval). Reported beside it, not scored: the two shares themselves and the comparison with singles 65+ whose income is 150 to 200% of the limit (149 people).

Both bands are half to double the paper's value, the rule the plan uses for its own untargeted tests (section 5). What each test can tell apart, at the counted samples (rough, normal approximation):

- johannesen2026: a town with no excess lands in the band by chance about 6 times in 100; a town with the paper's excess lands in it about 94 times in 100. This assumes the two age groups would otherwise have the same share, which the paper shows for Denmark (11.6% and 11.2% in the two control groups) and nobody has shown for the town.
- bingley2019: a town with no brother correlation lands in the band about 11 times in 100; a town with the paper's correlation about 89 times in 100.

## Per paper

### alstadsaeter2019: not testable

Alstadsæter, Johannesen and Zucman (2019), Tax Evasion and Inequality.

- **Result (paper):** Share of personal taxes evaded: about 3% on average in Scandinavia, close to 30% in the top 0.01% of the wealth distribution (about 25% of it through offshore accounts).
- **Source:** CEBI working paper 03/17 in the papers repository, PDF p. 2 (abstract), pp. 4-5. Not the typeset article.
- **Design:** Descriptive: leaked customer files of HSBC Switzerland and Mossack Fonseca, tax-amnesty participants and stratified random audits, each matched to population wealth records of Norway, Sweden and Denmark; evasion rates by wealth group.
- **Needs:** Leaked bank files, amnesty records, random audit files, wealth-tax records. None is a research register.
- **In Datamark, 2008-2025:** None of the four sources exists. IND has wealth columns only.
- **Sample in the town:** 1 person in the top 0.01% (computed).
- **Why this class:** Missing data (leaks, amnesties, audits). Sample too small as well: the top 0.01% of the town is one person (computed: 10,013 residents in 2015 x 0.0001 = 1.0).
- **Pass criterion:** none; not scored.

### arendt2025: not testable

Arendt, Dustmann and Ku (2025), Permanent Residency and Refugee Immigrants' Skill Investment.

- **Result (paper):** The 2007 tightening of permanent-residency rules lowered refugees' annual employment by 0.090 full-time equivalents (s.e. 0.025), about 30% of the mean of 0.31.
- **Source:** Accepted manuscript in the papers repository, Table 2 column 1 (PDF p. 41), text PDF p. 15.
- **Design:** Difference in differences: refugees given temporary residency in January-October 2004 (treated) against January-October 2003 (control), before and after year 3 since residency; individual fixed effects.
- **Needs:** Residence permits with basis and date (OPHG), Danish-language test results, employment in full-time equivalents from 2003 to about 2011.
- **In Datamark, 2008-2025:** No permit register, no language tests; BEF has no basis of residence. The cohorts arrive in 2003-2004, before the town starts.
- **Sample in the town:** about 1 (rough, scaled from the paper's 767).
- **Why this class:** Years before 2008 (arrivals 2003-2004, reform 2007), two missing registers, and sample too small: the paper has 767 people in all of Denmark (PDF p. 40), which is between one and two people at the town's scale (rough: 767 x 10,000 / 5.5 million).
- **Pass criterion:** none; not scored.

### bagger2014: not testable

Bagger, Fontaine, Postel-Vinay and Robin (2014), Tenure, Experience, Human Capital, and Wages.

- **Result (paper):** Model-based decomposition of wage growth: among highly educated workers human capital accounts for about half of accumulated wage growth at all experience levels; the rest is job search.
- **Source:** cemmap working paper CWP12/14 in the papers repository, PDF p. 7; data PDF pp. 15-16. Not the typeset article.
- **Design:** Structural equilibrium search model estimated by indirect inference on matched employer-employee data, 1985-2003, by education group.
- **Needs:** IDA spells 1985-2003 (worker, firm, hourly wage, experience from 1964 on), firm accounts 1999-2003.
- **In Datamark, 2008-2025:** IDAN, IDAS, FIRM and IND exist from 2008, but the result is a parameter of a model, not a statistic of the data.
- **Sample in the town:** not counted: no test defined.
- **Why this class:** Years before 2008 (1985-2003), and the result is a structural estimate: a number from re-estimating a search model on 18 years of a made-up town tests the town's job-mobility rules against the model, not against the paper. No honest pass criterion exists.
- **Pass criterion:** none; not scored.

### bingley2019: testable in part

Bingley and Cappellari (2019), Correlation of Brothers' Earnings and Intergenerational Transmission.

- **Result (paper):** Headline (model): father's earnings account for most of the brother correlation once life-cycle effects are modelled. The one number a town can check is the paper's own benchmark with the earlier literature's method: brother correlation of permanent earnings 0.189 (s.e. 0.0034), with an intergenerational elasticity of 0.076 (s.e. 0.0015).
- **Source:** 2013 working paper (DISCE no. 6) in the papers repository, Table 7 first panel (PDF p. 45), text PDF p. 28; sample PDF pp. 19-21. Not the typeset article.
- **Design:** Minimum-distance model of earnings dynamics on father / first son / second son triplets, earnings 1980-2011, by birth cohort. Table 7 instead applies a mixed model (REML) to person averages of residual log earnings.
- **Needs:** BEF parent links, IND wages 1980-2011 for fathers born 1935-1964 and sons born 1959-1982.
- **In Datamark, 2008-2025:** BEF.FAR_ID and MOR_ID and IND.LOENMV_13 exist, 2008-2025 only. 18 years cannot carry the life-cycle model (the paper has 12.8 million earnings observations over 32 years, PDF p. 21), so the headline is out of reach.
- **Sample in the town:** 158 brother pairs (computed; 749 pairs before the earnings rule).
- **Why this class:** Only the Table 7 benchmark, not the paper's contribution. Sample small: 158 pairs.
- **Pass criterion:** see above.

### bjerrenielsen2024: not testable

Bjerre-Nielsen and Gandil (2024), Attendance Boundary Policies and the Limits to Combating School Segregation.

- **Result (paper):** Households defy reassignment to schools with lower socioeconomic status, the more so the more resourceful they are. No number read: the repository has no PDF of this paper, and the abstract (the only text I could read) contains none.
- **Source:** Abstract as listed on IDEAS/RePEc for AEJ: Economic Policy 16(1): 190-227; README of openicpsr-189723-V1.zip. The article itself was not read.
- **Design:** Difference in differences and boundary discontinuity around changes of school attendance boundaries; then a policy simulation.
- **Needs:** Each child's address mapped to a school attendance zone by year (a file the authors built, held on their own project), school enrolment by institution, a fine spatial grid.
- **In Datamark, 2008-2025:** No addresses, no attendance zones, no enrolment-by-school register. UDFK has grades only.
- **Sample in the town:** not counted: no test defined.
- **Why this class:** Missing registers (addresses, attendance zones, enrolment). Also no citable number.
- **Pass criterion:** none; not scored.

### bruze2024: not testable

Bruze, Hilsløv and Maibom (2024), The Long-Run Effects of Individual Debt Relief.

- **Result (paper):** Being granted debt relief raises annual earned income by 46,800 DKK, 26.0% of the mean of denied applicants over 16 years of follow-up (instrumental variables).
- **Source:** IZA DP 17047 in the papers repository, section 4.4 on Table 2 (PDF p. 27). Not the typeset article; the standard error was not read.
- **Design:** Instrumental variables: applicants are assigned quasi-randomly to court trustees with different admission rates; event studies of granted against denied applicants.
- **Needs:** Court records of all debt-relief applications 1984 onwards (49,306 people, PDF p. 13) with trustee and ruling; IND income and wealth.
- **In Datamark, 2008-2025:** No court or debt-relief records. REAL holds mortgage loans, which is something else.
- **Sample in the town:** about 10 applicants a year (rough, from the paper's rate; no such file in the town).
- **Why this class:** Missing register (court records). By the paper's own rate (1 adult in 750 applies each year, PDF p. 52) the town would have about 10 applicants a year (rough), too few for a trustee instrument in any case.
- **Pass criterion:** none; not scored.

### cosar2015: not testable

Coşar, Grieco and Tintelnot (2015), Borders, Geography, and Oligopoly: Evidence from the Wind Turbine Industry.

- **Result (paper):** The market share of Danish turbine producers falls by about 30 percent at the Danish-German border.
- **Source:** Koç University-TÜSİAD working paper 1228 (2012) in the papers repository, PDF p. 5. Not the typeset article.
- **Design:** Structural oligopoly model with border and distance costs, estimated on every wind turbine installed in Denmark and Germany in 1995-1996.
- **Needs:** A project-level file of turbine installations and producer locations. Not register data on people or firms.
- **In Datamark, 2008-2025:** Nothing of the kind.
- **Sample in the town:** none.
- **Why this class:** Missing data (turbine installations in two countries) and years before 2008 (1995-1996).
- **Pass criterion:** none; not scored.

### foged2016: not testable

Foged and Peri (2016), Immigrants' Effect on Native Workers: New Analysis on Longitudinal Data.

- **Result (paper):** A one percentage point rise in the employment share of refugee-country immigrants raises the wages of low-skilled natives by 1 to 1.8 percent.
- **Source:** IZA DP 8961 in the papers repository, PDF p. 25 (on Tables 6 and 7). Not the typeset article.
- **Design:** Instrument from the refugee dispersal policy of 1986-1998 across 97 municipalities; cohorts of low-skilled natives followed 1991-2008 from their 1994 municipality.
- **Needs:** IDA 1991-2008 with occupation and hourly wage, country of origin, municipality of residence in 1994, task content of occupations.
- **In Datamark, 2008-2025:** IDAN, BEF.OPR_LAND and KOM exist from 2008. The dispersal policy and its years do not.
- **Sample in the town:** about 100 residents per municipality code (rough: 10,013 / 99).
- **Why this class:** Years before 2008 (1991-2008) and a policy (dispersal, 1986-1998) the town does not have. Municipality-level variation with 10,000 people over 99 municipality codes is about 100 people a cell.
- **Pass criterion:** none; not scored.

### he2025: not testable

He and le Maire (2025), Managing Inequality: Manager-Specific Wage Premiums and Selection in the Managerial Labor Market.

- **Result (paper):** Manager fixed effects explain 31% of the between-firm variance of wages. Read from 2019 conference slides of an earlier version with another title ('Mergers and Managers'); the repository has no PDF and I found no open copy of the article, so this is not the published number.
- **Source:** Slides dated 21 June 2019, slide 5 of 23; data 1995-2011, about 100,000 managers, more than 3,000 acquisitions (slides 2-4). readme.pdf and table1.do in dataverse-15.zip.
- **Design:** Two-step fixed effects: worker and establishment-year effects, then manager and establishment effects identified by managers who move; event studies around manager changes and acquisitions.
- **Needs:** IDA persons and jobs, IDAS workplaces, FIRE/FIGT firm accounts, occupation codes to find the top manager; identification of acquisitions.
- **In Datamark, 2008-2025:** IDAN, IDAS, FIRM (to 2022) and DISCO codes exist for 2008 on. The names in the package (lonind, timelon, hffsp, lonsystem) are those of the old IDA files, not the ones the town carries.
- **Sample in the town:** 184 firms, 165 top managers, 72 of them in two or more firms (computed).
- **Why this class:** Sample too small, and no citable published number. The town has 184 firms with six or more main jobs in some year and 165 people who are ever the best-paid manager of one; 72 of them hold that place in two or more firms (computed). A variance share of fixed effects from 72 movers is dominated by estimation error, and acquisitions at the paper's rate would number about 5 (rough: 3,000 x 10,000 / 5.8 million).
- **Pass criterion:** none; not scored.

### heinesen2026: not testable

Heinesen, Hvid, Kirkebøen, Leuven and Mogstad (2026), Instrumental Variables with Unordered Treatments.

- **Result (paper):** The average annual earnings payoff to completing a field of study instead of the next-best field is about 2,200 USD in Denmark (about 22,000 USD in Norway); the two countries' payoffs correlate at 0.65.
- **Source:** arXiv version 3 (October 2022) in the papers repository, PDF p. 4 and p. 29; data PDF pp. 21-23. Not the typeset article.
- **Design:** Fuzzy regression discontinuity at admission cutoffs, one instrument per field, conditioning on the applicant's next-best field from the ranked application.
- **Needs:** The admission system's application files (ranked choices, scores, cutoffs) from 1994, cohorts born 1975-1981; UDDA completed field; IND earnings eight years later; the Norwegian data.
- **In Datamark, 2008-2025:** UDDA and IND exist. There is no application register, so no rankings, no cutoffs and no next-best field.
- **Sample in the town:** not counted: no test defined.
- **Why this class:** Missing register (applications and cutoffs), years before 2008 (applications from 1994), and half of the result is Norwegian.
- **Pass criterion:** none; not scored.

### jakobsen2020: not testable

Jakobsen, Jakobsen, Kleven and Zucman (2020), Wealth Taxation and Wealth Accumulation.

- **Result (paper):** The 1989 cut of the wealth tax raised taxable wealth by about 30% after 8 years for the very wealthy (those bound by the tax ceiling against those not).
- **Source:** CEBI working paper 04/18 in the papers repository, PDF pp. 4-5. Not the typeset article.
- **Design:** Difference in differences inside the top 1% around the 1989 reform (ceiling-bound against unbound; couples against singles between the 98th and 99th percentile), then a calibrated life-cycle model.
- **Needs:** Wealth-tax records 1980-1996 for the top 1 to 2% of households.
- **In Datamark, 2008-2025:** IND wealth columns exist from 2008. The wealth tax was abolished in 1997.
- **Sample in the town:** about 100 people in the top 1% (rough).
- **Why this class:** Years before 2008 and a reform (1989) and a tax that no longer exist in the town's years. The top 1% of the town is about 100 people.
- **Pass criterion:** none; not scored.

### jensen2026aer: not testable

Jensen and Zhang (2026), Effects of Parental Death on Labor Market Outcomes.

- **Result (paper):** Five years after a sudden first parental death earnings are 2% lower for sons and 3% lower for daughters than for matched controls; averaged over the five years after, 1.5% and 2%.
- **Source:** Accepted manuscript (29 December 2025) in the papers repository, PDF p. 1 and p. 15 (Figure 1); sample PDF pp. 10-11, design PDF pp. 12-14. Confidence intervals are drawn in the figure, not printed.
- **Design:** Matched-control difference in differences and event study, five years either side of the first parental death; deaths 1985-2014 from sudden causes; children aged 25 to 50 with two known parents; 206,286 treated (Table 1).
- **Needs:** BEF parent links, cause of death (DODSAARS/DODSAARG), IND earnings, hours from ATP, GP and psychologist contacts (SSSY), LMDB.
- **In Datamark, 2008-2025:** BEF links, DOD, IND and LMDB exist for 2008-2025. DOD has the date only: no cause of death, so a sudden death cannot be told from an expected one. No SSSY.
- **Sample in the town:** 300 sons and 304 daughters, first parental death of any cause 2013-2020 (computed); 631 and 653 for deaths 2009-2024 without the full window.
- **Why this class:** Sample too small, and the defining restriction (sudden death) cannot be made. With deaths of any cause in 2013-2020 the town has 300 sons and 304 daughters (computed); the standard deviation of the change in mean earnings between the five years before and after a date is 0.47 of mean earnings in the town (computed on all residents aged 25 to 50), so a difference in differences has a standard error near 3.8 percentage points per sex (rough: 0.466 x sqrt(2/300)) against an effect of 1.5 to 3. A pass or a miss would be noise. At the paper's share of sudden deaths (28%, Table 1) about 85 per sex would remain (rough).
- **Pass criterion:** none; not scored.

### johannesen2026: testable now

Johannesen, Sæverud and Saez (2026), Taxing the Wealth of the Poor.

- **Result (paper):** Among singles aged 65 or more with low income, 20.6% hold liquid wealth between 50% and 100% of the asset-test threshold of the old-age check, against 11.6% of low-income singles aged 60 to 64 (too young for the check) and 11.2% of singles 65+ with higher income. Excess: 9.0 percentage points.
- **Source:** Accepted manuscript (11 April 2025) in the papers repository, Table 1 panel B1 (PDF p. 18), text PDF p. 9; sample and variables PDF pp. 6-7. No standard error is given.
- **Design:** Comparison of wealth densities below a notch: eligible by age and income against two ineligible groups, 2014-2018 pooled; then cohorts followed from 60-64 to 70-74, the reforms of 2003 and 2010, and monthly bank data.
- **Needs:** BEF (E_FAELLE_ID, date of birth), IND (PERINDKIALT_13, OFF_OVERFORSEL_13, BANKAKT, KURSAKT, OBLAKT, PANTAKT), the yearly thresholds (public, in the package). For the other results: payments of the check (ILME), reported liquid wealth (SOCP LIKVID100), Danske Bank data, years 2000-2020.
- **In Datamark, 2008-2025:** Every variable of the headline comparison exists under the same name for 2014-2018. ILME, SOCP and the bank data do not, so receipt of the check, reported wealth and the monthly results are out. The cohort result (liquid wealth 20% lower at the threshold, PDF p. 3) could be built for cohorts born 1949-1953 but is not scored: one cohort group of a few hundred.
- **Sample in the town:** 636 people (2,305 person-years) aged 65+ and 177 people (414 person-years) aged 60-64, low income (computed). Standard error of the difference about 0.029 at the paper's shares (rough, people taken as independent).
- **Why this class:** The headline cross-section only. I found no asset test in the generator (grep of generate.py, more_registers.py, pensions_register.py for the check or its threshold: no hit), so a miss is the expected and honest outcome today.
- **Pass criterion:** see above.

### kleven2014aej: not testable

Kleven and Schultz (2014), Estimating Taxable Income Responses Using Danish Tax Reforms.

- **Result (paper):** Elasticity of labor income with respect to the net-of-tax rate: around 0.05 for wage earners and 0.10 for the self-employed.
- **Source:** LSE working paper PEP 13 (2011) in the papers repository, PDF p. 2 (abstract) and p. 7. Not the typeset article; standard errors not read.
- **Design:** Panel regressions of income changes on changes in marginal net-of-tax rates created by the reforms of 1987, 1994, 1999 and 2004, full population 1980-2005, with instruments from pre-reform income.
- **Needs:** Tax-return data 1980-2005 with each income form and enough detail to simulate marginal tax rates under each year's law.
- **In Datamark, 2008-2025:** IND income and tax totals exist from 2008. No tax-return detail, and none of the paper's reforms falls in 2008-2025.
- **Sample in the town:** not counted: no test defined.
- **Why this class:** Years before 2008 and reforms outside the town's years.
- **Pass criterion:** none; not scored.

### serena2025: not testable

Serena (2025), The Causal Effect of Scaling up Access to Psychotherapy.

- **Result (paper):** Sixty percent public coverage of psychotherapy for people aged 18 to 37 with depression or anxiety (2008 reform) lowered suicide attempts by 0.027 percentage points, a twenty percent reduction; no effect on employment or disability pension. Read from the 2021 working paper, an earlier version with another title; the repository has no PDF.
- **Source:** CEBI working paper 05/21 'Revisiting Offsets of Psychotherapy Coverage' (fetched from econ.ku.dk, not in the repository), PDF p. 5 and p. 24; ReadmeFile.pdf of dataverse-18.zip for the registers.
- **Design:** Regression discontinuity at the upper age limit (38th birthday) and difference in differences of ages 18-37 against 38-50 around 2008; data 1995-2019.
- **Needs:** Health insurance register (SSSY/SYSI), patient register (LPR), psychiatric register, cause of death, LMDB, DREAM, sickness benefits (SGDP), wage register (LON), BEF, UDDA, IND, IDAP.
- **In Datamark, 2008-2025:** BEF, UDDA, IND, IDAP and LMDB exist. No SSSY, LPR, psychiatric register, DREAM, SGDP or cause of death, so neither the treatment (psychologist contacts) nor the main outcomes can be seen.
- **Sample in the town:** not counted: no test defined.
- **Why this class:** Missing registers for treatment and outcomes; the design needs years before 2008 as its 'before'; the paper's baseline rate of suicide attempts (0.135% a year, implied by -0.027 points being 20%) is a handful of events a year in a town of 10,000 (rough).
- **Pass criterion:** none; not scored.

### taubinsky2026: not testable

Taubinsky, Butera, Saccarola and Lian (2026), Beliefs About the Economy Are Excessively Sensitive to Household-Level Shocks.

- **Result (paper):** A regression of the 12-month inflation forecast (percentage points) on the recent change in log household income gives -0.655 (s.e. 0.139), against 0.008 (s.e. 0.022) for realised inflation; 35,050 survey responses, 2012-2019. Read from the December 2024 draft; the repository has no PDF.
- **Source:** Draft of 15 December 2024 (fetched from the AEA 2025 conference site, not in the repository), Table 1 columns 1 and 3 (PDF p. 33); README.md of code-replication-packet.zip.
- **Design:** Tests of rational expectations: survey forecasts and realised inflation regressed on household income changes from the registers; Statistics Denmark's Consumer Expectations Survey linked to registers; emergency-room visits as shocks.
- **Needs:** The Consumer Expectations Survey with person identifiers, IND and wealth registers, hospital contacts, two further surveys.
- **In Datamark, 2008-2025:** IND exists. No survey of beliefs and no hospital register: the dependent variable does not exist.
- **Sample in the town:** none.
- **Why this class:** Missing data (the survey).
- **Pass criterion:** none; not scored.

## Count per class

| Class | Papers | Which |
|---|---|---|
| testable now | 1 | johannesen2026 |
| testable in part | 1 | bingley2019 |
| not testable | 14 | alstadsaeter2019, arendt2025, bagger2014, bjerrenielsen2024, bruze2024, cosar2015, foged2016, he2025, heinesen2026, jakobsen2020, jensen2026aer, kleven2014aej, serena2025, taubinsky2026 |

Reasons among the 14 not testable (a paper can have several): years or reforms before 2008 in 8 (arendt2025, bagger2014, cosar2015, foged2016, heinesen2026, jakobsen2020, kleven2014aej, serena2025); a missing register or data source in 9 (alstadsaeter2019, arendt2025, bjerrenielsen2024, bruze2024, cosar2015, heinesen2026, jensen2026aer for cause of death, serena2025, taubinsky2026); sample too small as the deciding reason in 2 (he2025, jensen2026aer); a structural estimate with no data statistic to compare in 1 (bagger2014).

## What a pass rate over so few papers can and cannot say

Two papers can be scored, one of them on a side table and not on its contribution, so the pass rate can only be 0, 1 or 2 out of 2, and no percentage should be printed. Each test, taken alone, is fair: a town without the effect passes about one time in ten, and the criteria were written before any planted run and without computing either statistic. But two tests cannot support a statement about held-out papers in general. Zero of two is what an uncalibrated town should give and is the likely result now, since the generator has no asset test; it would say that calibrating the child penalty did not spill into wealth holdings of the old or into brothers' earnings, which is expected and is not a failure of the method. Two of two would be weak evidence that the town resembles Denmark on those two points and no evidence on any other. The split itself is the more useful finding: 14 of 16 held-out papers cannot be tested at all, because of their years, their registers or the size of the town, and that share will not move with calibration. If the held-out set is to carry weight, it needs papers chosen for being testable in 2008-2025 with the town's registers, and that choice has to be made before those papers are read for their results.

## Not done

- The typeset articles were not read where the repository holds a working paper; numbers may differ from the journal version.
- bjerrenielsen2024: no text beyond the abstract; no number.
- he2025, serena2025, taubinsky2026: numbers come from earlier open versions fetched from the web and not saved to either repository.
- Standard errors for arendt2025, bingley2019 and taubinsky2026 were read; for the others they were not printed in the pages read or not looked up.
- Online appendices and replication code were read only where named (johannesen2026 sample code and public threshold file; READMEs of four packages; `table1.do` of he2025).
- No test was run on the town, on purpose.
