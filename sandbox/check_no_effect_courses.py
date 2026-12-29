"""Tests that an event study around a first course finds nothing: a course in VEUV changes nobody's pay, work, benefits, medicine, stays in hospital or life, and none of them brings a course.

Written and committed, with its groups, years and band, before the first line of courses_register.py in this repository. It has the form of check_no_effect.py (first stays in hospital).

- The course: the first year since 2008 in which a person has a row in VEUV, if it is 2011 to 2015 (SYHB ends in 2018). Ages 23 to 61 in that year, so 20 to 64 in all seven years looked at.
- Groups: men and women with any first course; and the first course in Danish for foreigners (UDD 1301, 1302, 1303, 3319; until 29 December 2026 this program had 1305, which VEUV never has, in the place of 3319) among immigrants, men and women.
- Compared with: everybody of the same sex, birth year and region (REG in the December before), and in the Danish groups of immigrants only, who had no such course up to the end of that year.
- Births lower pay here, so a woman with a child (MOR_ID in BEF) born from 2007 to three years after the year is left out, on both sides.
  Only people who are in BEF, IND and AKM in all seven years count; for the last number, deaths, only those alive at the end of the year of the course.
- Looked at, from three years before to three years after: pay (LOENMV_13, with the zeros), work (SOCIO13 110 to 139), benefits (OFF_OVERFORSEL_13), medicine (rows in LMDB),
  hospital (a row in SYHB). For each the difference in every year (7 numbers) and how far it moved from the year before the course (6 numbers). And the share that dies in the
  three years after. Four groups with 66 numbers: 264.
- Sampling noise: those with a course are taken as a random draw from their cell of year, sex, birth year and region; the variance of such a draw is known.
- Band, fixed beforehand: no number further from 0 than BAND standard errors. If nothing is there, one of the 264 is further away in at most 1 of 100 draws of the register.

For 100,000 people. With 10,000 the numbers are shown and the same band holds, but it finds only large effects.
Run: python3 sandbox/check_no_effect_courses.py [<folder of CSVs>]     (exit code 1 if a number is outside)"""
import csv, os, sys
from collections import Counter, defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS, AROUND, AGES = range(2011, 2016), range(-3, 4), (23, 61)
WHAT = ("pay", "work", "benefits", "medicine", "hospital")
GROUPS = [(k, s, n) for k in ("any course", "Danish for foreigners") for s, n in (("1", "men"), ("2", "women without a birth"))]
DANISH = ("1301", "1302", "1303", "3319")
CLAIMS = len(GROUPS) * (len(WHAT) * (7 + 6) + 1)
BAND = NormalDist().inv_cdf(1 - 0.01 / CLAIMS / 2)          # Bonferroni: 1 per cent for all numbers together


