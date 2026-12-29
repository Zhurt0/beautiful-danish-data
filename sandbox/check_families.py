"""Tests of the registers of families and children (FAIK, DAGI, BUA) against published numbers that the draw does not use.

The list is tests_families.csv; this program counts and compares. Both were committed before the first line of families_register.py and before any build with it.
FTDB has no test here: it copies what FTBARN, BEF and DOD say, and the run stops if it does not.

What had been looked at before: a prototype outside the repository had counted the families' education and owners on version 1.0, so F1 to F21 are not blind. For day care it had
looked at the country as a whole, never at a region or a municipality. Nothing of the other groups had been counted.

- Expected: the published share or average; for children placed in care (B) the published number by sex, age and place times Datamark's children of that sex and age. The people do not
  change with these registers, so the numbers are fixed; they hold for 100,000 people and the published seed only.
- Band: 99 per cent (2.576 standard errors) of the noise of 100,000 people. For the average incomes it is worked out from the build itself.
- A miss stays a miss: neither the recipe nor a band is changed to pass a test.

What the groups ask, and how far they are independent of the draw:
- F1 to F18: families by the highest education of their grown-ups; F19 to F21: families in an owner's home; F22 to F33: average disposable income by kind of family. FAIK draws nothing: it adds up what
  UDDA, IND and the homes say, and a miss is a fault of theirs. Families are those with a grown-up; with children: a child under 25 at home, as in the register.
- D103 to D132: family day care and kindergarten among all children in care, by region, in 2008, 2011 and 2014; D1 to D5: family day care among those aged 0 to 2 in the five largest municipalities
  in 2014. The draw takes the country by age in every year, and the municipalities of 2009, 2010, 2012 and 2013 only.
- B: children placed in care on 31 December by age and place, in 2008, 2011 and 2014. The draw takes the totals by age and by place in every year, and place by age of 2009, 2010, 2012, 2013 and 2015 only.
- BC: new placements without consent. The draw takes consent from the children in care, not from the table of new placements.

Sources, all StatBank (https://www.statistikbanken.dk): INDKF101, INDKF107, INDKF111, PAS11, BU02B, ANBIVS4: reuse with the source named, https://www.dst.dk/en/presse/kildeangivelse.

Run: python3 sandbox/check_families.py [<folder of CSVs>]     (for another size than 100,000 people the numbers are shown without a verdict)"""
import csv, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
LEVEL = {"10": "10", "20": "26", "25": "26", "35": "35", "40": "40", "50": "61", "60": "61", "65": "65", "70": "65"}      # first digits of FAMHOEJSTUDDA -> the groups of INDKF107
CITIES = {"101": "D1", "751": "D2", "461": "D3", "851": "D4", "561": "D5"}
PLACE = {"1": "family", "2": "institution", "4": "community", "5": "other", "6": "other", "7": "other", "8": "other", "9": "other"}                # first digit of STSTED


def read(folder, f):
    return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))


