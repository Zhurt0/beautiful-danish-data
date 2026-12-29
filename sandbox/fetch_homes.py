"""Download what the homes (homes_register.py: ADRESSE_ID, BEFADR, BEFBOP, FLYT, BOL) are built on, into homes.json.

StatBank (api.statbank.dk; tables anyone can open, no microdata):
- BOL104, dwellings by municipality, use, tenure and type of household, 1 January 2010: which kind of house a household lives in.
- BOL101, the same day: who owns the homes that are let, by municipality and use; the dwellings and holiday homes nobody is registered in; the year of construction.
- BOL103, the same day, the whole country: rooms and size by use and number of people.
- BOL201, the same day, the whole country: people by age and use, for student hostels and institutions only.
- EJERFOF1: families with a co-operative dwelling by municipality, every year. FORMUE11: people with one, in all, from 2014.
The tables of dwellings begin in 2010; Statistics Denmark says that the count on 1 January 2010 is the file of 31 December 2009, and BOL ends with 2008.
- The number of rows of the real files FORMAND (one a person with a co-operative home) for the years before 2014: Statistics Denmark's list of the register's datasets.
Not stored, because check_homes.py tests with it: people with a co-operative home by sex and age, homes of owners by municipality, rooms by tenure, people by age in other houses, sales, moves.
The codes of BOL come from Statistics Denmark's pages (PAGES). The script reads them again and stops if a page no longer says what homes_register.py builds on.

All of this may be reused, also commercially, if Statistics Denmark is named, as under CC BY 4.0 (https://www.dst.dk/da/presse/kildeangivelse, read 27 December 2026).
The numbers are changed here: added up and turned into shares, and Statistics Denmark is not responsible for the result.
Run: python3 sandbox/fetch_homes.py"""
import datetime, html, json, os, re, urllib.request
from fetch_calibration import CTX, YEARS, data, info
from secret_figures import fill

HERE = os.path.dirname(os.path.abspath(__file__))
DAY = "2010"                      # the first year of the tables of dwellings, 1 January
STATBANK = "https://www.statistikbanken.dk/"
DATASETS = "https://www.dst.dk/extranet/ForskningVariabellister/Datasaetlister/FORMAND%20-%20Formue%20og%20g%C3%A6ld%20formue%20andel.html"
TIMES = "https://www.dst.dk/da/Statistik/dokumentation/Times/"
BED, CENSUS = TIMES + "bolig---ejendoms-databasen--bed-/", TIMES + "boligtaelling/"
PAGES = {   # variable: the page, and words that must stand on it
    "ADRESSE_ID": (TIMES + "moduldata-for-befolkning-og-valg/adresse-id", ["Afidentificeret bopælsadresse"]),
    "BOP_VTIL": (TIMES + "moduldata-for-sociale-forhold--sundhedsvaesen--retsvaesen/bop-vtil", ["trækker vi 1 dag fra datofeltet BOP_VTIL", "uden overlap af datoer"]),
    "BOPIKOM": (TIMES + "forskningsservice/bopikom", ["vejnr., husnr., husbogstav, etage, side/dør", "afidentificeres"]),
    "EJENDOMSNUMMER": (BED + "ejendomsnummer", ["entydigt inden for kommunen", "ejerlejligheders ejendomnumre ikke er omfattet"]),
    "EJERLEJLIGHEDSNUMMER": (BED + "ejerlejlighedsnummer", ['ikke er ejerlejlighederne er angivet ved "0"']),
    "UDLEJNINGSFORHOLD": ("https://www.dst.dk/da/TilSalg/data-til-forskning/generelt-om-data/dokumentation-af-data/hoejkvalitetsvariable/Boligforhold/UDLEJNINGSFORHOLD", ["1. Udlejet", "2. Benyttet af ejeren", "3. Ikke benyttet"]),
    "EJERFORHOLD": (BED + "ejerforhold", ["10 Privatpersoner eller interessentskab", "20 Almennyttig boligselskab", "30 Aktieselskaber", "41 Privat andelsboligforening", "50 Den kommune, hvori ejendommen er beliggende", "90 Andet"]),
    "ENHEDSANVENDELSE": (CENSUS + "enhedsanvendelse", ["120 Fritliggende", "130 Række-", "140 Etagebolig", "150 Kollegium", "160 Døgninstitution", "510 Sommerhus"]),
    "BOLIGTYPE": (CENSUS + "boligtype", ["1 Egentlig beboelseslejlighed", "4 Fællesbolig", "5 Sommer-/fritidsbolig"]),
    "ANTAL_VAERELSER": (CENSUS + "antal-vaerelser", []), "BOLIGAREAL": (CENSUS + "boligareal", []), "SAMLET_AREAL": (CENSUS + "samlet-areal", []), "OPFOERELSESAAR": (CENSUS + "opfoerelsesaar", []),
}
TYPE = {"1M": "S", "1K": "S", "PAR": "P", "PA": "P", "IHB": "B", "AH": "M", "FH": "M"}      # single, couple, child living without parents, several families
OUT = ("570", "UOPL")           # other uses (0.7 per cent of the homes) and what is not stated are left out


def page(url, code="utf-8"):
    t = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90, context=CTX).read().decode(code, "replace")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def put(d, n, *keys):
    """Add n to the number under the keys of nested dictionaries."""
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    d[keys[-1]] = d.get(keys[-1], 0) + int(n)


