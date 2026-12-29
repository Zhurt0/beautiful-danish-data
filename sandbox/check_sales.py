"""Checks of what manufacturers sell (VARS) and buy (VARK): the finished files counted again from the CSV files, and 27 tests against published numbers.

Written and committed before the first line of the code that makes these files (sales_register.py) and before any build with them.
1. What must hold in every year, at any size, counted with other code than the one that writes the files. Exit code 1 if one of these fails.
   VARS: one row per firm, quarter and good; only firms of FIRM in mining and manufacturing (divisions 05 to 33, without bakeries, 107120, and the mint, 321100) with 10 full-time
   employees in FIRM of the year before (2008: of the year itself, there is no file before it) or a turnover above 100 million kroner; every such firm is there, unless Statistics Denmark's own goods of its industry are 0 or the key has no good for its industry; the good is on
   Statistics Denmark's list of the year and is tied to the firm's industry; a good is sold for at least what the firm exports of it (UHDI, UH_VARER); the goods of a firm add up to its turnover times the published share
   of own goods in its industry, or to the turnover less what the firm exports of goods without a row there, if that is less; or, if the exports of these goods are more than that, to the exports.
   So the goods and those other exports are never more than the turnover. The unit is that of the list, and there is no quantity without a unit. Where the trade files measure a good in the unit of VARS (weight for tons, the second unit for the
   others, UNITS), a firm sells at least the quantity that it exports. In sales.json no quantity per krone is taken over a change of the unit, or is more than five times off the median of the good and the unit.
   VARK: one row per firm, year and good; only firms with 50 employees or a turnover of 100 million kroner, and every one of them that uses goods; goods and packaging (types 1 and 2) add up to KRHE of FIRE to 2016, then to the share of
   XVA they were in the firm's last year with KRHE, from 2022, when FIRE has ended, to their last share of the turnover; services (type 3) are at most XAO.
   After 2022, when FIRM has ended, the firms are those of FIRM2022 that still have a job in IDAN, with the turnover of 2022.
   The industry of a firm in VARS is the one it has in most years of FIRM, as in the trade files; in VARK that of the year.
2. 27 tests (tests_sales.csv): firms that report, their turnover, goods bought, rows. The bands are 99 per cent of the sampling noise and were fixed on 28 December 2026, before the code. Known
   beforehand: too many manufacturers in 2008 (S1_2008), too many firms in VARK in 2015 and 2021 (K1). A pass says little, because five firms hold half the turnover. The rows of 2015 set the number of goods, so they are no test.
   For another size than 100,000 people the numbers are shown without a verdict.

Changed on 29 December 2026 after a review, before the code that it led to: the employees of the year before, the turnover that other exports need, the quantities and the numbers of the units (each firm has one and each number one firm; only the
second half was tested before). No band moved. Three lines at the end count what is known and stays: goods that a firm sells in one year and not in the next, prices that jump, and purchases that do not fit the imports or the VAT returns.

Nothing is drawn that begins or ends in a year of its own: a firm is in a file when its size of the year says so, and keeps its goods for life. So there is no event to look around.

Run: python3 sandbox/check_sales.py [<folder of CSVs>]"""
import csv, json, os, statistics, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE, YEARS, FIRM_LAST = 100_000, range(2008, 2025), 2022
VARS = "CVRNR FAG_NR PERIODE VARENR VAERDI MAENGDE MGD_TEKST FAG_HOVED_BRA_DB07 VARETEKST BRANCHE_TEKST_LANG".split()
VARK = "AAR CVRNR VARENR VAERDI VARETYPE VARETEKST BRANCHE".split()
bad = Counter()
measure = lambda unit: ("VGT", {"tons": 1000, "kg": 1, "1000 t": 10 ** 6}[unit]) if unit in ("tons", "kg", "1000 t") else ("MGD", 10 ** 6 if unit.startswith("mill") else 1000 if unit.startswith(("1000 ", "T ", "t ", "tons ")) else 1)


def ok(what, good, more=""):
    if not good:
        bad[what] += 1
        if bad[what] <= 3:
            print(f"  FAILS: {what} {more}")


