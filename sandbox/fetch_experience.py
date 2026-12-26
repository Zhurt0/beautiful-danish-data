"""Download what the job variables of version 1.1 (experience.py) are built on, into experience.json.

- The tables that Statistics Denmark attaches to its documentation of the high-quality variables of IDA: number of people, mean and
  deciles of each year, 1980 to 2011. Used here: ERHVER at the end of 2007, ERHVER79 in 2008, ATPXX in every year from 1980 to 2007,
  and the year of hiring (ANSAAR) of the main jobs of 2008. Later years are NOT stored: they are what check_additions.py tests with.
- StatBank: the share of people who are employees or unemployed in November by sex and age (RAS1Z, November 1980 to 1995, by age group;
  RAS3, November 1996 to 2007, by single year of age); how long the immigrants of 2008 have been in Denmark (RAS206); the population (FOLK1A, BEF1A).
  RAS1Z and RAS3 name a count after the 1 January that follows it: their "1981" is the population of 1 January 1981 and its work at the end
  of November 1980 (Statistics Denmark's documentation of the statistic says so of the first count, and the note to RAS3 calls 2009 to 2011 "Nov. 2008 to
  Nov. 2010"). Here every count has the year of its November, and the run stops if a table does not add up to the population of that 1 January.
- The rates of ATP, as facts of law, typed in below with their addresses. The terms of the site virk.dk were not checked: the
  rates are cited, and no table or document is copied.

All of Statistics Denmark's tables may be reused if the source is named, as under CC BY 4.0 (https://www.dst.dk/da/presse/kildeangivelse,
read 25 December 2026). They are changed here: added up and turned into shares, and Statistics Denmark is not responsible for the result.
Run: python3 sandbox/fetch_experience.py"""
import datetime, html, json, os, re, urllib.request
from fetch_calibration import CTX, data, info

HERE = os.path.dirname(os.path.abspath(__file__))
HQ = "https://www.dst.dk/da/TilSalg/data-til-forskning/generelt-om-data/dokumentation-af-data/hoejkvalitetsvariable/"
TIMES = "https://www.dst.dk/da/Statistik/dokumentation/Times/"
STATBANK = "https://www.statistikbanken.dk/"
FILE = "https://www.dst.dk/Site/Dst/SingleFiles/hojkvalbilagVar.aspx?filename="
HQ_PAGES = {"ERHVER": ("beskaeftigelsesoplysninger-der-vedroerer-ida-personer/erhver", "6ad0ecc7-f630-458e-9a51-e0bf797b006fTabel"),
            "ERHVER79": ("beskaeftigelsesoplysninger-der-vedroerer-ida-personer/erhver79", "43549974-4394-41d8-a6be-ebf6b58f940cTabel"),
            "ATPXX": ("loenoplysninger-der-vedroerer-ida-personer/atpxx", "59f5cfae-650a-49ef-85cb-2e2d13379640Tabel"),
            "ANSAAR": ("beskaeftigelsesoplysninger-der-vedroerer-ida-ansaettelser/ansaar", "6fbe89a5-2680-4a10-a342-ac5432936ffeTabel")}
# the tables of these two are only tested against (check_additions.py); their addresses are kept beside the others
TESTED = {"JOBATP": ("loenforhold-der-vedroerer-ida-ansaettelser-/jobatp", "1d822e54-bd2e-4506-8738-5cf17be5c491Tabel")}
MEANING = {v: TIMES + p for v, p in {
    "ERHVER": "ida-databasen/ida-personer/erhver", "ERHVER79": "ida-databasen/ida-personer/erhver79", "ATPXX": "ida-databasen/ida-personer/atpxx",
    "LEDIGHED_BRUTTO": "ida-databasen/ida-personer/ledighed-brutto", "LEDIGHED_NETTO": "ida-databasen/ida-personer/ledighed-netto",
    "SAMLET_BREDT_LOEN_BELOEB": "ida-databasen/ida-personer/samlet-bredt-loen-beloeb", "ANSAAR": "ida-databasen/ida-ansaettelser/ansaar",
    "ATP_BELOEB": "ida-databasen/ida-ansaettelser/atp-beloeb", "BREDT_LOENBELOEB": "moduldata-for-arbejdsmarked/bredt-loenbeloeb",
    "HELTID_32_KODE": "moduldata-for-arbejdsmarked/heltid-32-kode"}.items()}