def main():
    for v, (url, words) in PAGES.items():
        text = page(url)
        for w in words:
            assert w in text, f"the page of {v} no longer says: {w}"
    rows = {y: int(n.replace(".", "")) for y, n in re.findall(r"FORMAND(\d{4}) \S+ \d+ ([\d.]+) ", page(DATASETS, "latin-1"))}
    assert set(YEARS) <= set(rows), "the list of datasets of FORMAND has changed"
    koms = [v["id"] for v in next(v for v in info("EJERFOF1")["variables"] if v["id"] == "BOPKOM")["values"] if len(v["id"]) == 3 and not v["id"].startswith("0")]
    tables = {}
    for t in ("BOL101", "BOL103", "BOL104", "BOL201", "EJERFOF1", "FORMUE11"):
        i = info(t)
        tables[t] = {"title": i["text"], "updated": i.get("updated", "")[:10], "url": STATBANK + t}

    use, owner, empty, occupied, rooms, built, age, families = {}, {}, {}, {}, {}, {}, {}, {}
    for r in data("BOL104", AMT=koms, BEBO=["1000"], ANVENDELSE=["*"], UDLFORH=["*"], HUSTYP=["*"], ANTBØRN=["*"], Tid=[DAY]):
        if r["n"]:
            put(occupied, r["n"], r["AMT"])
            if r["ANVENDELSE"] not in OUT and r["UDLFORH"] not in OUT:
                t = TYPE[r["HUSTYP"]]
                put(use, r["n"], r["AMT"], r["UDLFORH"], t + ("" if t in "BM" else "0" if r["ANTBØRN"] == "0" else "1"), r["ANVENDELSE"])
    for r in data("BOL101", OMRÅDE=koms, BEBO=["*"], ANVENDELSE=["*"], UDLFORH=["*"], EJER=["*"], OPFØRELSESÅR=["*"], Tid=[DAY]):
        if r["n"] and r["ANVENDELSE"] not in OUT:
            if r["BEBO"] == "1000":
                if r["UDLFORH"] == "LEJ":
                    put(owner, r["n"], r["OMRÅDE"], r["ANVENDELSE"], r["EJER"])
            else:
                put(empty, r["n"], r["OMRÅDE"], r["ANVENDELSE"], r["EJER"])
    for r in data("BOL101", OMRÅDE=["000"], BEBO=["*"], ANVENDELSE=["*"], UDLFORH=["*"], EJER=["*"], OPFØRELSESÅR=["*"], Tid=[DAY]):
        if r["n"] and r["ANVENDELSE"] not in OUT and r["OPFØRELSESÅR"] not in OUT and not (r["BEBO"] == "1000" and r["UDLFORH"] in OUT):
            put(built, r["n"], "lived in" if r["BEBO"] == "1000" else "empty", r["ANVENDELSE"], r["EJER"] if r["UDLFORH"] != "EJ" else "EJ", r["OPFØRELSESÅR"])
    for r in data("BOL103", AMT=["000"], BEBO=["*"], ANVENDELSE=["*"], ANTVÆR=["*"], BOLIGSTØR=["*"], HUSSTØR=["*"], Tid=[DAY]):
        if r["n"] and r["ANVENDELSE"] not in OUT and r["ANTVÆR"] not in OUT and r["BOLIGSTØR"] not in OUT:
            put(rooms, r["n"], r["ANVENDELSE"], "0" if r["BEBO"] != "1000" else r["HUSSTØR"][0], f"{r['ANTVÆR'][0]}|{r['BOLIGSTØR']}")
    for r in data("BOL201", AMT=["000"], ANVENDELSE=["*"], UDLFORH=["LEJ"], EJER=["*"], OPFØRELSESÅR=["*"], ALDER1=["*"], KOEN=["*"], Tid=[DAY]):
        if r["n"] and r["ANVENDELSE"] not in OUT:
            put(age, r["n"], "hostel" if r["ANVENDELSE"] == "150" else "institution" if r["ANVENDELSE"] == "160" else "other", r["ALDER1"].split("-")[0])
    coop = {(r["TID"], r["BOPKOM"]): r["n"] for r in data("EJERFOF1", FORMGLD=["115"], BOPKOM=["000", *koms], ENHED=["105"], FAMTYPE=["A0"], Tid=YEARS)}
    for y in YEARS:                      # one municipality (825) is secret: what the others leave of Denmark, which is 0 to 2 families
        for k, n in zip(koms, fill([coop[y, k] for k in koms], coop[y, "000"])):
            put(families, int(n), y, k)
    people = {}
    for r in data("FORMUE11", FORM1=["FGA2"], ENHED=["240"], ALDER=["1802"], KØN=["MOK"], POPU=["5005", "5025"], Tid=["*"]):
        put(people, r["n"], r["TID"], "with" if r["POPU"] == "5025" else "all")
    json.dump({"retrieved": datetime.date.today().isoformat(), "terms": "Reuse with the source named: https://www.dst.dk/da/presse/kildeangivelse", "day": f"{DAY}-01-01",
               "last_census": 2008, "tables": tables, "pages": {v: u for v, (u, _) in PAGES.items()}, "datasets": DATASETS,
               "use": use, "owner": owner, "empty": empty, "occupied": occupied, "rooms": rooms, "built": built, "age": age,
               "coop_families": families, "coop_people": people, "coop_rows": {y: rows[y] for y in YEARS if y not in people}},
              open(os.path.join(HERE, "homes.json"), "w"), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(koms), "municipalities;", sum(occupied.values()), "homes lived in;", sum(sum(o.values()) for u in empty.values() for o in u.values()), "not;", {y: n["with"] for y, n in people.items()}, {y: rows[y] for y in YEARS if y not in people})


if __name__ == "__main__":
    main()
