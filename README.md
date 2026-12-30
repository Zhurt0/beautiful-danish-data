# Beautiful Danish Data

A field guide to economics published with Danish administrative register data.

Live site: https://zhurt0.github.io/beautiful-danish-data/

Ten pages, each also in Chinese under `zh/`. The header shows five and puts the rest under "More":

1. **Summary** (`index.html`): a short front page with the headline figures and a three-tab preview drawn from the data at build time.
1. **Papers** (`papers.html`): one-paragraph summaries of the papers, grouped by journal, with a search box and the note on how papers were selected. `packages/` has one page for each of 150 replication packages: which registers its code reads, how the sample is made, and what is estimated (AI-written notes, in English and Chinese; the code itself stays in the official packages).
1. **Life course** (`lifecycle.html`): themes and life course in one page. A figure walks down a road from birth to old age; each stop lists what the registers record at that age and the papers on the matching themes. The stops are defined in `STAGES` in `build.py`.
1. **Data & samples** (`samples.html`): one sortable table with each paper's data period, sample size, level and datasets.
1. **Variables** (`variables.html`): every variable definition taken from the papers, grouped by what it measures, followed by the Statistics Denmark registers and their variables. The same content is written to `files/beautiful-danish-data-variables.xlsx` at build time.
1. **Definitions compared** (`definitions.html`): 50 concepts such as earnings, employed or parents' education, each with the ways papers build it side by side: registers and variables, cut-offs, years, and the papers with file and line. The Chinese page is built from the same data, not translated through `data/zh.json`.
1. **What changed, and when** (`breaks.html`): the breaks in the registers since 1980, as a timeline and a table with filters by register and year: old and new name, what to do when joining the years, the source, and how papers bridge it.
1. **Survey** (`survey.html`): the surveys linked to the registers, with questionnaires and codebooks.
1. **Author network** (`network.html`): who wrote with whom.
1. **Places and fields** (`schools.html`): the share of papers on each theme for authors in Copenhagen, Aarhus and Odense.
1. **Publication analysis** (`publication.html`): Top 5 papers against the other journals on the site (labelled Top 6-10): author teams, research assistants, funding and thanks.

`themes.html`, `codebook.html`, `assistants.html` and `acknowledgments.html` were merged into the pages above and now only redirect. The Danish Register Sandbox (until 30 December 2026 called Datamark; its files keep that name) is a site of its own in `sandbox/`, beside the programs that make the data, with its own header: `sandbox.html` and `teaching.html` and the pages in `datamark/` redirect there, and in `build.py` its pages keep the names `sandbox.html`, `teaching.html` and `review.html` (`DM_PAGES`); `sandbox/review.html` shows the pre-upload review skill from `files/skills/datamark-pre-upload-review/SKILL.md`. "Papers per researcher" (`build_productivity`) is not published for now. The build needs Python 3.12 or later.

All content lives in JSON files under `data/`. The HTML pages are generated from them.

