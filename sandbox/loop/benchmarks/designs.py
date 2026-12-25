"""Five research designs run on a sandbox population as it is. One effect is planted in Datamark 1.0 (the child penalty,
sandbox/planted.json); the four other designs ask what the population shows by itself.

  child_penalty   earnings around the birth of a first child, mothers and fathers (Kleven, Landais and Søgaard 2019)
  firm_movers     wages of people who change workplace, by the pay level of the workplace left and joined (Card, Heining and Kline 2013)
  job_loss        earnings and prescriptions around the loss of a long-held job (Jacobson, LaLonde and Sullivan 1993)
  bunching        the number of wage earners around the top-tax threshold (Chetty, Friedman, Olsen and Pistaferri 2011)
  parental_death  earnings of adult sons and daughters around the first death of a parent (Jensen and Zhang 2026)

Every event is used (unbalanced panels), except in parental_death, which needs all eleven years. Where a threshold from the paper cannot hold in a small population it is adapted, and the adaptation is written in ADAPTED so the figures can say so."""
import csv, os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ADAPTED = {
    "child_penalty": "First births 1998-2025, parents aged 20-45 at the birth, each seen in 2008-2025 only (unbalanced). The paper: births 1985-2003, balanced from 5 years before to 10 after.",
    "firm_movers": "Workplace pay level = mean log hourly wage of the other workers there (2 or more main jobs). Movers: 2 years at the old workplace, then 2 at the new. The paper: all co-workers in full establishments.",
    "job_loss": "Job loss = 3 or more years at a workplace with 5 or more workers, which then closes or sheds 30% or more, and the worker leaves. Ages 24-54. The paper: 6 or more years of tenure, firms of 50 or more.",
    "parental_death": "Every first death of a parent in the years shown, because the files have no cause of death; child aged 25-50, both parents in the files, earnings in all 11 years; next to people of the same sex and year of birth who lose no parent until 5 years later; kroner of the year. The paper: unexpected deaths 1985-2014, one matched neighbour each, 2020 kroner.",
    "bunching": "Bins of DKK 2,500 (the paper: 1,000), 2008-2024 pooled. Top-tax base approximated: personal income less 8% labour market contribution, plus net capital income above the allowance; no pension deductions.",
}


def ols(X, y, cluster=None):
    """Least squares; with a cluster, standard errors that allow any correlation inside a cluster."""
    inv = np.linalg.pinv(X.T @ X)
    beta = inv @ (X.T @ y)
    if cluster is None:
        return beta, None
    u = y - X @ beta
    S = pd.DataFrame(X * u[:, None]).groupby(np.asarray(cluster)).sum().to_numpy()
    return beta, np.sqrt(np.diag(inv @ (S.T @ S) @ inv))


def dummies(s, drop=None):
    d = pd.get_dummies(s, dtype=float)
    if drop is not None and drop in d.columns:
        d = d.drop(columns=drop)
    return d


def people(sb):
    bef = sb.panel("BEF", None, ["PNR", "FOED_DAG", "KOEN", "MOR_ID", "FAR_ID"])
    return bef.drop_duplicates("PNR").set_index("PNR")


