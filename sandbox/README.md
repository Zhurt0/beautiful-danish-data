# DST sandbox, version 0.12.0-dev (a development build, not released)

A made-up population of 10,000 people, written out as files shaped like Statistics Denmark's research registers.
Nobody in these files exists. The point is to let you write and test code against files with the real dataset names,
variable names and codes before you sit at the research machine.

Do not use the sandbox to learn about Denmark. Results from it mean nothing.

## What is in the zip

| Files | Register | Rows |
|---|---|---|
| `BEF200712.csv` ... `BEF202512.csv` | Population, everyone living in the sandbox on 31 December | one per person |
| `UDDA200809.csv` ... `UDDA202509.csv` | Highest completed education on 30 September | one per person with an education |
| `IND200812.csv` ... `IND202512.csv` | Income in the calendar year and wealth on 31 December, people aged 15 or more | one per person |
| `IDAN2008.csv` ... `IDAN2024.csv` | Jobs held in the year | one per job |
| `IDAS2008.csv` ... `IDAS2023.csv` | Workplaces with employees in November | one per workplace |
| `IDAP2008.csv` ... `IDAP2024.csv` | Share of the year unemployed, gross and net; sex, age in November and the year's wages | one per person |
| `AKM200812.csv` ... `AKM202512.csv` | Labour-market status, occupation and industry | one per person |
| `LMDB200812.csv` ... `LMDB202512.csv` | Prescriptions redeemed at a pharmacy | one per prescription |
| `DOD2025.csv` | Deaths 2008 to 2025 | one per death |
| `RAS200811.csv` ... `RAS202411.csv` | Labour-market status at the end of November | one per person for the main status, plus one per further job |
| `BFL200812.csv` ... `BFL202512.csv` | Employee jobs month by month | one per job and calendar month |
| `FIRM2008.csv` ... `FIRM2022.csv` | Firms | one per firm |
| `KRSI200812.csv` ... `KRSI202512.csv` | Charges | one per charge |
| `KRAN200812.csv` ... `KRAN202512.csv` | Reported offences, with or without a charge; no person identifier | one per police report |
| `KRAF200812.csv` ... `KRAF202512.csv` | Decisions in criminal cases | one per decision |
| `KRKO200812.csv` ... `KRKO202512.csv` | Further charges decided with a main case | one per further charge |
| `REAL2012.csv` ... `REAL2025.csv` | Mortgage-credit loans | one per borrower and loan |
| `T_TUMOR2025.csv` | The cancer register: tumours diagnosed 2008 to 2025 | one per tumour |
| `UDFK202607.csv` | Grades in primary and lower secondary school, school years 2007/2008 to 2024/2025 | one per pupil, school year, exam and kind of assessment |
| `PENSFORM2014.csv` ... `PENSFORM2025.csv` | Pension wealth on 31 December, people aged 18 or more | one per pension scheme of a person at a provider |
| `variables.csv` | Every variable, Statistics Denmark's label and what the sandbox puts there | |
| `hfaudd_levels.csv`, `kom.csv` | Level of each education code; municipality names, regions and groups of municipalities | |

`KRAN` has no person in it: a row is a police report, and `JOURNR` links it to `KRSI` and `KRAF`.
Comma-separated, one header row, dates as `YYYY-MM-DD`, empty field for missing. `PNR` links everything else.

Every register comes as one file per year, as at Statistics Denmark. What differs is what a row covers: a person or
a firm for the year (`BEF`, `IND`, `AKM`, `IDAP`, `UDDA`, `FIRM`), a job or a loan for the year (`IDAN`, `REAL`), a
person's status at the end of November (`RAS`), a job in one calendar month (`BFL`), or a dated event (`LMDB`, `DOD`,
`KRSI`, `KRAF`, `KRAN`, `T_TUMOR`), a grade (`UDFK`), or a pension scheme at the end of the year (`PENSFORM`). In the real registers `BEF` also comes quarterly; the sandbox writes only the file for
December. `DOD`, `T_TUMOR` and `UDFK` are one file for all years. `UDFK202607` is the name of the real file at the end of 2026;
it changes with every delivery, so write it in one place in the code (in Stata the file is `udfk2026.dta`). The real cancer table is `t_tumor`, with no year in its name.
`RAS`, `BFL`, `KRSI`, `KRAF`, `KRKO`, `REAL`, `T_TUMOR`, `UDFK` and `PENSFORM` have more than one row per person in a file.
`PENSFORM` starts in 2014, the first year of the real register; there is no file for 2008 to 2013. Its three bonus
amounts (`ANDAKKRGUBLB`, `ANDKOLBONUSBLB`, `ANDSAEBONUSBLB`) are given per contract and repeated on every row of the
contract, as in the real register: count them once per `PF_KTRAKNR_DST` and year, or use `PF_BONUS_DST` and `PF_FORMUE`, which can be summed.
`PNR`, `PF_KTRAKNR_DST` and `CPSSKATKOD` identify a row within one year's file; when the files are stacked the year (`INDKAAR`) is needed too.

