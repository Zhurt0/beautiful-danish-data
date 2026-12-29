"""Tests that an event study around a first contact with psychiatry finds nothing: a contact in PSYK_ADM changes nobody's pay, work, benefits, medicine, stays in hospital or life, and none of them brings one.

Written and committed, with its groups, years and band, before the first line of psychiatry_register.py in this repository. It has the form of check_no_effect.py (first stays in hospital).
A prototype of the register made such jumps in medicine and hospital contacts, because it linked them in the same year; this program has to find that.

- The contact: the year of the first day of a person's first row in PSYK_ADM (which has contacts that ended from 2008 on), if it is 2011 to 2015. Ages 23 to 61 in that year, so 20 to 64 in all seven years looked at.
- Compared with: everybody of the same sex and birth year who had no contact up to the end of that year and has the same two traits. People who redeem medicine for the mind
  (N05A, N06A, N06BA in LMDB) at any time from 2008 to 2018, or have a contact with a main diagnosis in chapter F in LPR_ADM at any time, are more often patients in psychiatry
  here, by design and whatever the year. So the two "ever or never" belong to the comparison: inside such a cell a first contact must be a random draw.
- Births lower pay here, so a woman with a child (MOR_ID in BEF) born from 2007 to three years after the year is left out, on both sides.
  Only people who are in BEF, IND and AKM in all seven years count.
- Looked at, from three years before to three years after: pay (LOENMV_13, with the zeros), work (SOCIO13 110 to 139), benefits (OFF_OVERFORSEL_13), medicine (rows in LMDB),
  medicine for the mind (any), hospital (a row in SYHB), chapter F in LPR_ADM (any). For each the difference in every year (7 numbers) and how far it moved from the year before the contact (6 numbers).
- Deaths: the share that dies in the three years after, ages 23 to 95, among those alive at the end of the year; births left in. Two groups (men, women) with 92 numbers: 184.
- Sampling noise: those with a contact are taken as a random draw from their cell of year, sex, birth year and the two traits; the variance of such a draw is known.
- Band, fixed beforehand: no number further from 0 than BAND standard errors. If nothing is there, one of the 184 is further away in at most 1 of 100 draws of the register.

For 100,000 people. With 10,000 the numbers are shown and the same band holds, but it finds only large effects.
Run: python3 sandbox/check_no_effect_psychiatry.py [<folder of CSVs>]     (exit code 1 if a number is outside)"""
import csv, os, sys
from collections import Counter, defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS, AROUND, AGES, AGES_DEATH = range(2011, 2016), range(-3, 4), (23, 61), (23, 95)
WHAT = ("pay", "work", "benefits", "medicine", "for the mind", "hospital", "chapter F")
PER_CENT = ("pay", "benefits", "medicine")              # shown in per cent of the others; the rest in points
GROUPS = (("1", "men"), ("2", "women without a birth"))
CLAIMS = len(GROUPS) * (len(WHAT) * (7 + 6) + 1)
BAND = NormalDist().inv_cdf(1 - 0.01 / CLAIMS / 2)          # Bonferroni: 1 per cent for all numbers together


