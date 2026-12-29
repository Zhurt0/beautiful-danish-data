"""Download what the patient register (LPR_ADM, LPR_DIAG, LPR_BES, SYIN, SYHB; patients_register.py) is built on, into patients.json.

Statistics Denmark, StatBank (https://www.statistikbanken.dk/ and the name of the table), the years 2008 to 2018; all are counts of the
public somatic hospitals:
- IND03, AMB03, SKAD03: how many different people are inpatients, outpatients and emergency patients, by sex and age.
- IND04: patients, admissions and bed days of each of 101 diagnosis groups, by sex and age. AMB04: outpatients and visits, SKAD04:
  emergency patients and visits, the same way. IND01: admissions, and how many of them are acute.
- SKAD05: emergency visits by the reason of the contact.
- FOLK1A: people on 1 January; FOD: live births by the age of the mother.
Statistics Denmark, other pages: the rows of SYAM, one per outpatient contact, from the list of research registers (ROWS); the
ICD-10 codes of the hospital statistics with their days of use, and the names of the 101 groups (TIMES); the key from code to group (KEY, a
PDF; it is typed in below as GROUPS, and compared with the PDF when pdftotext is there).
Eurostat, Denmark: hlth_co_disch1, discharges of inpatients by diagnosis, 2008 to 2016, of which two things are used, the total of a
year and the sum of each line over the years; hlth_co_proc2, caesarean sections (CM74_CAE).
Danish Health Data Authority: deaths by place in 2016 (PLACE), typed in below.

What check_patients.py tests with (IND05, AMB05, INDAMP01, INDP01, INDP03, INDP05, SKADP02, and IND03 by region) is NOT stored and not
fetched here. Three totals of 2010 were looked at when constants were set by hand (IND05, AMB05, INDAMP01); patients_register.py says which.

TERMS, read 26 December 2026. Statistics Denmark: free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse). Eurostat:
reuse with the source named (https://ec.europa.eu/eurostat/help/copyright-notice). Danish Health Data Authority: reuse with the source
named (https://www.esundhed.dk/Anvendelsesvilkaar; it names the authority's websites and publications, not the newer site of PLACE by name).
The numbers are changed here: added up and turned into shares, and none of the sources is responsible for the result.

Run: python3 sandbox/fetch_patients.py"""
import datetime, html, json, os, re, shutil, subprocess, tempfile, urllib.parse, urllib.request
from collections import Counter, defaultdict
from fetch_calibration import CTX, data, info
from secret_figures import fill
import fetch_dst_variables as LISTS

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = [str(y) for y in range(2008, 2019)]
STATBANK = "https://www.statistikbanken.dk/"
TIMES = "https://www.dst.dk/da/Statistik/dokumentation/Times/sygehusbenyttelse/"
KEY = "https://dst.dk/ext/velfaerd/Emne_Syghusb_diagrp--pdf"
ROWS = "https://www.dst.dk/extranet/ForskningVariabellister/Datasaetlister/SYAM%20-%20Sygehusbenyttelse%20ambulant.html"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
PLACE = "https://sundhedsdatabank.dk/behandling-og-pleje/livets-afslutning-menu/doedssted"
DIED = {"year": 2016, "in_hospital": 19990, "deaths": 52490}
DST_TERMS, EU_TERMS, SDS_TERMS = "https://www.dst.dk/en/presse/kildeangivelse", "https://ec.europa.eu/eurostat/help/copyright-notice", "https://www.esundhed.dk/Anvendelsesvilkaar"
AGES = ["0", "1-4"] + [f"{a}-{a + 4}" for a in range(5, 85, 5)] + ["85-"]
REASONS = {"100": "1", "200": "2", "300": "3", "400": "4", "500": "5", "999": "8"}      # SKAD05 -> C_KONTAARS; 999 joins the codes 6 to 9
band = lambda a: 0 if a == 0 else 1 if a < 5 else min(18, a // 5 + 1)

# The 101 groups of the hospital statistics in ICD-10 codes, typed from KEY
GROUPS = """001 A00-A64; B90
002 A65-A99; B00-B89; B91-B99; Z21
003 C16
004 C17-C18
005 C19-C21
006 C25
007 C15; C22-C24; C26
008 C33-C34
009 C50
010 C53-C55
011 C51-C52; C56-C58
012 C60-C63
013 C64-C68
014 C00-C14; C30-C32; C37-C49; C69-C80; C97; D00-D09.3; D09.7-D09.9
015 C81-C96
016 D25
017 D26-D27
018 D09.5-D09.6; D10-D24; D28-D48
019 E05
020 E00-E04; E06-E07
021 E10-E14
022 E15-E16; E20-E90
023 D50-D89
024 F00-F39
025 F40-F99
026 G40-G41; G47.00-G47.03; G47.10-G47.15
027 G00-G37; G43-G46; G47.0; G47.1; G47.2-G47.9; G48-G99
028 H00-H01; H10; H15-H16; H20; H30; H46
029 H02-H06; H11-H13; H17-H19; H21-H28; H31-H45; H47-H59
030 H65-H67; H70
031 H60-H62; H68-H69; H71-H75; H80-H95
032 I00-I09
033 I10-I15
034 I21-I24
035 I20; I25
036 I44-I50
037 I30-I43; I51-I52
038 I60-I69
039 I70
040 I83-I84
041 I26-I28; I71-I82; I85-I99
042 J00-J06; J09.0-J09.1
043 J10-J11; J09.9
044 J12-J18
045 J20-J22; J40-J46
046 J35
047 J30-J34; J36-J39
048 J47-J99
049 K00-K14
050 K25-K28
051 K20-K23; K29-K31
052 K35-K38
053 K40-K46
054 K56
055 K50-K52; K57-K59
056 K55; K60-K67; K90-K93
057 K80-K83
058 K70-K77; K85-K87
059 N10-N12; N30
060 N20-N23
061 N00-N08; N13-N19; N25-N29; N31-N39; N99.0-N99.1; N99.5-N99.9
062 N40
063 N41-N51
064 N60-N64; N70; N73; N83
065 N81
066 N91-N94; N950
067 N95; N95.1-N95.9
068 D070; N71-N72; N74-N80; N82; N84-N90; N97-N98; N99.2-N99.3
069 O10-O16; O23
070 O00-O02; O20-O22; O24-O49; O85-O97
071 O04-O05
072 N96; O03
073 O06-O08
074 O80
075 O60-O75; O81-O84; O98-O99
076 L00-L08
077 L10-L99
078 M05-M09; M10-M14; M45
079 M15-M19; M43; M47-M49
080 M00-M03
081 M42; M46; M80-M94
082 E282; M50-M54
083 M20-M41; M60-M79; M95-M99
084 Q00-Q99
085 P00-P96
086 R00-R99; N99.4
087 Z00-Z13
088 S02; S09.8B; S12; S22; S32
089 S42; S52; S62
090 S72.0-S72.2
091 S82.3; S82.5-S82.7
092 S72.3-S72.9; S82.0-S82.2; S82.4; S82.8-S82.9; S92
093 S03; S13; S23; S33; S43; S53; S63; S73; S83; S93
094 S06.0
095 S06.1-S06.9
096 S26-S27; S36-S37
097 S00-S01; S05; S07-S08; S10-S11; S15-S18; S20-S21; S25; S28; S30-S31; S34-S35; S38-S39; S40-S41; S45-S48; S50-S51; S54-S58; S60-S61; S65-S68; S70-S71; S74-S78; S80-S81; S84-S88; S90-S91; S94-S98
098 T36-T65; X60-X69; X85; X87-X90
099 S04; S09; S14; S19; S24; S29; S44; S49; S59; S64; S69; S79; S89; S99; T00-T35; T66-T98; X70-X84; X86; X91-X99; Y00-Y09
100 Z20-Z29; Z30-Z36.9; Z39-Z76.2; Z76.4-Z99; U99; UP0-UP1; VRA-VRK
101 Z38"""


def key():
    """GROUPS as a list of (first code, last code, group), codes without a dot; compared with the PDF, piece by piece."""
    typed = {l[:3]: [x.strip() for x in l[4:].split(";")] for l in GROUPS.splitlines()}
    out = []
    for g, parts in typed.items():
        for x in parts:
            if x[:2] in ("UP", "VR"):
                out.append((x[:3], x[-3:], g))
            else:
                lo, _, hi = x.replace(".", "").partition("-")
                out.append((lo, hi or lo, g))
    checked = "pdftotext is not on this computer, so the key was not compared with the PDF"
    if shutil.which("pdftotext"):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "key.pdf"), "wb").write(get(KEY))
            subprocess.run(["pdftotext", "-layout", os.path.join(d, "key.pdf"), os.path.join(d, "key.txt")], check=True)
            text = open(os.path.join(d, "key.txt"), encoding="utf-8").read().split("Diagnosegrupper\n")[1]
        pieces = lambda s: Counter(re.findall(r"[A-Z]\d{2,3}(?:\.\d[0-9A-Z]?)?(?:-[A-Z]\d{2,3}(?:\.\d\d?)?)?|UP0-UP1|VRA-VRK", s))
        a, b = pieces(text), pieces("; ".join(x for v in typed.values() for x in v))
        assert a == b, f"the key differs from the PDF: only there {a - b}, only here {b - a}"
        checked = "equal to the PDF, piece by piece"
    return out, checked


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=180, context=CTX).read()


