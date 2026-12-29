"""Checks of the firms' survey of research (FUI2008, FUI_FORSK2009 to 2024): the finished files counted again, 12 tests, and that research leads to nothing.

Written and committed before the first line of the code that makes these files (research_register.py) and before any build with them.
1. What must hold at any size, counted with other code than the one that writes the files. Exit code 1 if one of these fails.
   One row per firm; only firms of the frame: divisions 05 to 39, 41 to 43, 46, 49 to 53, 58 to 66 and 69 to 75 with 6 full-time employees, or 3 in 21, 26, 62 and 72; every firm of the frame
   with 100 full-time employees or a turnover above 1 billion kroner is there. The weights are 1 for these and above 500 full-time employees, at least 1 for all, and add up to the firms of the frame.
   The four costs add up to U_TOTAL; money for research and people who do it go together; full-time years are no more than people; wages for research are at most half of the firm's pay; only a firm
   that does research has a department for it; the suppliers that were not asked for in 2015 to 2018 hold -9999, and the names of those years are -9999 or not there in the others.
   Weighted, each cost, the purchases by supplier, the people and the full-time years add up to the published number of the size class over 57 (the people of Denmark for each person here), as far as whole
   firms and people allow; a shortfall is allowed only where no firm of the class does research (or buys it), or all of them are at their limit (half of the pay; a quarter of the turnover; all employees).
   After 2022, when FIRM has ended, the firms are those of FIRM2022 that still have a job in IDAN.
   Wages for research per full-time year of research are within two times of the published figure of the size class, in at least nine of ten firm-years with a full year or more (added on 29 December 2026 after a review,
   before the code that it led to: one large firm paid 3 million kroner per full-time year and another 0.34).
2. 12 tests (tests_research.csv): the share of four industries in the money for own research. The draw knows sizes and four industries that do more research, not these shares. The bands are 99 per cent of the
   sampling noise around the published share, wide because a handful of firms carry the money, and were fixed on 28 December 2026, before the code. For another size than 100,000 people there is no verdict.
3. That research means nothing. Datamark plants no effect of research, so a firm must not pay, employ or sell differently from the year in which it is first seen doing (or buying) research. Built like part 3 of
   check_foreign_firms.py: firms first seen in 2011 to 2019, in FIRM with employees from three years before to three after, against firms of the same section that are not seen with it up to the end of that
   year and had the same class of full-time employees (3, 6, 10, 50, 100) in each year from three before to the year itself, because the class decides who is asked; pay per full-time employee, full-time employees and turnover per
   employee, in logarithms, moved from the year before. The band is 1 per cent for all 36 numbers together (Bonferroni). Few firms, so only large effects would be found.

Run: python3 sandbox/check_research.py [<folder of CSVs>]"""
import csv, json, math, os, sys
from collections import Counter, defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE, YEARS, FIRM_LAST = 100_000, range(2008, 2025), 2022
FRAME = {*range(5, 40), *range(41, 44), 46, *range(49, 54), *range(58, 67), *range(69, 76)}
MORE_RESEARCH = {21, 26, 62, 72}
CLASSES = ("3010", "3020", "3030", "3040")                  # full-time employees: below 10, 10 to 49, 50 to 249, 250 and more
COSTS = {"U_LON": "30", "U_OEVDRIFT": "40", "U_ANLAEG": "60", "U_APP": "70"}
SUPPLIERS = "K_DK_ER_KONC K_DK_ER_ANDRE K_DK_HL K_DK_GTS K_DK_OFF_FORSKINST K_DK_ANDRE K_U_ER_KONC K_U_ER_ANDRE K_U_OFF".split()
LATER = ["K_DK_KONS_VIRK", "K_U_ER_KONS_VIRK"]
SHORT = ["K_EGEN_KONC", "K_HL", "K_ANDRE_ER_KONS", "K_ANDRE"]
INDUSTRIES = {"1010": range(10, 34), "1060": range(58, 64), "1070": range(64, 67), "1080": range(69, 83)}
size_class = lambda n: CLASSES[(n >= 10) + (n >= 50) + (n >= 250)]
bad = Counter()


def ok(what, good, more=""):
    if not good:
        bad[what] += 1
        if bad[what] <= 3:
            print(f"  FAILS: {what} {more}")