def main(folder):
    def read(f):
        return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
    sex, born, origin, region, child, value = {}, {}, {}, {}, defaultdict(set), {}
    dead = {r["PNR"]: int(r["DODDATO"][:4]) for r in read("DOD2025.csv")}
    for y in range(2007, EVENTS[-1] + 4):
        for r in read(f"BEF{y}12.csv"):
            q = r["PNR"]
            sex[q], born[q], origin[q] = r["KOEN"], int(r["FOED_DAG"][:4]), r["IE_TYPE"]
            region[q, y] = r["REG"]
            if r["MOR_ID"] and born[q] >= 2007:
                child[r["MOR_ID"]].add(born[q])
        if y >= EVENTS[0] - 3:
            work = {r["PNR"]: 100 * (110 <= int(r["SOCIO13"]) <= 139) for r in read(f"AKM{y}12.csv")}
            drug, stay = Counter(), {r["PNR"] for r in read(f"SYHB{y}.csv")}
            with open(os.path.join(folder, f"LMDB{y}12.csv"), encoding="utf-8") as fh:
                k = next(fh).rstrip("\n").split(",").index("PNR")
                for line in fh:
                    drug[line.split(",", k + 1)[k]] += 1
            for r in read(f"IND{y}12.csv"):
                q = r["PNR"]
                if q in work and (q, y) in region:
                    value[q, y] = (int(r["LOENMV_13"]), work[q], int(r["OFF_OVERFORSEL_13"]), drug[q], 100 * (q in stay))
    first = {"any course": {}, "Danish for foreigners": {}}
    for r in read("VEUV2025.csv"):
        y = int(r["KURSIST_VFRA"][:4])
        for k, d in first.items():
            if k == "any course" or r["UDD"] in DANISH:
                d[r["PNR"]] = min(y, d.get(r["PNR"], 9999))
    outside, tested = [], 0
    print(f"{folder}\nband: {BAND:.2f} standard errors for each of {CLAIMS} numbers (1 per cent for all together)")
    for kind, s, name in GROUPS:
        when, out, n1_, n0_ = first[kind], [[0.0, 0.0, 0.0] for _ in range(13 * len(WHAT) + 1)], 0, 0          # per number: sum of the differences, its variance, sum of the means of the cells
        for e in EVENTS:
            cells, alive = defaultdict(list), defaultdict(list)
            for q, b in born.items():
                if sex[q] == s and AGES[0] <= e - b <= AGES[1] and when.get(q, 9999) >= e and (q, e - 1) in region and (q, e) in region and (kind == "any course" or origin[q] == "2") and not any(c <= e + 3 for c in child.get(q, ())):
                    alive[b, region[q, e - 1]].append(q)
                    if all((q, e + k) in value for k in AROUND):
                        cells[b, region[q, e - 1]].append(q)

            def add(t, who, x):
                n, n1 = len(who), sum(when.get(q) == e for q in who)
                if not 0 < n1 < n:
                    return 0, 0
                m = sum(x) / n
                more = sum(v - m for q, v in zip(who, x) if when.get(q) == e)
                t[0] += more * n / (n - n1)          # against those without, not against all
                t[1] += n1 * (n - n1) / n * sum((v - m) ** 2 for v in x) / (n - 1) * (n / (n - n1)) ** 2
                t[2] += n1 * (m - more / (n - n1))          # the mean of the others, which the printed per cent are of
                return n1, n - n1
            for who in alive.values():
                add(out[-1], who, [100 * (e < dead.get(q, 9999) <= e + 3) for q in who])
            for who in cells.values():
                for w in range(len(WHAT)):
                    level = [[value[q, e + k][w] for q in who] for k in AROUND]
                    for j, x in enumerate(level + [[a - c for a, c in zip(level[k], level[2])] for k in (0, 1, 3, 4, 5, 6)]):
                        a, b = add(out[13 * w + j], who, x)
                n1_, n0_ = n1_ + a, n0_ + b
        print(f"\n{kind}, {name}: {n1_:,} first courses in {EVENTS[0]} to {EVENTS[-1]}, {n0_:,} times somebody without one. The difference and, in brackets, in standard errors; pay, benefits and medicine in per cent of the others, work and hospital in points")
        for w, what in enumerate(WHAT):
            cols = []
            for j in range(13):
                d, v, _ = out[13 * w + j]
                z = d / v ** 0.5 if v else 0.0
                base = n1_ if what in ("work", "hospital") else (out[13 * w + (j if j < 7 else 2)][2] / 100 or 1)
                cols.append(f"{d / (base or 1):+.1f} ({z:+.1f})")
                tested += v > 0
                if abs(z) > BAND:
                    k = AROUND[j] if j < 7 else (-3, -2, 0, 1, 2, 3)[j - 7]
                    outside.append(f"{kind}, {name}, {what}, year {k:+d}{'' if j < 7 else ' against the year before'}: {z:+.1f}")
            print(f"  {what:<9} years -3 to +3: " + "  ".join(cols[:7]))
            print(f"  {'':<9} from year -1:   " + "  ".join(cols[7:9] + ["    -     "] + cols[9:]))
        d, v, m = out[-1]
        z = d / v ** 0.5 if v else 0.0
        tested += v > 0
        print(f"  dies in the three years after: standard errors {z:+.1f}")
        if abs(z) > BAND:
            outside.append(f"{kind}, {name}, deaths: {z:+.1f}")
    print(f"\n{CLAIMS - len(outside)} of {CLAIMS} inside the band ({tested} of them with something to compare)" + ("; outside: " + "; ".join(outside[:8]) + (f"; and {len(outside) - 8} more" if len(outside) > 8 else "") if outside else ""))
    if tested < CLAIMS:
        print(f"FAIL: only {tested} of the {CLAIMS} numbers have something to compare")
        return True
    print("PASS: nothing around a first course but noise" if not outside else "FAIL")
    return bool(outside)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
