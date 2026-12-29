"""Tests that an event study around a first visit finds nothing: a visit in SSSY changes nobody's pay, work or benefits, and none of them brings a visit.

Written and committed, with its groups, years and band, before the first line of sssy_register.py in this repository. It has the form of check_no_effect.py (first stays in hospital).

- The visit: the first year since 2008 in which a person has a row of the kind, if it is 2011 to 2018. Kinds: psychologist (SPEC2 63), psychiatrist (24), physiotherapist (51, 62),
  and the first talk with the general practitioner (SPECIALE 806101). Ages 23 to 61 in that year.
- Compared with: everybody of the same sex, birth year and region (REG in the December before) who had no such row up to the end of that year.
- A birth lowers pay here and brings visits, so a woman with a child (MOR_ID in BEF) born from 2007 to three years after the year is left out, on both sides.
  Only people who are in BEF, IND and AKM in all seven years count.
- One more group keeps the births in: women of 25 to 39 and the first talk. The talks must be drawn blind to births; had they gone to the women who are left when the
  mothers are served, this group would show a gain in pay that nobody planted.
- Looked at, from three years before to three years after: pay (LOENMV_13, with the zeros), work (SOCIO13 110 to 139), benefits (OFF_OVERFORSEL_13).
  For each the difference in every year (7 numbers) and how far it moved from the year before the visit (6 numbers). Nine groups: 351 numbers.
- Sampling noise: those with a visit are taken as a random draw from their cell of year, sex, birth year and region; the variance of such a draw is known.
- Band, fixed beforehand: no number further from 0 than BAND standard errors. If nothing is there, one of the 351 is further away in at most 1 of 100 draws of the register.

Changed after the first builds, in what is printed only: pay and benefits are in per cent of the people without a visit, as the heading says; the first version took everybody of the cell.
The differences in standard errors, the band and the verdict are those of the first version.

For 100,000 people. With 10,000 the numbers are shown and the same band holds, but it finds only large effects.
Run: python3 sandbox/check_no_effect_sssy.py [<folder of CSVs>]     (exit code 1 if a number is outside)"""
import csv, os, sys
from collections import defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS, AROUND, AGES = range(2011, 2019), range(-3, 4), (23, 61)
WHAT = ("pay", "work", "benefits")
KINDS = {"psychologist": lambda spec2, code: spec2 == "63", "psychiatrist": lambda spec2, code: spec2 == "24", "physiotherapist": lambda spec2, code: spec2 in ("51", "62"), "first talk (806101)": lambda spec2, code: code == "806101"}
GROUPS = [(k, s, name, AGES, True) for k in KINDS for s, name in (("1", "men"), ("2", "women without a birth"))] + [("first talk (806101)", "2", "women of 25 to 39, births left in", (25, 39), False)]
CLAIMS = len(GROUPS) * len(WHAT) * (7 + 6)
BAND = NormalDist().inv_cdf(1 - 0.01 / CLAIMS / 2)          # Bonferroni: 1 per cent for all numbers together


