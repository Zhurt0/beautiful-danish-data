"""40 tests of the patient register (LPR_ADM, LPR_DIAG, LPR_BES, SYIN, SYHB) against published numbers; 38 are scored, and none of those uses a number of the draw as it stands.

The list is tests_lpr.csv; this program counts and compares. Both were committed before the first line of the register's code in this
repository and before any build of 100,000 people with it. A prototype outside the repository had been run on the same people before:
it passed 10 of the 39 tests that were scored then, and no band was changed after that. So most misses are known in advance. Later on the same day,
after two reviews of the first builds, E4 was taken out of the score (the draw uses its published number as a weight) and the wording of I1 was corrected.

The numbers come from StatBank (https://www.statistikbanken.dk/ and the name of the table; closed, last updated 10 July 2019; free reuse with
the source named, https://www.dst.dk/en/presse/kildeangivelse) and Eurostat (hlth_co_disch1, Denmark; reuse with the source named,
https://ec.europa.eu/eurostat/help/copyright-notice). Both count the same hospital register as the tables of the draw, so the tests are
about the recipe and the code, not about the truth of the sources.
- Expected: the published share of the year, sex and age, summed over Datamark's people of that sex and age. The age is the one reached in the
  year, as in these tables. The people do not change with this register, so the numbers are fixed; they hold for 100,000 people and
  the published seed only.
- Band: expected plus or minus 2.576 standard errors of a binomial draw (99 per cent); for the stays of group E 1.5 times the
  variance of a Poisson count. In D, E and G the same people come back over many years, so the true noise is larger and the bands are strict.
- A miss stays a miss: neither the recipe nor a band is changed to pass a test.
How far a test is independent of the draw is in the column note:
- "weak" (A, B), "half weak" (C, D, E2, E3): no tested value is drawn, but a close relative is. The total of 2010 of the tables behind A, B and C set
  a constant by hand; the patients of each group are drawn, only which group dominates a person's year is not (D); weights inside a group come from the same Eurostat table (E).
- "not scored" (E1, E4): the value of E1 was used to correct a weight, that of E4 is a weight. They are reported only.
- "at risk" (F, H, I): the draw knows nothing about regions, education or families, so a miss is expected.
- G uses a table nothing in the draw comes from. No published number was found for the code inside a group, the further diagnoses, or
  the links to tumours and causes of death.

Run: python3 sandbox/check_patients.py [<folder of CSVs>]     (for another size than 100,000 people only the description is printed)"""
import csv, datetime, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE, YEARS = 100_000, range(2008, 2019)
# rows of the real files (Statistics Denmark's list of research registers, https://www.dst.dk/extranet/forskningvariabellister/Oversigt%20over%20registre.html)
REAL_ROWS = {2008: {"LPR_ADM": 5506678, "LPR_DIAG": 12841786, "LPR_BES": 8395015}, 2013: {"LPR_ADM": 6371151, "LPR_DIAG": 14763307, "LPR_BES": 9445410}, 2018: {"LPR_ADM": 6774293, "LPR_DIAG": 15486086, "LPR_BES": 9303948}}
DK = {2008: 5475791, 2013: 5602628, 2018: 5781190}       # people in Denmark on 1 January, StatBank FOLK1A
NIGHTS = 129_431      # Eurostat's discharges of 2008 to 2016 without newborns and psychiatry, scaled to Datamark's 100,000 people by sex and age as in the tests
GROUPS = {"D1": "021", "D2": "034", "D3": "038", "D4": "044", "D5": "045", "D6": "082", "D7": "086", "D8": "090"}
CODES = {"E1": ("I21", "I22"), "E2": ("I60", "I69"), "E3": ("J12", "J18"), "E4": ("S72", "S72")}
CLASSES = {"A": [(1, 1), (2, 2), (3, 4), (5, 9), (10, 19), (20, 10 ** 9)], "B": [(1, 1), (2, 2), (3, 3), (4, 5), (6, 9), (10, 10 ** 9)]}
day = datetime.date.fromisoformat


