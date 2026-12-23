"""Further measures of the geography, REPORTED ONLY: none has a band, none was registered, none is judged.

    python3 sandbox/geo_extra.py [folder of CSVs] [--out result.json] [--dashboard file.csv]

The review of the first build with the new geography (23 December 2026) found faults that the registered measures of
geo_tests.json do not see. This script measures them on a folder of CSVs, so that the same numbers can be printed after
every change, beside the published value where the repository has one. Nothing here changes geo_tests.json or
GEO_TESTS.md; if a later registration wants bands for some of these, it takes them from here before a build.

Every figure about Denmark is read from sandbox/geography.json (PEND100 home to work, FLY66 moves) or, for education
and income by group of municipalities, from the dashboard CSV the generator wrote (its "denmark" column, which comes
from calibration.json). Nothing about Denmark is typed in. It does not go online. Standard library only.

What it measures (years 2008, 2016 and the last year with job files, 2023, unless said):
  commute     the share of main November jobs outside the home municipality and across a region border: the sandbox,
              the published table, and what the published rows would give for the people the sandbox has (each worker's
              own row), split by whether the job is new this year and whether the holder's home municipality changed
              since the last 31 December. The gap between "sandbox" and "rows" for new jobs is what free places do;
              for kept jobs of movers it is what keeping a job does.
  islands     out-commuting of Bornholm, Ærø, Samsø, Læsø, Fanø and Langeland; jobs on Bornholm held by non-residents;
              people who live east of the Great Belt and work in Nord- or Midtjylland, and the reverse, against the table.
  workplaces  municipalities where one workplace has more than half (and more than 80%) of the main November jobs; the
              share of jobs at workplaces of 100 or more in the four municipalities with the most jobs and in the country.
  relatives   adults not living with their mother: the share in her municipality and in another region, by age; children
              under 18 whose parents are in different families: the same for the two parents. 2008, 2016, 2025.
  dates       people whose BOP_VFRA is before their FOED_DAG, all years.
  moves_age   changes of municipality between two 31 Decembers by the age bands of FLY66, as shares, against the table's
              shares (the table counts every move, the files one change a year: the two are not the same event).
  groups      higher education and disposable income by group of municipalities, sandbox less Denmark, from the dashboard.
"""
import csv, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = (2008, 2016, 2023)
ISLANDS = {"400": "Bornholm", "492": "Ærø", "741": "Samsø", "825": "Læsø", "563": "Fanø", "482": "Langeland"}


def rows(folder, name):
    p = os.path.join(folder, name + ".csv")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def pct(a, b):
    return round(100 * a / b, 2) if b else None


