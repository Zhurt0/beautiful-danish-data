"""Tests of the health insurance register (SSSY) against published numbers that the draw does not use.

The list is tests_sssy.csv; this program counts and compares. Both were committed before the first line of sssy_register.py in this repository and before
any build of 100,000 people with it. A prototype outside the repository, with the choice of people and the number of contacts only, had been run on
the same people before: it passed 36 of the 82 tests in groups A to G, and no band was changed after that. So most misses are known in advance.

- Expected: the published share of the year and age (or region), times Datamark's people of that age (or region); for C, D and G by single year of age and sex.
  The age is the one reached in the year. For rows (I, J) the published rows per person of Denmark, times Datamark's people. The people do not change
  with this register, so the numbers are fixed; they hold for 100,000 people and the published seed only.
- Band: expected plus or minus 2.576 standard errors of a binomial draw (99 per cent) for people; for rows 5 per cent, by hand, because rows of a person come together; for J2 one point.
- A miss stays a miss: neither the recipe nor a band is changed to pass a test.

What the groups ask, and how far they are independent of the draw (column note). The draw gives the number of people for each kind of provider alone and never sees how many different people that makes:
- A, B: people seen by a specialist, and by a physiotherapist, chiropractor, foot therapist or psychologist, by age. The Danish Health Data Authority's count
  of the same claims. Its documentation counts X-ray (speciality 05) with the specialists and the Oefeldt centres (58) with the others, so this program does, in all years and also where KONTAKT is 0.
- C, D, G: people in contact with a general practitioner, a specialist, anybody. Weak: the totals of the same table for 2010 set two constants by hand.
  Statistics Denmark's own line for specialists holds the contacts of speciality 05 from 2021 (its parts add up only so), and this program counts them so.
- E, F: the same by region. F is expected to miss: the draw of specialists knows no regions.
- H: people with any dental service, by age. The draw takes only the total of all ages.
- I: rows of the real files by group of specialities. The rows of general practice are in the draw and not tested. I10 and I11 are expected to miss: a visit to a
  specialist is one row here with the whole fee, and a laboratory one row a year for each person.
- J: rows with YDLTID 1, and the share of rows with YDLANT 1.
Nothing published was found on how contacts spread over people, on their return from year to year, on weeks, or on the codes inside a kind.

Sources: StatBank SYGP2 (https://www.statistikbanken.dk/SYGP2) and Statistics Denmark's tables of the register (https://www.dst.dk/da/TilSalg/data-til-forskning/generelt-om-data/dokumentation-af-data/hoejkvalitetsvariable/sygesikring---ydelser/speciale,
https://www.dst.dk/extranet/ForskningVariabellister/Datasaetlister/SSSY%20-%20Sygesikring%20(6-cifret).html): reuse with the source named, https://www.dst.dk/en/presse/kildeangivelse.
Danish Health Data Authority (https://sundhedsdatabank.dk, the pages in the list): reuse with the source named, https://www.esundhed.dk/Anvendelsesvilkaar.

Run: python3 sandbox/check_sssy.py [<folder of CSVs>]     (for another size than 100,000 people the numbers are shown without a verdict)"""
import csv, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
DOCTORS = {"01", "04", "06", "07", "08", "09", "18", "19", "20", "21", "23", "24", "25", "26", "28"}
OTHERS = {"51", "53", "54", "55", "57", "58", "59", "60", "62", "63", "64", "65"}
GP = {"80", "81", "82", "83", "85", "89"}
ROWS = {"dentist": {"49", "50"}, "physiotherapist": {"51", "57", "61", "62", "65"}, "chiropractor": {"53", "64"}, "foot therapist": {"54", "55", "59", "60"}, "psychologist": {"63"},
        "specialist": {f"{k:02d}" for k in range(1, 29)}, "laboratory": {"42", "43", "44", "45", "46", "47", "48"}}
AGES = {"A": [(0, 17), (18, 39), (40, 64), (65, 74), (75, 84), (85, 120)], "H": [(18, 27), (28, 37), (38, 47), (48, 57), (58, 67), (68, 77), (78, 87)]}


