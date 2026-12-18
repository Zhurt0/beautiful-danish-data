# DST sandbox, version 0.2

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
| `DOD2025.csv` | Deaths 2008 to 2025 | one per death |
| `variables.csv` | Every variable, Statistics Denmark's label and what the sandbox puts there | |
| `hfaudd_levels.csv`, `kom.csv` | Level of each education code; municipality names and regions | |

Comma-separated, one header row, dates as `YYYY-MM-DD`, empty field for missing. `PNR` links everything.

## How it is made

`generate.py` starts from Denmark's population on 1 January 2008 by sex, age and marital status, scaled to 10,000
people, and then simulates each year to 2025. People die, are born, move in together, marry, divorce, leave their
parents' home, move between municipalities, finish school and earn incomes.

The rates come from published StatBank tables only, downloaded by `fetch_calibration.py` into `calibration.json`:
FOLK1A and FOLK1C (population), FOD (births), HISB8 (deaths), FLY and FLY33 (moves), VIEAND1 and SKIAND1 (weddings and
divorces), FAM44N (families), HFUDD11 (education), INDKP201 (incomes), FORMUE11 (wealth) and FOLK2 (citizenship). No microdata were used at any point.

Variable names, labels and codes follow Statistics Denmark's research variable lists and the TIMES documentation.
The education codes are real codes; the sex and origin codes were checked against published replication code.

## Where it follows the real registers

- Dataset names: `BEF` with year and month `12`, `UDDA` with `09`, `IND` with `12`, one cumulative `DOD`.
- Families are built by the E-family rules: who counts as a child at home, who is the identifying person.
- `FAMILIE_ID` changes when a couple forms or splits, as in the real register.
- `FAMILIE_TYPE` is recoded from `BEF201512` (1 becomes 7, 5 becomes 9 or 10). Code that runs across 2015 must handle it.
- Many adults have a `MOR_ID` or `FAR_ID` that is in no file, because the parent died before 2008.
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
- Many variables of the real registers are missing, and so are all other registers.

## What decides the next variables

`index_packages.py` reads the replication packages of papers on the site (kept elsewhere, never unpacked or run) and
matches the words in their code against Statistics Denmark's variable lists (`dst_variables.json`, downloaded by
`fetch_dst_variables.py`). The result, `usage.json`, says which paper's code names which register and which of its
variables. Version 0.2 added the wealth variables, the old income names and a few population and education variables
because that table showed papers use them most.

## Versions

- 0.2: wealth, old income names, `STATSB`, `FM_MARK`, `HUSTYPE`, `HF_KILDE`, `UDD`, `IG_VFRA`. The people, events and
  incomes are those of 0.1; only columns were added.
- 0.1: population, education, income and deaths.

## Run it

```
python3 sandbox/fetch_calibration.py   # only to refresh the published tables
python3 sandbox/generate.py            # writes sandbox/out/, files/sandbox/dst-sandbox-v0.2.zip and data/sandbox.json
```

Python 3.12 or later, standard library only. The same seed gives the same files.