def count(folder):
    """id -> what the files say; and the standard errors of the averages."""
    got, noise = {}, {}
    region = {r["KOM"]: r["REG"] for r in read(folder, "kom.csv")}
    for n, y in enumerate((2008, 2016, 2024)):
        kids = {r["FAMILIE_ID"]: int(r["ANTBOERNF"]) > 0 for r in read(folder, f"BEF{y}12.csv")}
        level, owners, incomes = Counter(), 0, defaultdict(list)
        for r in read(folder, f"FAIK{y}12.csv"):
            if r["FAMANTALFSKATTEPLIGTIGE"] == "0":
                continue
            h = r["FAMHOEJSTUDDA"]
            level["none" if h in ("0", "1001") else LEVEL.get(h[:2], "none")] += 1
            owners += r["FAMBOLIGFORM"] == "1"
            incomes[("PA" if r["FAMANTALFSKATTEPLIGTIGE"] == "2" else "EN") + ("MB" if kids[r["FAMILIE_ID"]] else "UB")].append(int(r["FAMDISPONIBEL_13"]))
        families = sum(level.values())
        for k, g in enumerate(("10", "26", "35", "40", "61", "65")):
            got[f"F{1 + 6 * n + k}"] = 100 * level[g] / families
        got[f"F{19 + n}"] = 100 * owners / families
        for k, g in enumerate(("PAMB", "ENMB", "PAUB", "ENUB")):
            x = incomes[g]
            m = sum(x) / len(x)
            got[f"F{22 + 4 * n + k}"], noise[f"F{22 + 4 * n + k}"] = m, (sum((v - m) ** 2 for v in x) / len(x) / len(x)) ** 0.5
    for n, y in enumerate((2008, 2011, 2014)):
        care, city = Counter(), Counter()
        for r in read(folder, f"DAGI{y}.csv"):
            for k in (r["YDELSE"], "all"):
                care[region[r["DKOM"]], k] += 1
                if r["DKOM"] in CITIES and int(r["TALDER"]) <= 2:
                    city[r["DKOM"], k] += 1
        for k, reg in enumerate(("81", "82", "83", "84", "85")):
            for j, kind in enumerate(("201", "152")):
                got[f"D{103 + 10 * n + 2 * k + j}"] = 100 * care[reg, kind] / care[reg, "all"]
        if y == 2014:
            for kom, i in CITIES.items():
                got[i] = 100 * city[kom, "201"] / max(city[kom, "all"], 1)
    spells = sorted(read(folder, "BUA2015.csv"), key=lambda r: (r["PNR"], r["SAG_VFRA"]))
    born = {}
    for y in range(2007, 2016):
        for r in read(folder, f"BEF{y}12.csv"):
            if int(r["ALDER"]) <= 22:
                born[r["PNR"]] = r["FOED_DAG"]
    for y in (2008, 2011, 2014):
        end = f"{y}-12-31"
        for lo in (0, 12, 18):
            for g in ("family", "institution", "community", "other"):
                got[f"B{y}-{lo}-{g}"] = 0
        for r in spells:
            if r["SAG_VFRA"] <= end <= r["SAG_VTIL"] and r["PNR"] in born:
                a = y - int(born[r["PNR"]][:4])
                got[f"B{y}-{18 if a >= 18 else 12 if a >= 12 else 0}-{PLACE[r['STSTED'][0]]}"] += 1
    new = Counter()
    before = None
    for r in spells:
        d = r["SAG_VFRA"]
        if r["PNR"] != before and "2011" <= d[:4] <= "2015" and r["PNR"] in born:            # the first row of a child
            b = born[r["PNR"]]
            old = int(d[:4]) - int(b[:4]) - (d[5:] < b[5:])
            if old <= 17 and not (d[:4] == "2012" and old <= 5):                                # the published number has no children under 6 of 2012, as tests_families.csv says
                new[r["PGF"]] += 1
        before = r["PNR"]
    got["BC"] = 100 * new["120"] / max(new["110"] + new["120"], 1)
    return got, noise, sum(1 for _ in read(folder, "BEF200712.csv"))


def main(folder):
    got, noise, people = count(folder)
    tests = list(csv.DictReader(open(os.path.join(HERE, "tests_families.csv"), encoding="utf-8")))
    score = defaultdict(Counter)
    for t in tests:
        g, e = got[t["id"]], float(t["expected"])
        lo, hi = (float(t["lowest"]), float(t["highest"])) if t["lowest"] else (e - 2.576 * noise[t["id"]], e + 2.576 * noise[t["id"]])
        ok = "shown" if t["scored"] != "yes" or people != PEOPLE else "pass" if lo <= g <= hi else "MISS"
        score[t["id"][0]][ok] += 1
        print(f"{t['id']:<22} {ok:<5} {g:>11,.1f}  expected {e:>11,.1f}  band {lo:>11,.1f} to {hi:>11,.1f}  {t['year']}  {t['what']}" + (f"  [{t['note']}]" if t["note"] else ""))
    if people != PEOPLE:
        print(f"\n{people:,} people: the expected numbers and bands hold for {PEOPLE:,} only, so there is no verdict")
        return 0
    print("\n" + "; ".join(f"{g}: {c['pass']} of {c['pass'] + c['MISS']}" for g, c in score.items()))
    print(f"{sum(c['pass'] for c in score.values())} of {sum(c['pass'] + c['MISS'] for c in score.values())} pass")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
