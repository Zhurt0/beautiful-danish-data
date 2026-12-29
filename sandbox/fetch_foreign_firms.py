"""Download what the registers of firms across the border (FATI, IFATS, OFATS; foreign_firms.py) are built on, into foreign_firms.json.

Statistics Denmark, StatBank (https://www.statbank.dk/ and the name of the table):
- IFATSF1: firms, and full-time employees, in foreign and in all hands, by eight industries, 2008 to 2021.
- OFATS1, OFATS3, OFATS4: affiliates abroad and their employees by industry, by region and industry, and by country, 2009 to 2024.
- Number of parents: "about 5,000", without a year: the documentation of the statistics
  (https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/danske-datterselskaber-i-udlandet, "Kilder"), read 28 December 2026.
Eurostat (https://ec.europa.eu/eurostat/databrowser/ and the name of the dataset), for Denmark:
- fats_g1b_08 and, for 2021, fats_ctrl: foreign-controlled enterprises by the country of the owner. The first leaves out finance, the second does not.
  2018 is missing for Denmark; foreign_firms.py takes 2017.
- fats_out2_r2: affiliates abroad by section of NACE, 2010 to 2020. fats_out_dom: enterprises that control affiliates abroad, and their Danish affiliates, by section, 2021 to 2024.

What check_foreign_firms.py tests with is not stored: turnover, the employees by country of the owner and by region, the rows of the real files.
TERMS, read 27 December 2026. Statistics Denmark: free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse). Eurostat: reuse with the source named
(https://ec.europa.eu/eurostat/help/copyright-notice). The numbers are changed here: added up and turned into shares; neither source is responsible for the result.

Run: python3 sandbox/fetch_foreign_firms.py"""
import datetime, itertools, json, os, urllib.request
from collections import Counter, defaultdict
from fetch_calibration import CTX, data, info
from secret_figures import fill

HERE = os.path.dirname(os.path.abspath(__file__))
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
GROUPS = ["2", "3", "4", "5", "6", "7", "8", "X1"]
PARENTS = 5000
BY_REGION = ["2", "4", "5", "6", "7", "8", "3910"]          # the industries of OFATS3
SECTIONS = {**{s: s for s in "ABCEFGHIJKLMNPQRS"}, "D35": "D", "D": "D"}
NAMES = {"EL": "GR", "UK": "GB"}                           # Eurostat's code -> the code in Statistics Denmark's value set


def eurostat(dataset, **sel):
    """{(category of each dimension): number}, and the names of the dimensions."""
    url = f"{EUROSTAT}{dataset}?geo=DK&lang=en" + "".join(f"&{k}={x}" for k, v in sel.items() for x in ([v] if isinstance(v, str) else v))
    j = json.load(urllib.request.urlopen(url, timeout=300, context=CTX))
    cats = [sorted(j["dimension"][d]["category"]["index"], key=j["dimension"][d]["category"]["index"].get) for d in j["id"]]
    return [({d: c for d, c in zip(j["id"], key)}, j["value"][str(i)]) for i, key in enumerate(itertools.product(*cats)) if str(i) in j["value"]], j["updated"][:10]


