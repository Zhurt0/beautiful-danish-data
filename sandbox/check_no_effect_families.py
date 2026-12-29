"""Tests that nothing happens around a child's first year in day care (DAGI) or first placement in care (BUA): to the child or to the parents' pay, work and benefits.

Written and committed, with its groups, years and band, before the first line of families_register.py. It has the form of check_no_effect.py (first stays in hospital).
Both events are drawn from the child's age (and municipality, for day care; sex, for a placement) and nothing else, so there is nothing to find. In Denmark there is: this is a test of the files and not a result.

- Day care: the first year a child has a row in DAGI, if it is 2009 to 2014. Compared with children of the same sex and birth year who live in the same municipality at the end of that year and have had no row yet.
- Placement: the first year a child is in BUA, if it is 2009 to 2015. Compared with children of the same sex and birth year in the same region who have not been in BUA yet.
- A birth lowers the mother's pay here. Both sides had their child in the same year, so that is the same for both.
- Looked at, from the year before to three years after: any prescription (LMDB) and any stay in hospital (SYHB) of the child; pay (LOENMV_13, with the zeros), work (SOCIO13 110 to 139) and benefits
  (OFF_OVERFORSEL_13) of the mother and of the father. For each the difference in every year (5 numbers) and how far it moved from the year before (4 numbers). Parents count if they are in IND and AKM in all five years.
- Deaths of the children in the three years after. One number for each event.
- Sampling noise: those with the event are taken as a random draw from their cell; the variance of such a draw is known.
- Band, fixed beforehand: no number further from 0 than BAND standard errors. If nothing is there, one of all of them is further away in at most 1 of 100 draws.

For 100,000 people. With 10,000 the numbers are shown and the same band holds, but it finds only large effects.
Run: python3 sandbox/check_no_effect_families.py [<folder of CSVs>]     (exit code 1 if a number is outside)"""
import csv, os, sys
from collections import defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
AROUND = range(-1, 4)
EVENTS = {"day care": range(2009, 2015), "placement": range(2009, 2016)}
WHAT = [("child", "medicine"), ("child", "hospital")] + [(who, what) for who in ("mother", "father") for what in ("pay", "work", "benefits")]
NUMBERS = 2 * len(AROUND) - 1
CLAIMS = len(EVENTS) * (len(WHAT) * NUMBERS + 1)
BAND = NormalDist().inv_cdf(1 - 0.01 / CLAIMS / 2)          # Bonferroni: 1 per cent for all numbers together


