"""Checks of the firms' trade and accounts: UHDI and UH_VARER (goods over the border), FIRE (accounts), FIKS and MOMS (purchases and sales in the VAT returns).

Written and committed before the first line of the code that makes these files (trade_register.py, accounts_register.py) and before any build with
them. Three parts:
1. The finished files. Everything is counted again from the CSV files, with other code than the one that wrote them: keys, dates, codes, sums,
   and what the files say about the same firm in FIRM. The program ends with exit code 1 if one of these fails, at any size.
2. 25 tests against published numbers (tests_trade.csv). Bands: 99 per cent of the sampling noise of a simple random draw, for 100,000 people and
   the published seed. They were fixed with the design, when a prototype had been run on the same firms: it missed 15 of the 19 that it could
   answer, so most misses are known in advance. A miss is reported and stays a miss; neither a rule nor a band is changed for it. The column note
   says how far each test is from the numbers of the draw. For another size than 100,000 people the numbers are shown without a verdict.
3. That trade means nothing for pay. Datamark plants no effect of trade, so a firm that starts to trade must not pay, employ or sell differently from others.
   - The start: the first year of a firm with imports or exports (and, counted apart, with exports), if it is 2011 to 2019 and the firm is in FIRM
     with employees in all years from three before to three after. Nothing before 2011, so that no firm that traded all along looks new.
   - Compared with: firms of the same section (GF_GR019_DB07) and the same class of full-time employees over the seven years (mean of GF_AARSV
     below 2, 5, 10, 20, 50, or more) that have no trade (no exports) up to the end of that year.
   - Looked at: the logarithm of pay per full-time employee (GF_LGAGMV over GF_AARSV), of full-time employees, and of turnover per full-time employee;
     how each moved from the year before the start to three and two years before and to the year itself and one, two and three years after.
   - Sampling noise: if the start means nothing, the firms that start are a random draw from their cell. n1 * n0 / n * the variance in the cell, added up.
   - Band, fixed beforehand: 1 per cent for all 36 numbers together (Bonferroni). Exit code 1 if one is outside.

Run: python3 sandbox/check_trade.py [<folder of CSVs>]"""
import json, os, sys
from collections import defaultdict
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
UHDI, UH_VARER, FIRE, FIKS, MOMS, FIRM_LAST = range(2008, 2010), range(2010, 2025), range(2008, 2022), range(2008, 2023), range(2008, 2010), 2022
TEXT = {c: str for c in "CVRNR SENR HOVED_CVR_NR IE VARE LAND UHV_LAND ENHEDSKODE NACE_DB07 VIRKFORM KOMKOD2007 BRANCHE_DB07 CVR_VIRK_FORM GF_GR019_DB07".split()}
EU = set("AT BE BG CY CZ DE EE ES FI FR GR HU IE IT LT LU LV MT NL PL PT RO SE SI SK GB".split())      # of 2008, without Denmark; Croatia joined on 1 July 2013, the United Kingdom left the single market on 1 January 2021
HEAD = {
    "UHDI": "CVRNR SENR IE VARE VRD VGT MGD ENHEDSKODE LAND STATISTIKKODE",
    "UH_VARER": "CVRNR SENR IE VARE VRD VGT MGD ENHEDSKODE UHV_LAND PERIODE_NUMMER STATISTIKKODE",
    "FIKS2008": "CVRNR PERIODE_AAR PERIODE_MD SALG_IALT KOB_IALT BRANCHE_DB07 CVR_VIRK_FORM EXPORTEU EXPORTMV IMPORTEU IMPORT",
    "FIKS": "CVRNR PERIODE_AAR PERIODE_MD SALG_IALT KOB_IALT EKSPORT_IALT IMPORT_IALT INDENLANDSK_SALG INDENLANDSK_KOB EKSPORT_EU_VARER EKSPORT_3LANDE IMPORT_EU_VARER BRANCHE_DB07 CVR_VIRK_FORM JUR_BEL_KOM_KODE",
    "MOMS": "CVRNR KOBIALT SALGIALT EXPORTEU EXPORTMV IMPORTEU IMPORT BRANCHE_DB07 KOMMUNE2007",
}
ALWAYS = """OMS AT AAT EGUL RFEP AARSV PAST BESK XPO LGAG PUDG IAAT FAAT GRBY ATAM AADI FMAA MAAT UVBT LIBE TSVT TGT OMAT HLUL ELUL HLPR ELPR UFKV HENS ALG LGL KGL AKG
KLOE UDHL ADR XVA XAO XAN XVT RUDG ARFS SSAR AARE ATIT TDRT KEB AFAT XINT NACE_DB07 VIRKFORM""".split()
TO_2016 = "KRHE KVV KENE DLG KOMKOD2007".split()
bad = []