# ---------------------------------------------------------------------------------------------------------------------
def child_penalty(sb, outcome=None, births=None, ages=(20, 45)):
    """The event study around the first child. As the benchmark runs it: earnings (ERHVERVSINDK_13), every first birth,
    parents aged 20 to 45 at the birth. The tests of the planted effect (sandbox/measure_planted.py) call it with another
    outcome (a frame with PNR, YEAR and Y; rows that are missing are left out), with first births in given years only
    (births = (first year, last year)) or without the limit on age (ages = None)."""
    ppl = people(sb)
    born = ppl.FOED_DAG.dt.year
    first = pd.concat([ppl[ppl.MOR_ID != ""].groupby("MOR_ID").FOED_DAG.min(), ppl[ppl.FAR_ID != ""].groupby("FAR_ID").FOED_DAG.min()]).dt.year
    first = first[~first.index.duplicated() & first.index.isin(ppl.index)]
    d = sb.panel("IND", None, ["PNR", "ERHVERVSINDK_13"]).rename(columns={"ERHVERVSINDK_13": "Y"}) if outcome is None else outcome[["PNR", "YEAR", "Y"]]
    d = d[d.PNR.isin(first.index)].copy()
    d["E"] = d.PNR.map(first)
    d["t"] = d.YEAR - d.E
    d["age"] = d.YEAR - d.PNR.map(born)
    d["sex"] = d.PNR.map(ppl.KOEN)
    d["age_birth"] = d.E - d.PNR.map(born)
    d = d[(d.t >= -5) & (d.t <= 10)]
    if ages is not None:
        d = d[(d.age_birth >= ages[0]) & (d.age_birth <= ages[1])]
    if births is not None:
        d = d[(d.E >= births[0]) & (d.E <= births[1])]
    ts = list(range(-5, 11))
    out = {"t": ts, "parents": int(d.PNR.nunique()), "first_births": {int(k): int(v) for k, v in d.drop_duplicates("PNR").E.value_counts().sort_index().items()}}
    part = {}
    for sex, name in ((1, "men"), (2, "women")):
        g = d[d.sex == sex]
        ev = dummies(g.t, drop=-1)
        X = np.column_stack([ev.to_numpy(), dummies(g.age).iloc[:, 1:].to_numpy(), dummies(g.YEAR).iloc[:, 1:].to_numpy(), np.ones(len(g))])
        y = g.Y.to_numpy(float)
        beta, se = ols(X, y, g.PNR.to_numpy())
        k = ev.shape[1]
        base = X[:, k:] @ beta[k:]                                   # what the model predicts without the child
        cf = pd.Series(base).groupby(g.t.to_numpy()).mean()
        a = dict(zip(ev.columns, beta[:k]))
        s = dict(zip(ev.columns, se[:k]))
        part[name] = {"alpha": [float(a.get(t, 0.0)) for t in ts], "alpha_se": [float(s.get(t, 0.0)) for t in ts], "counterfactual": [float(cf.get(t, np.nan)) for t in ts],
                      "n": [int((g.t == t).sum()) for t in ts], "people": int(g.PNR.nunique())}
        part[name]["P"] = [a_ / c for a_, c in zip(part[name]["alpha"], part[name]["counterfactual"])]
        part[name]["P_se"] = [s_ / c for s_, c in zip(part[name]["alpha_se"], part[name]["counterfactual"])]
    out.update(part)
    pen = [(m - w) / c for m, w, c in zip(part["men"]["alpha"], part["women"]["alpha"], part["women"]["counterfactual"])]
    out["penalty"] = pen
    out["penalty_years_5_to_10"] = float(np.mean(pen[10:16]))
    out["penalty_year_10"] = float(pen[15])
    if outcome is None:
        key = answer_key(sb)
        if key is not None:
            # What is planted, for this sample and this outcome: among the mothers at each year, the earnings they would have
            # without their own load (the answer key beside the downloads), against the earnings they have. No regression.
            m = d[d.sex == 2].merge(key, on=["PNR", "YEAR"], how="left")
            m["gap"] = (m.LOENMV_13_WITHOUT_HER_LOAD - m.LOENMV_13).fillna(0)
            g = m.groupby("t")
            out["planted"] = {"penalty": [float(g.gap.sum().get(t, 0.0) / (g.Y.sum().get(t, np.nan) + g.gap.sum().get(t, 0.0))) for t in ts], "mothers_with_a_load": [int((m[m.t == t].gap != 0).sum()) for t in ts]}
            out["planted"]["penalty_years_5_to_10"] = float(np.mean(out["planted"]["penalty"][10:16]))
    return out


def answer_key(sb):
    """The answer key of the planted effect, if the town has one: files/sandbox/dst-sandbox-v<version>-answer-key.csv beside the town's folders."""
    import glob
    found = sorted(glob.glob(os.path.join(sb.folder, "..", "..", "files", "sandbox", "dst-sandbox-v*-answer-key.csv")))
    if not found or not os.path.exists(os.path.join(sb.folder, "planted_child_penalty.csv")):
        return None
    return pd.read_csv(found[-1], dtype={"PNR": str})[["PNR", "YEAR", "LOENMV_13", "LOENMV_13_WITHOUT_HER_LOAD"]]


