"""Download what the psychiatric register (PSYK_ADM, PSYK_DIAG, PSYK_PERS; psychiatry_register.py) is built on, into psychiatry.json.

Danish Health Data Authority (Sundhedsdatastyrelsen):
- KEY_FIGURES, a PDF of October 2020, tables 7 and 8 (psychiatric patients, stays of 12 hours or more, shorter stays and visits, by year 2009 to 2018, adults and children),
  33 (stays by length), 36 (patients and stays by age, 2018), 37 and 38 (by 12 groups of diagnosis, 2018). A dash stands for fewer than 10 people and is stored as 5.
- TEN_YEARS, a workbook of 2026: people with a contact for one of ten kinds of diagnosis in ten years, and first contacts in ten years, children and adults, 2018.
Statistics Denmark: StatBank AMBU002 (outpatients in psychiatry by number of visits, 2021; by sex and age, 2023: the years with the fewest hidden cells) and INDL002 (inpatients in
psychiatry by number of admissions, 2019); the rows of DRGPSYK_HEL and DRGPSYK_AMB, one per inpatient contact and per visit, from the list of research registers.
Eurostat, Denmark: hlth_co_disch1 (discharges with a diagnosis in chapter F by sex and age, 2016), hlth_co_inpst (average stay by diagnosis, 2016).

What check_psychiatry_births.py tests with is NOT stored and not fetched here: patients by region, first contacts of 2016, the ten-year numbers by sex and region, people who are outpatients
in psychiatry and in somatic care in one year, and people living with schizophrenia in RUKS.

TERMS, read 27 December 2026. Danish Health Data Authority: reuse with the source named (https://www.esundhed.dk/Anvendelsesvilkaar; it names the authority's websites and
publications, not the newer site of TEN_YEARS by name). Statistics Denmark: CC BY 4.0 (https://www.dst.dk/en/presse/kildeangivelse). Eurostat: reuse with the source named
(https://ec.europa.eu/eurostat/help/copyright-notice). The numbers are changed here: scaled, added up and turned into shares, and none of the sources is responsible for the result.

Needs pdftotext and openpyxl. Run: python3 sandbox/fetch_psychiatry.py"""
import datetime, io, json, os, re, subprocess, tempfile, urllib.parse
from collections import defaultdict
import openpyxl
from fetch_calibration import data, info
import fetch_dst_variables as LISTS
import fetch_patients as FP

HERE = os.path.dirname(os.path.abspath(__file__))
KEY_FIGURES = "https://cdn.sundhedsdatastyrelsen.dk/sundhedsdatastyrelsen/media/16250/Udvalgte%20noegletal%20for%20sygehusvaesenet%20og%20praksisomraadet%202009_2018%20(PDF).pdf"
TEN_YEARS = "https://cdn1.gopublic.dk/sundhedsdatastyrelsen/Media/639268744150118031/praevalens-og-incidensopgoerelser-af-psykiatriske-diagnoser_2026.XLSX"
LIST = "https://www.dst.dk/extranet/ForskningVariabellister/Datasaetlister/"
ROWS = {"inpatients": LIST + "DRGPSYK_HEL%20-%20Landspatientregistret%20psykiatri%20takster%20%E2%80%93%20Station%C3%A6re%20patienter.html",
        "visits": LIST + "DRGPSYK_AMB%20-%20Landspatientregistret%20psykiatri%20takster%20%E2%80%93%20Ambulante%20patienter.html"}
