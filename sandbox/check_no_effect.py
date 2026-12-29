"""Tests that an event study around a first stay in hospital finds nothing: Datamark plants no effect of illness, and no link between work and illness.

Until 26 December 2026 the chance of a contact followed the work status of the year before. That put a dip in pay before a stay into every event study,
although a stay changes nothing. The link was taken out. This program, its groups, its years and its band were written and committed before the
register without the link was built for 100,000 people; the only builds looked at before were those with the link, in which it has to fail.

- The stay: the first year of a person in SYHB since 2008, if it is 2011 to 2018. Ages 23 to 61 in that year, so 20 to 64 in all seven years looked at.
- Compared with: everybody of the same sex, birth year and region (REG in the December before the year of the stay) who had no stay up to the end of that year.
- Births lower pay here and bring women to hospital, so a woman with a child (MOR_ID in BEF) born from 2007 to three years after the year is left
  out, on both sides. Deaths end a life in the files, so only people who are in BEF, IND and AKM in all seven years count, on both sides.
- Looked at, from three years before to three years after: pay (LOENMV_13, with the zeros), work (SOCIO13 110 to 139), benefits (OFF_OVERFORSEL_13).
  For each the difference in every year (7 numbers) and how far it moved from the year before the stay (6 numbers); men and women apart: 78 numbers.
- Sampling noise: if the stay means nothing, those with one are a random draw from their cell of year, sex, birth year and region. The variance of
  such a draw is known (n1 * n0 / n * the variance in the cell) and adds up over cells; between years too, because who has a first stay in a year is drawn
  anew among those who had none.
- Band, fixed beforehand: no number further from 0 than BAND standard errors. If nothing is there, one of 78 is further away in at most 1 of 100 draws of the register.

For 100,000 people. With 10,000 the numbers are shown and the same band holds, but it finds only large effects.
Run: python3 sandbox/check_no_effect.py [<folder of CSVs>]     (exit code 1 if a number is outside)"""
import csv, os, sys
from collections import defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS, AROUND, AGES = range(2011, 2019), range(-3, 4), (23, 61)
WHAT = ("pay", "work", "benefits")
CLAIMS = 2 * len(WHAT) * (7 + 6)
BAND = NormalDist().inv_cdf(1 - 0.01 / CLAIMS / 2)          # Bonferroni: 1 per cent for all numbers together


def main(folder):
    def read(f):
        return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
    sex, born, region, child, first, value = {}, {}, {}, defaultdict(set), {}, {}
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
    for y in range(2008, EVENTS[-1] + 1):
        for r in read(f"SYHB{y}.csv"):
            first.setdefault(r["PNR"], y)
    out = {s: [[0.0, 0.0, 0.0] for _ in range(39)] for s in "12"}        # per number: sum of the differences, its variance, sum of the means of the cells
    people = {s: [0, 0] for s in "12"}
    for e in EVENTS:
        cells = defaultdict(list)
        for q, b in born.items():
            if AGES[0] <= e - b <= AGES[1] and first.get(q, 9999) >= e and (q, e - 1) in region and all((q, e + k) in value for k in AROUND) and not any(c <= e + 3 for c in child.get(q, ())):
                cells[sex[q], b, region[q, e - 1]].append(q)
        for (s, *_), who in cells.items():
            n, n1 = len(who), sum(first.get(q) == e for q in who)
            if not 0 < n1 < n:
                continue
            people[s][0] += n1
            people[s][1] += n - n1
            for w in range(3):
                level = [[value[q, e + k][w] for q in who] for k in AROUND]
                for j, x in enumerate(level + [[a - c for a, c in zip(level[k], level[2])] for k in (0, 1, 3, 4, 5, 6)]):
                    m = sum(x) / n
                    t = out[s][13 * w + j]
                    more = sum(v - m for q, v in zip(who, x) if first.get(q) == e)
                    t[0] += more * n / (n - n1)        # against those without, not against all
                    t[1] += n1 * (n - n1) / n * sum((v - m) ** 2 for v in x) / (n - 1) * (n / (n - n1)) ** 2
                    t[2] += n1 * (m - more / (n - n1))          # the mean of the others, which the printed per cent are of
    outside = []
    print(f"{folder}\nband: {BAND:.2f} standard errors for each of {CLAIMS} numbers (1 per cent for all together)")
    for s, name in (("1", "men"), ("2", "women without a birth")):
        n1, n0 = people[s]
        print(f"\n{name}: {n1:,} first stays in {EVENTS[0]} to {EVENTS[-1]}, {n0:,} times somebody without one. The difference and, in brackets, in standard errors; pay and benefits in per cent of the others, work in points")
        for w, what in enumerate(WHAT):
            cols = []
            for j in range(13):
                d, v, m = out[s][13 * w + j]
                z = d / v ** 0.5 if v else 0.0
                base = n1 if what == "work" else (out[s][13 * w + (j if j < 7 else 2)][2] / 100 or 1)
                cols.append(f"{d / base:+.1f} ({z:+.1f})")
                if abs(z) > BAND:
                    k = AROUND[j] if j < 7 else (-3, -2, 0, 1, 2, 3)[j - 7]
                    outside.append(f"{name}, {what}, year {k:+d}{'' if j < 7 else ' against the year before'}: {z:+.1f}")
            print(f"  {what:<9} years -3 to +3: " + "  ".join(cols[:7]))
            print(f"  {'':<9} from year -1:   " + "  ".join(cols[7:9] + ["    -     "] + cols[9:]))
    print(f"\n{CLAIMS - len(outside)} of {CLAIMS} inside the band" + ("; outside: " + "; ".join(outside[:8]) + (f"; and {len(outside) - 8} more" if len(outside) > 8 else "") if outside else ""))
    print("PASS: nothing around a first stay but noise" if not outside else "FAIL")
    return bool(outside)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
