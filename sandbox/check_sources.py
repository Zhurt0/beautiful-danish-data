"""What the new registers of 1.2 make of figures that are not published, and on what the years of the service codes rest. Written and committed before the repairs that it tests (28 December 2026).

Part 1, needs the network (`--no-network` leaves it out). StatBank writes ".." where a figure is secret or uncertain. Several fetch scripts read that as 0. This program asks StatBank for the same tables again and compares with the JSON files:
- T: kinds of goods an industry trades (TEC02DK, trade.json). A kind that is secret in every year has a share above 0, unless the total less the published kinds is 0 in every year, or the industry's total is secret and, for exports, no good
  of that kind in trade.json is made by the industry (tests_goods_industry.csv).
- W: weights and second units of goods (KN8Y, the year 2022). A good and country with a published value and a secret weight is in trade.json's value of the good.
- S: contacts and people of the health insurance register by age and sex (SYGP2, SYGK2, SYGPS2, SYGKS2, sssy.json): the ages add up to the published total, also where single ages are secret, and no secret age is 0 where what is
  left of the total is at least as large as the number of secret ages. SYGP1, regions: the same.
- P: hours absent and people paid by the hour by occupation (FRA020, LONS20, SLON21, pay.json): with a secret cause of absence the sum is above the published causes (unless the cause is 0 in all occupations together), and where the number paid by the hour is secret the share is above 0.
- F: affiliates abroad by region and industry (OFATS3, foreign_firms.json): Africa and Oceania add up to their totals of all years.
- H: families with a co-operative home (EJERFOF1, homes.json): the municipalities add up to Denmark, with the one that is secret (825).
- E: patients and visits in emergency rooms by group, sex and age (SKAD04, patients.json): the ages add up to the total of the sex wherever that is published.
- G (added with VARS and VARK, after their fetch script): what manufacturers sell and buy (VARER1, RAAV2, RAAV3, sales.json): a good whose sale is secret in a year has the value of another year or none (null), never 0; packaging and services of an industry add up to
  their published total in every year, and a secret one is not 0 where what is left of the total is at least as large as the number of secret ones.
Part 2. A service code of SSSY is in the files only in years in which a source with terms of reuse does not say that it had ended or not begun (RULES, typed here from the sources, apart from fetch_sssy.py). In sssy.json every code whose years are cut
names its source with an address, and no source is okportal.dk, which states no terms.

Run: python3 sandbox/check_sources.py [<folder of CSVs>] [--no-network]     (a Python whose urllib finds certificates)"""
import csv, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda name: json.load(open(os.path.join(HERE, name + ".json"), encoding="utf-8"))
bad, done = [], Counter()


def ok(group, what, good):
    done[group] += 1
    if not good:
        bad.append(group)
        if bad.count(group) <= 5:
            print(f"  FAILS {group}: {what}")


# codes -> first and last year, and what says so
LAW = "https://www.retsinformation.dk/eli/lta/"
DOC = "https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/laegebesoeg/sammenlignelighed"
RULES = [
    ("800106", 2008, 2010, "abolished in 2011", DOC),
    ("800120 630211 630311", 2011, 2025, "new in 2011", DOC),
    ("800107", 2008, 2014, "contacts of prevention of people of 65 and over fall by more than half from 2014 to 2015 (SYGK2, line 210)", "https://www.statistikbanken.dk/SYGK2"),
    ("531010 641021", 2008, 2016, "chiropractors: other services from 1 April 2017", DOC),
    ("542111 552140 592111 602111", 2008, 2010, "the list of foot therapists' services with these numbers was repealed on 1 June 2011", LAW + "2011/491"),
    ("491170 491171 501170 501171", 2008, 2013, "control of a diagnostic finding: no subsidy from 15 July 2013", LAW + "2013/935"),
    ("491140 491141 501140 501141", 2008, 2014, "regular examination: gone from the order of 2 April 2015", LAW + "2015/331"),
    ("501114 501115 501116 501802", 2015, 2025, "status and focused examination, biopsy: new in the order of 2 April 2015; the numbers in the annex of 581/2018", LAW + "2015/331"),
]


