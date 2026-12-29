"""Checks of the pension contributions (INPI) and the cars (DMRB, and their value by family, FORMBIL).

Written and committed before the first line of the code that makes these files (contributions_register.py, cars_register.py) and before any build with
them. Three parts:
1. The finished files. Everything is counted again from the CSV files, with other code than the one that wrote them. The program ends with exit code 1
   if one of these fails, at any size.
2. 317 tests against published numbers (tests_pensions_cars.csv). Bands: 99 per cent of the sampling noise of a simple random draw, for 100,000 people and
   the published seed; they were fixed with the design, when a prototype had seen the numbers of INPI and of the cars. Most tests of the cars were
   expected to miss: partners and children play no part in who has a car. A miss is reported and stays a miss; neither a rule nor a band is changed for it.
   For another size than 100,000 people the numbers are shown without a verdict.
3. That nothing happens around an event. Datamark plants no effect of a car or of paying into a private pension, and a birth makes nobody buy a car.
   - Events: a first car, a first private contribution (nobody counts who had one before, since 2008), and a first birth (MOR_ID, FAR_ID in BEF; people with a
     child born before 2008 in the files are left out). Years 2011 to 2018, ages 23 to 61 in that year (first birth: 20 to 45); in BEF, IND and AKM from three years before to three after.
   - Compared with people of the same sex, birth year and first municipality in the files who had no such event up to the end of that year (first birth: up to three years after).
   - Looked at after a car and a contribution: pay (LOENMV_13), work (SOCIO13 110 to 139), benefits (OFF_OVERFORSEL_13), prescriptions (rows in LMDB) and, for the years
     to 2015, a stay in hospital (SYHB); and, without asking for three years after, who is dead within three years. After a birth: having a car, and paying in privately.
   - Each number is how a mean moved from the year before the event, against the others: three and two years before, the year itself, one, two and three years after.
   - Sampling noise: if the event means nothing, those with one are a random draw from their cell: n1 * n0 / n * the variance in the cell, added up.
   - Band, fixed beforehand: 1 per cent for all numbers together (Bonferroni). Exit code 1 if one is outside.
   - The kinds of contribution must not jump at 60 and 65, where the schemes of PENSFORM change most: among those with an employer's contribution in both of two years, the share whose largest kind
     is another one is at 60 and 65 at most 5 points above the mean of 57 to 59 and 62 to 64.

Run: python3 sandbox/check_pensions_cars.py [<folder of CSVs>]"""
import csv, os, sys
from collections import defaultdict
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
YEARS, FORMBIL = range(2008, 2026), range(2008, 2019)
# the yearly limits in law, typed in from the sources named in fetch_contributions.py: instalments and pensions that end; lump sums; old-age savings, far from and near the pension age
INSTALMENTS = {2010: 100000, 2011: 100000, 2012: 50000, 2013: 50000, 2014: 50900, 2015: 51700, 2016: 52400, 2017: 53500, 2018: 54700, 2019: 55900, 2020: 57200, 2021: 58500, 2022: 59200, 2023: 60900, 2024: 63100, 2025: 65500}
LUMP = {2008: 44500, 2009: 46000, 2010: 46000, 2011: 46000, 2012: 46000}
OLD_AGE = {2013: (27600, 27600), 2014: (28100, 28100), 2015: (28600, 28600), 2016: (28900, 28900), 2017: (29600, 29600), 2018: (5100, 46000), 2019: (5200, 48000), 2020: (5300, 50200), 2021: (5400, 52400),
           2022: (5500, 54200), 2023: (8800, 56900), 2024: (9100, 58900), 2025: (9400, 61200)}
FUEL = {"1", "2", "4", "10"}
bad = []


def ok(what, good, more=""):
    """One check of part 1: good is a truth value or a series of them."""
    n = int((~good).sum()) if hasattr(good, "sum") else int(not good)
    if n:
        bad.append(what)
        print(f"  FAILS: {what} ({n:,} rows) {more}")


