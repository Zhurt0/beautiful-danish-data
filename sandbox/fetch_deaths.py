"""Download and put together what the cause-of-death register (DODSAASG, deaths_register.py) is built on, into deaths.json.

Every source may be reused if it is named; the page that says so stands behind it (read 25 December 2026). The tables are
changed here (added up, scaled, shared out), and none of the three offices is responsible for the result.

Statistics Denmark, StatBank (free reuse with source, as CC BY 4.0: https://www.dst.dk/en/presse/kildeangivelse), fetched by this script:
  DODA1   deaths by cause (the register's A list), year, sex and age: how many die of what
  DODB1   deaths by cause (A and B list), year and sex: which B group inside an A group
  DOD     all deaths by single year of age: splits DODA1's open age band 85+
  DOD1    deaths by 49 groups to 2019: five totals by sex that split a B group further (PARTS)
Eurostat (free reuse with source, https://ec.europa.eu/eurostat/help/copyright-notice):
  eurostat_hlth_cd_aro_DK.csv   table hlth_cd_aro, Denmark, residents, 2011 to 2022: the ages of a cause, and 85-89, 90-94, 95+
The Danish Health Data Authority (free use with the authority named as the source, https://www.esundhed.dk/Anvendelsesvilkaar;
its new site sundhedsdatabank.dk, where the first file lies, offers it "to download and work on" and has no other terms):
  doedsfald-fordelt-paa-doedsaarsager-...xlsx   the ICD-10 codes of the A and B groups; deaths by B group 2002 to 2025
  doedsaarsagsregisteret_2019.pdf               its yearly report for 2019, Tabel 21: the same list; used where the workbook has slips
  c_dodtilgrundl_acme.xls    its workbook on the underlying cause, 2002 to 2014: deaths by year in the 93 categories that get a 9 as fourth
                             character (Bilag B); the most frequent codes (Tabel 1); the unknown causes (Tabel 1A); how many
                             certificates were checked by hand for which reason (Bilag A)
  daars_codes.txt            the codes in force of the Danish classification of causes of death, codes only, as the authority's browser
                             http://www.medinfo.dk/daars/ shows them; that is where the documentation of the variable sends the reader
And cancer.json (new cancers by primary site, the authority's yearly reports; fetch_cancer.py).

How it is put together:
1. DODA1's band 85- is split in three for each year and sex, so that DODA1's causes and DOD's ages both hold; the start is Eurostat's
   deaths by cause in the three bands.
2. For each period (2008-2012, 2013-2017, 2018-2022) and sex, the deaths of an A group by age (DODA1) and by B group (DODB1) are both
   kept; the start is the ages Eurostat has for the group, 2011 to 2022 together (SHAPE).
3. Seven B groups are cut in parts first (PARTS), with Eurostat's or DOD1's numbers.
4. Inside a part the codes with a published number get it (known()); what is left is shared out by rule (rest()).
STYLISED, set by hand and not taken from any table: the one death added to every row of a start so that nothing is 0; where Eurostat has
no line of its own for a group, the ages of the remainder it lies in; LIMIT; everything in rest(); AGES_CHECKED used as a limit.
Run: python3 sandbox/fetch_deaths.py <folder>     the folder holds the five files at any depth under these names; a missing one is named with its
                                                  address, and daars_codes.txt is made if it is not there (needs openpyxl, xlrd, pdftotext)"""
import collections, csv, datetime, glob, hashlib, html, json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from fetch_calibration import data, info

