"""Download what the health insurance register (SSSY; sssy_register.py) is built on, into sssy.json.

Statistics Denmark, StatBank (https://www.statistikbanken.dk/ and the name of the table), 2008 to 2025:
- SYGP2, SYGK2, SYGU2: people, contacts and public expenses by kind of contact, sex and single year of age. SYGPS2, SYGKS2, SYGUS2: the same by speciality.
- SYGP1 by region, sex and age, and SYGP2, SYGK2, SYGPS2, SYGKS2 by region: out-of-hours doctors, X-ray and the laboratory in Copenhagen, which are not the same in all regions.
- SYGSIK: people by insurance group and municipality. FOLK1A: people on 1 January; FOD: live births.
Statistics Denmark, other pages: the service codes with their names (CODES, a workbook; its last list is for 2007) and four tables by year, 2008 to 2019
(TABLES): rows by group of specialities, of which only the line of general practice is stored; rows by time code; rows with a negative number; rows with a child mark.
The documentation of the statistic (DOCS) names some codes that came later. These are typed in below as LATER.
Danish Health Data Authority: dental services to adults, with the number, group and name of each service (DENTAL); practices of general practitioners by municipality (PRACTICES).

What check_sssy.py tests with (the totals 120, 130 and 220 of SYGP2, the Authority's patients by age, rows of other groups than general practice) is NOT stored.
Two constants in sssy_register.py were set by hand on three totals of 2010 (SYGP2, lines 120, 130 and 220); it says so there.

Executive orders at retsinformation.dk, and the documentation of the statistic: when a service began or ended (IN_USE).

Fees of single services are not here. The fee schedules of the Danish Regions (okportal.dk) have them, and the years of every code, but state no terms of reuse, so nothing here rests on them. Until 28 December 2026 the years of the codes did. Now only
those that another source gives are left; the others are gone: codes of psychiatrists (24, 26), of phone calls out of hours (800501) and of the psychologist's reason 11 (630311) are drawn in all later years, although they may have been replaced.

TERMS, read 26 December 2026. Statistics Denmark: free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse). Danish Health Data
Authority: reuse with the source named (https://www.esundhed.dk/Anvendelsesvilkaar; it names the authority's websites and publications, not the newer site by name).
Executive orders are not subject to copyright (Copyright Act, section 9: https://www.retsinformation.dk/eli/lta/2023/1093; read 28 December 2026).
The numbers are changed here: added up and turned into shares, and none of the sources is responsible for the result. A figure that Statistics Denmark keeps secret is not read as 0: see by_age().

Run: python3 sandbox/fetch_sssy.py      (needs openpyxl)"""
import csv, datetime, hashlib, html, io, json, os, re, time, urllib.request
from collections import defaultdict
import openpyxl
from fetch_calibration import CTX
from secret_figures import between, fill

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("DATAMARK_FETCH_CACHE")          # a folder to keep the downloads in, while working on this script
YEARS = range(2008, 2026)
DST_TERMS, SDS_TERMS = "https://www.dst.dk/en/presse/kildeangivelse", "https://www.esundhed.dk/Anvendelsesvilkaar"
HQ = "https://www.dst.dk/da/TilSalg/data-til-forskning/generelt-om-data/dokumentation-af-data/hoejkvalitetsvariable/sygesikring---ydelser/"
FILE = "https://www.dst.dk/Site/Dst/SingleFiles/hojkvalbilagVar.aspx?filename="
CODES = FILE + "1dfcfa0d-68dc-4d94-bba8-108b41470d38Speciale_koder_med_tekst_samt_vejledning"
TABLES = {"SPECIALE": FILE + "be05a865-b833-43cb-9221-38ca13a6121aTabel_2005-2019", "YDLTID": FILE + "90614e62-23cf-4b24-8bfc-7f61fb36ef42Tabel_2005-2019",
          "YDLANT": FILE + "d246d090-bbfb-4dcb-b20a-ff54d65a8555Tabel_2005-2019", "BARNMAK": FILE + "cb43357d-ccaf-4f05-b3ae-08767e31aab2Tabel_2005-2019"}