def inpi_columns(y):
    c = "PNR QARBPEN QPRIPEN QARBPENL QARBPENK QPRIPENL QPRIPENK ARBPEN10 PRIPEN10 ARBPEN12 ARBPEN14 ARBPEN15 ARBPEN16 PRIPEN12 PRIPEN14 PRIPEN15 ARBPEN13 PRIPEN13".split()
    return set(c + ["ARBPEN11", "PRIPEN11"] * (y <= 2011) + ["ARBPEN11_2012", "ARBPEN18", "PRIPEN11_2012", "PRIPEN18"] * (y >= 2010) + ["ARBPEN4445", "PRIPEN33"] * (y >= 2013))


class Build:
    def __init__(self, folder):
        self.folder = folder
        self.bef = {y: self.read(f"BEF{y}12", usecols=["PNR", "FOED_DAG", "ALDER", "KOEN", "KOM", "FAMILIE_ID", "PLADS", "HUSTYPE", "ANTBOERNF", "MOR_ID", "FAR_ID"]).set_index("PNR", drop=False) for y in range(2007, 2026)}
        self.people = len(self.bef[2007])

    def read(self, name, **k):
        return pd.read_csv(os.path.join(self.folder, name + ".csv"), dtype={c: str for c in "PNR EJER_PNR KOERETOEJ_ID DRIVKRAFTTYPE MOR_ID FAR_ID CPSSKATKOD SSKTYPKOD SOCIO13".split()}, keep_default_na=False,
                           na_values={c: [""] for c in "LOENMV_13 OFF_OVERFORSEL_13".split()}, **k)


def contributions(B):
    out, lump = {}, 0
    for y in YEARS:
        name, d = f"INPI{y}", B.read(f"INPI{y}")
        ok(f"{name}: the columns", set(d.columns) == inpi_columns(y) and d.columns[0] == "PNR", str(set(d.columns) ^ inpi_columns(y)))
        ok(f"{name}: a person twice", ~d.PNR.duplicated())
        ok(f"{name}: somebody who is not in BEF", d.PNR.isin(B.bef[y].index))
        zero = pd.Series(0, index=d.index)
        g = lambda c: d[c] if c in d else zero
        v = d.drop(columns="PNR")
        if any(t == object for t in v.dtypes):
            ok(f"{name}: an empty cell or a text", False)
            continue
        ok(f"{name}: amounts that are not whole kroner of 0 or more", ((v >= 0) & (v % 1 == 0)).all(axis=1))
        ok(f"{name}: a row without a contribution", d.QARBPEN + d.QPRIPEN + g("PRIPEN33") > 0)
        for a in ("ARB", "PRI"):
            rate = g(f"{a}PEN11_2012") + g(f"{a}PEN18") if y >= 2010 else g(f"{a}PEN11")
            if y in (2010, 2011):
                ok(f"{name}: {a}PEN11 is not {a}PEN11_2012 and {a}PEN18 together", d[f"{a}PEN11"] == rate)
            ok(f"{name}: Q{a}PENL is not the sum of its parts", d[f"Q{a}PENL"] == d[f"{a}PEN10"] + rate + d[f"{a}PEN12"])
            ok(f"{name}: Q{a}PENK is not the sum of its parts", d[f"Q{a}PENK"] == g(f"{a}PEN14") + g(f"{a}PEN15") + g(f"{a}PEN16") + g("ARBPEN4445") * (a == "ARB"))
            ok(f"{name}: Q{a}PEN is not lifelong and lump sum together", d[f"Q{a}PEN"] == d[f"Q{a}PENL"] + d[f"Q{a}PENK"])
        old = d.ARBPEN14 + d.ARBPEN15 + d.ARBPEN16 + d.PRIPEN14 + d.PRIPEN15
        lump += int(old.sum())
        ok(f"{name}: a lump-sum pension above the limit, or after 2012", old <= LUMP.get(y, 0))
        if y in INSTALMENTS:
            ok(f"{name}: instalments above the limit", d.ARBPEN11_2012 + d.ARBPEN12 + d.ARBPEN18 + d.PRIPEN11_2012 + d.PRIPEN12 + d.PRIPEN18 <= INSTALMENTS[y])
        age = d.PNR.map(B.bef[y].ALDER)
        if y in OLD_AGE:
            ok(f"{name}: old-age savings above the limit", d.ARBPEN4445 + d.PRIPEN33 <= age.ge(62).map({True: OLD_AGE[y][1], False: OLD_AGE[y][0]}))
            ok(f"{name}: old-age savings of nobody", bool(d.ARBPEN4445.sum() and d.PRIPEN33.sum()))
        wage = B.read(f"IND{y}12", usecols=["PNR", "LOENMV_13"]).set_index("PNR").LOENMV_13
        w = d.PNR.map(wage)
        ok(f"{name}: an employer's contribution without a wage, or above it", (d.QARBPEN == 0) | (w > 0) & (d.QARBPEN <= w))
        if y >= 2014:
            p = B.read(f"PENSFORM{y}", usecols=["PNR", "SSKTYPKOD", "CPSSKATKOD"])
            p = p[p.SSKTYPKOD.isin(["K", "L", "P"])]
            ok(f"{name}: a contribution without a scheme in PENSFORM", d.PNR.isin(set(p.PNR)))
            ok(f"{name}: a private contribution with a tax deduction, and no scheme that pays out over time", (d.QPRIPEN == 0) | d.PNR.isin(set(p.PNR[p.CPSSKATKOD.isin(["01", "02", "07"])])))
        out[y] = d.set_index("PNR")
    ok("INPI: no lump-sum pension at all", lump > 0)
    return out