def times(variable):
    """The values of a variable on its TIMES page: (first day, last day or empty, code, title)."""
    page, out = get(TIMES + variable).decode("utf-8"), []
    iso = lambda d: "-".join(d.split("-")[::-1]) if d else ""
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        c = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        if len(c) == 4 and c[2] and c[2] != "Kode":
            out.append((iso(c[0]), iso(c[1]), c[2], c[3]))
    return out


def elsewhere(title):
    """Does the Danish title say that the disease itself is classified elsewhere ("KA", "klassificeret andetsteds")? Such a code cannot
    stand alone as a main diagnosis (WHO, ICD-10 volume 2). Titles with "IKA", not classified elsewhere, are the ordinary case."""
    return bool(re.search(r"(?<!I)(?<!I )\bKA\b|klass?\w*\.? an(det)?ste?d", title)) and not re.search(r"\bIKA\b|ikke klass", title)


def table(name, **sel):
    """A StatBank table over YEARS, four years at a time; only men and women, the ages of AGES, and the whole country."""
    out = []
    for i in range(0, len(YEARS), 4):
        for r in data(name, **sel, Tid=YEARS[i:i + 4]):
            r["SEX"] = {"M": "1", "K": "2"}[r.get("KON") or r["KØN"]]
            out.append(r)
    return out