def main(folder):
    def read(f):
        return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
    sex, born, there, child, value, mind, chapter = {}, {}, set(), defaultdict(set), {}, defaultdict(set), defaultdict(set)
    dead = {r["PNR"]: int(r["DODDATO"][:4]) for r in read("DOD2025.csv")}
    for y in range(2007, 2019):
        for r in read(f"BEF{y}12.csv"):
            q = r["PNR"]
            sex[q], born[q] = r["KOEN"], int(r["FOED_DAG"][:4])
            there.add((q, y))
            if r["MOR_ID"] and born[q] >= 2007:
                child[r["MOR_ID"]].add(born[q])
        if y >= 2008:
            work = {r["PNR"]: 100 * (110 <= int(r["SOCIO13"]) <= 139) for r in read(f"AKM{y}12.csv")}
            drug, stay = Counter(), {r["PNR"] for r in read(f"SYHB{y}.csv")}
            for r in read(f"LMDB{y}12.csv"):
                drug[r["PNR"]] += 1
                if r["ATC"][:4] in ("N05A", "N06A") or r["ATC"][:5] == "N06BA":
                    mind[y].add(r["PNR"])
            for r in read(f"LPR_ADM{y}.csv"):
                if r["C_ADIAG"][:2] == "DF":
                    chapter[y].add(r["PNR"])
            for r in read(f"IND{y}12.csv"):
                q = r["PNR"]
                if q in work and (q, y) in there:
                    value[q, y] = (int(r["LOENMV_13"]), work[q], int(r["OFF_OVERFORSEL_13"]), drug[q], 100 * (q in mind[y]), 100 * (q in stay), 100 * (q in chapter[y]))
    ever = [set().union(*d.values()) for d in (mind, chapter)]
    when = {}
    for r in read("PSYK_ADM2019.csv"):
        when[r["PNR"]] = min(int(r["D_INDDTO"][:4]), when.get(r["PNR"], 9999))
    outside, tested = [], 0
    print(f"{folder}\nband: {BAND:.2f} standard errors for each of {CLAIMS} numbers (1 per cent for all together)")
    for s, name in GROUPS:
        out, n1_, n0_ = [[0.0, 0.0, 0.0] for _ in range(13 * len(WHAT) + 1)], 0, 0          # per number: sum of the differences, its variance, sum of the means of the cells
        for e in EVENTS:
            cells, alive = defaultdict(list), defaultdict(list)
            for q, b in born.items():
                if sex[q] == s and when.get(q, 9999) >= e and (q, e - 1) in there and (q, e) in there:
                    cell = (b, q in ever[0], q in ever[1])
                    if AGES_DEATH[0] <= e - b <= AGES_DEATH[1]:
                        alive[cell].append(q)
                    if AGES[0] <= e - b <= AGES[1] and not any(c <= e + 3 for c in child.get(q, ())) and all((q, e + k) in value for k in AROUND):
                        cells[cell].append(q)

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
        print(f"\n{name}: {n1_:,} first contacts in {EVENTS[0]} to {EVENTS[-1]}, {n0_:,} times somebody without one. The difference and, in brackets, in standard errors; {', '.join(PER_CENT)} in per cent of the others, the rest in points")
        for w, what in enumerate(WHAT):
            cols = []
            for j in range(13):
                d, v, _ = out[13 * w + j]
                z = d / v ** 0.5 if v else 0.0
                base = (out[13 * w + (j if j < 7 else 2)][2] / 100 or 1) if what in PER_CENT else n1_
                cols.append(f"{d / (base or 1):+.1f} ({z:+.1f})")
                tested += v > 0
                if abs(z) > BAND:
                    k = AROUND[j] if j < 7 else (-3, -2, 0, 1, 2, 3)[j - 7]
                    outside.append(f"{name}, {what}, year {k:+d}{'' if j < 7 else ' against the year before'}: {z:+.1f}")
            print(f"  {what:<12} years -3 to +3: " + "  ".join(cols[:7]))
            print(f"  {'':<12} from year -1:   " + "  ".join(cols[7:9] + ["    -     "] + cols[9:]))
        d, v, m = out[-1]
        z = d / v ** 0.5 if v else 0.0
        tested += v > 0
        print(f"  dies in the three years after: {(m + d) / 100:.0f}, expected {m / 100:.1f}; standard errors {z:+.1f}")
        if abs(z) > BAND:
            outside.append(f"{name}, deaths: {z:+.1f}")
    print(f"\n{CLAIMS - len(outside)} of {CLAIMS} inside the band ({tested} of them with something to compare)" + ("; outside: " + "; ".join(outside[:8]) + (f"; and {len(outside) - 8} more" if len(outside) > 8 else "") if outside else ""))
    if tested < CLAIMS:
        print(f"FAIL: only {tested} of the {CLAIMS} numbers have something to compare")
        return True
    print("PASS: nothing around a first contact but noise" if not outside else "FAIL")
    return bool(outside)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