HERE = os.path.dirname(os.path.abspath(__file__))
STATBANK = "https://www.statistikbanken.dk/"
DOCUMENTATION = "https://www.esundhed.dk/Dokumentation/DocumentationExtended?id=17"
BROWSER = "http://www.medinfo.dk/daars/"
SOURCES = {
    "doedsfald-fordelt-paa-doedsaarsager-samt-obduktioner-2002-2025-udgivet-3-november-2026.xlsx":
        "https://cdn1.gopublic.dk/sundhedsdatastyrelsen/Media/639293152651091942/doedsfald-fordelt-paa-doedsaarsager-samt-obduktioner-2002-2025-udgivet-3-november-2026.xlsx",
    "doedsaarsagsregisteret_2019.pdf": "https://cdn.sundhedsdatastyrelsen.dk/sundhedsdatastyrelsen/media/15601/Doedsaarsagsregisteret_2019.pdf",
    "c_dodtilgrundl_acme.xls": "https://www.esundhed.dk/-/media/Files/Dokumentation/Doedsaarsagsregisteret/17_c_dodtilgrundl_acme.ashx?la=da&hash=E92B92B513A33843AFD138DCA4B824DA",
    "eurostat_hlth_cd_aro_DK.csv": "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/hlth_cd_aro/A.NR.T+M+F....DK?format=SDMX-CSV&compressed=false",
    "daars_codes.txt": BROWSER,
}
WORKBOOK, REPORT, FORM, EUROSTAT, CODES = SOURCES
TERMS = {"Statistics Denmark": "https://www.dst.dk/en/presse/kildeangivelse", "Eurostat": "https://ec.europa.eu/eurostat/help/copyright-notice", "Danish Health Data Authority": "https://www.esundhed.dk/Anvendelsesvilkaar"}
FIRST, LAST = 2008, 2022                     # the last year of the real register is 2022
YEARS = [str(y) for y in range(FIRST, LAST + 1)]
PERIOD = lambda y: (int(y) - FIRST) // 5     # 2008-2012, 2013-2017, 2018-2022
AGES = ["0", "1-4"] + [f"{a}-{a + 4}" for a in range(5, 85, 5)] + ["85-"]                      # DODA1's 19 age bands
BANDS = AGES[:-1] + ["85-89", "90-94", "95-"]                                                  # and the 21 used here
# the four groups in which the workbook has slips (a range cut short, or one that overlaps another group), as Tabel 21 of
# the 2019 report prints them; the report is read below and must say the same
CORRECTED = {"A-06": "F01, F03-99", "B-005": "A00-09, A20-38, A40-99, B00-09, B25-89, B91-99", "B-036": "D00-09, D10-31, D34-41, D44-48", "B-067": "J00-09, J20-39, J40, J60-99"}

# ---------- which line of Eurostat's list has the ages of a group ----------
IN_A = {"A01": "A_B", "A02": "C", "A03": "D00-D48", "A04": "D50-D89", "A05": "E", "A06": "F", "A07": "G_H", "A08": "I20-I25 I30-I51", "A09": "I60-I69", "A10": "J", "A11": "K", "A12": "L", "A13": "M", "A14": "N", "A15": "O", "A16": "P",
        "A17": "Q", "A18": "R", "A19": "ACC", "A20": "X60-X84_Y870", "A21": "X85-Y09_Y871", "A22": "Y10-Y34_Y872", "A23": "Y10-Y34_Y872", "A23X": "U071 U072", "A24": "R96-R99"}
SHAPE = {"B-001": "A15-A19_B90", "B-003": "B20-B24", "B-004": "B15-B19_B942", "A-01": "A_B_OTH", "B-006": "C00-C14", "B-007": "C15", "B-008": "C16", "B-009": "C18-C21", "B-010": "C18-C21", "B-011": "C18-C21", "B-012": "C22", "B-013": "C25",
         "B-015": "C32", "B-016": "C33_C34", "B-019": "C43", "B-020": "C50", "B-021": "C53", "B-022": "C54_C55", "B-023": "C56", "B-024": "C61", "B-026": "C64", "B-027": "C67", "B-029": "C70-C72", "B-030": "C73", "B-031a": "C81-C86", "B-031b": "C88_C90_C96",
         "B-032": "C91-C95", "A-02": "C_OTH", "A-03": "D00-D48", "A-04": "D50-D89", "B-039": "E10-E14", "A-05": "E_OTH", "B-043": "F01_F03", "B-044": "F10", "B-045": "TOXICO", "A-06": "F_OTH", "B-051": "G20", "B-052": "G30", "A-07": "G_H_OTH",
         "B-057a": "I21_I22", "B-057b": "I20_I23-I25", "B-059b": "I30-I51", "A-08": "I_OTH", "B-061": "I60-I69", "A-09": "I_OTH", "B-063": "J09-J11", "B-064": "J12-J18", "B-065": "J45_J46", "B-066": "J40-J44_J47", "A-10": "J_OTH", "B-068": "K25-K28",
         "B-069": "K70_K73_K74", "A-11": "K_OTH", "A-12": "L", "B-072": "RHEUM_ARTHRO", "A-13": "M_OTH", "B-074": "N00-N29", "A-14": "N_OTH", "A-15": "O", "A-16": "P", "A-17": "Q", "B-087": "R95", "A-18": "R_OTH", "B-090": "W00-W19", "B-091": "V_Y85",
         "B-093": "W65-W74", "B-094": "X40-X49", "B-095": "X40-X49", "B-096": "X40-X49", "A-19": "ACC_OTH", "A-20": "X60-X84_Y870", "A-21": "X85-Y09_Y871", "A-22": "Y10-Y34_Y872", "A-23": "Y10-Y34_Y872", "A-23x": "U071 U072"}   # an A group: for its B groups that have no line