def measure(folder, dashboard=None):
    G = json.load(open(os.path.join(HERE, "geography.json"), encoding="utf-8"))
    reg = {r["KOM"]: r["REG"] for r in rows(folder, "kom")}
    name = {r["KOM"]: r["name"] for r in rows(folder, "kom")}
    codes, wcodes = G["codes"], G["work_codes"]
    out = {"what": "Measures without a band: reported, not judged. See sandbox/geo_extra.py.", "folder": os.path.basename(os.path.dirname(os.path.abspath(folder))) or folder}
    bef = {}

    def B(y):
        if y not in bef:
            bef[y] = rows(folder, f"BEF{y}12")
        return bef[y]

    # ----- commuting -----
    com, isl, wp = {}, {}, {}
    for y in YEARS:
        idan, idan0, idas = rows(folder, f"IDAN{y}"), rows(folder, f"IDAN{y - 1}"), rows(folder, f"IDAS{y}")
        if idan is None or idas is None or B(y) is None:
            continue
        T = G["commute"][str(y)]
        wi = {k: i for i, k in enumerate(wcodes)}
        prow = {}
        for h in codes:
            if h == G["christianso"]:
                continue
            r = T[codes.index(h)]
            cells = [(k, r[wi[k]]) for k in wcodes if k in reg and r[wi[k]] > 0]
            tot = sum(n for _, n in cells)
            prow[h] = (tot, sum(n for k, n in cells if k != h), sum(n for k, n in cells if reg[k] != reg[h]), dict(cells))
        ptot = sum(v[0] for v in prow.values())
        home = {r["PNR"]: r["KOM"] for r in B(y)}
        home0 = {r["PNR"]: r["KOM"] for r in B(y - 1)}
        wk = {r["LBNR"]: r["KOM"] for r in idas}
        last = {r["PNR"]: r["LBNR"] for r in idan0 if r["TYPE_2008"] == "H"} if idan0 else None
        cell = defaultdict(lambda: [0, 0, 0, 0.0, 0.0])   # jobs, outside, across, expected outside, expected across
        flows = Counter()
        for r in idan:
            if r["TYPE_2008"] != "H" or r["PNR"] not in home or r["LBNR"] not in wk:
                continue
            h, w = home[r["PNR"]], wk[r["LBNR"]]
            flows[h, w] += 1
            new = "all" if last is None else ("new job" if last.get(r["PNR"]) != r["LBNR"] else "kept job")
            mv = "home changed" if home0.get(r["PNR"], h) != h else "home the same"
            for key in ("all", new + ", " + mv if last is not None else None):
                if key:
                    c = cell[key]
                    c[0] += 1
                    c[1] += w != h
                    c[2] += reg[w] != reg[h]
                    c[3] += prow[h][1] / prow[h][0]
                    c[4] += prow[h][2] / prow[h][0]
        com[y] = {"published": {"outside": pct(sum(v[1] for v in prow.values()), ptot), "across_region": pct(sum(v[2] for v in prow.values()), ptot)},
                  "groups": {k: {"jobs": c[0], "outside": pct(c[1], c[0]), "outside_by_rows": pct(c[3], c[0]), "across_region": pct(c[2], c[0]), "across_region_by_rows": pct(c[4], c[0])} for k, c in sorted(cell.items())}}
        # islands
        d = {}
        for k, nm in ISLANDS.items():
            n = sum(v for (h, w), v in flows.items() if h == k)
            d[nm] = {"employed_residents": n, "work_elsewhere": pct(sum(v for (h, w), v in flows.items() if h == k and w != k), n), "published": pct(prow[k][1], prow[k][0])}
        jb = sum(v for (h, w), v in flows.items() if w == "400")
        pj = sum(prow[h][3].get("400", 0) for h in prow)
        d["Bornholm"]["jobs_held_by_non_residents"] = pct(sum(v for (h, w), v in flows.items() if w == "400" and h != "400"), jb)
        d["Bornholm"]["jobs_held_by_non_residents_published"] = pct(pj - prow["400"][3].get("400", 0), pj)
        east, jut = ("84", "85"), ("81", "82")
        scale = sum(flows.values()) / ptot
        d["east_of_the_Great_Belt_to_Nord_or_Midtjylland"] = {"sandbox": sum(v for (h, w), v in flows.items() if reg[h] in east and reg[w] in jut),
                                                              "by_the_table_at_this_size": round(scale * sum(n for h in prow if reg[h] in east for k, n in prow[h][3].items() if reg[k] in jut))}
        d["Nord_or_Midtjylland_to_east_of_the_Great_Belt"] = {"sandbox": sum(v for (h, w), v in flows.items() if reg[h] in jut and reg[w] in east),
                                                              "by_the_table_at_this_size": round(scale * sum(n for h in prow if reg[h] in jut for k, n in prow[h][3].items() if reg[k] in east))}
        isl[y] = d
        # workplaces
        jobs, top, big = Counter(), Counter(), Counter()
        for r in idas:
            n = int(r["ANTNOV"])
            jobs[r["KOM"]] += n
            top[r["KOM"]] = max(top[r["KOM"]], n)
            if n >= 100:
                big[r["KOM"]] += n
        four = [k for k, _ in jobs.most_common(4)]
        half = sorted(((round(100 * top[k] / jobs[k], 1), name[k], jobs[k]) for k in jobs if top[k] > jobs[k] / 2), reverse=True)
        wp[y] = {"municipalities_with_jobs": len(jobs), "workplaces": len(idas), "workplaces_of_100_or_more": sum(int(r["ANTNOV"]) >= 100 for r in idas),
                 "municipalities_with_a_workplace_of_100_or_more": len(big),
                 "one_workplace_has_more_than_half_the_jobs": len(half), "more_than_80_per_cent": sum(h[0] > 80 for h in half),
                 "of_them_with_300_jobs_or_more": sum(h[2] >= 300 for h in half), "the_largest_shares": [f"{n} {s}% of {j}" for s, n, j in half[:6]],
                 "four_largest": {"municipalities": [name[k] for k in four], "share_of_jobs": pct(sum(jobs[k] for k in four), sum(jobs.values())),
                                  "share_of_workplaces": pct(sum(r["KOM"] in four for r in idas), len(idas)),
                                  "jobs_at_100_or_more": pct(sum(big[k] for k in four), sum(jobs[k] for k in four))},
                 "country_jobs_at_100_or_more": pct(sum(big.values()), sum(jobs.values()))}
    out["commute"], out["islands"], out["workplaces"] = com, isl, wp

    # ----- relatives -----
    rel = {}
    for y in (2008, 2016, 2025):
        if B(y) is None:
            continue
        by = {r["PNR"]: r for r in B(y)}
        d = {}
        for lo, hi in ((18, 24), (25, 34), (35, 49), (50, 64)):
            n = same = far = 0
            for r in B(y):
                m = by.get(r["MOR_ID"])
                if m is not None and lo <= int(r["ALDER"]) <= hi and m["FAMILIE_ID"] != r["FAMILIE_ID"]:
                    n += 1
                    same += m["KOM"] == r["KOM"]
                    far += m["REG"] != r["REG"]
            d[f"aged {lo} to {hi}, not living with the mother"] = {"people": n, "same_municipality": pct(same, n), "another_region": pct(far, n)}
        n = same = far = 0
        for r in B(y):
            m, f = by.get(r["MOR_ID"]), by.get(r["FAR_ID"])
            if int(r["ALDER"]) < 18 and m is not None and f is not None and m["FAMILIE_ID"] != f["FAMILIE_ID"]:
                n += 1
                same += m["KOM"] == f["KOM"]
                far += m["REG"] != f["REG"]
        d["children under 18 whose parents are in different families: the two parents"] = {"children": n, "same_municipality": pct(same, n), "another_region": pct(far, n)}
        rel[y] = d
    out["relatives"] = rel

    # ----- dates, and moves by age -----
    early, total = 0, 0
    per = {p: Counter() for p in G["moves"]}
    prev = None
    y = 2007
    while True:
        cur = rows(folder, f"BEF{y}12") if y not in bef else bef[y]
        if cur is None:
            break
        for r in cur:
            total += 1
            early += bool(r["BOP_VFRA"]) and r["BOP_VFRA"] < r["FOED_DAG"]
        if prev is not None:
            p = next(p for p in per if int(p[:4]) <= y <= int(p[5:]))
            for r in cur:
                if r["PNR"] in prev and prev[r["PNR"]] != r["KOM"]:
                    a = int(r["ALDER"])
                    per[p][max(i for i, b in enumerate(G["move_bands"]) if a >= int(b.split("-")[0].rstrip("+")))] += 1
        prev = {r["PNR"]: r["KOM"] for r in cur}
        y += 1
    out["dates"] = {"rows_of_BEF": total, "BOP_VFRA_before_FOED_DAG": early}
    ma = {}
    for p, c in per.items():
        pub = [sum(sum(r) for r in G["moves"][p][b]) for b in range(len(G["move_bands"]))]
        ma[p] = {b: {"sandbox_changes": c[i], "share": pct(c[i], sum(c.values())), "share_of_published_moves": pct(pub[i], sum(pub))} for i, b in enumerate(G["move_bands"])}
    out["moves_age"] = ma

    # ----- education and income by group of municipalities -----
    if dashboard and os.path.exists(dashboard):
        g = defaultdict(dict)
        with open(dashboard, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r["measure"] in ("Higher education", "Disposable income") and "municipalities" in r["area"] and r["sandbox"] and r["denmark"]:
                    g[r["measure"] + ", " + r["area"]][int(r["year"])] = (float(r["sandbox"]), float(r["denmark"]))
        out["groups"] = {k: {"mean_over_years_sandbox_less_denmark": round(sum(a - b for a, b in v.values()) / len(v), 2),
                             **{str(yy): {"sandbox": v[yy][0], "denmark": v[yy][1]} for yy in (2008, 2016, 2025) if yy in v}} for k, v in sorted(g.items())}
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = {}
    for o in ("--out", "--dashboard"):
        if o in sys.argv:
            opt[o] = sys.argv[sys.argv.index(o) + 1]
            args = [a for a in args if a != opt[o]]
    folder = args[0] if args else os.path.join(HERE, "out")
    res = measure(folder, opt.get("--dashboard"))
    if "--out" in opt:
        json.dump(res, open(opt["--out"], "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
