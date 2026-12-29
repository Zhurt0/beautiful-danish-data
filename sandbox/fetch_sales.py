"""Download what manufacturers' sales and purchases of goods (VARS, VARK; sales_register.py) are built on, into sales.json.

Statistics Denmark, StatBank (https://www.statbank.dk/ and the name of the table), 2008 to 2024:
- OMS6: turnover and sales of own goods by 34 industries and year; OMS5: own goods by quarter;
- VARER1: sales by good (ten digits), in thousands of kroner and in the unit of the good; its list of goods has their Danish names;
- RAAV1: raw materials and parts bought, by chapter of the nomenclature and 12 industries; RAAV: the same by good (six digits); RAAV2: packaging, and RAAV3: services, by code and 12 industries.
Statistics Denmark, other pages:
- the unit of every good and year, which is also the list of the goods that can be reported in the year (UNITS). From 2017 to 2023 it lacks some food codes that VARER1 has sales of: they get the unit of the nearest year;
- the key from the goods of the trade statistics (eight digits) to those of the purchases (six digits) (KEY).
From the files of the trade and the accounts (trade.json, accounts.json; their fetch scripts have the sources): which goods are exported, which industry makes the goods of a heading, and the industries of the grouping into 127, which are those of OMS6 or parts of them.

Of the goods only those are kept that an industry of sections B and C makes and that are sold in VARER1 or exported. A sale that StatBank keeps secret is not read as 0: it gets the nearest year's value of the good; if it is secret in
all years it has no value (null) and is sold here only if a firm exports it. A quantity that is not published is worked out from the quantity per krone of the nearest year in which the good had the same unit; if there is none it stays empty. So is one that is
more than FAR times off the median of these years (a good sold for 5 million kroner a year has 332 pieces, then 159 million, then 938). Secret packaging and services share what the
published ones leave of the industry's total (secret_figures.py). Goods for resale (000200) are left out of the purchases, because the accounts have them in another item.

What check_sales.py tests with is not stored: tests_sales.csv has the numbers.
TERMS, read 28 December 2026: Statistics Denmark allows free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse). The numbers are changed here: divided, filled in and turned into shares; Statistics Denmark is not
responsible for the result.

Run: python3 sandbox/fetch_sales.py     (needs openpyxl)"""
import datetime, io, json, os, statistics, urllib.request
from collections import Counter, defaultdict

import openpyxl

from fetch_calibration import API, CTX, data, info
from secret_figures import fill

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = [str(y) for y in range(2008, 2025)]
UNITS = "https://www.dst.dk/ext/vejledninger/ISV-maengdeenheder-statbank-1995-2024--xlsx"
KEY = "https://www.dst.dk/ext/vejledninger/IKV-varekatalog-noegle--xlsx"
JOINED = {"10003": "10039", "10004": "10039", "14000": "14009", "15000": "14009", "19000": "19009", "20001": "19009", "20002": "19009", "32001": "32009", "32002": "32009"}      # industries of the 127 that OMS6 has as one
BUYERS = {"B": range(5, 10), "CA": range(10, 13), "CB": range(13, 16), "CC": range(16, 19), "CDE": range(19, 21), "CF": [21], "CG": range(22, 24), "CH": range(24, 26), "CI": [26], "CJ": [27], "CK": [28], "CL": range(29, 31), "CM": range(31, 34)}
RESALE, ALL_RAW = "000200", "990000"
FAR = 5                          # STYLISED


def sheet(url):
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120, context=CTX).read()
    return list(openpyxl.load_workbook(io.BytesIO(raw), read_only=True).worksheets[0].iter_rows(values_only=True))


def names(table, var):
    """{code: Danish name}, without the code in front of it."""
    d = json.load(urllib.request.urlopen(f"{API}tableinfo/{table}?format=JSON&lang=da", timeout=300, context=CTX))
    return {v["id"]: v["text"].removeprefix(v["id"]).strip() for x in d["variables"] if x["id"] == var for v in x["values"]}


def nearest(row, i):
    """The value of the nearest place of a list that has one, the earlier of two."""
    have = [k for k, v in enumerate(row) if v is not None]
    return row[min(have, key=lambda k: (abs(k - i), k))] if have else None