def ok(what, good, more=""):
    """One check of part 1: good is a truth value or a series of them."""
    n = int((~good).sum()) if hasattr(good, "sum") else int(not good)
    if n:
        bad.append(what)
        print(f"  FAILS: {what} ({n:,} rows) {more}")


def eu(land, y, m):
    """Is the country in the European Union in the month (1 to 12)?"""
    in_ = land.isin(EU - {"GB"}) | land.eq("XI") | (land.eq("GB") & (y <= 2020))
    return in_ | (land.eq("HR") & ((y > 2013) | ((y == 2013) & (m >= 7))))


class Build:
    def __init__(self, folder):
        self.folder = folder
        self.people = len(self.read("BEF200712", usecols=["PNR"]))
        self.firm = {y: self.read(f"FIRM{y}").set_index("CVRNR", drop=False) for y in range(2008, FIRM_LAST + 1)}

    def read(self, name, **k):
        return pd.read_csv(os.path.join(self.folder, name + ".csv"), dtype=TEXT, keep_default_na=False, na_values={c: [""] for c in ALWAYS + TO_2016 + "VRD VGT MGD GF_AT GF_AAT GF_EGUL GF_RFEP GF_AINV".split() if c not in TEXT}, **k)

    def trade(self, y):
        d = self.read(f"UHDI{y}" if y in UHDI else f"UH_VARER{y}")
        return d.rename(columns={"UHV_LAND": "LAND", "PERIODE_NUMMER": "M"})


def goods():
    """What is traded in a year, from trade.json: (direction, good) -> (the years it exists in, {country: years})."""
    T = json.load(open(os.path.join(HERE, "trade.json"), encoding="utf-8"))
    y0 = T["years"][0]
    span = lambda mask: {y0 + i for i in range(mask.bit_length()) if mask >> i & 1}
    return {(d, g): (span(v["years"]), {c[0]: span(c[2]) for c in v["countries"]}) for d in "12" for g, v in T["goods"][d].items()}


