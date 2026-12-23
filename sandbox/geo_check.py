"""Is the sandbox spread over Denmark as the real population is? The measures, their bands, and the check.

    python3 sandbox/geo_check.py [folder of CSVs] [--out result.json]     the check (default folder: sandbox/out)
    python3 sandbox/geo_check.py --release                                 the check on a finished build of the full version, for the page: sandbox/geo_release.json
    python3 sandbox/geo_check.py --freeze                                  wrote geo_tests.json and GEO_TESTS.md, once

THE CHECK reads the BEF, IDAN and IDAS files of 2008, 2016 and 2025 (jobs: the last year that has both files), computes
every measure of sandbox/geo_tests.json, prints pass or miss beside the published value and the band, and writes all of
it to a JSON file. It never stops a build: it returns 0 whatever it finds, and a measure whose files are missing is
printed as "not measured". It needs geo_tests.json, geography.json and classifications.json; it does not go online.

THE BANDS were fixed before the new geography was built (commit "Geography: the measures and their bands, fixed before
the first build") and are not moved after a run. A miss is printed in the README with its number. They are bands for
100,000 people. On files of another size the script also prints a second verdict in which only the noise part of the
band is rescaled to that size; that one is a help while developing and decides nothing.

How a band is made (the same rule for every measure, written out in GEO_TESTS.md):
    band = 3 x the sampling noise at 100,000 people + an allowance.
The noise is computed from the size of the cell at 100,000 (how many people, jobs or moves the measure rests on), with a
design effect measured on the sandbox where people come in households. Where a measure is not a share (a correlation,
the largest miss) the noise is simulated: whole households, or single jobs, placed at random by the published shares.

STYLISED (set by hand, no table behind them; they are listed in geo_tests.json under "stylised" for the README):
    K_SD = 3            how many standard deviations of noise a band allows
    REL = 0.10          the allowance of a level (a share, a rate, a ratio): a tenth of the published value
    WRONG_ADD = 0.5     the allowance, in points, of "people in the wrong municipality"
    MISS_ADD = 0.10     the allowance, in points, of the largest miss of one municipality's share
    CORR_TIMES = 2      a correlation may fall short of 1 by twice what noise alone gives
    OUTSIDE_MAX = 2     how many municipalities may be outside their own band (3 sd + a tenth of their size)
    JOBS_CORR = 0.98    the floor of the correlation of jobs by municipality of the workplace (jobs come in whole workplaces)
    BIG_PEOPLE = 500    the two correlations of ages and of origin are taken over municipalities expecting this many people at 100,000
    MID_90 = 92         the age given to people of 90 or more when a mean age is computed from five-year bands
    SIMS = 400, SEED    the size and the seed of the simulations
    BIG_WORKPLACE = 100 employees: the published size class "100 or more" (the class is the table's; listed for completeness)
The choice of the measures themselves, of the three years and of the five municipalities is also made by hand.

Nothing here is a number about Denmark that was typed in: every published value comes from sandbox/geography.json
(FOLK1A, PEND100, FOLK1C), from sandbox/calibration.json (ERHV3A) or from the three small tables --freeze fetched
(FOLK1A by single year of age, BEV107, FLY55), each named with its address in geo_tests.json.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.join(HERE, "geo_tests.json")
MD = os.path.join(HERE, "GEO_TESTS.md")
SIZE = 100_000
YEARS = [2008, 2016, 2025]
JOB_LAST = [2025, 2024, 2023]                        # the last year of the job measures: the first of these that has files
K_SD, REL, WRONG_ADD, MISS_ADD, CORR_TIMES, OUTSIDE_MAX, BIG_PEOPLE, MID_90, SIMS, SEED = 3, 0.10, 0.5, 0.10, 2, 2, 500, 92, 400, 20261223
JOBS_CORR = 0.98
BIG_WORKPLACE = 100
REGION = {"084": "Hovedstaden", "085": "Sjælland", "083": "Syddanmark", "082": "Midtjylland", "081": "Nordjylland"}
GROUP = {"1": "Capital", "2": "Metropolitan", "3": "Provincial", "4": "Commuter", "5": "Rural"}
YOUNG, OLD = (18, 29), (67, 200)


def setup():
    """The published tables and the lists every part needs."""
    import numpy as np
    G = json.load(open(os.path.join(HERE, "geography.json"), encoding="utf-8"))
    K = json.load(open(os.path.join(HERE, "classifications.json"), encoding="utf-8"))
    koms = [k for k in G["codes"] if k != G["christianso"]]
    S = {"G": G, "koms": koms, "name": {k: G["kom"][k][0] for k in koms}, "reg": {k: G["kom"][k][1] for k in koms},
         "grp": {k: K["komgrp"]["kom"][k] for k in koms}}
    S["pop"] = {y: np.array([sum(G["pop"][str(y)][k]) for k in koms], float) for y in range(2008, 2027)}
    S["bands"] = {y: np.array([G["pop"][str(y)][k] for k in koms], float) for y in range(2008, 2027)}
    S["big5"] = [koms[i] for i in np.argsort(-S["pop"][2008])[:5]]          # the five largest on 1 January 2008
    hi = [G["codes"].index(k) for k in koms]; wi = [G["work_codes"].index(k) for k in koms]
    S["commute"] = {int(y): np.array(G["commute"][y], float)[np.ix_(hi, wi)] for y in G["commute"]}    # home x work, both in the 98
    S["origin"] = {y: np.array([G["origin"][str(y)][k] for k in koms], float) for y in range(2008, 2027)}
    S["regi"] = np.array([list(REGION).index(S["reg"][k]) for k in koms]); S["grpi"] = np.array([list(GROUP).index(S["grp"][k]) for k in koms])
    return S


def mids():
    return [5 * b + 2 for b in range(18)] + [MID_90]


def corr(a, b):
    import numpy as np
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = ~(np.isnan(a) | np.isnan(b))
    if ok.sum() < 3 or a[ok].std() == 0 or b[ok].std() == 0:
        return None
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


# ------------------------------------------------------------------ the sandbox side: every measure from the files

def read(folder, name, cols):
    import pandas as pd
    p = os.path.join(folder, name)
    if os.path.basename(p).startswith(".") or not os.path.exists(p):
        return None
    return pd.read_csv(p, dtype=str, usecols=lambda c: c in cols or c.startswith("TYPE_"))


def measure(folder, S):
    """values[measure id][year] = number, and notes[...] = text. Years are the years of the three comparisons; the job
    measures of the last comparison are of job_year."""
    import numpy as np, pandas as pd
    koms = S["koms"]; ix = {k: i for i, k in enumerate(koms)}; V = {}; notes = {}; facts = {"people": {}, "jobs": {}, "movers": {}}

    def put(m, y, v):
        V.setdefault(m, {})[str(y)] = None if v is None or (isinstance(v, float) and v != v) else float(v)

    def bef(y):
        b = read(folder, f"BEF{y}12.csv", {"PNR", "ALDER", "KOM", "FAMILIE_ID", "IE_TYPE"})
        if b is None:
            return None
        b["KOM"] = b.KOM.str.zfill(3); b = b[b.KOM.isin(ix)].copy()
        b["a"] = b.ALDER.astype(int); b["k"] = b.KOM.map(ix).astype(int)
        return b

    job_year = next((y for y in JOB_LAST if os.path.exists(os.path.join(folder, f"IDAN{y}.csv")) and os.path.exists(os.path.join(folder, f"IDAS{y}.csv"))), None)
    for y in YEARS:
        b = bef(y)
        if b is None:
            notes[f"BEF{y}12"] = "file not found: nothing about people measured for this year"; continue
        n = len(b); facts["people"][str(y)] = n
        pub = S["pop"][y + 1]; ps = pub / pub.sum(); cnt = np.bincount(b.k, minlength=98).astype(float); ss = cnt / n; d = (ss - ps) * 100
        fam = b.groupby("FAMILIE_ID").size().values; deff = float((fam ** 2).sum() / fam.sum()); facts.setdefault("deff_people", {})[str(y)] = deff
        put("pop_corr", y, corr(ss, ps)); put("pop_wrong", y, np.abs(d).sum() / 2); put("pop_largest_miss", y, np.abs(d).max()); put("pop_empty", y, (cnt == 0).sum())
        e = ps * n; out = np.abs(cnt - e) > K_SD * np.sqrt(deff * e * (1 - ps)) + REL * e
        put("pop_outside", y, out.sum())
        o = np.argsort(-np.abs(d))[:6]
        notes[f"pop_largest_miss {y}"] = "; ".join(f"{S['name'][koms[i]]} {ss[i]*100:.2f} against {ps[i]*100:.2f}" for i in o)
        notes[f"pop_outside {y}"] = "; ".join(f"{S['name'][koms[i]]} {int(cnt[i])} against {e[i]:.0f}" for i in np.where(out)[0][np.argsort(-np.abs(cnt - e)[out] / e[out])][:8]) or "none"
        notes[f"pop_fewest {y}"] = "; ".join(f"{S['name'][koms[i]]} {int(cnt[i])}" for i in np.argsort(cnt)[:3])
        # ages
        yo = ((b.a >= YOUNG[0]) & (b.a <= YOUNG[1])).values; ol = (b.a >= OLD[0]).values
        for lab, sel in [("dk", np.ones(n, bool))] + [(f"k{k}", (b.k == ix[k]).values) for k in S["big5"]] + [(f"r{r}", (S["regi"][b.k] == i)) for i, r in enumerate(REGION)]:
            put(f"age_young_{lab}", y, yo[sel].mean() * 100 if sel.any() else None); put(f"age_old_{lab}", y, ol[sel].mean() * 100 if sel.any() else None)
        bb = np.minimum(b.a.values // 5, 18); m = np.array(mids(), float)[bb]
        ma = np.array([m[b.k.values == i].mean() if cnt[i] else np.nan for i in range(98)])
        pm = (S["bands"][y + 1] * np.array(mids())).sum(1) / pub
        put("age_mean_corr", y, corr(ma[ps * SIZE >= BIG_PEOPLE], pm[ps * SIZE >= BIG_PEOPLE]))
        # origin
        f = b.IE_TYPE.isin(["2", "3"]).values; lev = f.mean() * 100; put("origin_level", y, lev)
        for i, g in enumerate(GROUP):
            sel = S["grpi"][b.k] == i
            put(f"origin_raw_g{g}", y, f[sel].mean() * 100 if sel.any() else None)
            put(f"origin_rel_g{g}", y, f[sel].mean() * 100 / lev if sel.any() and lev > 0 else None)
        bigk = ps * SIZE >= BIG_PEOPLE; O = S["origin"][y + 1]; po = (O[:, 1] + O[:, 2]) / O.sum(1)
        so = np.array([f[b.k.values == i].mean() if cnt[i] else np.nan for i in range(98)])
        put("origin_corr", y, corr(so[bigk], po[bigk]))
        # moves: people who live in another municipality than a year before
        b0 = bef(y - 1)
        if b0 is None:
            notes[f"moves {y}"] = f"BEF{y-1}12 not found"
        else:
            j = b.merge(b0[["PNR", "k"]], on="PNR", suffixes=("", "0")); mv = j[j.k != j.k0]
            facts["movers"][str(y)] = len(mv)
            put("move_rate", y, len(mv) / len(j) * 100)
            put("move_region", y, (S["regi"][mv.k.values] != S["regi"][mv.k0.values]).mean() * 100 if len(mv) else None)
            g = mv.groupby("FAMILIE_ID").size().values
            facts.setdefault("deff_movers", {})[str(y)] = float((g ** 2).sum() / g.sum()) if len(g) else None
        # design effects of the age and origin shares (people of one household are alike), for --freeze
        fid = pd.factorize(b.FAMILIE_ID)[0]; hs = np.bincount(fid).astype(float)
        for lab, x in (("young", yo), ("old", ol), ("origin", f)):
            p = x.mean(); xs = np.bincount(fid, weights=x.astype(float))
            facts.setdefault(f"deff_{lab}", {})[str(y)] = float(((xs - p * hs) ** 2).sum() / (n * p * (1 - p))) if 0 < p < 1 else None
        ms = np.bincount(fid, weights=m - m.mean())
        facts.setdefault("deff_mean_age", {})[str(y)] = float((ms ** 2).sum() / (n * m.var()))
    # jobs: the main November job (IDAN, TYPE H) and the municipality of its workplace (IDAS, by LBNR)
    for y in [YEARS[0], YEARS[1], job_year]:
        if y is None:
            notes["jobs last year"] = "no year from 2023 to 2025 has both IDAN and IDAS: the job measures of the last year are not measured"; continue
        a = read(folder, f"IDAN{y}.csv", {"PNR", "LBNR", "KOM"}); s = read(folder, f"IDAS{y}.csv", {"LBNR", "KOM", "ANTNOV"})
        if a is None or s is None:
            notes[f"jobs {y}"] = "IDAN or IDAS not found"; continue
        t = [c for c in a.columns if c.startswith("TYPE_")][0]; a = a[a[t] == "H"]
        j = a.merge(s.rename(columns={"KOM": "W"})[["LBNR", "W", "ANTNOV"]], on="LBNR", how="left")
        nw = int(j.W.isna().sum()); j = j.dropna(subset=["W"]); j["KOM"] = j.KOM.str.zfill(3); j["W"] = j.W.str.zfill(3)
        j = j[j.KOM.isin(ix) & j.W.isin(ix)]; h = j.KOM.map(ix).values.astype(int); w = j.W.map(ix).values.astype(int); J = len(j)
        facts["jobs"][str(y)] = J
        if nw:
            notes[f"jobs {y}"] = f"{nw} main November jobs have no workplace row in IDAS and are left out"
        if not J:
            continue
        Y = y if y in YEARS[:2] else YEARS[2]                # the last job year is filed under the last comparison
        if Y == YEARS[2]:
            facts["job_year"] = y
        T = S["commute"][y]
        put("work_outside_kom", Y, (h != w).mean() * 100); put("work_outside_region", Y, (S["regi"][h] != S["regi"][w]).mean() * 100)
        jw = np.bincount(w, minlength=98).astype(float); jh = np.bincount(h, minlength=98).astype(float)
        for k in S["big5"]:
            put(f"work_ratio_k{k}", Y, jw[ix[k]] / jh[ix[k]] if jh[ix[k]] else None)
        put("work_jobs_corr", Y, corr(jw / J, T.sum(0) / T.sum()))
        F = np.zeros((98, 98)); np.add.at(F, (h, w), 1); off = ~np.eye(98, dtype=bool)
        put("work_pairs_corr", Y, corr(F[off], T[off])); put("work_pairs_filled", Y, (F[off] > 0).sum())
        put("work_large", Y, (j.ANTNOV.astype(int) >= BIG_WORKPLACE).mean() * 100)
    return V, notes, facts


# ------------------------------------------------------------------ the verdicts

def band_at(m, e, n):
    """(low, high) of one measure and year for n people: the noise part rescaled, the allowance kept."""
    f = SIZE / n
    if m["kind"] == "within":
        h = e["allowance"] + K_SD * e["noise_sd"] * f ** 0.5
        return e["published"] - h, e["published"] + h
    if m["kind"] == "at_most":
        return None, (e["allowance"] + e["noise"] * f ** 0.5 if m.get("scales", True) else e["band"][1])
    if m["kind"] == "at_least":
        return max(-1.0, 1 - e["short"] * f), None
    return None, None


def judge(v, lo, hi):
    if v is None:
        return "not measured"
    return "pass" if (lo is None or v >= lo - 1e-12) and (hi is None or v <= hi + 1e-12) else "miss"


def fmt(v, d):
    return "—" if v is None else f"{v:.{d}f}"


def band_text(m, lo, hi):
    d = m["decimals"]
    if m["kind"] == "within":
        return f"{fmt(lo, d)} to {fmt(hi, d)}"
    if m["kind"] == "at_most":
        return f"at most {fmt(hi, d)}"
    if m["kind"] == "at_least":
        return f"at least {fmt(lo, d)}"
    return "reported only"


def check(folder, T, S):
    V, notes, facts = measure(folder, S)
    jy = facts.get("job_year")
    rows = []
    for m in T["measures"]:
        for y in YEARS:
            key = str(y)
            if m.get("job") and y == YEARS[2]:
                key = str(jy) if jy else None
            e = m["years"].get(key) if key else None
            v = V.get(m["id"], {}).get(str(y))
            n = facts["people"].get(str(y))
            r = {"id": m["id"], "what": m["what"], "unit": m["unit"], "year": y, "data_year": int(key) if key else None, "sandbox": v,
                 "published": e.get("published") if e else None, "kind": m["kind"], "expected": m["expected"]}
            if e and m["kind"] != "report":
                lo, hi = e["band"]; r["band"] = [lo, hi]; r["verdict"] = judge(v, lo, hi)
                if n and n != SIZE and v is not None:
                    lo2, hi2 = band_at(m, e, n); r["band_at_this_size"] = [lo2, hi2]; r["verdict_at_this_size"] = judge(v, lo2, hi2)
            else:
                r["verdict"] = "reported" if v is not None else "not measured"
            rows.append(r)
    tested = [r for r in rows if r["kind"] != "report"]
    res = {"what": "sandbox/geo_check.py: the spread over Denmark against the bands of sandbox/geo_tests.json. A band is for 100,000 people; 'at_this_size' rescales its noise part only and decides nothing.",
           "folder": os.path.abspath(folder), "tests_fixed_on": T["fixed_on"], "people": facts["people"], "main_jobs": facts["jobs"], "movers": facts["movers"], "job_year": jy,
           "summary": {v: sum(r["verdict"] == v for r in tested) for v in ("pass", "miss", "not measured")},
           "summary_expected_to_miss": {v: sum(r["verdict"] == v for r in tested if r["expected"] == "miss") for v in ("pass", "miss", "not measured")},
           "rows": rows, "notes": notes, "measured": {k: v for k, v in facts.items() if k.startswith("deff")}}
    return res


def show(res, T):
    by = {m["id"]: m for m in T["measures"]}
    n = res["people"]; other = any(v != SIZE for v in n.values())
    print(f"geo_check: {res['folder']}")
    print("people on 31 December: " + ", ".join(f"{y}: {v:,}" for y, v in n.items()) + f"; job measures of the last year are of {res['job_year']}")
    if other:
        print(f"The bands are for {SIZE:,} people. These files are of another size: the last column rescales the noise part of the band and decides nothing.")
    head = None
    for r in res["rows"]:
        m = by[r["id"]]
        if m["group"] != head:
            head = m["group"]; print(f"\n== {head}")
        d = m["decimals"]; yr = str(r["year"]) + (f" (jobs {r['data_year']})" if r["data_year"] and r["data_year"] != r["year"] else "")
        line = f"{r['verdict'].upper():12s} {yr:16s} {m['what'][:74]:74s} sandbox {fmt(r['sandbox'], d):>8s}  Denmark {fmt(r['published'], d):>8s}"
        if "band" in r:
            line += f"  band {band_text(m, *r['band'])}"
            if "verdict_at_this_size" in r:
                line += f"  [at this size: {band_text(m, *r['band_at_this_size'])}: {r['verdict_at_this_size']}]"
            if m["expected"] != "pass":
                line += f"  (expected: {m['expected']})"
        print(line)
    for k, v in res["notes"].items():
        print(f"note, {k}: {v}")
    s = res["summary"]; x = res["summary_expected_to_miss"]
    print(f"\n{s['pass']} pass, {s['miss']} miss, {s['not measured']} not measured, of {sum(s.values())} tested values (bands for {SIZE:,} people)."
          f" Of the {sum(x.values())} said in advance to miss: {x['miss']} miss, {x['pass']} pass.")


# ------------------------------------------------------------------ --freeze: the published side, the noise, the bands

def fetch(S):
    """Three small tables that geography.json does not hold year by year. Run with a Python that has CA certificates."""
    import datetime, numpy as np
    sys.path.insert(0, HERE)
    import fetch_calibration, time

    def calm(f):
        def g(*a, **k):
            for wait in (1, 10, 30, 90):                 # the server sometimes closes the line; a refused question is not retried
                time.sleep(wait)
                try:
                    return f(*a, **k)
                except OSError as e:
                    err = e
            raise SystemExit(f"no answer from the API: {err}")
        return g
    data, info = calm(fetch_calibration.data), calm(fetch_calibration.info)
    today = datetime.date.today().isoformat(); tabs = {}; koms = set(S["koms"])

    def note(t, use):
        i = info(t)
        tabs[t] = {"title": i["text"], "unit": i.get("unit"), "updated": i.get("updated", ""), "fetched": today, "address": f"https://www.statbank.dk/{t}", "api": "https://api.statbank.dk/v1/data", "used_for": use}
    areas = ["000"] + list(REGION) + S["big5"] + [S["G"]["christianso"]]
    note("FOLK1A", "people by single year of age on 1 January 2009, 2017 and 2026 in the country, the five regions and the five largest municipalities")
    ages = {}
    for r in data("FOLK1A", **{"OMRÅDE": areas, "KØN": ["1", "2"], "ALDER": [str(a) for a in range(126)], "CIVILSTAND": "TOT", "Tid": [f"{y+1}K1" for y in YEARS]}):
        a = ages.setdefault(r["TID"][:4], {}).setdefault(r["OMRÅDE"], [0] * 126); a[int(r["ALDER"])] += int(r["n"] or 0)
    for y in YEARS:                                      # Christiansø belongs to no municipality: out of its region and of the country
        x = ages[str(y + 1)].pop(S["G"]["christianso"], [0] * 126)
        for r in ("000", "084"):
            ages[str(y + 1)][r] = [u - v for u, v in zip(ages[str(y + 1)][r], x)]
        assert sum(ages[str(y + 1)]["000"]) == S["pop"][y + 1].sum(), y
    for y in YEARS:                                      # the single ages must add up to the bands of geography.json
        for k in S["big5"]:
            assert sum(ages[str(y + 1)][k]) == S["pop"][y + 1][S["koms"].index(k)], (y, k)
        for i, r in enumerate(REGION):
            assert sum(ages[str(y + 1)][r]) == S["pop"][y + 1][S["regi"] == i].sum(), (y, r)
    note("BEV107", "moves into every municipality from another one, by year (B05, internal migration into)")
    inn = {}
    for r in data("BEV107", **{"OMRÅDE": ["*"], "BEVÆGELSE": ["B05"], "KØN": ["M", "K"]}, Tid=[str(y) for y in YEARS]):
        if r["OMRÅDE"] in koms:
            inn[r["TID"]] = inn.get(r["TID"], 0) + int(r["n"] or 0)
    note("FLY55", "moves from one region to another, by year")
    reg = {}
    for r in data("FLY55", KOEN=["*"], ALDER=["*"], TILREG=["*"], FRAREG=["*"], Tid=[str(y) for y in YEARS]):
        if r["TILREG"] != r["FRAREG"]:
            reg[r["TID"]] = reg.get(r["TID"], 0) + int(r["n"] or 0)
    return tabs, ages, inn, reg


def freeze(folder):
    import datetime, numpy as np, subprocess
    if os.path.exists(TESTS) and "--again" not in sys.argv:
        raise SystemExit("geo_tests.json is there already: the bands are fixed and are not written twice.")
    S = setup(); G = S["G"]; koms = S["koms"]; rng = np.random.default_rng(SEED)
    tabs, ages, inn, reg = fetch(S)
    V, notes, F = measure(folder, S)                     # the 10,000 files: what the noise needs to know about the generator
    n10 = F["people"]; C = json.load(open(os.path.join(HERE, "calibration.json"), encoding="utf-8"))
    import pandas as pd
    M = []

    def add(id, group, what, unit, kind, decimals, years, rests, expected="pass", why="", plan=None, **kw):
        for e in years.values():
            for k in ("published", "noise_sd", "noise", "allowance", "cell", "floor"):
                if isinstance(e.get(k), (float, np.floating)):
                    e[k] = round(float(e[k]), 6)
            if kind == "within":
                h = e["allowance"] + K_SD * e["noise_sd"]; e["band"] = [round(e["published"] - h, 6), round(e["published"] + h, 6)]
            elif kind == "at_most":
                e["band"] = [None, round(e["allowance"] + e["noise"], 6)]
            elif kind == "at_least":
                e["short"] = round(1 - e["floor"] if "floor" in e else CORR_TIMES * (1 - e["noise"]), 6); e["band"] = [round(1 - e["short"], 6), None]
        M.append({"id": id, "group": group, "what": what, "unit": unit, "kind": kind, "decimals": decimals, "expected": expected, "why_expected": why,
                  "rests_on": rests, "plan_proposed": plan, **kw, "years": {str(k): v for k, v in years.items()}})

    def level(pub, sd):
        return {"published": pub, "noise_sd": sd, "allowance": REL * pub}

    # ---- where people live
    g1 = "Where people live: the 98 municipalities (BEF on 31 December against FOLK1A on the next 1 January)"
    sim = {}
    for y in YEARS:
        b = pd.read_csv(os.path.join(folder, f"BEF{y}12.csv"), dtype=str, usecols=["FAMILIE_ID"]); s = b.groupby("FAMILIE_ID").size().values
        s = np.tile(s, SIZE // s.sum() + 1); s = s[: np.searchsorted(np.cumsum(s), SIZE) + 1].astype(float); ps = S["pop"][y + 1] / S["pop"][y + 1].sum()
        out = []
        for _ in range(SIMS):
            c = np.bincount(rng.choice(98, size=len(s), p=ps), weights=s, minlength=98) / s.sum(); d = np.abs(c - ps) * 100
            out.append((np.corrcoef(c, ps)[0, 1], d.sum() / 2, d.max()))
        out = np.array(out); sim[y] = {"corr01": np.quantile(out[:, 0], 0.01), "wrong99": np.quantile(out[:, 1], 0.99), "wrong_mean": out[:, 1].mean(), "max99": np.quantile(out[:, 2], 0.99), "households": len(s)}
    hh = f"simulated: the sandbox's own households of that year (repeated to make {SIZE:,} people) placed whole and at random by the published shares, {SIMS} times"
    add("pop_corr", g1, "Correlation of the 98 municipalities' shares of the population", "correlation", "at_least", 4,
        {y: {"published": None, "noise": sim[y]["corr01"]} for y in YEARS},
        f"Noise {hh}; the 1st percentile of the correlation is the noise figure. Allowance: 1 minus the correlation may be {CORR_TIMES} times that (STYLISED).")
    add("pop_wrong", g1, "People in the wrong municipality (half the sum of the 98 absolute misses of the shares)", "% of people", "at_most", 2,
        {y: {"published": 0.0, "noise": sim[y]["wrong99"], "allowance": WRONG_ADD, "noise_mean": round(float(sim[y]["wrong_mean"]), 4)} for y in YEARS},
        f"Noise {hh}; the 99th percentile is the noise figure (the mean is in the JSON). A rule that fills the municipality furthest below its size does better than chance, so this is generous. Allowance {WRONG_ADD} points (STYLISED).",
        plan="at most 2.5% in each year")
    add("pop_largest_miss", g1, "Largest miss of one municipality's share", "points", "at_most", 2,
        {y: {"published": 0.0, "noise": sim[y]["max99"], "allowance": MISS_ADD} for y in YEARS},
        f"Noise {hh}; the 99th percentile of the largest miss. Allowance {MISS_ADD} points (STYLISED). The six largest misses are printed.")
    add("pop_empty", g1, "Municipalities with nobody", "municipalities", "at_most", 0,
        {y: {"published": 0.0, "noise": 0.0, "allowance": 0.0, "fewest_expected": round(float((S["pop"][y + 1] / S["pop"][y + 1].sum() * SIZE).min()), 1)} for y in YEARS},
        "No noise allowed: the smallest municipality (Læsø) expects the number of people given in the JSON as fewest_expected, and a rule that fills shortages cannot leave it empty. The three smallest counts are printed.",
        plan="none empty in any year; the fewest at least 20", scales=False)
    add("pop_outside", g1, f"Municipalities outside their own band ({K_SD} sd of noise + a tenth of their expected people)", "municipalities", "at_most", 0,
        {y: {"published": 0.0, "noise": 0.0, "allowance": float(OUTSIDE_MAX)} for y in YEARS},
        f"Each municipality's own band is {K_SD} x sqrt(deff x expected x (1 - share)) + {REL:.0%} of expected, where expected is its published share of the people in the files and deff is the people-weighted mean household size measured in the same files (whole households are placed). By chance alone about 0.3 of 98 would be outside {K_SD} sd. Allowance: {OUTSIDE_MAX} municipalities (STYLISED). The band of each municipality follows the size of the files, so this count needs no rescaling.",
        scales=False)

    # ---- ages
    g2 = "Ages inside the areas (BEF on 31 December against FOLK1A on the next 1 January)"
    areas = [("dk", "Denmark", "000", None)] + [(f"k{k}", S["name"][k], k, S["koms"].index(k)) for k in S["big5"]] + [(f"r{r}", "Region " + REGION[r], r, None) for r in REGION]
    for lab, (lo, hi), dk, txt in (("young", YOUNG, "deff_young", "aged 18 to 29"), ("old", OLD, "deff_old", "aged 67 or more")):
        for a, nm, code, ki in areas:
            ys = {}
            for y in YEARS:
                v = ages[str(y + 1)][code]; p = sum(v[lo:hi + 1]) / sum(v); cell = sum(v) / S["pop"][y + 1].sum() * SIZE
                ys[y] = dict(level(p * 100, 100 * (F[dk][str(y)] * p * (1 - p) / cell) ** 0.5), cell=cell)
            if a == "dk":
                add(f"age_{lab}_dk", g2, f"Denmark as a whole, share {txt}", "% of people", "report", 1, {y: {"published": ys[y]["published"]} for y in YEARS},
                    "Reported, not tested: it is not about the map. It shows how far the whole sandbox has drifted from the country's ages (nobody immigrates), which every area inherits.")
            else:
                add(f"age_{lab}_{a}", g2, f"{nm}, share {txt}", "% of the area's people", "within", 1, ys,
                    f"Noise: sqrt(deff x p(1-p) / people of the area at {SIZE:,}), p the published share, deff measured on the 10,000 files (how alike the people of one household are in this respect). Allowance: {REL:.0%} of the published share (STYLISED); it also has to hold the drift of the whole sandbox's ages.",
                    expected="open" if lab == "old" else "pass",
                    why=f"2025 may miss: the sandbox as a whole has more old people than Denmark by then (nobody immigrates), measured {V['age_old_dk']['2025']:.1f}% against {100 * sum(ages['2026']['000'][67:]) / sum(ages['2026']['000']):.1f}% aged 67 or more in the 10,000 files." if lab == "old" else "",
                    plan="Copenhagen: within 3 points" if a == "k101" and lab == "young" else None)
    ys = {}
    for y in YEARS:
        B = S["bands"][y + 1]; e = B.sum(1) / B.sum() * SIZE; d = max(1.0, F["deff_mean_age"][str(y)]); pm = (B * np.array(mids())).sum(1) / B.sum(1); r = []; bigk = np.where(e >= BIG_PEOPLE)[0]
        for _ in range(SIMS):
            r.append(np.corrcoef([(rng.multinomial(max(2, int(round(e[i] / d))), B[i] / B[i].sum()) * np.array(mids())).sum() / max(2, int(round(e[i] / d))) for i in bigk], pm[bigk])[0, 1])
        ys[y] = {"published": None, "noise": np.quantile(r, 0.01), "municipalities": len(bigk)}
    add("age_mean_corr", g2, f"Correlation of the mean age over the municipalities expecting {BIG_PEOPLE} people or more", "correlation", "at_least", 3, ys,
        f"Over the municipalities whose published size gives {BIG_PEOPLE} people or more at {SIZE:,} (STYLISED; their number is in the JSON): in a smaller one the mean age of so few people is mostly noise. The mean age is computed from the five-year bands on both sides (the middle of the band; {MID_90} for 90 or more, STYLISED). Noise simulated: every municipality's expected people at {SIZE:,}, divided by the design effect of the mean age measured on the 10,000 files if it is above 1, drawn from its published bands, {SIMS} times; the 1st percentile. Allowance: 1 minus the correlation may be {CORR_TIMES} times that (STYLISED).",
        plan="at least 0.8, over all 98")

    # ---- work
    g3 = "Where people work (main November job in IDAN, workplace in IDAS; against PEND100 of the same year; last year: the last with both files)"
    jy = F["job_year"]; jobs = {y: F["jobs"][str(y if y != YEARS[2] else jy)] / n10[str(y)] * SIZE for y in YEARS}       # main jobs expected at 100,000
    jyears = YEARS[:2] + sorted(JOB_LAST); jn = {y: jobs[y] if y in YEARS[:2] else jobs[YEARS[2]] for y in jyears}
    T = S["commute"]; off = ~np.eye(98, dtype=bool); samereg = S["regi"][:, None] == S["regi"][None, :]
    defn = "Both sides: people living and working in the 98 municipalities. The published table counts everyone employed, the sandbox measure the employees with a main job in November (the self-employed have no workplace in IDAS)."
    add("work_outside_kom", g3, "Share working outside the home municipality", "% of main jobs", "within", 1,
        {y: dict(level(100 * T[y][off].sum() / T[y].sum(), 100 * ((T[y][off].sum() / T[y].sum()) * (1 - T[y][off].sum() / T[y].sum()) / jn[y]) ** 0.5), cell=jn[y]) for y in jyears},
        f"Noise: sqrt(p(1-p) / main jobs at {SIZE:,}); the jobs per person are those of the 10,000 files. Allowance: {REL:.0%} of the published share (STYLISED). {defn}",
        expected="open", why="May miss in the later years: people keep their job when they move home, so the share can drift up after 2008.", plan="within 5 points", job=True)
    add("work_outside_region", g3, "Share working across a region border", "% of main jobs", "within", 1,
        {y: dict(level(100 * T[y][~samereg].sum() / T[y].sum(), 100 * ((T[y][~samereg].sum() / T[y].sum()) * (1 - T[y][~samereg].sum() / T[y].sum()) / jn[y]) ** 0.5), cell=jn[y]) for y in jyears},
        f"Noise as above. Allowance: {REL:.0%} of the published share (STYLISED), which is tighter than the plan's proposal. {defn}",
        expected="open", why=f"May miss in the later years for the same reason, and more easily: {100 * reg['2016'] / inn['2016']:.0f}% of the published moves between municipalities cross a region border (2016) and the job stays behind.", plan="within 3 points", job=True)
    for k in S["big5"]:
        i = koms.index(k)
        add(f"work_ratio_k{k}", g3, f"{S['name'][k]}, jobs located there per employed resident", "ratio", "within", 2,
            {y: dict(level(T[y][:, i].sum() / T[y][i].sum(), (T[y][:, i].sum() / T[y][i].sum()) * (1 / (T[y][:, i].sum() / T[y].sum() * jn[y]) + 1 / (T[y][i].sum() / T[y].sum() * jn[y])) ** 0.5),
                     cell=T[y][i].sum() / T[y].sum() * jn[y]) for y in jyears},
            f"Noise: ratio x sqrt(1/jobs there + 1/employed residents) at {SIZE:,}, as if each job were placed alone. Jobs come in whole workplaces, which is lumpier; a rule that puts each new workplace where jobs are most short has to keep that inside the allowance. Allowance: {REL:.0%} of the published ratio (STYLISED).",
            plan="Copenhagen: within 0.15" if k == "101" else None, job=True)
    yc, yp, yf = {}, {}, {}
    for y in jyears:
        J = int(round(jn[y])); p = (T[y] / T[y].sum()).ravel(); r1, r2, r3 = [], [], []
        for _ in range(SIMS):
            Fm = rng.multinomial(J, p).reshape(98, 98).astype(float)
            r1.append(np.corrcoef(Fm.sum(0), T[y].sum(0))[0, 1]); r2.append(np.corrcoef(Fm[off], T[y][off])[0, 1]); r3.append((Fm[off] > 0).sum())
        yc[y] = {"published": None, "noise": np.quantile(r1, 0.01), "floor": JOBS_CORR}; yp[y] = {"published": None, "noise": np.quantile(r2, 0.01)}
        yf[y] = {"published": float((T[y][off] > 0).sum()), "noise_sd": float(np.std(r3)), "allowance": REL * float((T[y][off] > 0).sum()), "expected_at_100000_by_chance": round(float(np.mean(r3)), 1), "cell": jn[y]}
    one = f"simulated: the main jobs expected at {SIZE:,}, each drawn alone from the published home-to-work table, {SIMS} times"
    add("work_jobs_corr", g3, "Correlation over the 98 municipalities of jobs by municipality of the workplace", "correlation", "at_least", 4, yc,
        f"Noise {one}; the 1st percentile is in the JSON and is very close to 1. Jobs come in whole workplaces, which single jobs do not show, so here the allowance is not {CORR_TIMES} times the noise but a floor set by hand: at least {JOBS_CORR} (STYLISED; the plan's proposal).",
        plan="at least 0.98", job=True)
    add("work_pairs_corr", g3, "Correlation of the 9,506 home-to-work flows between different municipalities", "correlation", "at_least", 3, yp,
        f"Noise {one}; the 1st percentile. Allowance: 1 minus the correlation may be {CORR_TIMES} times that (STYLISED). The correlation is carried by the few large flows around Copenhagen and Aarhus.",
        expected="open", why="May miss: the band is made from single jobs, and jobs come in whole workplaces; a workplace is chosen by its free places inside the published row; the job stays when the home moves.", job=True)
    add("work_pairs_filled", g3, "Pairs of different municipalities with at least one commuter, of 9,506", "pairs", "within", 0, yf,
        f"Published: the pairs that are not empty in PEND100. Noise: the standard deviation of the simulated count ({one}). Allowance: {REL:.0%} of the published count (STYLISED).",
        expected="miss", why=f"Said in advance: it must miss. The sandbox's {jn[2016]:,.0f} main jobs (2016, at {SIZE:,}) cannot fill the pairs that {T[2016].sum():,.0f} employed people fill: by chance alone the sandbox fills the number given in the JSON as expected_at_100000_by_chance, far below the published count. Pair flows are not to be used.",
        job=True, scales=False)
    W = C["workplace_size"]; big = W["130"]["ANSATTE"] / sum(v["ANSATTE"] for v in W.values()); mean_big = W["130"]["ANSATTE"] / W["130"]["ARBSTED"]
    add("work_large", g3, f"Share of main November jobs at workplaces of {BIG_WORKPLACE} or more", "% of main jobs", "within", 1,
        {y: dict(level(100 * big, 100 * (big * (1 - big) / jn[y]) ** 0.5), cell=jn[y]) for y in jyears},
        f"Published: jobs by size of workplace, ERHV3A, 2018 onwards pooled (sandbox/calibration.json, workplace_size), the same value for every year. Noise: sqrt(p(1-p) / main jobs at {SIZE:,}), as if each job were placed alone; the published mean size of a workplace of 100 or more is {mean_big:.0f} jobs, so the number of such workplaces is small and the allowance has to hold that. Allowance: {REL:.0%} of the published share (STYLISED). Not about the map; it is here because the new geography lifts the cap on the size of a workplace.",
        plan="within 2 points", job=True)

    # ---- moves
    g4 = "Moves between municipalities (people in another municipality on 31 December than a year before; against BEV107 and FLY55 of the year)"
    ym, yr = {}, {}
    for y in YEARS:
        rate = inn[str(y)] / S["pop"][y].sum() * 100; q = reg[str(y)] / inn[str(y)]; Mv = rate / 100 * SIZE; d = F["deff_movers"][str(y)]
        ym[y] = dict(level(rate, 100 * (d * Mv) ** 0.5 / SIZE), cell=Mv); yr[y] = dict(level(q * 100, 100 * (d * q * (1 - q) / Mv) ** 0.5), cell=Mv)
    mdef = "Published: moves into a municipality from another one in the year (BEV107, B05) per 100 people on 1 January (FOLK1A). The published number counts moves, the sandbox measure people: someone who moves twice in a year, or moves and dies, is counted differently."
    add("move_rate", g4, "People who moved to another municipality, per 100 people", "per 100 people", "within", 2, ym,
        f"Noise: sqrt(deff x movers at {SIZE:,}) with deff the people-weighted mean size of the groups that moved together, measured on the 10,000 files. Allowance: {REL:.0%} of the published rate (STYLISED). {mdef}", plan="within 0.5")
    add("move_region", g4, "… of whom across a region border", "% of movers", "within", 1, yr,
        f"Published: moves from region to region (FLY55) over all moves between municipalities (BEV107). Noise: sqrt(deff x q(1-q) / movers at {SIZE:,}), deff as above. Allowance: {REL:.0%} of the published share (STYLISED).", plan="within 8 points")

    # ---- origin
    g5 = "Immigrants and descendants (IE_TYPE 2 and 3 in BEF on 31 December against FOLK1C on the next 1 January)"
    lev = {y: V["origin_level"][str(y)] / 100 for y in YEARS}
    yl, yg, ygr, yc = {}, {g: {} for g in GROUP}, {g: {} for g in GROUP}, {}
    for y in YEARS:
        O = S["origin"][y + 1]; P = (O[:, 1] + O[:, 2]).sum() / O.sum(); d = F["deff_origin"][str(y)]
        yl[y] = dict(level(P * 100, 100 * (d * P * (1 - P) / SIZE) ** 0.5), cell=float(SIZE))
        for i, g in enumerate(GROUP):
            sel = S["grpi"] == i; pg = (O[sel, 1] + O[sel, 2]).sum() / O[sel].sum(); ratio = pg / P; cell = O[sel].sum() / O.sum() * SIZE; ps = min(0.99, ratio * lev[y])
            yg[g][y] = dict(level(ratio, ratio * (d * (1 - ps) / (cell * ps)) ** 0.5), cell=cell); ygr[g][y] = {"published": pg * 100}
        e = O.sum(1) / O.sum() * SIZE; bigk = e >= BIG_PEOPLE; po = (O[:, 1] + O[:, 2]) / O.sum(1); r = []
        for _ in range(SIMS):
            r.append(np.corrcoef([rng.binomial(max(2, int(round(e[i] / d))), min(0.99, po[i] / P * lev[y])) / max(2, int(round(e[i] / d))) for i in np.where(bigk)[0]], po[bigk])[0, 1])
        yc[y] = {"published": None, "noise": np.quantile(r, 0.01), "municipalities": int(bigk.sum())}
    add("origin_level", g5, "Denmark as a whole, share of immigrants and descendants", "% of people", "within", 1, yl,
        f"Noise: sqrt(deff x p(1-p) / {SIZE:,}), deff measured on the 10,000 files (a household is mostly of one origin). Allowance: {REL:.0%} of the published share (STYLISED).",
        expected="miss", why=f"Said in advance: it must miss in 2016 and 2025, and by more each year. Nobody immigrates or emigrates in the sandbox, so the share cannot rise as the published one does ({yl[2008]['published']:.1f}% in 2008, {yl[2025]['published']:.1f}% in 2025); in the 10,000 files it starts low as well ({lev[2008] * 100:.1f}%). Where the immigrants there are live is tested by the next rows, which are set against the sandbox's own level.",
        plan="the level is reported, not tested")
    for g in GROUP:
        add(f"origin_rel_g{g}", g5, f"{GROUP[g]} municipalities, share of immigrants and descendants as a multiple of the whole country's", "ratio", "within", 2, yg[g],
            f"Sandbox: the group's share over the sandbox's own national share; published: the same from FOLK1C. Noise: ratio x sqrt(deff x (1-p) / (people of the group at {SIZE:,} x p)), p the share the group would have at the sandbox's own level in the 10,000 files. Allowance: {REL:.0%} of the published ratio (STYLISED).")
        add(f"origin_raw_g{g}", g5, f"{GROUP[g]} municipalities, share of immigrants and descendants", "% of the group's people", "report", 1, ygr[g],
            "Reported, not tested: it carries the national level, which must miss.")
    add("origin_corr", g5, f"Correlation of that share over the municipalities expecting {BIG_PEOPLE} people or more", "correlation", "at_least", 3, yc,
        f"Over the municipalities whose published size gives {BIG_PEOPLE} people or more at {SIZE:,} (STYLISED; their number is in the JSON). Noise simulated: each one's expected people divided by the design effect, drawn with its published share scaled to the sandbox's own level, {SIMS} times; the 1st percentile. Allowance: 1 minus the correlation may be {CORR_TIMES} times that (STYLISED).",
        plan="at least 0.7")

    try:
        head = subprocess.run(["git", "-C", HERE, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except OSError:
        head = ""
    Tj = {"what": "The measures by which the new geography of the sandbox is judged, each with its published value and its pass band for 100,000 people, fixed before any of the new geography was built. Written once by sandbox/geo_check.py --freeze; read by sandbox/geo_check.py. Bands are not moved after a run; a miss is printed in the README with its number.",
          "fixed_on": datetime.date.today().isoformat(), "generator_commit_when_fixed": head, "size": SIZE, "years": YEARS,
          "years_note": "People: BEF on 31 December of the year against the published 1 January of the next year. Jobs: the year itself; the last comparison uses the last of 2023, 2024, 2025 that has both IDAN and IDAS, and a published value and band are given for each of them. Moves: the year itself.",
          "rule": {"band": f"published value plus or minus ({K_SD} x noise_sd + allowance); for 'at_most' measures: at most noise + allowance; for correlations ('at_least'): at least 1 - {CORR_TIMES} x (1 - noise)",
                   "noise": f"sampling noise at {SIZE:,} people, from the size of the cell ('cell': the people, jobs or movers the value rests on at {SIZE:,}) or from a simulation; for 'at_most' and 'at_least' measures 'noise' is the 99th or 1st percentile of the simulated value",
                   "allowance": f"hand-set (STYLISED): {REL:.0%} of the published value for every level; see 'stylised' for the others",
                   "other_sizes": "the script also prints a verdict with the noise part multiplied by sqrt(100000 / people) (correlations: 1 - noise multiplied by 100000 / people); it decides nothing",
                   "kinds": {"within": "tested, two-sided", "at_most": "tested, upper bound", "at_least": "tested, lower bound", "report": "printed, not tested"},
                   "expected": {"pass": "meant to pass", "open": "may miss, for the reason given", "miss": "said in advance to miss, for the reason given"}},
          "stylised": {"K_SD": K_SD, "REL": REL, "WRONG_ADD": WRONG_ADD, "MISS_ADD": MISS_ADD, "CORR_TIMES": CORR_TIMES, "OUTSIDE_MAX": OUTSIDE_MAX, "JOBS_CORR": JOBS_CORR, "BIG_PEOPLE": BIG_PEOPLE, "MID_90": MID_90, "SIMS": SIMS, "SEED": SEED,
                       "also_by_hand": "the choice of the measures, of the years 2008, 2016 and 2025, of the five largest municipalities, of the age groups 18 to 29 and 67 or more, and of percentiles 1 and 99"},
          "sources": {"sandbox/geography.json": {t: G["tables"][t] for t in ("FOLK1A", "PEND100", "FOLK1C")}, "sandbox/calibration.json": {"ERHV3A": C["tables"]["ERHV3A"]}, "fetched_by_freeze": tabs,
                      "fetched_values": {"FOLK1A_single_ages": "used for the shares aged 18 to 29 and 67 or more; the totals were checked against geography.json", "BEV107_B05_moves_into_the_98_municipalities": inn, "FLY55_moves_between_regions": reg}},
          "measured_on_the_generator": {"where": f"sandbox/out at commit {head}: the published 10,000 files, old geography", "people": n10, "main_jobs_with_a_workplace": F["jobs"], "job_year": jy, "movers": F["movers"],
                                        "main_jobs_expected_at_100000": {str(y): round(v) for y, v in jobs.items()},
                                        "design_effects": {k[5:]: v for k, v in F.items() if k.startswith("deff")},
                                        "share_of_immigrants_and_descendants": {str(y): round(lev[y] * 100, 3) for y in YEARS}, "simulated_households": {str(y): sim[y]["households"] for y in YEARS}},
          "areas": {"five_largest_municipalities_on_1_January_2008": {k: S["name"][k] for k in S["big5"]}, "regions": REGION, "groups": {g: {"name": GROUP[g], "municipalities": int((S["grpi"] == i).sum())} for i, g in enumerate(GROUP)}},
          "measures": M}
    res = check(folder, Tj, S)
    Tj["before"] = {"what": "NOT A TEST. The same script on the published 10,000 files with the old geography (sandbox/out), run when the bands were fixed, to record where the sandbox stood and to see that the script works. 'verdict' is against the bands for 100,000; 'verdict_at_this_size' has the noise part rescaled to 10,000.",
                    "people": res["people"], "main_jobs": res["main_jobs"], "job_year": res["job_year"], "summary": res["summary"], "rows": res["rows"], "notes": res["notes"]}
    json.dump(Tj, open(TESTS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(MD, "w", encoding="utf-8").write(markdown(Tj))
    show(res, Tj)
    print(f"\nwrote {TESTS} and {MD}")


def markdown(T):
    by = {}
    for r in T["before"]["rows"]:
        by.setdefault(r["id"], {})[r["year"]] = r
    jy = T["before"]["job_year"]; st = T["stylised"]; mg = T["measured_on_the_generator"]
    L = ["# How the new geography is judged", "",
         f"Fixed on {T['fixed_on']}, before any of the new geography was built (generator at commit `{T['generator_commit_when_fixed']}`). Made by `sandbox/geo_check.py --freeze`; the numbers are in `sandbox/geo_tests.json`, and this page is that file in words. Do not edit either: a band is not moved after a run, and a miss is printed in the README with its number.", "",
         "Run the check with `python3 sandbox/geo_check.py [folder of CSVs] [--out result.json]`. It prints pass or miss for every row below, writes a JSON of the results, and never stops a build.", "",
         "## The rule", "",
         f"Every measure is taken for 2008, 2016 and 2025. People: BEF on 31 December against the published 1 January of the next year. Jobs: November of the year; the last comparison uses the last year that has both IDAN and IDAS (today {jy}), and a band is fixed for each of 2023, 2024 and 2025. Moves: the year.", "",
         f"**Band = {st['K_SD']} × the sampling noise at {T['size']:,} people + an allowance.**", "",
         f"- **Noise.** For a share: √(deff × p(1−p) / cell), where the cell is the number of people, jobs or movers the share rests on at {T['size']:,} and deff is a design effect measured on the sandbox (people come in households, movers in groups). For a measure that is not a share (a correlation, the largest miss) it is simulated {st['SIMS']} times: whole households, or single jobs, placed at random by the published shares; the 1st or 99th percentile is used.",
         f"- **Allowance.** Set by hand (STYLISED). For every level (a share, a rate, a ratio): {st['REL']:.0%} of the published value. For people in the wrong municipality: {st['WRONG_ADD']} points. For the largest miss: {st['MISS_ADD']} points. For a correlation: 1 − r may be {st['CORR_TIMES']} times what noise alone gives (one exception, jobs by municipality of the workplace: at least {st['JOBS_CORR']}). Municipalities outside their own band: {st['OUTSIDE_MAX']}.",
         "- **Other sizes.** The bands are for 100,000 people. On smaller files the script prints a second verdict with the noise part widened to that size; it is a help while developing and decides nothing.",
         "- **Expected.** *pass*: meant to pass. *open*: may miss, for the reason given. *miss*: said here, in advance, to miss.", "",
         f"Measured on the generator for the noise (the published 10,000 files, old geography): people-weighted mean household size {', '.join(f'{v:.2f}' for v in mg['design_effects']['people'].values())} (2008, 2016, 2025); design effect of the share aged 18 to 29 {', '.join(f'{v:.2f}' for v in mg['design_effects']['young'].values())}, aged 67 or more {', '.join(f'{v:.2f}' for v in mg['design_effects']['old'].values())}, of the mean age {', '.join(f'{v:.2f}' for v in mg['design_effects']['mean_age'].values())}, of origin {', '.join(f'{v:.2f}' for v in mg['design_effects']['origin'].values())}, of movers {', '.join(f'{v:.2f}' for v in mg['design_effects']['movers'].values())}; main November jobs expected at 100,000: {', '.join(f'{v:,}' for v in mg['main_jobs_expected_at_100000'].values())}.", "",
         "## Said in advance to miss", ""]
    for m in T["measures"]:
        if m["expected"] == "miss":
            L.append(f"- **{m['what']}.** {m['why_expected']}")
    L += ["", "May miss (*open*):", ""]
    seen = set()
    for m in T["measures"]:
        if m["expected"] == "open" and m["why_expected"] not in seen:
            seen.add(m["why_expected"]); same = [x["what"] for x in T["measures"] if x["why_expected"] == m["why_expected"]]
            L.append(f"- {same[0] if len(same) == 1 else same[0].split(',')[1].strip().capitalize() + ' in the five municipalities and the five regions' if len(same) == 10 else '; '.join(same)}. {m['why_expected']}")
    L += ["", "## The measures", "",
          "The column \"before\" is the same script on the published 10,000 files with the old geography. **It is the starting point, not a test**: those files are a tenth of the size the bands are made for."]
    head = None
    for m in T["measures"]:
        if m["group"] != head:
            head = m["group"]
            L += ["", f"### {head}", "", "| Measure | Year | Denmark | Band at 100,000 | 3 × noise | Allowance | Expected | Before (10,000, old geography) |", "|---|---|---|---|---|---|---|---|"]
        d = m["decimals"]
        for y in T["years"]:
            ks = [str(y)] if not (m.get("job") and y == T["years"][-1]) else [str(x) for x in sorted(JOB_LAST)]
            for k in ks:
                e = m["years"][k]; b = by[m["id"]][y]; isb = (not m.get("job")) or y != T["years"][-1] or int(k) == jy
                if m["kind"] == "within":
                    nz, al = fmt(K_SD * e["noise_sd"], d + 1), fmt(e["allowance"], d + 1)
                elif m["kind"] == "at_most":
                    nz, al = (fmt(e["noise"], d) + " (99th pct)" if e["noise"] else "0"), fmt(e["allowance"], d)
                elif m["kind"] == "at_least":
                    nz, al = f"1st pct {fmt(e['noise'], d + 1)}", (f"floor {e['floor']}" if "floor" in e else f"× {CORR_TIMES} on 1 − r")
                else:
                    nz = al = ""
                bt = band_text(m, *e["band"]) if "band" in e else "reported only"
                bf = (fmt(b["sandbox"], d) + (f" ({b['verdict']})" if m["kind"] != "report" else "")) if isb else ""
                L.append(f"| {m['what']} | {k if k == str(y) else k + ' (jobs)'} | {fmt(e.get('published'), d)} | {bt} | {nz} | {al} | {m['expected'] if m['kind'] != 'report' else ''} | {bf} |")
    L += ["", "## What each band rests on", ""]
    for m in T["measures"]:
        if m["id"].startswith(("age_young_k", "age_young_r", "age_old_k", "age_old_r", "work_ratio_k", "origin_rel_g", "origin_raw_g")) and not m["id"].endswith(("k101", "g1")):
            continue
        nm = m["what"]
        if m["id"].endswith("k101"):
            nm = nm.replace("Copenhagen, ", "") + " (the five municipalities" + (" and the five regions)" if m["id"].startswith("age") else ")")
        if m["id"].endswith("g1"):
            nm = nm.replace("Capital municipalities, ", "") + " (the five groups of municipalities)"
        L.append(f"- **{nm[0].upper() + nm[1:]}.** {m['rests_on']}" + (f" The plan proposed: {m['plan_proposed']}." if m["plan_proposed"] else ""))
    L += ["", "## Where the published numbers come from", "", "| Table | What | Updated | Address | Held in |", "|---|---|---|---|---|"]
    for where, tabs in (("`sandbox/geography.json`", T["sources"]["sandbox/geography.json"]), ("`sandbox/calibration.json`", T["sources"]["sandbox/calibration.json"]), ("`sandbox/geo_tests.json` (fetched by `--freeze`)", T["sources"]["fetched_by_freeze"])):
        for t, i in tabs.items():
            L.append(f"| {t} | {i['used_for']} | {i['updated'][:10]} | {i.get('address', 'https://www.statbank.dk/' + t)} | {where} |")
    L += ["", "## Set by hand (STYLISED), for the README", "",
          f"- {st['K_SD']} standard deviations of noise in every band.", f"- The allowance of a level: {st['REL']:.0%} of the published value.",
          f"- The allowance of people in the wrong municipality: {st['WRONG_ADD']} points; of the largest miss of one municipality's share: {st['MISS_ADD']} points.",
          f"- A correlation may fall short of 1 by {st['CORR_TIMES']} times what noise alone gives (1st percentile of {st['SIMS']} simulations, seed {st['SEED']}).",
          f"- At most {st['OUTSIDE_MAX']} municipalities outside their own band; a municipality's own band is 3 sd + a tenth of its expected people.",
          f"- The correlations of the mean age and of origin are over municipalities expecting {st['BIG_PEOPLE']} people or more at 100,000.",
          f"- The correlation of jobs by municipality of the workplace has a floor of {st['JOBS_CORR']} instead of the rule.", f"- People of 90 or more count as {st['MID_90']} when a mean age is computed from five-year bands.",
          "- The choice of the measures, of the years 2008, 2016 and 2025, of the five largest municipalities (by people on 1 January 2008), of the age groups 18 to 29 and 67 or more.", "",
          "## The before, in short", "",
          f"On the published 10,000 files (people: {', '.join(f'{y} {v:,}' for y, v in T['before']['people'].items())}; job year {jy}), against the bands for 100,000: {T['before']['summary']['pass']} pass, {T['before']['summary']['miss']} miss, {T['before']['summary']['not measured']} not measured. With the noise part widened to 10,000 people: {sum(r.get('verdict_at_this_size') == 'pass' for r in T['before']['rows'])} pass, {sum(r.get('verdict_at_this_size') == 'miss' for r in T['before']['rows'])} miss. Not a test.", ""]
    return "\n".join(L)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = None
    if "--out" in sys.argv:
        out = sys.argv[sys.argv.index("--out") + 1]; args = [a for a in args if a != out]
    folder = args[0] if args else os.path.join(HERE, "out")
    if "--freeze" in sys.argv:
        return freeze(folder)
    try:
        T = json.load(open(TESTS, encoding="utf-8")); S = setup()
        res = check(folder, T, S); show(res, T)
        if "--release" in sys.argv:
            about = json.load(open(os.path.join(os.path.dirname(HERE), "data", "sandbox.json"), encoding="utf-8"))
            res = {"build": {k: about[k] for k in ("version", "size", "start", "seed", "label", "is_planted")}, **res, "folder": "sandbox/out"}
            out = os.path.join(HERE, "geo_release.json")
        out = out or os.path.join(os.path.dirname(os.path.abspath(folder)), "geo_check_result.json")
        json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"results written to {out}")
    except Exception as e:                               # the check never stops a build
        print(f"geo_check could not finish ({type(e).__name__}: {e}); nothing is judged, the build goes on.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