def cells(name, dim, keys, group, **sel):
    """measure -> year -> sex -> group -> 19 numbers by age, groups without anybody left out."""
    out = {k: {y: {"1": {}, "2": {}} for y in YEARS} for k in keys}
    rows, whole = {}, {}
    for r in table(name, **sel, ALDER=[*AGES, "TOT"]):
        g = group.get(r["DIAGNOSE"]) if "DIAGNOSE" in r else REASONS[r["KONTAARS"]]
        if g:
            k = r[dim], r["TID"], r["SEX"], g
            if r["ALDER"] == "TOT":
                whole[k] = r["n"]
            else:
                rows.setdefault(k, [0] * 19)[AGES.index(r["ALDER"])] = None if r["n"] is None else int(r["n"])
    for k, row in rows.items():
        if None in row and whole[k] is not None:             # secret ages share what the published ones leave of the total of the sex
            row = fill(row, whole[k])
        if any(row):                                         # if the total is secret as well (a few patients in all of Denmark), the secret ages are left out
            out[k[0]][k[1]][k[2]][k[3]] = [x or 0 for x in row]
    return {k: {y: {s: dict(sorted(d.items())) for s, d in t.items()} for y, t in v.items()} for k, v in out.items()}


def eurostat(name, **sel):
    """Rows of a Eurostat table for Denmark as dictionaries of codes, with the number in "n"."""
    out = []
    for y in YEARS:
        j = json.loads(get(EUROSTAT + name + "?" + urllib.parse.urlencode({"geo": "DK", "time": y, **sel})))
        names, size = j["id"], j["size"]
        codes = [sorted(j["dimension"][d]["category"]["index"], key=j["dimension"][d]["category"]["index"].get) for d in names]
        for k, v in j.get("value", {}).items():
            k, at = int(k), []
            for n in reversed(size):
                at.append(k % n)
                k //= n
            out.append({**{d: codes[i][p] for i, (d, p) in enumerate(zip(names, at[::-1]))}, "n": v})
    return out