def files_of_trade(B):
    book, seen = goods(), {}
    for y in [*UHDI, *UH_VARER]:
        name = f"UHDI{y}" if y in UHDI else f"UH_VARER{y}"
        raw = B.read(name, nrows=3)
        ok(f"{name}: the columns", list(raw.columns) == HEAD[name[:-4]].split(), str(list(raw.columns)))
        d = B.trade(y)
        firm = B.firm[min(y, FIRM_LAST)]
        ok(f"{name}: a firm that is not in FIRM", d.CVRNR.isin(firm.index))
        if y > FIRM_LAST:
            ok(f"{name}: a firm without a row in IDAN that year", d.CVRNR.isin(set(B.read(f"IDAN{y}", usecols=["CVRNR"]).CVRNR)))
        key = ["CVRNR", "IE", "VARE", "LAND"] + (["M"] if "M" in d else [])
        ok(f"{name}: a row twice", ~d.duplicated(key))
        ok(f"{name}: IE is not 1 or 2", d.IE.isin(["1", "2"]))
        ok(f"{name}: amounts that are not above 0", (d.VRD > 0) & (d.VGT > 0) & ~(d.MGD <= 0))
        ok(f"{name}: a good code that is not eight digits", d.VARE.str.fullmatch(r"\d{8}"))
        ok(f"{name}: a country that is not two letters, or Denmark", d.LAND.str.fullmatch("[A-Z]{2}") & d.LAND.ne("DK"))
        ok(f"{name}: ENHEDSKODE is not 0 exactly for goods without a second quantity", d.ENHEDSKODE.where(d.MGD.isna(), "0").eq("0") & (d.ENHEDSKODE.eq("0") == d.MGD.isna()) & d.ENHEDSKODE.isin(["0", ""]))
        ok(f"{name}: a good with and without a second quantity in one year", d.groupby(["IE", "VARE"]).MGD.agg(lambda v: v.isna().nunique()).le(1))
        ok(f"{name}: an SE number of two firms", d.groupby("SENR").CVRNR.nunique().le(1))
        if "M" in d:
            ok(f"{name}: a month outside 1 to 12", d.M.between(1, 12))
        pairs = d.drop_duplicates(["IE", "VARE", "LAND"])
        ok(f"{name}: a good that was not traded that year", pd.Series([(i, g) in book and y in book[i, g][0] for i, g in zip(pairs.IE, pairs.VARE)], dtype=bool))
        ok(f"{name}: a country that did not trade that good that year", pd.Series([(i, g) in book and y in book[i, g][1].get(c, ()) for i, g, c in zip(pairs.IE, pairs.VARE, pairs.LAND)], dtype=bool))
        s = d.groupby(["CVRNR", "IE"]).VRD.sum().unstack(fill_value=0).reindex(columns=["1", "2"], fill_value=0)
        oms = firm.GF_OMS.reindex(s.index)
        ok(f"{name}: exports not below turnover", s["2"] < oms)
        ok(f"{name}: imports not below turnover", s["1"] < oms)
        seen[y] = (s, len(d), d.groupby("IE").agg(goods=("VARE", "nunique"), countries=("LAND", "nunique")))
    return seen


def covered(f, y):
    """The industries of the accounts statistics: all of B to J, L, M, N and 95 from 2014; before that no D, of E only 383, no 491 and no 60. Never the commercial ports (522210), which the description of the statistics leaves out."""
    b, s = f.GF_BRANCHE.astype(int).map("{:06d}".format), f.GF_GR019_DB07
    c = s.isin(list("BCFGILMN")) | b.str[:2].eq("95")
    if y >= 2014:
        return (c | s.isin(list("DEHJ"))) & b.ne("522210")
    return b.ne("522210") & (c | b.str[:3].eq("383") | (s.eq("H") & ~b.str[:3].eq("491")) | (s.eq("J") & ~b.str[:2].eq("60")))