def cars(B):
    out, before, seen = {}, None, {}
    for y in YEARS:
        name, d = f"DMRB{y}", B.read(f"DMRB{y}")
        ok(f"{name}: the columns", list(d.columns) == "KOERETOEJ_ID EJER_PNR E_GYLDIGFRA FOERSTEREGISTRERINGDATO DRIVKRAFTTYPE KOERETOEJART EJERSEKTOR".split(), str(list(d.columns)))
        ok(f"{name}: a car twice", ~d.KOERETOEJ_ID.duplicated())
        b = B.bef[y]
        ok(f"{name}: an owner who is not in BEF, or under 18", d.EJER_PNR.map(b.ALDER).ge(18))
        start, reg = pd.to_datetime(d.E_GYLDIGFRA, format="%Y-%m-%d", errors="coerce"), pd.to_datetime(d.FOERSTEREGISTRERINGDATO, format="%Y-%m-%d", errors="coerce")
        ok(f"{name}: a date that is not one", start.notna() & reg.notna())
        ok(f"{name}: owned before the first registration, or after the year", (start >= reg) & (start <= f"{y}-12-31"))
        born = pd.to_datetime(d.EJER_PNR.map(b.FOED_DAG))
        ok(f"{name}: owned before the owner was 18", (start.dt.year - born.dt.year) * 10000 + (start.dt.month * 100 + start.dt.day) - (born.dt.month * 100 + born.dt.day) >= 180000)
        ok(f"{name}: another fuel", d.DRIVKRAFTTYPE.isin(FUEL))
        n = {c: (r, f) for c, r, f in zip(d.KOERETOEJ_ID, d.FOERSTEREGISTRERINGDATO, d.DRIVKRAFTTYPE)}
        ok(f"{name}: a car with another first registration or fuel than before", all(seen.get(c, v) == v for c, v in n.items()))
        seen.update(n)
        now = {c: (o, s) for c, o, s in zip(d.KOERETOEJ_ID, d.EJER_PNR, d.E_GYLDIGFRA)}
        if before is not None:
            both = [(before[c], v) for c, v in now.items() if c in before]
            ok(f"{name}: a car kept, with another day of purchase", all(a == v for a, v in both if a[0] == v[0]))
            ok(f"{name}: a car with a new owner, bought in another year", all(v[1][:4] == str(y) for a, v in both if a[0] != v[0]))
            ok(f"{name}: a car that was not there last year, bought before this one", all(v[1][:4] == str(y) for c, v in now.items() if c not in before))
        before = now
        if y in FORMBIL:
            f = B.read(f"FORMBIL{y}")
            ok(f"FORMBIL{y}: the columns", list(f.columns) == ["FAMILIE_ID", "VEJLEDENDE_SALGSPRIS"])
            ok(f"FORMBIL{y}: a family twice", ~f.FAMILIE_ID.duplicated())
            ok(f"FORMBIL{y}: not the families with a car in DMRB{y}", set(f.FAMILIE_ID) == set(d.EJER_PNR.map(b.FAMILIE_ID)))
            ok(f"FORMBIL{y}: a value that is not a whole number above 0", f.VEJLEDENDE_SALGSPRIS.gt(0) & (f.VEJLEDENDE_SALGSPRIS % 1 == 0))
            out["value", y] = f
        out[y] = d
    return out