def lines(categories, sums):
    """Which line of Eurostat's table a category (I21) lies in: the narrowest line with a range of its own, else the "other" line of its chapter, else none."""
    def spans(l):
        out = []
        for part in l.split("_"):
            m = re.fullmatch(r"([A-Z]\d\d)(?:-([A-Z]?\d\d))?", part)
            if not m:
                return None
            b = m[2] or m[1]
            out.append((m[1], b if b[0].isalpha() else m[1][0] + b))
        return out
    other = {"UPRESPIR_OTH": [("J30", "J34"), ("J36", "J39")], "INTESTINE_OTH": [("K55", "K55"), ("K58", "K59"), ("K63", "K63")],
             "ARTHROPAT_OTH": [("M00", "M15"), ("M18", "M22"), ("M24", "M25")], "ABORT_OTH": [("O00", "O03"), ("O05", "O08")], "INJ_HEAD_OTH": [("S00", "S05"), ("S07", "S09")],
             "INJ_OTH": [("S10", "S51"), ("S53", "S71"), ("S73", "S81"), ("S83", "T14"), ("T79", "T79")], "S_T_OTH": [("S00", "T98")], "D00-D48_OTH": [("D00", "D48")],
             "H00-H59_OTH": [("H00", "H59")], "A_B_OTH": [("A00", "B99")]}
    totals = {"C00-D48", "A_B", "S_T", "D50-D89", "A-T_Z", "A-T_Z_XNB", "H00-H59"}
    names = sorted(sums)
    own = [l for l in names if spans(l) and l not in totals]
    own.sort(key=lambda l: sum((ord(b[0]) - ord(a[0])) * 100 + int(b[1:]) - int(a[1:]) for a, b in spans(l)))
    order = own + list(other) + [l for l in names if re.fullmatch("[A-Z]_OTH", l)] + ["Q"]           # chapter Q is one line; chapter O has no "other" line, and O49 (from 2012) lies in none
    reach = lambda l: spans(l) or other.get(l) or [(l[0] + "00", l[0] + "99")]
    return {c: next((l for l in order if any(a <= c <= b for a, b in reach(l))), None) for c in categories}


