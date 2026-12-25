"""45 tests of the cause-of-death register (DODSAASG2022) against published numbers that are not used to make it.

This is the second list. An earlier version of the register, never published, drew the ICD-10 code inside a group from the WHO
Mortality Database and was tested against 46 other numbers (StatBank table DODB1 and Eurostat hlth_cd_aro). WHO's terms do not
allow that use without written permission, so the WHO data were taken out, and DODB1 and Eurostat went into the draw instead.
A number that is used in the draw cannot test it, so all 46 were given up and this list was written.

The list was written, and committed, before the first line of the new draw and before any build of it. It follows a rule and is not picked:
- N1 to N30: twelve groups of causes at three ages (under 65, 65 to 84, 85 and over), in the deaths of 2008 to 2010, or of 2008 to
  2019 where fewer than 25 would be expected in three years; left out where fewer than 25 are expected then too. StatBank
  table DOD1, deaths by 49 groups, age, sex and year (https://www.statistikbanken.dk/DOD1; closed, last updated 26 February 2021).
  The draw gets the total of each group by sex and period from DODB1 and its ages from Eurostat, 2011 to 2022. So these
  tests ask whether the ages come out right, above all in 2008 to 2010, for which the draw has no ages inside the groups.
- N31 to N45: three groups in the five regions, 2008 to 2019. StatBank table FOD507, the same by region
  (https://www.statistikbanken.dk/FOD507; closed on the same day). The draw knows nothing about regions.
The draw does use five other groups of DOD1 (D8, D22, D27, D33, D34), and none of them is tested.
Limits: all these tables count the deaths of one Danish register, so the tests are about the recipe and the code, not about the truth
of the sources. DOD1 is an older state of the register: it has 1 to 2 per cent fewer deaths in a group than DODB1 has today. The 49 groups have no
official ICD-10 ranges; the codes below follow their names. No published number was left to test the split of the ages 85 and over, the
codes inside a group, or the link between a cancer death and its tumour.
- Expected: the published share for the year, sex and five-year age (and region), summed over the people who die in Datamark.
  Deaths do not change with this register, so the number is fixed; it holds for 100,000 people and the published seed only.
- Band: expected plus or minus 2.576 standard errors (99 per cent). A miss stays a miss: neither the recipe nor a band is changed to pass a test.
- "at risk", said in advance: the cancers, because who dies of which cancer follows the tumours in T_TUMOR.

Run: python3 sandbox/check_deaths.py [<folder of CSVs of a build of 100,000 people>]"""
import csv, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
# number, what, group of DOD1 and FOD507, ages from and to, years from and to, region (empty: all), published, expected here, lowest and highest count that pass, at risk
TESTS = [
    ("N1", "Stomach cancer", "D4", (0, 64), (2008, 2019), "", "1,361 of 110,832 = 1.23%", 25.9, 13, 38, True),
    ("N2", "Stomach cancer", "D4", (65, 84), (2008, 2019), "", "2,843 of 311,299 = 0.91%", 55.0, 36, 73, True),
    ("N3", "Cancer of larynx, windpipe and lung", "D7", (0, 64), (2008, 2010), "", "3,091 of 32,341 = 9.56%", 62.4, 44, 81, True),
    ("N4", "Cancer of larynx, windpipe and lung", "D7", (65, 84), (2008, 2010), "", "7,206 of 78,071 = 9.23%", 145.2, 116, 174, True),
    ("N5", "Cancer of larynx, windpipe and lung", "D7", (85, 200), (2008, 2019), "", "4,630 of 218,181 = 2.12%", 84.4, 61, 107, True),
    ("N6", "Breast cancer", "D9", (0, 64), (2008, 2019), "", "3,856 of 110,832 = 3.48%", 76.3, 55, 97, True),
    ("N7", "Breast cancer", "D9", (65, 84), (2008, 2010), "", "1,771 of 78,071 = 2.27%", 35.6, 21, 50, True),
    ("N8", "Breast cancer", "D9", (85, 200), (2008, 2019), "", "2,832 of 218,181 = 1.30%", 52.5, 35, 70, True),
    ("N9", "Prostate cancer", "D12", (65, 84), (2008, 2010), "", "2,288 of 78,071 = 2.93%", 46.9, 30, 64, True),
    ("N10", "Prostate cancer", "D12", (85, 200), (2008, 2019), "", "4,273 of 218,181 = 1.96%", 76.9, 55, 98, True),
    ("N11", "Leukaemia and lymphoma", "D14", (0, 64), (2008, 2019), "", "2,163 of 110,832 = 1.95%", 41.7, 26, 58, True),
    ("N12", "Leukaemia and lymphoma", "D14", (65, 84), (2008, 2010), "", "1,819 of 78,071 = 2.33%", 36.4, 22, 51, True),
    ("N13", "Leukaemia and lymphoma", "D14", (85, 200), (2008, 2019), "", "2,654 of 218,181 = 1.22%", 48.5, 31, 66, True),
    ("N14", "Diabetes", "D17", (0, 64), (2008, 2019), "", "2,514 of 110,832 = 2.27%", 48.3, 31, 65, False),
    ("N15", "Diabetes", "D17", (65, 84), (2008, 2010), "", "2,035 of 78,071 = 2.61%", 40.6, 25, 56, False),
    ("N16", "Diabetes", "D17", (85, 200), (2008, 2019), "", "5,005 of 218,181 = 2.29%", 91.7, 68, 116, False),
    ("N17", "High blood pressure", "D23", (65, 84), (2008, 2019), "", "4,646 of 311,299 = 1.49%", 89.9, 66, 114, False),
    ("N18", "High blood pressure", "D23", (85, 200), (2008, 2019), "", "5,660 of 218,181 = 2.59%", 104.0, 79, 129, False),
    ("N19", "Ischaemic heart disease", "D24", (0, 64), (2008, 2010), "", "1,853 of 32,341 = 5.73%", 37.2, 23, 52, False),
    ("N20", "Ischaemic heart disease", "D24", (65, 84), (2008, 2010), "", "7,567 of 78,071 = 9.69%", 151.3, 122, 181, False),
    ("N21", "Ischaemic heart disease", "D24", (85, 200), (2008, 2010), "", "6,708 of 53,419 = 12.56%", 126.0, 99, 153, False),
    ("N22", "Stroke and other brain vessels", "D26", (0, 64), (2008, 2019), "", "3,661 of 110,832 = 3.30%", 70.8, 50, 92, False),
    ("N23", "Stroke and other brain vessels", "D26", (65, 84), (2008, 2010), "", "5,395 of 78,071 = 6.91%", 107.1, 82, 132, False),
    ("N24", "Stroke and other brain vessels", "D26", (85, 200), (2008, 2010), "", "4,969 of 53,419 = 9.30%", 93.7, 70, 117, False),
    ("N25", "Pneumonia", "D30", (65, 84), (2008, 2010), "", "2,144 of 78,071 = 2.75%", 42.4, 26, 58, False),
    ("N26", "Pneumonia", "D30", (85, 200), (2008, 2010), "", "3,541 of 53,419 = 6.63%", 66.5, 47, 86, False),
    ("N27", "Bronchitis, emphysema, asthma", "D31", (0, 64), (2008, 2019), "", "4,048 of 110,832 = 3.65%", 77.3, 56, 99, False),
    ("N28", "Bronchitis, emphysema, asthma", "D31", (65, 84), (2008, 2010), "", "6,435 of 78,071 = 8.24%", 127.0, 100, 154, False),
    ("N29", "Bronchitis, emphysema, asthma", "D31", (85, 200), (2008, 2010), "", "2,537 of 53,419 = 4.75%", 47.6, 31, 64, False),
    ("N30", "Old age (senility)", "D44", (85, 200), (2008, 2010), "", "1,612 of 53,419 = 3.02%", 30.6, 17, 44, False),
    ("N31", "Cancer of larynx, windpipe and lung", "D7", (0, 200), (2008, 2019), "1081", "4,919 of 71,821 = 6.85%", 96.7, 73, 120, True),
    ("N32", "Cancer of larynx, windpipe and lung", "D7", (0, 200), (2008, 2019), "1082", "9,315 of 132,834 = 7.01%", 186.4, 154, 219, True),
    ("N33", "Cancer of larynx, windpipe and lung", "D7", (0, 200), (2008, 2019), "1083", "10,373 of 143,252 = 7.24%", 204.1, 170, 238, True),
    ("N34", "Cancer of larynx, windpipe and lung", "D7", (0, 200), (2008, 2019), "1084", "11,967 of 186,812 = 6.41%", 221.9, 186, 258, True),
    ("N35", "Cancer of larynx, windpipe and lung", "D7", (0, 200), (2008, 2019), "1085", "8,019 of 105,593 = 7.59%", 146.9, 118, 176, True),
    ("N36", "Ischaemic heart disease", "D24", (0, 200), (2008, 2019), "1081", "6,194 of 71,821 = 8.62%", 117.9, 92, 144, False),
    ("N37", "Ischaemic heart disease", "D24", (0, 200), (2008, 2019), "1082", "11,005 of 132,834 = 8.28%", 214.7, 179, 250, False),
    ("N38", "Ischaemic heart disease", "D24", (0, 200), (2008, 2019), "1083", "11,993 of 143,252 = 8.37%", 232.2, 195, 269, False),
    ("N39", "Ischaemic heart disease", "D24", (0, 200), (2008, 2019), "1084", "12,972 of 186,812 = 6.94%", 240.1, 202, 278, False),
    ("N40", "Ischaemic heart disease", "D24", (0, 200), (2008, 2019), "1085", "8,241 of 105,593 = 7.80%", 153.3, 123, 183, False),
    ("N41", "Bronchitis, emphysema, asthma", "D31", (0, 200), (2008, 2019), "1081", "5,018 of 71,821 = 6.99%", 96.5, 73, 120, False),
    ("N42", "Bronchitis, emphysema, asthma", "D31", (0, 200), (2008, 2019), "1082", "8,823 of 132,834 = 6.64%", 171.8, 140, 204, False),
    ("N43", "Bronchitis, emphysema, asthma", "D31", (0, 200), (2008, 2019), "1083", "9,574 of 143,252 = 6.68%", 189.2, 156, 223, False),
    ("N44", "Bronchitis, emphysema, asthma", "D31", (0, 200), (2008, 2019), "1084", "11,806 of 186,812 = 6.32%", 215.2, 179, 251, False),
    ("N45", "Bronchitis, emphysema, asthma", "D31", (0, 200), (2008, 2019), "1085", "6,686 of 105,593 = 6.33%", 124.1, 97, 151, False),
]
PEOPLE = 100_000
# the 49 groups that are tested, in ICD-10 categories, by their names
CODES = {"D4": ("C16", "C16"), "D7": ("C32", "C34"), "D9": ("C50", "C50"), "D12": ("C61", "C61"), "D14": ("C81", "C96"), "D17": ("E10", "E14"), "D23": ("I10", "I15"),
         "D24": ("I20", "I25"), "D26": ("I60", "I69"), "D30": ("J12", "J18"), "D31": ("J40", "J47"), "D44": ("R54", "R54")}


