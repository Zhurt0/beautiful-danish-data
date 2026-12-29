"""Download what the register of adult courses (VEUV, courses_register.py) is built on, into courses.json.

Statistics Denmark:
- StatBank VEU20 (https://www.statistikbanken.dk/VEU20), calendar years 2008 on: participants in supplementary courses by education (the 8-digit codes of the education
  classification), sex and four age groups, and their full-time equivalents. The last year has only its first half in the table, so it is taken from the table for its size
  but not stored: courses_register.py uses the year before in its place.
- The numbers of the educations (UDD) under each of these codes: education/Udd_klassifikation.csv, made by fetch_education.py from Statistics Denmark's education classification.

TERMS, read 27 December 2026: free reuse with the source named, CC BY 4.0 (https://www.dst.dk/en/presse/kildeangivelse).
What check_education_registers.py tests with (VEU10, participants by highest education) is not stored and not fetched here.

Run: python3 sandbox/fetch_courses.py"""
import csv, datetime, json, os
from collections import defaultdict
from fetch_calibration import data, info

HERE = os.path.dirname(os.path.abspath(__file__))
AGES, SEXES = ["25UN", "2539", "4059", "6099"], ["M", "K"]


def main():
    i = info("VEU20")
    values = {v["id"]: [x["id"] for x in v["values"]] for v in i["variables"]}
    title = {x["id"]: x["text"].split(" ", 1)[1] for x in next(v for v in i["variables"] if v["id"] == "FUDDOMR")["values"] if " " in x["text"]}
    codes = [c for c in values["FUDDOMR"] if len(c) == 9]
    years = [y for y in values["Tid"] if int(y) >= 2008]
    part, fte, total = defaultdict(dict), defaultdict(lambda: defaultdict(float)), {}
    for y in years:
        cells = defaultdict(lambda: [0] * 8)
        for r in data("VEU20", FUDDOMR=codes, BOPOMR="000", ALDER=AGES, KON=SEXES, TIDSPUNKTER="11", OVERNAT1=["11", "13"], Tid=y):
            if r["n"]:
                if r["OVERNAT1"] == "11":
                    cells[r["FUDDOMR"]][4 * SEXES.index(r["KON"]) + AGES.index(r["ALDER"])] = int(r["n"])
                else:
                    fte[r["FUDDOMR"]][y] += r["n"]
        total[y] = sum(map(sum, cells.values()))
        whole = data("VEU20", FUDDOMR="TOT", BOPOMR="000", ALDER="0000", KON="10", TIDSPUNKTER="11", OVERNAT1="11", Tid=y)[0]["n"]
        assert total[y] == whole, f"{y}: the 8-digit codes give {total[y]:,} participants, the total is {whole:,.0f}"
        for c, v in cells.items():
            part[c][y] = v
    udd = defaultdict(list)
    for r in csv.DictReader(open(os.path.join(HERE, "education", "Udd_klassifikation.csv"), encoding="latin-1")):
        udd["H" + r["HOVEDOMRAADE_DETALJERET"].zfill(8)].append(int(r["UDD"]))
    last = max(years)
    full = [y for y in years if y != last]
    out = {}
    for c in codes:
        p = {y: v for y, v in part[c].items() if y != last}
        if p:
            assert udd[c], f"{c} has no education number"
            n = {y: sum(v) for y, v in p.items()}
            mean = 10000 * sum(fte[c][y] for y in p) / sum(n.values())
            extent = {y: 10000 * fte[c][y] / n[y] if n[y] >= 100 else mean for y in p}            # small numbers of people: the mean of all years, because the table rounds full-time equivalents
            out[c] = {"title": title[c], "udd": sorted(udd[c]), "people": p, "extent": {y: max(1, round(x)) for y, x in extent.items()}}
    json.dump({"retrieved": datetime.date.today().isoformat(), "updated": i["updated"], "table": "https://www.statistikbanken.dk/VEU20", "terms": "CC BY 4.0, Statistics Denmark, https://www.dst.dk/en/presse/kildeangivelse",
               "ages": AGES, "sexes": SEXES, "total": {y: total[y] for y in full}, "half_year": {last: total[last]}, "codes": out},
              open(os.path.join(HERE, "courses.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(len(out), "educations,", sum(len(v["udd"]) == 1 for v in out.values()), "with one number;", total, "largest extent", max((max(v["extent"].values()), v["title"]) for v in out.values()))


if __name__ == "__main__":
    main()
