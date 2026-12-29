"""Download what the firms' accounts and VAT returns (FIRE, FIKS, MOMS; accounts_register.py) are built on, into accounts.json.

Statistics Denmark, StatBank (https://www.statistikbanken.dk/ and the name of the table):
- REGN1: the accounts of private firms by industry (Statistics Denmark's grouping into 127) and year, 2008 to 2021. REGN2: the same by 17 industries, for
  all firms and for those with fewer than ten employees.
- NAIO1: the input-output table: what each industry uses of electricity, gas and heat, and of rented business premises.
- FIKS33: sales and purchases in the VAT returns by month and industry, from 2009. FIKS55 and, for 2008, FIKS1: purchases and sales of a year.
Statistics Denmark's classification DB07 (v3:2014) by the grouping into 127, linked from
https://www.dst.dk/da/Statistik/dokumentation/nomenklaturer/db?id=de614784-e9b1-4a52-b1d8-be24ce29e12e.
Eurostat, structural business statistics of Denmark, 2008 to 2016 (sbs_na_ind_r2, sbs_na_con_r2, sbs_na_dt_r2, sbs_na_1a_se_r2): goods bought to be sold on as
they are (V13120) in all purchases of goods and services (V13110); social contributions (V13330) in staff costs (V13320 + V13330).

What check_trade.py tests with is not stored: the medians XOBM of REGN2 and the rows of the real files.
TERMS, read 27 December 2026. Statistics Denmark: free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse). Eurostat: reuse with the
source named (https://ec.europa.eu/eurostat/help/copyright-notice). The numbers are changed here: added up and turned into shares; neither source is
responsible for the result.

Run: python3 sandbox/fetch_accounts.py"""
import csv, datetime, io, json, os, re, time, urllib.request
from collections import defaultdict
from fetch_calibration import CTX, data, info

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = [str(y) for y in range(2008, 2022)]                # the accounts; the VAT returns go on to 2022
GROUPS = "https://www.dst.dk/klassifikationsbilag/b7fcd3f6-eb5b-4f8d-bd22-8432ab9aee31csv_da"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
ITEMS = """XOM ADR XVA KLOE XPO XAN XAO XFI XFU XXP SSAR AARE IAAT GRBY ATAM XAF FAAT AAT UVBT TSVT XOA OMAT PAST EGUL HENS XLG KGL AKG ATIT TDRT XIKF AFAT XINT""".split()
ENERGY, RENT = ("350010", "350020", "350030"), ("680030",)
VAT = {"1": "A", "B": "B", "C": "C", "DE": "DE", "3": "F", "45": "45", "46": "46", "47": "47", "H": "H", "I": "I", "5": "J", "6": "K", "7": "L", "8": "MN", "9": "OPQ", "10": "RS"}     # FIKS55's industries


def items(table, **sel):
    """{industry: {year: [the items of ITEMS, millions of kroner or None]}}"""
    out = defaultdict(lambda: {y: [None] * len(ITEMS) for y in YEARS})
    at = {v: i for i, v in enumerate(ITEMS)}
    for r in data(table, ERHVERV=["*"], REGNSKPOSTER=ITEMS, Tid=YEARS, **sel):
        out[r["ERHVERV"]][r["TID"]][at[r["REGNSKPOSTER"]]] = None if r["n"] is None else int(r["n"])
    return dict(out)


def eurostat(dataset, item):
    """{NACE code: sum of 2008 to 2016}, for divisions and sections; only years with a number."""
    url = f"{EUROSTAT}{dataset}?geo=DK&indic_sb={item}&lang=en" + "".join(f"&time={y}" for y in range(2008, 2017))
    j = json.load(urllib.request.urlopen(url, timeout=120, context=CTX))
    size, ids = j["size"], j["id"]
    codes, years = ({i: c for c, i in j["dimension"][d]["category"]["index"].items()} for d in ("nace_r2", "time"))
    out = {}
    for k, v in j["value"].items():
        k, at = int(k), {}
        for d, n in reversed(list(zip(ids, size))):
            k, at[d] = divmod(k, n)
        out[codes[at["nace_r2"]], years[at["time"]]] = v
    return out


