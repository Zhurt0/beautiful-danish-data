"""Download what the registers of owners (owners_register.py: EJER, EJVK, EJSA, FORMEJER, FORMAND) are built on, into owners.json.

StatBank (api.statbank.dk; tables anyone can open, no microdata):
- EJ67, the price index of sales, the whole country, by kind of property: how the value of a home moves. (Statistics Denmark refers to it for the years from 2023, which EJ6 does not have.)
- EJEN88, sales by kind of property and transfer: the shares of free trade, transfers inside a family and others, every year; and the purchase sum in per cent of the taxable value, which gives the
  public valuation and how much cheaper the other transfers are.
- EJERFOF1, the mean value of a co-operative home per family by municipality, every year. FORMUE11, the quartiles and the mean per holder in the whole country, from 2014: how the values spread.
- EJDFOE1, properties by kind, 2014, the whole country: what other real estate is. The holiday homes of a municipality are in homes.json (BOL101).
Not stored, because check_owners.py tests with it: families with real estate and its value by region, flats among houses and flats, mean prices, mean valuations, co-operative homes of single people and couples.
The codes come from Statistics Denmark's pages (PAGES). The script reads them again and stops if a page no longer says what owners_register.py builds on.

All of this may be reused, also commercially, if Statistics Denmark is named, as under CC BY 4.0 (https://www.dst.dk/da/presse/kildeangivelse, read 27 December 2026).
The numbers are changed here: turned into shares and ratios, and Statistics Denmark is not responsible for the result.
Run: python3 sandbox/fetch_owners.py"""
import datetime, json, os
from fetch_calibration import YEARS, data, info
from fetch_homes import STATBANK, TIMES, page, put

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = {"0111": "house", "2103": "flat", "0801": "cottage"}                  # kinds of property in the tables of sales
WAYS = {"1": "1", "2": "2", "3": "4"}                                         # kinds of transfer -> OVERDRAG_KD; auctions (3) are published together with 4
OTHER = {"C": 5, "E": 8, "F": 7, "G": 11, "I": 23, "J": 9, "K": 0}            # EJDFOE1 -> EJENDOMTYPE: one code for each group, STYLISED. Not here: houses, flats, co-operatives, holiday homes
SHAPE = {"225": "q1_with", "220": "median_with", "230": "q3_with", "235": "mean_with"}
SALES, PROPERTY, WEALTH = TIMES + "ejendomssalg/", TIMES + "ejendomsstatistik/", TIMES + "moduldata-for-formue-og-gaeld/"
PAGES = {   # variable: the page, and words that must stand on it
    "EJERPCT": (PROPERTY + "ejerpct", ["Fra 2007 er feltet sat til 1, hvis ejeren ejer hele ejendommen", "angivet med 2 decimaler"]),
    "1 October": ("https://www.dst.dk/da/TilSalg/data-til-forskning/generelt-om-data/dokumentation-af-data/hoejkvalitetsvariable/Ejendomme/EJERPCT", ["1. oktober"]),
    "EJDVBLB": (PROPERTY + "ejdvblb", ["Fra 2004 er vurderingen fastsat pr. 1. oktober året før", "i hele kroner"]),
    "BENYTKOD": (PROPERTY + "benytkod", ["fastlagt i forbindelse med en vurdering", "Ejerlejlighed, beboelse (etageejendomme)", "Sommerhus"]),
    "KOEBESUM": (SALES + "koebesum", ["i hele kroner"]),
    "OVERTAG_DATO": (SALES + "overtag-dato", ["hvor køber overtager ejendommen", "udlevering af nøglerne"]),
    "KONT_OMREGN_DATO": (SALES + "kont-omregn-dato", ["Hvis SLUTSEDDEL_DATO ikke er oplyst, bruges skødedatoen"]),
    "SKOEDE_DATO": (SALES + "skoede-dato", ["Dato for anmeldelse af skødet"]),
    "OVERDRAG_KD": (SALES + "overdrag-kd", ["auktion (kode 3) og salg i øvrigt (kode 4) slået sammen", "Familiesalg", "Alm. frit salg"]),
    "SALG_TYPE": (SALES + "salg-type", ["Salgstype 011 - Enfamiliehuse", "Salgstype 080 - Sommerhuse", "Salgstype 210 - Ejerlejligheder"]),
    "EJERFORH_EFTER_SALG": (SALES + "ejerforh-efter-salg", ["Uoplyst enhedsejerforhold", "Privatpersoner"]),
    "EJENDOMTYPE": (WEALTH + "ejendomtype", ["2 = Enfamiliehuse", "16 = Sommerhuse", "25 = Ejerlejligheder", "5= Beboelsesejendomme med 4-8 lejligheder", "7 = Andre beboelsesejendomme", "8 = Beboelses- og forretningsejendomme",
                                             "9 = Forretningsejendomme", "11 = Bebyggede landbrug", "23 = Ubebyggede landbrugsarealer", "Andre ejendomme"]),
    "MARKEDSVAERDI": (WEALTH + "markedsvaerdi", ["alle voksne - som ikke er hjemmeboende børn - er ligestillede andelshavere"]),
}


