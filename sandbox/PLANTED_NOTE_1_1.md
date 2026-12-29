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

**Version 1.2 (26 December 2026)** adds the patient register: 55 files (`LPR_ADM`, `LPR_DIAG`, `LPR_BES`, `SYIN`, `SYHB`, 2008 to 2018), the key `diag99_icd10.csv`, and 37 lines in
`variables.csv`. A build of 100,000 with the switch off, the same check, the same result: 294 of 295, the other `variables.csv`; and every file of the build before the register was added is the same, except `variables.csv` and
`README.md`. The new files themselves differed at that time between a build with and without the effect, because the chance of a contact followed the work status of the year before (no longer, see the end).

**Once more on 26 December 2026**, after two reviews of the patient register had led to other rules inside it: another build of 100,000 with the switch off, the same check, the same result, 294 of 295; and only the files of the patient register, `variables.csv` and
`README.md` differ from the build before. The patient register still differed with and without the effect.

**And on the afternoon of 26 December 2026**, after the link from work status to contacts had been taken out (README.md, "The patient register"): another build of 100,000 with the switch off, the same check, the same result, 294 of 295; only the 55 files of the patient register and
`README.md` differ from the build before. **The patient register is now the same with and without the effect**, all 55 files byte for byte, `RECNUM` included: it reads births, deaths, tumours, medicine and homes, which the effect does not touch, and no pay or work.

**27 December 2026**, after the health insurance register had been added (`SSSY`, 18 files, and 20 lines in `variables.csv`): another build of 100,000 with the switch off, the same check, the same result, 294 of 295; every file of the build before is the same, except `variables.csv` and
`README.md`. **The health insurance register is the same with and without the effect**, all 18 files byte for byte: it reads births, deaths, homes and medicine for diabetes, and no pay or work.

**28 December 2026, the homes, families and owners of version 1.2.** `BEF` has a new last column, `ADRESSE_ID`, in its 19 files; new registers: `BEFADR`, `BEFBOP`, `FLYT`, `BOL`, `FAIK`, `FTDB`, `DAGI`, `BUA`, `EJER`, `EJVK`, `EJSA`, `FORMEJER`, `FORMAND` (117 files); 129 lines in `variables.csv`.
A build of 100,000 with the effect was compared with the build of the patient register of 26 December: of its 356 files 335 are the same byte for byte, the 19 of `BEF` once the last column is cut off, and `variables.csv` and `README.md` differ. So
`planted_child_penalty.csv` is still that of 1.0.0. With the switch off this was checked at 10,000 only, with the same result; no build of 100,000 without the effect was made. `check_planted.py --registration 100k --null` would now also call the 19 files of `BEF` different.

**28 December 2026, all new registers together.** Version 1.2 has 44 registers that 1.1.0 has not, `ADRESSE_ID` at the end of `BEF`, and `HFINSTNR`, `ALMINSTNR` and `ERHINSTNR` at the end of `UDDA`. Two builds of 100,000 were made, one with the effect and one with the switch off, and each was compared with the build of 1.1.0 of its kind.
With the effect 261 of the 300 files of 1.1.0 are the same byte for byte, `planted_child_penalty.csv` among them; switched off 260 of 299. The others are the 19 files of `BEF` and the 18 of `UDDA`, the same once the new last columns are cut off, `variables.csv` (every old line is there, 1,193 are new) and `README.md`.
**Of the new registers these are the same with and without the effect**, byte for byte: the patient register, `SSSY`, `PSYK_ADM`, `PSYK_DIAG`, `PSYK_PERS`, `MFR`, `MFR_NYFOEDTE`, `BEFADR`, `BEFBOP`, `FLYT`, `BOL`, `FTDB`, `DAGI`, `BUA`, `EJER`, `EJVK`, `EJSA`, `FORMEJER`, `FORMAND`, `UDG`, `UDGK`, `VEUV`, `DMRB`, `FORMBIL`, `KROF` and `KRIN`.
The others copy or divide pay or follow the firms, which the effect moves: `FAIK`, `LON`, `LONN`, `FIDA`, `DREAM`, `INPI`, `UHDI`, `UH_VARER`, `FIRE`, `FIKS`, `MOMS`, `FATI`, `IFATS` and `OFATS`. `check_planted.py --registration 100k --null` now also calls the files of `BEF` and `UDDA` different.