def main(folder):
    def read(f):
        return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
    sex, born, region, child, value = {}, {}, {}, defaultdict(set), {}
    for y in range(2007, EVENTS[-1] + 4):
        for r in read(f"BEF{y}12.csv"):
            q = r["PNR"]
            sex[q], born[q] = r["KOEN"], int(r["FOED_DAG"][:4])
            region[q, y] = r["REG"]
            if r["MOR_ID"] and born[q] >= 2007:
                child[r["MOR_ID"]].add(born[q])
        if y >= EVENTS[0] - 3:
            work = {r["PNR"]: 100 * (110 <= int(r["SOCIO13"]) <= 139) for r in read(f"AKM{y}12.csv")}
            for r in read(f"IND{y}12.csv"):
                if r["PNR"] in work and (r["PNR"], y) in region:
                    value[r["PNR"], y] = (int(r["LOENMV_13"]), work[r["PNR"]], int(r["OFF_OVERFORSEL_13"]))
    first = {k: {} for k in KINDS}
    for y in range(2008, EVENTS[-1] + 1):
        with open(os.path.join(folder, f"SSSY{y}.csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            at = {v: k for k, v in enumerate(next(rd))}
            p, s, c, b = (at[v] for v in ("PNR", "SPEC2", "SPECIALE", "BARNMAK"))
            for r in rd:
                if r[s] in ("63", "24", "51", "62", "80") and r[b] == "0":
                    for k, f in KINDS.items():
                        if f(r[s], r[c]):
                            first[k].setdefault(r[p], y)
    whole = {q for q in born if any((q, y) in value for y in range(EVENTS[0] - 3, EVENTS[-1] + 4))}
    outside, tested = [], 0
    print(f"{folder}\nband: {BAND:.2f} standard errors for each of {CLAIMS} numbers (1 per cent for all together)")
    for kind, s, name, (a0, a1), no_births in GROUPS:
        when, out, n1_, n0_ = first[kind], [[0.0, 0.0, 0.0] for _ in range(39)], 0, 0          # per number: sum of the differences, its variance, sum of the means of the cells
        for e in EVENTS:
            cells = defaultdict(list)
            for q in whole:
                if sex[q] == s and a0 <= e - born[q] <= a1 and when.get(q, 9999) >= e and (q, e - 1) in region and all((q, e + k) in value for k in AROUND) and not (no_births and any(c <= e + 3 for c in child.get(q, ()))):
                    cells[born[q], region[q, e - 1]].append(q)
            for who in cells.values():
                n, n1 = len(who), sum(when.get(q) == e for q in who)
                if not 0 < n1 < n:
                    continue
                n1_, n0_ = n1_ + n1, n0_ + n - n1
                for w in range(3):
                    level = [[value[q, e + k][w] for q in who] for k in AROUND]
                    for j, x in enumerate(level + [[a - c for a, c in zip(level[k], level[2])] for k in (0, 1, 3, 4, 5, 6)]):
                        m, t = sum(x) / n, out[13 * w + j]
                        more = sum(v - m for q, v in zip(who, x) if when.get(q) == e)
                        t[0] += more * n / (n - n1)          # against those without, not against all
                        t[1] += n1 * (n - n1) / n * sum((v - m) ** 2 for v in x) / (n - 1) * (n / (n - n1)) ** 2
                        t[2] += n1 * (m - more / (n - n1))          # the mean of those without a visit
        print(f"\n{kind}, {name}: {n1_:,} first visits in {EVENTS[0]} to {EVENTS[-1]}, {n0_:,} times somebody without one. The difference and, in brackets, in standard errors; pay and benefits in per cent of the others, work in points")
        for w, what in enumerate(WHAT):
            cols = []
            for j in range(13):
                d, v, _ = out[13 * w + j]
                z = d / v ** 0.5 if v else 0.0
                base = n1_ if what == "work" else (out[13 * w + (j if j < 7 else 2)][2] / 100 or 1)
                cols.append(f"{d / (base or 1):+.1f} ({z:+.1f})")
                tested += v > 0
                if abs(z) > BAND:
                    k = AROUND[j] if j < 7 else (-3, -2, 0, 1, 2, 3)[j - 7]
                    outside.append(f"{kind}, {name}, {what}, year {k:+d}{'' if j < 7 else ' against the year before'}: {z:+.1f}")
            print(f"  {what:<9} years -3 to +3: " + "  ".join(cols[:7]))
            print(f"  {'':<9} from year -1:   " + "  ".join(cols[7:9] + ["    -     "] + cols[9:]))
    print(f"\n{CLAIMS - len(outside)} of {CLAIMS} inside the band ({tested} of them with people on both sides)" + ("; outside: " + "; ".join(outside[:8]) + (f"; and {len(outside) - 8} more" if len(outside) > 8 else "") if outside else ""))
    ok = not outside and tested == CLAIMS
    print("PASS: nothing around a first visit but noise" if ok else "FAIL")
    return not ok


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
