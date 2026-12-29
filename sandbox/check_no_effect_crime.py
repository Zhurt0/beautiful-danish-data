"""Tests that an event study around becoming a victim of a crime, or around going to prison, finds nothing: neither changes anybody's pay, work, benefits, medicine or death, and none of them brings one.

Written and committed, with its groups, years and band, before the first line of victims_register.py and imprisonment_register.py. It has the form of check_no_effect_homes.py.

- A victim: the first year since 2008 in which a person has a row in KROF, if it is 2011 to 2018.
- A prison term: the first such year of a row in KRIN with IND_FGSLKOD 5 (serving a sentence). THAT NOTHING HAPPENS TO PAY AND WORK IS A FLAW OF DATAMARK, not of the register: the lives were made without prison. The test is here to show
  that the register adds no effect of its own on top. **Hospital is not tested for prison**: the days inside are laid so that nobody is in a hospital, gives birth or is a victim while in prison,
  so stays in hospital must be a little fewer in those years. That is wanted.
- Ages 23 to 61 in that year. Compared with: everybody of the same sex, birth year and region (REG in the December before) without such an event up to the end of that year.
- A birth lowers pay here, so a woman with a child (MOR_ID in BEF) born from 2007 to three years after the year is left out, on both sides.
  Only people who are in BEF, IND and AKM in all seven years count.
- Looked at, from three years before to three years after: pay (LOENMV_13, with the zeros), work (SOCIO13 110 to 139), benefits (OFF_OVERFORSEL_13), any prescription in the year (LMDB),
  and for victims any stay in hospital in the year (SYHB; it ends in 2018, so for events of 2011 to 2015 only). For each the difference in every year (7 numbers) and how far
  it moved from the year before (6 numbers).
- Deaths: of the people of 23 to 89 who are alive at the end of the year, how many die in the three years after it. One number for each event and sex, births left in.
- Sampling noise: those with the event are taken as a random draw from their cell of year, sex, birth year and region; the variance of such a draw is known.
- Band, fixed beforehand: no number further from 0 than BAND standard errors. If nothing is there, one of all of them is further away in at most 1 of 100 draws.

For 100,000 people. With 10,000 the numbers are shown and the same band holds, but it finds only large effects.
Run: python3 sandbox/check_no_effect_crime.py [<folder of CSVs>]     (exit code 1 if a number is outside)"""
import csv, os, sys
from collections import defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS, AROUND, AGES, OLD = range(2011, 2019), range(-3, 4), (23, 61), (23, 89)
WHAT = ("pay", "work", "benefits", "medicine", "hospital")
LAST = {"hospital": 2018}                                  # the last year of the register an outcome comes from
KINDS = {"victim": WHAT, "prison": WHAT[:4]}                # event -> the outcomes that are tested for it
CLAIMS = 2 * sum(13 * len(v) + 1 for v in KINDS.values())
BAND = NormalDist().inv_cdf(1 - 0.01 / CLAIMS / 2)         # Bonferroni: 1 per cent for all numbers together