def main():
    A = {"retrieved": datetime.date.today().isoformat(), "years": [2008, 2024], "terms": ["https://www.dst.dk/en/presse/kildeangivelse", "https://ec.europa.eu/eurostat/help/copyright-notice"], "tables": {}, "parents": PARENTS}
    for t, use in (("IFATSF1", "how many firms and employees are in foreign hands"), ("OFATS1", "affiliates and employees by industry"), ("OFATS3", "affiliates by region and industry"), ("OFATS4", "affiliates by country"), ("FOLK1A", "people")):
        i = info(t)
        A["tables"][t] = {"title": i["text"], "updated": i["updated"][:10], "used_for": use, "address": f"https://www.statbank.dk/{t}"}
    A["people"] = {r["TID"][:4]: int(r["n"]) for r in data("FOLK1A", **{"OMRÅDE": "000", "KØN": "TOT", "ALDER": "IALT", "CIVILSTAND": "TOT", "Tid": [f"{y}K1" for y in range(2009, 2026)]})}
    into = defaultdict(lambda: {g: [None] * 4 for g in GROUPS})            # year, industry: firms, foreign ones, full-time employees, in foreign ones
    for r in data("IFATSF1", ERHVERV=GROUPS, LAND=["TOT", "UDD"], ENHED=["ANTFIR", "VAERK"], Tid=[str(y) for y in range(2008, 2022)]):
        into[r["TID"]][r["ERHVERV"]][2 * (r["ENHED"] == "VAERK") + (r["LAND"] == "UDD")] = int(r["n"])
    A["foreign_owned"] = into

    owner = defaultdict(dict)
    for dataset, sel, use in (("fats_g1b_08", dict(indic_sb="V11110"), "country of the owner, 2008 to 2020"), ("fats_ctrl", dict(indic_sbs="ENT_NR", time="2021"), "country of the owner, 2021")):
        rows, updated = eurostat(dataset, **sel)
        A["tables"][dataset] = {"updated": updated, "used_for": use, "address": f"https://ec.europa.eu/eurostat/databrowser/view/{dataset}/default/table"}
        for k, v in rows:
            c = NAMES.get(k["c_ctrl"], k["c_ctrl"])
            if len(c) == 2 and c.isalpha() and c.isupper() and c != "DK" and v:
                owner[c][k["time"]] = int(v)
    A["owner_countries"] = dict(sorted(owner.items()))

    out = defaultdict(dict)
    for r in data("OFATS1", BRANCHE=["2", "3", "4", "5", "6", "7", "8", "9", "10"], ENHED=["DSANTAL", "DSANSAT"], Tid=[str(y) for y in range(2010, 2025)]):
        out[r["BRANCHE"]].setdefault(r["TID"], [None, None])[r["ENHED"] == "DSANSAT"] = int(r["n"] or 0)
    A["affiliates_by_industry"] = out
    regions = [v["id"] for x in info("OFATS3")["variables"] if x["id"] == "LANDE" for v in x["values"] if v["id"] != "TOT"]
    mix = defaultdict(Counter)
    n = {(r["LANDE"], r["TID"], r["BRANCHE"]): r["n"] for r in data("OFATS3", LANDE=regions, BRANCHE=["TOT", *BY_REGION], ENHED="DSANTAL", Tid=[str(y) for y in range(2010, 2025)])}
    whole = {(k, g): sum(x or 0 for (k_, _, g_), x in n.items() if (k_, g_) == (k, g)) for k in regions for g in BY_REGION}
    for k, y in dict.fromkeys((k, y) for k, y, _ in n):
        if n[k, y, "TOT"] is None:                               # a group of countries that Statistics Denmark does not have in the year (the EU before and after 2019)
            continue
        # secret industries (Africa and Oceania, 2010 and 2011) share what the others leave of the region's total, like their other years
        for g, x in zip(BY_REGION, fill([n[k, y, g] for g in BY_REGION], n[k, y, "TOT"], [whole[k, g] for g in BY_REGION])):
            mix[k][g] += int(x)
    A["industries_by_region"] = mix
    lands = [v["id"] for x in info("OFATS4")["variables"] if x["id"] == "LAND" for v in x["values"] if v["id"] != "TOT"]
    place, total = defaultdict(dict), {}
    for r in data("OFATS4", LAND=lands + ["TOT"], ENHED="DSANTAL", Tid=[str(y) for y in range(2009, 2025)]):
        if r["n"]:
            (total if r["LAND"] == "TOT" else place[r["LAND"]])[r["TID"]] = int(r["n"])
    A["affiliates_by_country"], A["affiliates"] = dict(sorted(place.items())), total

    rows, updated = eurostat("fats_out2_r2", indic_bp="ENT", partner=["EU27_2020", "EXT_EU27_2020"])
    A["tables"]["fats_out2_r2"] = {"updated": updated, "used_for": "affiliates by section", "address": "https://ec.europa.eu/eurostat/databrowser/view/fats_out2_r2/default/table"}
    sections = Counter()
    for k, v in rows:
        if k["nace_r2"] in SECTIONS:
            sections[SECTIONS[k["nace_r2"]]] += int(v)
    A["affiliates_by_section"] = dict(sorted(sections.items()))
    rows, updated = eurostat("fats_out_dom", indic_sbs="ENT_NR")
    A["tables"]["fats_out_dom"] = {"updated": updated, "used_for": "industry of the parents", "address": "https://ec.europa.eu/eurostat/databrowser/view/fats_out_dom/default/table"}
    parents = Counter()
    for k, v in rows:
        if k["nace_r2"] in SECTIONS:
            parents[SECTIONS[k["nace_r2"]]] += int(v)
    A["parents_by_section"] = dict(sorted(parents.items()))
    with open(os.path.join(HERE, "foreign_firms.json"), "w", encoding="utf-8") as fh:
        json.dump(A, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    print("foreign-owned 2016", into["2016"], "| owners by country 2016", sorted(((v.get("2016", 0), c) for c, v in owner.items()), reverse=True)[:12], sum(v.get("2016", 0) for v in owner.values()), sum(v.get("2021", 0) for v in owner.values()))
    print("affiliates", total, "| by section", A["affiliates_by_section"], "| parents", A["parents_by_section"])
    print({k: dict(v) for k, v in mix.items()})


if __name__ == "__main__":
    main()