# Six B groups and the ages without a line of their own: B-088 is R96-R99 less A-24 (Eurostat has no line for certificates not received),
# and cancer of the testis (B-025) has the ages of the new cases of 2024 in cancer.json. See ages().

# ---------- B groups cut in parts: part -> its ICD-10 codes, in the order in which they are taken out ----------
PARTS = {"B-031": {"a": "C81-86", "b": "C88-90"},                              # Eurostat, by period, sex and age
         "B-057": {"a": "I21-22", "b": "I20, I23-25"},                         # Eurostat, the same
         "B-034": {"a": "C44", "b": None},                                     # DOD1: D8 'bone and skin' less B-018 (bone) and B-019 (melanoma)
         "B-059": {"a": "I00-09", "b": None},                                  # D22 'rheumatic fever and what follows it'
         "B-062": {"a": "I70-79", "b": None},                                  # D27 'arteries, arterioles and capillaries'
         "B-070": {"a": "K00-31", "b": "K71-72, K75-83", "c": None}}           # D33 'mouth, oesophagus and stomach' less B-068; D34 'liver and bile ducts' less B-069
# ---------- what the authority checks by hand because of the age (Bilag A), here never drawn, where no table has the ages ----------
AGES_CHECKED = [["R54", "R54", 60, 200], ["F04", "F09", 60, 200], ["G21", "G21", 50, 200], ["G31", "G31", 50, 200], ["M80", "M81", 50, 200], ["N40", "N40", 40, 200], ["C692", "C692", 0, 14], ["E32", "E32", 0, 14]]
HAND = {"E11": 10, "E12": 0, "B03": 0}        # STYLISED weights beside 1: type 2 is the common diabetes; E12 is diabetes of the malnourished and B03 smallpox, which is eradicated
LIMIT = 0.9                                  # what the numbers that only come near (Tabel 1, Bilag A) may take of a part, with the yearly ones of Bilag B


def find(folder, name):
    hits = [p for p in glob.glob(os.path.join(glob.escape(folder), "**", name), recursive=True) if not os.path.basename(p).startswith(".")]
    return hits[0] if hits else None


def files(folder):
    got = {n: find(folder, n) for n in SOURCES}
    got[CODES] = got[CODES] or browse(os.path.join(folder, CODES))
    for n, p in got.items():
        if not p:
            sys.exit(f"fetch_deaths.py: {n} is not in {folder}; it comes from {SOURCES[n]}")
    return got