class Build:
    """What the tests need of one build, read from its CSV files."""

    def __init__(self, folder):
        self.read = lambda f: csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
        self.born, self.sex, self.dead = {}, {}, {r["PNR"]: r["DODDATO"] for r in self.read("DOD2025.csv")}
        self.n = {}
        for y in range(2007, 2019):
            rows = [(r["PNR"], r["FOED_DAG"], int(r["KOEN"])) for r in self.read(f"BEF{y}12.csv")]
            self.n[y] = len(rows)
            for q, b, s in rows:
                self.born[q], self.sex[q] = b, s
        self.people = self.n[2007]
        self.december = {r["PNR"]: (r["REG"], r["FAMILIE_TYPE"]) for r in self.read("BEF201212.csv")}
        level = {r["HFAUDD"]: r["level"] for r in self.read("hfaudd_levels.csv")}
        self.level = {r["PNR"]: level.get(r["HFAUDD"], "") for r in self.read("UDDA201309.csv")}
        self.rows, self.adm, self.visits, self.person_visits, self.reason = Counter(), [], Counter(), Counter(), defaultdict(set)
        self.kinds, self.contact_days = Counter(), Counter()
        for y in YEARS:
            who = {}
            for r in self.read(f"LPR_ADM{y}.csv"):
                self.rows["LPR_ADM", y] += 1
                kind = "inpatients" if r["C_PATTYPE"] == "0" else "emergency" if r["C_PATTYPE"] == "3" or r["C_INDM"] == "1" else "outpatients"
                self.kinds[kind, y] += 1
                if kind == "inpatients":
                    self.adm.append((r["PNR"], int(r["RECNUM"]), y, r["D_INDDTO"], r["D_UDDTO"], r["C_UDM"], r["C_ADIAG"], r["C_INDM"]))
                elif kind == "emergency":
                    self.reason[y, r["PNR"]].add(r["C_KONTAARS"])
                else:
                    who[r["RECNUM"]] = r["PNR"]
            for r in self.read(f"LPR_BES{y}.csv"):
                self.person_visits[y, who[r["RECNUM"]]] += 1
                self.visits[y] += 1
            self.rows["LPR_BES", y] = self.visits[y]
            self.rows["LPR_DIAG", y] = sum(1 for _ in self.read(f"LPR_DIAG{y}.csv"))
        self.year = {(y, r["PNR"]): (int(r["ALDULT"]), int(r["PDGS"]) + int(r["PDGF"]) + int(r["PDGY"]), r["PDOMD"]) for y in YEARS for r in self.read(f"SYHB{y}.csv")}
        self.stays = self.joined()

    def age(self, y, q):
        """The age reached in the year."""
        return y - int(self.born[q][:4])

    def joined(self):
        """Admissions joined over moves to another ward: a list of lists. RECNUM gives the order inside a day."""
        out, mine = [], defaultdict(list)
        for r in sorted(self.adm, key=lambda r: (r[0], r[1])):
            mine[r[0]].append(r)
        for q in sorted(mine):
            now = None
            for r in mine[q]:
                if now and now[-1][5] == "F" and now[-1][4] == r[3]:
                    now.append(r)
                else:
                    now = [r]
                    out.append(now)
        return out

    def count(self, t):
        """The number a test counts."""
        k, i = t[0], int(t[1:]) - 1
        if k == "A":
            a, b = CLASSES["A"][i]
            return sum(1 for (y, q), v in self.year.items() if y == 2018 and a <= v[1] <= b)
        if k == "B":
            a, b = CLASSES["B"][i]
            return sum(1 for (y, q), n in self.person_visits.items() if y == 2018 and a <= n <= b)
        if k == "C":
            a, b = [(1, 19), (20, 39), (40, 64), (65, 79), (80, 200)][i]
            return sum(1 for (y, q), v in self.year.items() if y == 2018 and a <= v[0] <= b and (y, q) in self.person_visits)
        if k == "D":
            return sum(1 for v in self.year.values() if v[2] == GROUPS[t] and v[0] > 0)
        if k == "E":
            a, b = CODES[t]
            return sum(1 for s in self.stays if s[0][3] < s[-1][4] and s[-1][2] <= 2016 and a <= s[-1][6][1:4] <= b)
        if k == "F":
            return sum(1 for (y, q), v in self.year.items() if y == 2013 and v[0] > 0 and self.december[q][0] == str(81 + i))
        if k == "G":
            return sum(1 for (y, q), x in self.reason.items() if y <= 2013 and "234"[i] in x and self.age(y, q) > 0)
        if k == "H":
            levels = ("H10", "") if i == 0 else ("H70", "H80")
            return sum(1 for (y, q), v in self.year.items() if y == 2013 and 20 <= v[0] <= 64 and self.level.get(q, "") in levels)
        return sum(1 for (y, q), v in self.year.items() if y == 2013 and v[0] >= 25 and self.december[q][1] == "5")


