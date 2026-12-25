"""145 tests of the variables that version 1.1 adds to IDAN, IDAP, RAS and IND, and of the grades in UDG, against published numbers.

The tests are in tests_1_1.csv, one a line: J1 to J48 are the job variables, I1 to I93 the income variables, G1 to G4 the grades.
The file was written before any code of these variables existed, and committed with this program before the first build of them.
Its sha256 is written below, and the program stops if the file is another one.

- Every test compares a SHARE of people (or of main jobs) in Datamark with the published share. A test about a quartile or a
  decile asks what share lies at or below the published amount.
- Band: the published share plus or minus 2.576 binomial standard errors (99 per cent) for the number of people in the group in
  version 1.0.0 with 100,000 people (lowest_pct and highest_pct). The verdict is about the share. The columns expected, lowest
  and highest give the same band as counts, for the number of people named in people_in_datamark; the group can have another
  size here, so they are not used.
- The numbers tested were chosen by a rule and not picked: income in 2010, 2016 and 2022; experience, ATP and the year of hiring
  in 2008 to 2011, the last years for which Statistics Denmark published them; full time in the same three years as income; the grades in 2025.
- "said in advance" is what was expected when the file was written: 51 tests were expected to miss.
- A miss stays a miss: neither a rule nor a band is changed to pass a test.
- A test whose variable is not in the files is reported as "not built" and counts neither as a pass nor as a miss. The four tests
  of KARAKTER_UDD are of this kind for as long as the register UDG is not made.

Sources (Statistics Denmark, free reuse with source: https://www.dst.dk/da/presse/kildeangivelse): the tables attached to its pages on
the high-quality variables of IDA ("HQ table" in the file; the addresses are in experience.json), and StatBank tables RAS305
(https://www.statistikbanken.dk/RAS305), INDKP201 (.../INDKP201) and STATUSV6 (.../STATUSV6). The groups:
- people with ATP: ATPXX above 0. Main jobs: rows with TYPE_2008 = H. People above zero: ERHVER or ERHVER79 above 0.
- employees: rows of RAS with PRIMAER_STATUS_KODE 1 and SOC_STATUS_KODE 131 to 136, as on the page of HELTID_32_KODE.
- people with the income: rows of IND where the amount is not 0, of all people in IND (aged 15 or more).
- grades: people in BEF aged 28 to 30 with a row in UDG; "completed a higher education" is a HFAUDD of level H40 or above.

Run: python3 sandbox/check_additions.py [<folder of CSVs of a build of 100,000 people>] [J|I|G ...]
At another size the shares are printed without a verdict, because the bands are for 100,000 people."""
import csv, hashlib, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.join(HERE, "tests_1_1.csv")
SHA256 = "a8492039b27be1d09bf3f42c2145568d1fa6fd821c344b701a97d2c52c38e90e"
PEOPLE = 100_000
_cache = {}


def read(folder, name, cols):
    """The columns of a file as text, or None when the file or one of the columns is not there."""
    key = (folder, name, tuple(cols))
    if key not in _cache:
        path, out = os.path.join(folder, name + ".csv"), None
        if os.path.exists(path):
            with open(path, encoding="utf-8", newline="") as fh:
                rows = csv.reader(fh)
                head = next(rows)
                if all(c in head for c in cols):
                    at = [head.index(c) for c in cols]
                    out = [[r[i] for i in at] for r in rows]
        _cache[key] = out
    return _cache[key]


def amount(what):
    """The published amount in brackets: "P20 (616)", "P50 (12.069)", "median (50,500 kr.)"."""
    return int(re.sub(r"\D", "", re.search(r"\(([^)]*)\)", what).group(1)))


