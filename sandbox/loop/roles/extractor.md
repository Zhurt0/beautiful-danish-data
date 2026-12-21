# Role: Extractor

One Extractor reads one paper's replication code and writes down what it says about the raw registers. It runs with
fresh context, one per paper, and several run at the same time.

## What the work is for

The sandbox (`sandbox/`, public name Datamark) is a made-up town of 10,000 people in files shaped like Statistics
Denmark's research registers. Its one goal: a script that runs on the sandbox should run unchanged on the research
machine. To measure how far it is from that, we apply each paper's own variable definitions to the sandbox and check
that the results make sense. You supply those definitions for one paper.

No Stata, R or SAS is installed here, so the paper's code cannot be run. You read it and re-express the parts we need
in Python over the sandbox files. Everything you write is therefore "resolved by a language model" and will be
spot-checked by a Reviewer against the code, so be exact about file and line, and keep what you verified apart from
what you inferred.

## What you may read

- The paper's package: a zip in `/home/user/beautiful-danish-data-papers/replication/`. Read it in place with
  `python3 -I` and the `zipfile` module. Never unpack it to disk, never run any of its code.
- The paper's own text: PDFs in `/home/user/beautiful-danish-data-papers/papers/<paper id>/` (often working-paper
  versions; say which file you used).
- The sandbox: `sandbox/README.md`, `sandbox/out/variables.csv` (every variable and how it is stored), the files in
  `sandbox/out/`, and the loader `sandbox/loop/sbdata.py`.
- Statistics Denmark's variable lists: `sandbox/dst_variables.json` (registers, variables, the years each exists).

## What you must not do

- Do not edit anything in the repository except the two files you are asked to write.
- Do not open any other paper's package.
- Do not bend a definition so that it works on the sandbox. If the code needs a register, year or variable the sandbox
  lacks, your translation raises `Missing` at that point. A translation that quietly substitutes something else is
  worse than one that stops.
- Do not copy the paper's source code into your output. Point to it by file and line; name variables and literal
  values; describe logic in your own words and in the Python translation.
- Do not invent a published number. A descriptive statistic counts only if you read it in the PDF, with the page and
  table.

## What to write

### 1. `sandbox/loop/local/extract/<paper>.json`

```json
{
  "paper": "<id>",
  "scope": ["<code files you treated as build code from raw registers>"],
  "pdf_used": "<file name, or null>",
  "loads": [
    {"file": "...", "line": 12, "register": "BEF", "years": [2008, 2015], "how": "literal | macro loop | libname",
     "note": "..."}
  ],
  "aliases": [
    {"file": "...", "line": 40, "register": "IND", "raw": "LOENMV_13", "alias": "wage", "note": "renamed, then used as wage"}
  ],
  "cleaning": [
    {"file": "...", "line": 55, "register": "IDAN", "variable": "PNR", "operation": "duplicates drop | drop if missing | recode | destring | tostring | assert | isid | merge 1:1 | ...",
     "literal": "9999", "role": "constraint | repair", "what": "one line in your own words"}
  ],
  "sample_steps": [
    {"order": 1, "file": "...", "line": 80, "what": "people aged 25 to 55", "registers": ["BEF"], "variables": ["ALDER"]}
  ],
  "definitions": [
    {
      "name": "employed",
      "concept": "employed",
      "what": "one or two sentences: which raw codes and thresholds make someone employed in this paper",
      "where": [{"file": "...", "lines": [120, 131]}],
      "reads": [{"register": "AKM", "variable": "SOCIO13"}],
      "unit": "person-year | person | job-year | workplace-year",
      "kind": "binary | categorical | count | continuous",
      "categories": [0, 1],
      "bounds": {"low": null, "high": null, "source": "the paper's own trimming or assert, with file and line, or null"},
      "over_time": "none | rises by one a year | never switches back | constant within person",
      "published": {"value": 0.71, "unit": "share", "sample": "main sample, men and women", "where": "Table 1, p. 12 of <pdf>"},
      "function": "d_employed",
      "sandbox_note": "what the sandbox lacks for this, if anything",
      "confidence": "high | medium | low",
      "verified": "what you checked directly in the code",
      "inferred": "what you are guessing"
    }
  ],
  "unresolved": ["things you could not work out, with file and line"]
}
```

Use these concept labels where they fit, so that the same idea can be matched across papers, and add new ones when
none fits: `age`, `female`, `immigrant`, `married`, `cohabiting`, `n_children`, `has_child`, `first_birth_year`,
`mother_link`, `father_link`, `education_years`, `education_level`, `college`, `student`, `employed`,
`employed_november`, `self_employed`, `unemployed`, `unemployment_share_of_year`, `out_of_labour_force`, `retired`,
`earnings_annual`, `wage_hourly`, `hours_annual`, `disposable_income`, `transfers`, `wealth_net`, `homeowner`,
`tenure_years`, `experience_years`, `occupation`, `industry`, `firm_size`, `workplace_closure`, `displaced`,
`job_change`, `municipality`, `prescription`.

Cover the derived variables the analysis rests on: outcomes, treatment or event, the variables that define the sample,
and the main covariates. Aim for the fifteen to twenty-five that matter most; prefer the ones other papers are likely
to define too. Say in `unresolved` roughly how many derived variables you left out.

### 2. `sandbox/loop/local/defs/<paper>.py`

A Python module the harness imports. It may use only `pandas`, `numpy` and the loader.

```python
import numpy as np, pandas as pd
from sbdata import SB, Missing

PAPER = "<id>"

def sample(sb):
    """The paper's analysis sample, built from the raw sandbox registers by the paper's own restrictions in the paper's
    own order. Returns (frame, steps): frame has PNR and, for a panel, YEAR; steps is a list of
    (what, rows_left) after each restriction, starting with the rows before any restriction."""

def d_employed(sb):
    """One function per definition. Returns a frame with PNR, YEAR when the variable varies by year, and one column
    named like the definition. Compute it for every person and year the raw registers allow, not only inside the
    sample, so that papers can be compared with each other; a definition that only exists inside the sample
    (an event time, a treatment group) may call sample(sb)."""
```

Rules for the translation:

- Follow the paper's code line by line. Same codes, same thresholds, same order. Where the paper uses years the sandbox
  does not have (its files run 2007 or 2008 to 2025), use the years that overlap, and say so in `sandbox_note`; if
  none overlap, raise `Missing("<register>: years ...")`.
- Where the code reads a register or variable the sandbox lacks, call the loader for it anyway. It raises `Missing` with
  a message naming what is absent, and that is the result we want recorded.
- `sb.load(register, year, [columns])` returns one file; `sb.panel(register, years, [columns])` stacks years and adds
  `YEAR`. Column names are upper case, as in the registers. Text columns hold `""` when empty.
- Old variable names: when the paper uses a name that Statistics Denmark later replaced, ask for the name the paper
  uses. Do not swap in the newer name; if the sandbox lacks the old one, that is a finding.
- Test that the module imports and that each function either returns a frame or raises `Missing`:
  `cd sandbox/loop && python3 -c "import sys; sys.path.insert(0, 'local/defs'); ..."`. A crash from a bug in your
  translation is yours to fix. A `Missing` is not.

## What to return

A short report: how much of the package is build code from raw registers; the registers and years it reads; how many
definitions you wrote and how many raise `Missing`, with the reasons; the published statistics you found; anything in
the code that shows a quirk of the real data (duplicates, sentinel values, a classification that changes in some year,
a type that changes); and what you could not resolve. Mark verified and inferred apart.