DOCS = "https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/laegebesoeg/"
SDS = "https://cdn1.gopublic.dk/sundhedsdatastyrelsen/Media/"
DENTAL = SDS + "639131301265679236/voksentandpleje_tandplejeydelser-2009-2025-udgivet-30-april-2026.XLSX"
DENTAL_PAGE = "https://sundhedsdatabank.dk/behandling-og-pleje/tandpleje-menu/voksentandplejen"
PRACTICES = SDS + "639239326843743457/1-noegletal-for-almen-praksis-2014-2026-udgivet-2-september-2026.XLSX"
PRACTICES_PAGE = "https://sundhedsdatabank.dk/sundhedsvaesenets-rammer/laeger-og-tilmeldte-patienter-i-almen-praksis-menu/laeger-og-tilmeldte-patienter-i-almen-praksis"
REGIONS = ["081", "082", "083", "084", "085"]
KINDS = ["140", "150", "151", "152", "160", "170", "180", "210", "260"]              # lines of SYGP2 and SYGK2; 260 is the dentist and the dental hygienist
SPECIALITIES = "1 4 5 6 7 8 9 18 19 20 21 22 23 24 25 26 28 44 45 48 49 51 53 54 55 57 58 59 60 62 63 64 65".split()          # lines of SYGPS2 and SYGKS2
OUT_OF_HOURS = ["150", "152", "170"]
# Codes that the documentation of the statistic names (DOCS, page "sammenlignelighed"): code -> (what it says, page)
LATER = {"800120": "Aftalt specifik forebyggende indsats (from 2011)", "630211": "Psykolog, henvisningsaarsag 10 og 11 (from 2011)", "630311": "Psykolog, henvisningsaarsag 10 og 11 (from 2011)"}
# Years in which a code is drawn, first and last, where a source with terms of reuse says that it began or ended: code -> (first, last, address). For all other codes nobody was found to say so, and they are drawn in all years: the lists above say that
# a code exists and what it is, but the last of them is for 2007 (dental: 2014 to 2025), so **some of them may have been replaced since**. A code has whole years; a service that changes in the course of a year goes with the longer part.
LAW = "https://www.retsinformation.dk/eli/lta/"
THEN = DOCS + "sammenlignelighed"
IN_USE = {
    "800106": (2008, 2010, THEN), "800120": (2011, 2025, THEN),                             # "0106 was abolished", "the new code 0120" (2011)
    "630211": (2011, 2025, THEN), "630311": (2011, 2025, THEN),                             # reasons 10 and 11 got codes of their own in 2011
    "531010": (2008, 2016, THEN), "641021": (2008, 2016, THEN),                             # chiropractors: a new agreement on 1 April 2017 "meant a change of services"
    # the diabetes course: no text gives its end. The contacts of line 210 (prevention) of people of 65 and over fall from 74,063 in 2014 to 32,563 in 2015 and stay there; the register draws the course from the difference
    "800107": (2008, 2014, "https://www.statistikbanken.dk/SYGK2"),
    # foot therapists: annex 1 of executive order 1101 of 2007 has these numbers; order 491 of 2011 repealed it on 1 June 2011 and names no numbers
    **{c: (2008, 2010, LAW + "2011/491") for c in ("542111", "552140", "592111", "602111")},
    # dentists and dental hygienists: "control of a diagnostic finding" lost its subsidy on 15 July 2013 (orders 935 and 936); "regular diagnostic examination" is in orders 1140 and 1201 of 2010 and not in those of 2 April 2015 (331 and 332),
    # which have the status examination, the focused examination and, for dentists, the biopsy for the first time. Annex 1 of order 581 of 2018 gives these the numbers 1114, 1115, 1116 and 1802
    **{"50" + c: (2008, 2013, LAW + "2013/935") for c in ("1170", "1171")}, **{"49" + c: (2008, 2013, LAW + "2013/936") for c in ("1170", "1171")},
    **{"50" + c: (2008, 2014, LAW + "2015/331") for c in ("1140", "1141")}, **{"49" + c: (2008, 2014, LAW + "2015/332") for c in ("1140", "1141")},
    **{"50" + c: (2015, 2025, LAW + "2015/331") for c in ("1114", "1115", "1116", "1802")}}
