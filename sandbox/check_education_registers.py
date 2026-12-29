"""Tests of the education registers UDG, UDGK and VEUV against published numbers the draw does not use, and a second reading of their rows.

The list is tests_education.csv; this program counts and compares. Both were committed before the first line of leavers_register.py and
courses_register.py in this repository and before any build with them. A prototype of UDG outside the repository had been run on the same people:
P1 to P4 were expected to miss or at risk from it, and no band was changed.

THE TESTS
- R1 to R7, P1 to P6 (UDG): mean of KARAKTER_UDD for the leavers of one year on the 7-point scale, by the region they live in on 31 December of the year before,
  and by the highest education of the father or the mother (level of HFAUDD in the UDDA of that year). Statistics Denmark's articles; the means hold the bonus.
  A quarter of Datamark's leavers come from each programme and more than half of Denmark's from stx, so each mean is weighted to Denmark's leavers by programme
  (StatBank UDDAKT30, https://www.statistikbanken.dk/UDDAKT30, reuse with the source named). That a parent's education is read in the same year is a choice of this program.
  Band: plus or minus 2.576 standard errors, with a standard deviation of 2.4 points between leavers (by hand) and 1.24 times the variance for the weights.
- V1 to V5 (VEUV): the share of the course rows of 2017 whose person has a highest education of this kind in UDDA201709 (level H10, H20, H30, H40, H50). StatBank VEU10.
- UDGK has no test: no published number that may be reused was found for grades by subject.
- A miss stays a miss: neither the recipe nor a band is changed to pass a test. G1 to G4 of tests_1_1.csv (check_additions.py) use years next to those of the draw: they check the fit and are no evidence.

THE ROWS (these must hold at every size; exit code 1 if one does not)
- UDDA: the school of a finished education is the one IGINSTNR showed while it ran, or for grade 9 the one in UDFK, and is empty else.
- UDG: one row for everybody with an upper secondary education in UDDA taken in Denmark inside the coverage of the register, and for nobody else; the scale by order 448 of 2006.
- UDGK: the subjects of everybody in UDG inside its coverage. The averages are computed here again from the rows by the rules on exams, in code that shares nothing with the
  generator: orders 544/1999 and 850/2003 (stx and hf before the 7-point scale), 368/1997, 249/2000 and 524/2000 (hhx and htx before it), 343/2016 and 1276/2017 (after it),
  all on https://www.retsinformation.dk/eli/lta/<year>/<number>. They must give KARAKTER_UDD for everybody.
- VEUV: no course after a death or before a birth, dates in order, Danish for foreigners only for immigrants, no two courses of a person on one day.

Run: python3 sandbox/check_education_registers.py [<folder of CSVs>]     (for another size than 100,000 people the tests are shown without a verdict)"""
import csv, datetime, os, sys
from collections import Counter, defaultdict
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
PROG = {"1199": "stx", "1539": "hf", "5090": "hhx", "5080": "htx"}
DENMARK = {2010: {"stx": 22110, "hf": 4488, "hhx": 7085, "htx": 2912}, 2018: {"stx": 27334, "hf": 6278, "hhx": 8758, "htx": 4254}, 2021: {"stx": 25694, "hf": 7241, "hhx": 8616, "htx": 4325}}   # leavers, UDDAKT30
REGION = {"R1": "84", "R2": "82", "R3": "83", "R4": "85", "R5": "81", "R6": "84", "R7": "85"}
PARENT = {"P1": ("FAR_ID", "H10"), "P2": ("FAR_ID", "H10"), "P3": ("MOR_ID", "H10"), "P4": ("MOR_ID", "H10"), "P5": ("MOR_ID", "H40"), "P6": ("MOR_ID", "H40")}
COURSES = {"V1": "H10", "V2": "H20", "V3": "H30", "V4": "H40", "V5": "H50"}
DANISH = {"1301", "1302", "1303", "3319"}
day = datetime.date.fromisoformat


def one_decimal(x):
    """Nearest number with one decimal, up when halfway (order 544/1999, section 50, and the later ones)."""
    return F(int(x * 10 + F(1, 2)), 10)


