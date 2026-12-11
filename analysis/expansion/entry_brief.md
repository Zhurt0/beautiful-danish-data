# Brief: writing a site entry for a new paper

Beautiful Danish Data (https://zhurt0.github.io/beautiful-danish-data/) is a field guide to economics papers built on
Danish administrative register data. Each paper gets one entry in `data/papers.json`, a Chinese companion in
`data/papers_zh.json` and a life-course placement in `data/stages.json`. Accuracy comes first: every fact (data,
period, sample, numbers, findings) must come from the paper itself. Never estimate or fill a gap from memory; leave a
field out when the paper does not state it. Look at two or three existing entries in `data/papers.json` (for example
`munch2018`, `kleven2014qje`, `chetty2014`) and match their style and length.

## Where to read the paper

Use the best version you can open, in this order: the published article if open, the accepted manuscript, the latest
working paper. Local copies: `/home/user/beautiful-danish-data/analysis/expansion/work/text/<openalex id>.txt` (full
text) and `/home/user/bdd-papers/papers/<id>/*.pdf` (convert with `pdftotext -layout file.pdf -`). The link table
`/home/user/bdd-papers/data/manifest.json` lists every known version of each paper. When no local copy exists, search
the web for an open version (author pages, university repositories, IZA `docs.iza.org`, EconStor, CEPR/CESifo pages,
journal pages). If a site shows a bot check or blocks automated access, do not work around it; use another source.
Read the data section, the sample construction and the main results.

## Output

One file per paper: `/home/user/beautiful-danish-data/analysis/expansion/new_entries/<id>.json`, with these keys:

- `paper`: the `data/papers.json` entry.
  - `id`, `year`, `journal`, `group`: exactly as given in your task.
  - `authors`: full names as printed on the paper, "A, B and C".
  - `title`: as published, in title case as the journal prints it (not all caps).
  - `summary`: two sentences, about 50 to 75 words, British spelling. What the paper studies, with which Danish data
    or setting, and the main finding. Numbers only if the paper states them.
  - `themes`: 1 to 3 of: taxation, household-finance, labor, trade, firms, gender, family, health, migration, crime,
    children, education, inequality, politics, macro, housing, methods, innovation.
  - `data`: list of the datasets used, named as in the paper, with register acronyms in parentheses where the paper
    gives them (e.g. "Integrated Database for Labour Market Research (IDA)"). Include non-Danish data too if used.
  - `level`: "individual", "firm" or "both".
  - `variables`: 3 to 6 strings "Role: description", roles such as Outcome, Treatment, Instrument, Key variable,
    Controls, Comparison.
  - `period`: data years, e.g. "1995–2009" (en dash). `sample_size`: as stated in the paper (words or numbers, as in
    "approximately 41 million observations for 4 million individuals"). `sample`: one sentence on who is in the sample.
    Leave out any of these three that the paper does not state.
  - `sample_source`: URL of the version you read (or the local file path if it came from a local copy, together with
    its original URL from the manifest). `sample_confidence`: "paper" if you read the paper's data section, "abstract"
    if only the abstract was available.
  - `definitions`: 3 to 10 codebook entries for the main variables and the sample, each
    `{"concept", "variable", "definition", "registers", "codes", "source_type", "source_url", "source_location"}`.
    `concept` is one of: Earnings and income; Wealth, debt and consumption; Employment and labour force status; Hours
    worked; Unemployment and benefits; Retirement and pensions; Sector and industry; Occupation and job hierarchy; Firm
    characteristics and productivity; Trade and offshoring; Education and test scores; Family links, fertility and
    household; Immigration and origin; Health care use; Health outcomes, diagnoses and mortality; Crime; Geography and
    neighbourhood; Taxes and tax rates; Sample definition and timing; Other. `definition` paraphrases faithfully how
    the paper constructs the variable. `registers`: list as named in the paper. `codes`: register variable names or
    classification codes if the paper gives them, else null. `source_type`: "published article" or "working paper".
    `source_location`: section, footnote, table or appendix.
  - `replication_package`: URL from the manifest's replication links if one clearly belongs to this paper; else omit.
- `zh`: Simplified Chinese companion: `summary`, `variables` (same number and order as in English), and `period`,
  `sample_size`, `sample` when present in English. Keep dataset and register names, Danish words, English proper names
  and acronyms in the original (as in existing entries of `data/papers_zh.json`).
- `stages`: `{"stops": [...], "why": "..."}`. Stops (1 or 2): born (ages 0-5), school (6-18), youth (16-25: study
  choices, student aid, youth crime, first job), work (wages, careers, job loss), arrive (immigrants, refugees),
  family (partners, children, family shocks), money (home, saving, borrowing, spending), firm (owners, managers, trade,
  products), state (taxes, audits, benefits, wider economy), health, retire (pensions, old age), legacy (lifetime
  inequality, mobility across generations). `why`: one short sentence, like the existing ones in `data/stages.json`.
- `ack`: the paper's acknowledgment footnote or paragraph, verbatim (who is thanked, research assistance, funding).
  Empty string if the version you read has none.
- `read`: list of the sources you actually read (URL or local path, and which version).
- `notes`: anything uncertain, and any data fact you could not confirm.

If the paper turns out not to analyse Danish register or administrative microdata itself, do not write an entry; write
`{"exclude": true, "reason": "...", "read": [...]}` instead.