GROUPS = ["F0", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F99", "other"]       # the 12 rows of tables 37 and 38, in their order
KINDS = {"Adfærdsforstyrrelse": "conduct", "ADHD/ADD": "ADHD", "Affektiv lidelse": "F3", "Angst": "anxiety", "Autismespektrumforstyrrelser": "autism", "Mental retardering": "F7", "OCD": "OCD",
         "Skizofreni og psykotiske lidelser": "F2", "Spiseforstyrrelse": "F50", "Svær belastningsreaktion": "stress", "Alle": "any"}
VISITS, STAYS = ["OP01", "OP02", "OP03", "OP45", "OP69", "OPOVER10"], ["IND01", "IND02", "IND35", "INDOVER6"]


def numbers(line):
    """The numbers of a line of the PDF, Danish thousands; a dash is a hidden small number."""
    return [5 if x == "-" else int(x.replace(".", "")) for x in re.findall(r"(?<![\w.,/-])(?:\d{1,3}(?:\.\d{3})+|\d+|-)(?![\w.,/-])", line)]


def key_figures():
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "k.pdf"), "wb").write(FP.get(KEY_FIGURES))
        subprocess.run(["pdftotext", "-layout", os.path.join(d, "k.pdf"), os.path.join(d, "k.txt")], check=True)
        text = open(os.path.join(d, "k.txt"), encoding="utf-8").read()

    def lines(n):
        """The lines of a table: its page is the last place that names it."""
        page = text[text.rindex(f"Tabel {n}. "):]
        return page[:page.index("Kilde:")].split("\n")

    def row(n, words, count, skip=0):
        """The first line of the table that begins with the words and has this many numbers."""
        hit = [v for l in lines(n) if l.strip().startswith(words) for v in [numbers(l[len(l) - len(l.lstrip()) + len(words):])] if len(v) == count]
        return hit[skip]
    years = [str(y) for y in range(2009, 2019)]
    out = {}
    for who, n in (("adult", "7"), ("child", "8")):
        out[who] = {k: dict(zip(years, row(n, w, 10))) for k, w in (("inpatients", "Antal patienter indlagt"), ("stays", "Antal indlæggelser"), ("outpatients", "Antal patienter med ambulant ophold"), ("visits", "Antal ambulante ophold"))}
    length = [numbers(l[l.index(w) + len(w):]) for w in ("12-23 timer", "24-47 timer", "≥48 timer") for l in lines("33") if w in l]
    assert len(length) == 18 and all(len(v) == 10 for v in length), "table 33 has another form"
    whole = [length[5], length[11], length[17]]                              # the last of the six blocks is Denmark
    assert all(sum(length[6 * k + j][-1] for j in range(5)) == whole[k][-1] for k in range(3)), "table 33: the regions do not add up"
    ages = {}
    for w in ("0-18 år", "19-39 år", "40-64 år", "65-74 år", "75-84 år", "85+ år", "I alt"):
        ages[w[:-3] if w != "I alt" else "all"] = dict(zip(("inpatients", "stays", "outpatients", "visits", "patients"), row("36", w, 5)))
    groups = {}
    for who, n in (("adult", "37"), ("child", "38")):
        rows = [v for l in lines(n)[2:] for v in [numbers(re.sub(r"[^\d.\s-]|(?<=\w)-", " ", l))] if len(v) == 5]
        assert len(rows) == 13, f"table {n}: {len(rows)} rows"
        groups[who] = {g: dict(zip(("inpatients", "stays", "outpatients", "visits", "patients"), v)) for g, v in zip(GROUPS, rows)}
        assert abs(rows[-1][2] - out[who]["outpatients"]["2018"]) <= 10 and abs(rows[-1][1] - out[who]["stays"]["2018"]) <= 10, f"table {n} is not the 2018 of the table by year"
    return out, dict(zip(("under a day", "one night", "more"), (v[-1] for v in whole))), ages, groups


def ten_years():
    """measure -> children or adults -> kind of diagnosis -> people, 2018."""
    book = openpyxl.load_workbook(io.BytesIO(FP.get(TEN_YEARS)), read_only=True, data_only=True)
    out = {}
    for sheet, name in (("Data - prævalens", "contact"), ("Data - incidens", "first")):
        out[name] = {"child": {}, "adult": {}}
        for f, y, who, kind, n in ((*r, None, None, None, None, None)[:5] for r in book[sheet].iter_rows(values_only=True)):
            if f == "Aldersgruppe" and str(y) == "2018" and who in ("Børn og unge", "Voksne"):
                out[name]["child" if who == "Børn og unge" else "adult"][KINDS[kind]] = int(n)
        assert all(len(v) == 11 for v in out[name].values()), f"{sheet} has another form"
    return out


