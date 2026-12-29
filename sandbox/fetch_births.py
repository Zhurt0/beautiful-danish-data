"""Download what the birth registers (MFR, MFR_NYFOEDTE; births_register.py) are built on, into births.json.

Statistics Denmark, StatBank FODV and FODL: live-born single children by weight and by length at birth, sex and year, 2008 to 2018 (the tables end there).
Typed in below, and compared with the source when this program runs:
- WEEKS: births before 28 weeks, at 28 to 31, at 32 to 36 and from 42 weeks, and SMOKERS: mothers registered as smokers, 2015 and 2025: Danish Health Data Authority, Fødsler i Danmark 2015-2025 (BIRTHS).
- HOME: births at home, 2012 to 2017 (HOME_1) and about one in a hundred before (HOME_2), the same authority.
- TERM: single births at weeks 37 to 41, 1997 to 2004, of mothers of Danish origin and up to the third child: Wu and others 2015, table 1, https://doi.org/10.1371/journal.pone.0144754 (CC BY 4.0).
- SMOKING, BMI: all deliveries 2008 to 2015: Hoegh and others 2020, table 1, https://doi.org/10.1111/aogs.13700 (CC BY 4.0).
- APGAR: score after 5 minutes, live-born single children 2006 to 2015: He and others 2022, table 1, https://doi.org/10.3389/fmed.2021.796544 (CC BY 4.0).

What check_psychiatry_births.py tests with (children by their number for the mother, caesareans, low weight and low Apgar scores of children born at term) is NOT stored and not fetched here.
TERMS, read 27 December 2026. Statistics Denmark: CC BY 4.0 (https://www.dst.dk/en/presse/kildeangivelse). Danish Health Data Authority: reuse with the source named
(https://www.esundhed.dk/Anvendelsesvilkaar; it names the authority's websites and publications, not the newer site by name). The numbers are changed here: scaled and turned into shares.

Needs pdftotext. Run: python3 sandbox/fetch_births.py"""
import datetime, html, json, os, re, subprocess, tempfile
from collections import defaultdict
from fetch_calibration import data, info
import fetch_patients as FP

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = [str(y) for y in range(2008, 2019)]
BIRTHS = "https://cdn1.gopublic.dk/sundhedsdatastyrelsen/Media/639305864481611670/foedsler-i-danmark-2015-2025.pdf"
HOME_1 = "https://sundhedsdatastyrelsen.dk/nyheder/2018/hoeje-foedselstal-fortsaetter-27062018"
HOME_2 = "https://sundhedsdatastyrelsen.dk/nyheder/2017/foedselsregistret-tal-2016-15092017"
PAPER = "https://www.ebi.ac.uk/europepmc/webservices/rest/{}/fullTextXML"
WEEKS = [[154, 195, 0.005], [196, 223, 0.0055], [224, 258, 0.047], [294, 300, 0.021]]        # first day, last day, share; the rest is born at 37 to 41 weeks
SMOKERS = {"2015": 0.073, "2025": 0.034}
HOME = {"2011": 0.01, "2012": 0.013, "2013": 0.015, "2014": 0.018, "2015": 0.022, "2016": 0.031, "2017": 0.033}          # 2011 stands for the years before
TERM = {37: [9923, 8750], 38: [25315, 23296], 39: [45733, 44496], 40: [60415, 59979], 41: [41943, 40915]}        # boys, girls
SMOKING = {"no": 402816, "stopped": 13676, "1 to 20 a day": 41061, "over 20 a day": 1417, "not stated": 6949}
BMI = {"under 18.5": 18321, "18.5 to 24.9": 276318, "25 to 29.9": 95519, "30 to 34.9": 37128, "35 and more": 20302, "not stated": 18331}
APGAR = {"1 to 3": 704, "4 to 6": 2780, "7 to 9": 37324, "10": 530340}
NO_SCORE = [1260, 465919]        # deliveries without a score, in the text of Hoegh and others 2020


def plain(url):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", FP.get(url).decode("utf-8", "replace"))))


