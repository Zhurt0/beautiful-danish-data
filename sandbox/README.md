# Danish Register Sandbox 1.2

Until 30 December 2026 this project was called Datamark. The files, the labels in them and the text below keep that name.

The Danish Register Sandbox is 100,000 made-up people, spread over all 98 Danish municipalities in proportion to the real population and
living through 2008 to 2025, written out as files shaped like Statistics Denmark's research registers. Nobody in these
files exists. The point is to let you write and test code against files with the real dataset names, variable names and
codes before you sit at the research machine.

| | Datamark 1.2 | Datamark quick |
|---|---|---|
| Version | 1.2.0 | 1.2.0 |
| People at the start | 100,000 | 10,000 |
| Planted on purpose | a child penalty, from one paper (see "What is planted") | nothing |
| In file names | `100k` | `10k` |
| Data label in Stata | `Datamark 1.2.0, 100k, made-up: child penalty PLANTED (Kleven et al. 2019)` | `Datamark quick 1.2.0, 10k, made-up: nothing planted` |

File names inside the downloads, variables and codes are the same in both; the people are others, so never combine the two.

New in 1.2, on top of 1.1: the patient register for 2008 to 2018 (`LPR_ADM`, `LPR_DIAG`, `LPR_BES`, and `SYIN` and `SYHB` computed from them) and more registers of nearly every kind:

- health: the health insurance register (`SSSY`: general practitioners, specialists, dentists and others), psychiatry (`PSYK_ADM`, `PSYK_DIAG`, `PSYK_PERS`) and births (`MFR`, `MFR_NYFOEDTE`);
- homes: an address for everybody (`ADRESSE_ID`, the new last column of `BEF`), addresses and stays with their dates (`BEFADR`, `BEFBOP`), moves (`FLYT`), the housing census of 2008 (`BOL`), who owns which home
  (`EJER`), its public valuation (`EJVK`), sales (`EJSA`), and the real estate and co-operative homes in people's wealth (`FORMEJER`, `FORMAND`);
- families and children: the income of families (`FAIK`), the closed fertility database (`FTDB`), children in day care (`DAGI`) and children placed in care (`BUA`);
- education: the grades of upper secondary school (`UDG`, `UDGK`), courses for adults (`VEUV`), and three school numbers at the end of `UDDA`;
- jobs and pay: the pay statistics (`LON`, `LONN`), the key from person to firm (`FIDA`) and the months of work of `DREAM`, without its weeks;
- pensions and cars: what people pay into pensions (`INPI`), their cars (`DMRB`, `FORMBIL`);
- firms: what they trade, earn, buy and sell (`UHDI`, `UH_VARER`, `FIRE`, `FIKS`, `MOMS`), those owned abroad (`FATI`, `IFATS`) or with affiliates abroad (`OFATS`), the goods that manufacturers sell and buy (`VARS`, `VARK`) and the survey of research (`FUI`, `FUI_FORSK`);
- tax: the deduction for work in the home (`INDSLUT`);
- bank accounts: people's loans and deposits, account by account (`RAW_URTE_PERS`, `RAW_IRTE_PERS`). They split the debt and deposits of `IND` and say nothing new: **not for studies of interest rates**;
- crime: the victims of reported crimes (`KROF`), and arrests, custody and prison terms (`KRIN`).

**No value of 1.1.0 changed**, so its errors are still here: see "Known errors". The new registers are for writing code, not for learning numbers. Names, codes, keys and dates follow the documentation, but of 1,514 tests against published numbers written for
the registers of 1.2 only 535 pass, and of 149 for the hospital register and the health insurance 59. Wealth around the purchase of a home cannot be studied, no published paper's code runs from start to end, and the SAS programs were never run in SAS.

New in 1.1: three registers, the causes of death (`DODSAASG`), children and their parents (`FTBARN`) and origin (`IEPE`); ten job variables at the end of
`IDAN`, `IDAP` and `RAS`; 25 income variables at the end of `IND`; and two downloads without people, tools and education tables. The people are those of 1.0.0 and
**no value of 1.0.0 changed**: see "Versions". The errors of 1.0.0 are therefore still here: see "Known errors".

## Find your way

