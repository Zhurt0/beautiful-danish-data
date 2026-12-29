"""Download what the registers of families and children (families_register.py: FTDB, FAIK, DAGI, BUA) are built on, into families.json.

StatBank (api.statbank.dk; tables anyone can open, no microdata):
- PAS11, children in care by kind and single year of age: the whole country, every year; and by municipality, the years in USED only. FOLK1A: the children of that age on 1 October.
- PAS22, institutions and children by kind: how many children an institution has.
- BU03B, children placed in care on 31 December by legal ground, sex and single year of age; BU02B by place, every year in all, and by place and age the years in USED_PLACES only.
- ANBIVS4, new placements by sex and age.
Not stored, because check_families.py tests with it: municipalities of 2008, 2011 and 2014 in PAS11, place by age of those years in BU02B, new placements by consent, income and education of families.
Our own copy of Statistics Denmark's education register (education/, fetch_education.py): the group and the months of schooling of each education code in Datamark, for FAMHOEJSTUDDA.
The codes come from Statistics Denmark's pages (PAGES). The script reads them again and stops if a page no longer says what families_register.py builds on.

All of this may be reused, also commercially, if Statistics Denmark is named, as under CC BY 4.0 (https://www.dst.dk/da/presse/kildeangivelse, read 27 December 2026).
The numbers are changed here: added up and turned into shares, and Statistics Denmark is not responsible for the result.
Run: python3 sandbox/fetch_families.py"""
import ast, datetime, json, os, re
from fetch_calibration import data, info
from fetch_homes import STATBANK, TIMES, page, put
import education_tables

HERE = os.path.dirname(os.path.abspath(__file__))
USED = ["2009", "2010", "2012", "2013"]                    # the municipalities of the other years are kept for the tests
USED_PLACES = ["2009", "2010", "2012", "2013", "2015"]
KIND = {"150": "201", "151": "151", "152": "152", "154": "154", "160": "224", "153": "153", "157": "226", "264": "264"}      # PAS11 -> YDELSE; full-day schools (170) have no code of their own
GROUND = {"110": "110", "120": "120", "150": "150", "180": "180", "199": "199"}      # BU03B -> PGF; without the three that follow a criminal case (130, 161, 170)
AGES = [(0, 2), (3, 5), (6, 9), (10, 13)]
PLACED_AGES = [(0, 5), (6, 11), (12, 14), (15, 17), (18, 22)]
FAIK, DAGI, BUA, FTDB = (TIMES + p for p in ("familieindkomst/", "indskrevne-i-daginstitutioner/", "boern-og-unge/", "fertilitetsdatabasen--afsluttet-/"))
PAGES = {   # variable: the page, and words that must stand on it
    "FAMILIE_ID": (FAIK + "familie-id", ["Personerne i en familie bor på samme adresse", "Er under 25 år"]),
    "FAMLOENMV_13": (FAIK + "famloenmv-13", ["er baseret på LOENMV_13 fra Personindkomster", "inkl. hjemmeboende børn under 25 år"]),
    "FAMAEKVIVADISP_13": (FAIK + "famaekvivadisp-13", ["(0,5 * antal personer over 14 år)", "antal personer under 15 år"]),
    "FAMSOCIOGRUP_13": (FAIK + "famsociogrup-13", ["er socio13 for den voksne person i familien der har den højeste personindkomst", "Ingen skattepligtig voksen"]),
    "FAMHOEJSTUDDA": (FAIK + "famhoejstudda", ["hovedgruppe 20 og 25 betragtes som sidestillede", "efter højeste PRIA", "Familie uden fuldt skattepligtig voksen"]),
    "FAMANTALFSKATTEPLIGTIGE": (FAIK + "famantalfskattepligtige", ["Hjemmeboende børn under 25 år tæller ikke som voksen"]),
    "FAMBOLIGFORM": (FAIK + "famboligform", ["Bolig beboet af ejer", "er større end 0 kr"]),
    "FAMBOLIGTYPE": (FAIK + "famboligtype", ["Parcelhuse", "Etageboliger", "Kollegieboliger", "Fælleshusholdninger"]),
    "FAMTYPE": (FAIK + "famtype", ["Samlevende par", "Samboende par", "Enlig mænd (herunder også ikke hjemmeboende børn)", "Enlig kvinder"]),
    "FAMSYG_BARSEL_13": (FAIK + "famsyg-barsel-13", ["FAMSYG_BARSEL_13=ADAGP+BDAGP"]),
    "YDELSE": (DAGI + "ydelse", ["Vuggestue", "Børnehave", "Aldersintegreret institution", "Dagpleje", "SFO folkeskole", "Legestue"]),
    "TALDER": (DAGI + "talder", ["Barnets alder på opgørelsestidspunktet"]), "DKOM": (DAGI + "dkom", ["den kommune, der driver dagtilbuddet"]),
    "INSTNRBP": (DAGI + "instnrbp", ["Før 2015 er institutionsnummeret femcifret"]),
    "PGF": (BUA + "pgf", ["Anbragt med samtykke", "Efterværn med døgnophold", "Formandsafgørelse", "Uoplyst paragraf"]),
    "STSTED": (BUA + "ststed", ["Skift inden for samme anbringelsesstedstype (STSTED) kan ikke ses i registret", "Netværksplejefamilie", "Socialpædagogisk opholdssted"]),
    "SAG_VTIL": (BUA + "sag-vtil", ["SAG_VTIL=31-DEC-9999", "ophør af støtten (også ved død)"]), "SAG_VFRA": (BUA + "sag-vfra", ["skift i den paragraf", "flytning til anden type af anbringelsessted"]),
    "ANTAL": (FTDB + "antal", ["født af samme mor på samme dag betragtes som flerfødsler", "født over midnat", "født før 1973"]),
    "MDOED": (FTDB + "mdoed", ["Død 1. uge", "Død 2-4 uge", "Død 1-11.md", "Dødsfald efter 1. år"]), "FREGKO": (FTDB + "fregko", ["fødregsogn eller land"]),
    "PNRB": (FTDB + "pnrb", ["en henvisning til en mor eller far"]),
}
LABELS = ("FAMDISPONIBEL", "FAMLOENMV", "FAMOVERFOERINDK", "FAMFORMUEINDK", "FAMRENTEUDGIFTER", "FAMPENSIONIALT", "FAMINDKOMSTIALT", "FAMERHVERVSINDK", "FAMANDOVERFORSEL", "FAMAEKVIVADISP",
          "FAMVIRKOVERSKUD", "FAMKONTANTHJAELP", "FAMPENSOFFENTLIG")        # the list says "Ingen label"; the page of each has one


