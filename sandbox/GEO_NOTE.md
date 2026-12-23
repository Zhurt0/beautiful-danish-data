# The new geography and the planted child penalty

Written on 23 December 2026, with the commit "Geography: people placed by municipality and age, commuting and moves
from published tables". `sandbox/check_planted.py` looks for this file: while it is here, the script says what is
written below and runs nothing.

## What changed

From this commit the generator places people municipality by municipality and age band, moves them along the published
table of moves, and gives out jobs from the published home-to-work table (`where.py`, `work_geo.py`, `geography.json`).
That changes every register file, at every size, on purpose.

## What this means for the planted child penalty

1. **The 10,000 files no longer equal `null_md5.json`.** With the switch off (`DATAMARK_PLANT=0`, or `"on": false`
   in `planted.json`, as committed), a build of 10,000 people with this commit's generator gives 295 CSVs of which 292
   differ from the md5 in `null_md5.json`; the three that are the same are the lists `hfaudd_levels.csv`, `kom.csv`
   and `variables.csv`. (Measured on 23 December 2026 on the published seed, 20080101.) The last commit at which the
   generator still writes the files of `null_md5.json` is the parent of this one, `5e6f0d9`; the files in
   `sandbox/out` built before this commit have those md5 (295 of 295, measured the same day).
2. **The registration of the child penalty at 10,000 people is closed as recorded.** Its tests (`PLANTED_TESTS.md`,
   `planted_tests.json`, tests 1 to 9), its amendment (`PLANTED_AMENDMENTS.md`, `planted_amendments.json`, test 6b) and
   its results (`planted_6b_results.json`) stay as they are and are not edited: test 6 failed as written, test 6b
   failed on two of its four seeds, and the plant is not released. Nothing in this commit changes that record, and
   none of those tests can be judged on the new files. To run them again, check out `5e6f0d9`.
3. **A new registration must be committed at 100,000 people before any planted build.** New files, not edits of the
   old ones: the tests and their bands, the md5 of the files with the switch off at that size, the generator's
   commit, the seeds, and what is expected to miss, all committed before the first build with the effect on. The value
   of `kappa` found at 10,000 is not carried over. Until then `planted.json` stays `"on": false`.

## What was not done here

- No tag marks `5e6f0d9`; the plan (`runs/research/scale/PLAN.md`, section 2) proposes one, `planted-0.11.1`.
- `VERSION` in `generate.py` is `0.12.0-dev`: a development build. The released files in `files/sandbox` are those
  of 0.11.1 and were not replaced. The name and number of the release are the owner's to confirm.
- `calibrate_planted.py` and `measure_planted.py` were not changed; they build planted towns and must not be run
  before the new registration.
