# Datamark 1.1

Datamark is 100,000 made-up people, spread over all 98 Danish municipalities in proportion to the real population and
living through 2008 to 2025, written out as files shaped like Statistics Denmark's research registers. Nobody in these
files exists. The point is to let you write and test code against files with the real dataset names, variable names and
codes before you sit at the research machine.

| | Datamark 1.1 | Datamark quick |
|---|---|---|
| Version | 1.1.0 | 1.1.0 |
| People at the start | 100,000 | 10,000 |
| Planted on purpose | a child penalty, from one paper (see "What is planted") | nothing |
| In file names | `100k` | `10k` |
| Data label in Stata | `Datamark 1.1.0, 100k, made-up: child penalty PLANTED (Kleven et al. 2019)` | `Datamark quick 1.1.0, 10k, made-up: nothing planted` |

File names inside the downloads, variables and codes are the same in both; the people are others, so never combine the two.

New in 1.1: three registers, the causes of death (`DODSAASG`), children and their parents (`FTBARN`) and origin (`IEPE`); ten job variables at the end of
`IDAN`, `IDAP` and `RAS`; 25 income variables at the end of `IND`; and two downloads without people, tools and education tables. The people are those of 1.0.0 and
**no value of 1.0.0 changed**: see "Versions". The errors of 1.0.0 are therefore still here: see "Known errors".

## Downloads

The files are in the release `v1.1.0` on GitHub. An address is `https://github.com/Zhurt0/beautiful-danish-data/releases/download/v1.1.0/` followed by the name of the file:

- `datamark-v1.1.0-<size>-<group>-<format>.zip`, with size `100k` or `10k`, format `stata` or `csv`, and group
  `population` (`BEF`, `DOD`, `FTBARN`, `IEPE`, and the lists), `income` (`IND`), `jobs` (`IDAN`, `IDAP`, `IDAS`, `RAS`, `AKM`, `FIRM`),
  `payroll` (`BFL`), `education` (`UDDA`, `UDFK`), `wealth` (`PENSFORM`, `REAL`), `health` (`LMDB`, `T_TUMOR`, `DODSAASG`), `crime`
  (`KRAN`, `KRSI`, `KRAF`, `KRKO`), or `all`. Every group needs `population` to add age, sex, municipality or family.
- `datamark-v1.1.0-100k-answer-key.csv` and `datamark-v1.1.0-100k-planted_child_penalty.csv`: the answer to the planted
  effect, per mother and year and summed up. They are in no zip. In the first, `LOENMV_13` is what the mother earns and
  `LOENMV_13_WITHOUT_HER_LOAD` what she would earn if she alone did not carry the effect. It has every mother in
  the income files; the 0.1933 below is for those with a first birth in 2008 to 2015, ten years on.
- `datamark-v1.1.0-<size>-dashboard.csv`: the yearly rates behind the charts of the page.
- `manifest.json`: what is in every zip, with sizes and checksums, for a script or an agent (`package.py` describes it).
  `SHA256SUMS`: check with `shasum -a 256 -c SHA256SUMS`.
- Two zips that are the same for both sizes: `datamark-v1.1.0-tools.zip` ("Tools" below) and
  `datamark-v1.1.0-education-tables.zip` ("Education tables" below).

Each zip has a short `README-<name of the zip>.txt` that says which version its files are. The Stata files say it in their
data label too; the CSV files do not, and their names are the same in both sizes. Keep the two in separate folders.

## What is planted

One effect is built into Datamark 1.1 (as into 1.0) on purpose: the child penalty in earnings of Kleven, Landais and Søgaard (2019),
"Children and Gender Inequality: Evidence from Denmark", *American Economic Journal: Applied Economics* 11(4): 181-209,
https://doi.org/10.1257/app.20180010. The people of Datamark are made up, so finding it says something about your code and
nothing about Denmark. Datamark quick has nothing planted. No other paper's result is planted in either. That does not
make every estimate in Datamark quick zero: chance and the way the population is made leave gaps of their own, above all
the leave after a birth described below.

The numbers come from `planted.json`, which has three entries:

| Entry | What it says | From the paper | Value here |
|---|---|---|---|
| `kleven2019_child_penalty` | each child lowers what a mother can earn (her earnings potential) | long-run penalty 0.194, Figure 1 panel A, p. 190 | 0.2329, set so that the answer key gives 0.1933 |
| `kleven2019_women_only` | only mothers carry it | male earnings are "essentially unaffected", p. 189 | women |
| `kleven2019_per_child` | it grows with the number of children | "7-10 percentage points per child", p. 191 | counted up to four children |

**What it does to the wages.** Wages are redistributed among women, within five-year age groups (80 and over together) in
each year; the total of wages is unchanged, and no man's wage changes. What mothers lose, other women in the same
five-year age group gain: at year 10
mothers earn 4.9 percent less than in the same population without the plant, and women in the year before a first birth
9.6 percent more. The 0.1933 is not a loss against that population. It is the gap between what a mother earns and what
she would earn if she alone had no load.

**What an event study reads.** The event study of `loop/benchmarks/designs.py` gives a penalty of 0.197 at year 10, with a
standard error of 0.022. That is not proof that the method recovers 0.194: without the plant the same event study reads 0.015
here (and 0.017 on average over seven populations), and the plant moves it by 0.182, less than the key's 0.1933. The two offsets
nearly cancel. Over seven planted populations the reading is 0.173 to 0.209. The paper's own sample, parents seen in all
sixteen years, does not work on 18 years of files.

**What was not aimed at.** One number was tuned, the long-run penalty in earnings. These results of the same paper were
not, and the bands were fixed before the first planted population of this size was built. Six pass and three miss:

| Result | Paper | Band | Datamark 1.0 and 1.1 | |
|---|---|---|---|---|
| Participation penalty, year 10 | 0.130, Figure 1C, p. 190 | 0.065 to 0.260 | 0.066 | pass |
| Hours penalty among those working, year 10 | 0.097, Figure 1B, p. 190 | 0.049 to 0.194 | 0.070 | pass |
| Wage-rate penalty among those working, year 10 | 0.091, Figure 1D, p. 190 | 0.046 to 0.182 | 0.081 | pass |
| The three margins summed, over the total | 1.64 (our sum of Figure 1, panels B to D, over panel A), Figure 1, p. 190; footnote 7, p. 189 | sum / total between 1.3 and 2.0 | 1.121 | **miss** |
| Flat from year 3: change to years 8 to 10 (mean of seven populations) | "very stable from around event time three", p. 189 | difference within 0.05 | 0.002 | pass |
| Mothers' drop in the birth year | "almost 30 percent", p. 189 | 0.20 to 0.40 | 0.494 | **miss** |
| Fathers' drop in the birth year | "no visible change", p. 189 | within 0.05 of zero | 0.137 | **miss** |
| Step per child at year 10 | "7-10 percentage points per child", p. 191 | 0.07 to 0.10 | 0.096 | pass |
| Fathers in year 10 | "essentially unaffected", p. 189 | within 2 standard errors of zero | -0.005 | pass |

The first passes by two mothers of 3,360. The three misses were expected: the drop in the birth year is mostly the leave
that the generator gives every parent, fathers included, with values set by hand. Datamark quick has the same leave.

**The tests that failed.** Two tests at 10,000 people, called 6 and 6b, asked whether an event study finds the planted
number. Both failed and stay failed. The test at 100,000 that passed, on four populations nobody had seen planted, was
designed after them and asks a narrower question: whether the data carry the key's gaps through one regression. It is no
verdict on the two. Everything is on record: `PLANTED_TESTS.md`, `PLANTED_AMENDMENTS.md`, `planted_6b_results.json`, and in
`planted_100k/` `REGISTRATION.md`, `JUDGMENT.md` and `RESULTS.md`.

The text below calls it the sandbox. Do not use it to learn about Denmark. Results from it mean nothing.

## What is in the files

| Files | Register | Rows |
|---|---|---|
| `BEF200712.csv` ... `BEF202512.csv` | Population, everyone living in the sandbox on 31 December | one per person |
| `UDDA200809.csv` ... `UDDA202509.csv` | Highest completed education on 30 September | one per person with an education |
| `IND200812.csv` ... `IND202512.csv` | Income in the calendar year and wealth on 31 December, people aged 15 or more; from 1.1 also the kinds of pensions, benefits and interest, share income and taxable income | one per person |
| `IDAN2008.csv` ... `IDAN2024.csv` | Jobs held in the year; from 1.1 also the year of hiring and ATP contributions | one per job |
| `IDAS2008.csv` ... `IDAS2023.csv` | Workplaces with employees in November | one per workplace |
| `IDAP2008.csv` ... `IDAP2024.csv` | Share of the year unemployed, gross and net; sex, age in November and the year's wages; from 1.1 also work experience, ATP contributions and weeks unemployed | one per person |
| `AKM200812.csv` ... `AKM202512.csv` | Labour-market status, occupation and industry | one per person |
| `LMDB200812.csv` ... `LMDB202512.csv` | Prescriptions redeemed at a pharmacy | one per prescription |
| `DOD2025.csv` | Deaths 2008 to 2025 | one per death |
| `RAS200811.csv` ... `RAS202411.csv` | Labour-market status at the end of November; from 1.1 also full time or part time | one per person for the main status, plus one per further job |
| `BFL200812.csv` ... `BFL202512.csv` | Employee jobs month by month | one per job and calendar month |
| `FIRM2008.csv` ... `FIRM2022.csv` | Firms | one per firm |
| `KRSI200812.csv` ... `KRSI202512.csv` | Charges | one per charge |
| `KRAN200812.csv` ... `KRAN202512.csv` | Reported offences, with or without a charge; no person identifier | one per police report |
| `KRAF200812.csv` ... `KRAF202512.csv` | Decisions in criminal cases | one per decision |
| `KRKO200812.csv` ... `KRKO202512.csv` | Further charges decided with a main case | one per further charge |
| `REAL2012.csv` ... `REAL2025.csv` | Mortgage-credit loans | one per borrower and loan |
| `T_TUMOR2025.csv` | The cancer register: tumours diagnosed 2008 to 2025 | one per tumour |
| `DODSAASG2022.csv` (new in 1.1) | Causes of death: deaths of 2008 to 2022 | one per death, at most one per person |
| `FTBARN2025.csv` (new in 1.1) | Children and their parents: everyone ever in `BEF` who has a mother or a father there | one per child |
| `IEPE2025.csv` (new in 1.1) | Origin: everyone ever in `BEF` | one per person |
| `UDFK202607.csv` | Grades in primary and lower secondary school, school years 2007/2008 to 2024/2025 | one per pupil, school year, exam and kind of assessment |
| `PENSFORM2014.csv` ... `PENSFORM2025.csv` | Pension wealth on 31 December, people aged 18 or more | one per pension scheme of a person at a provider |
| `variables.csv` (`variables.dta`) | Every variable, Statistics Denmark's label and what the sandbox puts there | |
| `hfaudd_levels.csv`, `kom.csv` (`hfaudd_levels.dta`, `kom.dta`) | Level of each education code; municipality names, regions and groups of municipalities | |

`KRAN` has no person in it: a row is a police report, and `JOURNR` links it to `KRSI` and `KRAF`.
Comma-separated, one header row, dates as `YYYY-MM-DD`, empty field for missing. `PNR` links everything else.

Every register comes as one file per year, as at Statistics Denmark. What differs is what a row covers: a person or
a firm for the year (`BEF`, `IND`, `AKM`, `IDAP`, `UDDA`, `FIRM`), a job or a loan for the year (`IDAN`, `REAL`), a
person's status at the end of November (`RAS`), a job in one calendar month (`BFL`), or a dated event (`LMDB`, `DOD`,
`KRSI`, `KRAF`, `KRAN`, `T_TUMOR`), a grade (`UDFK`), or a pension scheme at the end of the year (`PENSFORM`). In the real registers `BEF` also comes quarterly; the sandbox writes only the file for
December. `DOD`, `T_TUMOR`, `UDFK`, `DODSAASG`, `FTBARN` and `IEPE` are one file for all years. `UDFK202607` is the name of the real file at the end of 2026;
it changes with every delivery, so write it in one place in the code (in Stata the file is `udfk2026.dta`). The real cancer table is `t_tumor`, with no year in its name.
`RAS`, `BFL`, `KRSI`, `KRAF`, `KRKO`, `REAL`, `T_TUMOR`, `UDFK` and `PENSFORM` have more than one row per person in a file.
`DODSAASG2022` ends with the deaths of 2022, like the real file, which is closed (the register `DODSAARSAGER` takes over; it is
not here). The year in the name is the last year in the file, so code that names an earlier delivery (`DODSAASG2017`) needs
the year changed. The code of the two papers that were read for this register does not run unchanged
here: both name earlier deliveries of `DODSAASG` and `DOD` and first open `DODSAARS2001`, the register of the
deaths up to 2001, which is not here because no death in Datamark is that old; one also writes the cause in upper case,
which a lower-case Stata file does not answer to, and one renames `ALDER_HAEND` in `DOD`, which is not here either. That the real file holds all its years together is inferred from its number of rows; no
page says so. Merge it on `PNR` to `DOD` and keep the deaths without a match: those of 2023 to 2025, and 88 of the 15,154 deaths
of 2008 to 2022 in the full version (9 of 1,523 in the quick one), have no row.
`FTBARN2025` and `IEPE2025` are copies of what `BEF` says, one row per person. They are there so that code that opens them finds them.
In `FTBARN` the row is the child: `MOR1` and `FAR1` are `MOR_ID` and `FAR_ID` in `BEF`, so to count a mother's children, group by `MOR1`.
Statistics Denmark's list shows only the files of 2025. Papers' code names earlier ones (`ftbarn2018`, `iepe2010`, one `iepe` file per year or a view of
all years with a column for the year): change the name to the 2025 file. `IE_TYPE` and `OPR_LAND` never change for a person here,
so that file serves for every year, but it has no year in it. One paper's code keeps only person numbers of 12 digits; those here have 10,
so that line empties the file.
`PENSFORM` starts in 2014, the first year of the real register; there is no file for 2008 to 2013. Its three bonus
amounts (`ANDAKKRGUBLB`, `ANDKOLBONUSBLB`, `ANDSAEBONUSBLB`) are given per contract and repeated on every row of the
contract, as in the real register: count them once per `PF_KTRAKNR_DST` and year, or use `PF_BONUS_DST` and `PF_FORMUE`, which can be summed.
`PNR`, `PF_KTRAKNR_DST` and `CPSSKATKOD` identify a row within one year's file; when the files are stacked the year (`INDKAAR`) is needed too.