def quantities(per, unit):
    """A quantity per krone for every year with a unit: the published one, else that of the nearest year with the same unit. Published ones far from the median of the good and unit do not count."""
    out = [None] * len(per)
    for u in {u for u in unit if u not in (None, "-")}:
        mine, years = [p if v == u else None for p, v in zip(per, unit)], [i for i, v in enumerate(unit) if v == u]
        while any(mine):
            filled = {i: nearest(mine, i) for i in years}
            middle = statistics.median(filled.values())
            far = [i for i in years if mine[i] and not middle / FAR <= mine[i] <= middle * FAR]
            for i in far:
                mine[i] = None
            if not far:
                for i in years:
                    out[i] = filled[i]
                break
    return out


def main():
    trade, accounts = (json.load(open(os.path.join(HERE, f), encoding="utf-8")) for f in ("trade.json", "accounts.json"))
    A = {"retrieved": datetime.date.today().isoformat(), "years": [int(YEARS[0]), int(YEARS[-1])], "terms": ["https://www.dst.dk/en/presse/kildeangivelse"], "tables": {}, "pages": [UNITS, KEY]}
    for t, use in (("OMS6", "own goods in turnover"), ("OMS5", "quarters"), ("VARER1", "sales by good"), ("RAAV1", "purchases by chapter and industry"), ("RAAV", "purchases by good"), ("RAAV2", "packaging"), ("RAAV3", "services")):
        i = info(t)
        A["tables"][t] = {"title": i["text"], "updated": i["updated"][:10], "used_for": use, "address": f"https://www.statbank.dk/{t}"}
    # ---------- industries ----------
    groups = defaultdict(set)
    for b, g in accounts["group"].items():
        if 5 <= int(b[:2]) <= 33:
            groups[JOINED.get(g, g)].add(b[:4])
    A["groups"] = {g: sorted(l) for g, l in sorted(groups.items())}
    n = {(r["BRANCHE07"], r["OMSTYPE"], r["TID"]): r["n"] for r in data("OMS6", BRANCHE07=list(groups), OMSTYPE=["SAMLET", "EGVARE"], Tid=YEARS)}
    assert None not in n.values() and len(n) == 2 * len(groups) * len(YEARS), "OMS6: a secret figure"
    A["own_share"] = {g: [round(n[g, "EGVARE", y] / n[g, "SAMLET", y], 5) for y in YEARS] for g in A["groups"]}
    q = {(r["BRANCHE07"], r["TID"]): r["n"] for r in data("OMS5", BRANCHE07=list(groups), OMSTYPE="EGVARE", **{"SÆSON": "EJSÆSON"}, Tid=[f"{y}K{k}" for y in YEARS for k in range(1, 5)])}
    A["quarters"] = {g: [[round(q[g, f"{y}K{k}"] / s, 4) for k in range(1, 5)] if (s := sum(q[g, f"{y}K{k}"] for k in range(1, 5))) else [0.25] * 4 for y in YEARS] for g in A["groups"]}
    # ---------- goods sold ----------
    made = {h for h, l in trade["made_by"].items() if any(5 <= int(i[:2]) <= 33 for i in l)}
    head, *rows = sheet(UNITS)
    at = [head.index(y) if y in head else head.index(int(y)) for y in YEARS]
    unit = {str(r[0]).strip().zfill(10): [str(r[k]).strip() if r[k] not in (None, "") else None for k in at] for r in rows if r[0]}
    text, value, amount = names("VARER1", "VAREGR"), defaultdict(lambda: [0] * len(YEARS)), defaultdict(lambda: [None] * len(YEARS))
    for r in data("VARER1", VAREGR=["*"], ENHED=["V", "M"], Tid=YEARS):
        (value if r["ENHED"] == "V" else amount)[r["VAREGR"]][YEARS.index(r["TID"])] = r["n"]
    exported = {g + "00": d["years"] for g, d in trade["goods"]["2"].items()}
    kinds, goods, count = [], {}, Counter()
    for g in sorted(set(value) | set(exported)):
        v, w, u = value[g] if g in value else [0] * len(YEARS), amount[g] if g in amount else [None] * len(YEARS), unit.get(g, [None] * len(YEARS))
        if g[:4] not in made or g not in text or not (any(x is None or x for x in v)) and not exported.get(g):
            continue
        there = [u[i] or (nearest(u, i) if v[i] is None or v[i] else None) for i in range(len(YEARS))]
        if not any(there):
            count["not on the list of units in any year"] += 1
            continue
        count["units of the nearest year"] += sum(bool(a) and not b for a, b in zip(there, u))
        count["secret sales"] += v.count(None)
        known = [x if x else None for x in v]
        v = [nearest(known, i) if x is None else int(x) for i, x in enumerate(v)]
        per = [float(f"{b / a:.4g}") if a and b else None for a, b in zip(known, w)]
        published, per = per, quantities(per, there)
        count["published quantities far from the other years"] += sum(p is not None and q != p and t not in (None, "-") for p, q, t in zip(published, per, there))
        for t in there:
            if t and t not in kinds:
                kinds.append(t)
        goods[g] = {"text": text[g], "unit": [None if t is None else kinds.index(t) for t in there], "value": [x if t else 0 for x, t in zip(v, there)], "per": per if any(per) else None}
    A["units"], A["goods"] = kinds, goods
    # ---------- goods, packaging and services bought ----------
    inputs = {}
    for table, type_, var, whole in (("RAAV", "1", "VARGR6", ALL_RAW), ("RAAV2", "2", "VARGR6", "992"), ("RAAV3", "3", "VARGR6", "993")):
        t = names(table, var)
        for r in data(table, **{var: [c for c in t if len(c) == 6 and c.isdigit() and c not in (RESALE, ALL_RAW)]}, ENHED="V", Tid=YEARS, **({} if table == "RAAV" else {"BRANCHE07": "BC"})):
            x = inputs.setdefault(r[var], {"type": type_, "text": t[r[var]], "value": [0] * len(YEARS)})
            assert r["n"] is not None and x["type"] == type_, f"{table}: {r}"
            x["value"][YEARS.index(r["TID"])] = int(r["n"])
    A["inputs"] = {c: x for c, x in sorted(inputs.items()) if any(x["value"])}
    A["buyers"] = {b: list(d) for b, d in BUYERS.items()}
    raw = {b: defaultdict(lambda: [0] * len(YEARS)) for b in BUYERS}
    for r in data("RAAV1", VARGR2=["*"], BRANCHE07=list(BUYERS), ENHED="V", Tid=YEARS):
        if len(r["VARGR2"]) == 2:
            assert r["n"] is not None, "RAAV1: a secret figure"
            raw[r["BRANCHE07"]][r["VARGR2"]][YEARS.index(r["TID"])] = int(r["n"])
    A["raw"] = raw
    for key, table, whole, type_ in (("packaging", "RAAV2", "992", "2"), ("services", "RAAV3", "993", "3")):
        codes = [c for c, x in A["inputs"].items() if x["type"] == type_]
        n = {(r["BRANCHE07"], r["VARGR6"], r["TID"]): r["n"] for r in data(table, VARGR6=[whole, *codes], BRANCHE07=list(BUYERS), ENHED="V", Tid=YEARS)}
        A[key] = {b: {c: [0] * len(YEARS) for c in codes} for b in BUYERS}
        for b in BUYERS:
            for i, y in enumerate(YEARS):
                row = [n.get((b, c, y), 0) for c in codes]
                count[f"secret {key}"] += row.count(None)
                for c, v in zip(codes, fill(row, n.get((b, whole, y), 0), [A["inputs"][c]["value"][i] for c in codes])):
                    A[key][b][c][i] = int(v)
        A[key] = {b: {c: v for c, v in d.items() if any(v)} for b, d in A[key].items()}
    key = {str(r[0]).strip().zfill(8): str(r[2]).strip().zfill(6) for r in sheet(KEY)[1:] if r[0] and r[2]}
    A["key"] = {g: key[g] for g in sorted(trade["goods"]["1"]) if key.get(g) in A["inputs"]}
    with open(os.path.join(HERE, "sales.json"), "w", encoding="utf-8") as fh:
        json.dump(A, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    print(len(goods), "goods sold, units", kinds)
    print(dict(count), "| goods without a value in any year:", sum(not any(x["value"]) for x in goods.values()), "| without a quantity:", sum(x["per"] is None for x in goods.values()))
    print(Counter(x["type"] for x in A["inputs"].values()), "inputs;", len(A["key"]), "of", len(trade["goods"]["1"]), "imported goods in the key")
    for b in BUYERS:
        print(b, [round(sum(v[7] for v in A[k][b].values()) / 1e6, 2) for k in ("raw", "packaging", "services")])


if __name__ == "__main__":
    main()