def codes(folder):
    K = J("sssy")
    span = {c: (a, b) for cs, a, b, _, _ in RULES for c in cs.split()}
    for c, v in K["codes"].items():
        ok("C", f"{c}: years {v[2:4]}, the sources say {span.get(c, (2008, 2025))}", tuple(v[2:4]) == span.get(c, (2008, 2025)))
        ok("C", f"{c}: no source for its years", tuple(v[2:4]) == (2008, 2025) or len(v) > 4 and str(v[4]).startswith("https://"))
    ok("C", "okportal.dk among the sources", "okportal" not in json.dumps(K))
    used = 0
    for y in range(2008, 2026):
        path = os.path.join(folder, f"SSSY{y}.csv")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            at = next(rd).index("SPECIALE")
            here = Counter(r[at] for r in rd)
        used += 1
        for c, n in here.items():
            if len(c) == 6:
                a, b = span.get(c, (2008, 2025))
                ok("C", f"SSSY{y}: {n} rows with {c}", c in K["codes"] and a <= y <= b)
    print(f"  {used} files of SSSY read")


def add_up(name, group, rows, line, have):
    """Rows of a StatBank table by age against the numbers of a JSON file: the sums, and the secret ages."""
    total, part, secret = {}, defaultdict(float), Counter()
    for r in rows:
        k = line(r)
        if r["age"] == "all":
            total[k] = r["n"]
        else:
            part[k] += r["n"] or 0
            secret[k] += r["n"] is None
    for k, n in secret.items():
        if n and total.get(k) is not None:
            v = have(k)
            ok(group, f"{name} {k}: ages {sum(v):.0f}, published total {total[k]:.0f}, published ages {part[k]:.0f}", abs(sum(v) - total[k]) <= 1.5)