def main(folder):
    def read(f):
        return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
    years = range(2008, 2019)
    child, where, adult, sick = {}, {}, {}, defaultdict(set)      # child -> sex, birth year, parents; (child, year) -> municipality, region; (person, year) -> pay, work, benefits
    for y in years:
        for r in read(f"BEF{y}12.csv"):
            if int(r["ALDER"]) <= 22:
                child[r["PNR"]] = (r["KOEN"], int(r["FOED_DAG"][:4]), r["MOR_ID"], r["FAR_ID"])
                where[r["PNR"], y] = (r["KOM"], r["REG"])
    parents = {q for c in child.values() for q in c[2:] if q}
    for y in years:
        work = {r["PNR"]: 100 * (110 <= int(r["SOCIO13"]) <= 139) for r in read(f"AKM{y}12.csv") if r["PNR"] in parents}
        for r in read(f"IND{y}12.csv"):
            if r["PNR"] in work:
                adult[r["PNR"], y] = (int(r["LOENMV_13"]), work[r["PNR"]], int(r["OFF_OVERFORSEL_13"]))
        with open(os.path.join(folder, f"LMDB{y}12.csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            k = next(rd).index("PNR")
            sick["medicine", y] = {r[k] for r in rd} & child.keys()
        sick["hospital", y] = {r["PNR"] for r in read(f"SYHB{y}.csv")} & child.keys()
    died = {r["PNR"]: int(r["DODDATO"][:4]) for r in read(next(f for f in sorted(os.listdir(folder)) if f.startswith("DOD2")))}
    first = {k: {} for k in EVENTS}
    for y in range(2008, 2015):
        for r in read(f"DAGI{y}.csv"):
            first["day care"].setdefault(r["PNR"], y)
    for r in sorted(read("BUA2015.csv"), key=lambda r: r["SAG_VFRA"]):
        first["placement"].setdefault(r["PNR"], int(r["SAG_VFRA"][:4]))
    outside, tested = [], 0

    def add(t, x, one):
        """One more cell: the difference of those with the event (one) from those without, and its variance."""
        n, n1 = len(x), sum(one)
        if not 0 < n1 < n:
            return
        m = sum(x) / n
        more = sum(v - m for v, o in zip(x, one) if o)
        t[0] += more * n / (n - n1)
        t[1] += n1 * (n - n1) / n * sum((v - m) ** 2 for v in x) / (n - 1) * (n / (n - n1)) ** 2
        t[2] += n1 * (m - more / (n - n1))          # the mean of the others, which the printed per cent are of
        t[3] += n1
    print(f"{folder}\nband: {BAND:.2f} standard errors for each of {CLAIMS} numbers (1 per cent for all together)")
    for kind, events in EVENTS.items():
        when, out = first[kind], defaultdict(lambda: [0.0, 0.0, 0.0, 0])          # sum of the differences, its variance, sum of the means of the cells, children with the event
        oldest = 13 if kind == "day care" else 17
        for e in events:
            cells = defaultdict(list)
            for q, (s, b, *_) in child.items():
                if (q, e) in where and 0 <= e - b <= oldest and when.get(q, 9999) >= e:
                    cells[s, b, where[q, e][kind == "placement"]].append(q)
            for who in cells.values():
                one = [when.get(q) == e for q in who]
                if not any(one):
                    continue
                add(out["died"], [100 * (e < died.get(q, 9999) <= e + 3) for q in who], one)
                for w, (person, what) in enumerate(WHAT):
                    if person == "child":
                        keep, level = one, [[100 * (q in sick[what, e + k]) for q in who] for k in AROUND]
                    else:
                        ids = [child[q][2 if person == "mother" else 3] for q in who]
                        have = [all((p, e + k) in adult for k in AROUND) for p in ids]
                        j = ("pay", "work", "benefits").index(what)
                        keep, level = [o for o, h in zip(one, have) if h], [[adult[p, e + k][j] for p, h in zip(ids, have) if h] for k in AROUND]
                    for i, x in enumerate(level + [[a - c for a, c in zip(level[k], level[0])] for k in range(1, len(AROUND))]):
                        add(out[w, i], x, keep)
        print(f"\n{kind}: {out['died'][3]:,} first ones in {events[0]} to {events[-1]}. The difference and, in brackets, in standard errors; pay and benefits in per cent of the others, the rest in points")

        def show(at, label, base):
            nonlocal tested
            d, v, _, n1 = out[at]
            z = d / v ** 0.5 if v else 0.0
            tested += v > 0
            if abs(z) > BAND:
                outside.append(f"{kind}, {label}: {z:+.1f}")
            return f"{d / (base or 1):+.1f} ({z:+.1f})"
        for w, (person, what) in enumerate(WHAT):
            cols = []
            for i in range(NUMBERS):
                k = AROUND[i] if i < len(AROUND) else i - len(AROUND)
                base = out[w, i if i < len(AROUND) else 0][2] / 100 if what in ("pay", "benefits") else out[w, i][3]
                cols.append(show((w, i), f"{person}, {what}, year {k:+d}{'' if i < len(AROUND) else ' against the year before'}", base))
            print(f"  {person + ' ' + what:<16} years -1 to +3: " + "  ".join(cols[:len(AROUND)]))
            print(f"  {'':<16} from year -1:   " + "  ".join(["    -     "] + cols[len(AROUND):]))
        print(f"  {'child death':<16} in the three years after: " + show("died", "death", out["died"][3]))
    print(f"\n{CLAIMS - len(outside)} of {CLAIMS} inside the band ({tested} of them with children on both sides)" + ("; outside: " + "; ".join(outside[:8]) + (f"; and {len(outside) - 8} more" if len(outside) > 8 else "") if outside else ""))
    ok = not outside and tested == CLAIMS
    print("PASS: nothing around day care or a placement but noise" if ok else "FAIL")
    return not ok


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
