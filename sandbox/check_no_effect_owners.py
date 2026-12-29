"""Tests that an event study with the registers of owners finds nothing where nothing was put in. Three events:

- A first home: the first year in which a person is in EJER (owner of a home on 1 October), if it is 2011 to 2018. A home given up: the first year in which an owner of the year before is not in EJER, the same years.
  Neither changes anybody's pay, work, benefits, medicine, hospital stays or death.
- A first birth: a child does not make its mother an owner, nor a holder of a co-operative home (FORMAND). A home's owner is one state for the whole stay, read off the wealth of all its years. If a birth changed that
  wealth, a mother would look like less of an owner already before the birth: this is why the years before are tested too.

Written and committed, with its groups, years and band, before the first line of owners_register.py. Its form is that of check_no_effect_homes.py.

- Pay and the like: ages 23 to 61 in the year of the event. Compared with everybody of the same sex, birth year and region (REG in the December before) without such an event up to the end of that year. Owners have more
  wealth and so more pay in every year, as in life; so only the changes from the year before are tested, not the levels, which are shown. A birth lowers pay here and brings moves, so a woman with a child
  born from 2007 to three years after the year is left out, on both sides. Only people who are in BEF, IND and AKM in all seven years count.
  Looked at, from three years before to three years after: pay (LOENMV_13, with the zeros), work (SOCIO13 110 to 139), benefits (OFF_OVERFORSEL_13), any prescription in the year (LMDB), any stay in hospital
  (SYHB; it ends in 2018, so for events of 2011 to 2015 only).
- Deaths: of the people of 23 to 89 alive at the end of the year, how many die in the three years after it. A first home only: many a home is given up by the old because they move away or lose a partner.
- A first birth: women of 21 to 45 in the year, compared with women of the same birth year and region who lived with or without a partner in the December before, as she did, and had no child before the year or in it.
  Births here depend on nothing else. Tested: the share in EJER and in FORMAND from three years before to the year after, and the change from the year before. Two and three years after are shown: a couple
  with a child of its own parts less often here, and so keeps its home longer.
- Sampling noise: those with the event are taken as a random draw from their cell; the variance of such a draw is known. People move in households, which this leaves out.
- Band, fixed beforehand: no number further from 0 than BAND standard errors. If nothing is there, one of all of them is further away in at most 1 of 100 draws.

For 100,000 people. With 10,000 the numbers are shown and the same band holds, but it finds only large effects.
Run: python3 sandbox/check_no_effect_owners.py [<folder of CSVs>]     (exit code 1 if a number is outside)"""
import csv, os, sys
from collections import defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS, AROUND, AGES, OLD, MOTHERS = range(2011, 2019), range(-3, 4), (23, 61), (23, 89), (21, 45)
WHAT = ("pay", "work", "benefits", "medicine", "hospital")
LAST = {"hospital": 2018}                                  # the last year of the register an outcome comes from
KINDS = ("a first home", "a home given up")
HOLD = ("owner", "co-operative")
CHANGES = (-3, -2, 0, 1, 2, 3)
CLAIMS = 2 * len(KINDS) * len(WHAT) * len(CHANGES) + 2 + len(HOLD) * (5 + 2)
BAND = NormalDist().inv_cdf(1 - 0.01 / CLAIMS / 2)         # Bonferroni: 1 per cent for all numbers together