def count(folder):
    """id -> what the files say."""
    read = lambda f: csv.DictReader(open(os.path.join(folder, f), encoding="utf-8"))
    lives = {}
    for y in range(2007, 2026):
        for r in read(f"BEF{y}12.csv"):
            lives.setdefault(r["PNR"], int(r["FOED_DAG"][:4]))
    got = {}
    for y in (2008, 2012, 2013, 2016, 2018, 2019, 2024):
        region = {r["PNR"]: "0" + r["REG"] for d in (y - 1, y) for r in read(f"BEF{d}12.csv")}
        who, rows, time_1, one, n = defaultdict(set), Counter(), 0, 0, 0
        with open(os.path.join(folder, f"SSSY{y}.csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            at = {v: k for k, v in enumerate(next(rd))}
            q_, s_, k_, a_, t_, c_ = (at[v] for v in ("PNR", "SPEC2", "KONTAKT", "YDLANT", "YDLTID", "BARNMAK"))
            for r in rd:
                q, s, contact = r[q_], r[s_], int(r[k_]) > 0 and r[c_] == "0"           # as in the published tables: rows with a child mark are left out
                n += 1
                rows[s] += 1
                time_1 += r[t_] == "1"
                one += r[a_] == "1"
                if s in DOCTORS and contact or s == "05":
                    who["A"].add(q)
                if s in OTHERS:
                    who["B"].add(q)
                if s in ("49", "50"):
                    who["H"].add(q)
                if contact:
                    who["G"].add(q)
                    if s in GP:
                        who["C"].add(q)
                    if s in DOCTORS or s == "05" and y >= 2021:
                        who["D"].add(q)
        def ages(g, bands, first):
            of = Counter(next((k for k, (a, b) in enumerate(bands) if a <= y - lives[q] <= b), None) for q in who[g])
            for k in range(len(bands)):
                got[f"{g}{first + k}"] = of[k]
        if y in (2016, 2024, 2019):
            for g in "AB":
                ages(g, AGES["A"], {2016: 1, 2024: 7, 2019: 13}[y])
        if y in (2018, 2024):
            for g in "CDG":
                ages(g, AGES["A"], 1 if y == 2018 else 7)
            ages("H", AGES["H"], 1 if y == 2018 else 8)
        if y == 2018:
            for g, source in (("E", "C"), ("F", "D")):
                of = Counter(region.get(q) for q in who[source])
                for k, r in enumerate(("081", "082", "083", "084", "085")):
                    got[f"{g}{k + 1}"] = of[r]
            got["J1"], got["J2"] = time_1, round(100 * one / n, 2)
        part = lambda what: sum(rows[s] for s in ROWS[what])
        got.update({2008: lambda: {"I1": part("dentist"), "I4": part("physiotherapist")}, 2012: lambda: {"I11": part("laboratory")}, 2013: lambda: {"I2": part("dentist"), "I5": part("physiotherapist")},
                    2018: lambda: {"I3": part("dentist"), "I6": part("physiotherapist"), "I7": part("chiropractor"), "I8": part("foot therapist"), "I9": part("psychologist"), "I10": part("specialist"), "I12": n},
                    2024: lambda: {"I13": n}}.get(y, dict)())
    people = sum(1 for _ in read("BEF200712.csv"))
    return got, people


def main(folder):
    got, people = count(folder)
    tests = list(csv.DictReader(open(os.path.join(HERE, "tests_sssy.csv"), encoding="utf-8")))
    if people != PEOPLE:
        for t in tests:
            print(f"{t['id']:<4} {got[t['id']]:>10}  {t['what']}")
        print(f"\n{people:,} people: the expected numbers and bands hold for {PEOPLE:,} only, so there is no verdict")
        return 0
    score = defaultdict(Counter)
    for t in tests:
        g, e, a, b = got[t["id"]], float(t["expected"]), float(t["lowest"]), float(t["highest"])
        ok = "pass" if a <= g <= b else "MISS"
        score[t["id"][0]][ok] += 1
        print(f"{t['id']:<4} {ok}  {g:>10,}  expected {e:>10,.0f}  band {a:>10,.0f} to {b:>10,.0f}  {100 * (g / e - 1):+6.1f}%  {t['what']}" + (f"  [{t['note']}]" if t["note"] else ""))
    print("\n" + "; ".join(f"{g}: {c['pass']} of {sum(c.values())}" for g, c in sorted(score.items())))
    print(f"{sum(c['pass'] for c in score.values())} of {len(tests)} pass")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