def columns(y):
    if y == 2008:
        return "CVRNR CW07 FOU_AFD U_LON U_OEVDRIFT U_ANLAEG U_APP P_TOTAL P_FORSK A_TOTAL A_FORSK".split() + SUPPLIERS + ["K_TOTAL"]
    return "CVRNR CW FOU_AFD U_LON U_OEVDRIFT U_ANLAEG U_APP U_TOTAL P_TOTAL P_FORSK A_TOTAL A_FORSK P_ANDET_TEK A_ANDET_TEK".split() + SUPPLIERS + LATER + ["FUI_ANSATTE", "FUI_HOVED_BRA07"] + (SHORT if y in range(2015, 2019) else SHORT[-1:] if y > 2018 else [])


def files_of(read, firm, denmark, R):
    print("year: firms asked, in the frame, asked for certain | do research, buy it (weighted, per cent) | own research, weighted, million kroner (published over 57) | bought (published) | largest firm's share of the money")
    does, buys, shares, per_year = {}, {}, {}, []
    for y in YEARS:
        name = "FUI2008" if y == 2008 else f"FUI_FORSK{y}"
        rd = read(name)
        ok(f"{name}: the columns", rd.fieldnames == columns(y), str(rd.fieldnames))
        rows, f = {}, firm[y]
        frame = {c for c, r in f.items() if r["d"] in FRAME and r["fte"] >= (3 if r["d"] in MORE_RESEARCH else 6)}
        sure = {c for c in frame if f[c]["fte"] >= 100 or f[c]["oms"] > 1_000_000_000}
        lots = [k for k in rd.fieldnames if k.startswith("K_") and k != "K_TOTAL"]
        for r in rd:
            c = r["CVRNR"]
            ok(f"{name}: a firm twice", c not in rows, c)
            ok(f"{name}: a firm that is not in the frame", c in frame, c)
            if y > 2008:
                ok(f"{name}: employees and industry", (int(r["FUI_ANSATTE"]), r["FUI_HOVED_BRA07"]) == (f[c]["n"], f[c]["b"]), c)
            for k in lots:
                gone = r[k] == "-9999"
                ok(f"{name}: -9999 where the question was asked, or an amount where it was not", gone == ((k in SUPPLIERS + LATER and k != "K_DK_GTS") if y in range(2015, 2019) else k == "K_ANDRE"), f"{c} {k}")
            x = {k: float(v) for k, v in r.items() if k not in ("CVRNR", "FUI_HOVED_BRA07")}
            x["w"] = x["CW07" if y == 2008 else "CW"]
            x["own"], x["bought"] = sum(x[k] for k in COSTS), sum(max(0, x[k]) for k in lots)
            ok(f"{name}: the sums of the costs, the people and the purchases", x.get("U_TOTAL", x["own"]) == x["own"] and x.get("K_TOTAL", x["bought"]) == x["bought"] and (y == 2008 or x["P_TOTAL"] == x["P_FORSK"] + x["P_ANDET_TEK"] and abs(x["A_TOTAL"] - x["A_FORSK"] - x["A_ANDET_TEK"]) < 0.01), c)
            ok(f"{name}: a number below 0", all(v >= 0 or v == -9999 and k in lots for k, v in x.items()), c)
            ok(f"{name}: money without people, or people without money", (x["own"] > 0) == (x["P_TOTAL"] > 0) == (x["A_TOTAL"] > 0) == (x["U_LON"] > 0), c)
            ok(f"{name}: more full-time years than people, or more people than employees", x["A_TOTAL"] <= x["P_TOTAL"] and x["A_FORSK"] <= x["P_FORSK"] <= x["P_TOTAL"] <= max(1, f[c]["n"]), c)
            ok(f"{name}: wages for research above half of the pay", 1000 * x["U_LON"] <= 0.5 * f[c]["pay"] + 1000, c)
            ok(f"{name}: purchases above a quarter of the turnover", 1000 * x["bought"] <= 0.25 * f[c]["oms"] + 1000 * len(lots), c)
            ok(f"{name}: the department for research", r["FOU_AFD"] in ("0", "1") and (r["FOU_AFD"] == "0" or x["own"] > 0), c)
            ok(f"{name}: the weight", x["w"] >= 1 and (x["w"] == 1 or c not in sure and f[c]["fte"] <= 500), c)
            rows[c] = x
        ok(f"{name}: a firm that is always asked is not there", sure <= set(rows), str(len(sure - set(rows))))
        ok(f"{name}: the weights add up to the frame", abs(sum(x["w"] for x in rows.values()) - len(frame)) < 0.01 * len(rows) + 0.01, f"{sum(x['w'] for x in rows.values()):.2f} {len(frame)}")
        goal_all, got_all = Counter(), Counter()
        for s in CLASSES:
            here = {c: x for c, x in rows.items() if size_class(f[c]["fte"]) == s}
            top = max((x["w"] for x in here.values()), default=0)
            every = sum(x["w"] for x in here.values())
            def adds(what, k, goal, who, limit):
                got = sum(x["w"] * max(0, x[k]) for x in who.values())
                goal_all[what] += goal
                got_all[what] += got
                if who:
                    near = {"money": every + 0.002 * goal, "people": top + 0.02 * goal}[limit[0]]
                    full = all(limit[1](c, x) for c, x in who.items())
                    ok(f"{name}: {k} by size does not add up to the published number", goal - near <= got <= goal + near or got < goal and full or got > goal and all(x[k] <= 1 for x in who.values()), f"{s}: {got:,.0f} and {goal:,.0f}")
            own, buy = {c: x for c, x in here.items() if x["own"]}, {c: x for c, x in here.items() if x["bought"]}
            usual = 1000 * R["cost"][s]["30"][str(y)] / R["persons"][s]["A_TOTAL"][str(y)]
            per_year += [(x["U_LON"] / x["A_TOTAL"], x["U_LON"] / x["A_TOTAL"] / usual) for x in own.values() if x["A_TOTAL"] >= 1]
            for k, t in COSTS.items():
                adds("own", k, 1000 * R["cost"][s][t][str(y)] / denmark[y], own, ("money", lambda c, x, k=k: k == "U_LON" and 1000 * x["U_LON"] >= 0.5 * f[c]["pay"] - 1000))
            for k in lots:
                if k in R["suppliers"][s] and str(y) in R["suppliers"][s][k]:
                    adds("bought", k, 1000 * R["suppliers"][s][k][str(y)] / denmark[y], buy, ("money", lambda c, x: 1000 * x["bought"] >= 0.25 * f[c]["oms"] - 1000 * len(lots)))
            for k in ("P_TOTAL", "P_FORSK", "A_TOTAL", "A_FORSK"):
                adds(k, k, R["persons"][s][k][str(y)] / denmark[y], own, ("people", lambda c, x, k=k: x[k] >= {"P_TOTAL": f[c]["n"], "P_FORSK": x["P_TOTAL"], "A_TOTAL": x["P_TOTAL"], "A_FORSK": x["P_FORSK"]}[k]))
        w = sum(x["w"] for x in rows.values())
        pct = lambda k: 100 * sum(x["w"] for x in rows.values() if x[k]) / w
        money = sum(x["w"] * x["own"] for x in rows.values())
        print(f"  {y}: {len(rows)} {len(frame)} {len(sure)} | {pct('own'):.1f} ({100 * R['own_research'][str(y)]:.0f}) {pct('bought'):.1f} ({100 * R['bought'][str(y)]:.0f}) | {got_all['own'] / 1e3:,.0f} ({goal_all['own'] / 1e3:,.0f}) | {got_all['bought'] / 1e3:,.0f} ({goal_all['bought'] / 1e3:,.0f}) | "
              f"{max((x['w'] * x['own'] for x in rows.values()), default=0) / max(money, 1):.2f}; people {got_all['P_TOTAL']:,.0f} ({goal_all['P_TOTAL']:,.0f}), full-time years {got_all['A_TOTAL']:,.0f} ({goal_all['A_TOTAL']:,.0f})")
        does[y], buys[y] = {c for c, x in rows.items() if x["own"]}, {c for c, x in rows.items() if x["bought"]}
        for i, ds in INDUSTRIES.items():
            shares[f"F1_{i}_{y}"] = sum(x["w"] * x["own"] for c, x in rows.items() if f[c]["d"] in ds) / max(money, 1)
    near, pay = sum(0.5 <= x <= 2 for _, x in per_year), sorted(p for p, _ in per_year)
    print(f"  wages per full-time year of research, thousands of kroner, {len(pay)} firm-years with a full year or more: {pay[0]:,.0f} at least, {pay[len(pay) // 4]:,.0f}, {pay[len(pay) // 2]:,.0f} and {pay[3 * len(pay) // 4]:,.0f} at the quarters, {pay[-1]:,.0f} at most; "
          f"{100 * near / len(pay):.0f} per cent within two times of the published figure of the size class")
    ok("wages per full-time year of research are far from the published figure", near >= 0.9 * len(pay), f"{near} of {len(pay)}")
    print("  all hold" if not bad else f"  {len(bad)} fail")
    return does, buys, shares


