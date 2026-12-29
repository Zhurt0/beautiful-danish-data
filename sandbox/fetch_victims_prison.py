"""Download what the victims (victims_register.py: KROF) and the arrests, custody and prison terms (imprisonment_register.py: KRIN) are built on, into victims.json and imprisonment.json.

StatBank (api.statbank.dk; tables anyone can open, no microdata):
- STRAF5, victims of reported crimes by nine-digit offence, sex, age and year. Stored: how many of each four-digit offence there are in every year; how many of each nine-digit offence; and who they are
  (sex and twelve age groups), added up over periods of six years. **The years in KEPT are left out of who they are, because check_crime.py tests with them.**
- STRAF70, arrests by offence and how they ended (from its first year on). Its table by sex is not stored, for the same reason.
Statistics Denmark's pages with the codes: OFR_GER9 (the nine digits, each with the first and the last day it is valid), IND_FGSLSTED (the places). Which seven-digit offence is which nine-digit one is found by their texts, which are the same words
(the seven digits are in more_codes.json); the ages an offence names are read from its text and from the group it is in (the page of OFR_GER9). The script reads the pages in PAGES again and stops if one no longer says what the two modules build on.
Not used: offences whose victim dies (homicide, killing on request, help to suicide, violence with death), because these people live on in Datamark; deaths by violence are in DODSAASG on their own;
and careless conduct at a birth, whose victim is a newborn or a mother: no table says which (1 victim in Denmark in 2008 to 2019).

All of this may be reused, also commercially, if Statistics Denmark is named, as under CC BY 4.0 (https://www.dst.dk/en/presse/kildeangivelse, read 28 December 2026).
The numbers are changed here: added up, and Statistics Denmark is not responsible for the result.
Rules on time served are from the criminal code, sections 38 and 86 (consolidated act 1851 of 2021, https://www.retsinformation.dk/eli/lta/2021/1851); legal texts carry no copyright.
Run: python3 sandbox/fetch_victims_prison.py"""
import datetime, json, os, re
from fetch_calibration import data, info
from fetch_homes import STATBANK, page, put
from fetch_more import value_set

HERE = os.path.dirname(os.path.abspath(__file__))
KEPT = ["2008", "2013", "2018", "2023", "2025"]            # who the victims of these years were: for the tests
PERIOD = 6                                                 # years
CRIME = "kriminalstatistik/"
TIMES = "https://www.dst.dk/da/Statistik/dokumentation/Times/"
PAGES = {   # variable: words that must stand on its page
    "OFR_GER9": ["Koden er hierarkisk opbygget", "Nicifret gerningskode for offer-hændelsen", "1131 Seksualforbrydelse mod barn under 12 år", "1141 Seksualforbrydelse mod barn 13-14 år"],
    "OFR_KOMKOD": ["kommunekode fra folkeregisteraddressen"],
    "IND_FGSLKOD": ["undtagen den yngste, sættes IND_FGSLKOD = 0", "Varetægtsfængslet", "Anholdt under sag", "Afsoner"],
    "IND_LOESLDTO": ["Løsladelsesdatoen anføres kun i den sidste hændelse i et forløb", "angiver, at forløbet ikke er afsluttet"],
    "IND_FGSLDTO": ["Typisk ligger IND_FGSLDTO i januar måned året efter IND_TAAR", "inden udtrækket er foretaget"],
    "IND_GER7": ["Fra og med tællingsår 2020 opdateres IND_GER7 kun med de fire første cifre+000"],
    "IND_LOESLKOD": ["Løsladt af politiet inden 24 timer uden grundlovsforhør", "Løsladt efter varetægtsfængsling", "Direkte til afsoning"],
    "IND_FGSLSTED": ["Koderne A001-A041 erstatter XXA1-koderne", "F000-F020 erstatter de tidligere 90XX-koder", "I august 2009"],
    "IND_KOEN": ["Mand", "Kvinde"], "IND_AFGTYPKO": ["Ubetinget dom alene"],
}
DEADLY = r"^(manddrab|barnedrab|drab)|døden til følge|selvmord|fødsel"          # and an offence at a birth
PLACES = {   # what stands in the register for a place: STYLISED, by the region of the person; jails for arrests and custody, prisons for sentences. All codes are on Statistics Denmark's list
    "jails": {"old": {"81": "52A1 53A1 54A1", "82": "38A1 40A1 44A1 45A1 47A1", "83": "24A1 25A1 26A1 28A1 29A1 31A1 36A1", "84": "9001", "85": "13A1 14A1 15A1 16A1 17A1 18A1 20A1 21A1"},
              "new": {"81": "A033 A034 A035 A036 A037", "82": "A026 A027 A028 A029 A030 A031 A032", "83": "A015 A016 A018 A019 A020 A022 A023 A024 A025", "84": "A001 A002 A003 F001", "85": "A004 A005 A006 A007 A008 A009 A010 A011 A012 A013"}},
    "prisons": {"old": "9002 9004 9005 9006 9008 9009 9010 9011 9013 9017 9025 9027", "new": "F006 F007 F008 F009 F010 F011 F012 F013 F014 F016 F017 F018"},
    "new_from": "2009-08-25"}                              # the day on which the old codes that ended in the clean-up of August 2009 stop, by the list