# ---------------------------------------------------------------------------------------------------------------------
def firm_movers(sb):
    j = sb.panel("IDAN", None, ["PNR", "ARBNR", "TYPE_2008", "SMAL_TIMELOEN"])
    j = j[(j.TYPE_2008 == "H") & (j.SMAL_TIMELOEN > 0)].drop_duplicates(["PNR", "YEAR"]).copy()
    j["lw"] = np.log(j.SMAL_TIMELOEN)
    g = j.groupby(["YEAR", "ARBNR"]).lw
    n, s = g.transform("size"), g.transform("sum")
    j["co"] = ((s - j.lw) / (n - 1)).where(n > 1)
    j["q"] = j.groupby("YEAR").co.transform(lambda x: pd.qcut(x, 4, labels=False, duplicates="drop") + 1)
    A, W, Q = (j.pivot(index="PNR", columns="YEAR", values=c) for c in ("ARBNR", "lw", "q"))
    rows = []
    years = sorted(A.columns)
    for y in years[2:-1]:
        m = (A[y - 2] == A[y - 1]) & (A[y] == A[y + 1]) & (A[y - 1] != A[y]) & Q[y - 1].notna() & Q[y].notna()
        m &= W[[y - 2, y - 1, y, y + 1]].notna().all(axis=1)
        if m.any():
            rows.append(pd.DataFrame({"o": Q.loc[m, y - 1].astype(int), "d": Q.loc[m, y].astype(int), "w-2": W.loc[m, y - 2], "w-1": W.loc[m, y - 1], "w0": W.loc[m, y], "w1": W.loc[m, y + 1]}))
    mv = pd.concat(rows)
    cells = {}
    for (o, dq), g in mv.groupby(["o", "d"]):
        w = g[["w-2", "w-1", "w0", "w1"]]
        cells[f"{o}->{dq}"] = {"n": int(len(g)), "mean": [float(x) for x in w.mean()], "se": [float(x) for x in w.sem()],
                               "change": float((w[["w0", "w1"]].mean(axis=1) - w[["w-2", "w-1"]].mean(axis=1)).mean()),
                               "change_se": float((w[["w0", "w1"]].mean(axis=1) - w[["w-2", "w-1"]].mean(axis=1)).sem())}
    size = j.groupby(["YEAR", "ARBNR"]).size()
    return {"k": [-2, -1, 0, 1], "movers": int(len(mv)), "cells": cells, "workplaces_per_year": float(size.groupby("YEAR").size().mean()),
            "median_workers_per_workplace": float(size.median()), "share_of_main_jobs_with_a_coworker": float(j.co.notna().mean()),
            "spread_of_workplace_pay_sd": float(j.co.std()), "spread_of_log_wage_sd": float(j.lw.std())}


# ---------------------------------------------------------------------------------------------------------------------
def job_loss(sb):
    ppl = people(sb)
    born = ppl.FOED_DAG.dt.year
    j = sb.panel("IDAN", None, ["PNR", "ARBNR", "TYPE_2008"])
    j = j[j.TYPE_2008 == "H"].drop_duplicates(["PNR", "YEAR"])
    A = j.pivot(index="PNR", columns="YEAR", values="ARBNR")
    size = j.groupby(["YEAR", "ARBNR"]).size()
    years = sorted(A.columns)
    event, ever = {}, set()
    for y in years[3:]:
        wp = A[y - 1]
        ten = wp.notna() & (A[y - 3] == wp) & (A[y - 2] == wp)
        age = (y - 1) - born.reindex(A.index)
        n0 = wp.map(size.get(y - 1, pd.Series(dtype=float))).fillna(0)
        n1 = wp.map(size.get(y, pd.Series(dtype=float))).fillna(0)
        ok = ten & (age >= 24) & (age <= 54) & (n0 >= 5)
        ever |= set(A.index[ok])
        lost = ok & (n1 <= 0.7 * n0) & (A[y] != wp)
        for p in A.index[lost]:
            event.setdefault(p, y)
    controls = ever - set(event)
    ids = list(event) + sorted(controls)
    inc = sb.panel("IND", None, ["PNR", "ERHVERVSINDK_13"])
    inc = inc[inc.PNR.isin(ids)].copy()
    rx = sb.panel("LMDB", None, ["PNR"])
    rx = rx[rx.PNR.isin(ids)].groupby(["PNR", "YEAR"]).size().rename("rx").reset_index()
    d = inc.merge(rx, on=["PNR", "YEAR"], how="left")
    d["rx"] = d.rx.fillna(0.0)
    d["E"] = d.PNR.map(event)
    d["t"] = d.YEAR - d.E
    d = d[d.E.isna() | ((d.t >= -5) & (d.t <= 10))]
    ts = list(range(-5, 11))
    ev = pd.DataFrame({t: (d.t == t).astype(float) for t in ts if t != -3})
    yr = dummies(d.YEAR).iloc[:, 1:]
    age = dummies((d.YEAR - d.PNR.map(born)).clip(18, 70)).iloc[:, 1:]     # age, as in the paper, so that ageing is not read as an effect
    age.columns = [f"age{c}" for c in age.columns]
    Z = pd.concat([ev, yr, age], axis=1)
    Zd = (Z - Z.groupby(d.PNR.to_numpy()).transform("mean")).to_numpy()       # within person
    out = {"t": ts, "displaced": len(event), "controls": len(controls), "events_by_year": {int(k): int(v) for k, v in pd.Series(event).value_counts().sort_index().items()},
           "n": [int((d.t == t).sum()) for t in ts]}
    for col, name in (("ERHVERVSINDK_13", "earnings"), ("rx", "prescriptions")):
        y = d[col].to_numpy(float)
        yd = y - pd.Series(y).groupby(d.PNR.to_numpy()).transform("mean").to_numpy()
        beta, se = ols(Zd, yd, d.PNR.to_numpy())
        b = dict(zip(ev.columns, beta[:ev.shape[1]]))
        s = dict(zip(ev.columns, se[:ev.shape[1]]))
        ref = float(d.loc[d.t == -3, col].mean())
        out[name] = {"delta": [float(b.get(t, 0.0)) for t in ts], "se": [float(s.get(t, 0.0)) for t in ts], "mean_3_years_before": ref}
    out["earnings"]["delta_share"] = [x / out["earnings"]["mean_3_years_before"] for x in out["earnings"]["delta"]]
    out["earnings"]["se_share"] = [x / out["earnings"]["mean_3_years_before"] for x in out["earnings"]["se"]]
    return out


