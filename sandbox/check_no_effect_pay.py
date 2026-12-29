"""Tests that the form of pay in LONN leads to nothing and follows nothing: AFLFORM (salary or paid by the hour) is the only thing drawn for the pay statistics.

Written and committed, with its groups, years and band, before the first line of pay_register.py in this repository. It has the form of check_no_effect.py (first stays in hospital).
FIDA, DREAM and all else in LON and LONN copy or work out what the lives already hold, so nothing else can bring an effect that nobody planted.

- The event: a new job that is paid by the hour. A job is new if the person had no row at that workplace in the IDAN of the year before; it is the first new job of the person with a row in LONN
  since 2011, if that is in 2011 to 2015 (SYHB ends in 2018); the row with the most hours worked if there are two.
- Compared with: everybody else whose first new job is of the same year, sector and main group of occupation, the same sex, and is paid by a salary. That is what the draw is allowed to know.
- Only people aged 20 to 61 in that year who are in BEF, IND and AKM in all seven years count; for the last two numbers, everybody alive at the end of the year.
- Looked at, from three years before to three years after: pay (LOENMV_13, with the zeros), work (SOCIO13 110 to 139), benefits (OFF_OVERFORSEL_13), medicine (rows in LMDB), hospital (a row in SYHB).
  For each the difference in every year (7 numbers) and how far it moved from the year before the job (6 numbers). And the share that dies, and the share that has a child, in the three years after.
  Men and women, 67 numbers each: 134.
- Sampling noise: those paid by the hour are a random draw from their cell; the variance of such a draw is known.
- Band, fixed beforehand: no number further from 0 than BAND standard errors. If nothing is there, one of the 134 is further away in at most 1 of 100 draws of the register.

For 100,000 people. With 10,000 the numbers are shown and the same band holds, but it finds only large effects.
Run: python3 sandbox/check_no_effect_pay.py [<folder of CSVs>]     (exit code 1 if a number is outside)"""
import csv, os, sys
from collections import Counter, defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS, AROUND, AGES = range(2011, 2016), range(-3, 4), (20, 61)
WHAT = ("pay", "work", "benefits", "medicine", "hospital")
GROUPS = (("1", "men"), ("2", "women"))
CLAIMS = len(GROUPS) * (len(WHAT) * (7 + 6) + 2)
BAND = NormalDist().inv_cdf(1 - 0.01 / CLAIMS / 2)          # Bonferroni: 1 per cent for all numbers together