def ages(text, code):
    """The ages of the victim that the text of an offence names. Group 1141 is that of children of 13 and 14 by the page; 1140 and 1160 stand beside groups for children under 12, so a child there is 12 to 14."""
    t = text.lower()
    if "under 15" in t and code[:4] in ("1140", "1141", "1160"):
        return [13 if code[:4] == "1141" else 12, 14]
    return [0, 11] if "under 12" in t else [12, 14] if "13-14" in t else [0, 14] if "under 15" in t or "børn under" in t else [0, 17] if "under 18" in t or "u. 18" in t else [0, 125]


def victims(today):
    ids = [v["id"] for v in next(x for x in info("STRAF5")["variables"] if x["id"] == "OVERTRÆD")["values"]]
    i = info("STRAF5")
    years = [v["id"] for v in next(x for x in i["variables"] if x.get("time"))["values"] if v["id"] >= "2008"]
    iso = lambda d: "-".join(reversed(d.split("-")))                  # 31-12-2013 -> 2013-12-31
    listed = value_set(CRIME + "ofr-ger9")
    text9, valid = {c: t for _, _, c, t in listed}, {c: [iso(a), iso(b)] for a, b, c, _ in listed}
    more = json.load(open(os.path.join(HERE, "more_codes.json"), encoding="utf-8"))["variables"]["AFG_GER7"]["codes"]
    plain = lambda s: re.sub(r"[^a-zæøå0-9]", "", s.lower())
    codes = [c for c in ids if len(c) == 9 and c.isdigit() and not re.search(DEADLY, text9[c].lower())]
    number, one, who = {}, {}, {}
    for k in range(0, len(codes), 40):
        for r in data("STRAF5", **{"OVERTRÆD": codes[k:k + 40], "ALDER": ["*"], "KOEN": ["1", "2"], "Tid": years}):
            c, y, g = r["OVERTRÆD"], r["TID"], r["ALDER"]
            if g in ("TOT", "999") or not r["n"]:         # who is not known has no row here
                continue
            put(number, r["n"], y, c[:4])
            put(one, r["n"], c, y)
            if y not in KEPT:
                p = str((int(y) - int(years[0])) // PERIOD)
                put(who, r["n"], c[:4], p, r["KOEN"] + ":" + g)
    seven = {}
    for _, _, c, t in more:
        if len(c) == 7:
            hit = [n for n in one if n[:4] == c[:4] and plain(text9[n]) == plain(t)]
            if hit:
                seven[c] = sorted(hit)
    return {"retrieved": today, "updated": i["updated"], "table": STATBANK + "STRAF5", "codes_from": TIMES + CRIME + "ofr-ger9", "terms": "CC BY 4.0, Statistics Denmark, https://www.dst.dk/en/presse/kildeangivelse",
            "first": int(years[0]), "period": PERIOD, "kept_for_tests": KEPT, "years_used": [int(y) for y in years if y not in KEPT],
            "number": number, "who": who, "seven_to_nine": seven, "codes": {c: {"text": text9[c], "ages": ages(text9[c], c), "valid": valid[c], "by_year": v} for c, v in sorted(one.items())}}


def arrests(today):
    i = info("STRAF70")
    v = {x["id"]: [z["id"] for z in x["values"]] for x in i["variables"]}
    offences = [c for c in v["OVERTRÆD"] if c != "TOT" and len(c) > 2 or c in ("2AVA", "3AVA")]
    end = {}
    for r in data("STRAF70", **{"KØN": ["TOT"], "OVERTRÆD": offences, "AFSLUT": ["B10", "B11"], "ALDER": ["TOT"], "Tid": ["*"]}):
        if r["n"]:
            put(end, r["n"], r["TID"], r["OVERTRÆD"], {"B10": "released", "B11": "custody"}[r["AFSLUT"]])
    known = {c for _, _, c, _ in value_set(CRIME + "ind-fgslsted")}
    used = [c for w in ("old", "new") for s in PLACES["jails"][w].values() for c in s.split()] + [c for w in ("old", "new") for c in PLACES["prisons"][w].split()]
    assert not set(used) - known, f"places that are not on the list: {set(used) - known}"
    return {"retrieved": today, "updated": i["updated"], "table": STATBANK + "STRAF70", "codes_from": TIMES + CRIME + "ind-fgslsted", "terms": "CC BY 4.0, Statistics Denmark, https://www.dst.dk/en/presse/kildeangivelse", "arrests": end,
            "jails": {w: {r: s.split() for r, s in d.items()} for w, d in PLACES["jails"].items()}, "prisons": {w: s.split() for w, s in PLACES["prisons"].items()}, "new_places_from": PLACES["new_from"]}


def main():
    for v, words in PAGES.items():
        text = page(TIMES + CRIME + v.lower().replace("_", "-"))
        for w in words:
            assert w in text, f"the page of {v} no longer says: {w}"
    today = datetime.date.today().isoformat()
    for name, d in (("victims", victims(today)), ("imprisonment", arrests(today))):
        with open(os.path.join(HERE, name + ".json"), "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, separators=(",", ":"))
        print(name, {k: (len(v) if isinstance(v, (dict, list)) else v) for k, v in d.items()})


if __name__ == "__main__":
    main()
