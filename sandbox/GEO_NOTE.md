# The new geography and the planted child penalty

**Since this was written:** the registration at 100,000 was judged and passed (`planted_100k/JUDGMENT.md`), and Datamark 1.0.0 carries the planted child penalty (`planted.json`, `"on": true`, at 100,000 people only). The rest of this note is left as it was.

Written on 23 December 2026, with the commit "Geography: people placed by municipality and age, commuting and moves
from published tables". Until the new registration `sandbox/check_planted.py` looked for this file and ran nothing while
it was here. Since the new registration (point 3 below) the script no longer depends on this file: run without
`--registration` it says that the registration at 10,000 people is closed and runs nothing.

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
3. **The new registration at 100,000 people is committed** (23 December 2026, commit "Planted child penalty: new
   registration at 100,000, before any planted build at that size"): `sandbox/planted_100k/REGISTRATION.md` and
   `registration.json`, with the md5 of the 295 files with the switch off at that size (`planted_100k/null_md5.json`),
   the generator's commit (`623fcd0`) and the sha256 of its files, the development and judgment seeds, the recovery
   statistic, the formula of its tolerance, the stop rule and the untargeted rows. It was written before any planted
   population of 100,000 people was built, after the two failed tests at 10,000 and with their diagnosis in hand, and
   says so. The value of `kappa` found at 10,000 is not carried over. `planted.json` stays `"on": false`; the
   calibrated file of the new registration will be `planted_100k/planted_calibrated.json`.
4. **The three scripts say which registration they are run for.** With `--registration 100k`, `check_planted.py`,
   `calibrate_planted.py` and `measure_planted.py` work at 100,000 people under the new registration, one build at a
   time. Without it they are the registration at 10,000: each says that it is closed and runs nothing. A planted
   population of a judgment seed (4, 5, 6, 7) is built by the judgment only, once, after the tolerance is committed.

## What was not done here

- No tag marks `5e6f0d9`; the plan (`runs/research/scale/PLAN.md`, section 2) proposes one, `planted-0.11.1`.
- `VERSION` in `generate.py` is `0.12.0-dev`: a development build. The released files in `files/sandbox` are those
  of 0.11.1 and were not replaced. The name and number of the release are the owner's to confirm.
- `calibrate_planted.py` and `measure_planted.py` were not changed in that commit. They were changed with the new
  registration (point 4 above).

## After the review (23 December 2026, commit "Geography: fixes after review")

The first build with the new geography was reviewed and the generator was changed again (the list is in
`GEO_RESULTS.md`, "What the review changed"). What that means for this note:

- **Every register file changed once more.** The files of the commit above (`e926e37`) were never published; the
  candidates kept from it were replaced. With the switch off, a build of 10,000 people with the generator of this
  commit gives 295 CSVs of which 292 differ from `null_md5.json`; the same three lists are the same (measured on
  `sandbox/out` on 23 December 2026, seed 20080101). Points 1 to 3 above stand as written.
- **`sandbox/out` and `sandbox/out_stata` are now a build of this commit's generator** (10,000 people, version
  `0.12.0-dev`), and `data/sandbox.json` in the working folder describes it. The page of the site was not built from
  it (`build.py` was not run), `data/sandbox.json` was not committed, and `files/sandbox` in git still holds the
  released 0.11.1. Until this commit `sandbox/out` still held the files of 0.11.1, so the results of the first build
  could not be checked against it.
- **Every number in `where.py` is part of the population.** A partner is drawn with weights that read where the two
  live, so a changed number there is another population (`sandbox/loop/geo_streams.py` measures it: at 10,000
  people, after `SHORT_SD` 0.5 -> 0.6, 5 of 295 files, 116 of 1,835 deaths and 2,358 of 8,187 wages of 2008 are the
  same). The numbers of `where.py` and `work_geo.py` must be frozen before the md5 of a new null build is registered.
