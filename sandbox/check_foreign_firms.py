"""Checks of the firms across the border: FATI and IFATS (firms here that are owned abroad), OFATS (what firms here own abroad).

Written and committed before the first line of the code that makes these files (foreign_firms.py) and before any build with them. Three parts:
1. The finished files, counted again from the CSV files with other code than the one that wrote them. Exit code 1 if one of these fails, at any size.
2. 57 tests against published numbers (tests_foreign_firms.csv). The band is 99 per cent of the sampling noise of a draw with unequal weights: a few large firms
   decide a share of turnover or of employees, so it is wide. Its formula stands in the column source or note of the table and in band() below, and was fixed
   before the code. A miss is reported and stays a miss. For another size than 100,000 people the numbers are shown without a verdict.
3. That the owner means nothing. Datamark plants no effect of a foreign owner or of affiliates abroad, so a firm must not pay, employ or sell differently from the year in
   which it gets one. Built like part 3 of check_trade.py: firms whose first year in the file is 2011 to 2019, in FIRM with employees from three years before to three after,
   against firms of the same section and class of employees that are not in the file up to the end of that year; pay per full-time employee, full-time employees and turnover per
   employee, in logarithms, moved from the year before. The band is 1 per cent for all 36 numbers together (Bonferroni).

Run: python3 sandbox/check_foreign_firms.py [<folder of CSVs>]"""
import json, os, sys
from collections import defaultdict
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
FATI, IFATS, OFATS, FIRM_LAST = range(2008, 2021), range(2009, 2022), range(2009, 2025), 2022
GROUP = {**dict.fromkeys("BCDE", "2"), "F": "3", **dict.fromkeys("GHI", "4"), "J": "5", "K": "6", "L": "7", "M": "8", "N": "8"}      # sections of DB07 -> the industries of IFATSF1; the rest is X1
ASIA = "AE AF AM AZ BD BH BN BT CN GE HK ID IL IN IQ IR JO JP KG KH KP KR KW KZ LA LB LK MM MN MO MV MY NP OM PH PK PS QA SA SG SY TH TJ TL TM TW UZ VN YE".split()
NORTH = "US CA GL PM BM".split()
SOUTH = "AG AI AN AR AW BB BL BO BQ BR BS BZ CL CO CR CU CW DM DO EC FK GD GT GY HN HT JM KN KY LC MS MX NI PA PE PR PY SR SV SX TC TT UY VC VE VG VI".split()
bad = []


def ok(what, good, more=""):
    n = int((~good).sum()) if hasattr(good, "sum") else int(not good)
    if n:
        bad.append(what)
        print(f"  FAILS: {what} ({n:,} rows) {more}")


class Build:
    def __init__(self, folder):
        self.folder = folder
        self.people = len(self.read("BEF200712", usecols=["PNR"]))
        self.firm = {y: self.read(f"FIRM{y}").set_index("CVRNR", drop=False) for y in range(2008, FIRM_LAST + 1)}

    def read(self, name, **k):
        return pd.read_csv(os.path.join(self.folder, name + ".csv"), dtype={c: str for c in "CVRNR HOVED_CVR_NR UCI_LAND DS_LANDEKODE DS_BRANCHEKODE GF_GR019_DB07".split()}, keep_default_na=False,
                           na_values={c: [""] for c in "GF_AT GF_AAT GF_EGUL GF_RFEP GF_AINV DS_SELSKABER DS_ANSATTE".split()}, **k)