def share(folder, t):
    """(people the test is true for, people in the group), or None when the variable is not in the files."""
    v, what, y, group = t["variable"], t["what"], int(t["year"]), t["group"]
    if v in ("ATPXX", "ERHVER", "ERHVER79"):
        rows = read(folder, f"IDAP{y}", [v])
        if rows is None:
            return None
        x = [float(r[0] or 0) for r in rows]
        if group == "everybody":
            return sum(a > 0 for a in x), len(x)
        assert group in ("people with ATP", "people above zero"), t
        x = [a for a in x if a > 0]
        return sum(a <= amount(what) for a in x), len(x)
    if v in ("ATP_BELOEB", "ANSAAR"):
        rows = read(folder, f"IDAN{y}", ["TYPE_2008", v])
        if rows is None:
            return None
        assert group == "main jobs", t
        x = [int(r[1]) for r in rows if r[0] == "H"]
        if v == "ATP_BELOEB":
            return sum(a <= amount(what) for a in x), len(x)
        most = int(re.fullmatch(r"main jobs held at most (\d+) years", what).group(1))
        return sum(y - a <= most for a in x), len(x)
    if v == "HELTID_32_KODE":
        rows = read(folder, f"RAS{y}11", ["KOEN", "PRIMAER_STATUS_KODE", "SOC_STATUS_KODE", v])
        if rows is None:
            return None
        x = [r[3] for r in rows if r[0] == {"men": "1", "women": "2"}[group] and r[1] == "1" and 131 <= int(r[2]) <= 136]
        return x.count("1"), len(x)
    if v == "KARAKTER_UDD":
        rows = read(folder, "UDG202609", ["PNR", v])
        if rows is None:
            return None
        level = {c: int(lv[1:]) for c, lv in read(folder, "hfaudd_levels", ["HFAUDD", "level"])}
        done = {q: level[c] >= 40 for q, c in read(folder, f"UDDA{y}09", ["PNR", "HFAUDD"])}
        age = {q: int(a) for q, a in read(folder, f"BEF{y}12", ["PNR", "ALDER"])}
        want = {"completed a higher education": True, "no higher education registered": False}[group]
        x = [int(k) for q, k in rows if 28 <= age.get(q, 0) <= 30 and done.get(q, False) == want]
        low = what.startswith("grade below 5")
        assert low or what.startswith("grade 9 or more"), t
        return sum(a < 50 if low else a >= 90 for a in x), len(x)      # KARAKTER_UDD is the average times ten
    parts = v.split(" + ")                                             # ADAGP + BDAGP: the two together
    rows = read(folder, f"IND{y}12", ["PNR"] + parts)
    if rows is None:
        return None
    x = [(r[0], sum(float(a or 0) for a in r[1:])) for r in rows]
    if what == "people with the income":
        sex = dict(read(folder, f"BEF{y}12", ["PNR", "KOEN"]))
        s = {"men": "1", "women": "2"}[group]
        return sum(a != 0 for q, a in x if sex[q] == s), sum(sex[q] == s for q, _ in x)
    assert group == "people with the income", t
    x = [a for _, a in x if a != 0]
    return sum(a <= amount(what) for a in x), len(x)


def main(folder, parts):
    if hashlib.sha256(open(TESTS, "rb").read()).hexdigest() != SHA256:
        sys.exit("check_additions.py: tests_1_1.csv is not the file that was fixed before the build")
    people = len(read(folder, "BEF200712", ["PNR"]))
    judge = people == PEOPLE
    print(f"{folder}: {people:,} people at the start" + ("" if judge else f"; the bands are for {PEOPLE:,}, so there is no verdict"))
    n, missed, surprises = Counter(), [], []
    for t in csv.DictReader(open(TESTS, encoding="utf-8", newline="")):
        if parts and t["test"][0] not in parts:
            continue
        got = share(folder, t)
        line = f"{t['test']:<4}{t['variable']:<15}{t['year']}  {t['what'] + ', ' + t['group']:<92}published {float(t['published_pct']):6.2f}%  band {float(t['lowest_pct']):5.2f}-{float(t['highest_pct']):5.2f}"
        if got is None or got[1] == 0:
            verdict, line = "not built", line + "  not built"
        else:
            pct = 100 * got[0] / got[1]
            verdict = ("pass" if float(t["lowest_pct"]) <= pct <= float(t["highest_pct"]) else "MISS") if judge else "no verdict"
            line += f"  got {pct:6.2f}% ({got[0]:,} of {got[1]:,})  {verdict}"
        n[verdict] += 1
        if verdict == "MISS":
            missed.append(t["test"])
        if (verdict, t["said_in_advance"]) in (("MISS", "pass expected"), ("pass", "miss expected")):
            surprises.append(t["test"])
        print(f"{line}  (said in advance: {t['said_in_advance']})")
    print(f"{sum(n.values())} tests: " + ", ".join(f"{k} {v}" for k, v in sorted(n.items())))
    print("missed:", ", ".join(missed) or "none")
    print("against what was said in advance:", ", ".join(surprises) or "none")


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a not in ("J", "I", "G")]
    main(names[0] if names else os.path.join(HERE, "out"), [a for a in sys.argv[1:] if a in ("J", "I", "G")])
