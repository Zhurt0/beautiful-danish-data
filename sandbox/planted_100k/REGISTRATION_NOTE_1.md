# Note 1 beside the registration at 100,000 people: what the paper says for row 4

Written on 23 December 2026, after the judgment and after the untargeted results, on a reviewer's finding. `REGISTRATION.md` and `registration.json` are frozen and are not edited. For machines: `registration_note_1.json`, which `measure_planted.py` reads.

## What was wrong

Row 4 of the untargeted table gives the paper as "0.318 against 0.194, footnote 7, p. 189", and its reading calls 1.64 "arithmetic on the two numbers of the footnote".

- The paper prints neither 0.318 nor a ratio.
- Footnote 7 (p. 189) says that the penalties in panels B to D of Figure 1 are unconditional, and that this is why the long-run penalties on the three margins do not sum up to the overall earnings penalty. It gives no number.
- 0.318 is this project's own sum of the three long-run penalties printed in Figure 1 (p. 190): 0.097 (panel B) + 0.130 (panel C) + 0.091 (panel D). 0.194 is panel A.
- The row's name, "the three margins sum to more than the total", is this project's sentence, not the paper's.

Checked against the published article (American Economic Journal: Applied Economics 11(4), 181-209; text of the LSE copy).

## What changes

Only the words printed for row 4: "0.097 + 0.130 + 0.091 = 0.318, our sum of Figure 1 panels B to D, against 0.194 in panel A; the paper says only that the three do not sum up to the total (Figure 1, p. 190; footnote 7, p. 189)". The registration's own words are kept in `untargeted_results.json` (`as_registered`).

## What does not change

The value 0.318 / 0.194 = 1.64, the band 1.3 to 2.0, the reading, and the verdict of the row (a miss). The same wording stands in the closed record at 10,000 people (`sandbox/PLANTED_TESTS.md`, `planted_tests.json`); that record is not edited.