def no_effect(firm, does, buys):
    limit, edges = NormalDist().inv_cdf(1 - 0.01 / 36 / 2), (3, 6, 10, 50, 100)
    print(f"no effect of research: how firms moved against others, in per cent; band {limit:.2f} standard errors")
    value = {(c, y): (math.log(r["pay"] / r["fte"]), math.log(r["fte"]), math.log(r["oms"] / r["fte"])) for y in range(YEARS[0], FIRM_LAST + 1) for c, r in firm[y].items() if r["fte"] > 0 and r["pay"] > 0 and r["oms"] > 0}
    for what, files in (("research of their own", does), ("research bought from others", buys)):
        first, add, events = {}, defaultdict(lambda: [0.0, 0.0, 0.0]), 0
        for y in sorted(files):
            for c in files[y]:
                first.setdefault(c, y)
        for e in range(2011, 2020):
            cells = defaultdict(list)
            for c, r in firm[e].items():
                if first.get(c, 9999) >= e and all((c, e + k) in value for k in range(-3, 4)):
                    cells[(firm[e - 1][c]["s"], *(sum(firm[e + k][c]["fte"] >= z for z in edges) for k in range(-3, 1)))].append(c)
            for who in cells.values():
                n, n1 = len(who), sum(first.get(c) == e for c in who)
                if not 0 < n1 < n:
                    continue
                events += n1
                w = n1 * (n - n1) / n
                for v in range(3):
                    for k in (-3, -2, 0, 1, 2, 3):
                        x = [100 * (value[c, e + k][v] - value[c, e - 1][v]) for c in who]
                        m = sum(x) / n
                        a = add[v, k]
                        a[0] += w * (sum(q for c, q in zip(who, x) if first.get(c) == e) / n1 - sum(q for c, q in zip(who, x) if first.get(c) != e) / (n - n1))
                        a[1] += w * sum((q - m) ** 2 for q in x) / (n - 1)
                        a[2] += w
        print(f"  {what}: {events} firms are first seen with it")
        for v, title in enumerate(("pay", "employees", "turnover")):
            line = []
            for k in (-3, -2, 0, 1, 2, 3):
                d, var, w = add[v, k]
                if w and var:
                    z = d / var ** 0.5
                    line.append(f"{k:+d}: {d / w:+.1f} (z {z:+.1f})")
                    if abs(z) > limit:
                        bad[f"{title} moves around the first {what}"] += 1
            print(f"    {title:10}", "  ".join(line))