ATP = {"full_rate_a_month": 97.20, "hours_a_month": [39, 78, 117], "parts": [[1, 3], [2, 3], [1, 1]], "from_age": 16,
       "sources": {"hours and parts": "https://virk.dk/vejledning/atp/atp-arbejdsgiver/atp-satser/", "age": "https://virk.dk/vejledning/atp/atp-arbejdsgiver/",
                   "full B rate": "https://virk.dk/assets/56NzjEqkO3QCuLE3ZWygWH/Historiske%20satser%20for%20ATP-bidraget.pdf"},
       "terms": "not checked; rates cited as facts of law"}
FULL_RATE = {"1980": 432.0, "1981": 432.0}      # the full rate of ATPXX in a year, kroner; 1,166.40 (12 x 97.20) from 1982


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90, context=CTX).read()


def number(s):
    return None if s in (".", "") else int(s.replace(".", ""))


def table(v):
    """The table attached to the page of a variable: title, and label -> {year: number}."""
    text = get(FILE + HQ_PAGES[v][1]).decode("cp1252")
    rows = [[html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"(?s)<t[dh][^>]*>(.*?)</t[dh]>", r)] for r in re.findall(r"(?s)<tr>(.*?)</tr>", text)]
    head = rows[0]
    assert head[0].lower().startswith(v.lower()) and head[1:] == [str(y) for y in range(2011, 1979, -1)], f"the table of {v} has another heading: {head}"
    return head[0], {r[0]: dict(zip(head[1:], map(number, r[1:]))) for r in rows[1:] if len(r) == len(head) and r[0] not in head[1:]}


def deciles(rows, y):
    out = [rows[f"{10 * i}% percentil"][str(y)] for i in range(1, 10)]
    assert None not in out and out == sorted(out), f"the deciles of {y} are not there or not in order: {out}"
    return out


