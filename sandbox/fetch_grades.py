"""Download what the register of school grades (UDFK, grades_register.py) is built on, into grades.json.

- Code lists: the value sets on Statistics Denmark's documentation pages (TIMES).
- Mean grades by exam: the Ministry of Children and Education's table notes. The table for 2018/2019 to 2023/2024 is read
  from the web page; the older figures come from four PDF files and are copied below by hand with their address.
- The rules on exams, teacher's assessments and the pandemic: the executive orders in RULES (read, not copied).
- The spread of pupils' average grade in Danish and mathematics: StatBank table STATUSU7.
Run: python3 sandbox/fetch_grades.py"""
import datetime, html, json, os, re, urllib.request
from fetch_calibration import CTX, data, info
from fetch_more import value_set

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = "uddannelsesdata/karakterer--fag-i-grundskolen/"
CODES = {"FAGDISCIPLIN": "fagdisciplin", "GRUNDSKOLEFAG": "grundskolefag", "GRUNDSKOLEKARAKTER": "grundskolekarakter", "GRUNDSKOLENIVEAU": "grundskoleniveau",
         "KLASSETYPE": "klassetype", "KLTRIN": "kltrin", "OPR_KARAKTER": "opr-karakter", "PRIVATISTER": "privatister", "PROEVEART": "proeveart",
         "PROEVEFORM": "proeveform", "SKALA": "skala", "SKOLEAAR": "skoleaar"}
NEWS = "https://uvm.dk/aktuelt/nyheder/2024/september/240919resultatet-fra-proeverne-i-grundskolen-i-skoleaaret-2023-2024-er-nu-offentliggjort/"
N2015 = "https://stil.dk/media/zn2i23jc/151109-notat-om-grundskolekarakterne.pdf"
N2018 = "https://web.archive.org/web/20230812011144/https://www.uvm.dk/-/media/filer/uvm/stat/pdf18/181025-tabelnotat-karakterer-fra-folkeskolens-afgangseksamen-2017-2018.pdf"
N2019 = "https://uvm.dk/media/y2ppzb1z/190920-resultatnotat-grundskolekarakterer.pdf"
N2024 = "https://uvm.dk/media/uewjfw0p/241211-slutevaluering-af-den-faelles-proeve-i-fysik-kemi-biologi-og-geografi.pdf"   # table 6: the old physics and chemistry exam in 2016
RULES = {   # executive orders on the exams: which marks and exams there are
    "749/2009": "https://www.retsinformation.dk/api/pdf/126049", "918/2010 (last with a mark for neatness, in force to July 2012)": "https://www.retsinformation.dk/api/pdf/132895",
    "756/2012": "https://www.retsinformation.dk/api/pdf/142723", "402/2022 (pandemic)": "https://www.retsinformation.dk/api/pdf/230058"}
JOINT = "Fællesprøve i fysik/kemi, biologi og geografi"

# exam -> {year the school year ends: mean grade}. The exam is "subject|discipline" in the words of DST's value sets.
row = lambda y, *v: dict(zip(range(y, y + len(v)), v))
OLD = {   # 2011 to 2015: N2015, table 3 (it calls the two mathematics papers færdigheder and problemløsning); 2016 to 2018: N2019, table 2
    "Dansk|Læsning": row(2011, 6.0, 6.5, 6.5, 6.4, 6.4, 6.8, 6.5, 6.0),
    "Dansk|Mundtlig": row(2011, 7.3, 7.4, 7.6, 7.7, 7.9, 8.0, 8.0, 7.9),
    "Dansk|Retskrivning": row(2011, 6.2, 6.5, 6.5, 6.2, 7.2, 7.1, 7.1, 6.7),
    "Dansk|Skriftlig": row(2011, 6.3, 6.3, 6.4, 6.6, 6.6, 6.5, 6.4, 6.3),
    "Engelsk|Mundtlig": row(2011, 7.2, 7.4, 7.6, 7.7, 7.8, 7.9, 7.9, 8.0),
    "Fysik/kemi|Praktisk/mundtlig": row(2011, 6.1, 6.3, 6.4, 6.6, 6.8, 6.8),
    "Matematik|Med hjælpemidler": row(2011, 6.0, 6.3, 6.2, 6.3, 7.0, 6.8, 6.7, 7.0),
    "Matematik|Uden hjælpemidler": row(2011, 6.7, 7.0, 7.1, 6.8, 7.3, 7.1, 7.0, 7.0),
    JOINT + "|Praktisk/mundtlig": row(2017, 7.4, 7.4),
}
DRAWN = {   # N2019, table 3: exams chosen by draw, 2016 to 2019
    "Biologi|Skriftlig": row(2016, 6.7, 6.7, 6.0, 6.1), "Fysik/kemi|Skriftlig": row(2016, 6.9, 6.4, 5.8, 5.9), "Geografi|Skriftlig": row(2016, 6.4, 6.5, 5.6, 5.7),
    "Idræt|Praktisk/mundtlig": row(2016, 7.8, 7.8, 7.7, 7.8), "Matematik|Mundtlig": row(2016, 7.2, 7.2, 7.3, 7.2),
    "Engelsk|Skriftlig": row(2016, 7.2, 7.3, 7.3, 7.3), "Fransk|Mundtlig": row(2016, 6.9, 7.1, 6.3, 6.3), "Fransk|Skriftlig": row(2016, 6.5, 6.8, 6.1, 6.3),
    "Historie|Mundtlig": row(2016, 7.8, 7.8, 7.7, 7.8), "Kristendomskundskab|Mundtlig": row(2016, 7.8, 7.9, 7.8, 7.9), "Samfundsfag|Mundtlig": row(2016, 7.9, 7.8, 7.8, 7.8),
    "Tysk|Mundtlig": row(2016, 6.1, 6.0, 6.0, 6.3), "Tysk|Skriftlig": row(2016, 7.8, 7.1, 6.5, 7.3)}