def compare():
    """The typed numbers against their sources. What cannot be opened is said, not guessed."""
    said = {}
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "b.pdf"), "wb").write(FP.get(BIRTHS))
        subprocess.run(["pdftotext", os.path.join(d, "b.pdf"), os.path.join(d, "b.txt")], check=True)
        t = re.sub(r"\s+", " ", open(os.path.join(d, "b.txt"), encoding="utf-8").read())
    for words in ("fra 7,3 % i 2015 til 3,4 % i 2025", "før gestationsuge 28 omkring 0,5 %", "omkring 0,5-0,6 % af alle fødsler", "varieret mellem 4,6 % og 4,8 %", "fra 2,1 % i 2015"):
        assert words in t, f"{BIRTHS}: {words!r} is not there"
    said[BIRTHS] = "compared"
    for pmc, numbers in (("PMC4684378", [n for v in TERM.values() for n in v]), ("PMC6972555", [*SMOKING.values(), *BMI.values(), *NO_SCORE]), ("PMC8795588", APGAR.values())):
        t = plain(PAPER.format(pmc))
        missing = [n for n in numbers if not re.search(r"(?<!\d)" + f"{n:,}".replace(",", r"[\s,]?") + r"(?!\d)", t)]          # thousands with a comma, a space or nothing
        assert not missing, f"{pmc}: {missing} are not there"
        said[pmc] = "compared"
    for url, words in ((HOME_1, ("3,3", "1,3")), (HOME_2, ("hjemmefødsler",))):
        try:
            t = plain(url)
            said[url] = "compared" if all(w in t.lower() for w in words) else "the page has changed: not compared"
        except Exception as ex:
            said[url] = f"not opened: {type(ex).__name__}"
    return said


def classes(table, dim):
    """year -> sex -> class -> live-born single children."""
    ids = [v["id"] for x in info(table)["variables"] if x["id"] == dim for v in x["values"] if v["id"] not in ("TOT", "GNSTV", "GNSTL")]
    out = defaultdict(lambda: {"1": {}, "2": {}})
    for r in data(table, **{dim: ids, "LEVDOD": "100", "FØDTYPE": "102", "KØN": ["D", "P"]}, Tid=YEARS):
        if r["n"]:
            out[r["TID"]]["1" if r["KØN"] == "D" else "2"][r[dim]] = int(r["n"])
    assert sorted(out) == YEARS, f"{table} has other years"
    return {y: {s: {k: v[s][k] for k in ids if k in v[s]} for s in "12"} for y, v in sorted(out.items())}


def main():
    said = compare()
    today = datetime.date.today().isoformat()
    J = {"retrieved": today, "years": [2008, 2018], "compared": said,
         "sources": [{"name": f"StatBank {t}: {info(t)['text']}", "address": FP.STATBANK + t, "terms": FP.DST_TERMS, "retrieved": today, "used_for": u} for t, u in (("FODV", "weight"), ("FODL", "length"))]
         + [{"name": n, "address": a, "terms": t, "retrieved": today, "used_for": u} for n, a, t, u in (
             ("Danish Health Data Authority, Fødsler i Danmark 2015-2025", BIRTHS, FP.SDS_TERMS, "births before 37 and from 42 weeks, smokers"),
             ("Danish Health Data Authority, news of 27 June 2018", HOME_1, FP.SDS_TERMS, "births at home 2012 to 2017"),
             ("Danish Health Data Authority, news of 15 September 2017", HOME_2, FP.SDS_TERMS, "births at home before 2012"),
             ("Wu and others 2015, table 1", "https://doi.org/10.1371/journal.pone.0144754", "CC BY 4.0", "weeks 37 to 41"),
             ("Hoegh and others 2020, table 1", "https://doi.org/10.1111/aogs.13700", "CC BY 4.0", "smoking, BMI, births without an Apgar score"),
             ("He and others 2022, table 1", "https://doi.org/10.3389/fmed.2021.796544", "CC BY 4.0", "Apgar score"))],
         "weight": classes("FODV", "FODVAGT"), "length": classes("FODL", "FODLANG"),
         "weeks": WEEKS, "term": [[w, sum(v)] for w, v in TERM.items()], "smokers": SMOKERS, "home": HOME, "smoking": SMOKING, "bmi": BMI, "apgar": APGAR, "no_score": NO_SCORE}
    with open(os.path.join(HERE, "births.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(J, fh, ensure_ascii=False, indent=0)
    print(said, J["weight"]["2018"]["1"], J["length"]["2018"]["2"])


if __name__ == "__main__":
    main()