def tests(B):
    passed = scored = 0
    missed = []
    for t in csv.DictReader(open(os.path.join(HERE, "tests_lpr.csv"), encoding="utf-8")):
        n, lo, hi, e = B.count(t["id"]), int(t["lowest"]), int(t["highest"]), float(t["expected"])
        ok = lo <= n <= hi
        if t["scored"] == "yes":
            scored += 1
            passed += ok
            missed += [] if ok else [t["id"]]
        print(f"{t['id']:<3} {t['what'][:112]:<113}{e:>9,.0f}  band {lo:,} to {hi:,}  got {n:>6,} ({n / e - 1:+.0%})  {'pass' if ok else 'MISS'}{'' if t['scored'] == 'yes' else ', not scored'}  {t['note'].split(':')[0]}")
    print(f"{passed} of {scored} pass; missed: {', '.join(missed) or 'none'}")


def describe(B):
    """Reported, not scored: most of these numbers are inputs of the draw or follow from its limits."""
    print("\nrows per person, here and in the real files:", "; ".join(f"{y} " + ", ".join(
        f"{f} {B.rows[f, y] / B.n[y - 1]:.2f} of {REAL_ROWS[y][f] / DK[y]:.2f}" for f in ("LPR_ADM", "LPR_DIAG", "LPR_BES")) for y in REAL_ROWS))
    print("diagnoses per contact:", "; ".join(f"{y} {B.rows['LPR_DIAG', y] / B.rows['LPR_ADM', y]:.2f} of {REAL_ROWS[y]['LPR_DIAG'] / REAL_ROWS[y]['LPR_ADM']:.2f}" for y in REAL_ROWS))
    # readmission within 30 days, acute, after a stay that ended with pneumonia (J12 to J18), 67 years and over, stays that ended 2012 to 2018
    n = back = 0
    by = defaultdict(list)
    for s in B.stays:
        by[s[0][0]].append(s)
    for q, l in by.items():
        for a, b in zip(l, l[1:] + [None]):
            if "J12" <= a[-1][6][1:4] <= "J18" and a[-1][2] >= 2012 and a[-1][5] != "8" and (day(a[0][3]) - day(B.born[q])).days >= 67 * 365.25:
                n += 1
                back += b is not None and b[0][7] == "1" and (day(b[0][3]) - day(a[-1][4])).days <= 30
    print(f"after pneumonia, 67 and over, the next stay is acute and begins within 30 days: {100 * back / max(n, 1):.1f}% of {n:,} (StatBank AED20A: 19 to 20%, by a definition that was not found)")
    path = os.path.join(HERE, "patients.json")
    if not os.path.exists(path):
        return
    K = json.load(open(path, encoding="utf-8"))
    band = lambda a: 0 if a == 0 else 1 if a < 5 else min(18, a // 5 + 1)
    here = {y: Counter() for y in YEARS}
    for y in YEARS:
        for r in B.read(f"BEF{y - 1}12.csv"):
            here[y][str(B.sex[r["PNR"]]), band(B.age(y, r["PNR"]))] += 1
        for r in B.read(f"BEF{y}12.csv"):
            if r["FOED_DAG"][:4] == str(y):
                here[y][str(B.sex[r["PNR"]]), 0] += 1
    scaled = lambda y, cells: sum(cells[s][b] * here[y][s, b] / K["population"][str(y)][s][b] for s in "12" for b in range(19))
    total = lambda kind, what, y: {s: [sum(v[b] for v in K[kind][what][str(y)][s].values()) for b in range(19)] for s in "12"}
    print("\ndrawn / published and scaled to these people (numbers the draw is given):")
    who = defaultdict(set)
    for y, q in B.year:
        who["inpatients", y].add(q)
    for y, q in B.person_visits:
        who["outpatients", y].add(q)
    for y, q in B.reason:
        who["emergency", y].add(q)
    for y in YEARS:
        days = sum(v[1] for (t, q), v in B.year.items() if t == y)
        print(f"  {y}: " + " | ".join(f"{name} {got:,} / {want:,.0f}" for name, got, want in (
            ("inpatients", len(who["inpatients", y]), scaled(y, K["inpatients"]["people"][str(y)])), ("admissions", B.kinds["inpatients", y], scaled(y, total("inpatients", "times", y))), ("bed days", days, scaled(y, total("inpatients", "days", y))),
            ("outpatients", len(who["outpatients", y]), scaled(y, K["outpatients"]["people"][str(y)])), ("visits", B.visits[y], scaled(y, total("outpatients", "times", y))),
            ("outpatient contacts", B.kinds["outpatients", y], K["outpatients"]["contacts"][str(y)] * sum(here[y].values()) / sum(sum(v) for v in K["population"][str(y)].values())),
            ("emergency patients", len(who["emergency", y]), scaled(y, K["emergency"]["people"][str(y)])), ("emergency visits", B.kinds["emergency", y], scaled(y, total("emergency", "times", y))))))
    hit = {}

    def group(code):
        if code not in hit:
            hit[code] = max(((len(lo), g) for lo, hi, g in K["ranges"] if lo <= code[:len(lo)] and code[:len(hi)] <= hi), default=(0, None))[1]
        return hit[code]
    plain = [s for s in B.stays if s[-1][2] <= 2016 and group(s[0][6][1:]) not in ("101", "024", "025")]
    night = sum(1 for s in plain if s[0][3] < s[-1][4])
    print(f"stays with a night, 2008 to 2016, without newborns and psychiatry: {night:,}" + (f"; Eurostat's total for these people: {NIGHTS:,}, {night / NIGHTS - 1:+.1%} (it set a constant)" if B.people == PEOPLE else "") + f". Stays that begin and end on one day: {len(plain) - night:,}")
    print(f"admissions that are a move from another ward: {1 - len(B.stays) / len(B.adm):.1%}")
    tumours = defaultdict(set)
    for r in B.read("T_TUMOR2025.csv"):
        tumours[r["K_CPRNR"]].add(group(r["C_ICD10"][1:]))
    c, none = Counter(), Counter()
    for y in YEARS:
        for r in B.read(f"LPR_ADM{y}.csv"):
            if r["C_ADIAG"][1] == "C":
                c[y] += 1
                none[y] += group(r["C_ADIAG"][1:]) not in tumours[r["PNR"]]
    print("contacts for cancer (DC) of people without a tumour of that group in T_TUMOR:", ", ".join(f"{y} {none[y] / max(c[y], 1):.0%}" for y in YEARS))


def main(folder):
    B = Build(folder)
    print(f"{folder}: {B.people:,} people on 31 December 2007")
    if B.people == PEOPLE:
        tests(B)
    else:
        print(f"the bands are for {PEOPLE:,} people: no test, only the description")
    describe(B)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