def main():
    A = {"retrieved": datetime.date.today().isoformat(), "years": [int(YEARS[0]), int(YEARS[-1])], "items": ITEMS, "terms": ["https://www.dst.dk/en/presse/kildeangivelse", "https://ec.europa.eu/eurostat/help/copyright-notice"], "tables": {}}
    for t, use in (("REGN1", "accounts by 127 industries"), ("REGN2", "accounts by 17 industries and size"), ("NAIO1", "energy and rent"), ("FIKS33", "months of the VAT returns"),
                   ("FIKS55", "purchases and sales of a year"), ("FIKS1", "the same in 2008")):
        i = info(t)
        A["tables"][t] = {"title": i["text"], "updated": i.get("updated", "")[:10], "used_for": use}
    raw = urllib.request.urlopen(urllib.request.Request(GROUPS, headers={"User-Agent": "Mozilla/5.0"}), timeout=60, context=CTX).read().decode("utf-8-sig")
    group, A["group"], A["group_source"] = None, {}, GROUPS
    for r in csv.DictReader(io.StringIO(raw), delimiter=";"):
        if r["NIVEAU"] == "1":
            group = r["KODE"].replace(".", "")
        elif r["NIVEAU"] == "2":
            A["group"][r["KODE"].replace(".", "")] = group
    A["regn1"] = items("REGN1")
    A["regn2"] = {s: items("REGN2", **{"STØRRELSE": s}) for s in ("TOT", "0-9")}
    # energy and rent in what an industry uses, by the 69 industries (four digits: first and last division)
    use = [v["id"] for v in next(x for x in info("NAIO1")["variables"] if x["id"] == "ANVENDELSE")["values"] if re.fullmatch(r"A\d{5}", v["id"]) and v["id"].endswith("0")]
    n = defaultdict(float)
    for r in data("NAIO1", TILGANG1=["P1_BP", "P7AD2121"], TILGANG2=["T"] + ["T" + c for c in ENERGY + RENT], ANVENDELSE=use, PRISENHED="V", Tid=YEARS):
        kind = "all" if r["TILGANG2"] == "T" else "rent" if r["TILGANG2"][1:] in RENT else "energy"
        n[r["ANVENDELSE"][1:5], kind] += r["n"] or 0
    A["inputs"] = {}
    for u in use:
        c = u[1:5]
        lo, hi = int(c[:2]), int(c[2:]) if int(c[2:]) > int(c[:2]) else int(c[:2])
        if n[c, "all"] > 0:
            A["inputs"][f"{lo:02d}-{hi:02d}"] = {"energy": round(n[c, "energy"] / n[c, "all"], 4), "rent": round(n[c, "rent"] / n[c, "all"], 4)}
    e = {}
    for d in ("sbs_na_ind_r2", "sbs_na_con_r2", "sbs_na_dt_r2", "sbs_na_1a_se_r2"):
        for v in ("V13110", "V13120", "V13320", "V13330"):
            e.update({(v, *k): x for k, x in eurostat(d, v).items()})
            time.sleep(0.5)
    A["resale"], A["social"] = {}, {}
    for name, part, whole in (("resale", "V13120", ("V13110",)), ("social", "V13330", ("V13320", "V13330"))):
        for c in sorted({k[1] for k in e if re.fullmatch(r"[A-Z](\d\d)?", k[1])}):
            ys = [y for y in map(str, range(2008, 2017)) if all((v, c, y) in e for v in (part, *whole))]
            if ys and (w := sum(e[v, c, y] for v in whole for y in ys)) > 0:
                A[name][c] = round(sum(e[part, c, y] for y in ys) / w, 4)
    # months: the share of each month in the industry's year; purchases over sales in the year
    m = defaultdict(lambda: [0.0] * 12)
    for r in data("FIKS33", BRANCHE07=sorted(set(A["group"].values()) | {"TOT"}), **{"BELØB": ["0", "1"]}, Tid=[f"{y}M{k:02d}" for y in range(2009, 2023) for k in range(1, 13)]):
        m[{"1": "sales", "0": "purchases"}[r["BELØB"]], r["BRANCHE07"], r["TID"][:4]][int(r["TID"][5:]) - 1] = max(0.0, r["n"] or 0)
    A["months"] = {"sales": {}, "purchases": {}}
    for (what, g, y), v in sorted(m.items()):
        if sum(v) >= 100 and min(v) > 0:                     # an industry with less than 100 million kroner in the year, or an empty month, gets the months of all industries
            A["months"][what].setdefault(g, {})[y] = [round(1000 * x / sum(v), 1) for x in v]
    ratio = defaultdict(dict)
    for r in data("FIKS55", BRANCHE07=list(VAT), **{"BELØB": ["3", "4"]}, Tid=[str(y) for y in range(2009, 2023)]):
        ratio[VAT[r["BRANCHE07"]], r["TID"]][r["BELØB"]] = r["n"]
    known = {v["id"] for v in next(x for x in info("FIKS1")["variables"] if x["id"] == "ERHVERV")["values"]}
    parts = {k: ["D", "E"] if k == "DE" else [k] if k in known else sorted(c for c in known if len(c) == 5 and c[:2] == k) for k in VAT}     # 45, 46 and 47 are added up there
    first = {(r["ERHVERV"], r["BELØB"]): r["n"] or 0 for r in data("FIKS1", ERHVERV=[c for p in parts.values() for c in p], **{"BELØB": ["3", "4"]}, Tid="2008")}
    for k, p in parts.items():
        ratio[VAT[k], "2008"] = {b: sum(first[c, b] for c in p) for b in "34"}
    A["purchases"] = {}
    for (g, y), v in sorted(ratio.items()):
        A["purchases"].setdefault(g, {})[y] = round(v["3"] / v["4"], 4)
    path = os.path.join(HERE, "accounts.json")
    json.dump(A, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{path}: {os.path.getsize(path):,} bytes")
    gone = sorted({g for g in A["group"].values() if g not in A["regn1"]})
    print("industries of DB07 without accounts:", " ".join(gone))
    for k in ("inputs", "resale", "social", "purchases"):
        print(k, json.dumps(A[k])[:1500])


if __name__ == "__main__":
    main()