def files_of(B):
    F = json.load(open(os.path.join(HERE, "foreign_firms.json"), encoding="utf-8"))
    into, out = {}, {}
    for y in sorted({*FATI, *IFATS}):
        f = B.firm[y]
        for reg, years, key in (("FATI", FATI, "CVRNR"), ("IFATS", IFATS, "HOVED_CVR_NR")):
            if y not in years:
                continue
            name, d = f"{reg}{y}", B.read(f"{reg}{y}")
            ok(f"{name}: the columns", list(d.columns) == [key, "UCI_LAND"], str(list(d.columns)))
            ok(f"{name}: a firm twice", ~d[key].duplicated())
            ok(f"{name}: a firm that is not in FIRM", d[key].isin(f.index))
            ok(f"{name}: a country that is not two letters, or Denmark", d.UCI_LAND.str.fullmatch("[A-Z]{2}") & d.UCI_LAND.ne("DK"))
            ok(f"{name}: a country outside the published list", d.UCI_LAND.isin(F["owner_countries"]))
            s = d.set_index(key).UCI_LAND
            if y in into:
                ok(f"{name}: not the firms and countries of FATI{y}", into[y].sort_index().equals(s.sort_index().rename_axis(into[y].index.name)))
            into[y] = s
        if y - 1 in into:
            both = into[y].index.intersection(into[y - 1].index)
            ok(f"{y}: the owner's country changes", into[y][both] == into[y - 1][both])
            stays = into[y - 1].index.intersection(f.index)
            ok(f"{y}: a firm that goes on and is no longer foreign-owned", stays.isin(into[y].index))
    for y in OFATS:
        name, d = f"OFATS{y}", B.read(f"OFATS{y}")
        ok(f"{name}: the columns", list(d.columns) == "CVRNR DS_LANDEKODE DS_BRANCHEKODE DS_SELSKABER DS_ANSATTE".split(), str(list(d.columns)))
        ok(f"{name}: a firm, country and industry twice", ~d.duplicated(["CVRNR", "DS_LANDEKODE", "DS_BRANCHEKODE"]))
        ok(f"{name}: a firm that is not in FIRM", d.CVRNR.isin(B.firm[min(y, FIRM_LAST)].index))
        if y > FIRM_LAST:
            ok(f"{name}: a firm without a row in IDAN that year", d.CVRNR.isin(set(B.read(f"IDAN{y}", usecols=["CVRNR"]).CVRNR)))
        ok(f"{name}: a country that is not two letters, or Denmark", d.DS_LANDEKODE.str.fullmatch("[A-Z]{2}") & d.DS_LANDEKODE.ne("DK"))
        ok(f"{name}: a country without affiliates that year in the published table", d.DS_LANDEKODE.isin([c for c, v in F["affiliates_by_country"].items() if v.get(str(y))]))
        ok(f"{name}: an industry that is not a section of DB07", d.DS_BRANCHEKODE.str.fullmatch("[A-U]"))
        ok(f"{name}: affiliates and employees", (d.DS_SELSKABER >= 1) & (d.DS_ANSATTE >= 0) & (d.DS_SELSKABER % 1 == 0) & (d.DS_ANSATTE % 1 == 0))
        if y - 1 in out:
            a, b = (x.set_index(["CVRNR", "DS_LANDEKODE", "DS_BRANCHEKODE"]) for x in (out[y - 1], d))
            there = a.index[a.index.get_level_values(0).isin(d.CVRNR)]
            ok(f"{name}: more than a tenth of the rows of firms that go on are gone", len(there.difference(b.index)) <= 0.1 * len(there) + 1)
        out[y] = d
    return into, out


def band(p, weights):
    """2.576 standard errors of a share p when what is drawn has these weights."""
    w = np.asarray(weights, float)
    return 2.576 * (p * (1 - p) * ((w / w.sum()) ** 2).sum()) ** 0.5


def tests(B, into, out):
    print("tests against published numbers" + ("" if B.people == PEOPLE else f" (the bands are for {PEOPLE:,} people: no verdict)"))
    denmark = json.load(open(os.path.join(HERE, "foreign_firms.json"), encoding="utf-8"))["people"]
    score = defaultdict(lambda: [0, 0])
    for r in pd.read_csv(os.path.join(HERE, "tests_foreign_firms.csv")).itertuples():
        kind, *which, _ = r.id.split("-")
        y, which = int(r.year), "".join(which)
        if kind == "T1":
            f = B.firm[y]
            g = f.GF_GR019_DB07.map(GROUP).fillna("X1")
            f = f[g.eq(which) if which != "0" else g.ne("6")]
            got, e = f.GF_OMS[f.index.isin(into[y].index)].sum() / f.GF_OMS.sum(), r.expected
            b = band(e, f.GF_OMS)
        elif kind == "T2":
            n = B.firm[y].GF_AARSV.reindex(into[y].index)
            got, e = n[into[y] == {"UK": "GB"}.get(which, which)].sum() / n.sum(), r.expected
            b = band(e, n)
        elif kind == "T3":
            e = r.expected / denmark[str(y + 1)] * len(B.read(f"BEF{y}12", usecols=["PNR"]))
            got, b = len(out[y]), 2.576 * (3 * e) ** 0.5
        else:
            d = out[y]
            got, e = d.DS_ANSATTE[d.DS_LANDEKODE.isin({"F2": ASIA, "E8": NORTH, "E9PF1": SOUTH}[which])].sum() / d.DS_ANSATTE.sum(), r.expected
            b = band(e, d.DS_ANSATTE)
        good = e - b <= got <= e + b
        score[kind][0] += good
        score[kind][1] += 1
        print(f"  {r.id:14} {r.what[:85]:85} {got:8.3f} | {e:.3f} [{max(0, e - b):.3f} to {e + b:.3f}]" + (("  pass" if good else "  MISS") if B.people == PEOPLE else ""))
    if B.people == PEOPLE:
        print("  " + "; ".join(f"{k}: {a} of {n}" for k, (a, n) in score.items()) + f"; together {sum(a for a, _ in score.values())} of {sum(n for _, n in score.values())} pass")