def main(folder):
    def read(f):
        return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
    sex, born, value, child = {}, {}, {}, defaultdict(set)
    dead = {r["PNR"]: int(r["DODDATO"][:4]) for r in read("DOD2025.csv")}
    for r in read("FTBARN2025.csv"):
        for p in ("MOR1", "FAR1"):
            child[r[p]].add(int(r["FOED_DAG"][:4]))
    for y in range(EVENTS[0] - 3, EVENTS[-1] + 4):
        for r in read(f"BEF{y}12.csv"):
            sex[r["PNR"]], born[r["PNR"]] = r["KOEN"], int(r["FOED_DAG"][:4])
        work = {r["PNR"]: 100 * (110 <= int(r["SOCIO13"]) <= 139) for r in read(f"AKM{y}12.csv")}
        drug, stay = Counter(), {r["PNR"] for r in read(f"SYHB{y}.csv")}
        with open(os.path.join(folder, f"LMDB{y}12.csv"), encoding="utf-8") as fh:
            k = next(fh).rstrip("\n").split(",").index("PNR")
            for line in fh:
                drug[line.split(",", k + 1)[k]] += 1
        for r in read(f"IND{y}12.csv"):
            q = r["PNR"]
            if q in work:
                value[q, y] = (int(r["LOENMV_13"]), work[q], int(r["OFF_OVERFORSEL_13"]), drug[q], 100 * (q in stay))
    first = {}          # person -> (year, sector, main group, paid by the hour)
    for y in EVENTS:
        before, new = {(r["PNR"], r["ARBNR"]) for r in read(f"IDAN{y - 1}.csv")}, {}
        for r in read(f"LONN{y}.csv"):
            q = r["PNR"]
            if q not in first and (q, r["ARBNR"]) not in before and float(r["TIMPRAE"]) > new.get(q, (0,))[0]:
                new[q] = (float(r["TIMPRAE"]), (y, r["SEKTOR"], r["FUNK"][0], r["AFLFORM"] == "1"))
        first.update({q: v for q, (_, v) in new.items()})
    outside, tested = [], 0
    print(f"{folder}\nband: {BAND:.2f} standard errors for each of {CLAIMS} numbers (1 per cent for all together)")
    for s, name in GROUPS:
        out, n1_, n0_ = [[0.0, 0.0, 0.0] for _ in range(13 * len(WHAT) + 2)], 0, 0          # per number: sum of the differences, its variance, sum of the means of the cells
        cells, alive = defaultdict(list), defaultdict(list)
        for q, (y, sector, group, hour) in first.items():
            if sex[q] == s and AGES[0] <= y - born[q] <= AGES[1]:
                alive[y, sector, group].append(q)
                if all((q, y + k) in value for k in AROUND):
                    cells[y, sector, group].append(q)

        def add(t, who, x):
            n, n1 = len(who), sum(first[q][3] for q in who)
            if not 0 < n1 < n:
                return 0, 0
            m = sum(x) / n
            more = sum(v - m for q, v in zip(who, x) if first[q][3])
            t[0] += more * n / (n - n1)          # against those with a salary, not against all
            t[1] += n1 * (n - n1) / n * sum((v - m) ** 2 for v in x) / (n - 1) * (n / (n - n1)) ** 2
            t[2] += n1 * (m - more / (n - n1))          # the mean of the others, which the printed per cent are of
            return n1, n - n1
        for (e, *_), who in alive.items():
            add(out[-2], who, [100 * (e < dead.get(q, 9999) <= e + 3) for q in who])
            add(out[-1], who, [100 * any(e < c <= e + 3 for c in child.get(q, ())) for q in who])
        for (e, *_), who in cells.items():
            for w in range(len(WHAT)):
                level = [[value[q, e + k][w] for q in who] for k in AROUND]
                for j, x in enumerate(level + [[a - c for a, c in zip(level[k], level[2])] for k in (0, 1, 3, 4, 5, 6)]):
                    a, b = add(out[13 * w + j], who, x)
            n1_, n0_ = n1_ + a, n0_ + b
        print(f"\n{name}: {n1_:,} first new jobs paid by the hour in {EVENTS[0]} to {EVENTS[-1]}, {n0_:,} with a salary. The difference and, in brackets, in standard errors; pay, benefits and medicine in per cent of the others, work and hospital in points")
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
                    outside.append(f"{name}, {what}, year {k:+d}{'' if j < 7 else ' against the year before'}: {z:+.1f}")
            print(f"  {what:<9} years -3 to +3: " + "  ".join(cols[:7]))
            print(f"  {'':<9} from year -1:   " + "  ".join(cols[7:9] + ["    -     "] + cols[9:]))
        for t, what in ((out[-2], "dies"), (out[-1], "has a child")):
            z = t[0] / t[1] ** 0.5 if t[1] else 0.0
            tested += t[1] > 0
            print(f"  {what} in the three years after: standard errors {z:+.1f}")
            if abs(z) > BAND:
                outside.append(f"{name}, {what}: {z:+.1f}")
    print(f"\n{CLAIMS - len(outside)} of {CLAIMS} inside the band ({tested} of them with something to compare)" + ("; outside: " + "; ".join(outside[:8]) + (f"; and {len(outside) - 8} more" if len(outside) > 8 else "") if outside else ""))
    if tested < CLAIMS:
        print(f"FAIL: only {tested} of the {CLAIMS} numbers have something to compare")
        return True
    print("PASS: nothing around a new job paid by the hour but noise" if not outside else "FAIL")
    return bool(outside)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