def files_of_accounts(B):
    out, stock = {}, None
    for y in FIRE:
        name = f"FIRE{y}"
        d = B.read(name)
        key = "CVRNR" if y == 2008 else "HOVED_CVR_NR"
        want = {key, *ALWAYS, *(TO_2016 if y <= 2016 else ())}
        ok(f"{name}: the columns", set(d.columns) == want and d.columns[0] == key, str(want ^ set(d.columns)))
        d = d.set_index(key, drop=False)
        ok(f"{name}: a firm twice", ~d.index.duplicated())
        f = B.firm[y]
        want = f[covered(f, y)]
        ok(f"{name}: not the firms of FIRM in the industries covered", set(d.index) == set(want.index))
        f = f.reindex(d.index)
        ok(f"{name}: empty cells", d[[c for c in d.columns if c not in TEXT]].notna().all(axis=1))
        num = d[[c for c in d.columns if c not in TEXT]]
        ok(f"{name}: amounts that are not whole thousands", (num.drop(columns=["AARSV", "BESK"]) % 1 == 0).all(axis=1))
        for a, b in (("OMS", "GF_OMS"), ("AT", "GF_AT"), ("AAT", "GF_AAT"), ("EGUL", "GF_EGUL"), ("RFEP", "GF_RFEP"), ("XPO", "GF_LGAGMV"), ("XINT", "GF_AINV")):
            m = f[b].notna()
            ok(f"{name}: {a} is not {b} in thousands", (d[a][m] - f[b][m] / 1000).abs() <= 0.51)
        ok(f"{name}: AARSV is not GF_AARSV", (d.AARSV - f.GF_AARSV).abs() < 0.006)
        ok(f"{name}: BESK is not AARSV with the owners", (d.BESK - d.AARSV - f.JUR_VIRK_FORM.map({10: 1, 30: 2}).fillna(0)).abs() < 0.006)
        ok(f"{name}: industry, legal form", d.NACE_DB07.eq(f.GF_BRANCHE.astype(int).map("{:06d}".format).str[:4]) & d.VIRKFORM.eq(f.JUR_VIRK_FORM.astype(str)))
        for what, left, right in (("assets are liabilities", d.AT, d.PAST), ("fixed and current assets", d.AT, d.AAT + d.OMAT), ("fixed assets", d.AAT, d.IAAT + d.MAAT + d.FAAT),
                                  ("tangible assets", d.MAAT, d.GRBY + d.ATAM + d.AADI + d.FMAA), ("current assets", d.OMAT, d.UVBT + d.TGT + d.LIBE),
                                  ("liabilities", d.PAST, d.EGUL + d.HENS + d.ALG + d.LGL + d.KGL + d.AKG), ("staff", d.XPO, d.LGAG + d.PUDG),
                                  ("value added", d.XVT, d.OMS + d.ADR - d.XVA - d.KLOE - d.XAO), ("result", d.RFEP, d.XVT - d.XPO - d.XAN),
                                  ("result after tax", d.AARE, d.ARFS - d.SSAR), ("investment", d.XINT, d.ATIT - d.AFAT)):
            ok(f"{name}: {what} do not add up", left == right)
        if y <= 2016:
            ok(f"{name}: goods used are not purchases less the rise in stocks", d.XVA == d.KVV + d.KRHE + d.KENE - d.DLG)
            ok(f"{name}: municipality", d.KOMKOD2007.astype(int) == f.JUR_BEL_KOM_KODE)
        signed = {"EGUL", "RFEP", "XVT", "ARFS", "AARE", "XINT", "DLG", "XVA"}
        ok(f"{name}: an amount below 0", (num.drop(columns=[c for c in signed if c in num]) >= 0).all(axis=1))
        ok(f"{name}: stocks larger than their sum, receivables larger than theirs, rent above other costs, investment above its sum",
           (d.HLUL + d.ELUL + d.UFKV <= d.UVBT) & (d.TSVT <= d.TGT) & (d.UDHL <= d.XAO) & (d.TDRT + d.KEB <= d.ATIT))
        ok(f"{name}: tax without a company or without a profit", d.SSAR.eq(0) | (~d.VIRKFORM.isin(["10", "30"]) & (d.ARFS > 0)))
        if stock is not None:
            both = d.index.intersection(stock.index)
            ok(f"{name}: opening stock is not last year's closing stock", (d.HLPR[both] == stock.HLUL[both]) & (d.ELPR[both] == stock.ELUL[both]))
            if y <= 2016:
                ok(f"{name}: the rise in stocks is not the difference of two years", d.DLG[both] == d.UVBT[both] - stock.UVBT[both])
        stock = d[["HLUL", "ELUL", "UVBT"]]
        out[y] = d
    return out


