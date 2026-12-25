"""The education tables: what each Danish education code means, as lookup tables to merge on HFAUDD, ALMAUDD, ERHAUDD (or UDD).

Many papers' code reads such tables ("formats") from Statistics Denmark's own folder on the research machine; they are not registers and
nobody hands them out. These are made from the education register that Statistics Denmark publishes, so they hold all codes, not only
those of Datamark. Source: Statistics Denmark, https://www.dst.dk/da/Statistik/dokumentation/metode/uddannelsesregistret, read on the day
in education/sources.json (addresses and SHA-256 there), own processing; free reuse with source (https://www.dst.dk/da/presse/kildeangivelse).
Nothing is drawn at random and nobody's data is in them.

    python3 education_tables.py make <table> [<table> ...] [--folder F]    any other table, from the main tables in F/csv (F: the folder of this script).
                                                                           Writes F/csv/<table>.csv and, if pandas is installed, F/stata/<table>.dta
        for example: python3 education_tables.py make n_audd_hoved_l1l3_kt c_udd_fag_l1l2_t
    python3 sandbox/education_tables.py all <empty folder>                 everything, from sandbox/education (only in the repository; needs pandas)

THE FILES (csv/ and stata/, the same content; file names in lower case, as papers' code writes them both ways)
  audd_klassifikation    5,656 completed educations (AUDD). Statistics Denmark's columns: title, English title where it has one, PRIA (least months of
                         schooling), KOMP, and the group codes of today's classification with their leading zeros; then from the register as it
                         was on 26 February 2015 the older 8-digit code AFSP1E, ISCED 1997 (AFSP4E) and its PRIA (PRIA_2015); then MARK
  udd_klassifikation     4,470 programmes (UDD), the same, with FSP1E of 2015
  education_texts        the text of every group code; ENGLISH only where Statistics Denmark publishes one
  audd_versions          the main area in the versions of 2018 and 2024 of DISCED-15
  n_<table>, c_<table>   small tables with two columns: start, the code, and one text column named after the table in capitals.
                         n_: start is a number. c_: start is text of four characters
  education_formats.sas  (beside the two folders) makes the small tables into SAS formats of the same names, for put(hfaudd, audd_hoved_l1l5_k.) and, with
                         a $ in front, for codes stored as text. NOT RUN IN SAS
  uddan_<year>_audd/_udd one wide table of the older classification: code (text of four), title, months, 8-digit code and text, and the groups of
                         six, four and two digits (u1, m1, h1) with texts

THE NAMES, for example n_audd_hoved_l1l5_k
  audd or udd            what start is: a completed education or a programme
  hoved, fag, type, niveau, level, field    main area, field, type and level of education (DISCED-15); ISCED 2011 level and field
  audd2015, audd2011, udd2015 ...           the older classification
  _e                     the English version
  l1l2, l1l3 ...         from the code (step 1) to a group; the highest number is the coarsest group: hoved l1l2 8 digits, l3 6, l4 4, l5 2
  l4l4, l5l5             from a group's code to its text
  _k, _t, _kt            the code, the text, the code and the text

STYLISED, set by hand:
  - MARK = 1: seven codes that Datamark's people have in every year were created by Statistics Denmark after February 2015 and are not in the register of
    that day. So that nobody loses the education in the older tables, each got the row that the register has for an older code of the same
    education (PLACED below). The first two digits are safe; the last six are our choice, least sure for 3304.
  - One state for all years: the tables named 2008 to 2014 are copies of the one of 2015 (the register of 26 February 2015), the only one published.
    The real yearly tables differ for some codes.
NOT VERIFIED, because no public page describes the folder on the research machine; all of it is inferred from papers' code:
  that n_ means a number and c_ text; the blank between code and text in _kt; the digits of steps that no paper's code shows; that _e_..._k equals the
  Danish _k; the name fsp1e in uddan_2008_audd (two papers) against afsp1e in later years (two others). The months are those of today
  (PRIA) or of 2015 (PRIA_2015); the years between are not published.
LEFT OUT: the English texts of niveau, fag, type and of the finer main areas, because Statistics Denmark publishes none (level and field are ISCED
  and English anyway). The names of the main areas are those of StatBank's table HFUDD11; it has none for 05, 15, 25, 29 and 39, which carry the code alone.
"""
import argparse, csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "education")
PLACED = {1199: 1198, 3080: 7103, 3248: 4272, 3304: 5700, 3342: 8135, 3379: 7081, 6033: 8081}     # STYLISED: Datamark's code: the code of 2015 whose row it gets
AREAS = {  # table name: column of the main tables, digits at step 2, 3, ... of L1L2, L1L3, ...
    "HOVED": ("HOVEDOMRAADE_DETALJERET", (8, 6, 4, 2)), "FAG": ("FAGOMRAADE_UNDER", (6, 4, 2)), "TYPE": ("UDDANNELSESTYPE_UNDER", (4, 2)),
    "NIVEAU": ("UDDANNELSESNIVEAU", (2,)), "LEVEL": ("ISCED_P", (3, 2, 1)), "FIELD": ("ISCED_F", (4, 3, 2))}