The Stata download holds the same content as `.dta` files, shaped the way most replication code expects: variable
names in lower case, one file per register and year named `bef2008.dta`, `ind2008.dta` and so on, dates as Stata
daily dates, and text or numbers as described under "Checked against real code".

## Urban and rural

`kom.csv` (`kom.dta`) gives each municipality's group in Statistics Denmark's classification of municipalities
(`KOMGRP`: 1 capital, 2 metropolitan, 3 provincial, 4 commuter, 5 rural). Merge it on `KOM` to split anything into urban
and rural. People with more education and higher earnings potential lean towards the groups where education and incomes
are higher. Employment at the end of November and unemployment follow the published rates of each group and each region.

From the development version 0.12.0 people are placed municipality by municipality (`where.py`): each of the 98
municipalities gets its published share of every five-year age band in every year (FOLK1A), a household that moves
goes where the published moves from its municipality go, for its age band (FLY66), all moves between municipalities
together follow the published rate by sex and age (FLY), and immigrants and descendants live where the published ones
do (FOLK1C). A new workplace goes to the municipality that is furthest below its published share of jobs, and somebody
who looks for a job draws the municipality of work from the published home-to-work table of the year, from the row of
the municipality they live in (PEND100; `work_geo.py`). All of these tables are in `geography.json`
(`fetch_geography.py`, with each table's address and date). How close the result is to Denmark is measured by
`geo_check.py` against bands fixed in advance (`GEO_TESTS.md`); every result, pass or miss, is in `GEO_RESULTS.md`.
`files/sandbox/dst-sandbox-v0.12.0-dev-dashboard.csv` holds the yearly rates shown on the page (unemployment, employment,
income, births, deaths, marriages, age and education), for the sandbox and for Denmark, by group and by region.

## How it is made

`generate.py` starts from Denmark's population on 1 January 2008 by sex, age and marital status, scaled to 10,000
people, and then simulates each year to 2025. People die, are born, move in together, marry, divorce, leave their
parents' home, move between municipalities, finish school, earn incomes, hold jobs and are out of work.

The rates come from published StatBank tables only, downloaded by `fetch_calibration.py` into `calibration.json`:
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

The cancer register (`T_TUMOR`) is not one of Statistics Denmark's registers: it belongs to the Danish Health Data
Authority. `cancer_register.py` makes it from three public files of the authority, read by `fetch_cancer.py` into
`cancer.json`: its documentation of the table `t_tumor` (variables, code lists and the ICD-10 codes in use, with the
dates each code is valid) and its yearly reports "Nye kræfttilfælde i Danmark" for 2016 and 2024 (new cases by sex,
group of cancers and year, 2007 to 2024, by age for 2024, and by primary site, with each site's ICD-10 codes).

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

- 50 sandbox variables are handled in the code in a way that shows their type; 48 are stored that way here.
  `FAMILIE_ID` and `UDD` are treated as text by some papers and as numbers by others; they are numbers here.
- Identifiers (`PNR`, `MOR_ID`, `FAR_ID`, `CVRNR`, `ARBNR`, `LBNR`) are text, as are `CIVST`, `TYPE_2008`, occupation and
  ATC codes. Municipality, country, education and industry codes are numbers, so an industry code has no leading zero.
- 769 of the 800 Stata files in the packages write variable names in lower case, and most build file names from the
  register and the year. The Stata download follows both.
- The code tests for a few values the sandbox never has: `CIVST` P, L and O (registered partnerships) and `TYPE_2008` A
  (employers).

This is a check of names, types and values. No package's code has been run on the sandbox.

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
- `KRAN` has the share of reports with a charge that follows from the sandbox's decisions (about one in five), not
  the published one (about one in three). It is lower still in 2025, because charges decided after 2025 are not in the
  sandbox. For some rare offences the charges alone are more than the published number of reports, scaled; they all
  stay. `ANM_UNGKRIM`, the real register's second sign of a charge, and `ANM_GER9`, `ANM_KORINHK`, the times of day and
  the weekdays are left out.
- The old income names are equal to the new ones wherever the difference lies in items the sandbox does not have
  (business interest, the green cheque, share income, tax-free income); `RESUINK_13` is always 0.
- Institutions of education (`IGINSTNR`) and places of birth registration (`FOEDREG_KODE`) are made up: there is no
  institution register and there are no parishes. An institution has the students of one level in one municipality.
- The published wealth table starts in 2014. Wealth in 2008 to 2013 is the 2014 distribution scaled by average
  disposable income. Real estate follows published market values, not the public valuation of the real `KOEJD`.
- A few hundred people have imputed rent but no property, or the reverse, because the income and wealth tables count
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
- Where people work: people keep their job when they move home; only a first job, a change of workplace and a closed
  workplace draw from the home-to-work table. So the share who work outside the home municipality, and across a region
  border, drifts above the published one after 2008 (the numbers are in `GEO_RESULTS.md`). A job knows no distance
  beyond the published table. An industry has no map: the industry of a workplace is drawn for the country. A second
  job is at any workplace in the country. Work outside Denmark is left out. Most pairs of a home and a work
  municipality are empty in any year: do not use pair flows. A municipality is drawn only if it has a free place, so
  people who live where the table sends more workers than there are places work outside a little more often than the
  table says. A workplace of 100 or more that opens after 2008 can put its municipality above its share of jobs for a
  few years. Set by hand: a workplace of 100 or more is opened when half a published average one is missing, and is
  not cut below half an average one.
- Who is without a job at the end of November is a guess: people unemployed for more of the year and people who earned
  less than a year's pay come first. Their days and hours in the job are cut to fit; there are no dated spells.
- Unemployment is laid over incomes that were drawn first. Who is unemployed is a guess: people with public transfers
  and less than a full year's wages, more often those unemployed the year before. Benefit amounts are not modelled,
  there are no dated spells, and time in activation is given to a random part of the unemployed.
- Where people live: incomes do not depend on the place itself, only on who settles there. Children change
  municipality more often than the published rate for their age, because they follow the adults. A move never knows
  the job, the school or the family it leaves. The table of moves between municipalities is a sum over several years,
  so the fall from 2008 to 2025 in the share of moves that cross a region border is not followed. Nobody immigrates, so
  the share of immigrants and descendants is below Denmark's and falls; only where they live is steered. A small
  municipality has very few people (the fewest are printed in `GEO_RESULTS.md`): use it to test that code runs, a
  number computed for it means nothing. Nobody lives on Christiansø, which is in no municipality.
- Set by hand in where people live (`where.py`, each marked STYLISED there): two strengths, 1.2 and 6.5, so that
  education and income differ between the groups of municipalities about as much as in the published tables; a
  municipality that is short of people of a household's ages is more likely to be chosen, by e for every "scale" it is
  short, a scale being 0.5 times the square root of the people the cell should have and at least 1 person, and no
  shortage counts for more than 3 scales; a move draws its region first, and the first scale of a region's shortage
  does not count; of the people a municipality has too many of, half are asked to leave in the year's draw; the pull of
  immigrants and descendants towards the municipalities where they are common is proportional (power 1); a partner in
  the same municipality is 3 times as likely as one in the nearest other municipality; no household's chance of moving
  in the yearly draw is above 0.9; 45% of those who leave home and 25% of those who break up go to another
  municipality. Choices with no number: the yearly draw is per household, the destination follows the age band of the
  identifying person, and the region is drawn before the group of municipalities.
- Numbers of the quick and the full size: a build of up to 10,000 at the start gives personal numbers whose third
  digit is 0 and family numbers that start with 1; a larger build gives 1 to 9 and 2 to 9. The two sizes are different
  people: never combine them. Workplace, firm, pension contract, loan, property and case numbers are not kept apart in
  this way and can occur in both.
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
  times for people under 60 in the first version checked), because the amount follows the age group's published average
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
- Industry codes: jobs are spread over DB07's 19 sections as in the published table of employees; within a section
  every industry code is equally likely, so small industries have too many jobs and large ones too few. A workplace
  keeps its industry, and one large workplace is several per cent of a small town's jobs, so a section can lie two or
  three percentage points from its published share: education does in the published town.
- Large workplaces: about 31% of jobs are at workplaces with 100 or more jobs, against 36% in Denmark, on average over
  towns built with other seeds. The published town of 0.6 happened to lie at 35%.
- Many variables of the real registers are missing, and so are all other registers.

## What decides the next variables

`index_packages.py` reads the replication packages of papers on the site (kept elsewhere, never unpacked or run) and
matches the words in their code against Statistics Denmark's variable lists (`dst_variables.json`, downloaded by
`fetch_dst_variables.py`). The result, `usage.json`, says which paper's code names which register and which of its
variables. Version 0.2 added the wealth variables, the old income names and a few population and education variables
because that table showed papers use them most. Version 0.8 added the variables that the code of five papers asks
for and does not find (`sandbox/loop/gaps.csv`), where the variable is in Statistics Denmark's list for 2008 or later.

## Versions

- 0.12.0-dev (development, not released): the new geography described under "Urban and rural". Every file changed.
  Also: a property number (`EJDNR` in `REAL`) no longer belongs to two loans; the cancer register finds the person of a
  tumour by trial instead of a walk through everyone, with the same chances; the size is set with `DATAMARK_N`. With
  the planted effect switched off the files are no longer those of 0.11.1 (`GEO_NOTE.md`).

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
python3 sandbox/generate.py            # writes sandbox/out/, files/sandbox/dst-sandbox-v0.12.0-dev.zip and data/sandbox.json
python3 sandbox/export_stata.py        # writes the Stata files and files/sandbox/dst-sandbox-v0.12.0-dev-stata.zip (needs pandas)
```

Python 3.12 or later. `generate.py` needs only the standard library; the same seed gives the same files.