def no_effect(B, into, out):
    f = pd.concat([d[["CVRNR", "GF_AARSV", "GF_LGAGMV", "GF_OMS", "GF_GR019_DB07"]].reset_index(drop=True).assign(y=y) for y, d in B.firm.items()])
    f = f[(f.GF_AARSV > 0) & (f.GF_LGAGMV > 0) & (f.GF_OMS > 0)]
    f["pay"], f["employees"], f["turnover"] = np.log(f.GF_LGAGMV / f.GF_AARSV), np.log(f.GF_AARSV), np.log(f.GF_OMS / f.GF_AARSV)
    wide = {v: f.pivot(index="CVRNR", columns="y", values=v) for v in ("pay", "employees", "turnover")}
    fte, sec = f.pivot(index="CVRNR", columns="y", values="GF_AARSV"), f.pivot(index="CVRNR", columns="y", values="GF_GR019_DB07")
    limit = NormalDist().inv_cdf(1 - 0.01 / 36 / 2)
    print(f"no effect of the owner: how firms moved against others, in per cent; band {limit:.2f} standard errors")
    for what, files in (("a foreign owner", {y: s.index for y, s in into.items()}), ("affiliates abroad", {y: d.CVRNR.unique() for y, d in out.items()})):
        first, add, events = {}, defaultdict(lambda: [0.0, 0.0, 0.0]), 0
        for y in sorted(files):
            for c in files[y]:
                first.setdefault(c, y)
        first = pd.Series(first, dtype=float)
        for e in range(2011, 2020):
            ys = list(range(e - 3, e + 4))
            here = fte.index[fte[ys].notna().all(axis=1)]
            start = first.reindex(here).fillna(9999)
            here = here[start >= e]
            new = (start[start >= e] == e).to_numpy()
            cell = pd.Series(sec.loc[here, e - 1].astype(str).to_numpy()) + pd.cut(fte.loc[here, ys].mean(axis=1), [0, 2, 5, 10, 20, 50, 1e9], right=False).astype(str).to_numpy()
            for _, at in cell.groupby(cell).groups.items():
                at = np.asarray(at)
                n, n1 = len(at), int(new[at].sum())
                if not 0 < n1 < n:
                    continue
                events += n1
                w = n1 * (n - n1) / n
                for v, t in wide.items():
                    q = t.loc[here[at]]
                    for k in (-3, -2, 0, 1, 2, 3):
                        x = 100 * (q[e + k] - q[e - 1]).to_numpy()
                        a = add[v, k]
                        a[0] += w * (x[new[at]].mean() - x[~new[at]].mean())
                        a[1] += w * x.var(ddof=1)
                        a[2] += w
        print(f"  {what}: {events} firms start")
        for v in ("pay", "employees", "turnover"):
            line = []
            for k in (-3, -2, 0, 1, 2, 3):
                d, var, w = add[v, k]
                if w and var:
                    z = d / var ** 0.5
                    line.append(f"{k:+d}: {d / w:+.1f} (z {z:+.1f})")
                    if abs(z) > limit:
                        bad.append(f"{v} moves around the start of {what}")
            print(f"    {v:10}", "  ".join(line))


def main(folder):
    B = Build(folder)
    print(f"{folder}: {B.people:,} people")
    print("the finished files, counted again")
    into, out = files_of(B)
    print("  all hold" if not bad else f"  {len(bad)} fail")
    tests(B, into, out)
    no_effect(B, into, out)
    print("in the files: foreign-owned firms, their share of firms and of full-time employees, their pay against the same section and size | parents, rows, affiliates, employees abroad")
    for y in sorted({*into, *out}):
        line = f"  {y}: "
        if y in into:
            f = B.firm[y]
            m = f.index.isin(into[y].index)
            g = f[(f.GF_AARSV > 0) & (f.GF_LGAGMV > 0)]
            pay = np.log(g.GF_LGAGMV / g.GF_AARSV)
            cell = g.GF_GR019_DB07.astype(str) + pd.cut(g.GF_AARSV, [0, 2, 5, 10, 20, 50, 1e9], right=False).astype(str)
            line += f"{m.sum():4} {m.mean():.4f} {f.GF_AARSV[m].sum() / f.GF_AARSV.sum():.3f} {100 * (pay - pay.groupby(cell).transform('mean'))[g.index.isin(into[y].index)].mean():+.1f}%"
        if y in out:
            d = out[y]
            line += f" | {d.CVRNR.nunique():3} {len(d):4} {d.DS_SELSKABER.sum():4} {d.DS_ANSATTE.sum():7,}"
        print(line)
    if bad:
        print("FAILED: " + "; ".join(bad[:20]))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