The Stata download holds the same content as `.dta` files, shaped the way most replication code expects: variable
names in lower case, one file per register and year named `bef2008.dta`, `ind2008.dta` and so on, dates as Stata
daily dates, and text or numbers as described under "Checked against real code".

## Tools

New in 1.1, in `datamark-v1.1.0-tools.zip`, here in `tools/`. No data is in them.

| File | What it does |
|---|---|
| `datamark_stack.do` | Stata: joins the yearly files of a register into one, with a year column. For example `do datamark_stack.do "C:/datamark/stata" "C:/datamark/stacked" "bef ind udda"` |
| `datamark_stack.R` | The same in R, from the Stata or the CSV files: `source("datamark_stack.R"); bef <- datamark_stack("C:/datamark/stata", "bef")` (needs `data.table`, and `haven` for `.dta`) |
| `datamark_import.sas` | Reads the CSV files into SAS under Statistics Denmark's names (`BEF200812`), and makes stacked views. **Not run in SAS** |
| `make_sas_import.py` | Writes that program from the CSV files of a build |
| `older_names.csv` | 18 names that older code uses, what the variable is called today, and where that is written |

Statistics Denmark hands out one dataset per period and no stacked one, so the stacked files are not in the download: code that
opens `bef.dta` stops there, code that stacks the yearly files runs. The column is called `aar` and is a number, as in
Statistics Denmark's own example programs; the scripts can also use the names of older projects (`befupdv` with
`befupdsourceyear`). `DOD`, `T_TUMOR`, `UDFK`, `DODSAASG`, `FTBARN` and `IEPE` are one file already.

The SAS program: a script took it apart and compared the names, their order, the types and the declared lengths with every CSV file
(`check_sas_import.py`). That SAS accepts it, its macros and its views are not verified. Reading the Stata files with
`PROC IMPORT` is another way; it may need an additional SAS product, and lengths can then differ from year to year.

**Dates and types to know before you write code**

- **`BEF` is 31 December of the year in its name.** `BEF200812` (`bef2008.dta`) is the population on 31 December 2008, which StatBank
  publishes as 1 January 2009; the row counts of the real files `BEF200712` to `BEF202609` equal StatBank's population of the next day. Merge it
  with the income of 2008. Some older code reads a file called `bef2008` that held 1 January 2008: here that is `BEF200712`
  (`bef2007.dta`). Such code runs on `bef2008.dta` without an error, and everybody's age, family and address is a year late. `FAIN`, which
  ended in 2007 and is not here, was dated 1 January of the year in its name.
- **The name of `DOD` changes with every delivery**, as those of `UDFK` and `DODSAASG` do: it is `DOD2025` here. Write it in one place.
- **`KOM` and `REG` in `BEF` and `PSOC_STATUS_KODE` in `IDAP` are text at Statistics Denmark** (its update histories: length 3 and 2,
  and text). In Datamark's Stata files they are numbers, so `keep if kom == 101` runs here and stops there with a type mismatch. In your
  code, bring them to one type first (`capture destring kom, replace`, or `capture tostring kom, replace`): that works in both places. The SAS program declares them as text.
- **`PNR` has 10 characters here.** The code of six papers assumes 12: one drops every number of another length, others write a number
  back as text of 12 with zeros in front, and then nobody is left or matched here. Which length the
  files on the research machine have is not verified; take it from the file and do not write it into the code.
- Names in older code that are not here, and mostly no longer at Statistics Denmark (`EFALLE`, `PNRM`, `HFPRIA`, `ATP_AAR` and others), are in `older_names.csv`.
  They are not offered as columns, because code that uses them stops on today's registers.

## Education tables

