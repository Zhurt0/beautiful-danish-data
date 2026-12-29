"""Tests that arrears, a new bank and a joint account (RAW_URTE_PERS, RAW_IRTE_PERS) lead to nothing and follow from nothing: nobody planted an effect of them.

Written and committed, with its groups, years and band, before the first line of bank_accounts.py in this repository. It has the form of check_no_effect_deduction.py.
What the draw may read is in the cells, so that every person or couple in a cell had the same chance in every year, and who it happened to is a random draw:
- arrears: the first year since 2008 with code 2 in REST_MARK_KOD. A loan can only be in arrears if it is there, so the cells have the past of debt (BANKGAELD above 0 or not in each year from 2008 to the year
  itself) and whether the person owned the home (LEJEV_EGEN_BOLIG) in that year and the one before, because a new loan has no old unpaid interest;
- a new bank: the first year with a deposit account of one's own (EJERSTATU_KOD 0) at a lender where one had none in any year before since 2008. The cells have the person's first year in IND;
- a joint account: the first year in which a couple has a joint account for deposits (code 4). The chance to have one begins when two people who live together own their home, so the unit is the couple and
  the cells have the first of the unbroken years in which they were each other's partner in BEF and one of them owned the home. Their numbers are added up.
In all three the event is in 2012 to 2015, the cells have the year, and the comparison is with everybody in the cell to whom it had not happened up to the end of that year.
- Only people aged 20 to 61 in that year who are in BEF, IND and AKM in all seven years count (both of a couple); for deaths and births everybody alive at the end of the year.
- Looked at, from three years before to three years after: pay (LOENMV_13, with the zeros), work (SOCIO13 110 to 139), benefits (OFF_OVERFORSEL_13), medicine (rows in LMDB), hospital (a row in SYHB) and
  debt to banks (BANKGAELD above 0). For each the difference in every year (7 numbers) and how far it moved from the year before (6 numbers). The three years before show whether a job loss leads to the event.
  And the share that dies in the three years after, that has a child in the three years after, and that had one in the three years up to the event.
  Men and women for the first two, couples for the third, 81 numbers each: 405. **14 of them cannot differ**: the cells of arrears hold everybody's past of debt, so the debt of men and women from the first of
  the seven years to the year itself is the same on both sides (4 differences and 3 moves each). They are printed as 0 and are no evidence; 391 are.
- Sampling noise: the variance of a random draw from a cell is known.
- Band, fixed beforehand: no number further from 0 than BAND standard errors. If nothing is there, one of the 405 is further away in at most 1 of 100 draws of the registers.

For 100,000 people. With 10,000 the numbers are shown and the same band holds, but it finds only large effects.
Run: python3 sandbox/check_no_effect_accounts.py [<folder of CSVs>]     (exit code 1 if a number is outside)"""
import csv, os, sys
from collections import Counter, defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
FIRST, EVENTS, AROUND, AGES = 2008, range(2012, 2016), range(-3, 4), (20, 61)
WHAT = ("pay", "work", "benefits", "medicine", "hospital", "debt")
POINTS = ("work", "hospital", "debt")
CHANGES = (0, 1, 3, 4, 5, 6)
CLAIMS = 5 * (len(WHAT) * (7 + 6) + 3)
FIXED = 14          # numbers that cannot differ, because the cells hold them (having or not having a debt before the arrears)
BAND = NormalDist().inv_cdf(1 - 0.01 / CLAIMS / 2)          # Bonferroni: 1 per cent for all numbers together


