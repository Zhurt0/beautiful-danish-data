"""Download what the registers added in version 0.7 are calibrated to (more_registers.py).

Published StatBank tables (api.statbank.dk; aggregate tables anyone can open, no microdata) go to calibration_more.json.
Code lists go to more_codes.json: each is the value set on the variable's documentation page at Statistics Denmark
(TIMES), read as it stands, with the address of the page.
Run: python3 sandbox/fetch_more.py"""
import datetime, html, json, os, re, urllib.request
from fetch_calibration import CTX, data, info

HERE = os.path.dirname(os.path.abspath(__file__))
Y0, Y1 = 2008, 2025
YEARS = [str(y) for y in range(Y0, Y1 + 1)]
TIMES = "https://www.dst.dk/da/Statistik/dokumentation/Times/"
PAGES = {   # variable -> its documentation page
    "AFG_GER7": "kriminalstatistik/afg-ger7", "AFG_AFGTYP3": "kriminalstatistik/afg-afgtyp3", "AFG_AFGTYPKO": "kriminalstatistik/afg-afgtypko",
    "AFG_UBSTRFKO": "kriminalstatistik/afg-ubstrfko", "AFG_BSTRFKOD": "kriminalstatistik/afg-bstrfkod", "AFG_STATUS": "kriminalstatistik/afg-status",
    "JUR_VIRK_FORM": "generel-firmastatistik/jur-virk-form",
    "PRIMAER_STATUS_KODE": "Moduldata-for-Arbejdsmarked/PRIMAER-STATUS-KODE",
}


def value_set(page):
    """Rows of the value set on a TIMES page: [valid from, valid to, code, text]."""
    t = urllib.request.urlopen(urllib.request.Request(TIMES + page, headers={"User-Agent": "Mozilla/5.0"}), timeout=90, context=CTX).read().decode("utf-8", "replace")
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        if c == ["Gyldig fra", "Gyldig til", "Kode", "Tekst"]:
            head = True
        elif len(c) == 4 and c[2] and c[2] != "Kode":
            out.append(c)
    assert out and "Gyldig fra" in t, f"{page}: no value set found on the page"
    return out


def reports(note):
    """STRAF20: reported offences and reported offences with a charge, by kind of offence (the four-digit groups) and year."""
    i = note("STRAF20", "reported offences, and those with a charge, by kind of offence")
    off = [v["id"] for v in next(x for x in i["variables"] if x["id"] == "OVERTRÆD")["values"] if len(v["id"]) == 4]
    out = {}
    for r in data("STRAF20", **{"OVERTRÆD": off, "ANMSIGT": ["ANM", "SIG"], "Tid": YEARS}):
        if r["n"]:
            out.setdefault(r["TID"], {}).setdefault(r["OVERTRÆD"], {})[r["ANMSIGT"]] = int(r["n"])
    return out