def tests(B, inpi, car):
    print("tests against published numbers" + ("" if B.people == PEOPLE else f" (the bands are for {PEOPLE:,} people: no verdict)"))
    groups = {"25UN": (0, 24), "2534": (25, 34), "3544": (35, 44), "4554": (45, 54), "5564": (55, 64), "65-": (65, 200)}
    score, far = defaultdict(lambda: [0, 0]), []
    fam = {}
    for y in YEARS:
        b = B.bef[y]
        h = b[b.PLADS <= 2].groupby("FAMILIE_ID").agg(t=("HUSTYPE", "min"), k=("ANTBOERNF", "first"))
        kind = np.where(h.t == 5, "IHJB", np.where(h.t.isin([3, 4]), np.where(h.k > 0, "PAMB", "PAUB"), np.where(h.k > 0, "ENMB", "ENUB")))
        fam[y] = pd.Series(kind, index=h.index)
    paid = lambda y: inpi[y][inpi[y].QARBPEN + inpi[y].QPRIPEN > 0]          # as when the tests were fixed: contributions through an employer or with a tax deduction
    for r in pd.read_csv(os.path.join(HERE, "tests_pensions_cars.csv")).itertuples():
        i, y = r.id.split("-"), int(r.year)
        if i[0] == "P1":
            lo, hi = groups["65-" if i[2] == "65" else i[2]]
            b = B.bef[y].loc[paid(y).index]
            got = int(((b.KOEN == (1 if i[1] == "M" else 2)) & b.ALDER.between(lo, hi)).sum())
        elif i[0] == "P2":
            got = len(paid(y))
        elif i[0] == "C1":
            f = set(car[y].EJER_PNR.map(B.bef[y].FAMILIE_ID))
            got = int(((fam[y] == i[1]) & fam[y].index.isin(f)).sum())
        else:
            got = len(car["value", y])
        good = r.lowest <= got <= r.highest
        k = i[0] if i[0] != "C1" else f"C1-{i[1]}"
        score[k][0] += good
        score[k][1] += 1
        far.append((abs(got / r.expected - 1), r.id, got, r.expected, r.lowest, r.highest, good))
        if i[0] in ("F1", "P2") or y in (2008, 2018, 2025) and i[0] == "C1":
            print(f"  {r.id:14} {r.what[:60]:60} {got:>8,} | {r.expected:,.0f} [{r.lowest:,.0f} to {r.highest:,.0f}]" + (("  pass" if good else "  MISS") if B.people == PEOPLE else ""))
    print("  the five furthest from the published number:", "; ".join(f"{i} {got:,} against {e:,.0f}" for _, i, got, e, *_ in sorted(far, reverse=True)[:5]))
    if B.people == PEOPLE:
        what = {"P1": "people with any contribution, by sex and age", "P2": "rows of INPI", "F1": "rows of FORMBIL"}
        for k, (a, n) in score.items():
            print(f"  {k}: {a} of {n} pass   {what.get(k, 'families with a private car')}")
        print(f"  {sum(a for a, _ in score.values())} of {sum(n for _, n in score.values())} pass")