def main(folder):
    def read(name):
        return csv.DictReader(open(os.path.join(folder, name + ".csv"), encoding="utf-8", newline=""))
    S, T = (json.load(open(os.path.join(HERE, f), encoding="utf-8")) for f in ("sales.json", "trade.json"))
    names = {c: t for c, t, _ in json.load(open(os.path.join(HERE, "classifications.json"), encoding="utf-8"))["db07"]}
    people = sum(1 for _ in read("BEF200712"))
    print(f"{folder}: {people:,} people")
    firm, most = {}, defaultdict(Counter)
    for y in range(YEARS[0], FIRM_LAST + 1):
        firm[y] = {r["CVRNR"]: (float(r["GF_AARSV"]), int(r["GF_ANSATTE"]), int(r["GF_OMS"]), f"{int(r['GF_BRANCHE']):06d}") for r in read(f"FIRM{y}")}
        for c, r in firm[y].items():
            most[c][r[3]] += 1
    for y in range(FIRM_LAST + 1, YEARS[-1] + 1):
        jobs = {r["CVRNR"] for r in read(f"IDAN{y}")}
        firm[y] = {c: r for c, r in firm[FIRM_LAST].items() if c in jobs}
    industry = {c: min(n, key=lambda b: (-n[b], b)) for c, n in most.items()}
    made = lambda good, b: any(i[:2] == b[:2] for i in T["made_by"].get(good[:4], ()))
    group = lambda b: next(g for g, l in S["groups"].items() if any(b.startswith(p) for p in l))
    staff = lambda c, y: firm[y][c][0] if y == YEARS[0] else firm[min(y - 1, FIRM_LAST)].get(c, (0,))[0]
    accounts = {}
    for y in range(YEARS[0], FIRM_LAST):
        accounts[y] = {r["CVRNR" if y == 2008 else "HOVED_CVR_NR"]: {k: int(r[k]) for k in ("KRHE", "XVA", "XAO") if k in r} for r in read(f"FIRE{y}")}
    share, of_turnover, seen, units_of = {}, {}, {}, {}
    prices, lists, odd = {}, {}, Counter()
    for g, x in S["goods"].items():
        if x["per"]:
            of = defaultdict(list)
            for u, p in zip(x["unit"], x["per"]):
                if p is not None:
                    of[u].append(p)
            ok("sales.json: a quantity per krone far from the others of the good and unit", all(statistics.median(l) / 5.01 <= p <= 5.01 * statistics.median(l) for l in of.values() for p in l), g)
            ok("sales.json: a quantity per krone taken over a change of the unit", not any(a != b and None not in (a, b, p, q) and p == q for a, b, p, q in zip(x["unit"], x["unit"][1:], x["per"], x["per"][1:])), g)
    print("year: VARS firms, rows, turnover, own goods, exports of these goods and of all goods of these firms, million kroner | VARK firms, rows, goods, packaging, services, million kroner")
    for y in YEARS:
        # ---------- sales ----------
        name = f"VARS{y}"
        sold, keys, n, unit, amount = defaultdict(float), set(), Counter(), S["units"], Counter()
        here = {c for c, r in firm[y].items() if 5 <= int(industry[c][:2]) <= 33 and industry[c] not in ("107120", "321100") and (staff(c, y) >= 10 or r[2] > 100_000_000)}
        rd = read(name)
        ok(f"{name}: the columns", rd.fieldnames == VARS)
        for r in rd:
            c, g, b = r["CVRNR"], r["VARENR"], r["FAG_HOVED_BRA_DB07"]
            keys.add((c, r["PERIODE"], g))
            n[c] += 1
            sold[c, g] += int(r["VAERDI"])
            ok(f"{name}: a firm that does not report", c in here, c)
            ok(f"{name}: one number of the unit for each firm", r["FAG_NR"] and seen.setdefault(r["FAG_NR"], c) == c and units_of.setdefault(c, r["FAG_NR"]) == r["FAG_NR"], c)
            if r["MAENGDE"]:
                amount[c, g] += float(r["MAENGDE"])
            ok(f"{name}: the industry", b == industry.get(c) and r["BRANCHE_TEKST_LANG"] == names[b], c)
            ok(f"{name}: the first day of a quarter", r["PERIODE"] in (f"{y}-01-01", f"{y}-04-01", f"{y}-07-01", f"{y}-10-01"), r["PERIODE"])
            x = S["goods"].get(g)
            ok(f"{name}: a good that is not on the list of the year", x and len(g) == 10 and g.endswith("00") and x["unit"][y - YEARS[0]] is not None, g)
            ok(f"{name}: a good that the industry does not make", made(g, b), f"{c} {b} {g}")
            u = unit[x["unit"][y - YEARS[0]]]
            ok(f"{name}: text and unit of the good", r["VARETEKST"] == x["text"] and r["MGD_TEKST"] == u, g)
            ok(f"{name}: value and quantity", int(r["VAERDI"]) >= 1 and (r["MAENGDE"] == "" or u != "-" and float(r["MAENGDE"]) > 0), f"{c} {g}")
        ok(f"{name}: a firm, quarter and good twice", len(keys) == sum(n.values()))
        away, all_away, sent = Counter(), Counter(), Counter()
        for r in read(f"UHDI{y}" if y < 2010 else f"UH_VARER{y}"):
            if r["IE"] == "2" and r["CVRNR"] in n:
                away[r["CVRNR"], r["VARE"] + "00"] += int(r["VRD"])
                all_away[r["CVRNR"]] += int(r["VRD"])
                x = S["goods"].get(r["VARE"] + "00")
                if x and x["unit"][y - YEARS[0]] is not None and unit[x["unit"][y - YEARS[0]]] != "-":
                    column, by = measure(unit[x["unit"][y - YEARS[0]]])
                    sent[r["CVRNR"], r["VARE"] + "00"] += int(r[column] or 0) / by
        total, abroad = Counter(), Counter()
        for (c, g), v in sold.items():
            total[c] += v
            abroad[c] += away[c, g]
            ok(f"{name}: a good sold for less than the firm exports of it", 1000 * v >= away[c, g], f"{c} {g} {v} {away[c, g]}")
            ok(f"{name}: a smaller quantity sold than exported", amount[c, g] >= 0.999999 * sent[c, g], f"{c} {g} {amount[c, g]} {sent[c, g]}")
        listed = {g for g, x in S["goods"].items() if x["unit"][y - YEARS[0]] is not None}
        for c in here:
            own = min(S["own_share"][group(industry[c])][y - YEARS[0]] * firm[y][c][2], firm[y][c][2] - (all_away[c] - abroad[c])) / 1000
            if c in n:
                goal = max(own, abroad[c] / 1000)
                ok(f"{name}: the goods of a firm add up to its own goods", goal - n[c] <= total[c] <= goal + n[c], f"{c}: {total[c]} and {goal:.0f}, {n[c]} rows")
                ok(f"{name}: more than the turnover, with the exports of goods that have no row", total[c] + (all_away[c] - abroad[c]) / 1000 <= firm[y][c][2] / 1000 + n[c], c)
            else:
                ok(f"{name}: a firm that reports is not there", own < 1 or not any(made(g, industry[c]) for g in listed), f"{c} {industry[c]}")
        for (c, g), v in sold.items():
            if amount[c, g]:
                prices[c, g, y] = unit[S["goods"][g]["unit"][y - YEARS[0]]], v / amount[c, g]
                old = prices.get((c, g, y - 1))
                if old and old[0] == prices[c, g, y][0]:
                    odd["pairs"] += 1
                    odd["jumps"] += not 0.2 <= prices[c, g, y][1] / old[1] <= 5
            lists.setdefault((c, y), set()).add(g)
        for c in n:
            if (c, y - 1) in lists:
                odd["years"] += 1
                odd["gone"] += bool(lists[c, y - 1] - lists[c, y])
        turnover = sum(firm[y][c][2] for c in n if c in firm[y])
        line = f"  {y}: {len(n)} {sum(n.values()):,} {turnover / 1e6:,.0f} {sum(total.values()) / 1e3:,.0f} {sum(abroad.values()) / 1e6:,.0f} {sum(all_away.values()) / 1e6:,.0f}"
        got[f"S1_{y}"], got[f"S2_{y}"], got[f"S3_{y}"] = len(n), turnover / 1e6, sum(n.values())
        # ---------- purchases ----------
        name = f"VARK{y}"
        bought, keys, firms = defaultdict(Counter), Counter(), set()
        here = {c for c, r in firm[y].items() if 5 <= int(r[3][:2]) <= 33 and (r[1] >= 50 or r[2] >= 100_000_000)}
        rd = read(name)
        ok(f"{name}: the columns", rd.fieldnames == VARK)
        for r in rd:
            c, g = r["CVRNR"], r["VARENR"]
            keys[c, g] += 1
            firms.add(c)
            bought[c][r["VARETYPE"]] += int(r["VAERDI"])
            ok(f"{name}: a firm that does not report", c in here, c)
            ok(f"{name}: year and industry", r["AAR"] == str(y) and c in firm[y] and r["BRANCHE"] == firm[y][c][3], c)
            x = S["inputs"].get(g)
            ok(f"{name}: a good that nobody bought that year in the published table", x and len(g) == 6 and x["value"][y - YEARS[0]], g)
            ok(f"{name}: type and text of the good", x and (r["VARETYPE"], r["VARETEKST"]) == (x["type"], x["text"]), g)
            ok(f"{name}: the value", int(r["VAERDI"]) >= 1, c)
        ok(f"{name}: a firm and good twice", max(keys.values(), default=1) == 1)
        now = accounts.get(y, {})
        for c in set(now) & set(firm[y]):
            a = now[c]
            if "KRHE" in a and a["XVA"] > 0:
                share[c] = a["KRHE"] / a["XVA"]
        middle = sorted(share[c] for c in here if c in share)
        middle = middle[len(middle) // 2] if middle else 0
        for c in here:
            a = now.get(c)
            goods = None if a is None else a["KRHE"] if "KRHE" in a else share.get(c, middle) * a["XVA"]
            if goods is not None and firm[y][c][2] > 0:
                of_turnover[c] = goods * 1000 / firm[y][c][2]
            if goods is None:
                if c not in of_turnover:
                    ok(f"{name}: a firm without accounts", c not in firms, c)
                    continue
                goods = of_turnover[c] * firm[y][c][2] / 1000
            mine = bought[c]["1"] + bought[c]["2"]
            ok(f"{name}: goods and packaging against the accounts", abs(mine - goods) <= 1.5, f"{c}: {mine} and {goods:.1f}")
            if a:
                ok(f"{name}: services above other costs in the accounts", bought[c]["3"] <= a["XAO"] + 1, c)
        came, vat = Counter(), Counter()
        for r in read(f"FIKS{y}12") if y <= FIRM_LAST else ():
            vat[r["CVRNR"]] += int(r["KOB_IALT"])
        for r in read(f"UHDI{y}" if y < 2010 else f"UH_VARER{y}"):
            if r["IE"] == "1" and r["CVRNR"] in firms and r["VARE"] in S["key"]:
                came[r["CVRNR"]] += int(r["VRD"]) / 1000
        for c in firms:
            mine = bought[c]["1"] + bought[c]["2"]
            odd["importers"] += came[c] > 0
            odd["import more"] += came[c] > mine
            odd["in FIKS"] += c in vat
            odd["buy more than FIKS"] += c in vat and mine > vat[c] + 1
        s = Counter()
        for x in bought.values():
            s.update(x)
        got[f"K1_{y}"], got[f"K2_{y}"], got[f"K3_{y}"] = len(firms), (s["1"] + s["2"]) / 1e3, sum(keys.values())
        print(line + f" | {len(firms)} {sum(keys.values()):,} {s['1'] / 1e3:,.0f} {s['2'] / 1e3:,.0f} {s['3'] / 1e3:,.0f}")
    print(f"  known, not tested: a good sold in one year is gone in the next in {odd['gone']} of {odd['years']} pairs of years of a firm; the price per unit moves more than five times in {odd['jumps']} of {odd['pairs']} pairs of years of a firm's good;\n"
          f"  a firm imports more input goods than it buys of goods in VARK in {odd['import more']} of {odd['importers']} firm-years with such imports, and buys more goods than all its purchases in FIKS in {odd['buy more than FIKS']} of {odd['in FIKS']}")
    print("  all hold" if not bad else f"  {len(bad)} fail")
    print("tests against published numbers" + ("" if people == PEOPLE else f" (the bands are for {PEOPLE:,} people: no verdict)"))
    score = defaultdict(lambda: [0, 0])
    for r in csv.DictReader(open(os.path.join(HERE, "tests_sales.csv"), encoding="utf-8")):
        g = got[r["id"]]
        good = float(r["low"]) <= g <= float(r["high"])
        score[r["id"][:2]][0] += good
        score[r["id"][:2]][1] += 1
        print(f"  {r['id']:8} {r['register']} {r['what']:50} {g:10,.0f} | {float(r['expected']):,.0f} [{float(r['low']):,.0f} to {float(r['high']):,.0f}]" + (("  pass" if good else "  MISS") if people == PEOPLE else ""))
    if people == PEOPLE:
        print("  " + "; ".join(f"{k}: {a} of {n}" for k, (a, n) in score.items()) + f"; together {sum(a for a, _ in score.values())} of {sum(n for _, n in score.values())} pass")
    if bad:
        print("FAILED: " + "; ".join(list(bad)[:20]))
    sys.exit(bool(bad))


got = {}
if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