def main():
    today = datetime.date.today().isoformat()
    K = {"retrieved": today, "source": TIMES, "variables": {}}
    for v, page in PAGES.items():
        rows = value_set(page)
        K["variables"][v] = {"url": TIMES + page, "codes": rows}
        print(v, len(rows))
    # the classification behind SOC_STATUS_KODE: its page offers the codes as a file (as fetch_classifications.py does for DB07)
    import csv, io
    src = "https://www.dst.dk/klassifikationsbilag/ef1a498b-e0cc-4902-8d4b-80d2f3b024a8csv_da"   # linked from .../nomenklaturer/socio-arb
    raw = urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"}), timeout=90, context=CTX).read().decode("utf-8-sig")
    K["variables"]["SOC_STATUS_KODE"] = {"url": "https://www.dst.dk/da/Statistik/dokumentation/nomenklaturer/socio-arb",
                                         "codes": [["", "", r["KODE"], r["TITEL"]] for r in csv.DictReader(io.StringIO(raw), delimiter=";") if r["NIVEAU"] == "3"]}
    print("SOC_STATUS_KODE", len(K["variables"]["SOC_STATUS_KODE"]["codes"]))
    json.dump(K, open(os.path.join(HERE, "more_codes.json"), "w"), ensure_ascii=False, separators=(",", ":"))

    C = {"retrieved": today, "tables": {}}

    def note(t, use):
        i = info(t)
        C["tables"][t] = {"title": i["text"], "unit": i.get("unit"), "updated": i.get("updated", "")[:10], "used_for": use}
        return i

    ids = lambda i, var: [v["id"] for v in next(x for x in i["variables"] if x["id"] == var)["values"]]
    years = lambda i: [y for y in ids(i, "Tid") if Y0 <= int(y[:4]) <= Y1]

    # firms: per industry (127 groups) and year, the number of firms, full-time employees and the accounts' totals
    i = note("GF2", "firms, full-time employees, turnover, wages, assets, equity, result and investment by industry (to 2020)")
    gf2 = {}
    for r in data("GF2", **{"BRANCHEDB07127": ["*"], "MÆNGDE4": ["*"], "Tid": years(i)}):
        gf2.setdefault(r["TID"], {}).setdefault(r["BRANCHEDB07127"], {})[r["MÆNGDE4"]] = r["n"]
    C["gf2"] = gf2
    i = note("GF3", "firms, full-time employees and turnover by industry section and size of firm")
    gf3 = {}
    for r in data("GF3", BRANCHEDB0738=["*"], ENHED=["AFI", "AFU", "OMS"], FIRMSTR=["*"], Tid=years(i)):
        gf3.setdefault(r["TID"], {}).setdefault(r["BRANCHEDB0738"], {}).setdefault(r["FIRMSTR"], {})[r["ENHED"]] = r["n"]
    C["gf3"] = gf3
    i = note("GF5", "firms and full-time employees by industry group and legal form")
    gf5 = {}
    for r in data("GF5", BRANCHEDB0710=["*"], VIRKF1=["*"], ENHED=["AFI", "AFU"], Tid=years(i)):
        gf5.setdefault(r["TID"], {}).setdefault(r["BRANCHEDB0710"], {}).setdefault(r["VIRKF1"], {})[r["ENHED"]] = r["n"]
    C["gf5"] = gf5

    # crime: decisions by kind of offence, age and sex, and by kind of offence and kind of decision; charges by kind of offence
    i = note("STRAF40", "decisions by kind of offence, age and sex, and by kind of offence and kind of decision")
    off = [c for c in ids(i, "OVERTRÆD") if len(c) == 4]
    dec = [c for c in ids(i, "AFGØRELSE") if c not in ("000", "1", "11", "12", "2", "3", "4", "5")]   # every kind of decision, without the subtotals
    ages = [c for c in ids(i, "ALDER") if c not in ("TOT", "UA")]
    C["straf_labels"] = {"offence": {v["id"]: v["text"] for v in next(x for x in i["variables"] if x["id"] == "OVERTRÆD")["values"]},
                         "decision": {v["id"]: v["text"] for v in next(x for x in i["variables"] if x["id"] == "AFGØRELSE")["values"]}}
    by_age, by_dec = {}, {}
    for r in data("STRAF40", **{"OVERTRÆD": off, "AFGØRELSE": "000", "ALDER": ages, "KØN": ["M", "K"], "Tid": YEARS}):
        if r["n"]:
            by_age.setdefault(r["TID"], {}).setdefault(r["KØN"], {}).setdefault(r["ALDER"], {})[r["OVERTRÆD"]] = int(r["n"])
    for r in data("STRAF40", **{"OVERTRÆD": off, "AFGØRELSE": dec, "ALDER": "TOT", "KØN": "TOT", "Tid": YEARS}):
        if r["n"]:
            by_dec.setdefault(r["TID"], {}).setdefault(r["OVERTRÆD"], {})[r["AFGØRELSE"]] = int(r["n"])
    C["decisions_age"], C["decisions_kind"] = by_age, by_dec
    C["reports"] = reports(note)

    # mortgage loans to households on owner-occupied homes, by fixed or variable rate and with or without instalments (from 2013)
    i = note("DNRUDDKS", "mortgage loans on owner-occupied homes: fixed or variable rate, with or without instalments (December, from 2013)")
    dec_months = [m for m in ids(i, "Tid") if m.endswith("M12") and int(m[:4]) <= Y1]
    mort = {}
    for r in data("DNRUDDKS", DATA="ULTIMONOM", INDSEK="1400", EJENKATNAT="E1", RENTE=["*"], RENTEFIX1=["*"], RENTEREF="ALLE", AFDRAG=["*"], Tid=dec_months):
        mort.setdefault(r["TID"][:4], {})[f'{r["RENTE"]}|{r["RENTEFIX1"]}|{r["AFDRAG"]}'] = r["n"]
    C["mortgage"] = mort
    C["mortgage_labels"] = {var: {v["id"]: v["text"] for v in next(x for x in i["variables"] if x["id"] == var)["values"]} for var in ("RENTE", "RENTEFIX1", "AFDRAG")}

    json.dump(C, open(os.path.join(HERE, "calibration_more.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("tables:", ", ".join(C["tables"]), "| size", os.path.getsize(os.path.join(HERE, "calibration_more.json")) // 1024, "KB")


if __name__ == "__main__":
    main()
