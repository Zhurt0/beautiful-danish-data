"""Checks of the deduction for work in the home (INDSLUT): the finished files counted again from the CSV files, and six tests.

Written and committed before the first line of the code that makes these files (deduction_register.py) and before any build with them.
1. What must hold in every year, at any size. Exit code 1 if one of these fails:
   - a row for each person in IND of the year, in the same order, and nobody else;
   - the amount is a whole number of kroner, at least 0 and at most the ceiling of the year (the law; deduction.json has it with its sources);
   - it is a part of LIGNFRDP, as Statistics Denmark says: never more than LIGNFRDP less FRADRAGBES;
   - nobody under 18 on 31 December has it;
   - the amounts add up to the published sum of the year (StatBank PSKAT2) per taxpayer times the rows, to within one person's ceiling;
   - those who have it have 60 per cent of the ceiling on average (STYLISED; in 2021 60 per cent of the ceiling of 2020), to within one per cent or one person.
2. Six tests against the published number of rows (tests_deduction.csv). All six are known to miss, because the real file has children and people abroad; they stand here so that
   nobody forgets it. For another size than 100,000 people the numbers are shown without a verdict. A seventh test rests on a number whose owner states no terms of reuse; it is not here.

Run: python3 sandbox/check_deduction.py [<folder of CSVs>]"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE, YEARS, MEAN = 100_000, range(2011, 2026), 0.6
bad = []


def ok(what, good, more=""):
    if not good:
        bad.append(what)
        print(f"  FAILS: {what} {more}")


def main(folder):
    def read(name):
        return csv.DictReader(open(os.path.join(folder, name + ".csv"), encoding="utf-8", newline=""))
    D = json.load(open(os.path.join(HERE, "deduction.json"), encoding="utf-8"))
    people = sum(1 for _ in read("BEF200712"))
    print(f"{folder}: {people:,} people\nyear: rows, people with the deduction, per cent of them who own their home, mean, at the ceiling, sum in million kroner (published, for these rows)")
    rows = {}
    for y in YEARS:
        name, top = f"INDSLUT{y}", D["ceiling"][str(y)]
        with open(os.path.join(folder, name + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            ok(f"{name}: the columns", next(rd) == ["PNR", "SRVICFRDBLB"])
            d = list(rd)
        ind = [(r["PNR"], int(r["LIGNFRDP"]) - int(r["FRADRAGBES"]), int(r["LEJEV_EGEN_BOLIG"]) > 0) for r in read(f"IND{y}12")]
        age = {r["PNR"]: int(r["ALDER"]) for r in read(f"BEF{y}12")}
        ok(f"{name}: a row for each person in IND, in the same order", [r[0] for r in d] == [r[0] for r in ind], f"({len(d)} and {len(ind)})")
        ok(f"{name}: whole kroner", all(r[1].isdigit() for r in d))
        kr = [int(r[1]) for r in d]
        ok(f"{name}: above the ceiling", max(kr) <= top, f"({max(kr)})")
        ok(f"{name}: more than there is room for in LIGNFRDP", all(k <= max(0, r[1]) for k, r in zip(kr, ind)))
        ok(f"{name}: somebody under 18", all(age[r[0]] >= 18 for r, k in zip(d, kr) if k))
        goal = D["amount"][str(y)] * 1e6 / (D["taxpayers"][str(y)] * 1e3) * len(d)
        ok(f"{name}: the sum of the year", abs(sum(kr) - goal) <= top, f"({sum(kr)}, published {goal:.0f})")
        n, mean = sum(k > 0 for k in kr), MEAN * D["ceiling"][str(2020 if y == 2021 else y)]
        ok(f"{name}: the mean of those who have it", n and abs(sum(kr) / n - mean) <= mean * max(0.01, 1 / n), f"({sum(kr) / max(n, 1):.0f}, not {mean:.0f})")
        print(f"  {y}: {len(d):,} {n:,} {100 * sum(r[2] for r, k in zip(ind, kr) if k) / max(n, 1):.0f}% {sum(kr) / max(n, 1):,.0f} {sum(k == top for k in kr):,} {sum(kr) / 1e6:.1f} ({goal / 1e6:.1f})")
        rows[y] = len(d)
    print("  all hold" if not bad else f"  {len(bad)} fail")
    print("tests against published numbers" + ("" if people == PEOPLE else f" (the bands are for {PEOPLE:,} people: no verdict)"))
    score = [0, 0]
    for r in csv.DictReader(open(os.path.join(HERE, "tests_deduction.csv"), encoding="utf-8")):
        got = rows[int(r["year"])]
        good = float(r["low"]) <= got <= float(r["high"])
        score = [score[0] + good, score[1] + 1]
        print(f"  {r['id']:8} {r['what']}, {r['year']}: {got:,} | {float(r['expected']):,.0f} [{float(r['low']):,.0f} to {float(r['high']):,.0f}]" + (("  pass" if good else "  MISS (known beforehand)") if people == PEOPLE else ""))
    if people == PEOPLE:
        print(f"  {score[0]} of {score[1]} pass")
    if bad:
        print("FAILED: " + "; ".join(bad[:20]))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