OLDER = (8, 6, 4, 2)                        # digits at step 2 to 5 of AFSP1E and FSP1E
TEXT_FILES = {"HOVED": ("Disced_hovedomraade_detaljeret", "Disced_hovedomraade_under", "Disced_hovedomraade_mellem", "Disced_hovedomraade_over"),
              "FAG": ("Disced_fagomraade_under", "Disced_fagomraade_mellem", "Disced_fagomraade_over"),
              "TYPE": ("Disced_uddannelsestype_under", "Disced_uddannelsestype_over"), "NIVEAU": ("Disced_uddannelsesniveau",),
              "LEVEL": ("Isced2011_sub_category", "Isced2011_category", "Isced2011_level"),
              "FIELD": ("Isced2011_detailed_field", "Isced2011_narrow_field", "Isced2011_broad_field")}
YEARS = range(2008, 2016)

# The tables that are made: those that the code of at least one paper that is not held out names, as a file or as a SAS format, and that
# Statistics Denmark's files can fill. The papers beside them are for the reader; the list was made by a search of all packages' code.
SHIPPED = {
    "audd_pria_l1lx_k": "andersen2026app brenoe2020 daysal2025 daysal2026 dustmann2024app epper2020 fluchtmann2024 humlum2025 humlum2026 jensen2025",
    "audd_audd_l1l1_kt": "humlum2025 kleven2021 kleven2025", "audd_audd_l1l1_t": "humlum2025",
    "audd_hoved_l1l2_k": "dustmann2024app", "audd_hoved_l1l4_k": "kleven2021", "audd_hoved_l1l5_k": "fadlon2026 humlum2025 humlum2026 kleven2021 kleven2025",
    "audd_hoved_l1l5_kt": "kleven2025", "audd_hoved_l4l4_kt": "kleven2021", "audd_hoved_l5l5_kt": "kleven2021",
    "audd_hoved_e_l1l5_k": "humlum2025", "audd_hoved_e_l1l5_kt": "humlum2025", "audd2018_hoved_l1l4_k": "epper2020", "audd2024_hoved_l1l5_k": "humlum2026",
    "audd_niveau_l1l2_k": "jorgensen2024 kleven2021", "audd_niveau_l2l2_kt": "kleven2021", "audd_niveau_e_l1l2_k": "humlum2025",
    "audd_fag_l1l3_k": "jorgensen2024 kleven2021", "audd_fag_l1l4_k": "kleven2021 kleven2025", "audd_fag_l1l4_kt": "kleven2025", "audd_fag_l3l3_kt": "kleven2021",
    "audd_fag_e_l1l4_k": "almar2026", "audd_type_l1l3_k": "humlum2025",
    "audd_level_l1l2_k": "fluchtmann2024", "audd_level_l1l3_k": "fluchtmann2024", "audd_level_l1l4_k": "brenoe2020 fluchtmann2024",
    "audd_level_l1l4_kt": "brenoe2020", "audd_level_l1l4_t": "fluchtmann2024",
    "audd_field_l1l2_k": "fluchtmann2024", "audd_field_l1l3_k": "almar2026 fluchtmann2024", "audd_field_l1l4_k": "brenoe2020 fluchtmann2024",
    "audd_field_l1l4_kt": "brenoe2020 fluchtmann2024",
    "udd_udd_l1l1_kt": "kleven2021", "udd_udd_l1l1_t": "humlum2025", "udd_prio_l1lx_k": "brenoe2020",
    "udd_hoved_l1l4_k": "kleven2021", "udd_hoved_l1l5_k": "foged2024 foged2024jole hasager2024", "udd_hoved_l4l4_kt": "kleven2021",
    "udd_hoved_e_l1l5_k": "humlum2025 humlum2026", "udd_hoved_e_l1l5_kt": "humlum2025 humlum2026",
    "udd_type_l1l3_k": "brenoe2020", "udd_level_l1l3_k": "brenoe2020", "udd_level_l1l4_k": "brenoe2020", "udd_level_l1l4_kt": "brenoe2020",
    "udd_field_l1l2_k": "brenoe2020", "udd_field_l1l3_k": "brenoe2020", "udd_field_l1l4_k": "brenoe2020", "udd_field_l1l4_kt": "brenoe2020",
    **{f"audd{y}_l1l5_k": "andersen2023 andersen2024" + {2010: " daysal2026", 2011: " andersen2024restat crawley2023 faccini2026", 2015: " bargain2024 kleven2019 sogaard2019"}.get(y, "") for y in YEARS},
    "audd2008_l1l5_kt": "altindag2024", "audd2015_l1l2_k": "kleven2019 ronchi2026 vonessen2023", "audd2015_l1l2_kt": "epper2020",
    "audd2015_l1l3_k": "kleven2019", "audd2015_l1l4_k": "kleven2019", "audd2015_l1l5_t": "crawley2023",
    "udd2011_l1l2_k": "daysal2022", "udd2015_l1l2_k": "fluchtmann2024", "udd2015_l1l3_k": "sogaard2019", "udd2015_l1l5_k": "sogaard2019",
    "isced_audd_afsp4d_k": "dahl2024",
}
WIDE = {"uddan_2008_audd": "blundell2026 hjort2017 rossinslater2020", "uddan_2011_audd": "daysal2022 kreiner2020", "uddan_2014_audd": "hansen2024jole vonessen2023",
        "uddan_2015_audd": "hansen2025", "uddan_2011_udd": "daysal2022", "uddan_2014_udd": "hansen2024jole"}