def main():
    ranges, checked = key()
    known = {}

    def group(code):
        """The group of a code without the D: of the ranges that hold it, the one whose first code is longest; of two as long, the one that begins later, which is the narrower one (DZ21 to DZ21 inside DZ20 to DZ29)."""
        if code not in known:
            hit = [(len(lo), lo, g) for lo, hi, g in ranges if lo <= code[:len(lo)] and code[:len(hi)] <= hi]
            known[code] = max(hit)[2] if hit else None
        return known[code]
    codes, live_birth = defaultdict(list), None
    for a, b, c, t in times("adiag"):
        if c == "DZ370":                     # one live-born child: a further diagnosis of every delivery (reporting rules 2016, page 33); it is in none of the groups
            live_birth = [c, a, b]
        if re.fullmatch(r"D[A-Z]\d{3}", c) and group(c[1:]):
            codes[group(c[1:])].append([c, a, b, int(elsewhere(t))])
    names = {c: t for _, _, c, t in times("diag99")}
    assert sorted(codes) == sorted(names) == [f"{g:03d}" for g in range(1, 102)], "a group without a code or a name"
    # StatBank's own identifiers of the groups, in the order of the groups
    ids = [v["id"] for x in info("IND04")["variables"] if x["id"] == "DIAGNOSE" for v in x["values"]]
    single = [g for g in ids if g not in ("TOT", "00L") and g[0] != "X"]
    own = {"00L": "101", "X00": "100", **{g: f"{k:03d}" for k, g in enumerate(single, 1)}}
    assert len(single) == 99 and all(own[g] == g for g in single if g.isdigit()), "StatBank has other groups than before"

    dk, both, sexes = {"OMRÅDE": "000"}, ["M", "K"], ["1", "2"]
    inp = cells("IND04", "BNØGLE", ["PAT", "UDS", "SEN"], own, **dk, BNØGLE=["PAT", "UDS", "SEN"], DIAGNOSE=list(own), KON=both)
    out = cells("AMB04", "BNØGLE", ["AMP", "BEH"], own, **dk, BNØGLE=["AMP", "BEH"], DIAGNOSE=list(own), KON=both)
    ed = cells("SKAD04", "BNØGLE", ["SKP", "SKA"], own, **dk, BNØGLE=["SKP", "SKA"], DIAGNOSE=list(own), KON=both)
    acute = cells("IND01", "AKUTEJAKUT", ["AKUT", "ALLE"], own, **dk, AKUTEJAKUT=["AKUT", "ALLE"], DIAGNOSE=list(own), **{"KØN": both})
    reason = cells("SKAD05", "BNØGLE", ["SKA"], None, **dk, BNØGLE="SKA", KONTAARS=list(REASONS), KON=both)["SKA"]

    def people(name, measure):
        t = {y: {s: [0] * 19 for s in sexes} for y in YEARS}
        for r in table(name, **dk, BNØGLE=measure, ALDER=AGES, **{"KØN": both}):
            t[r["TID"]][r["SEX"]][AGES.index(r["ALDER"])] = int(r["n"])
        return t
    # everybody by the age they reach in the year: the people of 1 January and the births of the year, as the age in these tables is counted
    pop = {y: {s: [0] * 19 for s in sexes} for y in YEARS}
    for r in data("FOLK1A", **dk, **{"KØN": sexes}, ALDER=[str(a) for a in range(126)], CIVILSTAND="TOT", Tid=[f"{y}K1" for y in YEARS]):
        pop[r["TID"][:4]][r["KØN"]][band(int(r["ALDER"]) + 1)] += int(r["n"] or 0)
    births = {y: [0] * 19 for y in YEARS}
    for r in data("FOD", MODERSALDER=["*"], BARNKON=["D", "P"], Tid=YEARS):
        births[r["TID"]][band(int(r["MODERSALDER"]))] += int(r["n"] or 0)
        pop[r["TID"]]["1" if r["BARNKON"] == "D" else "2"][0] += int(r["n"] or 0)
    contacts = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", LISTS.get(urllib.parse.unquote(ROWS)), re.S):
        c = LISTS.cells(row)
        m = next((re.fullmatch(r"SYAM(\d{4})", x) for x in c if re.fullmatch(r"SYAM\d{4}", x)), None)
        if m and m[1] in YEARS:
            contacts[m[1]] = int(c[-2].replace(".", ""))      # the columns are name, name, day, variables, rows, bytes
    assert sorted(contacts) == YEARS and all(10 ** 6 < n < 10 ** 7 for n in contacts.values()), f"rows of SYAM: {contacts}"

    # Eurostat: the total without newborns and psychiatry, and the discharges of each line
    total, sums = {}, Counter()
    for r in eurostat("hlth_co_disch1", age="TOTAL", sex="T"):
        if r["time"] <= "2016":
            sums[r["icd10"]] += r["n"]
            if r["icd10"] in ("A-T_Z_XNB", "F"):
                total[r["time"]] = total.get(r["time"], 0) + (r["n"] if r["icd10"] != "F" else -r["n"])
    cats = sorted({c[0][1:4] for v in codes.values() for c in v})
    home = lines(cats, sums)
    used = Counter(home.values())
    caes = {}
    for r in eurostat("hlth_co_proc2", icd9cm="CM74_CAE", unit="NR"):
        if "TOT_PAT" in r.values():
            caes[r["time"]] = int(r["n"])
    assert sorted(caes) == YEARS, f"caesareans: {caes}"

    today = datetime.date.today().isoformat()
    note = lambda t, use: {"name": f"StatBank {t}: {info(t)['text']}", "address": STATBANK + t, "terms": DST_TERMS, "retrieved": today, "used_for": use}
    sources = [note(t, u) for t, u in (("IND03", "inpatients"), ("AMB03", "outpatients"), ("SKAD03", "emergency patients"), ("IND04", "patients, admissions and bed days by group"), ("AMB04", "outpatients and visits by group"),
               ("SKAD04", "emergency patients and visits by group"), ("IND01", "acute admissions by group"), ("SKAD05", "emergency visits by reason"), ("FOLK1A", "people on 1 January"), ("FOD", "live births by the age of the mother"))]
    sources += [{"name": n, "address": a, "terms": t, "retrieved": today, "used_for": u} for n, a, t, u in (
        ("Statistics Denmark, TIMES, hospital statistics: ADIAG", TIMES + "adiag", DST_TERMS, "codes in use, with their days"), ("Statistics Denmark, TIMES, hospital statistics: DIAG99", TIMES + "diag99", DST_TERMS, "names of the groups"),
        ("Statistics Denmark, key from ICD-10 to the 99 groups", KEY, DST_TERMS, "the group of a code"), ("Statistics Denmark, research registers: rows of SYAM", ROWS, DST_TERMS, "outpatient contacts a year"),
        ("Eurostat hlth_co_disch1, Denmark", "https://ec.europa.eu/eurostat/databrowser/view/hlth_co_disch1", EU_TERMS, "stays with a night a year; discharges by diagnosis, 2008 to 2016 together"),
        ("Eurostat hlth_co_proc2, Denmark, CM74_CAE", "https://ec.europa.eu/eurostat/databrowser/view/hlth_co_proc2", EU_TERMS, "caesarean sections a year"))]
    sources.append({"name": "Danish Health Data Authority, deaths by place", "address": PLACE, "terms": SDS_TERMS, "retrieved": "2026-12-26", "used_for": "the share of deaths in hospital, 2016"})
    K = {"retrieved": today, "years": [int(YEARS[0]), int(YEARS[-1])], "ages": AGES, "sources": sources, "key_checked": checked,
         "groups": [[g, names[g]] for g in sorted(names)], "ranges": ranges, "codes": dict(sorted(codes.items())), "live_birth": live_birth,
         "inpatients": {"people": people("IND03", "PAT"), "patients": inp["PAT"], "times": inp["UDS"], "days": inp["SEN"], "acute": acute["AKUT"], "acute_of": acute["ALLE"]},
         "outpatients": {"people": people("AMB03", "AMP"), "patients": out["AMP"], "times": out["BEH"], "contacts": contacts},
         "emergency": {"people": people("SKAD03", "SKP"), "patients": ed["SKP"], "times": ed["SKA"], "reasons": reason},
         "population": pop, "births": births, "stays_with_a_night": {y: int(n) for y, n in sorted(total.items())}, "caesareans": dict(sorted(caes.items())),
         "eurostat_lines": {l: int(sums[l]) for l in sorted(l for l in used if l)}, "line_of": home, "died": {**DIED, "address": PLACE}}
    path = os.path.join(HERE, "patients.json")
    with open(path + ".part", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(K, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".part", path)
    print(f"patients.json: {os.path.getsize(path) // 1024:,} KB | codes {sum(map(len, codes.values())):,}, of them classified elsewhere {sum(c[3] for v in codes.values() for c in v)} | key: {checked}")
    print("contacts", contacts, "| categories without a line:", [c for c in cats if home[c] is None])


if __name__ == "__main__":
    main()