def files_of_vat(B, trade):
    out = {}
    for y in FIKS:
        name, f = f"FIKS{y}12", B.firm[y]
        d = B.read(name)
        ok(f"{name}: the columns", list(d.columns) == HEAD["FIKS2008" if y == 2008 else "FIKS"].split(), str(list(d.columns)))
        ok(f"{name}: a firm and month twice", ~d.duplicated(["CVRNR", "PERIODE_MD"]))
        ok(f"{name}: a firm without its twelve months", d.groupby("CVRNR").PERIODE_MD.agg(lambda v: sorted(v) == list(range(1, 13))))
        ok(f"{name}: another year", d.PERIODE_AAR == y)
        ok(f"{name}: not the firms with more than 50,000 kroner of turnover", set(d.CVRNR) == set(f.index[f.GF_OMS > 50000]))
        if y == 2008:
            d = d.assign(EKSPORT_IALT=d.EXPORTEU + d.EXPORTMV, IMPORT_IALT=d.IMPORTEU + d.IMPORT, EKSPORT_EU_VARER=d.EXPORTEU, IMPORT_EU_VARER=d.IMPORTEU)
            d = d.assign(INDENLANDSK_SALG=d.SALG_IALT - d.EKSPORT_IALT, INDENLANDSK_KOB=d.KOB_IALT - d.IMPORT_IALT)
        else:
            ok(f"{name}: sales at home and abroad do not add up", d.SALG_IALT == d.INDENLANDSK_SALG + d.EKSPORT_IALT)
            ok(f"{name}: purchases at home and abroad do not add up", d.KOB_IALT == d.INDENLANDSK_KOB + d.IMPORT_IALT)
            ok(f"{name}: exports to and outside the EU do not add up", d.EKSPORT_IALT == d.EKSPORT_EU_VARER + d.EKSPORT_3LANDE)
            ok(f"{name}: more imports from the EU than imports", d.IMPORT_EU_VARER <= d.IMPORT_IALT)
            ok(f"{name}: municipality", d.JUR_BEL_KOM_KODE == d.CVRNR.map(f.JUR_BEL_KOM_KODE))
        ok(f"{name}: industry, legal form", d.BRANCHE_DB07.eq(d.CVRNR.map(f.GF_BRANCHE.astype(int).map("{:06d}".format))) & d.CVR_VIRK_FORM.eq(d.CVRNR.map(f.JUR_VIRK_FORM.astype(str))))
        ok(f"{name}: an amount below 0", (d[["SALG_IALT", "KOB_IALT", "INDENLANDSK_SALG", "INDENLANDSK_KOB", "EKSPORT_IALT", "IMPORT_IALT", "EKSPORT_EU_VARER", "IMPORT_EU_VARER"]] >= 0).all(axis=1))
        s = d.groupby("CVRNR")[["SALG_IALT", "KOB_IALT", "EKSPORT_IALT", "IMPORT_IALT"]].sum()
        ok(f"{name}: the months do not add up to GF_OMS", (s.SALG_IALT - f.GF_OMS.reindex(s.index) / 1000).abs() <= 0.51)
        t = B.trade(y)
        month = t.M if "M" in t else 1
        t = t.assign(M=month, EU=eu(t.LAND, y, month))
        t = t[t.CVRNR.isin(s.index)]
        if y not in UHDI:      # month by month; before 2010 the trade file is by year
            want = t.groupby(["CVRNR", "M", "IE", "EU"]).VRD.sum() / 1000
            for ie, whole, part in (("2", "EKSPORT_IALT", "EKSPORT_EU_VARER"), ("1", "IMPORT_IALT", "IMPORT_EU_VARER")):
                w = want[want.index.get_level_values("IE") == ie]
                for col, v in ((whole, w.groupby(level=[0, 1]).sum()), (part, w[w.index.get_level_values("EU")].groupby(level=[0, 1]).sum())):
                    have = d.set_index(["CVRNR", "PERIODE_MD"])[col]
                    ok(f"{name}: {col} is not the trade of UH_VARER", (have - v.reindex(have.index).fillna(0)).abs() <= 1.01)
        year = t.groupby(["CVRNR", "IE"]).VRD.sum().unstack(fill_value=0).reindex(columns=["1", "2"], fill_value=0).reindex(s.index, fill_value=0) / 1000
        ok(f"{name}: the year's trade is not that of the trade file", ((s.EKSPORT_IALT - year["2"]).abs() <= 12) & ((s.IMPORT_IALT - year["1"]).abs() <= 12))
        out[y] = (s, d)
        if y in MOMS:
            m = B.read(f"MOMS{y}")
            ok(f"MOMS{y}: the columns", list(m.columns) == HEAD["MOMS"].split())
            m = m.set_index("CVRNR")
            ok(f"MOMS{y}: a firm twice, or not the firms of FIKS", m.index.is_unique and set(m.index) == set(s.index))
            s = s.reindex(m.index)
            ok(f"MOMS{y}: not the sum of FIKS", (m.SALGIALT == s.SALG_IALT) & (m.KOBIALT == s.KOB_IALT) & (m.EXPORTEU + m.EXPORTMV == s.EKSPORT_IALT) & (m.IMPORTEU + m.IMPORT == s.IMPORT_IALT))
            ok(f"MOMS{y}: municipality", m.KOMMUNE2007 == f.JUR_BEL_KOM_KODE.reindex(m.index))
    return out


