"""Tests of the homes (ADRESSE_ID in BEF, BEFADR, BEFBOP, FLYT, BOL200812 and the table of homes behind them) against published numbers that the draw does not use.

The list is tests_homes.csv; this program counts and compares. Both were committed before the first line of homes_register.py and before any build with it.
What had been looked at before: a prototype outside the repository had counted, on the same people, how many owner homes are left in a year (3.3 to 4.3 per cent), so
the 16 tests of group S are not blind; and the number of moves inside a municipality, so neither are the 18 of group M. Nothing of the other groups had been counted.

- Expected: the published share, times Datamark's people or homes of that kind. The people do not change with these registers, so the numbers are fixed; they hold for
  100,000 people and the published seed only.
- Band: 99 per cent (2.576 standard errors) of a binomial draw, wider where people come in households: variance times 1.5 for people with a co-operative home (F) and for
  rooms (R, counted on homes), times 2 for people by age and kind of house (U) and for moves (M).
- A miss stays a miss: neither the recipe nor a band is changed to pass a test.

What the groups ask, and how far they are independent of the draw:
- F: people with a co-operative home by sex, age and year. The draw takes the total of the year and the municipalities, never sex or age.
- S: owner homes that their last inhabitant leaves in the year, against sales of one-family houses and flats. The draw has no number of sales.
- O: homes of owners by municipality, and N: in the country. Who owns comes from KOEJD in IND, which knows no municipality.
- R: people by the number of rooms of their home, owners and tenants apart. The draw takes rooms by kind of house and size of the household, never by tenure.
- U: people by age in detached houses, terraced houses and flats. The draw takes the kind of house by municipality, tenure and type of household; age only for hostels and institutions.
- M: moves inside a municipality. The lives have too few of them, and these registers only write them down.
- E, C (not scored): homes nobody lives in by kind, and people with a co-operative home in all. The draw takes both, so they show only that it was done.
F and S need the table of homes that generate.py leaves in files/sandbox (…-homes.csv); no download has it.

Sources, all StatBank (https://www.statistikbanken.dk): FORMUE11, EJEN88, BOLRD, BOL101, BOL201, BOL203, FLY33: reuse with the source named, https://www.dst.dk/en/presse/kildeangivelse.
The tables of dwellings start on 1 January 2010; BOL200812 is compared with that day.

Run: python3 sandbox/check_homes.py [<folder of CSVs> [<table of homes>]]     (for another size than 100,000 people the numbers are shown without a verdict)"""
import csv, glob, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
KIND = {"120": "125", "130": "130", "140": "140", "150": "150", "160": "160", "510": "565"}        # ENHEDSANVENDELSE -> the groups of the published tables
AGES = [(0, 5), (6, 11), (12, 17), (18, 24), (25, 29), (30, 39), (40, 49), (50, 59), (60, 69), (70, 79), (80, 89), (90, 200)]


def table_of_homes(folder):
    side = "-10k" if os.path.basename(os.path.normpath(folder)) == "out-10k" else ""
    found = [f for f in glob.glob(os.path.join(folder, "..", "..", "files", "sandbox", "dst-sandbox-v*-homes.csv")) if ("-10k-" in os.path.basename(f)) == bool(side)]
    if len(found) != 1:
        sys.exit(f"check_homes.py: {len(found)} tables of homes beside {folder}; give the file as the second argument")
    return found[0]


def count(folder, homes):
    """id -> what the files say."""
    read = lambda f: csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
    got, bol = Counter(), {}
    table = list(csv.DictReader(open(homes, encoding="utf-8")))
    coop = {h["ADRESSE_ID"] for h in table if h["TENURE"] == "co-operative"}
    band = lambda a: "1824" if a < 25 else "9099" if a >= 90 else f"{a // 5 * 5}{a // 5 * 5 + 4}"
    key = {(r["KOM"], r["BOPIKOM"]): r["ADRESSE_ID"] for r in read(next(f for f in os.listdir(folder) if f.startswith("BEFADR")))}
    for r in read("BOL200812.csv"):
        a = key.get((r["KOM"], r["BOPIKOM"]))
        if a is None:
            got["E" + KIND[r["ENHEDSANVENDELSE"]]] += 1
        else:
            bol[a] = r
            got[f"O{r['KOM']}"] += r["UDLEJNINGSFORHOLD"] == "2"
            got["N"] += r["UDLEJNINGSFORHOLD"] == "2"
    rooms = {"EJ": Counter(), "LEJ": Counter()}
    for y in range(2008, 2026):
        for r in read(f"BEF{y}12.csv"):
            a = int(r["ALDER"])
            if r["ADRESSE_ID"] in coop and a >= 18 and int(r["PLADS"]) <= 2:
                got[f"C{y}"] += 1
                got[f"F{y}{'M' if r['KOEN'] == '1' else 'K'}{band(a)}"] += 1
            if y == 2008:
                h = bol[r["ADRESSE_ID"]]
                rooms["EJ" if h["UDLEJNINGSFORHOLD"] == "2" else "LEJ"][min(int(h["ANTAL_VAERELSER"]), 6)] += 1
                got[f"U{KIND[h['ENHEDSANVENDELSE']]}-{next(k for k, (lo, hi) in enumerate(AGES) if lo <= a <= hi)}"] += 1
        got[f"M{y}"] = sum(r["KOM"] == r["GL_KOM"] for r in read(f"FLYT{y}.csv"))
    for t, c in rooms.items():
        for k in range(1, 7):
            got[f"R{t}{k}"] = round(100 * c[k] / sum(c.values()), 2)
    for h in table:
        if h["TENURE"] == "owner" and h["LAST_DAY"]:
            got["S" + (h["LAST_DAY"][:4] if h["LAST_DAY"][4:] != "-12-31" else str(int(h["LAST_DAY"][:4]) + 1))] += 1       # the day after it, when nobody lives there any more
    return got, sum(1 for _ in read("BEF200712.csv"))


def main(folder, homes=None):
    got, people = count(folder, homes or table_of_homes(folder))
    tests = list(csv.DictReader(open(os.path.join(HERE, "tests_homes.csv"), encoding="utf-8")))
    if people != PEOPLE:
        for t in tests:
            print(f"{t['id']:<10} {got[t['id']]:>10}  {t['what']}")
        print(f"\n{people:,} people: the expected numbers and bands hold for {PEOPLE:,} only, so there is no verdict")
        return 0
    score = defaultdict(Counter)
    for t in tests:
        g, e, a, b = got[t["id"]], float(t["expected"]), float(t["lowest"]), float(t["highest"])
        ok = "pass" if a <= g <= b else "MISS"
        if t["scored"] == "yes":
            score[t["id"][0]][ok] += 1
        print(f"{t['id']:<10} {ok if t['scored'] == 'yes' else 'shown'}  {g:>9,}  expected {e:>10,.1f}  band {a:>10,.1f} to {b:>10,.1f}  {t['what']}" + (f"  [{t['note']}]" if t["note"] else ""))
    print("\n" + "; ".join(f"{g}: {c['pass']} of {sum(c.values())}" for g, c in score.items()))
    print(f"{sum(c['pass'] for c in score.values())} of {sum(sum(c.values()) for c in score.values())} pass")
    return 0


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:] or [os.path.join(HERE, "out")])))