def main():
    by_year, length, ages, groups = key_figures()
    rows = {}
    for k, a in ROWS.items():
        rows[k] = {}
        for r in re.findall(r"<tr[^>]*>(.*?)</tr>", LISTS.get(urllib.parse.unquote(a)) if "%E2%80%93" not in a else FP.get(a).decode("latin-1"), re.S):
            c = LISTS.cells(r)
            m = next((x for x in c if re.fullmatch(r"DRGPSYK_(HEL|AMB)\d{4}", x)), None)
            if m and 2008 <= int(m[-4:]) <= 2018:
                rows[k][m[-4:]] = int(c[-2].replace(".", ""))
        assert len(rows[k]) == 11, f"{a}: {rows[k]}"
    psyk = {"BOPREG": "000", "SYGEHUSVÆSEN": "PSYK"}
    visits = {r["SYGOPHOLD"]: int(r["n"]) for r in data("AMBU002", **psyk, SYGOPHOLD=VISITS, ALDER="TOT", **{"KØN": "00"}, Tid="2021")}
    stays = {r["INDLÆGGELSE"]: int(r["n"]) for r in data("INDL002", **psyk, INDLÆGGELSE=STAYS, ALDER="TOT", **{"KØN": "00"}, Tid="2019")}
    sexes, hidden = defaultdict(lambda: [0, 0]), 0
    for r in data("AMBU002", **psyk, SYGOPHOLD=VISITS, ALDER=["1-17", "18-39", "40-64", "65-74", "75-84", "85-"], **{"KØN": ["M", "K"]}, Tid="2023"):
        hidden += r["n"] is None
        sexes[r["ALDER"]]["MK".index(r["KØN"])] += int(r["n"] or 0)
    assert hidden == 0, f"AMBU002 2023: {hidden} hidden cells"
    discharges = {"1": {}, "2": {}}
    for s, k in (("M", "1"), ("F", "2")):
        FP.YEARS = ["2016"]
        for r in FP.eurostat("hlth_co_disch1", icd10="F", sex=s):
            if r["age"][:1] == "Y" and r["indic_he" if "indic_he" in r else "unit"] is not None:
                discharges[k][r["age"]] = int(r["n"])
    nights = {r["icd10"]: r["n"] for l in ("F00-F03", "F10", "F11-F19", "F20-F29", "F30-F39", "F_OTH") for r in FP.eurostat("hlth_co_inpst", icd10=l, sex="T", age="TOTAL") if r.get("indic_he") == "ALOS"}
    assert len(nights) == 6 and all(len(v) >= 20 for v in discharges.values()), "Eurostat has another form"
    ten = ten_years()
    today = datetime.date.today().isoformat()
    note = lambda name, address, terms, use: {"name": name, "address": address, "terms": terms, "retrieved": today, "used_for": use}
    sources = [note("Danish Health Data Authority, Udvalgte nøgletal for sygehusvæsenet og praksisområdet 2009-2018, tables 7, 8, 33, 36, 37, 38", KEY_FIGURES, FP.SDS_TERMS, "patients, stays and visits"),
               note("Danish Health Data Authority, psychiatric diagnoses 2016 to 2025", TEN_YEARS, FP.SDS_TERMS, "first contacts and contacts in ten years by diagnosis, 2018"),
               note(f"StatBank AMBU002: {info('AMBU002')['text']}", FP.STATBANK + "AMBU002", FP.DST_TERMS, "visits per patient (2021), sex by age (2023)"),
               note(f"StatBank INDL002: {info('INDL002')['text']}", FP.STATBANK + "INDL002", FP.DST_TERMS, "stays per patient (2019)"),
               note("Statistics Denmark, research registers: rows of DRGPSYK_HEL", ROWS["inpatients"], FP.DST_TERMS, "inpatient contacts a year"),
               note("Statistics Denmark, research registers: rows of DRGPSYK_AMB", ROWS["visits"], FP.DST_TERMS, "the level of 2008 against 2009"),
               note("Eurostat hlth_co_disch1, Denmark, chapter F", "https://ec.europa.eu/eurostat/databrowser/view/hlth_co_disch1", FP.EU_TERMS, "inpatients by sex and age, 2016"),
               note("Eurostat hlth_co_inpst, Denmark, chapter F", "https://ec.europa.eu/eurostat/databrowser/view/hlth_co_inpst", FP.EU_TERMS, "average stay by diagnosis, 2016")]
    J = {"retrieved": today, "years": [2008, 2018], "sources": sources, "by_year": by_year, "stays_by_length": length, "by_age": ages, "by_group": groups, "ten_years": ten, "rows": rows,
         "visits_per_patient": [visits[k] for k in VISITS], "stays_per_patient": [stays[k] for k in STAYS], "sex_by_age": dict(sexes), "discharges": discharges, "nights": nights}
    with open(os.path.join(HERE, "psychiatry.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(J, fh, ensure_ascii=False, indent=0)
    print(json.dumps({k: J[k] for k in ("stays_by_length", "visits_per_patient", "stays_per_patient", "sex_by_age", "nights", "rows")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