WANTED = """800101 800105 800106 800107 800120 800201 800411 800471 800501 802101 802102 802149 806101 807101 807108 807113 807120 807136 807156 808110 808120 808130 808140 808211 808212 808213 808214 808215 808216 808217
810101 810471 810501 820101 820471 820501 830101 830471 830501 850471 890101 890471 890501
010110 010130 040110 040130 060110 060130 070110 070130 080110 080130 090110 090130 180110 180130 190110 190130 200110 200130 210101 210102 230110 230130 240110 240130 250110 250130 260110 260130 280110 280130
510110 510111 531010 542111 552140 570311 592111 602111 620111 630110 630111 630211 630311 641021 650311 491140 491141 491170 491171 491301 491425 492920""".split()
DENTAL_WANTED = "1114 1115 1116 1140 1141 1170 1171 2920 1301 1300 1425 1501 1505 1507 1601 1701 1801 1802".split()


def get(url, name, body=None):
    path = CACHE and os.path.join(CACHE, name)
    if path and os.path.exists(path):
        return open(path, "rb").read()
    for attempt in range(4):
        try:
            q = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            raw = urllib.request.urlopen(q, timeout=600, context=CTX).read()
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    if path:
        open(path, "wb").write(raw)
    return raw


def table(name, **want):
    """Rows of a StatBank table as dictionaries of codes; the variables that are not named come as totals or are left out, as the table allows."""
    q = {"table": name, "format": "BULK", "lang": "en", "valuePresentation": "Code", "variables": [{"code": k, "values": v} for k, v in want.items()]}
    tag = f"{name}_{hashlib.md5(json.dumps(q).encode()).hexdigest()[:10]}.csv"
    rows = list(csv.DictReader(io.StringIO(get("https://api.statbank.dk/v1/data", tag, q).decode("utf-8-sig")), delimiter=";"))
    for r in rows:
        r["n"] = None if r["INDHOLD"] == ".." else 0 if r["INDHOLD"] == "." else float(r["INDHOLD"])          # None: secret
    return rows


age = lambda t: min(99, int(re.match(r"\d+", t).group(0)))
SEX = {"M": 0, "K": 1}
T = [str(y) for y in YEARS]


def by_age(name, lines, people, money=False):
    """line -> year -> [men, women], each a list for the ages 0 to 99 (99: and over). Secret ages share what the published ones leave of the total of the sex, by the rates of the ages beside them.
    One line has a secret total too (speciality 48, contacts from 2021): it is left out, and the register, which gives a laboratory no contacts, does not read it."""
    cells, whole = {}, {}
    for r in table(name, OMRÅDE=["000"], YDELSESART=lines, ALERAMS=["*"], KØN=["M", "K"], Tid=T):
        k = r["YDELSESART"], r["TID"], SEX[r["KØN"]]
        if r["ALERAMS"] == "IALT":
            whole[k] = r["n"]
        else:
            row, a = cells.setdefault(k, [0] * 100), age(r["ALERAMS"])
            row[a] = None if r["n"] is None or row[a] is None else row[a] + (r["n"] if money else int(r["n"]))
    out = {}
    for (k, y, s), row in cells.items():
        if None in row and whole[k, y, s] is None:
            row = [x or 0 for x in row]
            assert not any(row) and (name, k) == ("SYGKS2", "48"), f"{name} {k} {y}: the total is secret"
        out.setdefault(k, {}).setdefault(y, [None, None])[s] = fill(row, whole.get((k, y, s)), between(row, people[y][s]))
    return {k: {y: v for y, v in sorted(t.items()) if any(map(any, v))} for k, t in out.items()}