MAIN = ("audd_klassifikation", "udd_klassifikation", "education_texts", "audd_versions")
NUMBERS = {"AUDD", "UDD", "PRIA", "KOMP", "PRIA_2015", "MARK", "PRIO", "OMR", "MINI", "TP", "L", "UNDERVISNINGSSPROG", "YEAR", "pria"}       # every other column is text; start: n_ or c_


# ------------------------------------------------------------------ from the main tables to any other table

def read(folder, name):
    with open(os.path.join(folder, "csv", name + ".csv"), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class Tables:
    """The main tables, and table(name) for the rows of any small or wide table made from them."""
    def __init__(self, audd, udd, texts, versions):
        self.main = {"AUDD": audd, "UDD": udd}
        self.text = {(r["SYSTEM"], r["CODE"]): r["TEXT"] for r in texts}
        self.english = {(r["SYSTEM"], r["CODE"]): r["ENGLISH"] for r in texts}
        self.versions = versions

    def table(self, name):
        """(columns, rows) of a table by its name, with or without n_ or c_; stops if there is no such table."""
        name = name.lower()
        if m := re.fullmatch(r"uddan_(20\d\d)_(audd|udd)", name):
            return self.wide(int(m[1]), m[2])
        m = re.fullmatch(r"([nc])_(\w+)", name)
        if not m:
            sys.exit(f"{name}: a table's name begins with n_ (start is a number) or c_ (start is text), or is uddan_<year>_audd")
        col = m[2].upper()
        rows, digits = self.values(col)
        if m[1] == "c":
            rows = [(f"{int(k):0{digits}d}", v) for k, v in rows]
        else:
            rows = [(str(int(k)), v) for k, v in rows]
        return ["start", col], sorted(rows, key=lambda r: int(r[0]))

    def values(self, col):
        """The pairs code, value of the table with this column name, and the number of characters of the code."""
        if col == "ISCED_AUDD_AFSP4D_K":                       # ISCED 1997 level and destination: the first two characters of AFSP4E
            return [(r["AUDD"], r["AFSP4E"][:2]) for r in self.main["AUDD"] if r["AFSP4E"]], 4
        m = re.fullmatch(r"(AUDD|UDD)(20\d\d)?(?:_(HOVED|FAG|TYPE|NIVEAU|LEVEL|FIELD|PRIA|PRIO|AUDD|UDD))?(_E)?_L(\d)L([\dX])_(K|T|KT)", col)
        if not m:
            sys.exit(f"{col}: not a name of a table that can be made here (see THE NAMES at the top of this script)")
        key, year, area, english, lo, hi, kind = m.groups()
        no = lambda why: sys.exit(f"{col}: {why}")
        say = lambda code, words: {"K": code, "T": words, "KT": f"{code} {words}".strip()}[kind]
        rows = self.main[key]
        if area in ("PRIA", "PRIO"):                           # months: a number, given as text
            if (key, area) not in (("AUDD", "PRIA"), ("UDD", "PRIO")) or (lo, hi, kind) != ("1", "X", "K") or year or english:
                no("months are audd_pria_l1lx_k and udd_prio_l1lx_k")
            return [(r[key], r[area]) for r in rows], 4
        if area in ("AUDD", "UDD"):                            # titles
            if area != key or (lo, hi) != ("1", "1") or year or english:
                no("titles are audd_audd_l1l1_ and udd_udd_l1l1_ with k, t or kt")
            return [(r[key], say(f"{int(r[key]):04d}", r["ATEXT" if key == "AUDD" else "TEXT"])) for r in rows], 4
        if area is None:                                       # the older classification
            column = "AFSP1E" if key == "AUDD" else "FSP1E"
            if not year or int(year) not in YEARS or english or not (hi.isdigit() and 2 <= int(hi) <= 5) or lo not in ("1", hi):
                no("the older classification has the years 2008 to 2015 and the steps l1l2 to l1l5, or l2l2 to l5l5")
            system, width = column, OLDER[int(hi) - 2]
            pairs = [(r[key], r[column][:width]) for r in rows if r[column]]
        else:
            system = area
            column, steps = AREAS[area]
            if not hi.isdigit() or not 2 <= int(hi) <= len(steps) + 1 or lo not in ("1", hi):
                no(f"{area} has the steps l1l2 to l1l{len(steps) + 1}, or l2l2 to l{len(steps) + 1}l{len(steps) + 1}")
            width = steps[int(hi) - 2]
            pairs = [(r[key], r[column][:width]) for r in rows]
            if year:
                pairs = [(r["AUDD"], r[column][:width]) for r in self.versions if r["YEAR"] == year] if (key, area) == ("AUDD", "HOVED") else []
                if not pairs:
                    no("only the main area (audd<year>_hoved) of 2018 and 2024 is here")
        if english and system not in ("LEVEL", "FIELD") and kind != "K" and not (area == "HOVED" and width == 2):
            no("Statistics Denmark publishes no English text for it")
        words = self.english if english else self.text
        if lo != "1":                                          # from the group's own code to its text
            return [(c, say(c, words[s, c])) for s, c in self.text if s == system and len(c) == width and c.isdigit()], width
        return [(k, say(v, words[system, v]) if kind != "K" else v) for k, v in pairs], 4

    def wide(self, year, kind):
        """uddan_<year>_audd and _udd: the older classification in one table."""
        if year not in YEARS:
            sys.exit(f"uddan_{year}_{kind}: the older classification has the years 2008 to 2015")
        key, title, code = ("AUDD", "ATEXT", "AFSP1E") if kind == "audd" else ("UDD", "TEXT", "FSP1E")
        head = ["audd", "atext", "pria", "fsp1e" if year == 2008 else "afsp1e", "apubl1"] if kind == "audd" else ["udd", "text", "fsp1e", "publ1"]
        rows = []
        for r in self.main[key]:
            c = r[code]
            if c:
                rows.append([f"{int(r[key]):04d}", r[title], *([r["PRIA_2015"]] if kind == "audd" else []), c, self.text[code, c]]
                            + [x for w in (6, 4, 2) for x in (c[:w], self.text[code, c[:w]])])
        return head + ["u1", "u1tekst", "m1", "m1tekst", "h1", "h1tekst"], rows


def write(folder, name, columns, rows, stata=True):
    """One table as CSV and, with pandas, as a Stata file of version 118."""
    os.makedirs(os.path.join(folder, "csv"), exist_ok=True)
    with open(os.path.join(folder, "csv", name + ".csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(columns)
        w.writerows(rows)
    if not stata:
        return
    import datetime
    import pandas as pd
    df = pd.DataFrame(rows, columns=columns, dtype=str)
    for c in columns:
        if c in NUMBERS or c == "start" and name.startswith("n_"):
            x = pd.to_numeric(df[c].where(df[c] != "", None))
            df[c] = x.astype("float64") if x.isna().any() else pd.to_numeric(x.astype("int64"), downcast="integer")
    os.makedirs(os.path.join(folder, "stata"), exist_ok=True)
    df.to_stata(os.path.join(folder, "stata", name + ".dta"), write_index=False, version=118, data_label="Education codes. Source: Statistics Denmark, own processing",
                time_stamp=datetime.datetime(2026, 1, 1))       # a fixed stamp: the same input gives the same bytes


SAS = """/* education_formats.sas: the small education tables as SAS formats, one catalogue. Made by education_tables.py.
   NOT RUN IN SAS: nobody has submitted this program yet. Base SAS only.
   Source of codes and texts: Statistics Denmark, https://www.dst.dk/da/Statistik/dokumentation/metode/uddannelsesregistret, own processing.
   Fill in the two folders, submit the file. Then for example  level = put(hfaudd, audd_hoved_l1l5_k.);  a code stored as text of
   four characters takes the same name with a dollar sign:  put(hfaudd, $audd_hoved_l1l5_k.) */
%let edu_csv = C:\\datamark\\education\\csv;     /* the folder csv of the education tables */
%let edu_lib = C:\\datamark\\sas;               /* an existing folder for the catalogue */
libname edu "&edu_lib";
options fmtsearch=(edu.disced work library);

%macro edu_format(t);
data work._edu_n;
  infile "&edu_csv/n_&t..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length fmtname $32 type $1 start 8 label ${width};
  retain fmtname "&t" type 'N';
  input start label $;
run;
proc format library=edu.disced cntlin=work._edu_n; run;
data work._edu_c;
  infile "&edu_csv/c_&t..csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length fmtname $32 type $1 start $4 label ${width};
  retain fmtname "&t" type 'C';
  input start $ label $;
run;
proc format library=edu.disced cntlin=work._edu_c; run;
%mend;

{calls}
"""


# ------------------------------------------------------------------ from Statistics Denmark's files to the main tables

def main_tables():
    """The four main tables as (columns, rows), from sandbox/education."""
    files = json.load(open(os.path.join(SRC, "sources.json"), encoding="utf-8"))["files"]

    def rows(name, sep=","):
        raw = open(os.path.join(SRC, name), "rb").read().decode(files[name]["encoding"]).lstrip("\ufeff")
        return list(csv.DictReader(raw.splitlines(), delimiter=sep))

    codes, titles = rows("Audd_klassifikation.csv"), {int(r["AUDD"]): r for r in rows("audd.csv")}
    old = rows("uddannelsesregister.csv")
    old_a, old_u = {int(r["AUDD"]): r for r in old}, {int(r["UDD"]): r for r in old}
    groups = [c for c, _ in AREAS.values()]
    pad = lambda r: [r[c].zfill(w[0]) for c, w in AREAS.values()]
    clean = lambda s: (s or "").strip()
    a = []
    for r in codes:
        k = int(r["AUDD"])
        o = old_a.get(PLACED.get(k, k))
        assert k not in PLACED or k not in old_a, f"{k} is in the register of 2015: nothing to place"
        a.append([str(k), clean(titles[k]["ATEXT"]), clean(titles[k]["ENGELSK"]), r["PRIA"], r["KOMP"], *pad(r), *([o["AFSP1E"], o["AFSP4E"], str(int(o["PRIA"]))] if o else ["", "", ""]), str(int(k in PLACED))])
    audd = (["AUDD", "ATEXT", "ENGELSK", "PRIA", "KOMP", *groups, "AFSP1E", "AFSP4E", "PRIA_2015", "MARK"], a)
    titles = {int(r["UDD"]): r for r in rows("udd.csv")}
    rest = ["OMR", "MINI", "TP", "L", "UNDERVISNINGSSPROG"]
    udd = (["UDD", "TEXT", "ENGELSK", "PRIO", *groups, *rest, "FSP1E"],
           [[str(k := int(r["UDD"])), clean(titles[k]["TEXT"]), clean(titles[k]["ENGELSK"]), r["PRIO"], *pad(r), *(r[c] for c in rest), old_u[k]["FSP1E"] if k in old_u else ""] for r in rows("Udd_klassifikation.csv")])
    # the English names of the main areas, from StatBank: "H10 Primary education"
    names = next(v for v in json.load(open(os.path.join(SRC, "hfudd11_en.json"), encoding="utf-8"))["variables"] if v["id"] == "HFUDD")["values"]
    english = {v["id"][1:]: v["text"].split(" ", 1)[1] for v in names if len(v["id"]) == 3 and v["id"] != "TOT"}
    t = {}
    for system, parts in TEXT_FILES.items():
        for name, width in zip(parts, AREAS[system][1]):
            for r in rows(name + ".csv"):
                code, text, *_ = r.values()
                code, text = code.zfill(width), clean(text)
                t[system, code] = (text, text if system in ("LEVEL", "FIELD") else english.get(code, "") if system == "HOVED" else "")
    for name, width in (("Fsp1h", 2), ("Fsp1m", 4), ("Fsp1u", 6)):
        for r in rows(name + ".csv"):
            code, text = r.values()
            for system in ("AFSP1E", "FSP1E"):
                t[system, code.zfill(width)] = (clean(text), "")
    for r in old:                                              # qualifications and programmes have texts of their own at eight digits
        t["AFSP1E", r["AFSP1E"]], t["FSP1E", r["FSP1E"]] = (clean(r["APUBL1"]), ""), (clean(r["PUBL1"]), "")
    for r in rows("ISCED1997_d.csv"):
        t["ISCED97", r["FSP4D"]] = (clean(r["DTEKST"]), clean(r["DTEKST"]))
    texts = (["SYSTEM", "CODE", "TEXT", "ENGLISH"], [[*k, *t[k]] for k in sorted(t)])
    v = []
    for year in ("2018", "2024"):
        area = None
        for r in rows(f"disced15_{year}.csv", ";"):            # a tree: the education codes (step 5) stand under their 8-digit main area (step 4)
            if r["NIVEAU"] == "4":
                area = r["KODE"]
            elif r["NIVEAU"] == "5":
                v.append([year, str(int(r["KODE"])), area])
    return audd, udd, texts, (["YEAR", "AUDD", "HOVEDOMRAADE_DETALJERET"], sorted(v, key=lambda r: (r[0], int(r[1]))))


def build(folder):
    """Everything that is shipped, into folder/csv and folder/stata; returns the names."""
    main = main_tables()
    for name, (columns, rows) in zip(MAIN, main):
        write(folder, name, columns, rows)
    T = Tables(*([dict(zip(columns, r)) for r in rows] for columns, rows in main))
    names = [f"{p}_{n}" for n in SHIPPED for p in "nc"] + list(WIDE)
    width = 1
    for name in names:
        columns, rows = T.table(name)
        write(folder, name, columns, rows)
        if name.startswith("n_"):
            width = max(width, max(len(v.encode()) for _, v in rows))
    with open(os.path.join(folder, "education_formats.sas"), "w", encoding="ascii", newline="\n") as fh:
        fh.write(SAS.replace("{width}", str(width)).replace("{calls}", "\n".join(f"%edu_format({n})" for n in SHIPPED)))
    return [*MAIN, *names]


def main():
    a = argparse.ArgumentParser(description="Lookup tables for the Danish education codes; the top of this script says what they are.")
    s = a.add_subparsers(dest="what", required=True)
    m = s.add_parser("make", help="make other tables from the main tables")
    m.add_argument("tables", nargs="+")
    m.add_argument("--folder", default=HERE)
    s.add_parser("all", help="everything, in the repository").add_argument("out")
    o = a.parse_args()
    if o.what == "all":
        if os.path.isdir(o.out) and [f for f in os.listdir(o.out) if not f.startswith(".")]:
            sys.exit(f"{o.out} is not empty")
        print(len(build(o.out)), "tables in", o.out)
        return
    T = Tables(*(read(o.folder, n) for n in MAIN))
    try:
        import pandas                                          # noqa: F401
        stata = True
    except ImportError:
        stata = False
        print("pandas is not installed: CSV files only")
    for name in o.tables:
        write(o.folder, name.lower(), *T.table(name), stata=stata)
        print(name.lower(), "made")


if __name__ == "__main__":
    main()