def main():
    hq, titles = {}, {}
    for v in HQ_PAGES:
        titles[v], hq[v] = table(v)
    above = lambda v, y: next(d[str(y)] for k, d in hq[v].items() if "forskellig fra nul" in k)
    hired = {}
    for k, d in hq["ANSAAR"].items():           # "1995      : 1995"
        m = re.fullmatch(r"(\d{4})\s*: (\d{4})", k)
        if m and m.group(1) == m.group(2) and int(m.group(1)) <= 2007:
            hired[m.group(1)] = d["2008"]
    assert sorted(hired) == [str(y) for y in range(1980, 2008)] and None not in hired.values(), "the years of hiring in 2008 are not all there"

    people = {r["TID"]: int(r["n"]) for r in data("FOLK1A", **{"OMRÅDE": "000", "KØN": "TOT", "ALDER": "IALT", "CIVILSTAND": "TOT", "Tid": ["2008K1", "2009K1"]})}
    # employees and unemployed (the status that ERHVER counts) and everybody, by year, sex and age
    active, everybody = {}, {}

    def count(y, s, a, on, n):
        for d, k in ((everybody, True), (active, on)):
            if k:
                cell = d.setdefault(y, {}).setdefault(s, {})
                cell[a] = cell.get(a, 0) + int(n or 0)
    # the year of the November is one less than the label, see above
    groups = {"FUN", "FAG", "UFA", "BES", "ARBL"}                          # salaried, skilled, unskilled, employees not further stated; unemployed
    for r in data("RAS1Z", **{"OMRÅDE": "000", "ARBSTIL": ["*"], "STATSB": ["*"], "ALDER": ["*"], "KØN": ["K", "M"], "Tid": [str(y) for y in range(1981, 1997)]}):
        count(str(int(r["TID"]) - 1), r["KØN"], r["ALDER"], r["ARBSTIL"] in groups, r["n"])
    singles = {"TOP", "LHN", "LMN", "LGN", "ALT", "LUN", "ARBL"}           # top managers, employees at high, middle and basic level, other, not stated; unemployed
    for r in data("RAS3", SOCIO=["*"], ALDER=["*"], KOEN=["K", "M"], Tid=[str(y) for y in range(1997, 2009)]):
        if r["ALDER"] != "TOT":
            count(str(int(r["TID"]) - 1), r["KOEN"], r["ALDER"], r["SOCIO"] in singles, r["n"])
    january = {"2008": people["2008K1"]}         # everybody on 1 January; BEF1A ends in 2006, FOLK1A begins in 2008, so 2007 is not compared
    for r in data("BEF1A", **{"OMRÅDE": "000", "KOEN": ["K", "M"], "CIVILSTAND": ["*"], "ALDER": ["*"], "Tid": [str(y) for y in range(1981, 2007)]}):
        january[r["TID"]] = january.get(r["TID"], 0) + int(r["n"] or 0)
    assert sorted(everybody) == [str(y) for y in range(1980, 2008)], "a November from 1980 to 2007 is missing"
    for y, n in january.items():                 # the tables of 1994 differ by one person
        assert abs(sum(sum(d.values()) for d in everybody[str(int(y) - 1)].values()) - n) <= 1, f"the count of November {int(y) - 1} is not the population of 1 January {y}"
    for y in range(1996, 2008):                  # the open age groups were for that sum only
        for s in everybody[str(y)]:
            everybody[str(y)][s] = {a: n for a, n in everybody[str(y)][s].items() if a.isdigit()}
    share = {y: {s: {a: round(active[y][s].get(a, 0) / n, 5) for a, n in everybody[y][s].items() if n} for s in everybody[y]} for y in sorted(everybody)}

    names = {v["id"]: v["text"] for x in info("RAS206")["variables"] if x["id"] == "OPHTID" for v in x["values"]}
    stay = {}                                    # years since immigration: [from, to) -> immigrants aged 16 to 66, 2008, western and other countries, both sexes
    for r in data("RAS206", OPRINDLAND=["32", "34"], OPHTID=["*"], SOCIO=["*"], KON=["K", "M"], ALDER="16-66", Tid="2008"):
        t = names[r["OPHTID"]].lower()
        d = [int(x) for x in re.findall(r"\d+", t)]
        k = "0-1" if t.startswith(("under", "less", "below")) else f"{d[0]}-" if len(d) == 1 else f"{d[0]}-{d[1]}"
        stay[k] = stay.get(k, 0) + int(r["n"] or 0)

    tables = {t: {"title": info(t)["text"], "url": STATBANK + t} for t in ("RAS1Z", "RAS3", "RAS206", "FOLK1A", "BEF1A")}
    json.dump({"retrieved": datetime.date.today().isoformat(), "terms": "https://www.dst.dk/da/presse/kildeangivelse", "meaning": MEANING, "tables": tables,
               "hq": {v: {"title": titles.get(v, ""), "page": HQ + p, "table": FILE + f, "use": "in the draw" if v in HQ_PAGES else "tested only"} for v, (p, f) in {**HQ_PAGES, **TESTED}.items()},
               "population": {"2007": people["2008K1"], "2008": people["2009K1"]},
               "erhver_2007": {"people": above("ERHVER", 2007), "deciles": deciles(hq["ERHVER"], 2007)},
               "erhver79_2008": {"people": above("ERHVER79", 2008), "deciles": deciles(hq["ERHVER79"], 2008)},
               "atpxx": {str(y): deciles(hq["ATPXX"], y) for y in range(1980, 2008)}, "atpxx_full": FULL_RATE, "atp": ATP,
               "hired_2008": hired, "stay_2008": stay, "share": share},
              open(os.path.join(HERE, "experience.json"), "w"), ensure_ascii=False, indent=0)
    print(people, above("ERHVER", 2007), above("ERHVER79", 2008), sum(hired.values()), stay)


if __name__ == "__main__":
    main()