def main(folder):
    read = lambda f: csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
    people = sum(1 for _ in read("BEF200712.csv"))
    if people != PEOPLE:
        sys.exit(f"check_deaths.py: {folder} is a build of {people:,} people; the bands are for {PEOPLE:,}")
    rows = [(int(r["D_STATDATO"][:4]), int(r["V_ALDER"]), r["C_DODTILGRUNDL_ACME"], r["C_REGION"], r["PNR"], r["C_DODSMAADE"], r["D_STATDATO"], r["D_DODSDATO"]) for r in read("DODSAASG2022.csv")]
    missed = []
    print(f"{folder}: {len(rows):,} rows")
    for t, what, group, (a, b), (y0, y1), region, published, expected, lo, hi, risk in TESTS:
        c0, c1 = CODES[group]
        n = sum(1 for y, age, code, reg, *_ in rows if y0 <= y <= y1 and a <= age <= b and c0 <= code[:3] <= c1 and region in ("", reg))
        ok = lo <= n <= hi
        missed += [] if ok else [t]
        where = f"region {region}" if region else f"under {b + 1}" if a == 0 else f"{a} and over" if b > 120 else f"{a} to {b}"
        print(f"{t:<4}{what:<36}{where:<13}{y0}-{y1}  {published:<27} expected {expected:>6} band {lo}-{hi}  got {n:>4}  {'pass' if ok else 'MISS'}{' (at risk)' if risk else ''}")
    print(f"{len(TESTS) - len(missed)} of {len(TESTS)} pass; missed: {', '.join(missed) or 'none'}")
    # described, not tested
    tumours = {}
    for r in read("T_TUMOR2025.csv"):
        tumours.setdefault(r["K_CPRNR"], []).append((r["D_DIAGNOSEDATO"], r["C_ICD10"][1:]))
    link, total = Counter(), Counter()
    for y, _, code, _, q, _, d, _ in rows:
        if code[0] == "C":
            mine = {c for day, c in tumours.get(q, ()) if day <= d and c[0] == "C"}
            how = "same code" if code in mine else "same three characters" if code[:3] in {c[:3] for c in mine} else "other codes only" if mine else "no tumour"
            total[(y - 2008) // 5] += 1
            link[((y - 2008) // 5, how)] += 1
    print("cancer deaths by the person's malignant tumours in T_TUMOR (no published number):", "; ".join(f"{2008 + 5 * p}-{2012 + 5 * p} " + ", ".join(
        f"{h} {link[(p, h)]}" for h in ("same code", "same three characters", "other codes only", "no tumour")) + f", of {total[p]}" for p in range(3)))
    print("found dead (D_DODSDATO empty):", sum(1 for r in rows if not r[7]))
    print("manner of death:", dict(sorted(Counter(r[5] or "empty" for r in rows).items())))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