# ---------------------------------------------------------------------------------------------------------------------
def thresholds():
    return {int(r["year"]): (int(r["top_tax_threshold_dkk"]), int(r["capital_income_allowance_dkk"])) for r in csv.DictReader(open(os.path.join(HERE, "top_tax.csv")))}


def excess_mass(centers, counts, width, window=7500, degree=7):
    """Bunching as in Chetty et al.: counts in the window above a polynomial fitted outside it, over the fitted height there."""
    x = centers / 50000.0
    inside = np.abs(centers) < window
    coef = np.polyfit(x[~inside], counts[~inside], degree)
    fit = np.polyval(coef, x)
    b = (counts[inside] - fit[inside]).sum() / fit[inside].mean()
    return b * width / 1000.0, fit            # in units of DKK 1,000 bins, the paper's unit


def bunching(sb, width=2500, reach=50000):
    thr = thresholds()
    d = sb.panel("IND", sorted(thr), ["PNR", "LOENMV_13", "NETOVSKUD_13", "ERHVERVSINDK_13", "PERINDKIALT_13", "FORMUEINDK_BRUTTO", "RENTUDGPR"])
    d = d[(d.LOENMV_13 > 0) & (d.NETOVSKUD_13 == 0)].copy()
    cap = d.FORMUEINDK_BRUTTO - d.RENTUDGPR
    allow = d.YEAR.map(lambda y: thr[y][1])
    base = d.PERINDKIALT_13 - d.FORMUEINDK_BRUTTO - 0.08 * d.ERHVERVSINDK_13 + (cap - allow).clip(lower=0)
    z = base - d.YEAR.map(lambda y: thr[y][0])
    edges = np.arange(-reach, reach + width, width)
    counts = np.histogram(z, edges)[0].astype(float)
    centers = (edges[:-1] + edges[1:]) / 2
    b, fit = excess_mass(centers, counts, width)
    rng = np.random.default_rng(1)
    resid = counts - fit
    boot = [excess_mass(centers, fit + rng.choice(resid, len(resid)), width)[0] for _ in range(500)]
    return {"centers": [float(c) for c in centers], "counts": [int(c) for c in counts], "fit": [float(f) for f in fit], "b": float(b), "b_se": float(np.std(boot)),
            "wage_earner_years": int(len(d)), "in_range": int(counts.sum()), "above_threshold_share": float((z > 0).mean()),
            "share_by_year_above": {int(y): float((z[d.YEAR == y] > 0).mean()) for y in sorted(thr)}}


