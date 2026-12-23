# Amendment 1 to the registration at 100,000 people: how `kappa` is searched

Written on 23 December 2026, **before any build of the calibration at 100,000 people**. `REGISTRATION.md` and `registration.json` are not edited; this file and `amendment_1.json` stand beside them, as section "what changes later" of the registration asks. Written by an AI assistant working for the owner, on the instruction of the workflow that runs this registration (at most eight builds, start from 0.2525, stop within 0.002).

## What changes

Only the search of section 3 ("How"). The registration said: bisection from the bracket 0.0 to 0.4, stopped within 0.0005 of the target or after 14 builds.

The search is now:

- **Bracket 0.2 to 0.2525.** The upper end is not built again: the planted population of the published seed at `kappa` 0.2525 was built for the development T, and its answer key gives 0.2049 (`dev_T.json`, `key_value_reached`), above the target of 0.194. The lower end, 0.2, is built first. If its value is not below the target, the bracket becomes 0.0 to 0.2 (at 0.0 the penalty is 0 by construction).
- **Bisection, trial values rounded to four decimals.**
- **Stopped** when the key's value is within **0.002** of the target, or after **8 builds**, or when the bracket cannot be halved at four decimals. Which of the three it was is written into `calibration.json`.
- The step closest to the target is kept, as before.

## What does not change

- The target (0.194; Kleven, Landais and Søgaard 2019, Figure 1 panel A, p. 190), the sample and the answer key it is set on.
- **Acceptance: the key's value within 0.005 of the target** (check 5 of section 8).
- `kappa` is set by the answer key of the published seed alone, never by T, an event study or a judgment seed. The same value is used on all four judgment seeds.
- The tolerance (`tolerance.json`), the judgment seeds, the statistic T, the stop rule.

## Why

- A build takes about 13 minutes and one runs at a time. The registered search would have spent builds at 0.4, 0.2, 0.3 and 0.25 to learn what one build already shows: at 0.2525 the key says 0.2049.
- The stop distance of 0.0005 was taken over from 10,000 people, where the value did not rise steadily with `kappa` at fine steps and the last steps of the search followed jumps. The stop of 0.002 is well inside the acceptance band of 0.005, which is the registered condition and is unchanged.
- Four decimals: `kappa` gets no more digits than the search can stand for.

## What has been seen when this is written, said openly

- On the published seed at 100,000 people and `kappa` 0.2525: the key's value 0.2049, and also T (+0.0019), the development result of `dev_T.json`. The search does not read T; its direction and its stop follow from the key alone.
- At 20,000 people, as a test of the code: the key at `kappa` 0.4 (0.2999) and 0.2 (0.1753). Another size; it is the reason to expect 0.2 to lie below the target here, and the search checks that with a build.
- No population at 100,000 people has been built at any `kappa` other than 0.2525, and no judgment seed with the plant on.

## Files

- `amendment_1.json`: the same for machines; `calibrate_planted.py --registration 100k` reads the search from it.
- `calibration.json`: the record of the search, written by the script: every step in the order built, the value kept, why it stopped.
- `planted_calibrated.json`: the whole calibrated `planted.json` with the switch on, which the judgment reads. `sandbox/planted.json` stays `"on": false` with `kappa` 0.0.
