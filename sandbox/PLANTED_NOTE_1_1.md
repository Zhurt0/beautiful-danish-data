# Version 1.1 and the registered files without the planted effect

Written on 25 December 2026. Nothing in `planted_100k/` was edited: `null_md5.json` holds the md5 of the 295 files of 100,000 people with the switch off, as they were
before version 1.0.0.

**What 1.1 adds.** Columns at the end of four registers: `IDAN` (2), `IDAP` (6), `RAS` (2) and `IND` (25 until 2013, 22 from 2014). Three registers of one file:
`DODSAASG`, `FTBARN`, `IEPE`. Lines in `variables.csv`. No older column changes and no row comes or goes.

**So a build of 1.1 with the switch off does not have the md5 of `null_md5.json` as it stands**, and
`check_planted.py <scratch> --registration 100k --null` says FAIL: 73 names differ, the 69 files with new columns, `variables.csv` and the three new files. That program is left
as it was registered.

**What was checked instead.** 100,000 people, published seed, `DATAMARK_PLANT=0`, in a copy without `.git`, with the generator as committed just before this note. From every line of the 69 files the new fields were
cut off (the last 2, 6, 2 and 25 or 22), and the md5 of what is left was compared with `null_md5.json`:

| | Files |
|---|---|
| In `null_md5.json` | 295 |
| The same md5 | 294, of them 69 after the cut |
| Different | 1: `variables.csv`, which describes the new variables |

So the planted effect rests on the same people, jobs and wages as when it was registered, calibrated and judged. With the effect, the answer key and
`planted_child_penalty.csv` of 1.1 are byte for byte those of 1.0.0. The effect reaches some of the new columns through the wages, as it does in 1.0.0 for taxes and
pension wealth; `README.md` says where.

**Again on 26 December 2026**, after three rules and a rounding error in the new columns had been corrected (README.md, "How it is made"): another build of 100,000 with the switch off, the same check, the same result: 294 of
295 equal, the other `variables.csv`.

**And once more the same day**, after the Novembers before 2008 behind `ERHVER` had been given their right year (README.md, "How it is made"): another build with the switch off, the same check, the same result, 294 of 295. With the effect,
`planted_child_penalty.csv` is still byte for byte that of 1.0.0.
