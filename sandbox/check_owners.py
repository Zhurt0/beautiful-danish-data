"""Tests of the registers of owners (EJER, EJVK, EJSA, FORMEJER, FORMAND) against published numbers that the draw does not use.

The list is tests_owners.csv; this program counts and compares. Both were committed before the first line of owners_register.py and before any build with it.
The 360 tests of who has a co-operative home (FORMAND) and the 16 of the number of sales (EJSA) are in tests_homes.csv: what they ask was drawn with the homes.

What had been looked at before: a prototype outside the repository had counted rows of FORMEJER for one year (J2014), and the share of families in an owner's home was known from the homes (K). Nothing of the
other groups had been counted. The size of the real FORMEJER (J) is a test the design cannot pass: nobody here has more than three properties.

- Expected: the published share or average. The people do not change with these registers, so the numbers are fixed; they hold for 100,000 people and the published seed only.
- Band: 99 per cent (2.576 standard errors) of the noise of 100,000 people. For averages it is worked out from the build itself; for the flats among sales it is that of 1,015 sales a year.
- A miss stays a miss: neither the recipe nor a band is changed to pass a test.

What the groups ask, and how far they are independent of the draw:
- J: rows of FORMEJER. H: families with real estate, G: its mean value per family, both for the country and the five regions. FORMEJER only splits KOEJD in IND into its parts, so a miss is a fault of KOEJD, which
  follows sex and age and knows no municipality.
- T: flats among the one-family houses and flats people own. The kind of house is drawn from a table of dwellings (BOL104, 2010), not from this one (EJDFOE1).
- K: homes in EJER among all homes. Who owns is read off KOEJD, never drawn.
- P: mean price in free trade; V: mean public valuation. The draw takes the price index and, for the valuation, the published ratio of price to valuation, but no published price or valuation: the level comes from KOEJD.
- Q: flats among the sales. Who leaves a home is read off the lives.
- A: value of the co-operative home for single people and couples. The draw takes the mean of each municipality, and never looks at who lives there.
- W (not scored): sales by kind of transfer. The draw takes them.

Sources, all StatBank (https://www.statistikbanken.dk): EJERFOF1, FAM44N, EJDFOE1, BOLRD, EJEN88, FORMUE11, and the size of Statistics Denmark's own file: reuse with the source named, https://www.dst.dk/en/presse/kildeangivelse.

Run: python3 sandbox/check_owners.py [<folder of CSVs>]     (for another size than 100,000 people the numbers are shown without a verdict)"""
import csv, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
YEARS, KINDS = (2008, 2012, 2016, 2020, 2024), (2008, 2016, 2024)


def read(folder, f):
    return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))


def count(folder):
    """id -> what the files say; and the standard errors of the averages."""
    got, noise = {}, {}

    def mean(i, x):
        m = sum(x) / len(x) if x else 0.0
        got[i], noise[i] = m, (sum((v - m) ** 2 for v in x)) ** 0.5 / len(x) if x else 0.0
    region = {r["KOM"]: "0" + r["REG"] for r in read(folder, "kom.csv")}
    areas = ("000", *sorted(set(region.values())))
    for y in range(2014, 2025):
        got[f"J{y}"] = sum(1 for _ in read(folder, f"FORMEJER{y}.csv"))
    for y in YEARS:
        family, where, single = {}, {}, {}
        for r in read(folder, f"BEF{y}12.csv"):
            family[r["PNR"]] = r["FAMILIE_ID"]
            if int(r["PLADS"]) <= 2:
                where[r["FAMILIE_ID"]] = "0" + r["REG"]
                single[r["FAMILIE_ID"]] = r["FAMILIE_ID"] not in single
        worth, shares, kinds = Counter(), Counter(), {}
        for r in read(folder, f"FORMEJER{y}.csv"):
            worth[family[r["PNR"]]] += int(r["MARKEDSVAERDI"])
            if r["EJENDOMTYPE"] in ("2", "25"):
                kinds[r["KOM"], r["EJENDOMSNUMMER"]] = r["EJENDOMTYPE"]
        for a in areas:
            of = [f for f, g in where.items() if a in ("000", g)]
            got[f"H{y}-{a}"] = 100 * sum(f in worth for f in of) / len(of)
            mean(f"G{y}-{a}", [worth[f] for f in of if f in worth])
            if y in KINDS:
                n = Counter(t for (k, _), t in kinds.items() if a in ("000", region[k]))
                got[f"T{y}-{a}"] = 100 * n["25"] / max(sum(n.values()), 1)
        for r in read(folder, f"FORMAND{y}.csv"):
            shares[family[r["PNR"]]] += int(r["MARKEDSVAERDI"])
        for k, one in (("S", True), ("C", False)):
            mean(f"A{y}{k}", [v for f, v in shares.items() if single[f] == one])
    for y in range(2008, 2024):
        lived = len({r["ADRESSE_ID"] for r in read(folder, f"BEF{y}12.csv")})
        got[f"K{y}"] = 100 * len({(r["KOM"], r["EJENDOMSNUMMER"]) for r in read(folder, f"EJER{y}.csv")}) / lived
        value = defaultdict(list)
        for r in read(folder, f"EJVK{y}.csv"):
            value[r["BENYTKOD"]].append(int(r["EJDVBLB"]))
        mean(f"V{y}H", value["01"])
        mean(f"V{y}F", value["21"])
    price, how = defaultdict(list), Counter()
    for r in read(folder, "EJSA2024.csv"):
        how[r["OVERDRAG_KD"]] += 1
        if r["OVERDRAG_KD"] == "1":
            price[int(r["OVERTAG_DATO"][:4]), r["SALG_TYPE"]].append(int(r["KOEBESUM"]))
    for y in range(2009, 2025):
        mean(f"P{y}H", price[y, "11"])
        mean(f"P{y}F", price[y, "210"])
        got[f"Q{y}"] = 100 * len(price[y, "210"]) / max(len(price[y, "210"]) + len(price[y, "11"]), 1)
    for i, k in (("W1", "1"), ("W2", "2"), ("W3", "4")):
        got[i] = 100 * how[k] / sum(how.values())
    return got, noise, sum(1 for _ in read(folder, "BEF200712.csv"))


def main(folder):
    got, noise, people = count(folder)
    tests = list(csv.DictReader(open(os.path.join(HERE, "tests_owners.csv"), encoding="utf-8")))
    score = defaultdict(Counter)
    for t in tests:
        g, e, s = got[t["id"]], float(t["expected"]), 2.576 * noise.get(t["id"], 0)
        lo, hi = (float(t["lowest"]), float(t["highest"])) if t["lowest"] else (e - s, e + s)
        ok = "shown" if t["scored"] != "yes" or people != PEOPLE else "pass" if lo <= g <= hi else "MISS"
        score[t["id"][0]][ok] += 1
        print(f"{t['id']:<10} {ok:<5} {g:>13,.1f}  expected {e:>13,.1f}  band {lo:>13,.1f} to {hi:>13,.1f}  {t['year']}  {t['what']}" + (f"  [{t['note']}]" if t["note"] else ""))
    if people != PEOPLE:
        print(f"\n{people:,} people: the expected numbers and bands hold for {PEOPLE:,} only, so there is no verdict")
        return 0
    print("\n" + "; ".join(f"{g}: {c['pass']} of {c['pass'] + c['MISS']}" for g, c in score.items() if c["pass"] + c["MISS"]))
    print(f"{sum(c['pass'] for c in score.values())} of {sum(c['pass'] + c['MISS'] for c in score.values())} pass")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