def secret():
    from fetch_calibration import data, info
    # T
    T, made = J("trade"), defaultdict(set)
    for r in csv.DictReader(open(os.path.join(HERE, "tests_goods_industry.csv"), encoding="utf-8")):
        made[r["industry"][:2]].add(r["heading"])
    POST = {"food": "1.A.A.1.0-4X2-3", "raw": "1.A.A.1.2", "fuel": "1.A.A.1.3", "chemicals": "1.A.A.1.5", "materials": "1.A.A.1.6", "machines": "1.A.A.1.7X78-79", "vehicles": "1.A.A.1.78-79", "ships": "1.A.A.1.SOGF", "other": "1.A.A.1.8-9"}
    n = {(r["INDUD"], r["BRANCHEDB25UDVALG"], r["POST"], r["TID"]): r["n"] for r in data("TEC02DK", INDUD=["IMP", "EXP"], BRANCHEDB25UDVALG=["*"], POST=["*"], Tid=["*"])}
    years = sorted({k[3] for k in n})
    for d, way in (("1", "IMP"), ("2", "EXP")):
        for b, kinds in T["kinds"][d].items():
            whole = [n[way, b, "1.A.A", y] for y in years]
            left = [w - sum(n[way, b, p, y] or 0 for p in POST.values()) for w, y in zip(whole, years) if w is not None]
            for k, p in POST.items():
                if all(n[way, b, p, y] is None for y in years):
                    none = all(x <= 0 for x in left) if left else d == "2" and not any(v["kind"] == k and g[:4] in made[b[1:]] for g, v in T["goods"]["2"].items())
                    ok("T", f"{way} {b}: {k} is secret and has the share {kinds[k]}", kinds[k] > 0 or none)
    # W
    cell = defaultdict(dict)
    for u in ("99", "98"):
        for r in data("KN8Y", INDUD=["2"], VARE=["*"], LAND=["*"], ENHED=[u], Tid=["2022"]):
            if len(r["VARE"]) == 8 and len(r["LAND"]) == 2 and r["LAND"][0] != "Q" and r["LAND"].isalpha():
                cell[r["VARE"], r["LAND"]][u] = r["n"]
    whole, lost, at = Counter(), Counter(), 2022 - T["years"][0]
    for (g, _), v in cell.items():
        if v.get("99"):
            whole[g] += v["99"] / 1e6
            lost[g] += v["99"] / 1e6 * (v.get("98") is None)
    for g, v in lost.items():
        if v > 1 and g in T["goods"]["2"]:
            ok("W", f"exports of {g} in 2022: {T['goods']['2'][g]['value'][at]} million kr., published {whole[g]:.1f}, of it {v:.1f} without a weight", T["goods"]["2"][g]["value"][at] > whole[g] - v / 2)
    # S
    K, Y = J("sssy"), [str(y) for y in range(2008, 2026)]
    kinds, special = "140 150 151 152 160 170 180 210 260".split(), sorted({k[1:] for k in K["people"] if k[0] == "S"})
    for t, lines, which, mark in (("SYGP2", kinds, "people", ""), ("SYGK2", kinds, "contacts", ""), ("SYGPS2", special, "people", "S"), ("SYGKS2", sorted({k[1:] for k in K["contacts"] if k[0] == "S"}), "contacts", "S")):
        rows = data(t, **{"OMRÅDE": ["000"], "YDELSESART": lines, "ALERAMS": ["*"], "KØN": ["M", "K"], "Tid": Y})
        for r in rows:
            r["age"] = "all" if r["ALERAMS"] == "IALT" else r["ALERAMS"]
        have = lambda k: K[which].get(mark + k[0], {}).get(k[1], [[0], [0]])[k[2] == "K"]
        add_up(t, "S", rows, lambda r: (r["YDELSESART"], r["TID"], r["KØN"]), have)
        gaps = defaultdict(list)
        for r in rows:
            if r["n"] is None and r["age"] != "all" and int("".join(c for c in r["age"][:3] if c.isdigit())) < 99:
                gaps[r["YDELSESART"], r["TID"], r["KØN"]].append(int("".join(c for c in r["age"][:3] if c.isdigit())))
        for k, ages in gaps.items():
            v = have(k)
            total = next((r["n"] for r in rows if (r["YDELSESART"], r["TID"], r["KØN"]) == k and r["age"] == "all"), None)
            here = sum(r["n"] or 0 for r in rows if (r["YDELSESART"], r["TID"], r["KØN"]) == k and r["age"] != "all")
            if total is not None and total - here >= 3 * (len(ages) + 1):
                ok("S", f"{t} {k}: secret ages {ages} are 0", sum(v[a] == 0 for a in ages) <= len(ages) / 2)
    rows = data("SYGP1", **{"OMRÅDE": ["081", "082", "083", "084", "085"], "YDELSESART": ["150", "152", "170"], "ALERAMS": ["*"], "KØN": ["M", "K"], "Tid": Y})
    for r in rows:
        r["age"] = "all" if r["ALERAMS"] == "IALT" else r["ALERAMS"]
    add_up("SYGP1", "S", rows, lambda r: (r["YDELSESART"], r["TID"], r["OMRÅDE"], r["KØN"]), lambda k: K["region"]["people_by_age"][k[0]][k[1]][k[2][1:]][k[3] == "K"])
    # P
    P = J("pay")
    causes, groups = ["1100", "1200", "1300"], [str(g) for g in range(1, 10)]
    first, last = min(map(int, P["absence"])), max(map(int, P["absence"]))
    n = {tuple(r[x] for x in ("SEKTOR", "TID", "KØN", "ARBF", "FRAVAER")): r["n"] for r in data("FRA020", SEKTOR=["1047", "1048", "1016", "1025", "1020"], **{"KØN": ["1", "2"]}, FRAVAER=causes, ARBF=[*groups, "TOT"], FRAVAER1=["10"], Tid=[str(y) for y in range(first, last + 1)])}
    for (s, y, x, g, c), v in n.items():
        if v is None and n[s, y, x, g, "1100"] is not None and n[s, y, x, "TOT", c]:
            sector, form = {"1047": ("1", "0"), "1048": ("1", "1"), "1016": ("2", "0"), "1025": ("3", "0"), "1020": ("4", "0")}[s]
            known = sum(n[s, y, x, g, k] or 0 for k in causes)
            ok("P", f"absence {s} {y} sex {x} group {g}: {P['absence'][y][sector][form][x][g]}, the published causes alone {known / 100:.5f}", P["absence"][y][sector][form][x][g] > known / 100)
    for t, sectors, ys in (("SLON21", {"30": "1", "25": "2", "51": "3", "54": "4"}, range(2010, 2013)), ("LONS20", {"1046": "1", "1016": "2", "1025": "3", "1020": "4"}, range(2013, last + 1))):
        n = {tuple(r[x] for x in ("TID", "SEKTOR", "ARBF", "AFLOEN")): r["n"] for r in data(t, ARBF=groups, SEKTOR=list(sectors), AFLOEN=["FAST", "TIME"], LONGRP=["LTOT"], **{"LØNMÅL": ["ANTAL"], "KØN": ["MOK"]}, Tid=[str(y) for y in ys])}
        for (y, s, g, f), v in n.items():
            if f == "TIME" and v is None and n[y, s, g, "FAST"]:
                ok("P", f"{t} {y} sector {s} group {g}: the share paid by the hour is {P['hourly'][y][sectors[s]][g]}", P["hourly"][y][sectors[s]][g] > 0)
    # F
    mix, total = J("foreign_firms")["industries_by_region"], Counter()
    for r in data("OFATS3", LANDE=["E4", "F7"], BRANCHE="TOT", ENHED="DSANTAL", Tid=[str(y) for y in range(2010, 2025)]):
        total[r["LANDE"]] += r["n"]
    for k, v in total.items():
        ok("F", f"{k}: industries {sum(mix[k].values()):.0f}, published total {v:.0f}", abs(sum(mix[k].values()) - v) <= 1.5)
    # H
    H = J("homes")["coop_families"]
    for r in data("EJERFOF1", FORMGLD=["115"], BOPKOM=["000"], ENHED=["105"], FAMTYPE=["A0"], Tid=sorted(H)):
        ok("H", f"{r['TID']}: municipalities {sum(H[r['TID']].values()):.0f}, Denmark {r['n']:.0f}", abs(sum(H[r["TID"]].values()) - r["n"]) < 0.5)
    # E
    E = J("patients")["emergency"]
    ids = [v["id"] for x in info("SKAD04")["variables"] if x["id"] == "DIAGNOSE" for v in x["values"]]
    single = [g for g in (v["id"] for x in info("IND04")["variables"] if x["id"] == "DIAGNOSE" for v in x["values"]) if g not in ("TOT", "00L") and g[0] != "X"]
    own = {"00L": "101", "X00": "100", **{g: f"{k:03d}" for k, g in enumerate(single, 1)}}          # StatBank's name of a group -> its number in patients.json
    for y in range(2008, 2019):
        rows = data("SKAD04", **{"OMRÅDE": "000", "BNØGLE": ["SKP", "SKA"], "DIAGNOSE": [g for g in own if g in ids], "KON": ["M", "K"], "ALDER": ["*"], "Tid": [str(y)]})
        for r in rows:
            r["age"] = "all" if r["ALDER"] == "TOT" else r["ALDER"]
        add_up("SKAD04", "E", rows, lambda r: (r["BNØGLE"], r["TID"], r["KON"], own[r["DIAGNOSE"]]), lambda k: E["patients" if k[0] == "SKP" else "times"][k[1]]["1" if k[2] == "M" else "2"].get(k[3], [0]))


    goods()