def events(read):
    """The first year as a victim and the first year a prison term begins, by person."""
    first = {k: {} for k in KINDS}
    for y in range(2008, EVENTS[-1] + 1):
        for r in read(f"KROF{y}12.csv"):
            first["victim"].setdefault(r["PNR"], y)
        for r in read(f"KRIN{y}12.csv"):
            if r["IND_FGSLKOD"] == "5":
                first["prison"].setdefault(r["PNR"], y)
    return first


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
    first = events(read)
    whole = {q for q in born if any((q, y) in value for y in range(EVENTS[0] - 3, EVENTS[-1] + 4))}
    outside, tested = [], 0

    def add(t, x, one, n1, n):
        """One more cell: the difference of those with the event (one) from those without, and its variance."""
        m = sum(x) / n
        more = sum(v - m for v, o in zip(x, one) if o)
        t[0] += more * n / (n - n1)
        t[1] += n1 * (n - n1) / n * sum((v - m) ** 2 for v in x) / (n - 1) * (n / (n - n1)) ** 2
        t[2] += n1 * (m - more / (n - n1))          # the mean of the others, which the printed per cent are of
        t[3] += n1
    print(f"{folder}\nband: {BAND:.2f} standard errors for each of {CLAIMS} numbers (1 per cent for all together)")
    for kind, outcomes in KINDS.items():
        when = first[kind]
        for s, name in (("1", "men"), ("2", "women without a birth")):
            out, n1_, n0_ = defaultdict(lambda: [0.0, 0.0, 0.0, 0]), 0, 0          # sum of the differences, its variance, sum of the means of the cells, people with the event
            for e in EVENTS:
                cells, alive = defaultdict(list), defaultdict(list)
                for q, b in born.items():
                    if sex[q] != s or when.get(q, 9999) < e or (q, e - 1) not in region:
                        continue
                    if OLD[0] <= e - b <= OLD[1] and (q, e) in region:
                        alive[b, region[q, e - 1]].append(q)
                    if q in whole and AGES[0] <= e - b <= AGES[1] and all((q, e + k) in value for k in AROUND) and not any(c <= e + 3 for c in child.get(q, ())):
                        cells[b, region[q, e - 1]].append(q)
                for who in cells.values():
                    one = [when.get(q) == e for q in who]
                    n, n1 = len(who), sum(one)
                    if not 0 < n1 < n:
                        continue
                    n1_, n0_ = n1_ + n1, n0_ + n - n1
                    for w, what in enumerate(outcomes):
                        if e + AROUND[-1] > LAST.get(what, 9999):
                            continue
                        level = [[value[q, e + k][w] for q in who] for k in AROUND]
                        for j, x in enumerate(level + [[a - c for a, c in zip(level[k], level[2])] for k in (0, 1, 3, 4, 5, 6)]):
                            add(out[w, j], x, one, n1, n)
                for who in alive.values():
                    one = [when.get(q) == e for q in who]
                    n, n1 = len(who), sum(one)
                    if 0 < n1 < n:
                        add(out["died"], [100 * (e < died.get(q, 9999) <= e + 3) for q in who], one, n1, n)
            print(f"\n{kind}, {name}: {n1_:,} first ones in {EVENTS[0]} to {EVENTS[-1]}, {n0_:,} times somebody without one. The difference and, in brackets, in standard errors; pay and benefits in per cent of the others, the rest in points")

            def show(at, label, base, scored):
                nonlocal tested
                d, v, _, n1 = out[at]
                z = d / v ** 0.5 if v else 0.0
                if scored:
                    tested += v > 0
                    if abs(z) > BAND:
                        outside.append(f"{kind}, {name}, {label}: {z:+.1f}")
                return f"{d / (base or 1):+.1f} ({z:+.1f})"
            for w, what in enumerate(outcomes):
                cols = []
                for j in range(13):
                    k = AROUND[j] if j < 7 else (-3, -2, 0, 1, 2, 3)[j - 7]
                    base = out[w, j][3] if what not in ("pay", "benefits") else out[w, j if j < 7 else 2][2] / 100
                    cols.append(show((w, j), f"{what}, year {k:+d}{'' if j < 7 else ' against the year before'}", base, True))
                print(f"  {what:<9} years -3 to +3: " + "  ".join(cols[:7]))
                print(f"  {'':<9} from year -1:   " + "  ".join(cols[7:9] + ["    -     "] + cols[9:]))
            print(f"  {'death':<9} in the three years after: " + show("died", "death", out["died"][3], True))
    print(f"\n{CLAIMS - len(outside)} of {CLAIMS} inside the band ({tested} of them with people on both sides)" + ("; outside: " + "; ".join(outside[:8]) + (f"; and {len(outside) - 8} more" if len(outside) > 8 else "") if outside else ""))
    ok = not outside and tested == CLAIMS
    print("PASS: nothing around becoming a victim or going to prison but noise" if ok else "FAIL")
    return not ok


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