def no_effect(B, inpi, car):
    """Part 3."""
    ids = sorted(set().union(*(b.index for b in B.bef.values())))
    at, n = {p: i for i, p in enumerate(ids)}, len(ids)
    pos = lambda s: np.fromiter((at[p] for p in s), int)
    y0, T = 2008, len(YEARS)
    blank = lambda v=np.nan: np.full((n, T), v)
    v = {k: blank() for k in ("pay", "work", "benefits", "prescriptions", "hospital", "car", "private", "own savings")}
    here, sex, born, place = np.zeros((n, T), bool), np.zeros(n, int), np.zeros(n, int), np.zeros(n, int)
    child = np.full(n, 9999)                         # year of the first child, also one born before 2008 who is in the files
    for y, b in sorted(B.bef.items(), reverse=True):
        i = pos(b.index)
        sex[i], born[i], place[i] = b.KOEN, b.FOED_DAG.str[:4].astype(int), b.KOM          # the first file stays
    for y, b in B.bef.items():
        for c in ("MOR_ID", "FAR_ID"):
            k = b[b[c].isin(at)]
            np.minimum.at(child, pos(k[c]), k.FOED_DAG.str[:4].astype(int).to_numpy())
    for y in YEARS:
        t, i = y - y0, pos(B.bef[y].index)
        here[i, t] = True
        d = B.read(f"IND{y}12", usecols=["PNR", "LOENMV_13", "OFF_OVERFORSEL_13"])
        d = d[d.PNR.isin(at)]
        j = pos(d.PNR)
        v["pay"][j, t], v["benefits"][j, t] = d.LOENMV_13, d.OFF_OVERFORSEL_13
        d = B.read(f"AKM{y}12", usecols=["PNR", "SOCIO13"])
        d = d[d.PNR.isin(at)]
        v["work"][pos(d.PNR), t] = 100 * d.SOCIO13.astype(int).between(110, 139)
        for k in ("prescriptions", "car", "private", "own savings") + (("hospital",) if y <= 2018 else ()):
            v[k][i, t] = 0
        with open(os.path.join(B.folder, f"LMDB{y}12.csv"), encoding="utf-8", newline="") as fh:
            next(fh)
            count = defaultdict(int)
            for line in fh:
                count[line.split(",", 1)[0]] += 1
        for p, c in count.items():
            if p in at:
                v["prescriptions"][at[p], t] = c
        if y <= 2018:
            v["hospital"][pos(p for p in B.read(f"SYHB{y}", usecols=["PNR"]).PNR if p in at), t] = 100
        v["car"][pos(set(car[y].EJER_PNR)), t] = 100
        v["private"][pos(inpi[y].index[inpi[y].QPRIPEN > 0]), t] = 100
        if y >= 2013:
            v["own savings"][pos(inpi[y].index[inpi[y].PRIPEN33 > 0]), t] = 100
    first = lambda m: np.where((m > 0).any(axis=1), (m > 0).argmax(axis=1) + y0, 9999)
    dead = {}
    for r in csv.DictReader(open(os.path.join(B.folder, "DOD2025.csv"), encoding="utf-8")):
        dead[r["PNR"]] = int(r["DODDATO"][:4])
    died = np.array([dead.get(p, 9999) for p in ids])
    events = {"a first car": (first(v["car"]), (23, 61), ("pay", "work", "benefits", "prescriptions", "hospital"), 0), "a first private contribution": (first(v["private"]), (23, 61), ("pay", "work", "benefits", "prescriptions", "hospital"), 0),
              "a first birth": (child, (20, 45), ("car", "private"), 3)}
    claims = 2 * (6 * (5 + 5 + 2) + 2)
    band = NormalDist().inv_cdf(1 - 0.01 / claims / 2)
    # added on 28 December 2026, before the contributions were changed: the savings of one's own that are in no QPRIPEN (PRIPEN33). The first files with them are of 2013 and 2014, so first ones are looked at from 2016 on.
    # A band of its own, so that the bands above stay where they were
    own_claims = 2 * (6 * 4 + 1)
    own_band, late = NormalDist().inv_cdf(1 - 0.01 / own_claims / 2), "a first payment into old-age savings of one's own (PRIPEN33)"
    events[late] = (first(v["own savings"]), (23, 61), ("pay", "work", "benefits", "prescriptions"), 0)
    print(f"no effect around an event: how those with one moved against others since the year before; band {band:.2f} standard errors")

    def cells(e, f, ages, keep, margin):
        i = np.flatnonzero(keep & (e - born >= ages[0]) & (e - born <= ages[1]) & ((f == e) | (f > e + margin)))
        key = pd.Series(sex[i].astype(np.int64) * 10 ** 8 + born[i] * 10 ** 4 + place[i])
        for _, g in key.groupby(key).groups.items():
            g = i[np.asarray(g)]
            new = f[g] == e
            if 0 < new.sum() < len(g):
                yield sex[g[0]], g, new
    for name, (f, ages, what, margin) in events.items():
        add, count = defaultdict(lambda: [0.0, 0.0, 0.0]), defaultdict(int)
        for e in range(2016, 2023) if name == late else range(2011, 2019):
            t = e - y0
            whole = here[:, t - 3:t + 4].all(axis=1) & np.isfinite(v["pay"][:, t - 3:t + 4]).all(axis=1) & np.isfinite(v["work"][:, t - 3:t + 4]).all(axis=1)
            for s, g, new in cells(e, f, ages, whole, margin):
                n1, m = int(new.sum()), len(g)
                w = n1 * (m - n1) / m
                count[s] += n1
                for o in what:
                    if o == "hospital" and e > 2015:
                        continue
                    for k in (-3, -2, 0, 1, 2, 3):
                        x = v[o][g, t + k] - v[o][g, t - 1]
                        a = add[s, o, k]
                        a[0] += w * (x[new].mean() - x[~new].mean())
                        a[1] += w * x.var(ddof=1)
                        a[2] += w
            if margin == 0:
                for s, g, new in cells(e, f, ages, here[:, t], margin):
                    n1, m = int(new.sum()), len(g)
                    w, x = n1 * (m - n1) / m, 100.0 * (died[g] <= e + 3)
                    a = add[s, "dead", 3]
                    a[0] += w * (x[new].mean() - x[~new].mean())
                    a[1] += w * x.var(ddof=1)
                    a[2] += w
        print(f"  {name}: {count[1]:,} men and {count[2]:,} women" + (f"; band {own_band:.2f}" if name == late else ""))
        for s in (1, 2):
            for o in what + (("dead",) if margin == 0 else ()):
                line = []
                for k in (-3, -2, 0, 1, 2, 3):
                    d, var, w = add[s, o, k] if (s, o, k) in add else (0, 0, 0)
                    if w and var:
                        z = d / var ** 0.5
                        line.append(f"{k:+d}: {d / w:+,.1f} (z {z:+.1f})")
                        if abs(z) > (own_band if name == late else band):
                            bad.append(f"{o} moves around {name}")
                print(f"    {'men' if s == 1 else 'women':6}{o:14}", "  ".join(line))
    # the kinds of contribution at 60 and 65
    kinds = lambda y: [c for c in inpi[y] if c.startswith("ARBPEN") and not (c == "ARBPEN11" and y >= 2010)]
    top, turned = {}, defaultdict(lambda: [0, 0])
    for y in range(2014, 2026):
        d = inpi[y][inpi[y].QARBPEN > 0]
        top[y] = d[kinds(y)].idxmax(axis=1)
        if y > 2014:
            both = top[y].index.intersection(top[y - 1].index)
            other, age = top[y][both] != top[y - 1][both], B.bef[y].ALDER.reindex(both)
            for a in range(55, 68):
                turned[a][0] += int(other[age == a].sum())
                turned[a][1] += int((age == a).sum())
    share = {a: 100 * k / max(1, m) for a, (k, m) in turned.items()}
    usual = np.mean([share[a] for a in (57, 58, 59, 62, 63, 64)])
    print("  largest kind of employer's contribution is another one than the year before, per cent, by age:", " ".join(f"{a}: {s:.1f}" for a, s in share.items()), f"| usual {usual:.1f}")
    for a in (60, 65):
        if share[a] > usual + 5:
            bad.append(f"the kinds of contribution jump at {a}")


def main(folder):
    B = Build(folder)
    print(f"{folder}: {B.people:,} people")
    print("the finished files, counted again")
    inpi, car = contributions(B), cars(B)
    print("  all hold" if not bad else f"  {len(bad)} fail")
    tests(B, inpi, car)
    no_effect(B, inpi, car)
    print("in the files: people who pay in, by employer, privately; median share of the wage | owners, cars, bought this year, of them new")
    for y in YEARS:
        d, c = inpi[y], car[y]
        wage = B.read(f"IND{y}12", usecols=["PNR", "LOENMV_13"]).set_index("PNR").LOENMV_13.reindex(d.index)
        a, now = d.QARBPEN > 0, c.E_GYLDIGFRA.str[:4] == str(y)
        print(f"  {y}: {len(d):7,} {a.sum():7,} {(d.QPRIPEN > 0).sum():6,} {(d.QARBPEN[a] / wage[a]).median():.3f} | {c.EJER_PNR.nunique():7,} {len(c):7,} {now.sum():6,} {(now & (c.E_GYLDIGFRA == c.FOERSTEREGISTRERINGDATO)).sum():6,}")
    if bad:
        print("FAILED: " + "; ".join(bad[:20]))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
