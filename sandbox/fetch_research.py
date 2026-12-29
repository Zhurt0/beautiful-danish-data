"""Download what the firms' survey of research (FUI, FUI_FORSK; research_register.py) is built on, into research.json.

Statistics Denmark, StatBank (https://www.statbank.dk/ and the name of the table), by size of firm in full-time employees (below 10, 10 to 49, 50 to 249, 250 and more), million kroner:
- FORSK01: money for research of the firms' own by kind of cost, 2008 to 2024;
- FORSK02: research bought from others by supplier. For 2015 to 2018 only the total is published: it is shared out over the five suppliers the survey asked for in those years by the mean of their
  shares in 2014 and 2019 (STYLISED). Consultants are a supplier of their own from 2009;
- FORSK03 (2008 to 2010) and FORSK113 (2013, 2015, 2017, 2019 to 2024): people who do research, and researchers; FORSK05 (2008 to 2011) and FORSK114 (as 113): full-time years. The years between lie on a line
  between the nearest published ones (STYLISED). From 2022 these numbers have people hired from outside in them; they are not taken out.
- 2018 has only the total of all firms: it is divided over the sizes by the mean of their shares in 2017 and 2019 (STYLISED).
- FOLK1A: people on 1 January.
Statistics Denmark, other pages:
- the share of firms with research of their own, with a department for it, and that bought research, 2009 to 2014: the releases of 17 December 2014 and 17 November 2015 (NEWS). 2008 is taken as 2009 and the years from 2015 as 2014 (STYLISED);
- about 22,000 firms in the frame (of 2025), firms with 100 employees or a turnover above 1 billion kroner always asked: the documentation of the statistics (ABOUT);
- rows of the real files: the list of datasets (ROWS).
What check_research.py tests with, the money by industry, is not stored: tests_research.csv has the numbers.

A figure that StatBank keeps secret or marks as uncertain is not read as 0: the secret ones of a row share what the published ones leave of its total (secret_figures.py).
TERMS, read 28 December 2026: Statistics Denmark allows free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse). The numbers are changed here: divided, filled in and put on a line between years; Statistics Denmark is
not responsible for the result.

Run: python3 sandbox/fetch_research.py"""
import datetime, json, os
from collections import defaultdict
from fetch_calibration import data, info
from secret_figures import fill

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = range(2008, 2025)
SIZES = ["3010", "3020", "3030", "3040"]
NEWS = ["https://www.dst.dk/da/Statistik/nyheder-analyser-publ/nyt/NytHtml?cid=19092", "https://www.dst.dk/da/Statistik/nyheder-analyser-publ/nyt/NytHtml?cid=20681"]
ABOUT = "https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/forskning-og-udvikling-i-erhvervslivet/statistisk-behandling"
ROWS = "https://www.dst.dk/extranet/ForskningVariabellister/"
OWN = {2009: 0.15, 2010: 0.16, 2011: 0.15, 2012: 0.15, 2013: 0.13, 2014: 0.13}
DEPARTMENT = {2009: 0.11, 2010: 0.12, 2011: 0.11, 2012: 0.11, 2013: 0.11, 2014: 0.11}
BOUGHT = {2009: 0.07, 2010: 0.07, 2011: 0.06, 2012: 0.06, 2013: 0.05, 2014: 0.05}
ROWS_OF = {2008: 4438, 2009: 4545, 2010: 4322, 2011: 4424, 2012: 4698, 2013: 4787, 2014: 4901, 2015: 5044, 2016: 4522, 2017: 3321, 2018: 2957, 2019: 3300, 2020: 3408, 2021: 3404, 2022: 3364, 2023: 3451, 2024: 3415}
COSTS = ["30", "40", "60", "70"]          # wages, other running costs, buildings, instruments
SUPPLIERS = {"100": "K_DK_ER_KONC", "110": "K_DK_ER_ANDRE", "115": "K_DK_KONS_VIRK", "120": "K_DK_GTS", "130": "K_DK_HL", "140": "K_DK_OFF_FORSKINST", "150": "K_DK_ANDRE",
             "170": "K_U_ER_KONC", "180": "K_U_ER_ANDRE", "185": "K_U_ER_KONS_VIRK", "190": "K_U_OFF"}
SHORT = {"100": "K_EGEN_KONC", "170": "K_EGEN_KONC", "130": "K_HL", "110": "K_ANDRE_ER_KONS", "115": "K_ANDRE_ER_KONS", "180": "K_ANDRE_ER_KONS", "185": "K_ANDRE_ER_KONS", "120": "K_DK_GTS", "140": "K_ANDRE", "150": "K_ANDRE", "190": "K_ANDRE"}      # 2015 to 2018, read off the names


def by_size(total, before, after):
    """The row of a year that has only its total, by the mean of the shares of the sizes in two other years."""
    a, b = ([row[s] / sum(row.values()) for s in SIZES] for row in (before, after))
    return {s: total * (x + y) / 2 for s, x, y in zip(SIZES, a, b)}