def total(name, lines, areas=("000",)):
    """line -> year -> area -> total of all ages and both sexes."""
    out = defaultdict(lambda: defaultdict(dict))
    for r in table(name, OMRÅDE=list(areas), YDELSESART=lines, ALERAMS=["IALT"], KØN=["TOT"], Tid=T):
        out[r["YDELSESART"]][r["TID"]][r["OMRÅDE"]] = round(r["n"])
    return out


def hq_table(name):
    """A table of Statistics Denmark's documentation of high-quality variables: label of the row -> {year: number}."""
    clean = lambda c: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip(" .")
    out, years = {}, None
    for r in re.findall(r"(?s)<tr.*?</tr>", get(TABLES[name], name + ".html").decode("latin1")):
        c = [clean(x) for x in re.findall(r"(?s)<t[dh].*?</t[dh]>", r)]
        if c[-15:] == [str(y) for y in range(2019, 2004, -1)]:
            years = c[-15:]
        elif years and len(c) == 16 and c[0]:
            out[c[0]] = {y: int(x.replace(".", "") or 0) for y, x in zip(years, c[1:])}
    assert out, name
    return out


def main():
    today = datetime.date.today().isoformat()
    out = {"retrieved": today, "years": [YEARS[0], YEARS[-1]], "regions": [r[1:] for r in REGIONS]}
    # people of Denmark by the age they reach in the year: those of 1 January, one year older, and the births of the year
    people = {y: [[0] * 100, [0] * 100] for y in T}
    for r in table("FOLK1A", OMRÅDE=["000"], KØN=["1", "2"], ALDER=["*"], CIVILSTAND=["TOT"], Tid=[y + "K1" for y in T]):
        if r["ALDER"] != "IALT":
            people[r["TID"][:4]][int(r["KØN"]) - 1][min(99, age(r["ALDER"]) + 1)] += int(r["n"])
    for r in table("FOD", MODERSALDER=["*"], BARNKON=["D", "P"], Tid=T):
        if r["MODERSALDER"] not in ("TOT", "IALT"):
            people[r["TID"]]["DP".index(r["BARNKON"])][0] += int(r["n"])
    out["population"] = people
    region = {y: {r[1:]: [[0] * 19, [0] * 19] for r in REGIONS} for y in T}                       # by band of five years of the age reached, 90 and over last; those born in the year are taken to be as many as the age 0 of 1 January
    for r in table("FOLK1A", OMRÅDE=REGIONS, KØN=["1", "2"], ALDER=["*"], CIVILSTAND=["TOT"], Tid=[y + "K1" for y in T]):
        if r["ALDER"] != "IALT":
            t, a = region[r["TID"][:4]][r["OMRÅDE"][1:]][int(r["KØN"]) - 1], age(r["ALDER"])
            t[min(18, (a + 1) // 5)] += int(r["n"])
            if a == 0:
                t[0] += int(r["n"])
    out["population_region"] = region
    out["people"] = {**by_age("SYGP2", KINDS, people), **{"S" + k: v for k, v in by_age("SYGPS2", SPECIALITIES, people).items()}}
    out["contacts"] = {**by_age("SYGK2", KINDS, people), **{"S" + k: v for k, v in by_age("SYGKS2", SPECIALITIES, people).items()}}
    out["contacts"] = {k: v for k, v in out["contacts"].items() if v}
    u1, u2 = total("SYGU2", [k for k in KINDS if k != "210"] + ["190"]), total("SYGUS2", SPECIALITIES)
    out["expenses"] = {k: {y: v["000"] for y, v in sorted(t.items()) if v["000"]} for k, t in [*u1.items(), *(("S" + k, t) for k, t in u2.items())]}         # thousand kroner
    out["expenses_190"] = {y: [[round(x) for x in s] for s in v] for y, v in by_age("SYGU2", ["190"], people, money=True)["190"].items()}          # by age: services that are no contact, and prevention (210), which has no line of its own here
    # regions
    ooh = {k: {y: {r[1:]: [[0] * 19, [0] * 19] for r in REGIONS} for y in T} for k in OUT_OF_HOURS}
    kp, kk, sp, sk = total("SYGP2", OUT_OF_HOURS, REGIONS), total("SYGK2", OUT_OF_HOURS, REGIONS), total("SYGPS2", ["5", "44"], REGIONS), total("SYGKS2", ["81", "82", "83", "85", "89"], REGIONS)
    whole = {}
    for r in table("SYGP1", OMRÅDE=REGIONS, YDELSESART=OUT_OF_HOURS, ALERAMS=["*"], KØN=["M", "K"], Tid=T):
        k, y, x, s = r["YDELSESART"], r["TID"], r["OMRÅDE"][1:], SEX[r["KØN"]]
        if r["ALERAMS"] == "IALT":
            whole[k, y, x, s] = r["n"]
        else:
            row, b = ooh[k][y][x][s], 18 if r["ALERAMS"].startswith("90") else int(r["ALERAMS"].split("-")[0]) // 5
            row[b] = None if r["n"] is None or row[b] is None else row[b] + int(r["n"])
    for (k, y, x, s), n in whole.items():
        if n is None:                    # the sex's total is secret in a region: both sexes together (SYGP2) less the other sex, or, if both are secret, by the sexes in all of Denmark
            other, here = whole[k, y, x, 1 - s], [sum(v) for v in out["people"][k][y]]
            n = kp[k][y]["0" + x] - other if other is not None else round(kp[k][y]["0" + x] * here[s] / sum(here))
        ooh[k][y][x][s] = fill(ooh[k][y][x][s], n, between(ooh[k][y][x][s], region[y][x][s]))          # secret ages: as in by_age()
    short = lambda t: {k: {y: {r[1:]: n for r, n in v.items() if n} for y, v in sorted(d.items()) if any(v.values())} for k, d in sorted(t.items())}
    out["region"] = {"people_by_age": ooh, "people": short({**kp, **{"S" + k: v for k, v in sp.items()}}), "contacts": short(kk), "contacts_by_speciality": short(sk)}
    out["insurance_group_2"] = {}
    group = defaultdict(lambda: defaultdict(dict))
    for r in table("SYGSIK", OMRÅDE=["*"], SYGSIK=["*"], Tid=T):
        if len(r["OMRÅDE"]) == 3 and r["OMRÅDE"][0] != "0":
            group[r["TID"]][r["OMRÅDE"]][r["SYGSIK"]] = r["n"]
    out["insurance_group_2"] = {y: {k: round(v.get("2", 0) / (v["1"] + v.get("2", 0)), 6) for k, v in sorted(t.items()) if v.get("1")} for y, t in sorted(group.items())}
    # Statistics Denmark's tables by year
    gp = next(v for k, v in hq_table("SPECIALE").items() if k.startswith("130"))
    hours, number, child = hq_table("YDLTID"), hq_table("YDLANT"), hq_table("BARNMAK")
    pick = lambda t, start: next(v for k, v in t.items() if k.startswith(start))
    cut = lambda d: {y: d[y] for y in sorted(d) if int(y) >= YEARS[0]}
    out["rows"] = {"general_practice": cut(gp), "all": cut(pick(child, "Total")), "time_8": cut(pick(hours, "8 :")), "time_9": cut(pick(hours, "9 :")), "negative": cut(pick(number, "1. neg")), "child_mark": cut(pick(child, "1 :"))}
    # codes
    names = {}
    for r in openpyxl.load_workbook(io.BytesIO(get(CODES, "codes.xlsx")), read_only=True, data_only=True)["værdisæt"].iter_rows(min_row=2, values_only=True):
        if r[0] is not None and str(r[5])[:4] == "2007":
            names[str(r[0]).strip().zfill(6)] = re.sub(r"\s+", " ", str(r[1])).strip()
    book = openpyxl.load_workbook(io.BytesIO(get(DENTAL, "dental.xlsx")), data_only=True)
    dental = {}
    for r in book["Koder"].iter_rows(values_only=True):
        r = [x for x in r if x is not None]
        if len(r) == 3 and re.fullmatch(r"\d{4}", str(r[0])):
            dental[str(r[0])] = (r[1], r[2])
    years = lambda c: list(IN_USE.get(c, (YEARS[0], YEARS[-1], "")))          # first, last, who says so
    out["codes"] = {}
    for c in WANTED:
        assert c in names or c in LATER, f"{c} is in none of the lists"
        out["codes"][c] = [names.get(c) or LATER[c], "list of 2007" if c in names else "documentation", *years(c)]
    for c in DENTAL_WANTED:
        out["codes"]["50" + c] = [dental[c][1], "dental list: " + dental[c][0], *years("50" + c)]
    # dental services
    out["dental"] = {"people": {}, "services": {}, "groups": {}}
    for r in book["Tabel 1"].iter_rows(values_only=True):
        r = [x for x in r if x is not None]
        if len(r) == 5 and re.fullmatch(r"20\d\d", str(r[0])):
            out["dental"]["people"][str(r[0])], out["dental"]["services"][str(r[0])] = int(r[1]), int(r[2])
    for r in book["Tabel 4"].iter_rows(values_only=True):
        r = [x for x in r if x is not None]
        if len(r) == 6 and re.fullmatch(r"20\d\d", str(r[0])):
            out["dental"]["groups"].setdefault(r[1], {})[str(r[0])] = [int(r[2]), int(r[3])]
    for y, n in out["dental"]["services"].items():
        assert abs(sum(g[y][1] for g in out["dental"]["groups"].values() if y in g) / n - 1) < 0.002, y
    out["dental"]["people_before"] = {y: sum(t[y]["000"] for t in total("SYGPS2", ["49", "50"]).values()) for y in T if y < "2014"}
    # practices of general practitioners on 1 July 2014, by municipality
    kom = {re.sub(r"\W", "", v[0].lower()): k for k, v in json.load(open(os.path.join(HERE, "calibration.json")))["kom"].items()}
    kom["københavn"] = kom["copenhagen"]
    out["practices"] = {}
    for r in openpyxl.load_workbook(io.BytesIO(get(PRACTICES, "practices.xlsx")), data_only=True)["Tabel 3"].iter_rows(values_only=True):
        r = [x for x in r if x is not None]
        if len(r) >= 6 and str(r[2]) == "2014":
            name = re.sub(r"\W", "", str(r[0]).lower())
            assert name in kom, r
            out["practices"][kom[name]] = int(r[5])
    sources = [(f"StatBank {t}", "https://www.statistikbanken.dk/" + t, DST_TERMS) for t in "SYGP1 SYGP2 SYGK2 SYGU2 SYGPS2 SYGKS2 SYGUS2 SYGSIK FOLK1A FOD".split()]
    sources += [("Statistics Denmark, codes of SPECIALE, list for 2007", HQ + "speciale", DST_TERMS), *((f"Statistics Denmark, services by {v}, 2005 to 2019", HQ + v.lower(), DST_TERMS) for v in TABLES),
                ("Statistics Denmark, documentation of the statistic", DOCS, DST_TERMS), ("Danish Health Data Authority, dental services to adults", DENTAL_PAGE, SDS_TERMS), ("Danish Health Data Authority, general practice", PRACTICES_PAGE, SDS_TERMS)]
    sources += [("Executive orders, " + a.removeprefix(LAW), a, "https://www.retsinformation.dk/eli/lta/2023/1093") for a in sorted({v[2] for v in IN_USE.values() if v[2].startswith(LAW)} | {LAW + "2007/1101", LAW + "2018/581"})]
    out["sources"] = [{"name": n, "address": a, "terms": t, "retrieved": today} for n, a, t in sources]
    path = os.path.join(HERE, "sssy.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(path, f"{os.path.getsize(path):,} bytes;", len(out["codes"]), "codes;", len(out["practices"]), "municipalities;", {k: len(v) for k, v in out["contacts"].items()})


if __name__ == "__main__":
    main()