def main(folder):
    def read(f, *cols):
        with open(os.path.join(folder, f + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            at = {c: k for k, c in enumerate(next(rd))}
            pick = [at[c] for c in cols]
            for r in rd:
                yield [r[k] for k in pick]
    sex, born, value, child = {}, {}, {}, defaultdict(set)
    debt, owns, banks, entered, run = defaultdict(str), defaultdict(str), defaultdict(set), {}, {}
    arrears, moved, joint = {}, {}, {}                          # person or couple -> the year it happened first
    dead = {q: int(d[:4]) for q, d in read("DOD2025", "PNR", "DODDATO")}
    for d, *parents in read("FTBARN2025", "FOED_DAG", "MOR1", "FAR1"):
        for p in parents:
            child[p].add(int(d[:4]))
    unit = {}                                                   # (couple, year) -> first year of the unbroken years as owners of their home
    for y in range(FIRST, EVENTS[-1] + 4):
        partner = {}
        for q, s, b, a, e in read(f"BEF{y}12", "PNR", "KOEN", "FOED_DAG", "AEGTE_ID", "E_FAELLE_ID"):
            sex[q], born[q], partner[q] = s, int(b[:4]), a or e
        work = {q: 100 * (110 <= int(s) <= 139) for q, s in read(f"AKM{y}12", "PNR", "SOCIO13")}
        drug, stay = Counter(), {q for q, in read(f"SYHB{y}", "PNR")}
        with open(os.path.join(folder, f"LMDB{y}12.csv"), encoding="utf-8") as fh:
            k = next(fh).rstrip("\n").split(",").index("PNR")
            for line in fh:
                drug[line.split(",", k + 1)[k]] += 1
        home = {}
        for q, pay, ben, owed, own in read(f"IND{y}12", "PNR", "LOENMV_13", "OFF_OVERFORSEL_13", "BANKGAELD", "LEJEV_EGEN_BOLIG"):
            entered.setdefault(q, y)
            home[q] = int(own) > 0
            debt[q] = debt[q].rjust(y - FIRST) + "01"[int(owed) > 0]
            owns[q] = owns[q].rjust(y - FIRST) + "01"[home[q]]
            if y >= EVENTS[0] - 3 and q in work:
                value[q, y] = int(pay), work[q], int(ben), drug[q], 100 * (q in stay), 100 * (int(owed) > 0)
        now = {}
        for q, own in home.items():
            p = partner[q]
            if p and q < p and p in home and (own or home[p]):
                now[q, p] = run.get((q, p), y)
                unit[(q, p), y] = now[q, p]
        run = now
        if y > EVENTS[-1]:
            continue
        for q, m in read(f"RAW_URTE_PERS{y}12", "PNR", "REST_MARK_KOD"):
            if m == "2":
                arrears.setdefault(q, y)
        fresh, pairs = defaultdict(set), defaultdict(set)
        for q, op, ib, nr, code in read(f"RAW_IRTE_PERS{y}12", "PNR", "OP_SE_NR", "IBERT_SE_NR", "KTO_NR", "EJERSTATU_KOD"):
            if code == "0":
                fresh[q].add(ib or op)
            else:
                pairs[nr].add(q)
        for q, b in fresh.items():
            if q in banks and b - banks[q]:
                moved.setdefault(q, y)
            banks[q] |= b
        for v in pairs.values():
            joint.setdefault(tuple(sorted(v)), y)
    outside, tested = [], 0
    print(f"{folder}\nband: {BAND:.2f} standard errors for each of {CLAIMS} numbers (1 per cent for all together)")

    def people(s, first, past):
        """(year, cell, people of the unit) of everybody of this sex to whom it had not happened before that year."""
        for q in sorted(debt):
            for e in EVENTS:
                if sex[q] == s and first.get(q, 9999) >= e and AGES[0] <= e - born[q] <= AGES[1] and (cell := past(q, e)) is not None:
                    yield e, cell, q, (q,)

    def couples():
        for (c, e), start in sorted(unit.items()):
            if e in EVENTS and start > FIRST and joint.get(c, 9999) >= e and all(AGES[0] <= e - born[q] <= AGES[1] for q in c):
                yield e, start, c, c
    in_debt = lambda q, e: (debt[q][:e - FIRST + 1], owns[q][e - FIRST - 1:e - FIRST + 1]) if len(debt[q]) > e - FIRST and debt[q][e - FIRST] == "1" else None
    since = lambda q, e: entered[q] if entered[q] < e and len(debt[q]) > e - FIRST else None
    groups = [("arrears, men", arrears, people("1", arrears, in_debt)), ("arrears, women", arrears, people("2", arrears, in_debt)),
              ("a new bank, men", moved, people("1", moved, since)), ("a new bank, women", moved, people("2", moved, since)), ("a joint account, couples", joint, couples())]
    for name, first, units in groups:
        out, n1_, n0_ = [[0.0, 0.0, 0.0] for _ in range(13 * len(WHAT) + 3)], 0, 0          # per number: sum of the differences, its variance, sum of the means of the cells
        cells, alive = defaultdict(list), defaultdict(list)
        for e, cell, u, who in units:
            alive[e, cell].append((u, who))
            if all((q, e + k) in value for q in who for k in AROUND):
                cells[e, cell].append((u, who))

        def add(t, e, who, x):
            n, n1 = len(who), sum(first.get(u) == e for u, _ in who)
            if not 0 < n1 < n:
                return 0, 0
            m = sum(x) / n
            t[0] += sum(v - m for (u, _), v in zip(who, x) if first.get(u) == e) * n / (n - n1)
            t[1] += n1 * (n - n1) / n * sum((v - m) ** 2 for v in x) / (n - 1) * (n / (n - n1)) ** 2
            t[2] += n1 * m
            return n1, n - n1
        for (e, _), who in alive.items():
            add(out[-3], e, who, [100 * sum(e < dead.get(q, 9999) <= e + 3 for q in w) for _, w in who])
            add(out[-2], e, who, [100 * any(e < c <= e + 3 for q in w for c in child.get(q, ())) for _, w in who])
            add(out[-1], e, who, [100 * any(e - 3 < c <= e for q in w for c in child.get(q, ())) for _, w in who])
        for (e, _), who in cells.items():
            for w in range(len(WHAT)):
                level = [[sum(value[q, e + k][w] for q in p) for _, p in who] for k in AROUND]
                for j, x in enumerate(level + [[a - c for a, c in zip(level[k], level[2])] for k in CHANGES]):
                    a, b = add(out[13 * w + j], e, who, x)
            n1_, n0_ = n1_ + a, n0_ + b
        print(f"\n{name}: {n1_:,} first in {EVENTS[0]} to {EVENTS[-1]}, {n0_:,} others. The difference and, in brackets, in standard errors; pay, benefits and medicine in per cent of the others, the rest in points")
        for w, what in enumerate(WHAT):
            cols = []
            for j in range(13):
                d, v, _ = out[13 * w + j]
                z = d / v ** 0.5 if v else 0.0
                base = n1_ if what in POINTS else (out[13 * w + (j if j < 7 else 2)][2] / 100 or 1)
                cols.append(f"{d / (base or 1):+.1f} ({z:+.1f})")
                tested += v > 0
                if abs(z) > BAND:
                    k = AROUND[j] if j < 7 else AROUND[CHANGES[j - 7]]
                    outside.append(f"{name}, {what}, year {k:+d}{'' if j < 7 else ' against the year before'}: {z:+.1f}")
            print(f"  {what:<9} years -3 to +3: " + "  ".join(cols[:7]))
            print(f"  {'':<9} from year -1:   " + "  ".join(cols[7:9] + ["    -     "] + cols[9:]))
        for t, what in zip(out[-3:], ("dies in the three years after", "has a child in the three years after", "had a child in the three years up to it")):
            z = t[0] / t[1] ** 0.5 if t[1] else 0.0
            tested += t[1] > 0
            print(f"  {what}: standard errors {z:+.1f}")
            if abs(z) > BAND:
                outside.append(f"{name}, {what}: {z:+.1f}")
    print(f"\n{tested - len(outside)} of {tested} inside the band ({CLAIMS - tested} more cannot differ, because the cells hold them)" + ("; outside: " + "; ".join(outside[:8]) + (f"; and {len(outside) - 8} more" if len(outside) > 8 else "") if outside else ""))
    if tested < CLAIMS - FIXED:
        print(f"FAIL: only {tested} of the {CLAIMS - FIXED} numbers have something to compare")
        return True
    print("PASS: nothing around arrears, a new bank or a joint account but noise" if not outside else "FAIL")
    return bool(outside)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