def main():
    for v, (url, words) in PAGES.items():
        text = page(url)
        for w in words:
            assert w in text, f"the page of {v} no longer says: {w}"
    tables, index, sales, ratio, coop, shape, other = {}, {}, {}, {}, {}, {}, {}
    for t in ("EJ67", "EJEN88", "EJERFOF1", "FORMUE11", "EJDFOE1"):
        i = info(t)
        tables[t] = {"title": i["text"], "updated": i.get("updated", "")[:10], "url": STATBANK + t}
    for r in data("EJ67", OMRÅDE=["000"], EJENDOMSKATE=list(KINDS), TAL=["100"], Tid=YEARS):
        index.setdefault(KINDS[r["EJENDOMSKATE"]], {})[r["TID"]] = r["n"]
    for r in data("EJEN88", OMRÅDE=["000"], EJENDOMSKATE=list(KINDS), BNØGLE=["1", "5"], OVERDRAG=list(WAYS), Tid=YEARS):
        d = sales if r["BNØGLE"] == "1" else ratio
        d.setdefault(KINDS[r["EJENDOMSKATE"]], {}).setdefault(r["TID"], {})[WAYS[r["OVERDRAG"]]] = r["n"]
    koms = [v["id"] for v in next(v for v in info("EJERFOF1")["variables"] if v["id"] == "BOPKOM")["values"] if len(v["id"]) == 3 and not v["id"].startswith("0")]
    for r in data("EJERFOF1", FORMGLD=["115"], BOPKOM=["000", *koms], ENHED=["125"], FAMTYPE=["A0"], Tid=YEARS):
        if r["n"]:                                                            # not published where nearly nobody has one
            coop.setdefault(r["TID"], {})[r["BOPKOM"]] = int(r["n"])
    for r in data("FORMUE11", FORM1=["FGA2"], ENHED=list(SHAPE), ALDER=["1802"], KØN=["MOK"], POPU=["5025"], Tid=["*"]):
        shape.setdefault(r["TID"], {})[SHAPE[r["ENHED"]]] = int(r["n"])
    for r in data("EJDFOE1", VAERDI=["100"], BOPKOM=["000"], ENHED=["100"], EJENTYP=list(OTHER), Tid=["2014"]):
        put(other, r["n"], str(OTHER[r["EJENTYP"]]))
    assert all(set(d[k]) == set(YEARS) and all(d[k].values()) for d in (index, sales, ratio) for k in KINDS.values()), "a year is missing in the tables of sales"
    assert all(n for d in (sales, ratio) for k in d.values() for y in k.values() for n in y.values()), "a number is missing in EJEN88"
    json.dump({"retrieved": datetime.date.today().isoformat(), "terms": "Reuse with the source named: https://www.dst.dk/da/presse/kildeangivelse", "tables": tables, "pages": {v: u for v, (u, _) in PAGES.items()},
               "index": index, "sales": sales, "ratio": ratio, "coop_mean": coop, "coop_shape": shape, "other": other},
              open(os.path.join(HERE, "owners.json"), "w"), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(koms), "municipalities;", {y: len(c) - 1 for y, c in coop.items()}, "with a value;", other, index["house"]["2008"], index["house"]["2025"])


if __name__ == "__main__":
    main()