| You want to know | Look under |
|---|---|
| Which zip to fetch | [Downloads](#downloads) |
| Which file holds what, and one row per what | [What is in the files](#what-is-in-the-files); every variable: `variables.csv` |
| How to join the files, and dates and types that trip up code | after the table of [What is in the files](#what-is-in-the-files), and [Tools](#tools) |
| Programs that stack the years or make files under older names | [Tools](#tools), [Files under older names](#files-under-older-names) |
| What an education code means | [Education tables](#education-tables) |
| What is built in on purpose | [What is planted](#what-is-planted) |
| What is wrong, register by register | [Where it does not](#where-it-does-not) |
| Errors that give wrong answers without a message | [Known errors](#known-errors) |

Counts in this text are those of the version with 100,000 people, unless it says otherwise.

**Do not use it for.** Nothing here says anything about Denmark. Besides, these have no sense even as practice, because the files contradict themselves or hold only chance; "Where it does not" has the numbers.

| Files | Do not study |
|---|---|
| `BEF`, `FTBARN`, `FTDB`, `MFR` | the time between births, twins, brothers and sisters; types of family over time; newborns who need care |
| `EJER`, `EJVK`, `EJSA`, `FORMEJER`, `FAIK` | who becomes an owner or a tenant; wealth around the purchase or sale of a home |
| `IND`, `AKM` | tax brackets; retirement and early retirement; benefits of people in work; the year of a death |
| `RAW_URTE_PERS`, `RAW_IRTE_PERS` | interest rates, arrears, changes of bank |
| `INDSLUT`, `INPI`, `DMRB` | who uses the deduction, which kind of pension, who has a car |
| `LPR_ADM` and the other hospital files, `SSSY`, `PSYK_ADM` | what an illness does to pay, work or benefits, or what leads to it: nothing does |
| `KRIN`, `KROF` | work, pay or health around prison; the age and sex of prisoners; violence by a partner |
| `UDG`, `UDGK`, `VEUV`, `UDFK` | schools and neighbours; parents and grades; what a course brings |
| `DAGI`, `BUA` | parents of children in care or day care |
| `LON`, `LONN` | bonuses and other parts of pay; anything by month |
| `FIRM`, `FIRE`, `FIKS`, `MOMS`, `VARS`, `VARK`, `FATI`, `OFATS` | firms over time (turnover falls to about a fifth with the first employee), the goods a firm sells, foreign owners |

## Downloads

The files are in the release `v1.2.0` on GitHub. An address is `https://github.com/Zhurt0/beautiful-danish-data/releases/download/v1.2.0/` followed by the name of the file:

- `datamark-v1.2.0-<size>-<group>-<format>.zip`, with size `100k` or `10k`, format `stata` or `csv`, and group
  `population` (`BEF`, `DOD`, and the lists; from 1.1 also `FTBARN` and `IEPE`, from 1.2 `BEFADR`, `BEFBOP`, `FLYT`, `FTDB`, `DAGI` and `BUA`), `income` (`IND`; from 1.2 also `FAIK` and `INDSLUT`), `jobs` (`IDAN`, `IDAP`, `IDAS`, `RAS`, `AKM`, `FIRM`),
  `payroll` (`BFL`), from 1.2 `earnings` (`LON`, `LONN`, `FIDA`, `DREAM`), `education` (`UDDA`, `UDFK`; from 1.2 also `UDG`, `UDGK`, `VEUV`),
  `wealth` (`PENSFORM`, `REAL`; from 1.2 also `INPI`, `DMRB`, `FORMBIL`, `BOL`, `EJER`, `EJVK`, `EJSA`, `FORMEJER` and `FORMAND`),
  `health` (`LMDB`, `T_TUMOR`; from 1.1 also `DODSAASG`, from 1.2 `LPR_ADM`, `LPR_DIAG`, `LPR_BES`, `SYIN`, `SYHB`, `PSYK_ADM`, `PSYK_DIAG`, `PSYK_PERS`, `MFR`, `MFR_NYFOEDTE` and `diag99_icd10`), from 1.2 `health-insurance` (`SSSY`),
  `crime` (`KRAN`, `KRSI`, `KRAF`, `KRKO`; from 1.2 also `KROF` and `KRIN`), from 1.2 `trade` (`UHDI`, `UH_VARER`, `FIRE`, `FIKS`, `MOMS`, `FATI`, `IFATS`, `OFATS`, `VARS`, `VARK`, `FUI`, `FUI_FORSK`; `FIRM` is in `jobs`) and `bank-accounts` (`RAW_URTE_PERS`, `RAW_IRTE_PERS`), or `all`.
  Every group needs `population` to add age, sex, municipality or family. `SSSY` is by far the largest register, and the bank accounts are large and not for every use, so each is always a zip of its own: `all` holds everything but these two.
- `datamark-v1.2.0-100k-answer-key.csv` and `datamark-v1.2.0-100k-planted_child_penalty.csv`: the answer to the planted
  effect, per mother and year and summed up. They are in no zip. In the first, `LOENMV_13` is what the mother earns and
  `LOENMV_13_WITHOUT_HER_LOAD` what she would earn if she alone did not carry the effect. It has every mother in
  the income files; the 0.1933 below is for those with a first birth in 2008 to 2015, ten years on.
- `datamark-v1.2.0-<size>-dashboard.csv`: the yearly rates behind the charts of the page.
- `manifest.json`: what is in every zip, with sizes and checksums, for a script or an agent (`package.py` describes it).
  `SHA256SUMS`: check with `shasum -a 256 -c SHA256SUMS`.
- Two zips that are the same for both sizes: `datamark-v1.2.0-tools.zip` ("Tools" below) and
  `datamark-v1.2.0-education-tables.zip` ("Education tables" below).

Each zip has a short `README-<name of the zip>.txt` that says which version its files are. The Stata files say it in their
data label too; the CSV files do not, and their names are the same in both sizes. Keep the two in separate folders.

## What is planted

One effect is built into Datamark 1.2 (as into 1.0 and 1.1) on purpose: the child penalty in earnings of Kleven, Landais and Søgaard (2019),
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

| Result | Paper | Band | Datamark 1.0 to 1.2 | |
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
| `BEF200712.csv` ... `BEF202512.csv` | Population, everyone living in the sandbox on 31 December; from 1.2 with the address | one per person |
| `BEFBOP202512.csv` (from 1.2) | Stays: who lived at which address, from which day to which | one per person and stay |
| `BEFADR202609.csv` (from 1.2) | Addresses, with their municipality and the key to `BOL` | one per address |
| `FLYT2008.csv` ... `FLYT2025.csv` (from 1.2) | Moves inside Denmark | one per person and move |
| `BOL200812.csv` (from 1.2) | The housing census on 31 December 2008: dwellings, with or without people. The real register ends there | one per dwelling |
| `EJER2008.csv` ... `EJER2023.csv` (from 1.2) | Owners of the homes people live in, on 1 October. The real register ends in 2023. It does not agree with the wealth in `IND`: read "Two answers to who owns" below | one per owner and home |
| `EJVK2008.csv` ... `EJVK2023.csv` (from 1.2) | Public valuation of these homes. The real register ends in 2023 | one per home |
| `EJSA2024.csv` (from 1.2) | Sales of homes, 2009 to 2024 | one per sale |
| `FORMEJER2008.csv` ... `FORMEJER2025.csv` (from 1.2) | Real estate in people's wealth on 31 December; adds up to `KOEJD` in `IND` | one per person and property |
| `FORMAND2008.csv` ... `FORMAND2025.csv` (from 1.2) | Shares in housing co-operatives on 31 December | one per grown-up in a co-operative home |
| `UDDA200809.csv` ... `UDDA202509.csv` | Highest completed education on 30 September | one per person with an education |
| `IND200812.csv` ... `IND202512.csv` | Income in the calendar year and wealth on 31 December, people aged 15 or more; from 1.1 also the kinds of pensions, benefits and interest, share income and taxable income | one per person |
| `FAIK200812.csv` ... `FAIK202512.csv` (from 1.2) | Income and wealth of families: `IND` added up over everybody in the family, with the family's highest education, status and kind of home | one per family |
| `IDAN2008.csv` ... `IDAN2024.csv` | Jobs held in the year; from 1.1 also the year of hiring and ATP contributions | one per job |
| `IDAS2008.csv` ... `IDAS2023.csv` | Workplaces with employees in November | one per workplace |
| `IDAP2008.csv` ... `IDAP2024.csv` | Share of the year unemployed, gross and net; sex, age in November and the year's wages; from 1.1 also work experience, ATP contributions and weeks unemployed | one per person |
| `AKM200812.csv` ... `AKM202512.csv` | Labour-market status, occupation and industry | one per person |
| `LMDB200812.csv` ... `LMDB202512.csv` | Prescriptions redeemed at a pharmacy | one per prescription |
| `DOD2025.csv` | Deaths 2008 to 2025 | one per death |
| `RAS200811.csv` ... `RAS202411.csv` | Labour-market status at the end of November; from 1.1 also full time or part time | one per person for the main status, plus one per further job |
| `BFL200812.csv` ... `BFL202512.csv` | Employee jobs month by month | one per job and calendar month |
| `FIRM2008.csv` ... `FIRM2022.csv` | Firms | one per firm |
| `UHDI2008.csv`, `UHDI2009.csv` (from 1.2) | Foreign trade in goods by year | one per firm, direction, good and country |
| `UH_VARER2010.csv` ... `UH_VARER2024.csv` (from 1.2) | Foreign trade in goods by month; it replaced `UHDI` | one per firm, direction, good, country and month |
| `FIRE2008.csv` ... `FIRE2021.csv` (from 1.2) | Accounts of private firms, in thousands of kroner | one per firm in the industries the statistics cover |
| `FIKS200812.csv` ... `FIKS202212.csv` (from 1.2) | Purchases and sales in the VAT returns, in thousands of kroner | one per firm and month, firms with more than 50,000 kroner of turnover |
| `MOMS2008.csv`, `MOMS2009.csv` (from 1.2) | The same by year: the sum of `FIKS` | one per firm |
| `FATI2008.csv` ... `FATI2020.csv` (from 1.2) | Firms with an owner abroad | one per such firm |
| `IFATS2009.csv` ... `IFATS2021.csv` (from 1.2) | The same firms in the register that follows `FATI`; the key is `HOVED_CVR_NR` | one per such firm |
| `OFATS2009.csv` ... `OFATS2024.csv` (from 1.2) | What firms own abroad | one per firm, country and industry of its affiliates |
| `VARS2008.csv` ... `VARS2024.csv` (from 1.2) | What manufacturers sell of their own goods, in thousands of kroner | one per firm, quarter and good |
| `VARK2008.csv` ... `VARK2024.csv` (from 1.2) | What manufacturers buy: materials, packaging and services, in thousands of kroner | one per firm and good |
| `FUI2008.csv`, `FUI_FORSK2009.csv` ... `FUI_FORSK2024.csv` (from 1.2) | The survey of research in firms. **A handful of firms carry the money** | one per firm asked, with a weight |
| `INDSLUT2011.csv` ... `INDSLUT2025.csv` (from 1.2) | The tax deduction for work in the home. **Hardly any pensioners among its users** | one per person in `IND` |
| `RAW_URTE_PERS200812.csv` ... `RAW_URTE_PERS202512.csv` (from 1.2) | People's loans in banks and other companies, as these report them to the tax agency; older code says `urte` or `urtepers`. **Do not study interest rates with it** | one per person, account and entry |
| `RAW_IRTE_PERS200812.csv` ... `RAW_IRTE_PERS202512.csv` (from 1.2) | People's deposits, the same way; older code says `irte` or `irtepers` | one per person, account and entry |
| `INPI2008.csv` ... `INPI2025.csv` (from 1.2) | Contributions to pensions in the year | one per person with a contribution |
| `DMRB2008.csv` ... `DMRB2025.csv` (from 1.2) | Passenger cars of private people on 31 December | one per car |
| `FORMBIL2008.csv` ... `FORMBIL2018.csv` (from 1.2) | What a family's cars are worth | one per family with a car |
| `KRSI200812.csv` ... `KRSI202512.csv` | Charges | one per charge |
| `KRAN200812.csv` ... `KRAN202512.csv` | Reported offences, with or without a charge; no person identifier | one per police report |
| `KRAF200812.csv` ... `KRAF202512.csv` | Decisions in criminal cases | one per decision |
| `KRKO200812.csv` ... `KRKO202512.csv` | Further charges decided with a main case | one per further charge |
| `KROF200812.csv` ... `KROF202512.csv` (from 1.2) | Victims of reported crimes | one per victim and case |
| `KRIN200812.csv` ... `KRIN202512.csv` (from 1.2) | Arrests, custody and prison terms begun in the year. **Not for studies of work, pay or health around prison**: see "Where it does not" | one per arrest, stay in custody or sentence |
| `REAL2012.csv` ... `REAL2025.csv` | Mortgage-credit loans | one per borrower and loan |
| `T_TUMOR2025.csv` | The cancer register: tumours diagnosed 2008 to 2025 | one per tumour |
| `DODSAASG2022.csv` (from 1.1) | Causes of death: deaths of 2008 to 2022 | one per death, at most one per person |
| `LPR_ADM2008.csv` ... `LPR_ADM2018.csv` (from 1.2) | The patient register: contacts with public somatic hospitals that ended in the year | one per contact; a stay has one per ward |
| `LPR_DIAG2008.csv` ... `LPR_DIAG2018.csv` (from 1.2) | Diagnoses of these contacts, joined on `RECNUM`; no `PNR` | one per diagnosis, the main one included |
| `LPR_BES2008.csv` ... `LPR_BES2018.csv` (from 1.2) | Days of outpatient visits, joined on `RECNUM`; no `PNR` | one per contact and day |
| `SYIN2008.csv` ... `SYIN2018.csv` (from 1.2) | Admissions, computed from the inpatients in `LPR_ADM` | one per admission to a ward |
| `SYHB2008.csv` ... `SYHB2018.csv` (from 1.2) | Inpatients, computed from `SYIN` | one per person with an admission that ended in the year |
| `SSSY2008.csv` ... `SSSY2025.csv` (from 1.2) | The health insurance register: services of general practitioners, doctors out of hours, specialists, dentists, physiotherapists, chiropractors, foot therapists, psychologists and laboratories | one per kind of service on a bill; a visit can have several |
| `PSYK_ADM2019.csv` (from 1.2) | Contacts with psychiatric wards that ended from 2008 to 2018, all years in one file | one per contact; a stay has one per ward |
| `PSYK_DIAG2019.csv` (from 1.2) | Diagnoses of these contacts, joined on `RECNUM`; no `PNR` | one per diagnosis, the main one included |
| `PSYK_PERS2019.csv` (from 1.2) | Days of their outpatient visits, joined on `RECNUM`; no `PNR` | one per contact and day |
| `MFR2008.csv` ... `MFR2018.csv` (from 1.2) | The medical birth register: live births of the year | one per child |
| `MFR_NYFOEDTE2025.csv` (from 1.2) | The medical birth register from 2019, all years in one file | one per child |
| `LONN2009.csv` ... `LONN2024.csv` (from 1.2) | The pay statistics: jobs in the public sector and in private firms with 10 or more full-time employees | one per job of more than a month |
| `LON2008.csv` ... `LON2010.csv` (from 1.2) | The same under its older names; 2009 and 2010 are the jobs of `LONN` | one per job of more than a month |
| `FIDA2008.csv` ... `FIDA2024.csv` (from 1.2) | The key from person to workplace and firm, with dates | one per row of `IDAN` |
| `DREAM202512.csv` (from 1.2) | Industry, municipality and degree of work of every month since January 2008; **without the weekly benefits** | one per person who worked or had a benefit to live on |
| `FTBARN2025.csv` (from 1.1) | Children and their parents: everyone ever in `BEF` who has a mother or a father there | one per child |
| `FTDB2012.csv` (from 1.2) | The older register of children and their parents, closed with this file: born by 2012 | one per child |
| `DAGI2008.csv` ... `DAGI2014.csv` (from 1.2) | Children of 0 to 13 in day care on 1 October. The real register ends there | one per child in care |
| `BUA2015.csv` (from 1.2) | Children and young people placed outside their home, up to 2015 | one per spell |
| `IEPE2025.csv` (from 1.1) | Origin: everyone ever in `BEF` | one per person |
| `UDFK202607.csv` | Grades in primary and lower secondary school, school years 2007/2008 to 2024/2025 | one per pupil, school year, exam and kind of assessment |
| `UDG202609.csv` (from 1.2) | Averages of upper secondary school, exams from 1977 on | one per person with such an education taken in Denmark |
| `UDGK202609.csv` (from 1.2) | Its single subjects: exams and grades for the year's work, stx and hf from 1998, hhx and htx from 2004 | one per person, subject, level and kind of grade |
| `VEUV2025.csv` (from 1.2) | Courses for adults, from 2008 on | one per person and course |
| `PENSFORM2014.csv` ... `PENSFORM2025.csv` | Pension wealth on 31 December, people aged 18 or more | one per pension scheme of a person at a provider |
| `variables.csv` (`variables.dta`) | Every variable, Statistics Denmark's label and what the sandbox puts there | |
| `diag99_icd10.csv` (`diag99_icd10.dta`; from 1.2) | The key from diagnosis codes to the 101 groups of `SYIN` and `SYHB`; if several ranges hold a code, the one whose first code is longest counts (`DN950` before `DN95`), and of two as long the one that begins later, which is the narrower one (`DZ21` alone before `DZ20` to `DZ29`) | one per range |
| `hfaudd_levels.csv`, `kom.csv` (`hfaudd_levels.dta`, `kom.dta`) | Level of each education code; municipality names, regions and groups of municipalities | |

`KRAN` has no person in it: a row is a police report, and `JOURNR` links it to `KRSI`, `KRAF`, `KROF` and `KRIN`. `LPR_DIAG` and `LPR_BES` have none either: `RECNUM` links them to `LPR_ADM`, and in the same way `PSYK_DIAG` and `PSYK_PERS` to `PSYK_ADM`.
In `MFR` the child is `CPR_BARN` and the parents are `CPR_MODER` and `CPR_FADER`; in `MFR_NYFOEDTE` they are `PNR_BARN`, `PNR_MOR` and `PNR_FAR`.
`UHDI`, `UH_VARER`, `FIRE`, `FIKS` and `MOMS` are about firms, like `FIRM`: join them to it, and through `IDAN` to people, on `CVRNR`. **In `FIRE` that key is called `HOVED_CVR_NR` from 2009**, and in `IFATS` always. `FATI`, `IFATS`, `OFATS`, `VARS`, `VARK`, `FUI` and `FUI_FORSK` are about firms too.
`VAERDI` in `VARS` and `VARK` is in thousands of kroner and `VRD` in `UH_VARER` in kroner. The first eight digits of `VARENR` in `VARS` are `VARE` of `UH_VARER`.
In `RAW_URTE_PERS` and `RAW_IRTE_PERS` add up the rows of an account (`PNR`, `KTO_NR`) first: a correction is an entry, the same with minus, and the right one. A joint account has a row for each of the couple, with half the amount. The year is `INDK_AAR` to 2019 and `_INDK_AAR` from 2020. `REGISTMP` is a date and time, `2009-01-14T03:12:45` (`%tc` in Stata).
In `DMRB` the person is `EJER_PNR`; `FORMBIL` has no person, only `FAMILIE_ID`, the family of `BEF` in the same year.
Comma-separated, one header row, dates as `YYYY-MM-DD`, empty field for missing. **Read as text what `variables.csv` calls text in `stored_as`** (`dtype=str` in pandas, `colClasses` in R): goods, industries, addresses and diagnosis groups begin with a zero here and there, and a plain read drops it. `PNR` links everything else, except `BEFADR` (joined on `ADRESSE_ID`), `BOL`, `FAIK` (joined on `FAMILIE_ID` with `BEF` of the same 31 December) and `FTDB` (the child is `PNRB`).

**Two rows can be alike.** `PNR`, `ARBNR` and `CVRNR` together are not a key of `IDAN`: 15 of 1.2 million rows share them with another (mostly a main and a second job at one workplace), so a many-to-one merge of `LONN` or `FIDA` on them stops in Stata, and a join in R or pandas doubles the row: keep one row first, or add `TYPE_2008`, `LOENTIMER` or the pay to the key.
Whole rows repeat in `SSSY` (1.6 of 27.5 million), `LMDB` (50,326 of 16.4 million), `SYIN` (58) and `FIDA` (9). They are events of their own, not copies: do not run `duplicates drop`.

**From people to dwellings** it takes two steps, as with the real files: `BEF` to `BEFADR` on `ADRESSE_ID`, then `BEFADR` to `BOL` on `KOM` and `BOPIKOM`. `BOPIKOM` repeats from one municipality to the next, so never use it alone; the same
holds for `EJENDOMSNUMMER`. The real `BEF` has no `BOPIKOM` in Statistics Denmark's list of today; code that asks `BEF` for it was written for older deliveries. A stay or an address that still lasts ends on 9999-12-31 (in Stata 31dec9999): what the real files
have there is not verified, so do not test for that one date. In `KRIN` a day of release that is not known is 1599-12-31 (`31dec1599`): leave it out before you count days. `BOP_VTIL` is the last day of the stay itself: who lived where on a day `d` is `bop_vfra <= d & bop_vtil >= d` (with `bop_vtil > d` everybody who moves on the next day is lost, on 31 December too). Somebody who dies on day `d` is still there; `BEF` leaves out who died on 31 December. An owned flat has two property numbers: its own is in `EJERLEJLIGHEDSNUMMER`, `EJENDOMSNUMMER` is that of the building.
**From homes to owners, valuations and sales:** `EJER`, `EJVK` and `FORMEJER` join on `KOM` and `EJENDOMSNUMMER` (`KOM_KD` in `EJSA`). That number is the one in `BOL` for a house, and `EJERLEJLIGHEDSNUMMER` for an owned flat; code that takes `EJENDOMSNUMMER` from `BOL` for every home finds no owner for any flat, as with the real files.

**Two answers to "who owns", and they do not agree.** `EJER`, `EJVK` and `EJSA` follow the home: whoever owns it owns it until moving out, so every change of owner is a sale, a move, a break-up or a death. `KOEJD` in `IND`, and `FORMEJER` with it, goes on and off from year to year; that is a flaw of version 1.0.
In the full version (1) 7.6 per cent of the rows of grown-ups have a home in `EJER` and no `KOEJD`, and 5.6 per cent the other way round; (2) 10 per cent of the borrowers in `REAL` own nothing in `EJER`; (3) 50 per cent of the loans of owners have another property number than their home;
(4) the value of a home in `EJVK` and the same person's in `FORMEJER` go together only loosely (correlation 0.58 in logarithms). (5) **who owns looks ahead**: a home is an owner's if somebody in it has `KOEJD` in half of all the years they live there, later ones included. Of the families that move and had no real estate in that year and the two before, 37, 54 and 67 per cent of the owners in `EJER` have some one, two and three years later, and 7, 12 and 16 per cent of the others: buying seems to make people rich in houses little by little. Do not study wealth around a purchase or a sale.
**Do not join `EJER` or `EJVK` with the wealth in `IND` to study wealth, before or after a purchase.** Use them to write the code that finds owners, buyers, sellers, prices and dates.

Every register comes as one file per year, as at Statistics Denmark. What differs is what a row covers: a person or
a firm for the year (`BEF`, `IND`, `AKM`, `IDAP`, `UDDA`, `FIRM`), a job or a loan for the year (`IDAN`, `REAL`, and from 1.2 `LON`, `LONN` and `FIDA`), a
person's status at the end of November (`RAS`), a job in one calendar month (`BFL`), or a dated event (`LMDB`, `DOD`,
`KRSI`, `KRAF`, `KRAN`, `T_TUMOR`, and from 1.2 `LPR_ADM`, `SYIN`, `SSSY`, `FLYT`, `KROF` and `KRIN`), a grade (`UDFK`), or a pension scheme at the end of the year (`PENSFORM`). In the real registers `BEF` also comes quarterly; the sandbox writes only the file for
December. `DOD`, `T_TUMOR`, `UDFK`, `DODSAASG`, `FTBARN`, `IEPE`, and from 1.2 `BEFADR`, `BEFBOP`, `FTDB`, `BUA` and `EJSA` are one file for all years. `UDFK202607` is the name of the real file at the end of 2026;
it changes with every delivery, so write it in one place in the code (in Stata the file is `udfk2026.dta`). The real cancer table is `t_tumor`, with no year in its name.
`RAS`, `BFL`, `KRSI`, `KRAF`, `KRKO`, `REAL`, `T_TUMOR`, `UDFK`, `PENSFORM`, `LPR_ADM`, `SYIN`, `SSSY`, `BEFBOP`, `FLYT`, `BUA`, `FORMEJER`, `LON`, `LONN`, `FIDA`, `DMRB`, `KROF` and `KRIN` have more than one row per person in a file.
`UDG`, `UDGK` and `VEUV` are one file for all years too; `UDGK` and `VEUV` have more than one row per person, and `UDG` does in the real register. `UDG202609` and `UDGK202609` are the names of the real files at the end of 2026
(in Stata `udg2026.dta`, `udgk2026.dta`, `veuv2025.dta`). **`SKALA` is a number in `UDG` and `UDFK` (13, 7) and a text in `UDGK` (`13-skala`, `7-trinsskala`)**, as papers' code has it.
`PSYK_ADM2019`, `PSYK_DIAG2019` and `PSYK_PERS2019` are one file for all years as well, with the names of the real files, though no contact here is from 2019 (in Stata `psyk_adm2019.dta` and so on). Papers' code calls them `psykadm2018`, `lpsyadm2016` or `psyk_admv`: change the name.
`MFR` has a file for every year; code that opens one file with many years (`mfr2014` with births from 1997 on) has to stack them.
`DREAM202512` is one file with 670 columns, named by its last month as at Statistics Denmark (in Stata `dream2025.dta`): change the name in code that opens `DREAM202012` or `dream201912`. The real one has over 3,000 columns, more than half of them weeks.
The real `FIDA` calls the firm `JURNR` to 1998 and `CVRNR` since; one paper's code asks for `jurnr` in all years: rename it, or let `datamark_old_names` add it.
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
`FTDB2012` is the older sister of `FTBARN2025`: the same children, those born by the end of 2012, with the parents' years of birth and whether a child died. New code should use `FTBARN`. Three of the four open papers that read it call the child `pnr`; here it has the name on Statistics Denmark's list, `pnrb`.
`PENSFORM` starts in 2014, the first year of the real register; there is no file for 2008 to 2013. Its three bonus
amounts (`ANDAKKRGUBLB`, `ANDKOLBONUSBLB`, `ANDSAEBONUSBLB`) are given per contract and repeated on every row of the
contract, as in the real register: count them once per `PF_KTRAKNR_DST` and year, or use `PF_BONUS_DST` and `PF_FORMUE`, which can be summed.
`PNR`, `PF_KTRAKNR_DST` and `CPSSKATKOD` identify a row within one year's file; when the files are stacked the year (`INDKAAR`) is needed too.

The Stata download holds the same content as `.dta` files, shaped the way most replication code expects: variable
names in lower case, one file per register and year named `bef2008.dta`, `ind2008.dta` and so on, dates as Stata
daily dates, and text or numbers as described under "Checked against real code".

## Tools

From 1.1, in `datamark-v1.2.0-tools.zip`, here in `tools/`. No data is in them.

| File | What it does |
|---|---|
| `datamark_stack.do` | Stata: joins the yearly files of a register into one, with a year column. For example `do datamark_stack.do "C:/datamark/stata" "C:/datamark/stacked" "bef ind udda"` |
| `datamark_stack.R` | The same in R, from the Stata or the CSV files: `source("datamark_stack.R"); bef <- datamark_stack("C:/datamark/stata", "bef")` (needs `data.table`, and `haven` for `.dta`) |
| `datamark_import.sas` | Reads the CSV files into SAS under Statistics Denmark's names (`BEF200812`), and makes stacked views. **Not run in SAS** |
| `make_sas_import.py` | Writes that program from the CSV files of a build |
| `older_names.csv` | 33 names that older code uses, what the variable is called today, and where that is written |
| `datamark_old_names.do`, `.R`, `.sas` | Write Datamark's files under the names that older code opens (`indh2009.dta`, `fam2010.dta`, `idapupd01v.dta`): "Files under older names" below. **The SAS version was not run in SAS** |
| `uhdi_from_uh_varer.do`, `.R` | Foreign trade by year under its older name from 2010 (`uhdi2010.dta`): adds up the months of `UH_VARER` and calls `UHV_LAND` `LAND`; `STATISTIKKODE` stays. Statistics Denmark closed `UHDI` in April 2025; projects from before then can still have it |
| `old_files.csv`, `old_columns.csv`, `psoc_to_pstill.csv` | What those programs make, from what, and whether that is documented or guessed |

Statistics Denmark hands out one dataset per period and no stacked one, so the stacked files are not in the download: code that
opens `bef.dta` stops there, code that stacks the yearly files runs. The column is called `aar` and is a number, as in
Statistics Denmark's own example programs; the scripts can also use the names of older projects (`befupdv` with
`befupdsourceyear`). `VARK` has `AAR` itself, as text: that column stays as it is. `DOD`, `T_TUMOR`, `UDFK`, `DODSAASG`, `FTBARN`, `IEPE`, `BEFADR`, `BEFBOP`, `FTDB`, `BUA`, `EJSA`, `UDG`, `UDGK`, `VEUV`, `PSYK_ADM`, `PSYK_DIAG`, `PSYK_PERS`, `MFR_NYFOEDTE` and `DREAM` are one file already.
The scripts also stack the patient register (`lpr_adm lpr_diag lpr_bes syin syhb`), `mfr`, `lon`, `lonn`, `fida`, the firms' files (`uhdi uh_varer fire fiks moms vars vark fui fui_forsk`), `krof`, `krin`, `indslut`,
and the health insurance register (`sssy`; 27.5 million rows in the full version, so give it some years only, or expect Stata to need about 2 to 3 GB of memory).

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
- **`KOM` in `BOL` is text too at Statistics Denmark** (length 3 for all years, since 11 July 2017), and code that reads `BEFADR` compares it with quoted codes. In Datamark's Stata files it is a number in both, like `KOM` in `BEF`, so that the files join here.
  So it is in `EJER`, `EJVK`, `EJSA` and `FORMEJER`; papers' code treats it as text in the first three, no page says it, and the SAS program declares it as text in all four.
- **`EJENDOMSNUMMER` was `EJDNR` and `KOM` was `KOMNR`** in the files of `EJER` and `EJVK` up to 2016, and older code uses those names. The files here have today's names in every year.
- **`EJER` is 1 October**, not 1 January or 31 December, and `EJDVBLB` in `EJVK` is the valuation of 1 October of the year before (`VURDAARDTO`). `EJERPCT` is 1 for the whole property; it was 100 up to 2006.
- **`EJERSTART_DTO`** is in `EJER` from 2010 only. In 2008 and 2009 Stata takes the name as short for `ejerstart_dto_txt`, which is text; `set varabbrev off` prevents that everywhere.
- **`EJERSTART_DTO_TXT`** is yymmdd as text here in every year. Code that reads it as a date for some years (2014 to 2016 in one paper) needs a line for that. The form is taken from papers' code and is not verified, as is that of `VURDAARDTO` (two digits).
- **`FAMHOEJSTUDDA` in `FAIK` is text, and a number in the file of 2015.** So it seems to be at Statistics Denmark: three papers' SAS code makes a number of it in every other year and then stacks the years. No page says it. Make it one type
  before you stack: `capture destring famhoejstudda, replace` works in every year. The stacking scripts make it text; the SAS program makes no view over all years of `FAIK` for this reason.
- **`PNR` has 10 characters here.** The code of six papers assumes 12: one drops every number of another length, others write a number
  back as text of 12 with zeros in front, and then nobody is left or matched here. Which length the
  files on the research machine have is not verified; take it from the file and do not write it into the code.
- Names in older code that are not here, and mostly no longer at Statistics Denmark (`EFALLE`, `PNRM`, `HFPRIA`, `ATP_AAR` and others), are in `older_names.csv`.
  They are not in Datamark's files, because code that uses them stops on today's registers. To run old code as it is, let
  `datamark_old_names` write files that have them. Ten of them it does not make:
  - Rename by hand: `FAMKOEJD_NY05` in `FAIK` (`FAMEJENDOMSVURDERING`) and `FGSLKOD` in `KRIN` (`IND_FGSLKOD`).
  - Not only another name: `FGSLDTO620` and `LOSLDTO620` in `KRIN` were numbers yymmdd without leading zeros (80312 is 12 March 2008); `IND_FGSLDTO` and `IND_LOESLDTO` are dates. Leave out 1599-12-31, no date, or it becomes 991231, a day in 1999.
    Stata: `generate long losldto620 = real(string(ind_loesldto, "%tdYYNNDD")) if year(ind_loesldto) > 1600`; R: `ifelse(d > as.Date("1600-01-01"), as.numeric(format(d, "%y%m%d")), NA)`; SAS: `if year(IND_LOESLDTO) > 1600 then LOSLDTO620 = input(put(IND_LOESLDTO, yymmddn6.), 6.);`.
  - In another file: `BOPIKOM` and `OPGIKOM` of `BEF`; join `BEFADR` on `ADRESSE_ID` ("From people to dwellings" above).
  - Not the same thing, or gone: `CFALLE` in `BEF` (the partner in the C-family, which ended in 2007; `E_FAELLE_ID` is the partner in the E-family), `RESTKNT` in `REAL`, `FREMMODT` in `UDFK` and `ADRESSE` in `IDAP`.
- `TYPE` in `IDAN` is `TYPE_2008` today, and its letters mean the same. Only the value 3, the most important job outside November, is gone from 2008: such a job is `E`, and code that looks for `3` finds nobody. Choose one by hours or pay, as Statistics Denmark's history of `IDAN` says.

### Files under older names

Programs written ten years ago open `indh`, `idapall`, `personer`, `uddany` or `lpradm` and read `HFPRIA` or `PSTILL`. None of
these file names is on Statistics Denmark's list of registers today. `datamark_old_names` makes the files from Datamark's own, in a folder of your own, so
that such a program can be followed line by line. **It is for running old code here. Write new code on today's names.** Nothing is drawn: every value is copied, recoded or counted.

```
do datamark_old_names.do "C:/datamark/stata" "C:/datamark/old" "indh indk uddany" 2009 2013 both plain "" "C:/datamark/education/stata"
indh <- datamark_old("C:/datamark/stata", "indh", 2009:2013, education = "C:/datamark/education/stata")
%old_file(personer, 2008, 2018);
```

- **37 older files**: `indh`, `indk`, `formue` (`IND`); `personer`, `familie`, `fam`, `efamdata` (`BEF`); `idapall`, `idapall5`, `persondata`, `grund`
  (one row per person, joined from several registers); `uddany`, `uddaupd`, `_udd` (`UDDA`); `indupd`; `dode` (`DOD`); eight names of the patient
  register such as `lpradm` and `lpr_pop`; three with parents and children (`FTBARN`); `kvindeboern` and `fertilitet` (`FTDB`); `psykadm` and `lpsyadm` (`PSYK_ADM`); `ofre` (`KROF`); and `fui` (`FUI` and `FUI_FORSK` in one, with `K_TOTAL` added up without `-9999`); and `urte`, `urtepers`, `irte` and `irtepers` (the bank accounts, with `YEAR` and `KTO_FINAL`). **22 of today's files** with older columns behind their own.
- **Every column has a mark.** `old_columns.csv` gives the source, the years, the evidence and the address. *Documented* means that Statistics Denmark
  says it: on its list, on the page of the variable or in the history of the register. *Guessed* means anything else, also when a paper's own program
  renames the one to the other. Of the 240 different columns (and `CVRNR` of `FIRE`, documented) 110 are guessed in every file and 15 more in some. Of the 37 files only `fam` is
  documented as a file, and its column names are from code. That a program runs on a guessed column does not say that its result means the same.
- **The year of `fam` and `efamdata` is that of 1 January**: `fam2009` is made from `bef2008`. The option `date BEF` changes it.
- **No year before 2008** (`BEF`: 2007), and no `FAIN`. A column that Datamark cannot fill in a year is left out and named in the log. It is there but
  empty only where the real one ended: `PSTILL` in `IDAP` after 2007, for example, in a stack over the years.
- `HFPRIA` is counted from the state of the education table in 2015, less 12 months up to 2011. That the real column changed in 2012 is from one group's code.
  `HFFSP` is empty for seven codes (8 per cent of the people in `UDDA`) that are younger than its classification. Without the folder of education tables these columns are left out, of the yearly files and of a stack.
- What the SAS program declares as text is text in its older files too, also under an older name: `KOM` and `REG` (`BKOM`, `KOMNR`) and `PSOC_STATUS_KODE` (`JOB_P_SOCIO_KODE`). In the Stata and R versions these are numbers, as in Datamark's Stata files.
- Options: the names of updated views (`idapupd01v`), the year inside the names (`loenmv2009`; a name that would be longer than Stata's 32 letters stays as it is), months as text, and empty columns that code only drops by name (`CPRTYPE`,
  `CPRTJEK`). Datamark does not have these and does not know what is in them.
- Checked with 10,000 people: Stata and R give the same tables, and the main files were counted again from the CSV files. Of the SAS version only the SQL was run, in
  another program (`check_old_names_sas.py`). That SAS accepts it is not verified.

## Education tables

From 1.1, in `datamark-v1.2.0-education-tables.zip`, made by `education_tables.py`. A register gives an education as a
code of four digits. What it means (title, level, field, months of schooling) stands in lookup tables, which many papers' code reads from
Statistics Denmark's own folder on the research machine. These are such tables for **all** codes, made from the education register that
Statistics Denmark publishes (https://www.dst.dk/da/Statistik/dokumentation/metode/uddannelsesregistret, read on 25 December 2026; the addresses and hashes are in
`education/sources.json`). Source: Statistics Denmark, own processing; free reuse with source (https://www.dst.dk/da/presse/kildeangivelse).

| File (CSV and Stata) | Rows | What it is |
|---|---|---|
| `audd_klassifikation` | 5,656 | One row per completed education (`AUDD`): title, months (`PRIA`), main area, level, type, field, ISCED 2011, the older 8-digit code of 2015 (`AFSP1E`), `MARK`. Merge it on `HFAUDD` in `UDDA` |
| `udd_klassifikation` | 4,470 | The same for programmes (`UDD`) |
| `n_...`, `c_...` | | 66 pairs of small tables under the names that papers' code uses, for example `n_audd_pria_l1lx_k` and `n_audd_hoved_l1l5_k`; `n_` has the code as a number, `c_` as text |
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
- **Parishes, roads and neighbours** do not exist. From 1.2 there are addresses, but every one is a building of its own. `FOEDREG_KODE` holds a municipality, and everyone born before 2008 was "born"
  where they lived at the start.
- **Education.** Two made-up institutions per municipality and level, whatever the size of the municipality.
- **Moves** do not follow a job or the family: many keep the job, and relatives drift apart over the years.

Where each of these comes from, and every number set by hand, is under "Where it does not".

### Yearly rates

`datamark-v1.2.0-<size>-dashboard.csv` holds the yearly rates shown on the page (unemployment, employment,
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

The other four tests are about grades from upper secondary school (`UDG`, new in 1.2), and one passes: at 28 to 30 too many people have a grade below 5 (23 per cent of those with a higher education, published 17; 65 of those without, published 53) and too few with a higher education have 9 or more (23, published 27).
Nothing was changed because of a result.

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

The patient register is made by `patients_register.py` from what `fetch_patients.py` puts in `patients.json`. **Published**, by year, sex and age, are how many people are inpatients, outpatients and
emergency patients (StatBank tables IND03, AMB03, SKAD03); patients, admissions, bed days and visits of each of 101 groups of diagnoses (IND04, AMB04, SKAD04); the acute admissions (IND01), the reasons of emergency visits (SKAD05);
by year, the outpatient contacts (rows of `SYAM` in Statistics Denmark's list of research registers), the caesareans (Eurostat hlth_co_proc2) and the stays with a night (Eurostat hlth_co_disch1); and that 38 per cent of
deaths were in hospital in 2016 (Danish Health Data Authority). **Set by hand (STYLISED)** is nearly everything about which person it is, on which days, and which code inside a group; the list is at the top of `patients_register.py`, each choice in one place.
Who it is depends on sex, age and a weight drawn at random, and on nothing about work, money or home. What is known about a life comes first: births, deaths and their causes, tumours, medicine for diabetes. A diagnosis of pregnancy lies at a day before a birth that suits it, with every birth taken to be at term (false labour before and after 37 weeks fits the days of pregnancy in `MFR`), one of childbed within six weeks after a birth, and a lost pregnancy never near one. Codes, their days of use and the rules for empty fields are from the Danish Health Data Authority's reporting rules for
2013 and 2016 and Statistics Denmark's pages on its hospital statistics. Not verified: that a contact lies in the file of the year it ends, the form of `RECNUM`, that `V_SENGDAGE` counts a stay of one day as 1 (documented for `IANTDG`), and `C_INDM` of emergency rooms.
`V_BEHDAGE` is there and empty in every row, because the rules say it must be blank for contacts that begin after 2001.

Sources of this register: Statistics Denmark, the StatBank tables named (https://www.statistikbanken.dk/ and the name of the table) with FOLK1A and FOD, the hospital statistics in TIMES (https://www.dst.dk/da/Statistik/dokumentation/Times/sygehusbenyttelse), the key from ICD-10 to the groups
(https://dst.dk/ext/velfaerd/Emne_Syghusb_diagrp--pdf) and the list of research registers (terms: https://www.dst.dk/en/presse/kildeangivelse); Eurostat, tables hlth_co_disch1 and hlth_co_proc2 (https://ec.europa.eu/eurostat/databrowser/view/hlth_co_disch1, accessed 26 December 2026; terms:
https://ec.europa.eu/eurostat/help/copyright-notice); the Danish Health Data Authority, deaths by place (https://sundhedsdatabank.dk/behandling-og-pleje/livets-afslutning-menu/doedssted; terms: https://www.esundhed.dk/Anvendelsesvilkaar). The numbers were added up and turned into
shares; none of the sources is responsible for the result. `patients.json` has the address, terms and day of each.

The health insurance register (`SSSY`) is made by `sssy_register.py` from what `fetch_sssy.py` puts in `sssy.json`. **Published**, for every year, sex and single year of age, are how many people have each kind of contact with a general practitioner
and a service of each of 33 specialities, and how many contacts they have (StatBank tables SYGP2, SYGK2, SYGPS2, SYGKS2); by year what each kind costs (SYGU2, SYGUS2); by region the doctors out of hours, X-ray and the laboratory in Copenhagen (SYGP1 and the others); the share in insurance group 2 by municipality (SYGSIK);
the rows of general practice, the two shifts out of hours, the rows taken back and the rows with a child mark, to 2019 (Statistics Denmark's tables of the register), and the dental services by group from 2014 and the practices by municipality (Danish Health Data Authority).
**Set by hand (STYLISED)** is who it is, how contacts spread over people, how long a course of treatment lasts, the days, the clinic, and which code stands for a kind; the list is at the top of `sssy_register.py`, each choice in one place. Who it is depends on sex, age and a value drawn at random (four fifths of it for life), for the kinds that differ between
regions on the region too, and for foot therapists and the diabetes course on medicine for diabetes. **The draw reads no pay, work, benefits, income or education.** Births bring checks of the mother and the child; births and deaths limit the days.
The ages at which somebody can be referred to a psychologist for depression or anxiety are those of the law of the day (executive orders 674 of 2008, 300 of 2011, 663 of 2012 and 989 of 2019, https://www.retsinformation.dk/eli/lta/2012/663 and the like).
The service codes in `SPECIALE` are those of three lists: Statistics Denmark's codes with names (the last list is for 2007), the documentation of its statistic, and the Danish Health Data Authority's list of dental services. The fee schedules of the Danish Regions (okportal.dk) are the full source of codes, their years and fees, but state no terms of
reuse. So nothing is taken from them. **When a code ended or began** is here only where the documentation of the statistic, a table of StatBank or an executive order shows it (codes of 0106, 0107, 0120, 0211, 0311, chiropractors, foot therapists and dental examinations; `sssy.json` has the address for each). There, and where no list has a code, `SPECIALE` has the two digits of the speciality.
All other codes are used in every year, though the list is of 2007 and some have been replaced since: look up the codes of your years before you write them into a program. The codes of `YDTYP` are Statistics Denmark's too; its list has several codes with one name (`01` to `05` are all general practitioner), and here it is always the last one of the name.
Not verified: the length and ranges of `YDERNR`, which of the codes with one name `YDTYP` really uses (one paper takes `5` for general practitioners), that weeks are ISO weeks, `YDLTID` `0`, empty `SPEC80`, and **whose `PNR` stands on a row with `BARNMAK` `1`**: here it is the mother's, but the documentation of the statistic says that the person is set to unknown, so a join on these rows may find nobody in the real file.

Sources of this register: Statistics Denmark, the StatBank tables named (https://www.statistikbanken.dk/ and the name of the table) with FOLK1A and FOD, the pages on the variables (https://www.dst.dk/da/Statistik/dokumentation/Times/sygesikringsstatistik), the documentation of the statistic
(https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/laegebesoeg) and of `SPECIALE`, `YDLTID`, `YDLANT` and `BARNMAK` (https://www.dst.dk/da/TilSalg/data-til-forskning/generelt-om-data/dokumentation-af-data/hoejkvalitetsvariable/sygesikring---ydelser; terms: https://www.dst.dk/en/presse/kildeangivelse);
the Danish Health Data Authority, dental services to adults (https://sundhedsdatabank.dk/behandling-og-pleje/tandpleje-menu/voksentandplejen) and general practice (https://sundhedsdatabank.dk/sundhedsvaesenets-rammer/laeger-og-tilmeldte-patienter-i-almen-praksis-menu/laeger-og-tilmeldte-patienter-i-almen-praksis; terms:
https://www.esundhed.dk/Anvendelsesvilkaar); executive orders 1101 of 2007, 491 of 2011, 935 and 936 of 2013, 331 and 332 of 2015 and 581 of 2018 (https://www.retsinformation.dk/eli/lta/2015/331 and the like; laws and orders are not subject to copyright, https://www.retsinformation.dk/eli/lta/2023/1093, section 9), read 26 to 28 December 2026.
The numbers were added up and turned into shares; none of the sources is responsible for the result. `sssy.json` has the address, terms and day of each.
**Figures that are secret.** StatBank writes `..` where a figure would show too few people or firms. In the registers of 1.2 that is never read as 0: what the published figures leave of the published total is shared out over the secret ones (`secret_figures.py`; the division among them is STYLISED), and where the total is secret too, each `fetch_*.py` says what stands for it.
It matters for contacts with general practitioners and specialists at high ages from 2021 (`SSSY`), for the goods that clothing, shoe, oil and medicine makers trade (`UH_VARER`), a little for the hours absent of small groups of occupations (`LON`, `LONN`) and for affiliates in Africa and Oceania (`OFATS`), and hardly at all for emergency rooms (`LPR_ADM`). `check_sources.py` asks StatBank again and compares.
The homes (`ADRESSE_ID`, `BEFADR`, `BEFBOP`, `FLYT`, `BOL`) are made by `homes_register.py` from what `fetch_homes.py` puts in `homes.json`. **Who lives with whom, since when and in which municipality was there already**: the generator now writes down every home when somebody
moves into it, and that draws nothing. A household that moves gets another address, whoever joins it takes its address, whoever stays keeps it. **Whose home it is** is not drawn either: an owner's, for as long as the household lives there, if some grown-up has real estate in `IND`
(`KOEJD`) in at least half of those years, else let. **An owner's home that is left** goes, with its address and its property number, to a family that moves into an owner's home in the same municipality within a year; so a home that is sold can be followed from one owner to the next in `BEFBOP`. A home
that is let gets no second tenant (STYLISED), and an owner's home for which nobody comes is sold to somebody outside the files. **Published** are: the kind of house by municipality, tenure and household (StatBank BOL104), for student hostels and institutions also by age (BOL201); rooms and size by kind of house
and household (BOL103); owners and years of construction (BOL101); the dwellings nobody is registered in (BOL101); how many people have a co-operative home (FORMUE11, and before 2014 the rows of `FORMAND` in Statistics Denmark's list of datasets) and in which municipalities (EJERFOF1). The kind of house is drawn once, on the day the first
household moves in, and nothing that happens later changes it. **Set by hand (STYLISED)**: who buys from whom, values inside a published class, the last classes (at most 8 rooms and 250 square metres, no house before 1850), 50 as the code of all public owners, and the first and last day of an address, which are those of its people. The
tables of dwellings begin on 1 January 2010 and are used for the census of 2008. The list of choices is at the top of `homes_register.py`.
Codes are from Statistics Denmark's pages; `homes.json` has the address of each. The number of digits of `ADRESSE_ID` and `BOPIKOM` and the date for a stay that lasts are not verified. The page of `EJENDOMSNUMMER` says six digits; here it has seven, like `EJDNR` in `REAL`, so that a home and its loan can have one number.
Sources: Statistics Denmark, the StatBank tables named (https://www.statistikbanken.dk/ and the name of the table), the documentation in TIMES and the lists of research registers (terms: https://www.dst.dk/da/presse/kildeangivelse, read 27 December 2026). The numbers were added up and turned into shares; Statistics Denmark is not responsible for the result.

`check_homes.py` compares the homes of the full version with 541 published numbers that are not used to make them (people with a co-operative home by sex, age and year; sales; homes of owners by municipality; rooms of owners and tenants; people by age and kind of house; moves inside a municipality), and
`check_no_effect_homes.py` tests that nothing happens to pay, work, benefits, medicine, hospital stays and deaths around a move or a purchase. Both lists were committed before the code. **117 of 541 pass**: 72 of 360 on co-operative homes, 30 of 98 municipalities, 13 of 36 on age and kind of house, 2 of 12 on rooms, and none on sales (16), moves inside a municipality (18) and homes of owners in Denmark (1).
People with a co-operative home are far too young: of those aged 18 to 29 nearly three times as many have one as in Denmark, of those aged 45 to 84 half as many. Nothing happens around a move or a purchase: 194 of 194 numbers are inside the band.

Families and children (`FAIK`, `FTDB`, `DAGI`, `BUA`) are made by `families_register.py` from what `fetch_families.py` puts in `families.json`. **In `FAIK` and `FTDB` nothing is drawn.** `FAIK` adds up the column of `IND` that Statistics Denmark's page of each variable names, over everybody
in the family, children under 25 at home included. The others follow the rules on their pages: the family's education is that of one grown-up (highest main group, then most months, then latest; the code is a group of four digits of the older classification and not `HFAUDD`), its status is `SOCIO13` of the grown-up with
the highest income without wealth, `FAMBOLIGFORM` is 1 if the home is the owner's (as in `BOL`) and has an imputed rent, `FAMBOLIGTYPE` is the kind of house of the address in every year. `FTDB` copies `FTBARN`, `BEF` and the deaths up to 2012; twins are one mother's children born on one day or the day after.
**Day care** (`DAGI`): the chance of each kind of care is the published number of children of that age in it (StatBank PAS11, every year) over the children of that age (FOLK1A), times what is usual in the municipality (PAS11 for 2009, 2010, 2012 and 2013). **Children placed in care** (`BUA`): how many of each sex and age are in care
at the end of a year (BU03B), how many are placed anew (ANBIVS4), the legal ground (BU03B) and the kind of place by age (BU02B). Each of the two has a random stream of its own (32 and 33). **Set by hand (STYLISED)**: one random number for each child decides on day care in all years, so that a child stays where it is until its age moves it on;
institutions are made up, nearly always one of a kind in a municipality; the municipality that runs a place is the one the child lives in; everybody is fully taxable; a placement lasts at least over one New Year, and children in care at the end of 2007 began at an age that fits steady chances. The list of choices is at the top of `families_register.py`.
Sources: Statistics Denmark, the StatBank tables named (https://www.statistikbanken.dk/ and the name of the table) with PAS22, the documentation in TIMES and the education register (terms: https://www.dst.dk/da/presse/kildeangivelse, read 27 December 2026). `families.json` has the address of each page. The numbers were added up and turned into
shares; Statistics Denmark is not responsible for the result.

`check_families.py` compares them in the full version with 99 published numbers that are not used to make them (families by education, in an owner's home, and their average disposable income; family day care and kindergarten by region and in five municipalities; children in care by age and place; placements without consent), and
`check_no_effect_families.py` tests that nothing happens to the child's health or the parents' pay, work and benefits around a first year in day care or a first placement. Both were committed before the code. **66 of 99 pass**: 34 of 35 on day care, 30 of 31 on children placed in care, 2 of 33 on families (too many owners, too few with basic school only,
too little income in families with children: all faults of `IND` and `UDDA`). Nothing happens around day care or a placement: 146 of 146 numbers are inside the band.

The owners (`EJER`, `EJVK`, `EJSA`, `FORMEJER`, `FORMAND`) are made by `owners_register.py` from what `fetch_owners.py` puts in `owners.json`. **Who owns is not drawn**: in an owner's home (see above) it is the grown-ups with real estate in `IND` in at least half of the years they live there, or the one with most such years,
in equal shares, from the day they become owners until they leave. **A sale** is every time everybody has left such a home; the buyer is the household that takes it over, and if none does, `EJERFORH_EFTER_SALG` is 0. **The value of a home** is one level for all its time (the middle of what its owners have in it by their wealth, against the middle of the year)
times the price index of its kind (StatBank EJ67); the public valuation is that over the published ratio of price to valuation (EJEN88). Free trade, transfers inside a family and others have their published shares of the year, and the two last are cheaper by the published ratios (EJEN88). `FORMEJER` cuts `KOEJD` into the three parts it was
made of: the home, a holiday home (its municipality by BOL101) and other property (its kind by EJDFOE1). `FORMAND` has the published mean value of a co-operative home in the municipality and year (EJERFOF1), spread as the holders' values are (FORMUE11; before 2014 as in 2014), in equal parts for the grown-ups who live there. Random stream 34 draws the kind of transfer,
the holiday homes and other property, and the value of co-operative homes, and nothing else. **Set by hand (STYLISED)**: equal shares; deed and take-over on one day; one code of property for each published group; most transfers inside a family are between people who are not related; prices do not depend on size, and there is no haggling. The list of choices is at the top of
`owners_register.py`. Sources: Statistics Denmark, the StatBank tables named (https://www.statistikbanken.dk/ and the name of the table) and the documentation in TIMES (terms: https://www.dst.dk/da/presse/kildeangivelse, read 27 December 2026). `owners.json` has the address of each page. The numbers were turned into shares and ratios; Statistics Denmark is not responsible for the result.

`check_owners.py` compares them in the full version with 195 published numbers that are not used to make them (rows of `FORMEJER`; families with real estate and its value by region; flats among houses and flats; homes with an owner; prices, valuations and flats among sales by year; co-operative homes of single people and couples), and
`check_no_effect_owners.py` tests that nothing happens to pay, work, benefits, medicine, hospital stays and deaths around a first home or a home given up, and that a first birth makes nobody an owner. Both were committed before the code. **22 of 195 pass**: 18 of the 78 on families and flats by region, 1 of 32 on prices, 3 of 16 on flats among sales, none on rows, homes with an owner, valuations and co-operative homes. The files have the right names, codes and links; their
levels are not Denmark's. Prices are about a quarter too low and valuations a sixth, homes with an owner 55 per cent in 2008 (52 published) and 54 in 2023 (48), and in the capital region 55 per cent of families own something (41 and, in 2024, 36 published).
**The second program says FAIL: 132 of 136 numbers are inside the band.** The four outside are men's pay around a first home. Men who will own earn 18 to 21 per cent more than others in all seven years, and since pay grows with the years, the difference in kroner grows too. Against the pay of others in the same year
it does not move (20.0 per cent more in the year before, 20.6 in the year, 20.2 three years after). So compare owners with others in per cent or logarithms, not in kroner. Nothing happens around a home given up or a first birth.
Psychiatry (`PSYK_ADM`, `PSYK_DIAG`, `PSYK_PERS`) is made by `psychiatry_register.py` from what `fetch_psychiatry.py` puts in `psychiatry.json`. **Published** are how many adults and children are inpatients and outpatients, their stays and visits, by year 2009 to 2018, by age, by twelve groups of
diagnosis and by length of stay (Danish Health Data Authority); who has a contact for one of ten kinds of diagnosis in ten years, and for the first time (the same); sex by age and how often people come (StatBank AMBU002, INDL002); inpatients by sex and age and the average stay by diagnosis (Eurostat);
and the number of ward contacts a year (rows of `DRGPSYK_HEL` in Statistics Denmark's list). The Authority counts people with a diagnosis from chapter F on a medical ward too: those are in `LPR_ADM`, and **both registers together meet the published number of people**. **Set by hand (STYLISED)** are which person it is, which days, which code inside a group, how often
people come back and the second illness; the list is at the top of the program. Visits are counted as physical attendance, 0.62 of the older published number, which is what the Authority's newer figures count. The weights of the groups were set so that the ten kinds of diagnosis are met in 2018: that is a fit, not a test.
People who ever redeem medicine for the mind, and people who ever have a diagnosis from chapter F in `LPR_ADM`, are more often patients, whatever the year; nothing else in a life matters but age, sex and chance.

The birth registers (`MFR`, `MFR_NYFOEDTE`) are made by `births_register.py` from what `fetch_births.py` puts in `births.json`. Children, parents and days are copied from `FTBARN`, deliveries, caesareans, births at home (the child has `DZ381`, born outside a hospital) and bed days from `LPR_ADM`. **Published** are weight and length by year and sex to 2018 (StatBank FODV, FODL), births before 28, 32 and 37 and from 42 weeks,
smokers and births at home (Danish Health Data Authority), weeks 37 to 41 (Wu and others 2015), smoking and BMI (Hoegh and others 2020) and Apgar scores (He and others 2022). **Set by hand (STYLISED)** are the order in which light and early go together, single values inside a class, and that smoking and BMI stay with a mother.

Sources of these registers, read 27 December 2026: the Danish Health Data Authority (Sundhedsdatastyrelsen), "Udvalgte nøgletal for sygehusvæsenet og praksisområdet 2009-2018", "Psykiatriske diagnoser (2016-)", "Fødsler i Danmark 2015-2025", two news items on births at home, the documentation of the birth register and the reporting rules of 2016
(terms: https://www.esundhed.dk/Anvendelsesvilkaar); Statistics Denmark, StatBank tables AMBU002, INDL002, FODV and FODL and the list of research registers (terms: https://www.dst.dk/en/presse/kildeangivelse); Eurostat, tables hlth_co_disch1 and hlth_co_inpst (https://ec.europa.eu/eurostat/databrowser/view/hlth_co_inpst, accessed 27 December 2026;
terms: https://ec.europa.eu/eurostat/help/copyright-notice); three articles under CC BY 4.0: https://doi.org/10.1371/journal.pone.0144754, https://doi.org/10.1111/aogs.13700 and https://doi.org/10.3389/fmed.2021.796544. Every address is in `psychiatry.json` and `births.json`. The numbers were scaled and turned into shares; none of the sources is responsible for the result.

The pay statistics (`LON`, `LONN`), the key `FIDA` and `DREAM`'s months of work are made by `pay_register.py` from the jobs that are already there (`IDAN`, the months in `BFL`, `FIRM`, `BEF`, `IND`) and from what `fetch_pay.py` puts in `pay.json`. **One thing is drawn**: whether a job is paid by the hour or by a salary, by the published share
of the sector and main group of occupation (StatBank LONS20, before 2013 SLON21). **Published** are the parts of the pay (pension, payment while absent, for inconvenient hours, overtime, benefits in kind, irregular payments, holidays) by sector, main group and form of pay (the same tables), and the hours absent by sector, sex and main group (FRA020). **By Statistics Denmark's formulas** are the hours
worked, the basic pay and the pay an ordinary hour, one formula for each sector and form of pay. **Set by hand (STYLISED)**: the pay in `IDAN` is all pay but pension; 25 days of holiday; overtime is paid at half the basic pay on top; which firm is public; 2010 stands for the pay of 2008 and 2009 and 2013 for the absence before it.
In `DREAM` the job with the most pay in a month gives industry and municipality, and the degree of work is hours over 160.33, at most 1 a job, added up (the manual of STAR, the Danish Agency for Labour Market and Recruitment, version 51). Western countries are those of Statistics Denmark's definition, the United Kingdom among them; the manual's own list leaves it out.

Sources of these registers, read 28 December 2026: Statistics Denmark, StatBank tables LONS20, SLON21, FRA020 and FOLK2 (https://www.statbank.dk/ and the name of the table), the pages of the variables (https://www.dst.dk/da/Statistik/dokumentation/Times/loenstatistik), the structure of earnings (https://www.dst.dk/en/Statistik/dokumentation/documentationofstatistics/structure-of-earnings)
and the definition of western countries (https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/befolkningsfremskrivning/indhold), all CC BY 4.0 (https://www.dst.dk/en/presse/kildeangivelse); STAR, "DREAM vejledning version 51" (https://www.dst.dk/ext/36881106234/0/forskning/DREAM-Manual-Version-51--pdf; only codes and rules are taken). The numbers were turned into shares; none of the sources is responsible for the result.

The grades of upper secondary school (`UDG`, `UDGK`) are made by `leavers_register.py` from what `fetch_leavers.py` puts in `leavers.json`. **Published** are how many averages lie below 5, between 5 and 9 and from 9 on, by exam year (StatBank STATUSV6), the shares from 10, 11 and 12 on, and the means by programme and
sex (two articles of Statistics Denmark). **By law** are the scale, the subjects and levels, the weights, the bonus for extra subjects at level A and how an average comes out of the grades: 30 laws and orders from 1995 to 2017, by number and year in `leavers.json`.
**Set by hand (STYLISED)** is who has which average (a rank with weight 0.45 on the person's schooling, 0.55 on what the exams of grade 9 add to that, and chance), which optional subjects somebody has, which exams are drawn and how grades spread; the list is at the top of the program. The weight 0.45 is fitted on one table, the averages of people aged 28 to 30 in 2020 with and
without a higher education. The draw reads no pay, work, benefits or health. Every person's rows in `UDGK` give exactly `KARAKTER_UDD`; `check_education_registers.py` computes it again from the orders in code of its own.

Courses for adults (`VEUV`) are made by `courses_register.py` from what `fetch_courses.py` puts in `courses.json`. **Published** are how many people take each of 446 educations in a year, by sex and four age groups, and how much of a full year they study (StatBank VEU20; its 2025 has only half a year, so 2025 has the numbers of 2024).
**Set by hand** are the dates, the school, and which number (`UDD`) under the 8-digit code of the table: 385 of the 446 codes have several, each as likely.

Sources of these registers: Statistics Denmark, StatBank STATUSV6 and VEU20 (https://www.statistikbanken.dk/ and the name of the table), the articles https://www.dst.dk/da/Statistik/nyheder-analyser-publ/bagtal/2018/2018-06-26-karaktergennemsnittet-stiger-for-alle-grupper-af-studenter and
https://www.dst.dk/da/Statistik/nyheder-analyser-publ/bagtal/2022/2022-06-30-studenter-karaktergennemsnit, and the value sets (https://www.dst.dk/da/Statistik/dokumentation/Times/uddannelsesdata/karakterer--fag-i-gymnasiet/fag-txt and the pages beside it; terms: CC BY 4.0, https://www.dst.dk/en/presse/kildeangivelse);
laws and orders on https://www.retsinformation.dk/eli/lta/ with year and number (no copyright). Read 27 December 2026. The numbers were changed here, and Statistics Denmark is not responsible for the result.
The firms' trade (`UHDI`, `UH_VARER`) is made by `trade_register.py` from what `fetch_trade.py` puts in `trade.json`. **Published** are how many firms import and export and for how much, by industry and size (StatBank tables DKTEC1 and DKTEC01), with how many
countries (DKTEC4, DKTEC04), the kinds of goods of each industry (TEC02DK), and the goods, countries, kilograms and second units (KN8Y: the largest goods and countries, 82 per cent of all trade). Statistics Denmark's key from goods to the trade classification
SITC joins the last two. **What manufacturers export are mostly goods that their own industry makes**, by the list of industrial products of Commission Regulation (EU) 2015/1711, which names for each industry the goods of the Combined Nomenclature (`made_by` in `trade.json`; coal, oil and gas are tied by hand).
**Set by hand (STYLISED)** is which firm it is, how its value is spread over goods, countries and months, a price of its own, and that a manufacturer's next good is one of its industry with a chance of 85 per cent. The kinds of goods that clothing makers, shoe makers, refineries and medicine makers trade are secret, and the total too:
for exports the goods they make stand for them, with the value Denmark exports, for imports the kinds of all manufacturers. Weights of ships are secret for most countries and worked out from the others. The draw reads the industry, the full-time employees and the turnover of a firm, no pay.
The accounts and VAT returns (`FIRE`, `FIKS`, `MOMS`) are made by `accounts_register.py` from what `fetch_accounts.py` puts in `accounts.json`. `FIRM` gives turnover, pay, assets, fixed assets, equity, result and investment; **published** shares by industry divide them up (REGN1,
REGN2; Eurostat's structural business statistics for goods for resale and social costs; the input-output table NAIO1 for energy and rent), and the months and the purchases over sales of an industry are those of the VAT statistics (FIKS33, FIKS55, FIKS1). The formulas of the sums are Statistics
Denmark's. **Set by hand** are how far a firm lies from its industry, and the items no table divides: `LIBE`, `FMAA`, `LGL`, `UFKV`, `HLUL`, `ELUL`. Each choice is a constant at the top of the module.

Sources of these registers: Statistics Denmark, the StatBank tables named and FOLK1A (https://www.statistikbanken.dk/ and the name of the table), "Udenrigshandel og betalingsbalance, Kilder og metoder 2018", appendix 6 B (https://www.dst.dk/pubfile/28426/metode2018), the grouping of DB07 into 127 industries and the
list of research registers (terms: https://www.dst.dk/en/presse/kildeangivelse); Commission Regulation (EU) 2015/1711, read at https://www.legislation.gov.uk/eur/2015/1711 (terms: Commission Decision 2011/833/EU, reuse with the source named); Eurostat, tables sbs_na_ind_r2, sbs_na_con_r2, sbs_na_dt_r2 and sbs_na_1a_se_r2 (https://ec.europa.eu/eurostat/databrowser/view/sbs_na_ind_r2, accessed 27 December 2026; terms:
https://ec.europa.eu/eurostat/help/copyright-notice). The numbers were added up and turned into shares; neither source is responsible for the result.

What manufacturers sell and buy (`VARS`, `VARK`) is made by `sales_register.py` from what `fetch_sales.py` puts in `sales.json`. **Published** are the share of own goods in the turnover of 34 industries and its quarters (OMS6, OMS5), the sales, quantity and unit of every good (VARER1 and the yearly lists of
units), and what 12 industries buy by chapter, good, kind of packaging and service (RAAV1, RAAV, RAAV2, RAAV3). The firm's turnover, accounts and trade are given: in `VARS` a firm's goods add up to its turnover times the share of its industry, or to less where its exports of goods without a row there need the room, and it sells of each good at least the value and the quantity that it exports of it; in `VARK` goods and packaging add up to `KRHE` in `FIRE`, and
the goods it imports come first, by Statistics Denmark's key from eight to six digits. **Set by hand (STYLISED)** are which goods, among those the firm's industry makes or buys, how many (so that the rows of 2015 are those of the real files over 57), how the value is spread, and a price of the firm's own. What a firm exports of a good has the quantity of `UH_VARER`, the rest the firm's price of these exports times a factor of its own; other goods go by the published quantity per krone, and a published
one more than five times off the median of the good is replaced by that of the nearest year. A firm has one list of goods for life, but not every good has a row in every year. Random stream 49.
The survey of research (`FUI`, `FUI_FORSK`) is made by `research_register.py` from what `fetch_research.py` puts in `research.json`. **Published**, by four sizes of firm and year, are money for research by kind of cost, purchases by supplier, people and full-time years (FORSK01, FORSK02, FORSK03, FORSK05, FORSK113, FORSK114), the share of firms with research, a department for it
and purchases (releases of 2014 and 2015), the 22,000 firms of the frame and the rows of the real files. **Set by hand** are the industries and the least size of the frame, which firm does research (by size and industry, for life, never by pay), which of the smaller firms are asked, and how the money of a size is spread; wages for research are at most half of a firm's pay, and a full-time year of research costs much the same in all firms of a size. Random stream 48.
The deduction for work in the home (`INDSLUT`) is made by `deduction_register.py` from what `fetch_deduction.py` puts in `deduction.json`. **Published** is its sum per taxpayer and year (PSKAT2), and **the law** sets the ceiling of each year (15,000 kroner in 2011, 6,600 in 2023). **Set by hand** are the mean of those who have it, 60 per cent of the ceiling, and who: a leaning for life,
three times as strong for people who own their home in most years. Nobody has more than `LIGNFRDP` less `FRADRAGBES` leaves room for. Random stream 51.
People's bank accounts (`RAW_URTE_PERS`, `RAW_IRTE_PERS`) are made by `bank_accounts.py` from what `fetch_bank_accounts.py` puts in `bank_accounts.json`. **They only split what `IND` has**: per person and year balances add up to `BANKGAELD` and `BANKAKT`, interest on loans to `RUDGBANK` x `BANKGAELD` / (`BANKGAELD` + `PANTGAELD`) plus `RENTUDIO`, interest on deposits to
`QRENTIND` x `BANKAKT` / `INDESTPI`. **Published** are the share of the five largest banks and the Herfindahl index, loans for house purchase as a share of the debt, the rate by kind of loan and its deciles, the share of people behind on loans (another concept than the mark), and the rows of the real files of 2008, of which 60 per cent per inhabitant are made. **Set by hand (STYLISED)** is all the rest:
how many accounts, a second bank (25 per cent) and a change of bank (4 per cent a year), which couples have a joint account, the companies that are no banks, a centre that sends for the 15 smallest banks, corrections (2 per cent), years left (nine of ten loans that are not for a home have no end, 99), and days and times. Random stream 50.

Sources of the bank accounts, read 28 December 2026: Danmarks Nationalbank through StatBank (DNRUUPI, DNRUPPPI, MPK18), Statistics Denmark (FOLK1A, the list of datasets, and the PDF "Variabelliste - Udviklings- og Forenklingsstyrelsen" with the codes; terms: https://www.dst.dk/en/presse/kildeangivelse); European Central Bank, structural financial indicators
(https://data-api.ecb.europa.eu, series SSI.A.DK.122C.S10.X.A1.Z0Z.Z and H10, means of 2007 to 2025; terms: https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html); Eurostat, table ilc_mdes08 (terms: https://ec.europa.eu/eurostat/help/copyright-notice). The figures were processed here. The tax agency's guides were read; they state no terms, so nothing of them is stored.
Sources of the registers of goods, research and the deduction: Statistics Denmark, the StatBank tables named and FOLK1A (https://www.statbank.dk/ and the name of the table), the lists of units and the key between goods (https://www.dst.dk/kn10 and https://www.dst.dk/ext/vejledninger/IKV-varekatalog-noegle--xlsx), the releases https://www.dst.dk/da/Statistik/nyheder-analyser-publ/nyt/NytHtml?cid=19092
and https://www.dst.dk/da/Statistik/nyheder-analyser-publ/nyt/NytHtml?cid=20681, the documentation of the statistics (https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/forskning-og-udvikling-i-erhvervslivet and the pages of industriens-salg-af-varer and industriens-koeb-af-varer-og-tjenester; terms: https://www.dst.dk/en/presse/kildeangivelse, read 28 December 2026).
The ceilings are those of the Danish Tax Assessment Act, section 8 V, worked out with the regulation numbers of the Ministry of Taxation (https://svmn.dk/tal-og-metode/satser/skattehistorik/reguleringstallet-i-psl-20-en-historisk-oversigt) and compared with its report of 2021 and the tax agency's legal guide (https://info.skat.dk/data.aspx?oid=2061725); acts have no copyright.
The numbers were divided, filled in and turned into shares; Statistics Denmark is not responsible for the result.

The victims of reported crimes (`KROF`) are made by `victims_register.py`, and arrests, custody and prison terms (`KRIN`) by `imprisonment_register.py`, from what `fetch_victims_prison.py` puts in `victims.json` and `imprisonment.json`. Nothing in `KRAN`, `KRSI` or `KRAF` changes.
**Published** are, for victims, how many each kind of offence has in every year, the nine-digit offences, and how often each sex and age is a victim in periods of six years (StatBank STRAF5; who the victims of 2008, 2013, 2018, 2023 and 2025 were is left out, for the tests); for arrests, how many each kind of offence has and how many go on to
custody, from 2015 on (STRAF70; the years before use those of 2015). **By law** is the time served: two thirds of a sentence but at least two months, a partly suspended one whole, less the days in custody (criminal code, sections 38 and 86). **Set by hand (STYLISED)**: which case and which person in the municipality of the case; whose
charge leads to an arrest, how long custody lasts, the wait for prison (three months on average), and which jail or prison. No draw reads pay, work, benefits or family. Random streams 44 and 45. The list of choices is at the top of the two programs.
Sources: Statistics Denmark, StatBank STRAF5 and STRAF70 (https://www.statistikbanken.dk/ and the name of the table) and the pages with the codes (https://www.dst.dk/da/Statistik/dokumentation/Times/kriminalstatistik/ofr-ger9 and the others; terms: https://www.dst.dk/en/presse/kildeangivelse, read 28 December 2026); the criminal code,
consolidated act 1851 of 2021 (https://www.retsinformation.dk/eli/lta/2021/1851). The numbers were added up; Statistics Denmark is not responsible for the result.

The contributions to pensions (`INPI`) are made by `contributions_register.py` from what `fetch_contributions.py` puts in `contributions.json`. **Published** are how many people pay in through an employer and how many privately, and how much on average, by sex, six age groups and
year (StatBank table PENINDB1), and the yearly limits in law. **Set by hand (STYLISED)** are who it is, what part of the wage it is, and **the whole split by kind of pension**, which follows the schemes a person has in `PENSFORM`.
The cars (`DMRB`, `FORMBIL`) are made by `cars_register.py` from what `fetch_cars.py` puts in `cars.json`. **Published** are how many people of a sex and age have a car and the quartiles of its value (FORMUE11), private cars and families (BIL82, BIL710, BIL800 by
municipality), the age of cars (BIL8), their fuel by age (BIL21), and the new and used cars households buy (BIL600, BIL56). **Set by hand** are who has one, which car is sold, the days, and that a person's place among the values stays for life. The draw reads sex, age and the first municipality, nothing else.
The firms across the border (`FATI`, `IFATS`, `OFATS`) are made by `foreign_firms.py` from what `fetch_foreign_firms.py` puts in `foreign_firms.json`. **Published** are the shares of firms and of employees in foreign hands by industry (IFATSF1), the countries of the owners (Eurostat), the affiliates abroad by
country, region and industry and their employees (OFATS1, OFATS3, OFATS4), the industries of the parents (Eurostat), and that there are about 5,000 parents (the documentation of the statistics, without a year). **Set by hand** is which firm it is, by size and never by pay, and how affiliates and their employees are spread.

Sources of these registers: Statistics Denmark, the StatBank tables named and FOLK1A (https://www.statbank.dk/ and the name of the table) and the documentation of the affiliates abroad
(https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/danske-datterselskaber-i-udlandet; terms: https://www.dst.dk/en/presse/kildeangivelse); Eurostat, tables fats_g1b_08, fats_ctrl, fats_out2_r2 and fats_out_dom
(https://ec.europa.eu/eurostat/databrowser/view/fats_g1b_08, accessed 28 December 2026; terms: https://ec.europa.eu/eurostat/help/copyright-notice). The numbers were added up and turned into shares; neither source is responsible for the result. The limits for pensions are from the Danish tax agency's legal
guide (https://info.skat.dk/data.aspx?oid=2048285) and, for the years between, from the tables of the publisher Themis (https://themis.dk/synopsis/docs/Oversigt_over_beloebsgraenser_2011_2025.html).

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

- 93 sandbox variables are handled in the code in a way that shows their type; 87 are stored that way here. The other six
  (`FAMILIE_ID`, `GF_NACE_DB07`, `HOVEDKNT`, `RESTOBL`, `TERMINER`, `UDD`) are treated both ways by different papers.
- In the firms' files of 1.2 industry, legal form and, in `FIRE`, municipality are text, because a paper's code destrings them there; in `FIRM` they are numbers.
- Identifiers (`PNR`, `MOR_ID`, `FAR_ID`, `MOR1`, `FAR1`, `CVRNR`, `ARBNR`, `LBNR`) are text, as are `CIVST`, `TYPE_2008`, occupation and
  ATC codes. Municipality, country, education and industry codes are numbers, so an industry code has no leading zero.
  Not so in the firms' files of 1.2 and in `LON`, `LONN` and `DREAM`: there an industry code is text and keeps its zero (`011100`; in `FIRE` four digits, `0510`). Bring one of the two to the type of the other before you compare them.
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

- **Columns with one value** (from 1.2; a few older columns, such as `I_BEFOLKNINGEN_KODE` in `RAS`, are constant too). Some columns that papers' code names hold one value here, because Datamark has only one kind of the thing. They are in when that value is true here and documented, so that the code runs. **Nothing can be analysed with them**, and code that forgets to choose looks right here and is wrong on the real data.
  The text of each in `variables.csv` names the other values. A column whose value is not documented is not here. `check_one_value.py` checks them all.

  | Register | Column | Here |
  |---|---|---|
  | `IND` | `OMFANG`; `DSPSUM` (2008 only) | 1, fully taxable all year; 0, the scheme ended in 2003 |
  | `KRSI`, `KRIN`, `KROF` | `SIG_INRMARK`, `IND_INRMARK`, `OFR_INRMARK` | 1, a correct person number |
  | `KRIN` | `IND_UBSTRFKO`, `IND_UBSTRFLG`; `IND_OVERFKOD` | 0, as in the real files since 2007; `-`, no transfer |
  | `EJER`, `EJSA` | `EJERFORHKOD`, `EJERFORH_FOR_SALG` | 10, private people (empty for sales of 2009, before the variable began) |
  | `EJSA`, `FORMAND` | `DELSALG`; `EJENDOMTYPE` | 0, the whole property is sold; 46, co-operative dwelling |
  | `DMRB` | `KOERETOEJART`; `EJERSEKTOR` | 1, passenger car; `CPR`, a private household |
  | `INPI` | `ARBPEN13`, `PRIPEN13` | 0: index-linked schemes could be made only from 1957 to 1971 |
  | `UHDI`, `UH_VARER` | `STATISTIKKODE` | `A`, the firm's own report |
  | `LON`, `LONN` | `OPRANDEL` | 1: no job is missing, so each stands for itself |
  | `FAIK` | `FAMRESTINDK_13` | 0, because `RESUINK_13` is |
  | `FTDB` | `MADOPT` | 1, not adopted |
  | `MFR_NYFOEDTE` | `FOEDSEL`, `LEVENDEFOEDTDOEDFOEDT`, `ANTALBOERNIFOEDSLEN`, `ANTALLEVENDEFOEDTEIFOEDSLEN`, `BARNSNUMMERIFOEDSLEN`; `DOEDFOERSTEAAR_BARN` | 1: no twins, no stillbirths; empty: no child born from 2019 on dies in its first year |
  | `LPR_ADM` | `V_BEHDAGE` | empty, as the rules ask for contacts that begin after 2001 |

  `AKM` has no `OMFANG`: it holds children too, and they have other codes, which changed from year to year.
- Nobody immigrates or emigrates, so the population ages faster than Denmark's.
- Every family is its own household. Only moves between municipalities are simulated, not moves within one; in `FLYT` those inside a municipality are only the ones of people who leave their parents or a partner, about a sixth of Denmark's.
- **Two families at one address** (from 1.2): about one couple in eight is founded in the home of somebody's parents. `BEF` has them as a family and a household of their own, without a date of moving. They share the address until one of the two moves, but `ANTPERSH`, `ANTBOERNH` and `HUSTYPE` count each family alone.
  So count households by `FAMILIE_ID` here, not by `ADRESSE_ID`. A few children who go to the other parent when one dies (in 132 rows of `BEF` in the full version, 14 in the quick one) have the day of the move in `BEFBOP` and `FLYT` but an older `BOP_VFRA` in `BEF`.
- **Children live with the mother when their parents live apart**, unless the parents broke up here after 2007. Of the children under 18 whose living parents have two homes nobody lives with the father on 31 December 2007, 1.7 per cent in 2008, 5.9 in 2013 and 9.3 in 2025; published are 11.4 per cent on 1 January 2008 and 15.5 in 2026
  (StatBank BRN9). So the number of single fathers rises in `HUSTYPE`, and in `FAMTYPE` of `FAIK`, and nobody planted it. This is `BEF` of version 1.0. Do not study types of family over time.
- In the quick version one person (1 row of `BEFBOP`) has two stays at one address that follow each other day by day, because `BEF` has a day of moving in the middle of the stay. `FLYT` has no move there. Join such rows before you count stays.
- **Rooms in `BOL`** are counted to 8. Statistics Denmark's value set for `ANTAL_VAERELSER` ends with `5-`, five or more, and has `0` (no kitchen) and `UOPL` (not stated). How the real file stores them is not verified: write code that groups five and more, and that does not stop at a text.
- **`BOL` and `IND` disagree about who owns** (from 1.2). `KOEJD` goes on and off from year to year; the home does not. In about 12 of 100 homes and years somebody owns by the one and nobody by the other. In `REAL` a home has the property number of `BOL` in fewer than half of the rows, because
  a new loan gets a new number there. Do not join `BOL` with the wealth in `IND` to study wealth.
- **Owners** (from 1.2): `EJER` has only people, and only the home they live in: no companies, associations or public owners, no let homes, land or holiday homes, so `EJERFORHKOD` is 10 in every row. `FORMEJER` has holiday homes and other property, at most one of each for a person,
  and they are not in `EJER`. Nobody sells without moving out; nobody inherits; 8 per cent of the sales go to nobody in Datamark (40 in the quick version, whose municipalities are small). There are too few sales: `EJSA` has 32 per cent fewer than Denmark in 2009, 26 in 2010, 11 to 14 in 2011 to 2013 and 23 to 42 from 2014 on, by the day of takeover. (The tests count the homes that owners leave: 11 to 21 per cent too few until 2013.) Nobody under 18 buys a home. Three homes in ten have two owners. No auctions (`OVERDRAG_KD` 3). Prices follow the wealth of the owners and not the size or the place of the home, so a hedonic regression finds nothing. In Denmark public valuations were frozen for
  years; here they follow prices. In 3 per cent of its rows `FORMAND` has somebody who has a main home in `FORMEJER` in the same year.
- **Homes that are let have no history** (from 1.2): no earlier tenants, no neighbours, no blocks of flats. Nobody has an address before the one of 31 December 2007. Who moved into a student hostel at 20 and never moved again still lives there at 37, with a family if there is one: from 2009 to 2025 the people in hostels (`FAMBOLIGTYPE` 5 in `FAIK`) go from 514 to 1,515, children among them from 4 to 15 per cent and people of 30 and over from 8 to 23.
  In Denmark they grow by a third, and 3 to 4 per cent are children (StatBank BOL201). Do not study who lives in a hostel.
- **Day care and placements know nothing of the family** (from 1.2). Who is in `DAGI` follows age and municipality, who is in `BUA` age and sex. In Denmark both depend strongly on the parents' work, income, health and schooling. Here every such link is zero, so do not study
  who uses day care, who is placed, or what comes of it. Brothers and sisters are drawn apart. `BEF` keeps a child in care at home with the parents. `BUA` and `KRIN` do not know each other either: 6 sentences or stays in custody up to 2015 begin while the person, under 18 or in aftercare, is placed somewhere else, a foster family for example.
- **`DAGI` has everybody**, while the real register misses institutions, above all school care at free schools; its measures of coverage (`PCTKOM`, `PCTYD`) are not here. An institution here is "the kindergarten of the municipality", so there is nothing to learn from comparing institutions.
- **`BUA` has no youth sanction, imprisonment or remand** (`PGF` 130, 160, 170; about 1 in 100 of the children in care), because no placement here is linked to a criminal case; the one youth sanction in `KRAF` of the full version (`AFG_AFGTYP3` 118, in 2010) is not in `BUA`. The children in it are few: 672 in the full version, 73 in the quick one.
- **`FAIK` shows the flaws of `IND`.** Too many families own their home: 49, 49 and 47 per cent in 2008, 2016 and 2024 in the full version; 48, 45 and 43 are published. Of 100 families 6 have real estate in `FAMEJENDOMSVURDERING` and are no owners in `FAMBOLIGFORM`, and 2 are owners without any: the home stays an owner's while `KOEJD` goes on and off.
  **Do not study who becomes an owner or a tenant with `FAMBOLIGFORM`**: by the rule on its page an owner's family must also have an imputed rent, which goes on and off in `IND`, so 85 per cent of the 24,759 changes from one year to the next happen in families that did not move. `EJER` does not help: it picks owners partly by the real estate they have in later years (point 5 of "Two answers to who owns").
  Farmhouses are counted as detached houses in `FAMBOLIGTYPE`, and nobody is less than fully taxable, so code that takes such families out takes out nobody but children who live alone.
- `FTDB` marks as twins only children of the starting population who are born on one day or the day after by chance, as Statistics Denmark's rule says: 11 of the 20 pairs have two birthdays, so do not look for twins by equal dates. Nobody born from 2008 on has a twin.
  **Do not study the time between births in `FTDB`** (nor in `FTBARN`, below): 14 per cent of a mother's successive births are 2 to 200 days apart, which is impossible. The dates are those of `BEF` in version 1.0. Nobody is stillborn or adopted (`MADOPT` is 1 for all).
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
  code for each published group of forms. Three things nobody planted and every study of firms over time meets, here and in `FIRE` and `FIKS`, which copy them.
  **First employees**: a firm with employees has the turnover per employee of its industry, one without a turnover of its own, so turnover falls to about a fifth when a firm gets its first employee and is four times as large when it has none again.
  **Education, health and social care** (DB07 85 to 88; `FIRE` has no such firms): between 2013 and 2014 the turnover of firms in education falls from 3.9 to 0.5 billion kroner, because the published numbers behind it change, and many firms without employees are so small to 2013 that `FIKS` does not have them.
  **Accounts do not add up over time**: assets, fixed assets and equity are drawn anew each year around the firm's level, so fixed assets do not move with investment less depreciation, nor equity with the result. Do not build capital stocks, investment rates or production functions on them. A firm is known only through its workplaces and owners in the sandbox.
- Crime: who is charged and convicted is set by hand (a leaning that stays with the person, and twice the chance after a
  decision in the last two years); it does not depend on income, education or family. Sentence lengths, fines, the time
  from offence to charge to decision, and how many further charges a case has are set by hand. Every decision has one
  charge, a further charge gets the decision of its main case, appeals do not exist, and case numbers carry no
  information. Before 2020 the detailed offence code is drawn evenly among the codes of its group that Statistics
  Denmark's list does not mark as out of use; the list does not say when each code came into use. Where the published
  table gives several kinds of decision together (211 and 212, 411 to 414), they are split by hand.
- **`KRIN`: do not study work, pay or health around a stay in prison.** People here go on working and earning while they are inside, because the lives were made without prison: of 214 people in the full version whose sentence of more than nine months began before 2025, 129 have a normal wage (over 100,000 kroner) the year after. `KRAF`
  has had the same contradiction since 0.7; this register shows it day by day. And stays in hospital, births and days as a victim never fall inside, because the start of a sentence is laid so: that is no effect of prison either.
  - **The day of release is missing (1599-12-31) for every eighth sentence**, and for 170 of the 227 longer than nine months: it stands only if it came by 31 January after the year of the file. That the real files are drawn early in the next year follows from Statistics Denmark's page on `IND_FGSLDTO`; the day is ours. Take the
    length from `AFG_UBSTRFLG` in `KRAF`, as one paper's code does. An arrest that goes on to custody has 1599-12-31 too, and so has custody that goes straight on to the sentence (`IND_LOESLKOD` 5): the day stands only on the last row of a course.
  - **Too many young people and too many women serve sentences**: 8.4 per cent of the sentences begun are of people of 15 to 17 (published 2.2, StatBank STRAF47 from 2008 on) and 13.1 per cent of women (6.1). `KRAF` of version 1.0 sentences them; here all are in ordinary prisons. Do not study either.
  - **Custody can be shorter than the sentence it stands for.** A sentence served before the decision (`AFG_AFGTYP3` 115) is a stay in custody up to the decision; where the charge, a night in a hospital or a new offence lies in between it begins later, in 12 of 53 cases. The arrest is then later than the charge, so join arrests to `KRSI` by `JOURNR` and not by the date.
  - **9 long sentences have no row**, because no free time was found for them within 1,000 days, besides the 28 that never begin (a death, or after 2025). So a join of `KRAF` to `KRIN` loses a few long sentences.
  - Who is arrested follows the offence and nothing else, so 14 per cent of the arrested are women (published 10). There are 12 per cent fewer arrests than published, scaled, nearly all of them missing for driving under the influence (2220): there Denmark has more arrests than Datamark has charges, so here everybody charged with it is arrested. In 2025 there are far fewer still, because charges whose
    decision comes after 2025 are not in `KRSI`.
  - `IND_UBSTRFKO` and `IND_UBSTRFLG` are 0, as in the real files since 2007: do not look for the length there. `IND_OVERFKOD` is `-`, because nobody is moved here; the real files have a row with `X` for each transfer. Not here: `IND_GER9`, `IND_AFGIVKOD`, people who serve a fine, sentences served at home, youth sanctions, parole. `IND_LOESLKOD` is empty for sentences,
    `IND_AFGOEDTO` and `IND_AFGTYPKO` for arrests and custody; whether they are in the real files is not verified.
- `KROF`: victims.
  - **Violence by a partner cannot be studied here**: a victim is drawn by sex, age and municipality and has nothing to do with the person charged in the case. Nor are victims poorer than others, or victims again more often than chance.
  - **Do not count victims per case**: before 2020 45 per cent of the cases with a victim have more than one, up to 8 (from 2020 3 per cent), because `KRAN` has every offence of a kind as often as the others and so too few reports of the common ones. The offence of a victim follows the published numbers of the year as far as there are reports of it; a rare offence never gets more than five times its number, and 1 per cent of the victims find no case.
  - A nine-digit offence is used only in the years in which it is in Statistics Denmark's list, so codes change in 2013, 2017, 2019, 2021 and 2023 as there. Careless conduct at a birth is left out: no table says who its victim is.
  - Nobody is killed: homicide and the other offences whose victim dies are not here, because these people live on. Deaths by violence are in `DODSAASG`. `OFR_KATEGORI`, `OFR_GERKOD` and `BOPIKOM` are not here either.
  - Tests of `KROF` and `KRIN`: `check_crime.py` (72 published numbers in `tests_crime.csv`, bands fixed before the code) reads all rows a second time, with other code, against ten other registers; `check_no_effect_crime.py` looks at pay, work, benefits, medicine, hospital and deaths around a first time as a victim and a first prison term.
    With 100,000 people every rule holds and 62 of the 72 published numbers are met: 62 of 69 on who the victims are (four of the seven misses are victims of theft in 2008, who were older than in the years after), and none of the 3 on women among the arrested. All 238 numbers around the two events are inside the band.
- **Do the registers of 1.2 agree with each other?** `check_agreement.py` holds them against one another with code of its own: 57 rules on people, days, homes, families, children, jobs, firms, cars, goods, research, the deduction for work in the home and bank accounts, and all hold at both sizes. No register has anybody before birth or after death; nobody is in prison, in a hospital, in a psychiatric ward or in childbirth on one day;
  `FAIK` has the families of `BEF`, `FTDB`, `MFR` and `FTBARN` the same children and parents, `FIDA`, `LON` and `LONN` the jobs of `IDAN`, `FORMBIL` the families of the owners in `DMRB`, and an owner in `EJER` lives in the municipality of the property. What does not know each other: a course in `VEUV` can fall on a night in a hospital (1.1 per cent of the courses)
  or a stay in prison (0.2), a service in `SSSY` or a move on a day in prison (0.02 and 0.05), and a victim can be in a hospital on the day (0.1).
  Visits are looked at less strictly than stays: 174 somatic visits and 14 emergency visits fall inside a stay on a psychiatric ward, and 46 psychiatric and 134 somatic visits inside a prison sentence. That happens in life too; here it is chance. Nor do children in care (`BUA`) and prison know each other.
  `check_reviewed.py` holds 33 further rules on the finished rows that two reviews found broken in a first version. Who owns is the known exception: "Two answers to who owns" above.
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
- The patient register (`LPR_ADM`, `LPR_DIAG`, `LPR_BES`, `SYIN`, `SYHB`). Numbers here are those of the full version.
  - **Illness has no effect.** A stay in hospital changes nobody's pay, job, benefits or medicine, and code will not stop to say so. **Nor does it change survival**: apart from deaths in hospital, who lives and who dies was settled before the register was made. Of people aged 65 or more, 7 per cent die within a year of leaving
    hospital after a first heart attack and 14 per cent after a broken hip, against 6 and 9 per cent of others of their sex and age. Three rules make that gap, not the illness: people who die in hospital or of cancer are given contacts first, and stays are dealt out by calendar year, so somebody who dies in June has as many that year as others, all of them in the months before. So do not study death after a diagnosis.
  - **An event study around a stay finds nothing, and that is right.** The draw reads no pay, no work and no benefits, so people with a stay differ from others only by chance. `check_no_effect.py` compares people with their first stay in 2011 to 2018 with others of the same sex, birth year and region, from three years before to three years after, births and deaths apart:
    all 78 differences in pay, work and benefits are inside a band fixed before the build, the largest 1.5 standard errors. In Denmark people outside work are in hospital more often (StatBank INDP04); that is left out on purpose, because it would put a dip before every stay that no illness made. Two things are still there. **Births**: many first stays of women are
    births, and pay does fall after a birth here ("What is planted"), so leave out admissions for pregnancy and childbirth (`IANTF`) before you look at illness. **Deaths**: a stay can be the last, and a person's pay ends with the life.
    The files of the register are the same, byte for byte, in a build without the planted child penalty.
  - **What not to study:** the code inside one of the 101 groups, further diagnoses (type `B`), the days between contacts, days of the week and seasons, regions, education, families. The draw knows nothing about the last three. Rare diseases are far too common, because Eurostat's table joins them in large remainders that are shared out equally; those that are gone or never caught in Denmark (smallpox, cholera, plague, rabies and others) are left out.
  - **Codes have five characters here and five or more in the real files**: test the beginning of a code (`substr(c_adiag, 1, 4) == "DI21"`), not the whole of it.
  - A stay is one row per ward. 53,632 of 252,927 admissions are moves: the row before has `C_UDM` `F` and ends on the day the next one starts, sometimes in the file of the year before. 15 per cent of admissions begin and end on one day. How many ward stays are moves is not published:
    two numbers bound it between a half and all of the gap to Eurostat's count, and two thirds was chosen. Each ward is acute or planned by itself, and **the wards of a stay often have unrelated main diagnoses**: leaving out first wards for symptoms, observation or no illness, 48 per cent of moves go to another of the 101 groups. A stay joined from its wards has the diagnosis of whichever ward you pick.
  - `C_PATTYPE` `3`, the emergency room, ends with contacts that began in 2013. From 2014 an emergency visit is `2` with `C_INDM` `1`. Before 2014 `C_INDM` is empty for outpatients, and `C_KONTAARS` is empty for outpatients and for admissions without an injury; from 2014 it is empty for planned contacts.
  - **No outpatient contact goes on over New Year.** Real courses can run for years, so a real yearly file holds many contacts that began in earlier years. Taking the year from the file or from `D_INDDTO` gives the same here and not there.
  - Visits are not tied to admissions, with two exceptions: a contact for a heart attack (`DI21`, `DI22`) or a broken thigh (`DS72`) is only had by somebody admitted with one, that day or before. For every other disease follow-up without an admission is common, also where that is unlikely, so take the date of an illness from admissions only.
  - Apart from those two, no emergency visit leads to an admission; in reality many acute admissions start there. Nobody misses an appointment (`C_UDM` `7`). Injuries fall evenly over the year; other visits fall on Mondays to Fridays (all but 1 in 1,000), public holidays included.
  - `T_TUMOR` starts in 2008, so cancers found before are missing there: 64 per cent of the contacts for cancer in 2008 are of people without a tumour of that group in `T_TUMOR`, 14 per cent in 2013 and 4 in 2018. Of the 2,062 people who die of cancer in 2012 to 2018, 36 have no contact for cancer in any year.
  - Medicine: nine in ten places for diabetes go to people who redeem A10, and type 1 or 2 follows the medicine: `DE10` only for people who redeem insulin in 2008 to 2018 (four who die of it apart), `DE14` for those under 20 without any. No other disease is linked to medicine: somebody with `DJ44` need not redeem R03.
  - Births: 10,516 of the 11,335 births of 2008 to 2018 have a delivery contact, with `DZ370` as a further diagnosis. 319 births came less than 240 days after the mother's last one, a flaw of `BEF`, and give her none. No woman has twins, and no caesarean takes the womb (`DO822`). Preterm birth and low weight (`DP07`) are found in the first week and only as `DP071` and `DP073`. The codes every newborn has in the real register (weight, length, weeks) are not here, so
    birth weight is not in these files; it is in `MFR`.
  - Deaths: 4,198 people die in hospital, with the cause in `DODSAASG` as the main diagnosis if it is a code that can be one, else with a code of its group; after a cause from outside, with an injury or a poisoning that goes with it (hanging: `DT71`), by a list made by hand. Nobody who was found dead (`R989`) dies in hospital, and nobody has a visit on the day of death.
  - Rows: 1.05 contacts and 1.18 diagnoses per person in 2018, against 1.17 and 2.68 in the real files, because contacts without a visit, diagnoses of the referral and codes of the newborn are not here.
  - Tests (`check_patients.py`, `tests_lpr.csv`, bands fixed before the first build of 100,000): 8 of 38 pass (11 before secret figures of emergency patients, 0.04 per cent of them, were filled in: that drew the register anew, and of the tests near the edge of a band five were lost and two won). Of the 30 misses 20 are 2 to 12 per cent off. The others: people with one bed day in the year -17 per cent, with 5 to 9 days +18 and with 10 to 19 days +25;
    people aged 1 to 19 who are both in- and outpatients +30; diabetes as the dominant diagnosis +13, back pain -13; emergency visits for attempted suicide +37; inpatients with long higher education +55, with basic school -22, single persons -16. The draw knows nothing about education and families, and nothing about regions (-10 to +12).
    So use these files to write code, not to learn levels.
  - The files end in 2018 because the register changed in 2019 (LPR3), which is not here. Neither are hospitals, wards and specialities, hours, the referral, `C_TILDIAG`, `C_SEX`, operations and examinations, unfinished contacts (`UAF_*`) and private hospitals (`PRIV_*`). Psychiatry has files of its own (below).
- The health insurance register (`SSSY`). Numbers here are those of the full version.
  - **Use of care does not differ by income, work or education here.** In Denmark it does, much: in 2018, 28 per cent of the poorest and 68 per cent of the richest quarter of those aged 30 to 59 had contact with a dentist (StatBank SYGIND); here 53 and 55 per cent, and that small difference is age. So never use these files to study who uses care.
    The draw leaves it out on purpose: a link would put a change in pay or work around visits that no visit made. Nor is there a difference by origin, family or, for most kinds, region.
  - **A visit has no effect.** It changes nobody's pay, job, benefits or medicine, and code will not stop to say so. `check_no_effect_sssy.py` compares people with a first visit to a psychologist, a psychiatrist or a physiotherapist, or a first talk (`806101`), in 2011 to 2018 with others of the same sex, birth year and region, from three years before to three years after:
    all 351 differences in pay, work and benefits are inside a band fixed before the build, the largest 2.2 standard errors. One of the nine groups keeps births in. The files are the same, byte for byte, in a build without the planted child penalty.
  - Five links are there. **Births**: checks of pregnant women (`808110` to `808140`; none for the 537 births of 2008 to 2025 that come less than 240 days after the mother's last one, a flaw of `BEF`) and small children (`808211` to `808217`), so an event study around a first pregnancy check shows the birth and its fall in pay; mothers have no more talks and no more psychologists than others. **Deaths** end the visits; visits do not rise before. **Talks** (`806101`) follow
    the published numbers by sex and age, so more women than men have them: compare within sex and age. **A move** to another municipality brings another clinic, and one to another region changes the doctor out of hours. **Diabetes**: nine in ten places at the foot therapist for diabetics (speciality 54), and the diabetes course (`800107`, to 2014), go to people who redeem A10 in the year.
    No other illness brings a visit: not a stay in `LPR_ADM`, not a tumour, not a prescription. A visit can fall in a week in hospital, and more visits do not mean a sicker person.
  - **Courses of treatment do not stop at New Year**, but how long they last is set by hand (`LASTS` in `sssy_register.py`): on average 8 years for free physiotherapy for the chronically ill (speciality 62), riding for them (65) and foot therapists for diabetes, scars and arthritis (54, 59, 60), 4 years for 57, 58 and 64, 2 for psychiatrists (24, 26), 1 for 55, half a year
    for psychologists (63) and a quarter for the others. So 87 per cent of the patients of speciality 62 are there the year after, 63 of those of psychiatrists and 33 of those of psychologists. For foot therapists of diabetics (54) it is 67: their course rests in years without diabetes medicine, and in `LMDB` only two in three who redeem it in a year do so in the next. Do not study how long treatment lasts. For general practitioners, dentists and laboratories the people are drawn anew every year, and a value that each has for life brings many back (67 per cent at the dentist).
    Who has a first visit after years without one has few later: that is regression to the mean, not an effect.
  - **`SPECIALE` has six digits only where a source that may be reused names a code and none says that it had ended; 2.2 per cent of the rows have the two digits of the speciality alone** (which ones: `variables.csv`). `substr(speciale, 1, 2)` works on all rows, a list of six-digit codes misses these. Most kinds have one or two codes, chosen by hand: do not study codes. **Some codes stand here in years in which they had been replaced** (the list of names is of 2007, and most ends are not documented in a source that may be reused): check the codes of your years.
    `802149` (the test for mental illness) stands once a year on everybody with a talk and on nobody else. `802147`, `802148` and `804106` exist, but nothing is published on how often, so they are not here.
  - **Fees are means**: all services of a kind cost the same in a year (published expenses over contacts), a first visit as much as the next, a filling as much as a check-up. Talks, prevention and checks have the fee of a daytime consultation. The yearly basic fee of general practitioners is not in the register, so fees do not add up to all expenses of StatBank.
  - Rows: 15.0 per person in 2018 against 16.6 in the real file. A visit to a specialist is one row here with the whole fee, and laboratories have one row a year per person; the real file has more. General practice has as many as the real one.
  - `KONTAKT` `0` does not mean no visit: laboratories, X-ray before 2021 and foot therapists before June 2011 (they had no agreement) have no contacts in the published tables either. For dentists an examination or a control is a contact, cleaning and fillings are not. In 2008 preventive services (`502920`) still counted.
  - Doctors out of hours: in Midtjylland speciality `80` in all years, in Syddanmark and Sjælland mostly `83`, in Nordjylland `83` from 2016, in Hovedstaden `82` to 2013 and almost nothing after; in Sjælland almost nothing from 2023, all as in the published tables. From 2021 all have `80`: take `YDTYP` `10` (here `YDLTID` `8` and `9`, and `SPEC80` `71`, `73` and `75`, mark the same rows). Code that looks for specialities 81 to 89 misses Midtjylland, in the real files too.
  - `HONUGE` and `AFRPER` are the week and month of the visit; real bills come later, some in the next year. The days around New Year whose week belongs to the other year have no visits. No visit falls on a weekend except out of hours; public holidays are included, and there are no seasons.
  - Clinics: 361 general practices, with 26 to 471 patients in 2018 and half of them under 243; real ones have about 3,000. In that size most municipalities here would have a single practice, and clinic and municipality would be the same thing, so they were made smaller: 2 municipalities have one, 43 have two, Copenhagen has 42.
    With 10,000 people there are 196, of about 50 people. Which practice of the municipality somebody has is chance, so clinics do not differ in anything but by luck. None closes, and nobody changes clinic without moving to another municipality. Other providers have three numbers per region and speciality; a person has one for each speciality and changes it in one of ten years with a visit.
  - Ages, on the day of the service: lung function (`807113`) from 6, a talk (`806101`) from 15, the electrocardiogram (`807156`) from 18 and a smear (`802102`) from 20, set by hand. The first check of a pregnancy (`808110`) lies 6 to 10 weeks after it began by `MFR` and `MFR_NYFOEDTE`. Referrals for depression (`630211`) and anxiety (`630311`) by the law: from 18, to 37 and 28 until June 2012, anxiety to 38 until September 2019.
  - Insurance group 2: the published shares fall from 0.7 per cent in 2008 to 0.2 in 2025, so people leave it: of those in it 11 per cent are in group 1 the year after.
  - `PATTYP` is not here, because Statistics Denmark says not to use it and lists it for the older register only; two of six papers read it. Names are in small letters in the Stata files: code that writes `SPEC2` needs `rename spec2 SPEC2`. `PNR` has 10 characters, and two papers keep only 12.
  - Talks, prevention and checks together (kind 210 of the published tables) are not forced to the published number, and from 2015 there are fewer: up to 3 per cent fewer contacts than published for people of their sex and age (6 in 2025), and women of 30 to 39 have 6 to 16 per cent fewer (22 in 2025). Per head of all people the gap is 3 to 9 per cent (11 in 2025), because the mix of ages here is not Denmark's. The checks follow the births here, and what then is missing is not filled with talks. 2025 has too few checks of pregnant women, because births of 2026 are not known. Yearly fees for the chronically ill (from 2018), services for Covid-19, interpreters and tourists are not here, nor are `CPRTJEK`, `CPRTYPE`, `VERSION` and `REGISTRERINGSTID`. The files start in 2008; the real register in 2005, and `SYSI` before it.
  - Tests (`check_sssy.py`, `tests_sssy.csv`, bands fixed before the first build of 100,000): 51 of 111 pass (49 before the courses of treatment and the clinics were corrected; no band was moved and nothing was changed for a test). The draw gives the number of people for each kind of provider alone; the tests ask what it does not see. People seen by specialists or by physiotherapists, psychologists and the like, by age (a count of another authority): 22 of 36, misses 2 to 11 per cent.
    In contact with a general practitioner, a specialist or anybody, by age: 19 of 36, misses 1 to 4 per cent, the bands are narrow. By region: 2 of 10; for specialists +8 to +15 per cent in the west and -15 in Hovedstaden, because the draw knows no regions there. Any dental service by age: 5 of 14, misses 3 to 7 per cent.
    Rows by group of specialities: 2 of 13 (the share of rows with YDLANT 1, 95.8 per cent against 97.6, misses too, the rows with YDLTID 1 pass); dentists -14, physiotherapists -9 to -21, foot therapists -26, psychologists -6, specialists -49 and laboratories -95 per cent (the last two were expected), all rows together -9 in 2018 and -5 in 2024 (inside the band). How contacts spread over people is not published; the one with most has 443 in 2018, half of those with any have 7 or fewer.
    So use these files to write code, not to learn levels.
- Psychiatry (`PSYK_ADM`, `PSYK_DIAG`, `PSYK_PERS`).
  - **A contact changes nothing, and nothing leads to one in that year**: no pay, work, benefits, medicine, stay in hospital or death. In Denmark people outside work are over-represented; not here. Suicides in `DODSAASG` have no more contacts than others. Two traits are linked, for a whole life and not by date: people who ever redeem
    antipsychotics, antidepressants or ADHD medicine come about six times as often, and people with a diagnosis from chapter F in `LPR_ADM` four times. So users of such medicine are over-represented among patients, but nobody starts a medicine because of a contact, and somebody with schizophrenia need not redeem `N05A`.
  - **Published numbers of psychiatric patients count `LPR_ADM` too**: a person with alcohol poisoning on a medical ward has a diagnosis from chapter F and no row here. To compare with them, take both registers.
  - **No emergency visits** (`C_PATTYPE` `3`, contacts begun before 2014). Their number was not found in a source that can be opened; these people are among the outpatients, so there are too many of those in 2008 to 2013. Code that selects `c_pattype=3` finds nobody.
  - **`C_KONTAARS`, the reason of the contact, is not here.** No count by reason was found, and empty for everybody would be wrong: in the real file it is empty only from 2014, and required for inpatients until June 2009. Code that names it stops.
  - No self-harm and no assault (`DX60` to `DY09`): allowed as diagnoses here, but nobody publishes their number. `C_TILDIAG` holds only the substance with `DF11`, `DF15` and `DF16`. Code that looks for victims of violence in it finds none.
  - An outpatient contact can run over several years, unlike in `LPR_ADM`. All end by 2018, so courses that would go on are cut there. Contacts that ended before 2008 are not here, so "first contact" means first since 2008: a person's first row of 2008 to 2010 often is not the first.
  - How many people have had each of ten kinds of diagnosis in ten years is met for 2018, mostly within 10 per cent; how many get one of them for the first time in a year is too high for most kinds, by up to a half and more, because second illnesses are written down from the first contacts on. The total of first contacts fits.
  - **The diagnosis does not follow sex**, which counts only for whether somebody is a patient: 44 per cent of the people with an eating disorder (`DF50`) are men, 54 per cent of those with an alcohol disorder (`DF10`) women, and ADHD and autism are nearly even. In Denmark they are not. Do not study who has which illness.
  - Codes have five characters. Do not study the code inside a group (`DF32` against `DF33`), second diagnoses, days between contacts, regions, education or families.
  - Not here: hospital, ward, speciality, acute or planned, the referral, the legal terms of a stay, coercion, electroshock, staff and place of a visit.
- Births (`MFR`, `MFR_NYFOEDTE`).
  - **Weight, length, days of pregnancy and Apgar score follow nothing about the parents** (not smoking, BMI, age, income or education) and nothing later follows them. In Denmark children of smokers are small for their weeks twice as often. Smoking and BMI follow no age, income or education either. Many papers study exactly these links; here they are zero.
  - **Brothers and sisters have nothing in common**: neither weight nor weeks, and a caesarean is as likely after a caesarean (22 per cent) as after none (22). Designs with siblings find nothing.
  - **Children born much too early go home as others do**: `SENGEDAGE_BEREGNET_BARN` has a middle value of 2 days for those born before 28 weeks, where weeks or months in hospital are usual. `LPR_ADM` does not know how early a child is born beyond `DP073`. Do not study neonatal care.
  - The registers change in 2019: other names, other codes for "not stated" (empty or `99` in `MFR`, `-1` in `MFR_NYFOEDTE`), and no smoking here from then on, because its codes changed that year. Weight and length from 2019 have the distribution of 2018.
  - **No twins and no stillbirths**: no child is born with another here from 2008 on (`FTBARN` has a few pairs from before). From 2019 the columns on them hold one value each. To 2018 `LEVENDE_ELLER_DOEDFOEDT`, `FLERFOLDSFOEDSEL_BEREGNET`, `BARNSNUMMER_FLERFOLDSFOEDSEL` and `FLERFOLDSGRAVIDITET` are not here, because how the real file writes a live birth or a single one is not documented; the same goes for `ANTALDOEDFOEDTEIFOEDSLEN`. Code that names them stops.
  - Days of pregnancy are empty for 4 births in 100, because the mother's births lie too close together in `BEF`. 7 births in 100 of `MFR` have no diagnosis of the delivery: births at home, whose child has `DZ381` in `LPR_ADM`, and more often a gap of `LPR_ADM` here, whose child has `DZ380`.
  - `PARITET` counts the mother's children in `BEF`; fourth and later children are far too few. Hardly any child dies in its first year (one of 17,778 born 2008 to 2025 at 100,000 people), so `DOEDSDATO_BARN` and `ALDERVEDDOED_DAGE_BARN` are empty but for that one, and wholly empty in the quick version.
  - Not here: the mother's height and weight, head, belly and placenta, visits to midwife and doctor, the markers whose diagnoses are not documented, induction, pain relief, bleeding, tears, hospital and hour; from 2019 everything that needs hospital contacts, because `LPR_ADM` ends in 2018.
  - Tests of psychiatry and births: `check_psychiatry_births.py` (62 published numbers in `tests_psychiatry_births.csv`, bands fixed before the code, 28 of them compared with a prototype before; and 59 rules every row must keep) and `check_no_effect_psychiatry.py` (nothing happens around a first contact).
    Every rule holds at both sizes, and all 184 numbers around a first contact are inside the band. With 100,000 people 43 of the 62 published numbers are met (20 of the 34 that were compared with nothing before). **Missed:** patients by region (5 of 10; the draw knows no region: 40 per cent too many in North Jutland in 2010, 17 too few in Southern Denmark in 2018); people alive with schizophrenia (`DF20`), less than half (Denmark's number also counts people last seen before 2008; how much of the gap that is was not measured); psychiatric outpatients who are somatic outpatients in the same year (39 against 53 of 100); men with one of ten kinds of diagnosis in ten years (14 per cent too many); first contacts in all in 2016 (12 per cent too few), for psychosis too many; and fourth and later children. Children small or large for their weeks have no test, because the growth curve behind the published shares was not found in a source that can be opened.
- The pay statistics (`LON`, `LONN`).
  - **Do not compare the sectors.** `SEKTOR` is read off legal form and industry, and Datamark's firms know only municipalities: the public sector is much too small, the state smaller still, and no firm is a region (`4` does not occur; before 2013 the code list has only three sectors).
  - **Absence is flat.** `TIMFRA` is the published share of the group (own and children's sickness, accidents at work) for everybody in it, so no illness, birth or stay in hospital shows in it. The real `TIMFRA` holds paid leave after a birth, for women in private offices even filled in by age.
  - **The form of pay follows occupation and sector and nothing else.** In Denmark most people under 25 are paid by the hour; not here. Holidays, public holidays and overtime follow from it and the hours, with no draw. There are no trainees, so the young earn too much.
  - Pay and hours are those of the job in `IDAN`, so what holds there holds here: (`FORTJ_PRAE` - `PENSION_PRAE`) x `TIMPRAE` + `ATP_BELOEB` is `BREDT_LOEN_BELOEB`, to rounding. **In the version with the child penalty it is here too.** The parts of the pay are the same shares for everybody in a group: do not study bonuses, pensions or overtime.
  - **`SFG_PRAE` and `SFG_STAND`, the special holiday allowance, are filled for salaries only**, as Statistics Denmark's page says. For people paid by the hour it works out a made-up allowance to compare pay; that is in `FORTJ_STAND` here and in no column, so `FORTJ_STAND` cannot be added up from its parts for them.
  - `FUNK` is DISCO-08 in every year. The real files have an older classification (DISCOLOEN 2004) before 2010.
  - `LON` 2009 and 2010 are `LONN` under older names; in reality `LON` has a few per cent more rows. `BFER` holds pay during holidays and, for salaries, the special holiday allowance; one paper's code fills it from the allowance alone in the years of `LONN`, so what it builds jumps between 2010 and 2011.
  - `BRAFIR` and `KOMFIR` are empty for firms that are new since 2022, when `FIRM` ends, and such firms count as private. Statistics Denmark weights with `OPRANDEL` x `TIMPRAE`: write it so, although `OPRANDEL` is 1 for all here.
  - Not here: `DSEJER` (its codes are on no page), `ANSFORM`, `HGRP`, `MKOM`, `ALPOSNR`, `SEKTORKODE`, `SENR`, `PRODNR`, `FUNKKOD`, and in `LON` `NW`, `MFTJ`, `NWPENS`, `SMFTJPENS`, `MPENS`, `MPERS`, `FERIE_SH`, `DAGPGOD` and `JUBGRAT`. Not verified: the limit of 8 hours a week and the decimals.
- `FIDA`: nothing is drawn. The real file has about 1.2 rows for each of `IDAN`; what the others are is not documented. `PSTILL`, `SSTILL`, `ARBGNR`, `LBNR` and `DSKOD` ended by 2007, so code that asks for them stops, as it would on the real files of these years.
- `DREAM`.
  - **The weekly benefits (`Y_0801` and on) are not here**, because Datamark holds benefits by year and weeks would be invented. Code that asks for them stops. Never fill them with blanks: a blank week means that somebody supports himself.
  - **Do not study births or anything else by month.** A year's pay is spread evenly over the days of a job, so `GRAD` falls long before a birth, not at it, and inside a job nothing ever changes.
  - `GRAD` is a number with four decimals; how the real file stores it is not documented. `NYKOM` is a number like `KOM` in `BEF`, `ARBSTED` a text of three digits.
  - Not here: weeks and months before 2008, `KON` and `VIRKFORM` (their codes are not in the manual), `CIVILSTAND`, the unemployment insurance funds (`AK2008` ...), `INDT`, `DA_`, `MATCH_`, `VISIT_` and the dates of interviews. Nobody moves in or out of the country.
  - Tests of `LON`, `LONN`, `FIDA` and `DREAM`: `check_pay_registers.py` (74 published numbers in `tests_pay.csv`, bands fixed before the code, 28 of them compared with a prototype before, which missed 24; and 48 rules every row must keep) and `check_no_effect_pay.py` (being paid by the hour leads to nothing).
    Every rule holds at both sizes, and all 134 numbers around a new job paid by the hour are inside the band. With 100,000 people 10 of the 74 published numbers are met. **Missed:** the number of jobs in the pay statistics by 1 to 6 per cent; the lower half of the pay, which is too high (in 2015 22 per cent of private hours are paid at or below the published lower quartile and 46 at or below the median, in 2020 19 and 43), and pay an ordinary hour the same way;
    who is paid by the hour by age and sex (in 2015 34 per cent of private employees aged 20 to 24 against 58, 26 per cent of women against 19); `FIDA` has 27 to 41 per cent fewer rows than the real file, because Datamark has too few short jobs; and in `DREAM` 4 to 9 per cent too many people have a job in a month of the last quarter, while the men's hours add up to 4 to 6 per cent too few. The last two are the jobs of version 1.0.
- Grades of upper secondary school (`UDG`, `UDGK`).
  - **Grades follow the parents' education much less than in Denmark**: do not study parents and grades here. Good grades and good wages go together, because both follow the same rank in schooling; that is an association, and nobody planted an effect of grades.
  - **A quarter of the leavers come from each of the four programmes; in Denmark more than half come from stx.** A mean over all programmes must be weighted, or it is too low.
  - 932 people in the full version who brought an upper secondary education from abroad (`HF_KILDE` 3 or 9 in `UDDA`) have no row, because no Danish school reported one.
  - **Two scales.** 13 and 7 do not mix: `SKALA` changes for hf with the exams of 2007 and for the others with those of 2008, by the year the pupils started. In Denmark some have the other scale than their year (pupils under the old rules who finished in 2008, hf taken in single subjects); here nobody has.
  - One row per person in `UDG`. In the real file a person can have several, from other educations too (health and social care, eux, bachelor projects, master's theses), which are not here. Code should sort and pick.
  - Not verified: whether the real `KARAKTER_UDD` holds the bonus for extra subjects at level A. Here it does (the published means do). Statistics Denmark also keeps a result with the bonus under another name (`JUST_EKSAMENSRESULTAT_7SKALA`), which speaks against it, and the value set, which goes above 120, speaks for it.
  - `UDGK`: no published number by subject was found that may be reused, so the means of the subjects say nothing and there is no test of them. The compulsory subjects are the law's; lines of study and optional subjects are typical combinations. `NIVEAU` is empty for hf on the 13-point scale.
    Not here: the short internal exams of the introductory term from 2017 on, rows of the overall result and `INSTNR_BEVIS`, `GYM_FAG`, `COESA` and the columns `STUDYPROGRAM1` to `4`. In which year `Årskarakter ...` became `Afsluttende standpunktskarakter ...` in `TESTTYPE` is set by hand: 2020.
  - A diploma of the three-year programmes has ten exams, and from 2020 one more for each subject at level A above four, as the ministry's guide says. Nobody with the 7-point scale has less than 2.0 before bonus and rounding.
  - **Schools mean nothing**: every municipality has two for each level, Copenhagen too, and chance decides who goes where, so half of the brothers and sisters at one address go to different schools. Do not study schools, neighbours or siblings at school.
  - The school numbers `HFINSTNR`, `ALMINSTNR`, `ERHINSTNR` at the end of `UDDA` and `INSTNR` are made up like `IGINSTNR`, and empty for educations finished before the first file: code that keeps real numbers finds nobody.
- Courses for adults (`VEUV`).
  - **A course changes nothing, and nothing leads to one**: no pay, job, benefits, education in `UDDA` or health. In Denmark people out of work and with short schooling take more courses. Whoever studies who takes courses, or what they bring, finds noise here.
  - **`AFSLUTN`, how the course ended, is not here**, because no published number says how often each code occurs. Code that keeps passed courses does not stop in SAS: it takes the missing column as empty and finds that nobody passed (humlum2025 does so).
  - Danish for foreigners (`UDD` 1301, 1302, 1303 and 3319) goes to immigrants only. Nobody immigrates to Datamark, so those who learn Danish here have lived in the country since before 2008, and in the youngest groups there are too few of them in later years.
  - Use the level and the field of `UDD` (the education tables), not the number. Several numbers of one field are dealt out evenly, and a number can stand in years in which the education did not exist, because the list has no dates. Two are kept to their time: `1511` (SOF) from 2017 and `3319` (labour-market Danish) to June 2017.
  - `AKOMFANG` is a number here (5000 is half a year). Statistics Denmark's page writes `05000` and says that the leading 0 must stay, so the real one may be text: bring it to a number first. A few educations have an extent of 1, a ten-thousandth of a year, because the published full-time equivalents round to nothing.
  - Tests of `UDG`, `UDGK`, `VEUV` and the new columns of `UDDA`: `check_education_registers.py` (18 published numbers in `tests_education.csv`, bands fixed before the code; and 22 rules every row must keep) and `check_no_effect_courses.py` (nothing happens around a first course).
    Every rule holds at both sizes, and all 264 numbers around a first course are inside the band. With 100,000 people 10 of the 18 published numbers are met: the means by region (a weak test) and three of the six by the parents' education. **Missed:** leavers whose father or mother has basic school only have a mean 0.9 to 1.0 too high (three of four), and the schooling of people on courses (21 per cent have basic school against 32 in Denmark).
- The firms' trade, accounts and VAT returns (`UHDI`, `UH_VARER`, `FIRE`, `FIKS`, `MOMS`). Numbers here are those of the full version.
  - **Trade has no effect.** A firm's imports and exports change nobody's pay or job, and world demand moves a firm's exports only through the national totals of its goods, never its wages. Inside a division, size and year the firms that export pay 0.6 per cent more than others (standard error 1.1). So a
    study of trade and pay, with whatever instrument, has to find nothing here. `check_trade.py` looks at the firms that start to trade from three years before to three years after: pay, employees and turnover per employee stay inside a band fixed before the first build.
  - **Few firms.** 481 to 512 firms import and 214 to 230 export in a year, 48 and 22 in the quick version, where trade is good for running code and for nothing else. One exporter has 16 per cent of the exports of 2015 and ten have 66. A firm that trades goes on until it closes, so starts are rare (55 between 2011 and 2019 with three years before and after) and stops nearly absent; in reality many firms trade in some years only.
  - **Exports are too small**: 145 billion kroner in 17 years where the published averages give 169, imports 158 where they give 174, because no firm sells more abroad than its own turnover allows and `FIRM` has few very large firms. Before that, 13 per cent of the trade in 2015 is left out: Statistics Denmark gives it to no size of firm.
    In the real files such trade has `STATISTIKKODE` `O` (estimates, SE number 12852150) or `I` (buyers without a VAT number, 09999981). Here it is always `A`.
  - **Goods.** Without repair and installation (division 33), 94 per cent of what manufacturers export (2010, 2015 and 2021) are goods that their division of industry makes, 9 to 12 per cent of their class of four digits; exports of other goods are 2 to 3 per cent of the turnover of the firms with 10 employees or more (`check_trade_goods.py`, 13 bars fixed before the code, all reached).
    Four of these bars follow from the rule. For clothes, shoes, oil and medicine Statistics Denmark keeps the kinds of goods secret, so there the split is a guess; in imports it is one too. Printers, who export little, still export other goods only. **So do firms of division 33**, which make no goods: they have a tenth of all exports of manufacturers, and with them 84 to 85 per cent fits.
  - **Real files are longer.** One line a month for a firm, good and country is a valid form, but the real `UH_VARER` has two to eleven times as many, because it holds lines of declarations. Add up before you count or merge. The same goods and countries stay with a firm; a code that is abolished (2012, 2017, 2022) gives way to another good, not to its successor.
  - `ENHEDSKODETEKST`, `LANDETEKST`, `VARETEKST` and the other variables of `UH_VARER` without published contents are not here. `ENHEDSKODE` is `0` for goods without a second unit and empty for the others, whose codes are not published.
  - Goods bought (`KVV`, `KRHE`, `KENE`) are at least the goods a firm imports in `UHDI` and `UH_VARER`, and no more goods for resale are left (`HLUL`) than there were and were bought. Ports (522210) are not in `FIRE`, as in the real register.
  - **`FIRE` says what `FIRM` says**, in thousands of kroner: `OMS` is `GF_OMS`, `XPO` is `GF_LGAGMV`, and so on. The real registers are made apart and differ. All accounts balance. In about one row in eight pay and result leave too little of the turnover (some are more than all of it, a flaw of `FIRM`), and other income (`ADR`) is raised until
    they do: it adds up to 5 per cent of turnover, published 2 to 4. Do not study `ADR` or the firms where it is large.
  - `FIRE` has 57,825 rows in 14 years, 4 to 15 per cent too many: Statistics Denmark leaves out firms below a limit it does not publish. 30 per cent of the rows are firms without employees; `FIRM` has only their turnover, and the rest is the published share of the smallest firms. Operating income per
    person is too high: 27 to 36 per cent of the firms lie at or below the published median, because turnover per person in `FIRM` is too high.
  - Of `FIRE`'s real 130 to 150 variables 58 are here. Dividends (`UDBY`) and the source of the accounts (`JKOD`) are not, because no share of them is published; the code of two papers stops on them. `KRHE`, `KVV`, `KENE`, `DLG` and `KOMKOD2007` end in 2016, as in the real register. A firm's first year has no opening stock of its own: it is the closing one.
  - `FIKS` and `MOMS`: exports and imports are goods alone, because trade in services is not simulated; nobody files a joint return. Firms with up to 5 million kroner of sales report by half-year and those up to 50 million by quarter (to 2013 up to 1 and 15 million), as documented, and have the industry's months inside: **a month of a small firm is a formula, in the real files too**.
    `EKSPORT_3LANDE` holds the exports of goods to countries outside the EU here. The real one is box C of the VAT return, which also has goods and services sold without VAT in Denmark and to the EU: do not take it for exports outside the EU.
    That `EXPORTMV` and `IMPORT` of 2008 and 2009 are the trade outside the EU, next to `EXPORTEU` and `IMPORTEU`, is read from a paper's code. The unit of `MOMS` is taken from `FIKS`.
  - All five are made from `FIRM`. In a build without the planted child penalty `FIRM` has other firms (that was so before), so these files differ too. With another pay and everything else the same, `UHDI` and `UH_VARER` do not change by a byte.
  - Tests (`check_trade.py`, `tests_trade.csv`, bands fixed before the code): 5 of 25 pass. Firms that both import and export pass in all three years, and so does income per person in construction in 2010 and 2015. (Manufacturing in 2010 passed until the purchases had to be at least the imports; now 45.0 per cent lie at or below the median, and the band begins at 45.6.) Misses: rows of `UH_VARER` 23 to 36 per cent under those of the real files in the same form (the traders of no known size are not here), rows of `FIRE`
    4 to 15 per cent over, firms in `FIKS` 11 to 17 per cent under, and income per person. In part 1 of the program every finished file is counted again from the CSV files, with other code, and everything holds.
- Contributions to pensions, cars, and firms across the border (`INPI`, `DMRB`, `FORMBIL`, `FATI`, `IFATS`, `OFATS`). Numbers here are those of the full version.
  - **The real `DMRB` holds every vehicle, of firms too: keep `KOERETOEJART` 1 and `EJERSEKTOR` `CPR` there.** Here that changes nothing, so a program written here does not show whether you forgot it. `E_GYLDIGTIL` (how an ownership that goes on is written is not documented) and
    `STANDARDPRISDKK` (the price when new; none is published) are not here, and code that names them stops.
  - **The split of `INPI` by kind of pension is made up.** No published number was found, so do not study which kind people pay into. The totals by sex, age group and year are published ones. `PRIPEN33` has neither a published number of people nor an amount; it is not in `QPRIPEN`, and 415 to 616 people a year have it and nothing else, so for all private saving add the two. From 2014 nobody pays into a kind of scheme they do not have in `PENSFORM`: who has no lifelong pension pays no more than the limits of the others.
  - In 2010 and 2011 `ARBPEN11` repeats `ARBPEN11_2012` + `ARBPEN18` (and the same for `PRIPEN`): add up the old names or the new ones, never both.
  - **An employer's contribution is a share of the wage, so the planted child penalty shows in it.** A private one follows no wage and no event of the year, `PRIPEN33` included: it is the same part of the year's limit for life. (Schemes in `PENSFORM` come with the first wages, and a private contribution waits four years after that; in 2014, the first file, it does not.)
  - **2013 and 2014 are breaks.** In 2013 private contributors fall by 45 per cent, as published (lump-sum pensions lost their tax deduction). In 2014 `PENSFORM` begins, and from then on everybody here has a scheme there; some stop and others begin for that reason alone.
    From 2014 2.1 per cent of the employers' contributors of the published table find no person with a wage and a scheme, most of them women of 35 to 64, and are missing. The file has 40,500 rows in 2014 where the real one, scaled down, has 43,900, because too many people have both kinds of contribution.
  - The largest kind of a person's contribution is another one than the year before for 0.7 per cent at most ages and for 5.6 per cent at 65, because schemes of `PENSFORM` end at the five-year ages. A limit of the law is kept as if one could not pay in more; in real files people do.
  - **Who has a car follows sex, age and the municipality in the first file, nothing else**: no partner, child, wage or job. So couples with children have too few cars (7,030 families against 8,715 in 2018) and single people too many (10,813 against 9,723), parents do not buy one at a birth, and who moves to Copenhagen keeps the car
    (36 per cent of its families have one in 2018, published 27 in 2009). Do not study who has a car. People keep a car until the published share of their age group falls or the car is replaced; about a quarter of the cars change hands in a year.
  - The value in `FORMBIL` is the owner's place in the published values of the age group, not the value of the car in `DMRB`: a new car does not raise it, **and a car does not lose value**: the same single car is worth no less a year later in 83 of 100 cases. A few cars are worth many millions (the largest in 2009 25 million kroner), and 20 families hold 3.6 per cent of the value of that year. Use the middle, not the mean.
  - Only public and private limited companies are owned abroad (`JUR_VIRK_FORM` 60 and 80); partnerships, funds and branches, which can be in the real files, are not.
  - **An owner abroad means nothing.** Foreign-owned firms pay between 4 per cent less and 4 per cent more than others of the same section and size, by the year; nothing happens in the year of a take-over (`check_foreign_firms.py`; 61 firms, so only large effects would show). In 2008 too few employees work in them (10 per cent, published 19), from 2015 about as many as published.
    The number of firms jumps in 2015 because the real statistics changed. An owner's country does not follow the industry, and a firm once foreign-owned never comes back.
  - **`OFATS` rests on one number**: "about 5,000" parents in Denmark, without a year. That makes 90 firms here, with 200 to 260 affiliates. One firm can decide an average: do not study their size. `DS_OMSDKK` and the two costs are not here.
  - With 10,000 people 11 to 28 firms are foreign-owned and 9 have affiliates abroad: for running code only.
  - Tests (`check_pensions_cars.py`, `check_foreign_firms.py`; tables `tests_pensions_cars.csv`, `tests_foreign_firms.csv`; bands fixed before the code). `INPI`: 110 of 216 cells and 5 of 18 totals pass. `DMRB`: none of 72, `FORMBIL`: none of 11 (2 to 7 per cent too few families); that the cars would miss was said beforehand.
    `FATI` and `OFATS`: 54 of 57 pass, but the bands are wide, because a few large firms decide. Around a first car, a first private contribution, a first payment into `PRIPEN33` and a first birth, 198 numbers on pay, work, benefits, medicine, hospital, deaths, cars and contributions stay inside a band fixed beforehand.
- What manufacturers sell and buy, research in firms, and the deduction for work in the home (`VARS`, `VARK`, `FUI`, `FUI_FORSK`, `INDSLUT`). Numbers here are those of the full version.
  - **`VARS`: add up by firm, quarter and good first.** Here every firm is one unit (`FAG_NR`); a real firm can have several, and from 2021 probably a row for each kind of sale. The lines for services, resale and other turnover (`0000000011` to `0000000090`) are not here, because no page says which number is which, nor are
    `VARETYPE`, `TJENESTE_TEKST`, `SAFLBNR` and `BRANCHE_HIST_START` (what a date there looks like is not documented). So the few firms of industries that make no goods, such as repair, are missing.
  - A firm reports with 10 full-time employees in `FIRM` of the year before, as documented, or a turnover above 100 million kroner; in 2008 the employees are those of the year itself, because there is no file before it.
  - A good that a firm exports it sells for at least its export, and in at least that quantity, but **only the largest of its exports are its own goods**: small ones, and goods its industry does not make, are bought and sold again and have no row in `VARS`. Of what the firms in `VARS` export in 2015, 74 per cent has a row there.
    The goods in `VARS` and these other exports are together never more than the turnover; where they fill it, nothing is left for services or other goods sold at home. 7.6 per cent of the value in the files is of goods of which StatBank shows no sale in the year.
  - Five firms hold half of the turnover, and which goods a firm sells or buys is drawn. **Do not study the assortment of firms.** Goods come and go: in 81 of 986 pairs of years a firm sells a good in the first and not in the second, because its code ended, it was not exported, nobody in Denmark sold it, or the exports took the room. That is no product dropped. The price per unit moves more than five times from one year to the next in 26 of 3,951 cases, mostly with the published figures of the trade statistics. `MAENGDE` is in the unit in which StatBank publishes; whether the real file has that unit or that of the questionnaire (often kilograms) is not verified.
  - **`VARK` does not fit the imports: work out no purchases at home and no import shares of inputs.** Of the firm-years in `VARK` with imports of input goods, 50 of 277 import more of them than the firm buys of all goods and packaging, and single goods too are bought for less than their import. The accounts and the trade were drawn before `VARK`,
    which has to add up to the accounts; read what is left over as goods bought to be sold again, which `VARK` leaves out. In 15 of 399 firm-years the goods are more than all purchases in `FIKS`, because `KRHE` in `FIRE` already is.
  - `000100` in `VARK` (Ikke fordelte varer, goods not distributed) is a line of StatBank's table, 8 per cent of the raw materials and parts. It is no heading of the nomenclature, so a merge by the first four digits loses it.
  - `VARK`: from 2017, when `KRHE` ends, purchases keep the firm's last share of `XVA`, from 2022 of turnover. In Denmark they rise in 2023 because Statistics Denmark checked the largest firms again; here they do not.
  - **`FUI`, `FUI_FORSK`: use the weight and mind `-9999`.** It marks what was not asked (the suppliers in Denmark and abroad in 2015 to 2018, `K_ANDRE` from 2019): code that adds the columns up as they are gets nonsense, here as there. **One firm alone has 22 to 34 per cent of the money** and the largest eight together 83 to 92 per cent, so an average says nothing. A firm keeps on doing research as long as it is in the
    frame and the published share does not fall. 13 of the real 80 to 170 columns on money and people and up to 15 on suppliers are here, nothing on innovation. That a firm without research has 0 and not a blank is not verified.
    **Do not look for all large firms there.** Every firm with 100 full-time employees or 1 billion kroner is asked, but only in the industries of the frame: about half of the firms of that size in `FIRM` (33 of 63 in 2015: schools, homes for the old, hospitals, shops, hotels) are in others and never there. Statistics Denmark does not publish its list of industries; ours is set by hand.
  - **`INDSLUT`: do not study who uses the deduction.** It has to fit into `LIGNFRDP`, whose other deductions follow earnings alone here, so 32 to 35 per cent of the people, most of them 65 or older, can never have it, and 3 to 8 per cent of the users are that old. The law asks for no earnings. Home owners have it more often because they were drawn so. The ceiling was 6,600 kroner in 2023 and 50,000 in 2021: Statistics
    Denmark's page of the variable stops at 18,000. Of the real 25 columns two are here. The real file has 8 to 17 per cent more rows, children and people abroad.
  - With 10,000 people 8 to 11 firms are in `VARS`, one or two in `VARK`, and 8 to 10 are asked about research: for running code only.
  - Tests (`check_sales.py`, `check_research.py`, `check_deduction.py`, `check_no_effect_deduction.py`; bands fixed before the code). `VARS` and `VARK`: 25 of 27 pass; the bands are wide and the rows of 2015 were used to set the number of goods (set again on 29 December 2026, when a review had led to other firms and goods), so a pass says little. The money for research by industry: 6 of 12 pass, because the draw knows only sizes and four industries that lean to it: finance is too small in all three years, business services in 2015 and 2022, information in 2009.
    Rows of `INDSLUT`: none of 6, as said beforehand. Around a first deduction 134 numbers on pay, work, benefits, medicine, hospital, deaths and births stay inside a band fixed beforehand, and 36 on pay, employees and turnover around a firm's first research (few firms, so only large effects would show).
- People's bank accounts (`RAW_URTE_PERS`, `RAW_IRTE_PERS`). Numbers here are those of the full version.
  - **Do not study interest rates, spreads or the return on deposits.** `IND` holds debt and interest that were drawn apart, and the accounts only split both. Interest over debt in 2015 has a median of 2.0 per cent, the middle half goes from 0.1 to 5.7, and one in twenty has more than 181. All interest over all debt is 3.27 per cent; 4.44 is published. `RNT_FOD_PCT` has the published
    level but does not agree with interest over balance. Code on rates runs and finds noise.
  - **That each row of a joint account has half the amount is our guess.** Statistics Denmark says only "the balance of the account". If the real rows hold the whole, a sum over people counts joint accounts twice there and not here: check it on the real files before you add up. How many couples have one is set by hand; 27 per cent of the people in `IND` have one for deposits and 7 per cent one for loans.
  - **Do not study arrears, changes of bank or the opening of accounts.** The mark for arrears (`REST_MARK_KOD` 2) has the share of people who are behind on loans in a Eurostat survey, another concept, and follows nothing but having a bank loan of one's own with a balance or interest in an earlier year. Changes of bank are drawn.
  - **A jump of a balance is not an event.** In `IND` 13 to 19 per cent of the bank debtors lose all their debt from one year to the next. The accounts do not close then: the balance goes to 0.
  - **A loan of type 53 that opens or closes is mostly no home bought or sold.** It follows `LEJEV_EGEN_BOLIG` in `IND`, which goes on and off from year to year: of the people whose loan ends for that reason 94 per cent live at the same address as the year before and 40 per cent are still owners in `EJER`; of those who get one 91 per cent have not moved and 40 per cent were owners already.
    Joint accounts end with the same column too, and when a couple parts or one of them dies: in 41 per cent of the cases the two still live together at the same address. Take homes from `EJER` and couples from `BEF`.
  - **An account that is closed has a last row with the balance 0**, joint accounts too, unless its owner is no longer in `IND`. Years left (`REST_LB_AAR_ANT`) fall by one a year; after the last the loan is closed, six times in ten with money on it the year before, and a new one with another number follows at the same bank. That looks like a refinancing and is none.
  - Interest on deposits is below 0 for 35 and 43 per cent of the accounts that have any in 2021 and 2022, and above 0 for the others; the sum is above 0 in both years.
  - Everybody of 18 or more in `IND` has a loan account, used or not: 40 per cent of the people have one and no bank debt. So a row is no loan; look at the balance.
  - All interest of people without debt on 31 December (`RENTUDIO`) is on a loan from a company that is no bank, with the balance 0 and no branch: 14 per cent of the people in 2015. In the real `IND` it is "other interest", so learn nothing from this link.
  - **No bank is in `FIRM`**: its four banks have one employee between them. A join of `OP_SE_NR` with `FIRM` finds nobody, and a program that groups lenders by the firm found (faccini2026) puts them all into one. For the 15 smallest banks `OP_SE_NR` is the centre that sends their data and `IBERT_SE_NR` the bank.
  - `KTOTYPE_KOD` of the deposits has one value (13) to 2018. The other documented codes do not occur, and neither do the owner codes 1, 2, 5 and U. The real files have far more rows in some years (25 million loans in 2013, 39 in 2017, 14 in 2020), for reasons Statistics Denmark does not give; that is not copied. Accounts of firms (`RAW_URTE_VIRK`, `RAW_IRTE_VIRK`) are not here.
  - `KTOTYPE_KOD` and `REST_MARK_KOD` are text, as two papers have them and a third does not. The form of `BANKRGIST_NR`, `KTO_NR` and `REGISTMP` in the real files is not verified; here a missing branch is blank, in one project it was `08386677`.
  - Tests (`check_bank_accounts.py`, `check_no_effect_accounts.py`; table `tests_bank_accounts.csv`; bands fixed before the code). Interest over balances: 0 of 9 pass, and none was expected to. Around a first year in arrears, a new bank and a joint account 391 numbers on pay, work, benefits, medicine, hospital, debt, deaths and births stay inside a band fixed beforehand; 14 more, on debt before arrears, cannot differ by the way the people are compared.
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

Most were found after 1.0.0 was published. They are still here, because neither 1.1 nor 1.2 changes an older value. Worst first. The first twelve give wrong answers without any error message.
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

- 1.2.0: more registers, and one key. Health: the patient register, 55 files for 2008 to 2018 (`LPR_ADM`, `LPR_DIAG`, `LPR_BES`, `SYIN`, `SYHB`) with the key from diagnosis codes to groups, `diag99_icd10.csv`;
  the health insurance register, 18 files (`SSSY`), 27.5 million rows, in a zip of its own; `PSYK_ADM2019`, `PSYK_DIAG2019` and `PSYK_PERS2019`; `MFR2008` to `MFR2018` and `MFR_NYFOEDTE2025`.
  Homes: `ADRESSE_ID` at the end of `BEF`, `BEFADR`, `BEFBOP`, `FLYT` and `BOL200812`; the owners: `EJER` and `EJVK` (16 files each), `EJSA2024`, `FORMEJER` and `FORMAND` (18 files each). Families and children: `FAIK` (18 files), `FTDB2012`, `DAGI2008` to `DAGI2014` and `BUA2015`.
  Education: `UDG202609`, `UDGK202609`, `VEUV2025`, and `HFINSTNR`, `ALMINSTNR` and `ERHINSTNR` at the end of `UDDA`. Jobs and pay: `LONN2009` to `LONN2024`, `LON2008` to `LON2010`, `FIDA2008` to `FIDA2024` and `DREAM202512`, in a zip of their own (`earnings`).
  Firms, in a zip of their own (`trade`): foreign trade in goods (`UHDI`, `UH_VARER`), accounts (`FIRE`), purchases and sales in the VAT returns (`FIKS`, `MOMS`), firms owned abroad and with affiliates abroad (`FATI`, `IFATS`, `OFATS`), manufacturers' goods (`VARS`, `VARK`, 17 files each) and the survey of research (`FUI2008`, `FUI_FORSK2009` to `FUI_FORSK2024`). Contributions to pensions (`INPI`) and cars (`DMRB`, `FORMBIL`).
  The tax deduction for work in the home (`INDSLUT2011` to `INDSLUT2025`), with the income. People's bank accounts (`RAW_URTE_PERS200812` to `RAW_URTE_PERS202512`, `RAW_IRTE_PERS200812` to `RAW_IRTE_PERS202512`), 6.0 million rows, in a zip of their own (`bank-accounts`).
  Crime: victims (`KROF`), and arrests, custody and prison terms (`KRIN`), 18 files each.
  Columns with one value ("Where it does not"), 29 in 17 registers. Two of these registers are older: `SIG_INRMARK` at the end of `KRSI`, `OMFANG` and, in 2008, `DSPSUM` at the end of `IND`.
  **Every other CSV file is the same byte for byte**, `BEF`, `UDDA`, `IND` and `KRSI` once their new last columns are cut off; only `variables.csv` (1,322 more lines, 670 of them the months of `DREAM`) and `README.md` differ. The Stata files have a new data label.
  And no data, but a tool: programs that write the files under the names older code opens ("Files under older names").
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
python3 sandbox/fetch_patients.py      # the patient register: published patients, admissions, bed days and visits by diagnosis, the codes and the key to the groups (pdftotext checks the key)
python3 sandbox/fetch_sssy.py          # the health insurance register: published people, contacts and expenses, codes, dental services and practices (needs openpyxl)
python3 sandbox/fetch_homes.py         # the homes: published dwellings, who owns them, rooms, years of construction, co-operative homes; reads the pages with the codes
python3 sandbox/fetch_owners.py        # owners: price index, kinds of transfer, valuations, co-operative homes; reads the pages with the rules
python3 sandbox/fetch_families.py      # families and children: published day care, children placed in care, the groups of the education codes; reads the pages with the rules
python3 sandbox/fetch_psychiatry.py    # psychiatry: published patients, stays, visits and diagnoses (needs openpyxl and pdftotext)
python3 sandbox/fetch_births.py        # births: published weights and lengths; compares the typed numbers with their sources (needs pdftotext)
python3 sandbox/fetch_pay.py           # the pay statistics: published parts of the pay, forms of pay and absence
python3 sandbox/fetch_leavers.py       # the grades of upper secondary school: published averages, value sets, and the list of laws and orders
python3 sandbox/fetch_courses.py       # courses for adults: published participants by education, sex and age
python3 sandbox/fetch_trade.py <dir>   # foreign trade by firm, good and country (StatBank; 440 MB, kept in <dir>; pdftotext checks the key to the kinds of goods)
python3 sandbox/fetch_victims_prison.py   # victims, arrests and custody: published numbers, the nine-digit offences and the places; reads the pages with the rules
python3 sandbox/fetch_accounts.py      # accounts by industry, months of the VAT returns, energy and rent, goods for resale
python3 sandbox/fetch_sales.py         # manufacturers' goods: published sales and purchases by good, units, quarters (needs openpyxl; after fetch_trade.py and fetch_accounts.py)
python3 sandbox/fetch_research.py      # research in firms: published money, suppliers and people by size of firm
python3 sandbox/fetch_deduction.py     # the deduction for work in the home: its sum and, from the law, its ceiling
python3 sandbox/fetch_bank_accounts.py # people's bank accounts: sizes of the banks, rates, loans for house purchase, people behind on loans
python3 sandbox/fetch_experience.py    # the job variables of 1.1: published tables of experience, ATP and hiring years
python3 sandbox/fetch_income_parts.py  # the income variables of 1.1: published benefits, pensions, interest rates and deductions, and the rates of law
python3 sandbox/fetch_education.py     # the education register, for the education tables; other bytes every day, so check_education.py's row counts change with it
```

**Datamark 1.2** (100,000 people, the child penalty planted; 1.0 took 15 minutes and 5.1 GiB of memory on the machine
where it was measured, 1.2 an hour to an hour and a half and 6 GiB with other programs running):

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
U=https://github.com/Zhurt0/beautiful-danish-data/releases/download/v1.2.0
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
python3 sandbox/check_trade.py sandbox/out                                                 # the firms' trade, accounts and VAT returns: every file counted again, the tests, and that trade means nothing for pay
python3 sandbox/check_trade_goods.py sandbox/out                                           # do manufacturers export the goods of their own industry?
python3 sandbox/check_sources.py sandbox/out                                               # secret figures in the JSON files against StatBank (network), and the years of the service codes of SSSY
python3 sandbox/check_pensions_cars.py sandbox/out                                         # contributions, cars and their values: the same, and that nothing happens around a first car, a first private contribution or a first birth
python3 sandbox/check_foreign_firms.py sandbox/out                                         # firms across the border: the same, and that a foreign owner means nothing
python3 sandbox/check_sales.py sandbox/out                                                 # what manufacturers sell and buy: against the trade and the accounts, and the tests
python3 sandbox/check_research.py sandbox/out                                              # the survey of research: against the published numbers, and that research means nothing
python3 sandbox/check_deduction.py sandbox/out                                             # the deduction for work in the home; check_no_effect_deduction.py: nothing happens around a first one
python3 sandbox/check_bank_accounts.py sandbox/out                                         # people's bank accounts against IND, row by row; check_no_effect_accounts.py: nothing happens around arrears, a new bank or a joint account
python3 sandbox/check_agreement.py sandbox/out                                             # do the registers of 1.2 agree on people, homes, families, children, firms and days?
python3 sandbox/check_reviewed.py sandbox/out                                              # 33 rules on the finished rows that reviews found broken in a first version of 1.2
python3 sandbox/check_crime.py sandbox/out                                                 # victims, arrests, custody and prison: every row read again, and the tests; check_no_effect_crime.py: nothing happens around them
Rscript sandbox/check_uhdi.R sandbox/tools sandbox/out_stata sandbox/out <work>             # after tools/uhdi_from_uh_varer.do inside Stata, with 2008 2021 stack
```

The older names come from one table, `tools/old_names_spec.py`. A new register adds its lines there; then write the programs again and check them on the
10,000 build (the folder of the work files needs about 1 GB; the education tables are those of `education_tables.py`):

```
python3 sandbox/tools/make_old_names.py
do sandbox/check_old_names.do sandbox/tools sandbox/out_stata-10k <education>/stata <work>  # inside Stata: makes every file in every shape
python3 sandbox/check_old_names.py sandbox/out-10k <work> <education>/csv
Rscript sandbox/check_old_names.R sandbox/tools sandbox/out_stata-10k <education>/stata <work>
python3 sandbox/check_old_names_sas.py sandbox/out-10k <work> <education>/csv
```

The pages need five things from these builds:
`data/sandbox.json` (after `export_stata.py`), a copy of the manifest (`python3 sandbox/package.py --page-copy <folder>/manifest.json`
writes `data/datamark-manifest-<version>.json`), the check of the spread over Denmark (`geo_check.py --release` writes
`geo_release.json`), the four figures (`loop/benchmarks/run.py --published`, then `loop/benchmarks/figures.py`), and the count of
passed tests (`python3 sandbox/release_counts.py <logs of the check programs> --loads ...` writes `data/datamark-checks.json`).
`DM_OUT` in `build.py` names the version that can be downloaded: it is the one line to change on the day of a release. Until then the pages
describe the new version, say that it is not released, and link to the files of the old one; after it `build.py` stops if the five are not of one version.

Python 3.12 or later. `generate.py` needs only the standard library; the same seed gives the same files.