- `data/papers.json`: one object per paper with `authors`, `year`, `journal`, `group` (`top5`, `aeri`, `aej`, `restat`, `ej`, `general`, `jole`, `jpube`, `field`), `title`, `summary`, `themes`, `data` (datasets used), `level` (`individual`, `firm`, `both`), and where known `variables` (key variables and their role), `period`, `sample_size`, `sample` (who is in the sample), `sample_source` (where these facts were read) and `sample_confidence` (`paper` if read from the paper or its working-paper version, `abstract` if only from an abstract).
- Sample facts were extracted from each paper's data section, usually the open working-paper version, so published figures can differ slightly. Missing figures are left blank, never estimated.
- `definitions` in `data/papers.json` hold the Codebook entries (`concept`, `variable`, `definition`, `registers`, `codes` and where each was found).
- `data/definitions.json`: the comparison of definitions in both languages: `themes`, and per concept what it `measures`, its `variants` (how built, `from`, `thresholds`, `data_years`, `papers` with file and line), `differences`, `names_over_time` and `pitfalls` with their sources. Counts are lower bounds. `links` holds the public address of each package, or of the article when the package lies with it; `files` on a paper means that its years are those of the loaded files; `place` stands in for `line` in a document without line numbers. A `status` of `not_verified` means that no page of Statistics Denmark confirms the name.
- `data/surveys.json`: one object per survey with its owner, documents (and a `mirror` record for copies on this site) and the papers that use it.
- `data/network.json`: authors (`name`, `papers`, `primary` and all `institutions` as listed on these papers in OpenAlex, colour `group`) and co-author `links` with the joint papers. Research networks such as NBER, CEPR, IZA and CESifo are dropped from affiliations.
- `data/variables.json`: registers under `individual` and `firm`, each with a short description, a list of `[variable, meaning]` pairs and the ids of papers that use it.
- `data/breaks.json`: one object per break, in order of `year`, the first year in the new state (`also` holds further years of change), with its `group` in the timeline, `registers`, `kind`, `what`, `old`, `new`, `join`, `sources` (`[kind of page, register or label, address]`) and `papers` (id, how the code handles it, file and line). Backticks in `old` and `new` mark variable names.
- `sandbox/`: the Danish Register Sandbox, made-up people written out as files shaped like the research registers. The full version has 100,000 people and one effect planted on purpose, a child penalty after Kleven, Landais and Søgaard (2019); Sandbox quick has 10,000 other people and nothing planted. Nothing in either is evidence about Denmark. The files are assets of the [releases](https://github.com/Zhurt0/beautiful-danish-data/releases), not of the repository. `sandbox/README.md` says what is in them and how they are made.
- `data/sandbox.json`, `data/datamark-manifest-<version>.json` and `data/datamark-checks.json`: the numbers and registers, the downloads and the counts of passed tests that its pages show, left by a build of the full version. `DM_OUT` in `build.py` says which version the pages offer for download. They may describe a newer one, and then say so; `build.py` stops if the files do not fit together. `python3 check_zh.py` compares the English and the Chinese pages of the sandbox.
- `sandbox/teaching.html`: classroom exercises on the sandbox. The cards are the list `TEACHING` in `build.py`; the files students download are in `files/teaching/`.

After editing, regenerate the pages and commit everything:

```sh
python3 build.py
git add -A && git commit -m "Add <paper>" && git push
```

Theme keys and names are defined in `build.py`.

## Chinese edition

`python3 build.py` also writes a Chinese copy of every page to `zh/`. The Chinese pages are the English pages with text replaced from two files, so the two editions cannot drift apart in structure:

- `data/papers_zh.json`: for each paper id, the Chinese `summary`, `variables` (same number of items, same order as in `data/papers.json`), `period`, `sample_size` and `sample`.
- `data/zh.json`: interface text. `text` maps an English fragment exactly as it appears in the generated HTML (tags and entities included) to its Chinese version; numbers may be written as `{0}`, `{1}`, ... so that counts can change. `js` maps string literals used inside the page scripts.

Paper titles, authors, journals, dataset names and the Codebook definitions stay in the original language. Anything without a translation is shown in English, and the build prints the ids of papers that still lack a Chinese summary. If an English sentence is edited, its entry in these files has to be updated too. The Chinese pages use system fonts and a local copy of D3 (`vendor/d3.min.js`) instead of Google Fonts and a CDN.

## Contributing

The Summary page states how the papers were selected (journals, period, search, inclusion rules); the journal counts and year range in that box are computed from `data/papers.json`, and the wording lives in `build.py`.

The list is curated and far from complete. Pull requests that add a paper, fix a summary or correct a variable name are welcome. Please keep summaries to a few sentences and name the registers the paper actually uses.

## Deployment

GitHub Pages serves the repository root from the `main` branch through the workflow in `.github/workflows/pages.yml`.

## License

The text and code of this repository, and the made-up data of the Danish Register Sandbox in it and in its releases, are released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (`LICENSE`). Credit: Rentian Zhu, Beautiful Danish Data, https://zhurt0.github.io/beautiful-danish-data/, or for the data: Rentian Zhu, Danish Register Sandbox, with the version, https://zhurt0.github.io/beautiful-danish-data/sandbox/.

The licence does not cover what others made: the questionnaires and codebooks in `files/surveys/`, the logos of other organisations in `files/workflow/`, the papers and replication packages that are described and linked, and `vendor/`, whose parts have their own licences. Summaries are the maintainer's own reading of each paper; always cite the original.