def parental_death(sb, window=5, ages=(25, 50)):
    """The event study around the first death of a parent, sons and daughters apart. For each year of death there is a
    stack: the adult children whose first parental death falls in that year, and people who lose no parent until `window`
    years later, with the same year as their date. Everybody has both parents in the files, is 25 to 50 in that year and
    has earnings (ERHVERVSINDK_13) in all 2 * window + 1 years. Earnings are capped at the 1st and 99th percentile of
    these person-years. The estimate at event time k is the difference between the two groups in the change of earnings
    since the year before the death, inside cells of year of death, sex and year of birth (least squares with a dummy
    for each cell; a person who serves in several stacks is one cluster)."""
    ppl = people(sb)
    born = ppl.FOED_DAG.dt.year
    dead = sb.load("DOD", sb.years["DOD"][-1], ["PNR", "DODDATO"]).drop_duplicates("PNR").set_index("PNR").DODDATO.dt.year
    kids = ppl[ppl.MOR_ID.isin(ppl.index) & ppl.FAR_ID.isin(ppl.index)]             # both parents are people of the files
    first = pd.concat([kids.MOR_ID.map(dead), kids.FAR_ID.map(dead)], axis=1).min(axis=1)   # the year a parent first dies; missing if both live at the end
    own = pd.Series(kids.index.map(dead), index=kids.index)
    inc = sb.panel("IND", None, ["PNR", "ERHVERVSINDK_13"])
    Y = inc[inc.PNR.isin(kids.index)].pivot(index="PNR", columns="YEAR", values="ERHVERVSINDK_13")
    years = sorted(Y.columns)
    ts = list(range(-window, window + 1))
    rows = []
    for y in range(years[0] + window, years[-1] - window + 1):
        age = y - born.reindex(kids.index)
        ok = (age >= ages[0]) & (age <= ages[1]) & ~(own <= y + window)                # alive through the window
        seen = Y.reindex(kids.index)[[y + k for k in ts]]
        ok &= seen.notna().all(axis=1)
        treated, control = ok & (first == y), ok & ~(first <= y + window)
        for flag, grp in ((1.0, treated), (0.0, control)):
            d = seen[grp].copy()
            d.columns = ts
            d["PNR"], d["T"], d["E"] = d.index, flag, y
            rows.append(d.reset_index(drop=True))
    d = pd.concat(rows, ignore_index=True)
    lo, hi = np.quantile(d[ts].to_numpy(), [0.01, 0.99])
    d[ts] = d[ts].clip(lo, hi)
    d["KOEN"], d["B"] = d.PNR.map(ppl.KOEN).astype(int), d.PNR.map(born).astype(int)
    d["cell"] = d.groupby(["E", "KOEN", "B"]).ngroup()
    both = d.groupby("cell").T.transform("nunique") == 2                                 # a cell needs somebody of each group
    d = d[both].copy()
    out = {"t": ts, "window": window, "death_years": [int(d.E.min()), int(d.E.max())], "events": int(d["T"].sum()), "controls": int(d.PNR[d["T"] == 0].nunique()),
           "control_rows": int((d["T"] == 0).sum()), "events_by_year": {int(k): int(v) for k, v in d[d["T"] == 1].E.value_counts().sort_index().items()},
           "capped_at": [float(lo), float(hi)]}

    def gap(g, y):
        """Treated less control in y, inside the cells: the coefficient and its standard error, clustered by person."""
        T = g["T"].to_numpy() - g.groupby("cell")["T"].transform("mean").to_numpy()
        y = y - pd.Series(y, index=g.index).groupby(g.cell).transform("mean").to_numpy()
        b = float(T @ y / (T @ T))
        score = pd.Series(T * (y - b * T)).groupby(g.PNR.to_numpy()).sum().to_numpy()
        return b, float(np.sqrt(score @ score) / (T @ T))

    for sex, name in ((1, "sons"), (2, "daughters")):
        g = d[d.KOEN == sex]
        base = float(g.loc[g["T"] == 1, -1].mean())
        est = [gap(g, (g[k] - g[-1]).to_numpy(float)) if k != -1 else (0.0, 0.0) for k in ts]
        after, before = [k for k in ts if k >= 0], [k for k in ts if k < 0]
        did, did_se = gap(g, (g[after].mean(axis=1) - g[before].mean(axis=1)).to_numpy(float))
        out[name] = {"n": int(g["T"].sum()), "others": int((g["T"] == 0).sum()), "mean_year_before": base,
                     "delta": [b for b, _ in est], "se": [s for _, s in est], "delta_share": [b / base for b, _ in est], "se_share": [s / base for _, s in est],
                     "after_less_before": did, "after_less_before_se": did_se, "after_less_before_share": did / base, "after_less_before_se_share": did_se / base}
    return out


DESIGNS = {"child_penalty": child_penalty, "firm_movers": firm_movers, "job_loss": job_loss, "bunching": bunching, "parental_death": parental_death}