def main():
    A = {"retrieved": datetime.date.today().isoformat(), "years": [YEARS[0], YEARS[-1]], "terms": ["https://www.dst.dk/en/presse/kildeangivelse"], "tables": {}, "pages": NEWS + [ABOUT, ROWS], "frame": 22_000}
    for t, use in (("FORSK01", "money for research by size and kind of cost"), ("FORSK02", "research bought by size and supplier"), ("FORSK03", "people, to 2010"), ("FORSK05", "full-time years, to 2011"),
                   ("FORSK113", "people, from 2013"), ("FORSK114", "full-time years, from 2013"), ("FOLK1A", "people")):
        i = info(t)
        A["tables"][t] = {"title": i["text"], "updated": i["updated"][:10], "used_for": use, "address": f"https://www.statbank.dk/{t}"}
    A["people"] = {r["TID"][:4]: int(r["n"]) for r in data("FOLK1A", **{"OMRÅDE": "000", "KØN": "TOT", "ALDER": "IALT", "CIVILSTAND": "TOT", "Tid": [f"{y}K1" for y in range(YEARS[0] + 1, YEARS[-1] + 2)]})}
    for key, known in (("own_research", OWN), ("department", DEPARTMENT), ("bought", BOUGHT)):
        A[key] = {str(y): known[min(max(y, 2009), 2014)] for y in YEARS}
    A["rows"] = {str(y): n for y, n in ROWS_OF.items()}
    years = [str(y) for y in YEARS]

    # ---------- money ----------
    n = {(r["FUI01"], r["FUI08"], r["TID"]): r["n"] for r in data("FORSK01", FUI01=["1000", *SIZES], FUI08=COSTS, TID=years)}
    cost = {s: {k: {} for k in COSTS} for s in SIZES}
    for y in years:
        for k in COSTS:
            row = [n[s, k, y] for s in SIZES]
            if all(v is None for v in row):
                row = by_size(n["1000", k, y], *({s: n[s, k, str(int(y) + d)] for s in SIZES} for d in (-1, 1))).values()
            else:
                assert None not in row, f"FORSK01 {k} {y}: a secret figure"
            for s, v in zip(SIZES, row):
                cost[s][k][y] = round(v, 1)
    A["cost"] = cost

    # ---------- research bought ----------
    n = {(r["FUI01"], r["LEVRTYP"], r["TID"]): r["n"] for r in data("FORSK02", FUI01=["1000", *SIZES], LEVRTYP=["80", *SUPPLIERS], TID=years)}
    bought, secret = {s: defaultdict(dict) for s in SIZES}, 0
    mean = {k: sum(n["1000", k, y] / n["1000", "80", y] for y in ("2014", "2019")) / 2 for k in SUPPLIERS}
    for y in years:
        total = {s: n[s, "80", y] for s in SIZES}
        if None in total.values():
            total = by_size(n["1000", "80", y], *({s: n[s, "80", str(int(y) + d)] for s in SIZES} for d in (-1, 1)))
        for s in SIZES:
            if 2015 <= int(y) <= 2018:
                assert all(n["1000", k, y] is None for k in SUPPLIERS)
                for k in SUPPLIERS:
                    bought[s][SHORT[k]][y] = bought[s][SHORT[k]].get(y, 0) + total[s] * mean[k] / sum(mean.values())
                continue
            asked = [k for k in SUPPLIERS if int(y) >= 2009 or k not in ("115", "185")]
            row = [n.get((s, k, y), 0) for k in asked]          # a supplier that nobody used is left out of the table
            secret += row.count(None)
            for k, v in zip(asked, [x / 10 for x in fill([None if v is None else 10 * v for v in row], 10 * total[s], [n["1000", k, y] or 1 for k in asked])]):       # in tenths of a million, as published
                bought[s][SUPPLIERS[k]][y] = v
    A["suppliers"] = {s: {k: {y: round(v, 1) for y, v in d.items()} for k, d in b.items()} for s, b in bought.items()}

    # ---------- people and full-time years ----------
    persons = {s: {} for s in SIZES}
    for all_, researchers, early, late, group, codes_early, codes_late in (("P_TOTAL", "P_FORSK", "FORSK03", "FORSK113", "FUI09", ("200", "210"), ("300", "310")), ("A_TOTAL", "A_FORSK", "FORSK05", "FORSK114", "FUI09", ("270", "280"), ("400", "410"))):
        for name, a, b in zip((all_, researchers), codes_early, codes_late):
            known = defaultdict(dict)
            for t, var, code in ((early, group, a), (late, "PERSTYP", b)):
                have = {v["id"] for x in info(t)["variables"] if x["time"] for v in x["values"]}
                for r in data(t, FUI01=SIZES, KOEN="0", TID=[y for y in years if y in have], **{var: code}):
                    if r["n"] is not None:
                        known[r["FUI01"]][int(r["TID"])] = r["n"]
            for s, d in known.items():
                persons[s][name] = {}
                for y in YEARS:
                    lo, hi = max(x for x in d if x <= y), min(x for x in d if x >= y)
                    persons[s][name][str(y)] = round(d[lo] + (d[hi] - d[lo]) * (y - lo) / max(1, hi - lo))
    A["persons"] = persons
    with open(os.path.join(HERE, "research.json"), "w", encoding="utf-8") as fh:
        json.dump(A, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    print("secret suppliers filled in:", secret)
    for y in ("2008", "2015", "2018", "2024"):
        print(y, {s: [sum(cost[s][k][y] for k in COSTS), round(sum(d.get(y, 0) for d in A["suppliers"][s].values()), 1), *(persons[s][k][y] for k in ("P_TOTAL", "P_FORSK", "A_TOTAL", "A_FORSK"))] for s in SIZES})


if __name__ == "__main__":
    main()
