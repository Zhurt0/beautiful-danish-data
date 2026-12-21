# Running the papers' code: what Stata says

21 December 2026, on a local machine with Stata 18. Measurement only, like Phase 1: the generator, the data and the downloads are unchanged. This note adds to `PHASE1.md`, whose pass rate was read from the code without running it.

## In short

- **Three of the five papers' build code now runs in Stata** on a copy of the sandbox: andersen2020, jensen2025 and the Stata stages of bertheau2023, 22 scripts and 3,118 statements. humlum2025 and kleven2019 build their data in SAS, which is not installed, so they stay with the static numbers.
- **No script reaches its end, and each fails early.** Between 1% and 7% of a paper's statements run before the first error in their script. The static reading was right about this, and right about the causes.
- **Ten of the 22 first failures are the sandbox's**: a year before 2008 (4 scripts), a register it lacks (3), or a variable it lacks or names differently (3). Eleven are the package's own files, missing because an earlier script failed, and one is a file from Statistics Denmark's format library.
- **Running finds what reading missed.** andersen2020 stops at line 44 on the mother's id under its older name, 136 lines before the missing year the parser reported as the first failure. jensen2025 needs a table from the format library on the research machine, which the sandbox does not ship.
- **Running sees less far than reading.** A loop over 1980 to 2017 dies on 1980 and says nothing about 2008 to 2017. Only 7 conditions are evaluated before a first failure, so liveness stays static for now.
- **My log reader was wrong twice before it was right.** Two fresh Reviewers (Codex, with no sight of how it was written) found 27 and then 30 of 40 sampled records correct; after the fixes a third found 37 of 40, and the three it faulted are fixed too. Every error line in the logs is attached to a statement.

## How it is run

`dynamic.py` does this for each paper:

- **Isolation.** The package is unpacked into a work folder outside the repository, next to a copy of the sandbox's Stata files. Stata runs under a macOS sandbox profile that denies network access and any write outside the work folder, with a timeout.
- **Path configuration only.** The Windows paths in the master and globals files are replaced by the run folder, and backslashes become forward slashes, because Stata on macOS takes a backslash as part of a file name. That changed 184 lines in the 25 files that matter; both Reviewers compared every one with the original and found no change that was not a path.
- **Carry on after errors.** Each build script runs with `do <script>, nostop` under `set trace on`. One run then gives the first failing line and every later error. Everything after a script's first failure is unreliable and is marked so, and so is every script that follows a failed one.
- **Window commands.** `cls`, `br`, `browse` and `edit` do not exist in batch mode. The wrapper makes them do nothing, and their five executions are listed apart and not counted as statements that ran.

For bertheau2023 the package's SAS steps for IDAN, IDAS and IND only convert each yearly register to Stata, so the sandbox's Stata files stand in for their output.

## Would the code run?

| Paper | Scripts | Statements | Run before the first failure in their script | Run without error, anywhere | Seconds |
|---|---|---|---|---|---|
| andersen2020 | 1 | 1,707 | 16 (1%) | 457 (27%) | 7 |
| jensen2025 | 8 | 595 | 32 (5%) | 113 (19%) | under 1 |
| bertheau2023 | 13 | 816 | 57 (7%) | 117 (14%) | under 1 |

The second column is the honest one. "Run without error, anywhere" counts statements that ran on whatever was left in memory after earlier errors, and a statement inside `capture` counts as run even when it failed quietly.

The static share for the same papers was 67%, 42% and 32% "would run on their own". The two are not the same quantity: the static one asks of each statement that touches a register whether its file and variables exist; the dynamic one asks what Stata actually got through.

**First failure of each script, by cause:**

| Cause | Scripts | Which |
|---|---|---|
| A year before 2008 of a register the sandbox has | 4 | IND 1980, BEF 1990 (jensen2025); IDAN 1980, IDAP 1980 (bertheau2023) |
| A register the sandbox lacks | 3 | KRAF, KRSI, VNDS (jensen2025) |
| Variable missing or under another name | 3 | `pnrm` in BEF (andersen2020); `omfang` in AKM, twice (jensen2025) |
| A file the package makes, missing because an earlier script failed | 10 | bertheau2023, every script from `01_a` on |
| No data in memory | 1 | bertheau2023's IDAS import renames variables of a format table it expects to be loaded by hand |
| Statistics Denmark's format library | 1 | jensen2025 reads a country table from the research machine's shared drive |

## What running adds to reading

- **The mother's id bites first.** andersen2020 renames `mor_id` to `pnrm` only for 2017, so its files call the variable `pnrm` before that. The sandbox calls it `mor_id` in every year and the script stops at line 44. The static report listed the older names as a gap but put the first failure at line 180, on IND 2007.
- **Loads that name their variables stop on the first one missing.** jensen2025 asks AKM for `omfang`, and IND for `erhvervsindk_gl` (2009 to 2013) and `dagpenge_kontant_13`; the sandbox has none of the three.
- **The format library is a dependency of its own.** Researchers read Statistics Denmark's format tables as data. The sandbox has no counterpart.
- **Stata's own messages name the file and the year**, which the parser had to infer.

## What it cannot say

- **Nothing about years the loop never reached.** Most loops start in 1980.
- **Almost nothing about liveness.** Before a first failure, 2 conditions were evaluated in andersen2020 (both dead: no fully duplicated row in BEF, no family of more than ten people), 5 in jensen2025 (2 alive) and none in bertheau2023.
- **Nothing about SAS code**, which is the raw build of two of the five papers and of 6 packages in all.
- **Type mismatches and non-unique merge keys still score zero**, here because no script gets far enough to merge two registers.

Until the sandbox has earlier years and the older names, the static harness remains the wider instrument and this one the check on it. Once scripts run further, this becomes the pass rate.

## How far to trust it

**Verified by running:** the three packages ran; all 976 error lines in the logs are attached to a statement in `dynamic_statements.csv`; all 22 first failures match the first error in each script's log (second Reviewer).

**Inferred:** which cause a failure belongs to, where it is a package file that an earlier error left missing or empty.

**Reviews.** The first Reviewer found my reader losing its place after loops of more than 99 lines, which hid 414 errors in andersen2020, and found that I had silently passed `cls`. The second found one script where a commented-out loop threw the reader off, error messages replaced by echoed code, and three kinds of misclassified error. Each of these is fixed and rechecked on the cases they named. The third Reviewer found 37 of 40 right, no missing or doubled execution, and one error message my classes did not recognise (`file(s) ... not found`), fixed since and not reviewed again. It also showed how much `capture` hides: three lines of andersen2020 run 250 times each without error and produce nothing.

## Run it again

```
python3 sandbox/generate.py && python3 sandbox/export_stata.py
python3 -I sandbox/loop/dynamic.py <private clone>/replication <work folder outside the repository>
```

Tables: `dynamic_statements.csv` (one row per executed statement: file, line, first word, return code, class, Stata's message), `dynamic_liveness.csv` (rows touched by each drop, keep, replace and duplicates), `dynamic_summary.json`. They hold no source code.
