# DST sandbox, version 0.6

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
| `IDAP2008.csv` ... `IDAP2024.csv` | Share of the year unemployed, gross and net | one per person |
| `AKM200812.csv` ... `AKM202512.csv` | Labour-market status, occupation and industry | one per person |
| `LMDB200812.csv` ... `LMDB202512.csv` | Prescriptions redeemed at a pharmacy | one per prescription |
| `DOD2025.csv` | Deaths 2008 to 2025 | one per death |
| `variables.csv` | Every variable, Statistics Denmark's label and what the sandbox puts there | |
| `hfaudd_levels.csv`, `kom.csv` | Level of each education code; municipality names, regions and groups of municipalities | |

Comma-separated, one header row, dates as `YYYY-MM-DD`, empty field for missing. `PNR` links everything.

The Stata download holds the same content as `.dta` files, shaped the way most replication code expects: variable
names in lower case, one file per register and year named `bef2008.dta`, `ind2008.dta` and so on, dates as Stata
daily dates, and text or numbers as described under "Checked against real code".

## Urban and rural

`kom.csv` (`kom.dta`) gives each municipality's group in Statistics Denmark's classification of municipalities
(`KOMGRP`: 1 capital, 2 metropolitan, 3 provincial, 4 commuter, 5 rural). Merge it on `KOM` to split anything into urban
and rural. People settle so that each five-year age group is spread over the five groups as in the published population
table for the year, and people with more education and higher earnings potential lean towards the groups where
education and incomes are higher. Regions (`REG`) are not steered directly, only through the municipalities. Employment
at the end of November and unemployment follow the published rates of each group and each region.
`files/sandbox/dst-sandbox-v0.6-dashboard.csv` holds the yearly rates shown on the page (unemployment, employment,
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
- The published wealth table starts in 2014. Wealth in 2008 to 2013 is the 2014 distribution scaled by average
  disposable income. Real estate follows published market values, not the public valuation of the real `KOEJD`.
- A few hundred people have imputed rent but no property, or the reverse, because the income and wealth tables count
  home owners differently and the sandbox matches each table.
- Old income names equal the `_13` variables. Nobody changes citizenship. The code of an education in progress is the
  code the finished education will get.
- The following have no published table behind them and are set by hand: how many young adults live with their
  parents and when they leave; when couples move in together and move apart; that births are more likely in couples
  and second children more likely than fourth; how strongly schooling and earnings run in families; the typical age
  at each education step; the mix of programmes within an education level; how a person's income rank moves from year
  to year; that students earn little and receive grants, that a birth brings a year of leave, and that people who
  worked last year mostly work this year; the shape of the tax
  function.
- Jobs and firms: no hours table behind the paid hours, and no link between a person's occupation and the industry of
  the workplace. Workplaces are placed by population, and people prefer one in their own municipality. Firms have no
  accounts.
- Who is without a job at the end of November is a guess: people unemployed for more of the year and people who earned
  less than a year's pay come first. Their days and hours in the job are cut to fit; there are no dated spells.
- Unemployment is laid over incomes that were drawn first. Who is unemployed is a guess: people with public transfers
  and less than a full year's wages, more often those unemployed the year before. Benefit amounts are not modelled,
  there are no dated spells, and time in activation is given to a random part of the unemployed.
- Where people live: incomes do not depend on the place itself, only on who settles there. Two strengths were set by
  hand so that education and income differ between the groups of municipalities about as much as in the published
  tables. Within a group a municipality is drawn by its size in 2008. Nobody lives on Christiansø, which is in no group.
- Set by hand in the jobs part: the kind of work that goes with each education level, how often people change
  workplace, how often workplaces close, the share with a second job, the ratio of pay per paid hour to earnings per
  hour worked, the status of people under 60 who live on transfers, and when a larger workplace belongs to an
  existing firm.
- Prescriptions: only nine variables; no product number, price or patient payment. The published table starts in
  2020, so earlier years use the 2020 rates. Within a type of medicine every drug is equally likely, and prescriptions
  are not linked to illness or income.
- Set by hand for prescriptions: that four in five people keep their place from year to year, that a person mostly
  gets the same drug again, and the number of packages.
- Many variables of the real registers are missing, and so are all other registers.

## What decides the next variables

`index_packages.py` reads the replication packages of papers on the site (kept elsewhere, never unpacked or run) and
matches the words in their code against Statistics Denmark's variable lists (`dst_variables.json`, downloaded by
`fetch_dst_variables.py`). The result, `usage.json`, says which paper's code names which register and which of its
variables. Version 0.2 added the wealth variables, the old income names and a few population and education variables
because that table showed papers use them most.

## Versions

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
python3 sandbox/generate.py            # writes sandbox/out/, files/sandbox/dst-sandbox-v0.6.zip and data/sandbox.json
python3 sandbox/export_stata.py        # writes the Stata files and files/sandbox/dst-sandbox-v0.6-stata.zip (needs pandas)
```

Python 3.12 or later. `generate.py` needs only the standard library; the same seed gives the same files.