def tests(B, trade, fire, vat):
    print("tests against published numbers" + ("" if B.people == PEOPLE else f" (the bands are for {PEOPLE:,} people: no verdict)"))
    passed = n = 0
    for r in pd.read_csv(os.path.join(HERE, "tests_trade.csv")).itertuples():
        kind, y = r.id[:2], int(r.year)
        if kind == "T1":
            got = int(((trade[y][0]["1"] > 0) & (trade[y][0]["2"] > 0)).sum())
        elif kind == "T2":
            got = trade[y][1]
        elif kind == "R1":
            got = len(fire[y])
        elif kind == "V1":
            got = len(vat[y][0])
        else:
            d, which = fire[y], r.id.split("-")[-1]
            sec = B.firm[y].GF_GR019_DB07.reindex(d.index)
            d = d[(d.BESK > 0) & (sec.eq(which) if which != "TOTR" else True)]
            got = round(100 * float(((d.OMS + d.ADR) / d.BESK <= float(r.what.split("(")[-1].split()[0])).mean()), 2)
        good = r.lowest <= got <= r.highest
        passed, n = passed + good, n + 1
        print(f"  {r.id:13} {r.what[:95]:95} {got:>10,} | {r.expected:,} [{r.lowest:,} to {r.highest:,}]" + (("  pass" if good else "  MISS") if B.people == PEOPLE else ""))
    if B.people == PEOPLE:
        print(f"  {passed} of {n} pass")


def no_effect(B, trade):
    """Part 3. The numbers are differences in logarithms, times 100."""
    f = pd.concat([d[["CVRNR", "GF_AARSV", "GF_LGAGMV", "GF_OMS", "GF_GR019_DB07"]].reset_index(drop=True).assign(y=y) for y, d in B.firm.items()])
    f = f[(f.GF_AARSV > 0) & (f.GF_LGAGMV > 0) & (f.GF_OMS > 0)]
    f["pay"], f["employees"], f["turnover"] = np.log(f.GF_LGAGMV / f.GF_AARSV), np.log(f.GF_AARSV), np.log(f.GF_OMS / f.GF_AARSV)
    wide = {v: f.pivot(index="CVRNR", columns="y", values=v) for v in ("pay", "employees", "turnover")}
    fte, sec = f.pivot(index="CVRNR", columns="y", values="GF_AARSV"), f.pivot(index="CVRNR", columns="y", values="GF_GR019_DB07")
    band = NormalDist().inv_cdf(1 - 0.01 / 36 / 2)
    print(f"no effect of trade: how firms that start moved against others, in per cent; band {band:.2f} standard errors")
    for what, ie in (("imports or exports", ("1", "2")), ("exports", ("2",))):
        first = {}
        for y in sorted(trade):
            s = trade[y][0]
            for c in s.index[sum(s[i] for i in ie) > 0]:
                first.setdefault(c, y)
        first, add, events = pd.Series(first, dtype=float), defaultdict(lambda: [0.0, 0.0, 0.0]), 0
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
                    if abs(z) > band:
                        bad.append(f"{v} moves around the start of {what}")
            print(f"    {v:10}", "  ".join(line))


def main(folder):
    B = Build(folder)
    print(f"{folder}: {B.people:,} people")
    print("the finished files, counted again")
    trade = files_of_trade(B)
    fire = files_of_accounts(B)
    vat = files_of_vat(B, trade)
    print("  all hold" if not bad else f"  {len(bad)} fail")
    tests(B, trade, fire, vat)
    no_effect(B, trade)
    print("in the files: firms that import, export, do both; rows; imports and exports in millions of kroner")
    for y, (s, rows, more) in trade.items():
        print(f"  {y}: {(s['1'] > 0).sum():4} {(s['2'] > 0).sum():4} {((s['1'] > 0) & (s['2'] > 0)).sum():4} | {rows:7,} | {s['1'].sum() / 1e6:8,.0f} {s['2'].sum() / 1e6:8,.0f}")
    if bad:
        print("FAILED: " + "; ".join(bad[:20]))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