def is_year(test):
    return test.startswith(("Årskarakter", "Afsluttende standpunktskarakter"))


def average(rows, prog, scale, year):
    """The result of an exam from its rows (FAG_TXT, NIVEAU, TESTTYPE, KARAKTER), by the orders named above."""
    if scale == 7:
        units = defaultdict(list)
        for fag, level, _, k in rows:
            unit = "group S" if fag.startswith("Kultur- og samfundsfaggruppe") else "group N" if fag.startswith("Naturvidenskabelig faggruppe") else "area" if fag.startswith("Studieområde") and fag != "Studieområdeprojekt" else fag
            w = {"group S": F(2), "group N": F(3, 2), "area": F(2), "Studieretningsprojekt": F(2), "Studieområdeprojekt": F(2), "Almen studieforberedelse": F(3, 2),
                 "Erhvervscase": F(3, 2), "Større skriftlig opgave": F(3, 2)}.get(unit) or {"A": F(2), "B": F(3, 2), "C": F(1)}[level]
            units[unit, w].append(k)
        mean = sum(w * F(sum(k), len(k)) for (_, w), k in units.items()) / sum(w for _, w in units)
        usual = {"stx": 4, "hhx": 4, "htx": 3 if year < 2020 else 4, "hf": 1}[prog]
        more = len({fag for fag, level, _, _ in rows if level == "A"}) - usual
        return one_decimal(mean * (F(103, 100) if more == 1 else F(106, 100) if more > 1 else 1))
    if prog == "hf":
        return one_decimal(F(sum(k for *_, k in rows), len(rows)))
    years, exams = {}, {}
    for fag, level, test, k in rows:
        kind = "S" if "skriftlig" in test and test != "Større skriftlig opgave" else "M"
        (years if is_year(test) else exams)[fag, level, kind] = k
    levels = defaultdict(set)
    for fag, level, _ in years:
        levels[fag].add(level)

    def weight(fag, level, slots):
        if level == "-":
            return F(1)
        if prog == "stx":
            return F(1, 2) if fag in ("Idræt", "Musik", "Billedkunst") and level == "C" and slots is years else F(1)
        w = F(3, 2) if level == "A" else F(1)
        if len(levels[fag]) > 1:
            w = F(1, 2) if level == max(levels[fag]) else F(1)
        return w / sum(1 for f, l, _ in slots if (f, l) == (fag, level))
    full = dict(exams)
    for (fag, level, kind), k in years.items():           # a year grade stands in for an exam that was not drawn
        if not (prog == "stx" and fag in ("Idræt", "Musik", "Billedkunst") and level == "C"):
            full.setdefault((fag, level, kind), k)
    half = []
    for slots in (years, full):
        w = {s: weight(s[0], s[1], slots) for s in slots}
        half.append(one_decimal(sum(w[s] * k for s, k in slots.items()) / sum(w.values())))
    return one_decimal((half[0] + half[1]) / 2)