def main(folder):
    def read(f):
        return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
    sex, born, region, couple, child, value = {}, {}, {}, set(), defaultdict(set), {}
    for y in range(2007, EVENTS[-1] + 4):
        for r in read(f"BEF{y}12.csv"):
            q = r["PNR"]
            sex[q], born[q] = r["KOEN"], int(r["FOED_DAG"][:4])
            region[q, y] = r["REG"]
            if r["E_FAELLE_ID"]:
                couple.add((q, y))
            if r["MOR_ID"]:
                child[r["MOR_ID"]].add(born[q])
        if y >= EVENTS[0] - 3:
            work = {r["PNR"]: 100 * (110 <= int(r["SOCIO13"]) <= 139) for r in read(f"AKM{y}12.csv")}
            with open(os.path.join(folder, f"LMDB{y}12.csv"), encoding="utf-8", newline="") as fh:
                rd = csv.reader(fh)
                k = next(rd).index("PNR")
                medicine = {r[k] for r in rd}
            hospital = {r["PNR"] for r in read(f"SYHB{y}.csv")} if y <= LAST["hospital"] else ()
            for r in read(f"IND{y}12.csv"):
                q = r["PNR"]
                if q in work and (q, y) in region:
                    value[q, y] = (int(r["LOENMV_13"]), work[q], int(r["OFF_OVERFORSEL_13"]), 100 * (q in medicine), 100 * (q in hospital))
    died = {r["PNR"]: int(r["DODDATO"][:4]) for r in read(next(f for f in sorted(os.listdir(folder)) if f.startswith("DOD2")))}
    years = range(EVENTS[0] - 3, EVENTS[-1] + 4)
    owns = {y: {r["PNR"] for r in read(f"EJER{y}.csv")} for y in years}
    holds = {"owner": owns, "co-operative": {y: {r["PNR"] for r in read(f"FORMAND{y}.csv")} for y in years}}
    first = {k: {} for k in KINDS}
    for y in years:
        for q in owns[y]:
            first["a first home"].setdefault(q, y)
        for q in owns.get(y - 1, set()) - owns[y]:
            if (q, y) in region:                           # still living
                first["a home given up"].setdefault(q, y)
    whole = {q for q in born if any((q, y) in value for y in years)}
    outside, tested = [], 0

    def add(t, x, one):
        """One more cell: the difference of those with the event (one) from those without, and its variance."""
        n, n1 = len(x), sum(one)
        m = sum(x) / n
        more = sum(v - m for v, o in zip(x, one) if o)
        t[0] += more * n / (n - n1)
        t[1] += n1 * (n - n1) / n * sum((v - m) ** 2 for v in x) / (n - 1) * (n / (n - n1)) ** 2
        t[2] += n1 * (m - more / (n - n1))          # the mean of the others, which the printed per cent are of
        t[3] += n1

    def show(t, label, base, scored):
        nonlocal tested
        d, v = t[0], t[1]
        z = d / v ** 0.5 if v else 0.0
        if scored:
            tested += v > 0
            if abs(z) > BAND:
                outside.append(f"{label}: {z:+.1f}")
        return f"{d / (base or 1):+.1f} ({z:+.1f})"
    empty = lambda: defaultdict(lambda: [0.0, 0.0, 0.0, 0])   # sum of the differences, its variance, sum of the means of the cells, people with the event
    print(f"{folder}\nband: {BAND:.2f} standard errors for each of {CLAIMS} numbers (1 per cent for all together)")
    for kind in KINDS:
        when = first[kind]
        for s, name in (("1", "men"), ("2", "women without a birth")):
            out, n1_, n0_ = empty(), 0, 0
            for e in EVENTS:
                cells = defaultdict(list)
                for q in whole:
                    b = born[q]
                    if sex[q] == s and when.get(q, 9999) >= e and AGES[0] <= e - b <= AGES[1] and all((q, e + k) in value for k in AROUND) and not any(2007 <= c <= e + 3 for c in child.get(q, ())):
                        if kind == KINDS[0] or q in owns[e - 1]:        # who gives a home up had one: compared with other owners
                            cells[b, region[q, e - 1]].append(q)
                for who in cells.values():
                    one = [when.get(q) == e for q in who]
                    n, n1 = len(who), sum(one)
                    if not 0 < n1 < n:
                        continue
                    n1_, n0_ = n1_ + n1, n0_ + n - n1
                    for w, what in enumerate(WHAT):
                        if e + AROUND[-1] > LAST.get(what, 9999):
                            continue
                        level = {k: [value[q, e + k][w] for q in who] for k in AROUND}
                        for k in AROUND:
                            add(out[w, "level", k], level[k], one)
                            if k != -1:
                                add(out[w, "change", k], [a - c for a, c in zip(level[k], level[-1])], one)
            print(f"\n{kind}, {name}: {n1_:,} in {EVENTS[0]} to {EVENTS[-1]}, {n0_:,} times somebody without. The difference and, in brackets, in standard errors; pay and benefits in per cent of the others, the rest in points")
            for w, what in enumerate(WHAT):
                base = lambda k: out[w, "level", k][3] if what not in ("pay", "benefits") else out[w, "level", k][2] / 100
                print(f"  {what:<9} years -3 to +3: " + "  ".join(show(out[w, "level", k], "", base(k), False) for k in AROUND) + "   (not tested)")
                print(f"  {'':<9} from year -1:   " + "  ".join("    -     " if k == -1 else show(out[w, "change", k], f"{kind}, {name}, {what}, year {k:+d}", base(-1), True) for k in AROUND))
    for s, name in (("1", "men"), ("2", "women")):
        when, out = first["a first home"], empty()
        for e in EVENTS:
            alive = defaultdict(list)
            for q, b in born.items():
                if sex[q] == s and when.get(q, 9999) >= e and OLD[0] <= e - b <= OLD[1] and (q, e) in region and (q, e - 1) in region:
                    alive[b, region[q, e - 1]].append(q)
            for who in alive.values():
                one = [when.get(q) == e for q in who]
                if 0 < sum(one) < len(who):
                    add(out[0], [100 * (e < died.get(q, 9999) <= e + 3) for q in who], one)
        print(f"\na first home, {name}: deaths in the three years after, in points: " + show(out[0], f"a first home, {name}, death", out[0][3], True))
    out, n1_, n0_ = empty(), 0, 0
    for e in EVENTS:
        cells = defaultdict(list)
        for q, b in born.items():
            if sex[q] == "2" and MOTHERS[0] <= e - b <= MOTHERS[1] and all((q, e + k) in region for k in AROUND) and min(child.get(q, (9999,))) >= e:
                cells[b, region[q, e - 1], (q, e - 1) in couple].append(q)
        for who in cells.values():
            one = [min(child.get(q, (9999,))) == e for q in who]
            n, n1 = len(who), sum(one)
            if not 0 < n1 < n:
                continue
            n1_, n0_ = n1_ + n1, n0_ + n - n1
            for h in HOLD:
                level = {k: [100 * (q in holds[h][e + k]) for q in who] for k in AROUND}
                for k in AROUND:
                    add(out[h, "level", k], level[k], one)
                    if k >= 0:
                        add(out[h, "change", k], [a - c for a, c in zip(level[k], level[-1])], one)
    print(f"\na first birth: {n1_:,} mothers in {EVENTS[0]} to {EVENTS[-1]}, {n0_:,} times a woman without a child. In points; two and three years after are not tested")
    for h in HOLD:
        print(f"  {h:<13} mothers, per cent, years -3 to +3: " + "  ".join(f"{(out[h, 'level', k][2] + out[h, 'level', k][0]) / max(out[h, 'level', k][3], 1):.1f}" for k in AROUND))
        print(f"  {'':<13} difference:       " + "  ".join(show(out[h, "level", k], f"a first birth, {h}, year {k:+d}", out[h, "level", k][3], k <= 1) for k in AROUND))
        print(f"  {'':<13} from year -1:     " + "  ".join(show(out[h, "change", k], f"a first birth, {h}, year {k:+d} against the year before", out[h, "change", k][3], k <= 1) for k in (0, 1, 2, 3)))
    print(f"\n{CLAIMS - len(outside)} of {CLAIMS} inside the band ({tested} of them with people on both sides)" + ("; outside: " + "; ".join(outside[:8]) + (f"; and {len(outside) - 8} more" if len(outside) > 8 else "") if outside else ""))
    ok = not outside and tested == CLAIMS
    print("PASS: nothing around a home or a birth but noise" if ok else "FAIL")
    return not ok


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