def browse(target):
    """The codes in force, from the search form of the authority's browser: one search for two characters, or three where it finds more than the 200 it shows."""
    codes = set()
    ask = [f"{a}{d}" for a in "ABCDEFGHIJKLMNOPQRUVWXY" for d in range(10)]
    while ask:
        k = ask.pop(0)
        form = urllib.parse.urlencode({"s_nod": 1, "ord": "", "kode": k}).encode()
        t = html.unescape(urllib.request.urlopen(urllib.request.Request(BROWSER + "index.php", data=form, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace"))
        if re.search(r"giver\s+\d+\s+resultater", t):
            ask += [f"{k}{d}" for d in range(10)]
        codes |= set(re.findall(r"<td[^>]*>\s*(?:<b>)?\s*([A-Z]\d\d\d?)\s*(?:</b>)?\s*</td>", t))
        time.sleep(0.5)
    with open(target, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(c + "\n" for c in sorted(codes)))
    return target


def spans(text):
    """A group's codes as printed ('C17, C451-459, X85-99, (F00), R990 (DK)') -> pairs of first and last code."""
    out = []
    for part in re.split(r"[;,]\s*", re.sub(r"\(DK\)|[()]", "", text).strip()):
        lo, _, hi = part.strip().partition("-")
        hi = hi or lo
        hi = hi if hi[0].isalpha() else lo[0] + hi
        assert re.fullmatch(r"[A-Z]\d{2,3}", lo) and re.fullmatch(r"[A-Z]\d{2,3}", hi) and len(lo) == len(hi), text
        out.append([lo, hi])
    return out


whole = lambda part: part if part[5:] not in ("a", "b", "c") else part[:5]                       # the B group of a part
inside = lambda code, pairs: any(lo <= code[:len(lo)] and code[:len(hi)] <= hi for lo, hi in pairs)


def groups(workbook, report):
    """The A and B groups in the order of the list: [group, the A group it lies in, name, codes as printed, codes as pairs]."""
    rows, parent = [], None
    for r in workbook["Dødsårsagsgrupperinger"].iter_rows(values_only=True):
        for c in r:
            m = re.match(r"^([AB]-\d+x?)\s+(.*?)\s*\(ICD10:\s*(.*)\)\s*$", c) if isinstance(c, str) else None
            if m:
                parent = m[1] if m[1][0] == "A" else parent
                rows.append([m[1], parent, m[2], CORRECTED.get(m[1], m[3])])
    assert sum(r[0][0] == "A" for r in rows) == 25 and sum(r[0][0] == "B" for r in rows) == 109, len(rows)
    text = subprocess.run(["pdftotext", "-layout", "-f", "80", "-l", "84", report, "-"], capture_output=True, text=True, check=True).stdout
    squeeze = lambda s: re.sub(r"\s+", "", s)
    lines = text.splitlines()
    for g, codes in CORRECTED.items():
        k = next(i for i, l in enumerate(lines) if l.startswith(g + " "))
        assert squeeze(codes) in squeeze(re.sub(r"^.*?(?=[A-Z]\d\d)", "", lines[k]) + (lines[k + 1] if g == "B-005" else "")), f"Tabel 21 has another list for {g}: {lines[k]}"
    return [r + [spans(r[3])] for r in rows]


def group_of(code, table):
    """The one A and the one B group whose ranges hold the code, or None: the list of codes has some that lie in no group."""
    hit = [r[0] for r in table if r[0] not in ("A-24", "B-108") and inside(code, r[4])]
    return tuple(hit) if len(hit) == 2 and hit[0][0] == "A" and hit[1][0] == "B" else None


def rake(start, rows, cols, what):
    """The table with these row and column totals that is nearest to the start: rows and columns are scaled in turn. The rows fix the total."""
    M = {r: list(v) for r, v in start.items() if rows[r]}
    f = sum(rows.values()) / sum(cols) if sum(cols) else 0
    for _ in range(2000):
        for r in M:
            t = sum(M[r])
            assert t > 0, (what, r)
            M[r] = [v * rows[r] / t for v in M[r]]
        now = [sum(M[r][i] for r in M) for i in range(len(cols))]
        for r in M:
            M[r] = [M[r][i] * cols[i] * f / now[i] if now[i] else 0.0 for i in range(len(cols))]
    gap = max((abs(sum(M[r]) - rows[r]) for r in M), default=0)
    assert gap < 0.5 and all(abs(sum(M[r][i] for r in M) - cols[i] * f) < 0.5 for i in range(len(cols))), (what, gap)
    return M


def main(folder):
    import openpyxl, xlrd
    path = files(folder)
    workbook, form = openpyxl.load_workbook(path[WORKBOOK], data_only=True), xlrd.open_workbook(path[FORM])
    table = groups(workbook, path[REPORT])
    of = {g: p for g, p, *_ in table}
    B = [g for g in of if g[0] == "B" and g != "B-108"]
    label = lambda c: c if c == "UOPL" else "A-23x" if c == "A23X" else f"{c[0]}-{c[1:]}"

    # ---- StatBank
    tables = {}
    for t in ("DODA1", "DODB1", "DOD", "DOD1"):
        i = info(t)
        tables[t] = {"title": i["text"], "updated": i.get("updated", "")[:10], "url": STATBANK + t}
    A, total = collections.Counter(), {}
    for r in data("DODA1", **{"ÅRSAG": ["*"], "ALDER": ["*"], "KØN": ["1", "2"], "Tid": YEARS}):
        if r["ÅRSAG"] == "TOT" and r["ALDER"] == "TOT":
            total[(r["TID"], r["KØN"])] = r["n"]
        elif r["ÅRSAG"] != "TOT" and r["ALDER"] != "TOT":
            A[(r["TID"], r["KØN"], AGES.index(r["ALDER"]), r["ÅRSAG"])] = int(r["n"] or 0)     # the table leaves out cells that are 0
    causes = sorted({k[3] for k in A})
    assert len(causes) == 26 and all(sum(n for k, n in A.items() if k[:2] == c) == total[c] for c in total) and len(total) == 30, "DODA1 does not add up"
    assert {label(c) for c in causes} == {g for g in of if g[0] == "A"} | {"UOPL"}
    old = collections.Counter()              # all deaths at 85-89, 90-94, 95 and over: DOD
    for r in data("DOD", **{"ALDER": ["*"], "KØN": ["M", "K"], "Tid": YEARS}):
        m = re.match(r"\d+", r["ALDER"])
        if m and int(m[0]) >= 85:
            old[(r["TID"], "1" if r["KØN"] == "M" else "2", min(2, (int(m[0]) - 85) // 5))] += int(r["n"] or 0)
    byB = collections.Counter()              # (year, sex, B group) -> deaths
    for r in data("DODB1", **{"ÅRSAG": ["*"], "KØN": ["1", "2"], "Tid": YEARS}):
        if r["ÅRSAG"][0] == "B":
            byB[(int(r["TID"]), r["KØN"], "B-" + r["ÅRSAG"][1:].replace("X", "x"))] = int(r["n"] or 0)
    for y in YEARS:
        for x in "12":
            for c in causes[:-1]:
                assert sum(byB[(int(y), x, g)] for g in of if g[0] == "B" and of[g] == label(c)) == sum(A[(y, x, b, c)] for b in range(19)), f"DODB1 and DODA1 differ: {y} {x} {c}"
    D49 = collections.Counter()              # (sex, one of the 49 groups) -> deaths 2008 to 2019, the last year of the table
    for r in data("DOD1", **{"ÅRSAG": ["D8", "D22", "D27", "D33", "D34"], "ALDER": "TOT", "KØN": ["M", "K"], "Tid": [str(y) for y in range(2008, 2020)]}):
        D49[("1" if r["KØN"] == "M" else "2", r["ÅRSAG"])] += int(r["n"] or 0)
    b_sum = lambda g, x, years: sum(byB[(y, z, g)] for y in years for z in x)

    # ---- Eurostat: residents of Denmark by cause and the 21 age bands; the years of a period, or all of 2011 to 2022
    age_of = {"Y_LT1": 0, "Y1-4": 1, **{f"Y{a}-{a + 4}": a // 5 + 1 for a in range(5, 95, 5)}, "Y_GE95": 20}
    E = collections.Counter()
    for r in csv.DictReader(open(path[EUROSTAT], encoding="utf-8")):
        if r["resid"] == "TOT_RESID" and r["sex"] in "MF" and r["age"] in age_of and r["TIME_PERIOD"] in YEARS and r["OBS_VALUE"]:
            for p in (PERIOD(r["TIME_PERIOD"]), "all"):
                E[(p, "1" if r["sex"] == "M" else "2", r["icd10"], age_of[r["age"]])] += int(float(r["OBS_VALUE"]))
    line = lambda p, x, codes: [sum(E[(p, x, c, b)] for c in codes.split()) for b in range(21)]
    assert all(sum(line("all", "1", c)) + sum(line("all", "2", c)) for v in (IN_A, SHAPE) for cs in v.values() for c in cs.split()), "a line that Eurostat does not have"

    # ---- 1. DODA1's band 85+ in three
    deaths = {}
    for y in YEARS:
        for x in "12":
            cols, rows = [old[(y, x, i)] for i in range(3)], {c: A[(y, x, 18, c)] for c in causes}
            one = [v / sum(cols) for v in cols]
            start = {c: list(cols) if c == "UOPL" else [e + o for e, o in zip(line(PERIOD(y), x, IN_A[c])[18:], one)] for c in causes}
            M = rake(start, rows, cols, (y, x))
            deaths[(y, x)] = [[A[(y, x, b, c)] for c in causes] for b in range(18)] + [[round(M[c][i], 4) if c in M else 0 for c in causes] for i in range(3)]

    # ---- 2. and 3. the deaths of a part of a B group by period, sex and age band
    new = json.load(open(os.path.join(HERE, "cancer.json"), encoding="utf-8"))
    broad = [min(5, 0 if b < 4 else 1 if b < 7 else 2 if b < 10 else 3 if b < 13 else 4 if b < 16 else 5) for b in range(21)]      # the six age bands of the report on new cancers
    a_of = {}                                # (period, sex, cause) -> deaths by band
    for p in range(3):
        for x in "12":
            for k, c in enumerate(causes):
                a_of[(p, x, c)] = [sum(deaths[(y, x)][b][k] for y in YEARS if PERIOD(y) == p) for b in range(21)]

    def ages(part, x):
        g = whole(part)
        if g == "B-088":                     # R96-R99 less the certificates not received
            gone = [sum(deaths[(y, x)][b][causes.index("A24")] for y in YEARS if int(y) >= 2011) for b in range(21)]
            return [max(0, e - n) for e, n in zip(line("all", x, "R96-R99"), gone)]
        if g == "B-025":
            total_ = [sum(a_of[(p, x, "A02")][b] for p in range(3)) for b in range(21)]
            return [new["new_cases_by_age_2024"]["M"]["testis"][broad[b]] * total_[b] / sum(v for v, k in zip(total_, broad) if k == broad[b]) for b in range(21)]
        return line("all", x, SHAPE.get(part) or SHAPE.get(g) or SHAPE[of[g]])

    fixed = {}                               # (sex, part) -> the part's share of its B group, from DOD1; the last part has the rest
    dod1 = range(2008, 2020)
    for x in "12":
        less = {"B-034a": ("D8", ["B-018", "B-019"], "B-034"), "B-059a": ("D22", [], "B-059"), "B-062a": ("D27", [], "B-062"), "B-070a": ("D33", ["B-068"], "B-070"), "B-070b": ("D34", ["B-069"], "B-070")}
        for part, (d, minus, g) in less.items():
            fixed[(x, part)] = (D49[(x, d)] - sum(b_sum(m, x, dod1) for m in minus)) / b_sum(g, x, dod1)
        for part in ("B-034b", "B-059b", "B-062b", "B-070c"):
            fixed[(x, part)] = 1 - sum(v for (z, q), v in fixed.items() if z == x and whole(q) == whole(part))
    assert all(0 < v < 1 for v in fixed.values()), fixed
    by_part = {}                             # (period, sex) -> part -> deaths in the 21 bands
    for p in range(3):
        years = [int(y) for y in YEARS if PERIOD(y) == p]
        for x in "12":
            by_part[(p, x)] = {}
            for c in causes:
                if c in ("A24", "UOPL"):
                    continue
                cols, rows, start = a_of[(p, x, c)], {}, {}
                one = [v / sum(cols) if sum(cols) else 0 for v in cols]
                for g in (g for g in B if of[g] == label(c)):
                    n = b_sum(g, x, years)
                    for q in ([g + k for k in PARTS[g]] if g in PARTS else [g]):
                        if g in ("B-031", "B-057"):      # Eurostat has both parts by period
                            e = {z: sum(line(p, x, SHAPE[z])) for z in (g + "a", g + "b")}
                            rows[q] = n * e[q] / sum(e.values())
                        else:
                            rows[q] = n * fixed.get((x, q), 1)
                        start[q] = [v + o for v, o in zip(ages(q, x), one)]
                        if g == "B-086":     # old age: AGES_CHECKED
                            start[q] = [v if b >= 13 else 0 for b, v in enumerate(start[q])]
                        if g == "B-087":     # sudden infant death: under 5. Eurostat has it at age 0 only, but DODB1 counts more than DODA1's A18 has there
                            start[q] = [v if b < 2 else 0 for b, v in enumerate(start[q])]
                by_part[(p, x)].update(rake(start, rows, cols, (p, x, c)))

    # ---- 4. the codes inside a part
    in_force = open(path[CODES], encoding="utf-8").read().split()
    nine = {}                                # Bilag B: category -> deaths by year
    s = form.sheet_by_name("Bilag B")
    head = [int(v) if v != "" else None for v in s.row_values(1)]
    for k in range(s.nrows):
        if re.fullmatch(r"[A-Z]\d\d", str(s.cell_value(k, 0)).strip()):
            nine[str(s.cell_value(k, 0)).strip()] = {y: 0 if v == "." else int(v) for y, v in zip(head[1:], s.row_values(k)[1:])}
    assert len(nine) == 93 and all(c + "9" in in_force for c in nine) and all(set(v) == set(range(2002, 2015)) for v in nine.values())
    # a category without a finer code gets a 9: the documentation's rule. The list of codes prints 313 such categories with three characters
    # (accidents, influenza ...); with the 9 they are not verified one by one
    bare = sorted(c for c in in_force if len(c) == 3)
    codes = sorted({c if len(c) == 4 else c + "9" for c in in_force})
    # not in the draw: R990 has a cause of its own (A24); C77 to C79, secondary cancers, are not an underlying cause (Bilag A: the certificates
    # are checked and corrected by hand); C97 has no line in the report on new cancers
    codes = [c for c in codes if c != "R990" and group_of(c, table) and not "C77" <= c[:3] <= "C79" and c[:3] != "C97"]
    part_of = {}
    for c in codes:
        g = group_of(c, table)[1]
        part_of[c] = g if g not in PARTS else next((g + k for k, r in PARTS[g].items() if r is None or inside(c, spans(r))), None)
    codes = [c for c in codes if part_of[c]]
    members = collections.defaultdict(list)
    for c in codes:
        members[part_of[c]].append(c)
    assert set(members) == {q for v in by_part.values() for q in v}, set(members) ^ {q for v in by_part.values() for q in v}

    s = form.sheet_by_name("Tabel_1")
    often = {s.cell_value(k, 2): int(s.cell_value(k, 5)) for k in range(s.nrows) if s.cell_value(k, 1) == "C_DODTILGRUNDL_ACME"}       # 2002 to 2014 together
    top = next(k for k in range(s.nrows) if s.cell_value(k, 0) == "Kode")
    unknown = {s.cell_value(k, 0): {int(y): 0 if v == "." else int(v) for y, v in zip(s.row_values(top)[1:14], s.row_values(k)[1:14])} for k in range(s.nrows) if s.cell_value(k, 0) in ("R961", "R989", "R999")}
    s = form.sheet_by_name("Bilag A")
    hand = {str(s.cell_value(k, 0)): [float(v) for v in s.row_values(k)[1:5]] for k in range(s.nrows) if s.nrows and isinstance(s.cell_value(k, 1), float)}
    pct = lambda start: next(sum(v) / 4 / 100 for t, v in hand.items() if t.startswith(start))          # 2011 to 2014, a share of all certificates
    # deaths by B group from 2002: Tabel 1b of the workbook, rounded to 5, found by the group's name
    names = {r[2]: r[0] for r in table if r[0][0] == "B"}
    b02 = {}
    for r in workbook["Antal dødsfald"].iter_rows(values_only=True):
        r = [c for c in r if c is not None]
        if r and r[0] in names and len(r) == 25:
            b02[names[r[0]]] = sum(max(0, int(v)) for v in r[1:14])                                     # 2002 to 2014
    all_ = {y: sum(n for (t, _), n in total.items() if int(t) == y) for y in range(FIRST, LAST + 1)}

    def known(part, p):
        """The published numbers inside a part, as shares of the part: exact ones (deaths of the years) and ones that only come near."""
        years = range(2008, 2013) if p == 0 else range(2013, 2015)                                      # the tables end in 2014
        size = lambda ys: b_sum(whole(part), "12", ys) * portion(part)
        exact, near = {}, {}
        n = size(years)
        for c in sorted({c[:3] for c in members[part]} & set(nine)):
            if c not in ("R98", "R99"):
                exact[c + "9"] = sum(nine[c][y] for y in years) / n
        if part == "B-107x" and p == 2:      # Covid-19, identified or not: Eurostat
            e = {c: sum(sum(line(p, x, c)) for x in "12") for c in ("U071", "U072")}
            exact.update({c: v / sum(e.values()) for c, v in e.items()})
        if part == "B-088":
            exact.update({c: sum(unknown[c][y] for y in years) / n for c in unknown})
        for c, k in often.items():
            if c in members[part] and c[:3] not in nine:
                near[c] = k / (b02[whole(part)] * portion(part))
        n = size(range(2011, 2015))
        deaths_11 = sum(all_[y] for y in range(2011, 2015))
        n19 = sum(nine["N19"][y] for y in range(2011, 2015)) / deaths_11
        for cs, share in ((["A418", "A419", "A499"], pct("A418_A419_A499")), (["A099"], pct("A099")), (["N18"], pct("N18_19") - n19), (["J69"], pct("J69")), (["N390"], pct("N390")), (["R092"], pct("R092")), (["I08"], pct("I08")), (["I69"], pct("I69"))):
            hit = [c for c in members[part] if any(c.startswith(k) for k in cs)]
            if hit:
                w = inner(hit) if len(cs) == 1 else {c: 1 / len(hit) for c in hit}
                near.update({c: share * deaths_11 / n * w[c] for c in hit})
        return exact, near

    def portion(part):
        """The part's share of the deaths of its B group, both sexes, 2011 to 2014 for Eurostat's parts and 2008 to 2019 for DOD1's."""
        g = whole(part)
        if g in ("B-031", "B-057"):
            e = {z: sum(sum(line(0, x, SHAPE[z])) for x in "12") for z in (g + "a", g + "b")}
            return e[part] / sum(e.values())
        return sum(fixed[(x, part)] * b_sum(g, x, dod1) for x in "12") / b_sum(g, "12", dod1) if part != g else 1

    def inner(cs):
        """STYLISED: the codes of one category. The code that ends in 9, 'not specified', has half, the others share the other half; seven of the eight codes with
        a finer neighbour among the most frequent ones (Tabel 1) end in 9."""
        last = [c for c in cs if c[3] == "9"]
        return {c: 1.0 if len(cs) == 1 else 1 / len(cs) if not last else 0.5 if c in last else 0.5 / (len(cs) - 1) for c in cs}

    # code -> its line in the report on new cancers. C75 is kept together, though the report counts C751 to C753 with the brain. The new cases of
    # secondary cancer (C77 to C79) count for C80, cancer of unknown origin, and the line of C76 and C80 is halved between them: STYLISED
    lines = {"/".join(t["icd10"]): k for k, t in enumerate(new["sites"])}
    glands, vague, secondary = lines["C750/C754-C759"], lines["C76/C80"], lines["C77-C79"]
    site_of = {}
    for c in codes:
        if c[0] == "C":
            site_of[c] = glands if c[:3] == "C75" else "C80" if c[:3] == "C80" else next((k for k, t in enumerate(new["sites"]) if any(l <= c[:len(l)] <= (h or l) for l, _, h in (z.partition("-") for z in t["icd10"]))), None)

    def rest(cs, all_cs, x, p):
        """STYLISED: what has no published number. Cancers by primary site as the new cases of the period are; other categories by how many codes they have, accidents and
        violence (V to Y) all alike; inside a category inner(), or alike where one of its codes has a number of its own."""
        cats = collections.defaultdict(list)
        for c in cs:
            cats[c[:3]].append(c)
        w = {}
        for k, v in cats.items():
            size = (1.0 if k[0] in "VWXY" else float(len(v))) * HAND.get(k, 1)
            complete = len(v) == sum(c[:3] == k for c in all_cs)
            for c, share in (inner(v) if complete else {c: 1 / len(v) for c in v}).items():
                w[c] = size * share
        if all(c[0] == "C" for c in cs):
            per = collections.Counter()
            for c in cs:
                per[site_of[c]] += w[c]
            of_line = lambda k: sum(new["sites"][k].get("M" if x == "1" else "K", {}).get(str(y), 0) for y in range(FIRST, LAST + 1) if PERIOD(y) == p)
            cases = lambda k: 0 if k is None else of_line(vague) / 2 + of_line(secondary) if k == "C80" else of_line(k) / (2 if k == vague else 1)
            if any(cases(k) for k in per):
                w = {c: w[c] / per[site_of[c]] * cases(site_of[c]) for c in cs}
        return w

    shares, notes = {}, {}
    for p in range(3):
        for x in "12":
            shares[(p, x)] = {}
            for part, cs in sorted(members.items()):
                exact, near = known(part, p)
                E1, N1 = sum(exact.values()), sum(near.values())
                f = min(1.0, max(0.0, LIMIT - E1) / N1) if N1 else 1.0
                w = {**exact, **{c: v * f for c, v in near.items()}}
                left = [c for c in cs if c not in w and c[:3] not in nine]
                r = rest(left, cs, x, p)
                t, u = sum(r.values()), 1 - sum(w.values())
                if t and u > 0:
                    w.update({c: v / t * u for c, v in r.items()})
                t = sum(w.values())
                shares[(p, x)][part] = {c: round(v / t, 6) for c, v in sorted(w.items()) if v > 0 and round(v / t, 6) > 0}
                if exact or near:
                    notes[f"{p} {part}"] = [round(E1, 3), round(N1, 3), round(f, 3)]
    used = {c for v in shares.values() for t in v.values() for c in t}
    assert all(re.fullmatch(r"[A-Z]\d{3}", c) for c in used)

    write("deaths.json", {
        "retrieved": datetime.date.today().isoformat(), "tables": tables, "documentation": DOCUMENTATION, "terms": TERMS,
        "files": {n: {"url": SOURCES[n], "sha256": digest(p)} for n, p in path.items()},
        "note": "deaths: by year, sex (1 men, 2 women), age band and cause, in the order of 'bands' and 'causes': DODA1, its band 85- split in three. groups: group, the A group it lies in, name, codes as printed, codes as pairs of first and last. "
                "parts: by period (2008-2012, 2013-2017, 2018-2022) and sex, the deaths of each B group, or part of one, in the 21 age bands. shares: by period and sex, the share of each code in its part. "
                "ages_checked: first and last code, lowest and highest age. nine_not_verified: categories that the list of codes prints with three characters and that got a 9 by the general rule. How it is made, and what is STYLISED: the first lines of fetch_deaths.py.",
        "years": [FIRST, LAST], "bands": BANDS, "causes": causes, "groups": table, "ages_checked": AGES_CHECKED, "nine_not_verified": sorted(c for c in bare if c + "9" in used),
        "deaths": {y: {x: deaths[(y, x)] for x in "12"} for y in YEARS},
        "parts": [{x: {q: [round(v, 3) for v in by_part[(p, x)][q]] for q in sorted(by_part[(p, x)])} for x in "12"} for p in range(3)],
        "shares": [{x: shares[(p, x)] for x in "12"} for p in range(3)]})
    print("deaths 2008-2022:", int(sum(total.values())), "| causes", len(causes), "| groups", len(table), "| parts", len(members), "| codes in force", len(in_force), "used", len(used), "|", {t: v["updated"] for t, v in tables.items()})
    print("parts of a B group from DOD1:", {f"{x} {q}": round(v, 3) for (x, q), v in fixed.items()})
    print("published numbers inside a part, 2008-2012 (yearly ones, near ones, factor on the near ones):", {k[2:]: v for k, v in notes.items() if k[0] == "0"})


def digest(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def write(name, out):
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    print(name, os.path.getsize(os.path.join(HERE, name)) // 1024, "KB")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