def main(folder):
    def read(f):
        return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8", newline=""))
    sex, born, origin, parents, region, dead = {}, {}, {}, {}, {}, {r["PNR"]: r["DODDATO"] for r in read("DOD2025.csv")}
    for y in range(2007, 2026):
        for r in read(f"BEF{y}12.csv"):
            q = r["PNR"]
            sex[q], born[q], origin[q], parents[q] = r["KOEN"], r["FOED_DAG"], r["IE_TYPE"], r
            if y in (2017, 2020):
                region[q, y + 1] = r["REG"]
    people = sum(1 for _ in read("BEF200712.csv"))
    level = {r["HFAUDD"]: r["level"] for r in read("hfaudd_levels.csv")}
    school9 = {r["PNR"]: r["INSTNR"] for r in read("UDFK202607.csv") if r["KLTRIN"] == "09"}
    wrong, seen, alm, foreign, high = Counter(), {}, {}, set(), {}
    for y in range(2008, 2026):
        for r in read(f"UDDA{y}09.csv"):
            q = r["PNR"]
            for code, when, school in (("HFAUDD", "HF_VFRA", "HFINSTNR"), ("ALMAUDD", "ALM_VFRA", "ALMINSTNR"), ("ERHAUDD", "ERH_VFRA", "ERHINSTNR")):
                want = seen.get((q, r[code]), "") if r[code] != "1009" else school9.get(q, "")
                wrong["UDDA: a school that is not the one shown before"] += r[school] != want
            if r["UDD"]:
                seen[q, r["UDD"]] = r["IGINSTNR"]
            if r["ALMAUDD"] in PROG:
                alm[q] = (r["ALMAUDD"], r["ALM_VFRA"])
                if r["HF_KILDE"] in ("3", "9") and r["ALM_VFRA"] <= r["HF_VFRA"]:
                    foreign.add(q)
            if y in (2010, 2017, 2018, 2021):
                high[q, y] = level[r["HFAUDD"]]
    start = lambda a: "1977-08-01" if a in ("1199", "1539") else "2000-08-01"
    want = {q: v for q, v in alm.items() if q not in foreign and v[1] >= start(v[0])}
    grade = {}
    for r in read("UDG202609.csv"):
        q = r["PNR"]
        wrong["UDG: a person twice"] += q in grade
        grade[q] = r
        wrong["UDG: another education or date than in UDDA"] += (r["AUDD"], r["KARAKTER_UDD_VTIL"]) != want.get(q)
        wrong["UDG: another school than in UDDA"] += r["INSTNR"] != seen.get((q, r["AUDD"]), "")
        wrong["UDG: the scale"] += r["SKALA"] != ("7" if r["KARAKTER_UDD_VTIL"][:4] >= ("2007" if r["AUDD"] == "1539" else "2008") else "13")
        wrong["UDG: a grade that fails, or above the scale"] += not (20 <= int(r["KARAKTER_UDD"]) <= 127 if r["SKALA"] == "7" else 60 <= int(r["KARAKTER_UDD"]) <= 130)
    wrong["UDG: somebody missing or too many"] += len(set(want) ^ set(grade))
    rows, n_rows, tests = defaultdict(list), 0, Counter()
    for r in read("UDGK202609.csv"):
        n_rows += 1
        q = r["PNR"]
        g = grade.get(q)
        tests[r["TESTTYPE"]] += 1
        wrong["UDGK: not as in UDG"] += g is None or (r["UDD"], r["BEVISAAR"], r["INSTNR"]) != (g["AUDD"], g["KARAKTER_UDD_VTIL"][:4], g["INSTNR"]) or r["SKALA"] != {"7": "7-trinsskala", "13": "13-skala"}[g["SKALA"]]
        wrong["UDGK: a grade that is not on the scale"] += r["KARAKTER"] not in (("-3", "0", "2", "4", "7", "10", "12") if r["SKALA"][0] == "7" else ("0", "3", "5", "6", "7", "8", "9", "10", "11", "13"))
        wrong["UDGK: a wrong conversion"] += r["KARAKTER_OMREGNET"] != (r["KARAKTER"] if r["SKALA"][0] == "7" else {"0": "-3", "3": "0", "5": "0", "6": "2", "7": "4", "8": "7", "9": "7", "10": "10", "11": "12", "13": "12"}[r["KARAKTER"]])
        wrong["UDGK: KARAFGTID"] += (r["KARAFGTID"] == "") != (int(r["BEVISAAR"]) < 2005) or r["KARAFGTID"] != "" and not 0 <= int(r["BEVISAAR"]) - int(r["KARAFGTID"]) <= 2
        if g is not None:
            rows[q].append((r["FAG_TXT"], r["NIVEAU"], r["TESTTYPE"], int(r["KARAKTER"])))
    covered = {q for q, r in grade.items() if r["KARAKTER_UDD_VTIL"][:4] >= ("1998" if r["AUDD"] in ("1199", "1539") else "2004")}
    wrong["UDGK: somebody missing or too many"] += len(covered ^ set(rows))
    sizes = defaultdict(list)
    for q, v in rows.items():
        g = grade[q]
        prog, scale, year = PROG[g["AUDD"]], int(g["SKALA"]), int(g["KARAKTER_UDD_VTIL"][:4])
        sizes[prog, scale].append(len(v))
        wrong["UDGK: a subject twice"] += len({x[:3] for x in v}) != len(v)
        wrong["UDGK: a year grade in hf"] += prog == "hf" and any(is_year(x[2]) for x in v)
        wrong["UDGK: no Danish"] += not any(x[0] == "Dansk" and x[1] in ("A", "") for x in v)
        wrong["UDGK: too few subjects at level A"] += prog != "hf" and len({x[0] for x in v if x[1] == "A"}) < (4 if scale == 7 and prog != "htx" else 3)
        wrong["UDGK: the average is not KARAKTER_UDD"] += average(v, prog, scale, year) != F(int(g["KARAKTER_UDD"]), 10)
    n_courses, in_2017, last = Counter(), Counter(), {}
    for r in read("VEUV2025.csv"):
        q, a, b = r["PNR"], r["KURSIST_VFRA"], r["KURSIST_VTIL"]
        n_courses[a[:4]] += 1
        wrong["VEUV: dates the wrong way round, or over New Year"] += a > b or a[:4] != b[:4]
        wrong["VEUV: a course after the death or before the age of 17"] += dead.get(q, "9999") <= b or int(a[:4]) - int(born[q][:4]) < 17
        wrong["VEUV: Danish for foreigners for somebody who is not an immigrant"] += r["UDD"] in DANISH and origin[q] != "2"
        wrong["VEUV: shorter than its extent"] += (day(b) - day(a)).days + 1 < min(int(r["AKOMFANG"]) * 365 // 10000, 365)
        wrong["VEUV: two courses on one day, or not sorted"] += q in last and last[q] >= a
        last[q] = b
        if a[:4] == "2017":
            in_2017[high.get((q, 2017), "none")] += 1
    bad = {k: v for k, v in wrong.items() if v}
    print(f"{folder}\nUDG {len(grade):,} rows, UDGK {n_rows:,} rows of {len(rows):,} people, VEUV {sum(n_courses.values()):,} rows")
    print("rows for a leaver:", ", ".join(f"{p} on scale {s} {sum(v) / len(v):.1f}" for (p, s), v in sorted(sizes.items())), "\nTESTTYPE:", dict(tests.most_common()))
    print(f"the rows: {len(wrong) - len(bad)} of {len(wrong)} rules hold" + "".join(f"\n  BROKEN {v:,} times: {k}" for k, v in bad.items()))

    def mean(year, keep):
        by = defaultdict(list)
        for q, r in grade.items():
            if int(r["KARAKTER_UDD_VTIL"][:4]) == year and keep(q):
                by[PROG[r["AUDD"]]].append(int(r["KARAKTER_UDD"]) / 10)
        w = {p: DENMARK[year][p] for p in by}
        return round(sum(w[p] * sum(v) / len(v) for p, v in by.items()) / sum(w.values()), 2) if by else float("nan"), sum(map(len, by.values()))
    got = {}
    for t in csv.DictReader(open(os.path.join(HERE, "tests_education.csv"), encoding="utf-8")):
        i, y = t["id"], int(t["year"])
        if i in REGION:
            got[i] = mean(y, lambda q: region.get((q, y)) == REGION[i])
        elif i in PARENT:
            got[i] = mean(y, lambda q: high.get((parents[q][PARENT[i][0]], y)) == PARENT[i][1] if q in parents else False)
        else:
            got[i] = (round(100 * in_2017[COURSES[i]] / max(1, sum(in_2017.values())), 2), sum(in_2017.values()))
        ok = "    " if people != PEOPLE else "pass" if float(t["lowest"]) <= got[i][0] <= float(t["highest"]) else "MISS"
        print(f"{i:<3} {ok} {got[i][0]:>6}  published {t['published']:>5}  band {t['lowest']} to {t['highest']}  n {got[i][1]:,}  {t['what']}, {y}  [{t['note']}]")
        got[i] = ok
    if people == PEOPLE:
        print(f"{sum(v == 'pass' for v in got.values())} of {len(got)} pass")
    else:
        print(f"{people:,} people: the bands hold for {PEOPLE:,} only, so there is no verdict")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