SHAPE = {   # N2015, tables 6 and 7: per cent of the grades -3, 0, 2, 4, 7, 10, 12 in the fixed exams, 2011 to 2015
    "Dansk": [[0.0, 2.1, 11.7, 27.6, 32.5, 17.5, 7.2], [0.0, 1.9, 10.1, 27.1, 33.1, 17.8, 8.6], [0.0, 2.2, 10.7, 24.6, 29.2, 20.2, 11.6],
              [0.0, 2.3, 10.4, 24.3, 29.9, 20.4, 11.3], [0.0, 1.5, 8.7, 24.3, 31.0, 19.1, 14.0]],
    "Matematik": [[0.2, 7.2, 10.4, 21.2, 30.9, 20.1, 8.6], [0.1, 4.8, 9.8, 21.4, 31.7, 21.0, 9.9], [0.0, 3.7, 9.5, 22.5, 32.7, 20.6, 9.5],
                  [0.1, 4.5, 10.6, 22.3, 30.7, 20.6, 9.6], [0.1, 2.5, 9.2, 19.6, 31.0, 22.8, 13.4]]}
SEX = {"Matematik": [7.1, 6.9], "Dansk skriftlig": [5.8, 7.0], "Dansk mundtlig": [7.0, 8.9], "Engelsk mundtlig": [7.9, 8.2], "Fællesprøve": [6.8, 8.0], "I alt": [7.0, 7.7]}   # N2018, figure 5: boys, girls, 2018
NAMES = {"Dansk læsning": "Dansk|Læsning", "Dansk retskrivning": "Dansk|Retskrivning", "Dansk skriftlig fremstilling": "Dansk|Skriftlig", "Dansk mundtlig": "Dansk|Mundtlig",
         "Engelsk mundtlig": "Engelsk|Mundtlig", "Matematik u. hjælpemidler": "Matematik|Uden hjælpemidler", "Matematik m. hjælpemidler": "Matematik|Med hjælpemidler",
         JOINT: JOINT + "|Praktisk/mundtlig"}


def news():
    """The two tables of the ministry's page: fixed exams in grade 9, and the practical or musical elective in grade 8."""
    t = html.unescape(urllib.request.urlopen(urllib.request.Request(NEWS, headers={"User-Agent": "Mozilla/5.0"}), timeout=60, context=CTX).read().decode("utf-8"))
    nine, eight = {}, {}
    for tab in re.findall(r"<table.*?</table>", t, re.S):
        rows = [[re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in re.findall(r"<t[dh].*?</t[dh]>", r, re.S)] for r in re.findall(r"<tr.*?</tr>", tab, re.S)]
        years = [int(re.search(r"/(\d{4})", c).group(1)) for c in rows[0][1:]]
        for r in rows[1:]:
            v = dict(zip(years, (float(x.replace(",", ".")) for x in r[1:])))
            if "9. klasse" in rows[0][0]:
                if r[0] in NAMES:
                    nine[NAMES[r[0]]] = v
            else:
                eight[r[0]] = v
    assert set(nine) == set(NAMES.values()) and len(eight) == 4, "the ministry's page has changed"
    return nine, eight


def main():
    codes = {v: [[r[2], r[3]] for r in value_set(PAGE + p)] for v, p in CODES.items()}
    nine, eight = news()
    fixed = {k: {**v, **nine.get(k, {})} for k, v in OLD.items()}
    i = info("STATUSU7")
    years = [v["id"] for v in next(x for x in i["variables"] if x["id"] == "Tid")["values"] if 2008 <= int(v["id"]) <= 2027]
    spread = {}
    for r in data("STATUSU7", UDDSTAT="AA_TOTAL", ALDER="18", DKMAT=["00", "20", "21", "22", "23", "99"], Tid=years):
        spread.setdefault(r["TID"], {})[r["DKMAT"]] = int(r["n"])
    json.dump({"retrieved": datetime.date.today().isoformat(), "times": "https://www.dst.dk/da/Statistik/dokumentation/Times/" + PAGE, "codes": codes,
               "sources": {"2011-2015": N2015, "2016-2018": N2019, "2019-2024": NEWS, "physics 2016": N2024, "sex": N2018, "rules": RULES, "spread": "https://www.statistikbanken.dk/STATUSU7"},
               "fixed": fixed, "drawn": DRAWN, "grade8": eight, "shape": SHAPE, "sex": SEX, "spread": spread},
              open(os.path.join(HERE, "grades.json"), "w"), ensure_ascii=False, indent=0)
    print({k: len(v) for k, v in codes.items()}, sorted(spread)[0], sorted(spread)[-1], eight)


if __name__ == "__main__":
    main()