New in 1.1, in `datamark-v1.1.0-education-tables.zip`, made by `education_tables.py`. A register gives an education as a
code of four digits. What it means (title, level, field, months of schooling) stands in lookup tables, which many papers' code reads from
Statistics Denmark's own folder on the research machine. These are such tables for **all** codes, made from the education register that
Statistics Denmark publishes (https://www.dst.dk/da/Statistik/dokumentation/metode/uddannelsesregistret, read on 25 December 2026; the addresses and hashes are in
`education/sources.json`). Source: Statistics Denmark, own processing; free reuse with source (https://www.dst.dk/da/presse/kildeangivelse).

| File (CSV and Stata) | Rows | What it is |
|---|---|---|
| `audd_klassifikation` | 5,656 | One row per completed education (`AUDD`): title, months (`PRIA`), main area, level, type, field, ISCED 2011, the older 8-digit code of 2015 (`AFSP1E`), `MARK`. Merge it on `HFAUDD` in `UDDA` |
| `udd_klassifikation` | 4,470 | The same for programmes (`UDD`) |
| `n_...`, `c_...` | | 66 small tables under the names that papers' code uses, for example `n_audd_pria_l1lx_k` and `n_audd_hoved_l1l5_k`; `n_` has the code as a number, `c_` as text |
| `uddan_2008_audd` and five more | 4,137 or 2,937 | The older classification in one wide table |
| `education_texts`, `audd_versions` | | The texts of all groups; the main area in the versions of 2018 and 2024 |

`education_tables.py`, in the zip too, makes any other table of this kind: `python3 education_tables.py make n_audd_hoved_l1l3_kt`. Its first
lines explain the names. `education_formats.sas` turns the small tables into SAS formats; it is **not run in SAS**.

```
* years of schooling in Stata
use udda2015, clear
rename hfaudd start
merge m:1 start using n_audd_pria_l1lx_k, keep(master match) nogenerate
destring AUDD_PRIA_L1LX_K, replace
generate years = AUDD_PRIA_L1LX_K / 12
```

- **Grade 9 is 120 months, not 108**: Statistics Denmark counts from grade 0. The level (`niveau`) is not the main area (`hoved`): upper secondary and vocational
  education are both level 30, medium higher education and a bachelor both 60. A bachelor (192 months) is shorter than a medium higher education (198 or 204).
- STYLISED, seven codes (`MARK` = 1): 1199, 3080, 3248, 3304, 3342, 3379 and 6033 were created after the older classification was frozen on 26 February 2015, and
  Datamark uses them in every year. So that these people (about 8 per cent of the rows of 2008) are not lost in the older tables, each code got the row of an older code for
  the same education. The first two digits are safe, the last six are our choice, least sure for 3304.
- STYLISED, one state for all years: the older tables of 2008 to 2014 are copies of the one of 2015, the only one published. The real ones differ for some codes.
- In the tables of 2018 the codes 3379 and 6033 are missing, and in that of 2024 the code 6033, because they are younger. That is right.
- `UDD` in Datamark holds the code of the education the programme leads to. For five values that goes wrong with the tables for programmes: 4060, 4283, 4424 and 4978 are no programme at all
  (the programmes are 5640 or 5641, 4158, 4164 and 4190), and 3248 is a master's programme in public health there, not the electricians' programme (4112).
  These are 7.1 per cent of the rows with a `UDD`. Leave them out, or change them first. For 3080, 3304, 3342, 3379 and 6033 the programme tables of 2011 and 2015 have no row.
- Not verified, because no public page describes the folder on the research machine and all of it is read from papers' code: that `n_` means a number and `c_` a text, the blank
  between code and text in the tables ending in `_kt`, the number of digits at steps no paper's code shows, that the English tables ending in `_k` equal the Danish ones, and how the older
  tables differed from year to year. English texts are there only where Statistics Denmark publishes them; none is translated by us.

## Spread over Denmark

The numbers in this section and in "Where it does not" were measured before the release, on the same people with nothing
planted. The plant leaves the population, moves and education as they were, but it changes which women work and what they
earn, so numbers about jobs, workplaces and incomes differ a little in the full version. `geo_release.json` has the check of the
spread on the release files.

`kom.csv` (`kom.dta`) gives each municipality's group in Statistics Denmark's classification of municipalities
(`KOMGRP`: 1 capital, 2 metropolitan, 3 provincial, 4 commuter, 5 rural). Merge it on `KOM` to split anything into urban
and rural. People with more education and higher earnings potential lean towards the groups where education and incomes
are higher. How well that fits is not registered, and it is not exact: in the build of 100,000 the metropolitan group
has 38.7% with a higher education in 2025 where Denmark has 44.8%, and the gap has grown over the years (29.3%
against 29.6% in 2008, 33.0% against 37.5% in 2016); disposable
income in the rural group is 4.6 thousand kr. below the published one on average over the years; the other groups are
within 2.6 thousand kr. and 1.8 points on average (`GEO_RESULTS.md`, "Education and income by group").
Employment at the end of November and unemployment follow the published rates of each group and each region.

People are placed municipality by municipality (`where.py`): each of the 98
municipalities gets its published share of every five-year age band in every year (FOLK1A), a household that moves
goes where the published moves from its municipality go, for its age band (FLY66), all moves between municipalities
together follow the published rate by sex and age (FLY), and immigrants and descendants live where the published ones
do (FOLK1C). At the start a household is also placed near its closest relatives (parents, children, the other parent
of a child). A new workplace goes to the municipality that is furthest below its published share of jobs, the
workplaces of 100 or more spread by themselves so that each municipality has large and small ones, and somebody
who looks for a job draws the municipality of work from the published home-to-work table of the year, from the row of
the municipality they live in (PEND100; `work_geo.py`). Somebody who moves home to another municipality keeps the job
with the chance the same table gives, and otherwise looks for a new one from the new home. All of these tables are in
`geography.json` (`fetch_geography.py`, with each table's address and date). How close the result is to Denmark is
measured by `geo_check.py` against bands fixed in advance (`GEO_TESTS.md`); every result, pass or miss, is in
`GEO_RESULTS.md`, with further measures that have no band (`geo_extra.py`). The bands are for 100,000 people. Of the
138 tested values of the build of 100,000, 132 pass and 6 miss; the six, all said in advance to miss:

| Measure | Year | Sandbox | Denmark | Band at 100,000 |
|---|---|---|---|---|
| Pairs of different municipalities with at least one commuter, of 9,506 | 2008 | 2,642 | 8,159 | 7,262 to 9,056 |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2016 | 2,754 | 8,245 | 7,337 to 9,153 |
| Pairs of different municipalities with at least one commuter, of 9,506 | 2025 (jobs 2023) | 2,907 | 8,426 | 7,494 to 9,358 |
| Denmark as a whole, share of immigrants and descendants, % | 2008 | 6.9 | 9.5 | 8.3 to 10.8 |
| Denmark as a whole, share of immigrants and descendants, % | 2016 | 6.6 | 12.9 | 11.3 to 14.5 |
| Denmark as a whole, share of immigrants and descendants, % | 2025 | 6.2 | 16.8 | 14.7 to 18.8 |

The first build with the new geography missed six more, all about where people work after 2008 (51.0% and 54.6%
worked outside the home municipality in 2016 and 2023 against 43.1% and 44.7% in Denmark, 14.4% and 16.1% across a
region border against 9.2% and 9.8%, and the correlation of the flows between municipalities was 0.976 and 0.974
against floors of 0.977 and 0.980). Those builds were never published. After the review the same six are 41.8% and
44.4%, 8.7% and 9.7%, 0.9901 and 0.9900.
### Municipalities with very few people

Every one of the 98 municipalities has people in every year of the full version. At the end of 2008 Copenhagen has
9,384 and the median municipality 790; 21 have fewer than 500 and three fewer than 100 (Læsø 38, Fanø 60, Samsø 76).
At the end of 2025 it is 22 and four (Læsø 28, Fanø 54, Samsø 63, Ærø 95), and Læsø has 25 people at its lowest, in
2024. Use the small ones to test that your code runs on them; a number computed for one of them means nothing. In the
quick version Læsø, Fanø and Samsø have fewer than ten people each, and Læsø has nobody at the end of 2020 and 2021.
Christiansø, which belongs to no municipality, has nobody.

### What will not be as in Denmark

- **Scale.** One made-up person stands for about 55 residents (5,475,791 on 1 January 2008, FOLK1A). A small
  municipality is not a labour market, and whole households move, so small places jump from year to year.
- **Pairs of municipalities.** Most of the 9,506 pairs of a home and a work municipality are empty in any year. The share
  who work outside their municipality or region can be used (44.4% and 9.7% in 2023, against 44.7% and 9.8%); the flow
  between two municipalities cannot.
- **Migration.** Nobody immigrates or emigrates. Denmark grew by 10% from 2008 to 2026 (FOLK1A); the sandbox does not grow
  (99,351 people at the end of 2025), and it grows older faster. Immigrants and descendants fall from 6.9% to 6.2%,
  while in Denmark they rise from 9.5% to 16.8%; only where they live is steered.
- **Industries have no map.** The industry of a workplace is drawn for the whole country.
- **Parishes and addresses** do not exist. `FOEDREG_KODE` holds a municipality, and everyone born before 2008 was "born"
  where they lived at the start.
- **Education.** Two made-up institutions per municipality and level, whatever the size of the municipality.
- **Moves** do not follow a job or the family: many keep the job, and relatives drift apart over the years.

Where each of these comes from, and every number set by hand, is under "Where it does not".

### Yearly rates

`datamark-v1.1.0-<size>-dashboard.csv` holds the yearly rates shown on the page (unemployment, employment,
income, births, deaths, marriages, age and education), for the sandbox and for Denmark, by group and by region.

## How it is made

`generate.py` starts from Denmark's population on 1 January 2008 by sex, age and marital status, scaled to the size of
the build, and then simulates each year to 2025. People die, are born, move in together, marry, divorce, leave their
parents' home, move between municipalities, finish school, earn incomes, hold jobs and are out of work.

The rates behind this come from published StatBank tables, downloaded by `fetch_calibration.py` into `calibration.json`
(the registers further down also use other published reports and documentation, and what has no published figure is set
by hand, see "Where it does not"):
FOLK1A and FOLK1C (population), FOD (births), HISB8 (deaths), FLY and FLY33 (moves), VIEAND1 and SKIAND1 (weddings and
divorces), FAM44N (families), HFUDD11 (education), INDKP201 (incomes), FORMUE11 (wealth), FOLK2 (citizenship), LBESK20
(employees by industry), ERHV3A (workplaces by size), LONS20 (employees and earnings by occupation), MEDI1 and
PAAROE35 (prescriptions by type of medicine, age and sex), BEV107 (births and deaths by municipality), AUL01, AUL02,
AULP01 and RAS400 (unemployment and the labour force), RAS201 (employment at the end of November), LABY03, LABY06 and
LABY19A (the groups of municipalities, and income and education in each), VIE325 and INDKP101 (marriages and income by
municipality, for the dashboard). No microdata were used at any point.

Seven of the registers added in version 0.7 (`RAS`, `BFL`, `FIRM`, `KRSI`, `KRAF`, `KRKO`, `REAL`) are made by `more_registers.py`
from the lives, jobs and incomes already simulated, with random draws of their own, so the earlier files do not change.
Their published tables are downloaded by `fetch_more.py` into `calibration_more.json`: GF2, GF3 and GF5 (firms, full-time
employees, turnover and accounts by industry, size and legal form), STRAF40 (decisions by offence, age, sex and kind of
decision) and DNRUDDKS (mortgage loans by kind of rate and instalments). The code lists they use are
the value sets on Statistics Denmark's documentation pages, saved with each page's address in `more_codes.json`.

Ten job variables (version 1.1) are added at the end of `IDAN` (`ANSAAR`, `ATP_BELOEB`), `IDAP` (`ERHVER`, `ERHVER79`, `ATPXX`,
`LEDIGHED_BRUTTO`, `LEDIGHED_NETTO`, `SAMLET_BREDT_LOEN_BELOEB`) and `RAS` (`BREDT_LOENBELOEB`, `HELTID_32_KODE`) by `experience.py`,
from what `fetch_experience.py` puts in `experience.json`. **From 2008 on nothing about them is drawn**: ATP contributions follow from the paid
hours of each month in `BFL` by the statutory steps (39, 78 and 117 hours a month give a third, two thirds and all of 97.20
kroner; from the month of the 16th birthday), a year's experience follows from the ATP contributions, the year of hiring from
the workplace number, full time from the hours in November, and the rest are sums and conversions of variables that were there before.
**What lies before 2008 is laid out (STYLISED).** Experience at the end of 2007 (`ERHVER`) and before 1980 (`ERHVER79`) has the
published distribution. Who has much and who little comes from a year-by-year run through 1964 to 2007 with the published shares of employed and
unemployed people by sex and age, the published deciles of ATP contributions, years since immigration for immigrants, and
a lasting score that depends on the person's earnings potential and on chance. The hiring years of the main jobs of 2008 are drawn from
the published ones. The sources are the tables that Statistics Denmark attaches to its pages on high-quality variables
(`ERHVER`, `ERHVER79`, `ATPXX`, `ANSAAR`; https://www.dst.dk/da/TilSalg/data-til-forskning/generelt-om-data/dokumentation-af-data/hoejkvalitetsvariable)
and StatBank tables RAS1Z, RAS3, RAS206, FOLK1A and BEF1A (terms: https://www.dst.dk/da/presse/kildeangivelse; the figures here are our own calculations based on
them). RAS1Z and RAS3 are labelled a year late: "1995" is the end of November 1994 and the population of 1 January 1995. Here each count has the year of its November:
RAS1Z gives 1980 to 1995 and RAS3 1996 to 2007. The ATP rates are cited from ATP's pages on virk.dk; every address is in `experience.json`.

Twenty-five income variables (version 1.1) are added at the end of `IND` by `income_parts.py`, from what `fetch_income_parts.py` puts in
`income_parts.json`. They split sums the file already has, or are worked out from them, so the sums hold to the krone:
- `FORMUEINDK_BRUTTO` = `QRENTIND` (interest received) + `AKTIEINDK` (share income). A shareholder's interest is the person's deposits and bonds times
  one rate a year; for people without shares all of a positive amount is interest, while a loss of theirs is in `AKTIEINDK` (in 2021 and 2022 in `QRENTIND`). `RENTEINDK` (to 2013) equals `QRENTIND`.
- `RENTUDGPR` = `RENTUPRI` (mortgages) + `RUDGBANK` (banks) + `RENTUDIO` (other), shared out by the person's own debts and the published average rates.
- `PRIVAT_PENSION_13` = `QTILPENS` (ATP) + `QTJPENS` (civil servants) + `QANDPENS` (the rest). The number of people with the first two and their averages
  aim at the published ones by sex and age and miss many of them ("Where it does not"). A pension from ATP needs the state pension age (65 to 67, by date of birth). Both last: nobody loses a civil servant's pension. `QPENSPRI` equals `QANDPENS`.
- `DAGPENGE_KONTANT_13` holds `ARBLHUMV` (unemployment benefit; `ARBLHU` is equal to it), `KONTHJ` (cash benefit), `ADAGP` and `BDAGP` (sickness and parental benefit, the
  latter to the self-employed) and a rest. They follow the unemployment, births and status the person already has; whether somebody
  is insured against unemployment follows one draw for life against the published share of the year and the age group, and nobody under 20 is: one must be 18 to join a fund
  and a member for a year (Act on Unemployment Insurance, sections 41 and 53; addresses in `income_parts.json`).
- `OFFPENS_EFTERLON_13` = `QPENSNY` (to 2013) + `EFTLOEN`. `BESKST02` (to 2013) is `BESKST13` of `AKM`. `ATPSAML` is the months behind `ATPXX` of `IDAP` at the A rate.
- `SLUTBID` is 8 per cent of earnings, `FRADRAGBES` the employment allowance by the year's rate and maximum, `LIGNFRDP` all deductions.
  `PERINDKP` + `KAPINDKP` - `LIGNFRDP` = `QSPLINDK`, taxable income.

**Who has which kind is laid out (STYLISED)**; every choice is listed at the top of `income_parts.py` and marked in `variables.csv`. An amount can never be more than the sum it is
part of. So the largest drawn amount goes to the person with the most to split; in a trial without that, two fifths of the money for sickness and parental benefit was lost.
The sources are StatBank tables INDKP201 (incomes), AUL01 (unemployment, also by age), MPK18 (average interest rates, compiled by Danmarks Nationalbank) and PSKAT2 (income and deductions at
assessment), from https://www.statistikbanken.dk/ (terms: https://www.dst.dk/da/presse/kildeangivelse; the figures here are our own calculations based on them). The rates and
maxima of the employment allowance are cited from the tax ministry's pages (svmn.dk) and the ATP rates from ATP's; every address is in `income_parts.json`.

`check_additions.py` compares the full version with published numbers that are not used to make these variables: `tests_1_1.csv`, 145 tests
with bands, written and committed before the code of the variables. (Most of the published numbers on experience had been seen before, in a trial of the
rule.) Of the 48 tests of the job variables **10 pass and 38 miss**; 33 were expected to miss when the list was written, of which 28 do,
and ten of the twelve called "at risk" miss too. What misses:
- ATP: 46 to 49 per cent of people have contributions in 2008 to 2011, 0.4 to 0.9 points fewer than published, and too few of them small ones.
- Experience: 71 to 72 per cent have some, 0.5 to 1.1 points too many; from 2009 on too few people have very little, and in every year too few have very much. The
  medians of 2008 to 2010 pass. The share with experience before 1980 passes in all three years.
- Year of hiring: 24 to 26 per cent of main jobs are new in 2009 to 2011 (published 27 to 31), and too few are older than 10 or 20 years.
- Full time: 14 to 27 points too low.

Of the 93 tests of the income variables, which are about 2010, 2016 and 2022, **15 pass and 78 miss**; 18 were expected to miss when the list was written, of which 14 do,
and 64 of the 75 called "at risk" miss too. The bands are narrow (often half a point). The averages are not tested, because most of them are in the draw; they
fit better than the spread. What misses:
- `QANDPENS`: all 12. Too many have it (16 to 22 per cent, published 11 to 16), many of them small amounts, because many former civil servants (19 per cent of them in 2008, 84 in 2025) and many people with a pension from ATP have something left over.
- `QTJPENS` and `QTILPENS`: all 12. The spread is too narrow: 80 to 89 per cent of people lie at or below the published third quartile. The average of all people is 5 to 6 per cent too low for `QTILPENS` in every year and 12 (2008) to 3 per cent too low for `QTJPENS`.
- `ARBLHUMV`: the number of people passes only for women in 2010 and is otherwise 0.4 to 0.9 points too low; the amounts are too small. `KONTHJ`: too few large amounts; the number of people passes in 2010, and for men in 2016 and 2022. Sickness and parental benefit: slightly too few large amounts.
- `QRENTIND` and `AKTIEINDK`: all 17. Too few people have interest in 2010 and 2016, and too many share income, because small losses of people without shares count as share income; in 2022 it is the other way round.
- `SLUTBID`: the three medians pass; 1.3 to 1.6 points too few people are at or below the third quartile, and up to 1.3 points too few people have it (women pass in 2010 and 2016). `QSPLINDK`: 2 to 3 points too many people at or below the median, and in 2016 and 2022 half a point too few at or below the third quartile.
- `QPENSNY` (2010): the number of people passes, the amounts are a little too high.

The other four tests are about the register `UDG`, which is not made. Nothing was changed because of a result.

A review of the first build of these variables found three rules that contradicted Statistics Denmark's own definitions or the law, and they were corrected: a pension from ATP was paid to people below the state pension age,
people under 20 were insured against unemployment, and `HELTID_32_KODE` was 0 for people without a job on 30 November. A fourth, `ATPSAML`, had a rounding error of a krone. The 141 tests were run again, with the same bands:
24 passed before, 25 pass now. `ARBLHUMV` for men in 2010 passed and now misses: it had passed with the help of recipients under 20; `KONTHJ` for men and for women in 2010 missed and now pass.

On 26 December 2026 one more error was corrected: StatBank's tables RAS1Z and RAS3, which say how many of each sex and age were employed or unemployed in the Novembers before 2008, had been read by their label,
which is one year late (see above). The published distribution of experience did not move, but who has much and who little did: from 2008 on `ERHVER` differs in 62 per cent of the rows of the full version, among them by
0.14 years on average, up or down, and at most by 5; `ANSAAR` differs in 0.2 per cent of the rows of `IDAN`. `ERHVER79` and everything else is the same. The same 25 tests pass and the same 116 miss.

The cancer register (`T_TUMOR`) is not one of Statistics Denmark's registers: it belongs to the Danish Health Data
Authority. `cancer_register.py` makes it from three public files of the authority, read by `fetch_cancer.py` into
`cancer.json`: its documentation of the table `t_tumor` (variables, code lists and the ICD-10 codes in use, with the
dates each code is valid) and its yearly reports "Nye kræfttilfælde i Danmark" for 2016 and 2024 (new cases by sex,
group of cancers and year, 2007 to 2024, by age for 2024, and by primary site, with each site's ICD-10 codes).

The causes of death (`DODSAASG`) are made by `deaths_register.py` from what `fetch_deaths.py` puts in `deaths.json`. How many
die of each of 26 causes (the 24 groups of the register's A list, Covid-19, and cause not stated), by year, sex and age, is StatBank
table DODA1 (as updated on 13 May 2026; it is revised every year). How they are spread over the 108 groups of the B list, by sex
and five years, is StatBank table DODB1, with the ages that Eurostat's table hlth_cd_aro gives for 2011 to 2022. DODA1's open age
band 85+ is split in three so that StatBank table DOD's deaths by age and DODA1's causes both hold, starting from
Eurostat's pattern (STYLISED). The ICD-10 code inside a B group follows what the Danish Health Data Authority has published: the
deaths by year in 93 categories, the most frequent codes, the unknown causes and the certificates checked by hand, for 2002
to 2014. Five totals of StatBank table DOD1 split a few groups further. **All other codes are shared out by rule (STYLISED)**: cancers by primary site
like the new cases, other categories by how many codes they have, and half of a category to the code that ends in 9, "not
specified". So use the groups; do not study the finer codes. The codes that exist, the ICD-10 ranges of the A and B lists, the form of the code and the key from cause
to manner of death are the authority's, which keeps the register.

Sources of this register, all free to reuse with the source named: Statistics Denmark, StatBank tables DODA1, DODB1, DOD and DOD1
(https://www.statistikbanken.dk/; terms: https://www.dst.dk/en/presse/kildeangivelse); Eurostat, table hlth_cd_aro
(https://ec.europa.eu/eurostat/databrowser/view/hlth_cd_aro/default/table, accessed 25 December 2026; terms: https://ec.europa.eu/eurostat/help/copyright-notice);
the Danish Health Data Authority (Sundhedsdatastyrelsen), workbook "Dødsårsager, 2002-2025", yearly report for 2019, documentation of the register, list of causes
of death (http://www.medinfo.dk/daars/) and reports on new cancers (terms: https://www.esundhed.dk/Anvendelsesvilkaar). The figures here are our own
calculations based on them; none of the three is responsible for the result.

`check_deaths.py` compares the full version with 45 published numbers that are not used to make it: causes by age, mostly for
2008 to 2010, and by region, from StatBank tables DOD1 and FOD507. **This is the second list.** An earlier version of the register,
never published, took the finer codes from the WHO Mortality Database, whose terms do not allow that without written
permission, and was tested against 46 numbers from DODB1 and Eurostat. The WHO data were taken out, those two tables went
into the draw in their place, and a number that is used cannot be a test, so all 46 were given up. The new list and its bands follow a fixed rule and
were committed before the new draw was written. 42 of the 45 pass. Three
miss: too many die of cancer of the larynx, windpipe and lung at 85 and over (N5: 115, where 84 are expected and 107 is the limit) and too few of prostate cancer at that
age (N10: 46, where 77 are expected and 55 is the limit), because the tumours in `T_TUMOR` decide who dies of which cancer; and too few of
stroke at 85 and over in 2008 to 2010 (N24: 68, where 94 are expected and 70 is the limit), which is chance: 40 other draws on the same people
give 90 on average. The same draws show one more flaw that this build happens to hide: ischaemic heart disease is about 17 per cent too
common in Region Hovedstaden (N39), since the register knows no regions. Nothing was changed because of a result.

Children and their parents (`FTBARN`) and origin (`IEPE`) are made by `children_register.py`. Nothing is drawn and no published number is used:
every value is the one in `BEF`, and the run stops if a row differs from any year's `BEF`, if the children per mother or father are not those counted
from `BEF`, or if somebody born from 2008 on has no row. Names and labels are those of Statistics Denmark's lists, the meanings those of its pages
(https://www.dst.dk/da/Statistik/dokumentation/Times/fertilitetsdatabasen and .../Times/cpr-oplysninger).

The school grades (`UDFK`) are made by `grades_register.py` from what `fetch_grades.py` puts in `grades.json`: the value
sets on Statistics Denmark's documentation pages, the mean grade of each exam from the notes of the Ministry of
Children and Education, the shares of the seven grades in Danish and mathematics (2010/2011 to 2014/2015), the
difference between boys and girls (2017/2018), and StatBank table STATUSU7 (18-year-olds by their average in Danish and
mathematics).

Pension wealth (`PENSFORM`) is made by `pensions_register.py` from what `fetch_pensions.py` puts in `pensions.json`: the
value sets of the tax code and the type of company and the rules for the amounts on Statistics Denmark's documentation
pages (among them that bonuses were 29.3 per cent of all pension wealth in 2020, and that 6 per cent of the contract
numbers are new in a usual year and 9 per cent in 2025), the number of rows of the real files
from its list of datasets, and StatBank tables PENFOR20 (people with each kind of pension at each type of company and
its sum, by age), PENFOR11 (the population, and the average, median and quartiles of a person's total), PENFOR12, LABY15
and LIGEII8. Only PENFOR20 and the population of PENFOR11 are built on; the others are there to compare with.

Variable names, labels and codes follow Statistics Denmark's research variable lists and the TIMES documentation.
The education codes are real codes; the sex and origin codes were checked against published replication code.
Industry and occupation codes and the groups of municipalities come from Statistics Denmark's classifications (DB07,
DISCO-08, Kommunegrupper), and drug codes from
the ATC/DDD Index of the WHO Collaborating Centre for Drug Statistics Methodology (`fetch_classifications.py`).

## Checked against real code

Code written on the sandbox should run unchanged on the research machine. `conformance.py` reads the replication
packages and records, for every sandbox variable, whether the code compares it with quoted text or with numbers, has to
`destring` or `tostring` it, or applies date functions to it, and which code values it tests for. `generate.py` stops if
the way it stores a variable disagrees with that evidence.

- 92 sandbox variables are handled in the code in a way that shows their type; 86 are stored that way here. The other six
  (`FAMILIE_ID`, `GF_NACE_DB07`, `HOVEDKNT`, `RESTOBL`, `TERMINER`, `UDD`) are treated both ways by different papers.
- Identifiers (`PNR`, `MOR_ID`, `FAR_ID`, `MOR1`, `FAR1`, `CVRNR`, `ARBNR`, `LBNR`) are text, as are `CIVST`, `TYPE_2008`, occupation and
  ATC codes. Municipality, country, education and industry codes are numbers, so an industry code has no leading zero.
- 769 of the 800 Stata files in the packages write variable names in lower case, and most build file names from the
  register and the year. The Stata download follows both.
- The code tests for a few values the sandbox never has: `CIVST` P, L and O (registered partnerships) and `TYPE_2008` A
  (employers).

This is a check of names, types and values. Three papers' build code was also run in Stata, on an earlier version; no
script reached its end (`loop/DYNAMIC.md`).

## Where it follows the real registers

- Dataset names: `BEF` with year and month `12`, `UDDA` with `09`, `IND` with `12`, one cumulative `DOD`.
- Families are built by the E-family rules: who counts as a child at home, who is the identifying person.
- `FAMILIE_ID` changes when a couple forms or splits, as in the real register.
- `FAMILIE_TYPE` is recoded from `BEF201512` (1 becomes 7, 5 becomes 9 or 10). Code that runs across 2015 must handle it.
- Many adults have a `MOR_ID` or `FAR_ID` that is in no file, because the parent died before 2008.
- Jobs are spread over small and large workplaces, and over industries, as in the published tables. A person's jobs
  add up to the wages in `IND`. The job, workplace and status files end in 2024, 2023 and 2025, as the real ones do.
- `ARLEDGR_BRUTTO` and `ARLEDGR_NETTO` are in thousandths of the year, and status 210 in `AKM` means net unemployment
  above 500, as Statistics Denmark defines it. The number of people unemployed for a tenth, two tenths ... of the year
  is the published one by sex and age.
- A person's main job in November (`TYPE_2008` H) exists only for as many people as Denmark has in work at the end of
  November, by sex and age from 16 to 64. Other people with wages have jobs that did not cover November (E), so code
  that counts employment from the November job gets the published employment rate.
- Each income and wealth component matches the published mean, median and quartiles by sex and five-year age group.
- The old income names (`LOENMV`, `DISPON_NY` and others) are in the files up to 2013 and then stop, as in the real
  register. Code that runs across 2013 must switch to the `_13` names.

## Where it does not

- Nobody immigrates or emigrates, so the population ages faster than Denmark's.
- Every family is its own household. Only moves between municipalities are simulated, not moves within one.
- Same-sex couples and registered partnerships are not simulated.
- Incomes leave out fees and other personal income, so totals are slightly below the published ones.
- The parts of the public transfers (`DAGPENGE_KONTANT_13`, `OFFPENS_EFTERLON_13`, `OVRIG_OVERFORSEL_13`) add up to
  `OFF_OVERFORSEL_13`, but a person has only one of them, chosen by status and age; in the real register a pensioner
  can have housing benefit and a wage earner child benefit. `BESKST13` has 8 of the real variable's 13 values.
- What is left of `DAGPENGE_KONTANT_13` after `ARBLHUMV`, `KONTHJ`, `ADAGP` and `BDAGP` (11,200 kroner per adult in 2008, 17,100 in 2025, about two thirds of the sum) is mostly child and housing
  benefit, which belongs to `OVRIG_OVERFORSEL_13` in the real register. Do not call it unemployment or cash benefit. It counts as tax-free in `PERINDKP`.
- `BRUTTO` (to 2013) still equals `PERINDKIALT_13` and so contains share income, which the real variable leaves out: code that adds `BRUTTO` and `AKTIEINDK` counts share income twice.
- `SLUTBID` is larger than the total tax `SKATMVIALT_13` in 1.2 to 1.5 per cent of rows, because the total is a flat rate above an allowance; do not compute an income tax as the difference.
- Variables of `IND` that equal another column here, and why: `RENTEINDK` = `QRENTIND` (no interest in a business), `QPENSPRI` = `QANDPENS` (pensions from abroad are not simulated, although one adult in fifteen or so is an immigrant, and pensions from former employers
  have no table), `ARBLHU` = `ARBLHUMV` (the training allowance has no table), `EFTLOEN` = `QEFTLON` (true from 2009; in 2008 the real two differ by flexible benefit).
- **Interest does not fit the deposits.** For people without shares all property income counts as interest, whatever they own. Of the rows with more than 10,000 kroner of `QRENTIND` 4 per cent have more interest than deposits, bonds and
  mortgage deeds together (`INDESTPI`), and 5 per cent of all rows with interest have none of these. In 2016 `QRENTIND` over `INDESTPI` is 1.2 per cent for people without shares and 0.8 for the others. Do not work out interest rates from it.
- `AKTIEINDK` other than 0 does not mean that somebody owns shares: about half of the people with it in 2008 to 2025 have a loss and no shares on 31 December (none in 2021 and 2022).
- `QRENTIND` is never negative except in 2021 and 2022, the years in which the published lower quartile is; in the other years the small losses of people without shares (8 to 23 per cent of adults,
  typically a few hundred kroner) are in `AKTIEINDK`. Other property income is not separate. `KAPINDKP` lacks business and other capital income.
- `RENTUPRI` does not equal interest worked out from `REAL` (`RENTE` times `RESTOBL`), whose rates are set by hand. There are no student loans.
- `BDAGP`: one adult in a thousand has it (63 to 139 people a year in the full version); in 2025 StatBank table SYGEDP01 counts four self-employed recipients of sickness benefit per thousand adults.
- **Unemployment benefit by age.** `ARBLHUMV` has the published share of people within about one point in every age group from 20 to 59 in 2008, 2016, 2022 and 2024, except 1.6 points at 35 to 39 in 2016. At 60 to 64 it is too low (0.8 per cent against 3.5
  in 2008, 3.3 against 5.2 in 2024), partly because some of the unemployed of that age have a pension or early retirement pay and no `DAGPENGE_KONTANT_13` (119 of 184 in 2008, 50 of 307 in 2024). The published shares are in StatBank table INDKP201, type 140; they are not in the draw.
- **Nobody of 65 or more has any of the four benefits** (`ARBLHUMV`, `KONTHJ`, `ADAGP`, `BDAGP`), because `DAGPENGE_KONTANT_13` is 0 for them in version 1.0. It matters most since the state pension age began to rise: in 2024 the
  published shares at 65 to 69 are 1.7 per cent (unemployment benefit), 1.3 (cash benefit) and 1.5 (sickness and parental benefit).
- **Early retirement pay (`EFTLOEN`, a copy of `QEFTLON`) has the wrong ages.** Here only people aged 60 to 64 have it, in every year. In the real register the age rises for people born from 1954 on (60 and a half to 63, and later more:
  https://www.dst.dk/da/TilSalg/data-til-forskning/generelt-om-data/dokumentation-af-data/hoejkvalitetsvariable/personindkomster/eftloen), and it can last until the state pension age. From 2014 on 44 per cent of the recipients here
  are below the age that holds for their date of birth (taking 64 for those born from 1959 on, which is not on that page). In 2024 7.4 per cent of those aged 60 to 64 have it (published 1.3) and nobody at 65 to 69 (published 13.5); in 2008 it is 26.7 against 38.6, and 0 against 13.2 (INDKP201, type 195). Do not study retirement with it.
- **`QTILPENS` starts at the state pension age and not before, but too few people have it from 2019 on.** At 65 to 69 the published number is 54 per cent in 2024; here it is 42, and nobody who has not reached the age. Seven in ten people aged 67 to 69 have any
  private pension in version 1.0, the same share as at 65 and 66, and nobody can have more from ATP than that. In 2008 to 2013 the number at 65 to 69 is up to 5 per cent too low as well. Cells of sex, age group and year with at least 30 expected people: the average is more than 5 per cent off
  in 94 of 144 (from 11 to 2 per cent too low).
- **`QTJPENS`**: in the same cells the average is more than 10 per cent off in 63 of 227 (from -28 to +23 per cent; women aged 65 to 69 in 2008: 89,600 kroner, published 123,900), because nobody gets more than ATP leaves of `PRIVAT_PENSION_13`
  and nobody who has it loses it. Pensions to children (aged 15 to 19) are nearly all missing.
- The planted child penalty changes wages and with them unemployment and benefits, as it should. It also reaches the kinds of pension, which it should not: a pension from ATP
  needs an ATP scheme in `PENSFORM`, and that depends on having had wages (for 2008 to 2013 the scheme of 2014 counts). It changes who has `QTILPENS` for 20 to 47 people a year from 2009 on, and `QTJPENS` for 6 to 20. It changes amounts too, because
  they are dealt out by rank: among people with `QTJPENS` with and without the effect 11 per cent get an amount that differs by more than 100 kroner and 1.3 per cent one by more than 1,000 (most: 3,996); `QTILPENS` differs by at most 106. The sum, `PRIVAT_PENSION_13`, is the same.
  Nobody's pension of 2008 changes. Sickness and parental benefit goes to people with earnings first, so the effect changes a few recipients there as well (`DAGPENGE_KONTANT_13` itself, of version 1.0, changes far more).
- `ATPSAML` has everybody on the A rate, though parts of the public sector have lower ones; whether the real variable includes contributions paid on benefits is not verified. `FRADRAGBES` is without the
  extra allowance for single parents. Nobody has a mileage or union deduction of their own in `LIGNFRDP`, and `QSPLINDK` lacks pension contributions and deficits carried forward.
- No published figure by person exists for the split of interest paid, for `FRADRAGBES` or for `BESKST02`, so these cannot be tested. `PERINDKP`, `KAPINDKP` and `LIGNFRDP` have only a label in Statistics Denmark's
  list; their formulas are ours, from the lines of the tax statistics.
- `KRAN` has the share of reports with a charge that follows from the sandbox's decisions (about one in five), not
  the published one (about one in three). It is lower still in 2025, because charges decided after 2025 are not in the
  sandbox. For some rare offences the charges alone are more than the published number of reports, scaled; they all
  stay. `ANM_UNGKRIM`, the real register's second sign of a charge, and `ANM_GER9`, `ANM_KORINHK`, the times of day and
  the weekdays are left out.
- The old income names are equal to the new ones wherever the difference lies in items the sandbox does not have
  (business interest, the green cheque, tax-free income) or, for `BRUTTO`, does not take out (share income); `RESUINK_13` is always 0.
- Institutions of education (`IGINSTNR`) and places of birth registration (`FOEDREG_KODE`) are made up: there is no
  institution register and there are no parishes. An institution has the students of one level in one municipality.
- The published wealth table starts in 2014. Wealth in 2008 to 2013 is the 2014 distribution scaled by average
  disposable income. Real estate follows published market values, not the public valuation of the real `KOEJD`.
- Some people have imputed rent but no property, or the reverse (3,628 and 1,786 people in 2025 in the full version), because the income and wealth tables count
  home owners differently and the sandbox matches each table.
- Nobody changes citizenship. The code of an education in progress is the
  code the finished education will get.
- School: everybody finishes grade 9 (`HFAUDD` 1009) in June of the year they turn 16. Those who take grade 10 (1010)
  finish it a year later to the day, and on 30 September in between `UDDA` shows grade 9 as completed and grade 10 in
  progress. Their next education does not move with it: it begins in the September after grade 10 and ends when it
  would have ended anyway, so some of them finish upper secondary school in two years. In the incomes a year in
  grade 10 does not count as being a student.
- The following have no published table behind them and are set by hand: how many young adults live with their
  parents and when they leave; when couples move in together and move apart; that births are more likely in couples
  and second children more likely than fourth; how strongly schooling and earnings run in families; the typical age
  at each education step; the mix of programmes within an education level; how a person's income rank moves from year
  to year; that students earn little and receive grants, that a birth brings a year of leave, and that people who
  worked last year mostly work this year; the shape of the tax
  function.
- Jobs and firms: no hours table behind the paid hours, and no link between a person's occupation and the industry of
  the workplace. Firms have no accounts.
- Where people work: somebody who moves home to another municipality keeps the job with the chance min(1, b/a), where
  a and b are the shares of the old and the new home's employed residents who work in the job's municipality in the
  published table; otherwise they look for a job from the new home. Nobody moves because of a job. In the build of
  100,000, 13,297 people kept the job after such a move over the 18 years and 31,759 looked for a new one. A resident
  who draws the home municipality always gets a job there: if every place is taken, a workplace there gets one place
  more (4,790 places in 18 years at 100,000, about 5 in 1,000 jobs a year). Another municipality is drawn only if it
  has a free place. A job knows no distance beyond the published table. An industry has no map: the industry of a
  workplace is drawn for the country. A second job is at any workplace in the country. Work outside Denmark is left
  out. Most pairs of a home and a work municipality are empty in any year (the three misses above): do not use pair
  flows. A municipality with few employed residents is noise: on Bornholm 5.6% of 305 employed residents work off the
  island in 2023 (published 6.4%), on Ærø 2.0% of 50 (12.4%), on Fanø 60.9% of 23 (47.6%).
- Workplaces of 100 or more: each municipality should have its published share of all jobs also of the jobs at large
  workplaces. A large workplace that fits in no municipality by that rule goes only where it is at most a third of
  the municipality's published jobs and the large workplaces together stay within half of them; one that fits nowhere
  is not opened, and its jobs go to smaller workplaces. At 100,000 people 34.3% of the main November jobs of 2023 are
  at workplaces of 100 or more (Denmark 36.0%), 62 of the 98 municipalities have one, and in the four municipalities
  with the most jobs the share is 43.7%. One workplace has more than half of a municipality's jobs only on Fanø and
  Læsø (14 and 13 jobs in 2023); in the first build with the new geography that was so in 20 municipalities. Do not use the
  size of a workplace by municipality in the quick version: at 10,000 only two municipalities can hold a
  workplace of 100 by these rules, 8.1% of jobs are at such workplaces (3 workplaces), there are 7.3 jobs per
  workplace against 10.4 in Denmark, and in 33 small municipalities one workplace has more than half of the jobs.
  Set by hand: the third and the half; a workplace of 100 or more is opened when half a published average one is
  missing, and is not cut below half an average one; the workplaces have 2 places in 100 more than there are people
  with wages. Large workplaces are smaller than in Denmark: 93 of them hold the 34.3%, 193 jobs each on average,
  where the published average is 270.
- Who is without a job at the end of November is a guess: people unemployed for more of the year and people who earned
  less than a year's pay come first. Their days and hours in the job are cut to fit; there are no dated spells.
- Unemployment is laid over incomes that were drawn first. Who is unemployed is a guess: people with public transfers
  and less than a full year's wages, more often those unemployed the year before. Benefit amounts are not modelled,
  there are no dated spells, and time in activation is given to a random part of the unemployed.
- Where people live: incomes do not depend on the place itself, only on who settles there. Children follow the
  adults; every member of a household that moves is counted against the published rate of his or her own age band
  (in 2020 to 2025 children under 18 are 12.3% of the changes of municipality, and 13.5% of the published moves).
  Relatives: at the start a household is placed near its parents, children and a child's other parent, by how many
  people move between the two municipalities in the published table. No published figure on how far relatives live
  from each other is used; the repository has none. At 100,000 people, of the adults aged 25 to 34 who do not live
  with their mother, 19.8% live in her municipality on 31 December 2008 and 48.2% in another region (3.2% and 76.5%
  when relatives were placed as strangers, as before the review). A move never knows the school or the family it
  leaves, so this fades: among those aged 35 to 49 it is 18.5% and 50.3% in 2008 and 8.0% and 59.4% in 2025. Do not
  study how far relatives live from each other. The table of moves between municipalities is a sum over several years,
  so the fall from 2008 to 2025 in the share of moves that cross a region border is not followed. Nobody immigrates, so
  the share of immigrants and descendants is below Denmark's and falls; only where they live is steered. A small
  municipality has very few people (the fewest are printed in `GEO_RESULTS.md`): use it to test that code runs, a
  number computed for it means nothing. Nobody lives on Christiansø, which is in no municipality.
- Every number in `where.py` is part of the population. A partner is drawn with weights that read where the two
  live, so changing one number there changes who lives with whom and, through the random draws that follow, who dies
  and what everyone earns: in a build of 10,000, after the scale of a shortage was changed from 0.5 to 0.6, 116 of 1,835
  deaths and 2,358 of 8,187 wages of 2008 were the same (`loop/geo_streams.py` repeats the test). The numbers are
  therefore frozen; a change is a new population, for which the planted effect would have to be calibrated again.
- Set by hand in where people live (`where.py`, each marked STYLISED there): two strengths, 1.2 and 6.5, for how
  much education and income differ between the groups of municipalities (unchanged from version 0.5; how the result
  compares with the published tables is said under "Spread over Denmark"); a
  municipality that is short of people of a household's ages is more likely to be chosen, by e for every "scale" it is
  short, a scale being 0.5 times the square root of the people the cell should have and at least 1 person, and no
  shortage counts for more than 3 scales; a move draws its region first, and the first scale of a region's shortage
  does not count; of the people a municipality has too many of, half are asked to leave in the year's draw; the pull of
  immigrants and descendants towards the municipalities where they are common is proportional (power 1); a partner in
  the same municipality is 3 times as likely as one in the nearest other municipality; no household's chance of moving
  in the yearly draw is above 0.9; 45% of those who leave home and 25% of those who break up go to another
  municipality; three floors that keep a weight above nothing (two municipalities between which the table has no
  move are a millionth as near as the nearest pair of the row; a municipality without immigrants or descendants
  counts as a millionth of the country's share; an education level held by less than 0.05% of a group counts as
  0.05%). Choices with no number: the yearly draw is per household, the destination follows the age band of the
  identifying person, the region is drawn before the group of municipalities, and relatives count at the start only.
- Numbers of the quick and the full size: a build of up to 10,000 at the start gives personal numbers whose third
  digit is 0 and family numbers that start with 1; a larger build gives 1 to 9 and 2 to 9. The two sizes are different
  people: never combine them. Workplace, firm, pension contract, loan, property and case numbers are not kept apart in
  this way and can occur in both.
- Set by hand in the check of the geography (`geo_check.py`; they decide what passes, not what the files hold): a band
  allows 3 standard deviations of noise and a tenth of the published value; half a point for people in the wrong
  municipality and a tenth of a point for the largest miss; a correlation may fall short of 1 by twice what noise
  gives, and the one for jobs by municipality must be at least 0.98; two municipalities may lie outside their own band;
  the correlations of ages and of origin use municipalities that expect 500 people or more; people of 90 or more
  count as 92 in a mean age; the noise is simulated 400 times. The measures and the years were also chosen by hand.
- Set by hand in the jobs part: the kind of work that goes with each education level, how often people change
  workplace, how often workplaces close, the share with a second job, the ratio of pay per paid hour to earnings per
  hour worked, the status of people under 60 who live on transfers, and when a larger workplace belongs to an
  existing firm.
- Prescriptions: only nine variables; no product number, price or patient payment. The published table starts in
  2020, so earlier years use the 2020 rates. Within a type of medicine every drug is equally likely, and prescriptions
  are not linked to illness or income.
- Set by hand for prescriptions: that four in five people keep their place from year to year, that a person mostly
  gets the same drug again, and the number of packages.
- `RAS`: who is unemployed at the end of November is drawn from the share of the year the person was unemployed, and
  everyone with `AKM` status 210 counts as unemployed; the other statuses follow the person's `AKM` status. Only 19 of
  the 44 status codes are used. The people are those in `BEF` on 31 December without children born in December, so
  people who died in December are missing. Employment at the end of November is exactly that of `IDAN`, and wages and
  hours are `IDAN`'s; the real registers do not agree that neatly.
- Experience (`ERHVER`, `ERHVER79` in `IDAP`): up to 2007 it is laid out, from 2008 it is lived. A result that rests on experience
  before 2008 is a result about the recipe in `experience.py`. `ERHVER` never falls, because nobody leaves Denmark and returns;
  in the real register it starts again at zero for them, and papers' code drops people whose experience falls. It drops nobody here.
  The step from ATP contributions to a year's experience is a straight line up to a full year; Statistics Denmark does not publish
  the exact conversion. The limit of 750 a year for people insured part time is not there. **Total experience is `ERHVER` / 1000 + `ERHVER79`, but set the empty values of `ERHVER79` to 0 first**: added as they
  stand, the sum is missing for everybody born after 1971, half of all people with experience in 2024. `ERHVER79` is empty for people born
  before 1921 or after 1971, as the documentation defines it; the published counts suggest that some of them have 0 in the real
  register, and which is not verified. The known impossible values of 16 years are not imitated.
- `ATPXX`: a full year is 1,166 here, as in the published deciles of 2006 to 2011; in many earlier years it was 1,167, so code that asks for 1,167
  or more finds only people with more than one job. Small contributions are too rare, because short jobs have too many hours in
  Datamark. No published level was found for the years after 2011.
- `ANSAAR`: nobody is hired in 2008, because every main job of 2008 lasts the whole year, so the file for 2008 has no tenure of 0 years and
  the file for 2009 none of 1 year. Hiring years before 2008 are drawn, at the age of 15 or more, not before an immigrant's arrival, and
  with no more than 1 + 2.5 times the years of experience as tenure (the 2.5 is set by hand and leaves room for part time). People who turn 15 in 2008 and have a job from 1 January get 2007 (782 in the full version, 81 in the quick one), at 14. The link to experience shortens the
  tenures: 40 per cent of the main jobs of 2008 were taken in 2007, against 28 per cent of the published ones that were not taken in 2008 itself. Long tenures thin out in later years,
  because people leave at a rate that does not depend on tenure. The value 0 (workplace unknown) does not occur. Statistics Denmark's list
  gives no years for this variable; that it is there after 2011 is not verified. It is filled on the rows with `TYPE_2008` H only. In the real register employers (A) have it too; Datamark has none. Its self-employed (S) are
  people without employees, and the documentation does not define it for them.
- `HELTID_32_KODE`: 50.5 per cent of employees are full time in 2022 (men 53.0, women 47.8), against 71.1 per cent (76.6 and 65.2)
  published (StatBank RAS305), because paid
  hours are too low in Datamark. The limit was not moved to hide that: the code would then contradict `BFL`. Use it to write the step, not to study full time.
  It counts the hours in November of the jobs held on 30 November, so somebody who started during November counts as part time. It is empty on the rows of people whose only jobs ended before that day (status 138, about
  6,000 rows a year): the variable is about an employee's hours at the reference time. What the real file has on such rows is not verified.
- `LEDIGHED_BRUTTO` and `LEDIGHED_NETTO` are 52 times `ARLEDGR` over 1,000, the link that papers' code uses the other way
  round; that Statistics Denmark computes them so, and that they have decimals, is not verified.
- **Unemployment and work can overlap.** The weeks of unemployment and the paid hours were drawn apart in version 1.0. Of the 7,686 rows of 2008 to 2024 with paid hours and at least 26 weeks of net unemployment 2,211 have 1,700 hours or more, about 46 full weeks,
  and 726 of these a full year of ATP as well. Drop such rows if you study what unemployment does to experience.
- **The broad wage does not contain the ATP.** Statistics Denmark defines it as the narrow wage plus ATP and fringe benefits
  (https://www.dst.dk/da/Statistik/dokumentation/Times/ida-databasen/ida-personer/samlet-bredt-loen-beloeb). `BREDT_LOEN_BELOEB` is of version 1.0: the narrow wage plus 0 to 4 per cent, set by hand before there was an ATP column. In 6.4 per cent of the
  employee jobs it is above the narrow wage by less than `ATP_BELOEB`; for people with ATP (`SAMLET_BREDT_LOEN_BELOEB` against `ATPXX`) in 7.8 per cent. Do not work out fringe benefits as the difference. `BREDT_LOENBELOEB` in `RAS` is the same amount.
- `BFL`: a job runs without breaks from its first day to its last, and wages and hours are spread evenly over its days,
  so every month looks alike. A job's months add up to its year in `IDAN` exactly, which Statistics Denmark does not
  promise for the real registers. Occupations are DISCO-08 in every year; the real registers use older codes before 2010. The broad wage is the narrow wage plus a share set by hand, and hours are imputed for 3
  in 100 jobs. Statistics Denmark's pages do not say whether the real amounts are in kroner or øre; here they are kroner.
- `FIRM`: turnover and total assets are the published amount per full-time employee in the firm's industry times a
  factor that stays with the firm; fixed assets and equity are parts of the assets by the industry's published shares.
  Nothing links them to the firm's wages. Accounts are published to 2013; later years follow turnover. Value added, profit for the year and exports are not there. Legal form uses one
  code for each published group of forms. A firm is known only through its workplaces and owners in the sandbox.
- Crime: who is charged and convicted is set by hand (a leaning that stays with the person, and twice the chance after a
  decision in the last two years); it does not depend on income, education or family. Sentence lengths, fines, the time
  from offence to charge to decision, and how many further charges a case has are set by hand. Every decision has one
  charge, a further charge gets the decision of its main case, appeals do not exist, and case numbers carry no
  information. Before 2020 the detailed offence code is drawn evenly among the codes of its group that Statistics
  Denmark's list does not mark as out of use; the list does not say when each code came into use. Where the published
  table gives several kinds of decision together (211 and 212, 411 to 414), they are split by hand.
- `REAL`: Statistics Denmark's list names this register's variables without describing them. What each variable means
  here is read from the code of six papers and is not verified; `RBTYPE`, `VALUTA`, `RSTSEP45` and `RSTJN105` are left
  out because their meaning is not clear, and so are eight names that one paper asks for and Statistics Denmark's list
  does not have (`HOVEDOBL`, `KURSHVD` and others from an older delivery). `AFSTART`, `AFSLUT` and `RLOFTUDL` are numbers
  of the form DDMMYYYY, as most of the papers' code reads them; `LAANDATO` is a date. A loan starts at the mortgage-bond debt in `IND` and then follows its own
  course, so `RESTOBL` and `OBLGAELD` agree only in the year the loan is taken out. A loan gets a new number when it is
  refinanced, when its borrowers change and when they move to another municipality, which is more often than real loans
  do: about three in ten borrowers have a new loan number each year. The real register's change of source and of loan
  numbers between 2018 and 2019 is not there. Interest rates, fees, the 8% yearly chance of refinancing and the 3%
  yearly instalment are set by hand.
- `UDFK`: the mean of every fixed exam follows the published one, and the spread of pupils' averages in Danish and
  mathematics comes close to the published groups. Which exams and teacher's assessments a year has follows the
  executive orders on the exams, also for the pandemic: in 2019/2020 the exam grade is the teacher's grade, and in the
  two years after it is never below it. How far a pupil's grades hang together, and how strongly they hang together with
  the education the person ends up with, are set by hand. The difference between boys and girls is that of 2018 in every
  year. Nothing else about a pupil matters: not the parents, the school or the municipality. Grade 10, resits, private
  candidates, `FAGKODE`, teacher's assessments in grade 8 and school years before 2007/2008 are not there. Everybody
  finishes grade 9 in the year they turn 16; `UDDA` dates grade 10 (`HFAUDD` 1010) a year later.
- `PENSFORM`: for each kind of pension (paid for life, in instalments, lump sum taxed or not yet taxed) at each type
  of company, the average follows the published table for the year and the five-year age group, and so does the number
  of people who have it, except where keeping a scheme comes first (below). Over the years 2014 to 2025 a person's total
  is then 2 to 6 per cent above the published average, its upper quartile 2 to 10 per cent above, its median 0 to 4 per
  cent above and its lower quartile 12 to 27 per cent below the published ones. Documented and kept: `PENSDEPOTBLB` is 0
  for ATP, the three bonus amounts are per contract and repeated on its rows, `PF_BONUS_DST` shares them out by
  `PENSDEPOTBLB`, `PF_FORMUE` is the sum, `PF_FORMUEX` takes 40 per cent off the schemes not yet taxed, and 6 per cent
  of the contract numbers are new against the year before (9 per cent in 2025).
  Set by hand, over time: having a scheme is kept from year to year. Nobody under 60 loses one, nobody loses ATP,
  everybody who has earned wages has ATP, and nobody enters LD after 2014, so that 1 to 2 percentage points more adults
  have ATP than published. From the age of 60 a scheme ends when the published table has fewer people in the age group;
  that still happens in steps: 12 per cent of the schemes of people aged 60 or more end in the year the person enters a
  new five-year age group, 3 per cent in other years, and nothing is paid out in `IND` when one ends. A scheme taken up
  after 2014 at a pension fund, insurance company or bank by somebody who is not being paid a pension starts at a fifth
  of its weight and reaches the full weight in its fifth year. A contract number stays, except that each year enough
  contracts at pension funds, insurance companies and banks get a new one, drawn at random, to reach the documented
  share of new numbers; the rows and amounts of such a contract carry on. Over the twelve years about half of these
  contracts change number at least once, so follow a person or a person and type of company over time, not a contract
  number alone. The set of tax codes inside a contract changes from one year to the next in about 5 per cent of the
  contracts at pension funds and insurance companies (a scheme is added, or ends after 60) and in 11 per cent in LD.
  Set by hand, in a year: who in an age group gets a scheme and how much (by the wages earned so far, counted at 12 per
  cent, and private pension income taken to run to the age of 90, with a draw the person keeps; nothing later than the
  year counts; before 2008 a person is taken to have earned the average of their wages in the sandbox so far at ages 25
  to 59); that inside an age group the amount follows the person's age along the line between the published averages of
  neighbouring groups; that no row is above ten times or below a twentieth of the published average of its cell, and
  none below 1,000 kroner unless that average is; which tax code a kind of pension gets (eight of the 26 codes; no page
  links the published kinds to the codes; 01 for ATP and 08 for untaxed money in LD are not verified; 45 and 81 never
  occur, so a test for them selects nothing); that a person has one contract at each type of company; that half of the
  contracts at pension funds and insurance companies have bonuses, at a share worked out from the published 29.3 per
  cent of 2020 and used in every year (the files have 29.1 per cent in 2020 and 22.1 per cent in 2025), split five,
  four and one tenths over the three amounts, and that ATP's whole value sits in `ANDKOLBONUSBLB`; the made-up contract
  numbers. The difference between men and women comes only from their simulated wages.
  The type of company: the value set of `SSKTYPKOD` is A ATP, D Lønmodtagernes Dyrtidsfond, F Firmapensionskasse,
  K Pensions- og firmapensionskasser inkl. tværgående, L Livsforsikringsselskab, P Pengeinstitut/Dyrtidsfond and
  T Kunstig kode for tjenestemandspensioner. The sandbox writes A, D, K, L and P for the five types of company of the
  published table, matched by name. Not verified: whether LD's rows are D or P in the real files, and whether the
  published pension funds are K, F or both. The programs of the three papers that test this variable (written for older
  data) test A, F, L, P and T and never K or D; run on the sandbox they leave out K and D, about 18 per cent of the
  wealth after tax, and find no F or T. So code that lists letters is not validated by running here. The same programs
  have no bonus amounts for F, P and T, while here half of the contracts under K have them: not verified either.
  `IND` and `PENSFORM`: people who are being paid a private pension (`PRIVAT_PENSION_13`) come first for the schemes that
  pay out, and nobody aged 70 or more holds a pension for life at a pension fund or insurance company without being
  paid one. But the published numbers of people with such schemes are smaller than the number of people `IND` pays: in
  a year 20 to 27 per cent of the people with private pension income have no row at a pension fund, insurance company
  or bank, most of them aged 75 or more. Not verified: whether people who never earned wages have ATP; here about half
  of them under 60 do.
  A person's total can jump from one year to the next by more than a million kroner without any change of scheme (169
  times for people under 60 in the first version checked, of 10,000), because the amount follows the age group's published average
  and not what the person paid in: do not read a change as saving. A scheme of a person over 60 can end and come back
  under a new number, and LD schemes change tax code between years. Read the files with the codes as text (in pandas
  `dtype=str` for `CPSSKATKOD`, or the leading zero of `01` is lost).
  Not there: people under 18 and people who are not in the population (one in eight of the real register's people in
  2014, one in six in 2025), so in the sandbox every `PENSFORM` person is in `BEF` of the same year, while at Statistics
  Denmark many are not: do not assert a full match. Also not there: civil servants' pensions, company type F, a second
  contract at the same type of company (the real files have about 3.7 rows per person, 4.0 in 2014; the sandbox about
  3.4), and ten of the real file's 22 variables: `GARANYDELSBLB` (the yearly guaranteed benefit; four papers' code reads
  it, and one, andersen2018restat, adds it to the wealth; no published figure says who has one or how large),
  `PENSTYPKOD`, `PRAEMFRITAKOD`, `RETTEKOD`, `CPRTYPE`, `CPRTJEK`, `VERSION` (no published distribution or no documented
  values), `PENSIONSALDER`, `MINPENSALDERANT` and `GENKOEBKOD` (documented as poor, empty or set to missing). Names that
  are no longer in the register are not in the sandbox either: `FAMILIE_ID` (left in 2016), the contract number as
  `KONTRAKTNR` (the register's history) or `KTRAKNR` (the documentation page, which says `PF_KTRAKNR_DST` replaced it in
  August 2022; that the two old names are one variable is not verified), `SENR` (in the register for part of 2022) and
  `FREKVENS` (removed in 2024). Four of the six papers that use the register name `kontraktnr`, and one program stops on
  `garanydelsblb`, so of the six only one paper's `PENSFORM` code runs here as written; with `pf_ktraknr_dst` renamed
  and `garanydelsblb` dropped the rest runs. The share for `PENSFORM` in the table on the page counts today's names only.
  The order of the columns is the sandbox's own, not that of Statistics Denmark's list: refer to variables by name.
  Statistics Denmark's pages give no types; the tax code, the type of company and the contract number are text here, the
  first two as three papers' code tests them. `conformance.json`, the comparison with how papers' code treats each
  variable, was not made again for this register and covers `PNR` only: made again, it stops the generator on a variable
  of another register (`IDAP.KON`). Read for `PENSFORM` alone it agrees with the files: three papers compare `SSKTYPKOD`
  and `CPSSKATKOD` with text, and nothing in the papers' code decides the type of its other variables.
- `T_TUMOR`: how many tumours there are of each group of cancers follows the published numbers by sex and year, with
  the age pattern of 2024 in every year. Who gets one is set by hand: someone who dies within five years is six times
  as likely to be the one diagnosed, so the cancer register and the death register hang together; beyond sex, age and
  an earlier tumour of the same group (nobody has two), nothing else about a person matters. Inside a group the primary site (tongue, kidney, bladder: the 73 sites of the reports' table by
  site) follows the published new cases by site, sex and year. Inside a site every valid ICD-10 code is equally
  likely, so cancer of the windpipe is still far too common next to cancer of the lung, which the reports count as one
  site. The reports also use the kind of tissue to decide what is counted (some urinary tumours, skin cancer without
  basal cell cancer) and count a secondary cancer only when no primary tumour is reported; the sandbox goes by the
  ICD-10 code alone, so a person can have a primary tumour and, separately, a secondary one. Stage and basis of diagnosis are shares set by hand. Morphology, laterality, sex, region and the
  authority's own groupings are left out because the documentation does not give enough to fill them in. Only the
  cancers the yearly report counts are there; the real table also holds basal cell skin cancer, carcinoma in situ and
  other tumours. The authority has announced a new data model for the register with new variable names; the sandbox
  follows the documentation of `t_tumor`.
- `DODSAASG`: how many die of each group of causes follows the published numbers by year, sex and age, apart from chance.
  Everything about who dies of what is set by hand (STYLISED):
  - Who has a cause is drawn at random among the dead of the same year, sex and age band, except for cancer, Covid-19 and
    childbirth. There is no link to prescriptions, education, income or region: someone who died of diabetes need not have
    had insulin.
  - Cancer goes first to the people who have a malignant tumour in `T_TUMOR` on the day they die, at a rate for each
    site taken from the deaths by site. The cause is then a cancer of the tumour's primary site (the 73 sites of
    the cancer reports), but the code inside the site is drawn anew, because `T_TUMOR` makes every code of a site equally likely:
    with its own codes far too many people would die of cancer of the windpipe, of which the authority counts at most 5 deaths a year. So do not expect the code in `DODSAASG` to equal the one in `T_TUMOR`. When a cell of year, sex and age band has
    more cancer deaths than people with such a tumour, the rest go to others. In the full version, of 4,370 cancer deaths:

    | Nearest malignant tumour of the person in `T_TUMOR` | 2008-2012 | 2013-2017 | 2018-2022 |
    |---|---|---|---|
    | the same code | 199 | 299 | 377 |
    | the same first three characters | 305 | 569 | 674 |
    | another code of the same primary site | 53 | 128 | 137 |
    | another code of the same B group | 0 | 0 | 0 |
    | only another cancer | 5 | 5 | 4 |
    | none | 927 | 461 | 227 |
    | cancer deaths | 1,489 | 1,462 | 1,419 |

    Two exceptions, set by hand too: someone whose only tumour is other skin cancer (C44) counts as having none once the
    people with other tumours are used up, and someone with a secondary cancer (C77 to C79) dies of one of unknown origin (`C80`),
    because a secondary cancer is not an underlying cause. In the quick version, where the cells are small, many more have no tumour or only C44
    (221 of 442). The first years are as they should be, because `T_TUMOR` starts in 2008. The last are a flaw
    of `T_TUMOR`, which draws every site six times as often for people who will soon die; for the same reason 82 per cent of
    the dead with a malignant tumour other than C44 die of cancer. No published number was found to test the link.
  - The start of the split of 85+, the ages of a group for which Eurostat has no line, `R999` by age (Eurostat's `R96` to `R99` less the certificates
    not received), and every code without a published number (see "How it is made"). The codes inside a group have the same shares in all five years of a period.
  - Covid-19 occurs only from 1 March 2020, a cause in pregnancy or childbirth only within 365 days of a birth (none
    occurs), and nobody has died of a condition of the first weeks of life at age 0, because the only two infants who die
    here are older than that. So the causes of infant deaths cannot be studied.
  - `D_DODSDATO` is empty for someone who was found dead, as the authority's documentation says, and `D_STATDATO` has the
    date; take the year from `D_STATDATO`. The people found dead are those whose drawn cause is `R989` ("causa ignota, found
    dead"): 165 in the full version, 12 in the quick one. That nobody with another cause was found dead is set by hand; the real file may differ. The
    National Archives' description of the years 2002 to 2011 says instead that the date found stands in `D_DODSDATO`. `D_STATDATO` is always `DODDATO` in `DOD` here.
  - Not verified: that the file is cumulative; how the real file stores `C_LISTEA` and `C_LISTEB` (the values are those of
    the official code sheet, the documentation gives a length that cannot hold them), so build groups from
    `C_DODTILGRUNDL_ACME`; the group and the manner of Covid-19 deaths, taken from the documentation of the later register and from
    the meaning of natural death; the last digit 9 of accidents, violence and influenza, which the authority's list prints with three characters; that every code was in force in every year (the list is today's); the codes of `C_REGION`. `C_DODSMAADE` is empty for causes from
    `Y40` on (16 deaths in the full version), which the documented key does not cover.
  - Ten of the real 41 variables are there. Left out: `C_SEX` (two official texts give different letters for women; use
    `KOEN` in `BEF`), the groups of the 14 and 49 lists (no official ICD-10 ranges found), place of death (no published
    numbers for 2008 to 2014 found), the causes on the certificate and the autopsy (no published numbers by cause), and
    names without documented values.
  - The papers' code differs in the case of the names: in the Stata file they are lower case, like everywhere else here.
- `FTBARN` has 5 of the real 34 variables and `IEPE` 3 of 6. The numbers here are those of the full version.
  - Who has a row is set by hand (STYLISED): everyone with a mother or a father in `BEF`, 111,758 of 117,778 people. That the real file asks for a link to a parent is
    known only of the older database that ended in 2012. Everybody of Danish origin has a mother here, however old (53,398 rows are of people born before
    1973, the first year of the real register); immigrants have no parents (14 exceptions) and so no row, while the real register
    takes in immigrant and adopted children who get a parent in it.
  - Of the 111,758 children 31,937 have a mother who is in no other file, because she died before 2008. Children who died before 2008 are missing, so
    counts of children are too low for older parents. All 17,778 births of 2008 to 2025 are there with a mother who is in `BEF`; 359 have no father.
  - No twins, stillbirths, adoptions or same-sex parents are simulated, so `FLERFOLD`, `LEVENDE_ELLER_DOEDFOEDT`, `MOR2`, `FAR2`, `MOR_FOED_ADOP`, `INDDAG`
    and the like are left out. Among people born before 2008 there are 25 pairs with one mother and one birthday; that is chance, not twins.
  - **Do not study the time between births.** Of the 59,938 pairs of consecutive children of a mother 7,455 (12 per cent) are born 2 to 200 days apart, which is impossible, and 10,089 (17 per cent) at most 270 days. In 382 of the 7,455 the
    younger was born in 2008 or later. Mothers were given by age in years and births are drawn year by year, both without looking at the date of the last birth. The dates are those of `BEF` in version 1.0.
  - **Origin does not follow from the parents for adults.** 416 of the 1,061 descendants (`IE_TYPE` 3) in `FTBARN` have a parent of Danish origin. By Statistics Denmark's definition nobody is a descendant who has a parent born in Denmark with Danish citizenship
    (https://www.dst.dk/da/Statistik/dokumentation/Times/cpr-oplysninger/ie-type). The other way round, 53 people of Danish origin have two parents who are immigrants or descendants. All of them were born before 2008; adults were given parents without
    looking at origin. This too is `BEF` of version 1.0.
  - That the real `IEPE` file has everyone who ever lived in Denmark, and not only the people of its year, is not verified. `GENERATION` is left out.
- Industry codes: jobs are spread over DB07's 19 sections as in the published table of employees; within a section
  every industry code is equally likely, so small industries have too many jobs and large ones too few. A workplace
  keeps its industry, and one large workplace is several per cent of the jobs of a build of 10,000, so a section can
  lie two or three percentage points from its published share.
- Large workplaces: see "Workplaces of 100 or more" above (34.3% of jobs at 100,000 people, 8.1% at 10,000, against
  36.0% in Denmark).
- Many variables of the real registers are missing, and so are all other registers.

## Known errors

Most were found after 1.0.0 was published. They are still here, because 1.1 changes no older value. Worst first. The first twelve give wrong answers without any error message.
The counts are of the version with 100,000 people; a row is one person in one year unless said otherwise. The 10,000 version comes from the same code and was not counted.

1. Siblings are born too close together: 7,455 of 59,938 pairs are 2 to 200 days apart. Birth spacing, twins and sibling comparisons fail.
2. `DAGPENGE_KONTANT_13` (unemployment and cash benefits) is paid to people in steady work: 267,408 of the 425,495 rows of people aged 25 to 59 with the same main job all year, no unemployment and no new child.
3. People vanish from `IND`, `IDAN`, `BFL` and `LMDB` in the year they die (18,427 deaths). The last year of life looks healthy and has no income.
4. Homes and wealth jump from year to year. Among people who neither moved nor changed partner, 26.5 per cent of home values double or halve in a year, and 10 per cent of owners have no home a year later.
5. Everybody reaches the state pension at 65; the real age has been 65.5 to 67 for people born from 1954. 9,061 rows are pensioners too early.
6. Of the 103,128 rows with net unemployment, 55,114 also have jobs that cover the whole year.
7. Disability pension comes and goes: 11,538 of 39,215 rows under age 59 have another status the next year. The real pension requires a lasting loss of working capacity.
8. Prescriptions go to the wrong people: 25,338 rows of contraceptives, erectile and prostate drugs are for the wrong sex, and small children get contraceptives.
9. `BRUTTO` (2008 to 2013) contains share income, which the real variable leaves out.
10. 491 of 1,061 descendants of immigrants (`IE_TYPE` 3) have a parent who makes them Danish by Statistics Denmark's own rule.
11. Tax depends on sex and age: in 2016, at a total income near 400,000 kroner, a man of 40 to 44 pays 35.0 per cent and a woman 31.6. Studies of tax brackets cannot work.
12. Early retirement pay (`QEFTLON`) ignores the age rules in 3,976 of 18,613 rows.

Smaller ones, among others: interest paid without debt (212,443 rows); student grants under 18 or outside education (8,835 of 63,293); no benefits from age 65; wrong codes for the programme in
progress (8,491 of 119,781); `KOM`, `REG` and `PSOC_STATUS_KODE` are numbers in the Stata files, where Statistics Denmark has text; a broad wage below the narrow wage plus ATP (75,234 of 1,167,485 jobs);
new loans above the legal limit (34,141 of 129,725) and loans taken before the 18th birthday (593 rows); paid hours hardly change in the month of a birth; almost no infant deaths (1, where about 63 are expected); occupations that fit neither the degree nor the workplace;
too few people in full-time work and no layoffs; firms whose wages exceed their turnover (14,492 of 68,877 firm-years); education codes used in years before they were made (46,529 of 561,198 rows).

## What decides the next variables

`index_packages.py` reads the replication packages of papers on the site (kept elsewhere, never unpacked or run) and
matches the words in their code against Statistics Denmark's variable lists (`dst_variables.json`, downloaded by
`fetch_dst_variables.py`). The result, `usage.json`, says which paper's code names which register and which of its
variables. Version 0.2 added the wealth variables, the old income names and a few population and education variables
because that table showed papers use them most. Version 0.8 added the variables that the code of five papers asks
for and does not find (`sandbox/loop/gaps.csv`), where the variable is in Statistics Denmark's list for 2008 or later.

## Versions

- 1.1.0: three more registers: `DODSAASG` (causes of death, one file, deaths of 2008 to 2022),
  `FTBARN` (children and their parents) and `IEPE` (origin), one file each, copied from `BEF`.
  Ten job variables at the end of three registers: `ANSAAR` and `ATP_BELOEB` (`IDAN`); `ERHVER`, `ERHVER79`, `ATPXX`, `LEDIGHED_BRUTTO`,
  `LEDIGHED_NETTO` and `SAMLET_BREDT_LOEN_BELOEB` (`IDAP`); `BREDT_LOENBELOEB` and `HELTID_32_KODE` (`RAS`).
  Twenty-five income variables at the end of `IND` (22 from 2014): `QPENSNY`, `EFTLOEN`, `BESKST02`, `ATPSAML`, `SLUTBID`, `FRADRAGBES`, `QRENTIND`, `AKTIEINDK`, `RENTEINDK`, `RENTUPRI`, `RUDGBANK`, `RENTUDIO`,
  `QTILPENS`, `QTJPENS`, `QANDPENS`, `QPENSPRI`, `ARBLHUMV`, `ARBLHU`, `KONTHJ`, `ADAGP`, `BDAGP`, `LIGNFRDP`, `KAPINDKP`, `PERINDKP` and `QSPLINDK`. Code that reads a CSV file by
  the number of the column still works. Nothing else in the CSV files changed; `variables.csv` has 53 more lines, and its text on `BRUTTO` has a warning. The Stata files have a new data label.
  Two downloads that hold no data on people: tools to stack the files in Stata and R and to read them into SAS, and tables of the education codes.
  The new columns have the right names, types and links, but their distributions are rough. Of 145 tests written before the code, 141 could be run, and 25 pass
  (`tests_1_1.csv`, `check_additions.py`). For the causes of death 42 of 45 pass (`check_deaths.py`). Use the new columns to write code, not to compare levels with Denmark.
  The errors listed under "Known errors" are still here.
- 1.0.0: two sizes, Datamark 1.0 (100,000 people) and Datamark quick (10,000), as assets of a GitHub release and by
  group of registers. A child penalty is planted in Datamark 1.0 ("What is planted"). The new geography described under
  "Spread over Denmark". Every file changed: do not combine these files with those of 0.11.1. Compared with earlier versions somebody who
  moves home keeps the job only with the chance the home-to-work table gives; a resident always finds a job in the home municipality when the
  table sends them there; workplaces of 100 or more are spread over the municipalities by themselves; relatives start
  near each other; every member of a household counts against the published moves of his or her own age;
  `BOP_VFRA` of a child is never before `FOED_DAG` (in the files of 0.11.1 it was for 104 children, an older fault);
  no workplace has more main November jobs than places.
  Also: a property number (`EJDNR` in `REAL`) no longer belongs to two loans; the cancer register finds the person of a
  tumour by trial instead of a walk through everyone, with the same chances; the size is set with `DATAMARK_N`.
  The development version between the two was 0.12.0-dev; some reports in this folder carry that number.

- 0.11.1: one correction. `UDDA` dated grade 10 (`HFAUDD` 1010) in the year a person turns 16, the year of the grade 9
  exams in `UDFK`. Now grade 9 (1009) is completed in that year and grade 10 a year later: `HF_VFRA` and `ALM_VFRA` of
  grade 10 are a year later, and on 30 September of the year in between the row shows 1009 with 1010 in progress
  (`UDD`, `IG_VFRA`, `IGINSTNR`). The made-up institution numbers of other educations in progress changed with it.
  Only the `UDDA` files changed.
- 0.11: one more register, `PENSFORM` (pension wealth, one file per year from 2014). Nothing in the other files changed.
- 0.10: one more register, `UDFK` (school grades). Nothing in the other files changed.
- 0.9: one more register and 17 more variables; one correction. No other value of 0.8 changed, except the case numbers.
  The register is `KRAN`, reported offences: one row per police report, with the case number (`JOURNR`) of the
  charges in `KRSI` that came from it. The number of reports of each kind of offence follows the published numbers
  (StatBank table STRAF20), scaled to the sandbox. An offence without an end date has `ANM_SLUTDATO` 1599-12-31, as in
  the real register.
  The variables: in `IND` the old names that end in 2013 (`BRUTTO`, `PERINDKIALT`, `ERHVERVSINDK_GL`, `NETOVSKUD_GL`,
  `OVERFORSINDK`, `QRENTUD2`, `QPENSIALT`, `ANDOVERFORSEL`), by the documented relation to the new names with the
  items the sandbox lacks left out, and `RESUINK_13`; in `IDAN` the person's municipality (`KOM`); in `IDAP` the
  status in the main and in a further job (`PSOC_STATUS_KODE`, `SSOC_STATUS_KODE`), read off `RAS`; in `UDDA` the
  highest general and the highest vocationally qualifying education with their dates (`ALMAUDD`, `ALM_VFRA`,
  `ERHAUDD`, `ERH_VFRA`); in `AKM` the occupation of the main job as an employee (`DISCO08_LOEN_INDK`).
  The correction: `DISCO08_ALLE_INDK_13` in `AKM` is in the files from 2010 only, as in the real register; the files
  for 2008 and 2009 no longer have it.
  The case numbers (`JOURNR`, `KON_KONFJOUR`) in `KRSI`, `KRAF` and `KRKO` are new: their last two digits are now the
  year the case was made, as in the real register, and no longer the year of the decision.
- 0.8: 16 more variables in registers that were already there. No value that was in 0.7.2 changed, and no register
  was added. Thirteen are variables that papers' code asks for; `BRED_TIMELOEN`, `OFFPENS_EFTERLON_13` and
  `OVRIG_OVERFORSEL_13` come along with them. Sums the documentation gives: `PERSONINDK` and `INDESTPI` (`IND`),
  `BRED_TIMELOEN` (`IDAN`). Read off what was already simulated, in the sandbox's own way where the documentation
  gives no rule: `KON`, `ALDERNOV` and `SAMLET_SMALT_LOEN_BELOEB` (`IDAP`; the last is the sum of the person's jobs in
  `IDAN`), `ENDNEDL` (`IDAS`: no employees in any later November, where the real variable follows the workplace's
  identity into the next year). Set by hand, and marked STYLISED in `variables.csv`: `BREDT_LOEN_BELOEB` (`IDAN`; the
  sum of the job's months in `BFL`); `BESKST13` (`AKM`, from the unemployment and `SOCIO13`); `DAGPENGE_KONTANT_13`,
  `OFFPENS_EFTERLON_13`, `OVRIG_OVERFORSEL_13`, `QEFTLON` and `STIP` (`IND`: a person's public transfers are all put
  in one of the three parts); `IGINSTNR` (`UDDA`: made-up institutions, six characters, the first three the
  municipality); `FOEDREG_KODE` (`BEF`: a municipality with a 0 in front, or the country of origin for immigrants; the
  real register mostly has parishes).
- 0.7.2: the cancer register (`T_TUMOR`) only. Inside a group of cancers the primary site now follows the authority's
  published new cases by site, sex and year; before, every ICD-10 code of a group was equally likely, so kidney cancer
  was almost absent among the urinary cancers. Two kinds of tumour that the reports count and the sandbox left out are
  there now: secondary cancers (C77 to C79) and the blood diseases with D codes (D45 to D47). No other file changed.
- 0.7.1: the industry of workplaces. Since 0.3 the classification file was not DB07 but its successor, DB25:
  Statistics Denmark's address for DB07 had come to show the 2025 edition. So `ARB_HOVED_BRA_DB07` and `NACE_DB07_13`
  carried DB25 codes (195 of the 738 are not DB07 codes), and because the two editions letter their sections
  differently, jobs were spread over industries wrongly from section J on (18.5% of jobs in education against 8.8% in
  Denmark, 1.7% in health against 18.8%). Now the codes are DB07 (v3:2014) and every section is within three
  percentage points of the published share in every year. `IDAN`, `IDAS` and `AKM` were drawn again, and `RAS`, `BFL`
  and `FIRM`, which are read off them; wages, incomes and everything else are those of 0.7.
- 0.7: eight more registers: `RAS`, `BFL`, `FIRM`, `KRSI`, `KRAF`, `KRKO`, `REAL` and the cancer register (`T_TUMOR`).
  Nothing in the earlier files changed. The download is larger, mostly because of `BFL` (1.2 million rows).
- 0.6: employment at the end of November follows the published share by sex and age, by group of municipalities and by
  region, so some people with wages no longer have a main job in November. Unemployment is steered by region too.
  People, families, where they live, education, incomes, wealth, prescriptions and deaths are those of 0.5; unemployment
  (`IDAP`), jobs (`IDAN`), workplaces (`IDAS`) and labour-market status (`AKM`) were drawn again.
- 0.5: urban and rural (where people live now follows age, education and earnings potential), unemployment (`IDAP`),
  and the yearly rates behind the dashboard. People, families, education, incomes, wealth and deaths are those of 0.4;
  `KOM` and `REG` changed everywhere, and jobs, workplaces and labour-market status were drawn again.
- 0.4: prescriptions (`LMDB`), Stata files, and the check against replication code. Industry codes became numbers and
  `HF_KILDE` uses 3 and 9 for education brought from abroad, as the code expects.
- 0.3: jobs (`IDAN`), workplaces (`IDAS`) and labour-market status (`AKM`). Nothing in the earlier files changed.
- 0.2: wealth, old income names, `STATSB`, `FM_MARK`, `HUSTYPE`, `HF_KILDE`, `UDD`, `IG_VFRA`. The people, events and
  incomes are those of 0.1; only columns were added.
- 0.1: population, education, income and deaths.

## Run it

```
python3 sandbox/fetch_calibration.py   # only to refresh the published tables
python3 sandbox/fetch_more.py          # the same for the registers added in 0.7, and their code lists
python3 sandbox/fetch_cancer.py <dir>  # the cancer register's documentation and published counts (needs openpyxl and pdftotext)
python3 sandbox/fetch_grades.py        # the school grades: value sets and published means
python3 sandbox/fetch_pensions.py      # pension wealth: value sets, the rules for the amounts and the published tables
python3 sandbox/fetch_deaths.py <dir>  # causes of death: published tables, the groups and the codes (needs openpyxl, xlrd and pdftotext; it says which files <dir> has to hold)
python3 sandbox/fetch_experience.py    # the job variables of 1.1: published tables of experience, ATP and hiring years
python3 sandbox/fetch_income_parts.py  # the income variables of 1.1: published benefits, pensions, interest rates and deductions, and the rates of law
python3 sandbox/fetch_education.py     # the education register, for the education tables; other bytes every day, so check_education.py's row counts change with it
```

**Datamark 1.1** (100,000 people, the child penalty planted; it took 15 minutes and 5.1 GiB of memory on the machine
where it was measured):

```
python3 sandbox/generate.py                        # sandbox/out/, data/sandbox.json
```

**Datamark quick** (10,000 people, nothing planted):

```
DATAMARK_N=10000 python3 sandbox/generate.py       # sandbox/out-10k/, data/sandbox-10k.json
```

The first line a run prints says how many people and whether anything is planted. The effect is planted only in a build
of 100,000, the size it was calibrated at. `DATAMARK_PLANT=0` leaves it out there and `DATAMARK_PLANT=1` plants it at
another size, where nobody has judged it (its data label then says "not calibrated"); in the repository the program refuses both, and any other size, so that a
release build is not overwritten: use a copy without `.git`, where every build goes to `sandbox/out/`.

The Stata files and the downloads (pandas needed):

```
python3 sandbox/export_stata.py                    # sandbox/out_stata/
DATAMARK_N=10000 python3 sandbox/export_stata.py   # sandbox/out_stata-10k/
U=https://github.com/Zhurt0/beautiful-danish-data/releases/download/v1.1.0
C=<the commit the files were built at; it is "commit" in the release's manifest.json>
python3 sandbox/package.py sandbox/out sandbox/out_stata <empty folder> --all --base-url $U --commit $C
python3 sandbox/package.py sandbox/out-10k sandbox/out_stata-10k <the same folder> --meta data/sandbox-10k.json --all --add --base-url $U --commit $C
```

From 1.1 `package.py` also packs `tools/` and makes the education tables (this needs pandas). The SAS program is made from the full version, so write it
again when a register gains a variable, and check the tools and the tables:

```
python3 sandbox/tools/make_sas_import.py sandbox/out sandbox/tools/datamark_import.sas
python3 sandbox/check_sas_import.py sandbox/tools/datamark_import.sas sandbox/out          # and with out-10k and out_stata-10k
python3 sandbox/check_older_names.py sandbox/out
python3 sandbox/education_tables.py all <empty folder>
python3 sandbox/check_education.py <that folder> sandbox/out sandbox/out-10k               # check_education.do and .R: the merges in Stata and R
Rscript sandbox/check_stack.R sandbox/tools sandbox/out_stata sandbox/out                  # check_stack.do: the same in Stata, called inside Stata
```

The page needs four things from these builds, and `build.py` stops if they are not of one version:
`data/sandbox.json` (after `export_stata.py`), a copy of the manifest (`python3 sandbox/package.py --page-copy <folder>/manifest.json`
writes `data/datamark-manifest.json`), the check of the spread over Denmark (`geo_check.py --release` writes
`geo_release.json`), and the four figures (`loop/benchmarks/run.py --published`, then `loop/benchmarks/figures.py`).

Python 3.12 or later. `generate.py` needs only the standard library; the same seed gives the same files.