def group(age, groups):
    return next(k for k, (lo, hi) in enumerate(groups) if lo <= age <= hi)


def add(d, n, at, size, *keys):
    """Add n to place `at` of the list under the keys."""
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    d.setdefault(keys[-1], [0] * size)[at] += int(n or 0)


def main():
    for v, (url, words) in PAGES.items():
        text = page(url)
        for w in words:
            assert w in text, f"the page of {v} no longer says: {w}"
    years = {t: next([v["id"] for v in x["values"]] for x in info(t)["variables"] if x.get("time")) for t in ("PAS11", "BU03B", "ANBIVS4", "PAS22")}
    koms = [v["id"] for v in next(x for x in info("PAS11")["variables"] if x["id"] == "OMRÅDE")["values"] if v["id"] != "000"]
    tables = {}
    for t in ("PAS11", "PAS22", "FOLK1A", "BU02B", "BU03B", "ANBIVS4"):
        i = info(t)
        tables[t] = {"title": i["text"], "updated": i.get("updated", "")[:10], "url": STATBANK + t}

    # day care
    ages, care, children, here = [str(a) for a in range(14)], {}, {}, {}
    counted = [y for y in years["PAS11"] if y >= "2008"]                    # FOLK1A begins in 2008
    for r in data("PAS11", OMRÅDE=["000"], FORANSTALT=list(KIND), EJER=["TOTAL"], ALDER=ages, Tid=counted):
        add(care, r["n"], int(r["ALDER"]), 14, r["TID"], KIND[r["FORANSTALT"]])
    for r in data("FOLK1A", OMRÅDE=["000"], KØN=["TOT"], ALDER=ages, CIVILSTAND=["TOT"], Tid=[y + "K4" for y in counted]):
        add(children, r["n"], int(r["ALDER"]), 14, r["TID"][:4])
    for r in data("FOLK1A", OMRÅDE=koms, KØN=["TOT"], ALDER=ages, CIVILSTAND=["TOT"], Tid=[y + "K4" for y in USED]):
        here[r["OMRÅDE"], r["TID"][:4], int(r["ALDER"])] = r["n"] or 0
    municipality = {k: {c: [[0, 0.0] for _ in AGES] for c in KIND.values()} for k in koms}       # children in each kind by age, and how many there would be if the municipality were like the country
    for r in data("PAS11", OMRÅDE=koms, FORANSTALT=list(KIND), EJER=["TOTAL"], ALDER=ages, Tid=USED):
        a, y, c = int(r["ALDER"]), r["TID"], KIND[r["FORANSTALT"]]
        cell = municipality[r["OMRÅDE"]][c][group(a, AGES)]
        cell[0] += int(r["n"] or 0)
        cell[1] = round(cell[1] + here[r["OMRÅDE"], y, a] * care[y].get(c, [0] * 14)[a] / children[y][a], 2)
    n = {}
    for r in data("PAS22", OMRÅDE=["000"], PASTIL=[k for k in KIND if k != "150"], EJERFORM=["TOTAL"], ART=["111", "113"], Tid=USED):
        put(n, r["n"] or 0, KIND[r["PASTIL"]], r["ART"])
    size = {k: round(x["113"] / x["111"], 1) for k, x in n.items()}

    # children placed in care
    ground, place, pattern, new = {}, {}, {}, {}
    first = [y for y in years["BU03B"] if y >= "2007"]
    for r in data("BU03B", FORAN=list(GROUND), ALDER=[str(a) for a in range(23)], KØN=["M", "K"], Tid=first):
        add(ground, r["n"], int(r["ALDER"]), 23, r["TID"], GROUND[r["FORAN"]], "1" if r["KØN"] == "M" else "2")
    codes = [v["id"] for v in next(x for x in info("BU02B")["variables"] if x["id"] == "ANBRINGELSE")["values"] if v["id"] != "000"]
    for r in data("BU02B", ANBRINGELSE=codes, ALDER=["IALT"], KØN=["TOT"], Tid=first):
        if r["n"]:
            put(place, r["n"], r["TID"], r["ANBRINGELSE"])
    for r in data("BU02B", ANBRINGELSE=codes, ALDER=[str(a) for a in range(23)], KØN=["TOT"], Tid=USED_PLACES):
        add(pattern, r["n"], group(int(r["ALDER"]), PLACED_AGES), len(PLACED_AGES), r["ANBRINGELSE"])
    for r in data("ANBIVS4", FORAN=["0"], ALDER1=["0005", "0611", "1217"], KON=["D", "P"], Tid=[y for y in years["ANBIVS4"] if y <= first[-1]]):
        put(new, r["n"], r["TID"], r["ALDER1"], "1" if r["KON"] == "D" else "2")

    # the group and the months of schooling of the education codes that Datamark uses
    tree = ast.parse(open(os.path.join(HERE, "generate.py"), encoding="utf-8").read())
    edu = ast.literal_eval(next(x.value for x in tree.body if isinstance(x, ast.Assign) and getattr(x.targets[0], "id", "") == "EDU"))
    (head, rows), *_ = education_tables.main_tables()
    of = {r[head.index("AUDD")]: r for r in rows}
    school = {c: [of[c][head.index("AFSP1E")][:4], int(of[c][head.index("PRIA")])] for level in edu.values() for c, _ in level}

    labels = {}
    for v in LABELS:
        labels[v] = re.search(r"Langt navn (.+?) Generel Beskrivelse", page(FAIK + v.lower()))[1]
    json.dump({"retrieved": datetime.date.today().isoformat(), "terms": "Reuse with the source named: https://www.dst.dk/da/presse/kildeangivelse", "tables": tables, "pages": {v: u for v, (u, _) in PAGES.items()},
               "care": care, "children": children, "municipality": municipality, "size": size, "ground": ground, "place": place, "place_by_age": pattern, "new": new, "education": school, "labels": labels},
              open(os.path.join(HERE, "families.json"), "w"), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(koms), "municipalities;", {y: sum(map(sum, c.values())) for y, c in care.items()}, size, {y: sum(sum(map(sum, s.values())) for s in g.values()) for y, g in ground.items()}, len(school), "education codes", labels)


if __name__ == "__main__":
    main()
