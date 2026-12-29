"""Download what the registers of cars (DMRB, FORMBIL; cars_register.py) are built on, into cars.json.

Statistics Denmark, StatBank (https://www.statbank.dk/ and the name of the table):
- FORMUE11: people who have a vehicle, and the lower quartile, median and upper quartile of its value, by sex and age, 2014 to 2019 (item A.5; from 2020 it counts other vehicles than cars too).
- BIL82: families by the private cars they have, on 1 January 2009 to 2026. BIL800: the same by municipality, 1 January 2009. BIL710: passenger cars in households, from 2018.
- BIL8: passenger cars for private use by age, 1 January. BIL21: passenger cars by age and fuel, from 2011.
- BIL600: families that bought new private cars in a year. BIL56: trade in used passenger cars with a household as the new owner, by month, from 2011.
The tables describe 1 January; the end of year y is 1 January of y + 1.

What check_pensions_cars.py tests with (families with a private car by type of family, the rows of the real FORMBIL) is not stored.
TERMS, read 27 December 2026. Statistics Denmark: free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse). The numbers are added up here.

Run: python3 sandbox/fetch_cars.py"""
import datetime, json, os
from collections import Counter, defaultdict
from fetch_calibration import data, info

HERE = os.path.dirname(os.path.abspath(__file__))
END = [str(y) for y in range(2009, 2027)]                  # 1 January, for the end of 2008 to 2025
PRIVATE = {"10230": 1, "10270": 2, "10300": 1, "10310": 1, "10330": 3, "10340": 4}      # families by what they have -> private cars; with three cars or more all are taken to be private (BIL82 does not say)
NEW = {"10040": 1, "10070": 2, "10090": 1, "10092": 1, "10110": 3, "10130": 2, "10135": 2, "10140": 1}       # families by what they bought -> new private cars; leased cars belong to somebody else
FUEL = {"20205": 0, "20210": 1, "20225": 2, "20232": 3}    # petrol, diesel, electricity, plug-in hybrid; the others are under 0.1 per cent


def main():
    A = {"retrieved": datetime.date.today().isoformat(), "years": [2008, 2025], "terms": ["https://www.dst.dk/en/presse/kildeangivelse"], "tables": {}}
    for t, use in (("FORMUE11", "owners and values by sex and age"), ("BIL82", "families with private cars"), ("BIL800", "the same by municipality"), ("BIL710", "cars in households"), ("BIL8", "age of cars"),
                   ("BIL21", "fuel by age"), ("BIL600", "new cars bought"), ("BIL56", "used cars bought")):
        i = info(t)
        A["tables"][t] = {"title": i["text"], "updated": i["updated"][:10], "used_for": use, "address": f"https://www.statbank.dk/{t}"}
    kom = [v["id"] for x in info("BIL800")["variables"] if x["id"] == "OMRÅDE" for v in x["values"] if len(v["id"]) == 3 and v["id"] >= "101"]

    ages = ["1824"] + [f"{a}{a + 4}" for a in range(25, 90, 5)] + ["9099"]
    A["ages_from"] = [int(a[:2]) for a in ages]
    own = defaultdict(lambda: defaultdict(lambda: [[None] * 5 for _ in ages]))      # year, sex, age group: people, of them with a car, lower quartile, median, upper quartile
    for r in data("FORMUE11", **{"FORM1": "FGA5", "ENHED": ["240", "225", "220", "230"], "ALDER": ages, "KØN": ["M", "K"], "POPU": ["5005", "5025"], "Tid": [str(y) for y in range(2014, 2020)]}):
        k = 0 if r["ENHED"] == "240" and r["POPU"] == "5005" else {"240": 1, "225": 2, "220": 3, "230": 4}[r["ENHED"]] if r["POPU"] == "5025" else None
        if k is not None:
            own[r["TID"]][{"M": "1", "K": "2"}[r["KØN"]]][ages.index(r["ALDER"])][k] = int(r["n"])
    A["owners"] = own
    fam = defaultdict(lambda: [0, 0, 0])                    # year: families, with a private car, their private cars
    for r in data("BIL82", BESTAND="52", FAMTYP="FAIA", RAADMOENS=["10000", *PRIVATE], Tid=END):
        y, k = str(int(r["TID"]) - 1), r["RAADMOENS"]
        if k == "10000":
            fam[y][0] = int(r["n"])
        else:
            fam[y][1] += int(r["n"])
            fam[y][2] += PRIVATE[k] * int(r["n"])
    A["families"] = fam
    here = defaultdict(lambda: [0, 0])
    for r in data("BIL800", **{"OMRÅDE": kom, "RAADMOENS": ["10000", *PRIVATE], "Tid": "2009"}):
        here[r["OMRÅDE"]][r["RAADMOENS"] != "10000"] += int(r["n"] or 0)
    A["municipality"] = {k: round(b / a, 4) for k, (a, b) in sorted(here.items()) if a > 0}
    A["in_households"] = {str(int(r["TID"]) - 1): int(r["n"]) for r in data("BIL710", **{"OMRÅDE": "000", "EJER": "1100", "DRIV": "20200", "Tid": [y for y in END if y >= "2018"]})}
    age = defaultdict(lambda: [0] * 25)                     # 0 to 23 years, 24 and over
    for r in data("BIL8", BILTYPE="4000101019", ALDER1=[*map(str, range(25)), "24OV"], Tid=END):
        age[str(int(r["TID"]) - 1)][min(24, int(r["ALDER1"][:2]))] += int(r["n"] or 0)
    A["age"] = age
    fuel = defaultdict(lambda: [[0] * 4 for _ in range(25)])
    for r in data("BIL21", ALDER1=[*map(str, range(25)), "24OV"], DRIV=list(FUEL), Tid=[y for y in END if y >= "2011"]):
        fuel[str(int(r["TID"]) - 1)][min(24, int(r["ALDER1"][:2]))][FUEL[r["DRIV"]]] += int(r["n"] or 0)
    A["fuel"] = fuel
    new, used, months = Counter(), Counter(), Counter()
    for r in data("BIL600", **{"OMRÅDE": "000", "KOEBMOENS": list(NEW), "Tid": [str(y) for y in range(2008, 2026)]}):
        new[r["TID"]] += NEW[r["KOEBMOENS"]] * int(r["n"] or 0)
    for r in data("BIL56", ENHED="656", EJER="1005", DRIV="20200", Tid=[f"{y}M{m:02d}" for y in range(2011, 2026) for m in range(1, 13)]):
        used[r["TID"][:4]] += int(r["n"])
        months[r["TID"][:4]] += 1
    assert set(months.values()) == {12}
    A["new"], A["used"] = new, used
    with open(os.path.join(HERE, "cars.json"), "w", encoding="utf-8") as fh:
        json.dump(A, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    for y in ("2008", "2014", "2018", "2025"):
        print(y, "families", fam[y], "in households", A["in_households"].get(y), "new", new[y], "used", used.get(y), "stock", sum(age[y]), "age 0 to 3", age[y][:4], age[y][-1], "fuel at 0", fuel.get(y, [None])[0])
    print("municipalities", len(A["municipality"]), {k: A["municipality"][k] for k in ("101", "147", "751")})


if __name__ == "__main__":
    main()