def main(folder):
    def read(name):
        return csv.DictReader(open(os.path.join(folder, name + ".csv"), encoding="utf-8", newline=""))
    R = json.load(open(os.path.join(HERE, "research.json"), encoding="utf-8"))
    people = sum(1 for _ in read("BEF200712"))
    print(f"{folder}: {people:,} people")
    denmark = {y: R["people"][str(y + 1)] / sum(1 for _ in read(f"BEF{y}12")) for y in YEARS}
    firm = {y: {r["CVRNR"]: dict(fte=float(r["GF_AARSV"]), n=int(r["GF_ANSATTE"]), oms=int(r["GF_OMS"]), pay=int(r["GF_LGAGMV"]), b=f"{int(r['GF_BRANCHE']):06d}", d=int(r["GF_BRANCHE"]) // 10000, s=r["GF_GR019_DB07"]) for r in read(f"FIRM{y}")}
            for y in range(YEARS[0], FIRM_LAST + 1)}
    for y in range(FIRM_LAST + 1, YEARS[-1] + 1):
        jobs = {r["CVRNR"] for r in read(f"IDAN{y}")}
        firm[y] = {c: r for c, r in firm[FIRM_LAST].items() if c in jobs}
    does, buys, shares = files_of(read, firm, denmark, R)
    print("tests against published numbers" + ("" if people == PEOPLE else f" (the bands are for {PEOPLE:,} people: no verdict)"))
    passed, n = 0, 0
    for r in csv.DictReader(open(os.path.join(HERE, "tests_research.csv"), encoding="utf-8")):
        got = shares[r["id"]]
        good = float(r["low"]) <= got <= float(r["high"])
        passed, n = passed + good, n + 1
        print(f"  {r['id']:12} {r['what']:55} {r['year']} {got:.3f} | {float(r['expected']):.3f} [{float(r['low']):.3f} to {float(r['high']):.3f}]" + (("  pass" if good else "  MISS") if people == PEOPLE else ""))
    if people == PEOPLE:
        print(f"  {passed} of {n} pass")
    no_effect(firm, does, buys)
    if bad:
        print("FAILED: " + "; ".join(list(bad)[:20]))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