def goods():
    from fetch_calibration import data, info
    G = J("sales")
    first, last = G["years"]
    ys = [str(y) for y in range(first, last + 1)]
    for r in data("VARER1", VAREGR=["*"], ENHED="V", Tid=ys):
        x = G["goods"].get(r["VAREGR"])
        if r["n"] is None and x and x["unit"][int(r["TID"]) - first] is not None:
            ok("G", f"{r['VAREGR']} {r['TID']}: a secret sale is 0", x["value"][int(r["TID"]) - first] != 0)
    for table, key, whole in (("RAAV2", "packaging", "992"), ("RAAV3", "services", "993")):
        codes = [c for c in (v["id"] for x in info(table)["variables"] if x["id"] == "VARGR6" for v in x["values"]) if c.isdigit() and len(c) == 6]
        rows = defaultdict(dict)
        for r in data(table, VARGR6=[whole, *codes], BRANCHE07=list(G[key]), ENHED="V", Tid=ys):
            rows[r["BRANCHE07"], r["TID"]][r["VARGR6"]] = r["n"]
        for (b, y), row in rows.items():
            total, i = row.pop(whole), int(y) - first
            mine = {c: G[key][b][c][i] for c in G[key][b]}
            ok("G", f"{table} {b} {y}: {sum(mine.values())}, published total {total:.0f}", abs(sum(mine.values()) - total) <= 1 + sum(v is not None for v in row.values()))
            gone = [c for c, v in row.items() if v is None]
            if total - sum(v or 0 for v in row.values()) >= len(gone):
                for c in gone:
                    ok("G", f"{table} {b} {y} {c}: a secret figure is 0", mine.get(c, 0) > 0)


def main():
    args = [a for a in sys.argv[1:] if a != "--no-network"]
    print("the years of the service codes")
    codes(args[0] if args else os.path.join(HERE, "out"))
    if "--no-network" not in sys.argv:
        print("secret figures")
        secret()
    fails = Counter(bad)
    print("; ".join(f"{g}: {done[g] - fails[g]} of {done[g]} hold" for g in sorted(done)))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
