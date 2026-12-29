"""The second test of the older names: the files check_old_names.do made against Datamark's own CSV files, and the two tables of
tools/make_old_names.py against Statistics Denmark's list. It shares no code with the generator of the programs. Written before they were put here.
Run: python3 sandbox/check_old_names.py <CSV folder of the build> <work folder of check_old_names.do> <education tables as CSV>
Stops at the first failure. Nothing is drawn in these files, so there is no test against a published number: every value is one of Datamark's."""
import csv, json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
src, work, edu = sys.argv[1:4]
MARKS = {"documented": {"on Statistics Denmark's list", "Statistics Denmark's pages"}, "guessed": {"seen in a paper's code", "by content or name"}}
done = []


def raw(n):
    return pd.read_csv(os.path.join(src, n + ".csv"), dtype=str, keep_default_na=False)


def old(n, folder="plain"):
    return pd.read_stata(os.path.join(work, folder, n + ".dta"), convert_categoricals=False)


def has(n, folder="plain"):
    return os.path.exists(os.path.join(work, folder, n + ".dta"))


def num(s):
    return pd.to_numeric(s, errors="coerce")


def day(s):
    return s.dt.strftime("%Y-%m-%d")


def same(a, b, what):
    a, b = pd.Series(np.asarray(a)), pd.Series(np.asarray(b))
    assert len(a) == len(b), (what, len(a), len(b))
    if a.dtype == object or b.dtype == object:
        ok = a.fillna("").astype(str) == b.fillna("").astype(str)
    else:
        ok = np.isclose(a.astype(float), b.astype(float), equal_nan=True, atol=1e-3, rtol=1e-6)
    assert ok.all(), (what, int((~ok).sum()), "rows differ")
    done.append(what)


def yes(ok, what):
    assert ok, what
    done.append(what)


def span(s):
    return {y for p in s.split() for y in range(int(p[:4]), int(p[-4:]) + 1)}


def tables():
    """Every mapping carries a mark, and what is marked documented is on the list or has an official page."""
    files = {r["older_file"]: r for r in csv.DictReader(open(os.path.join(HERE, "tools", "old_files.csv"), encoding="utf-8"))}
    cols = list(csv.DictReader(open(os.path.join(HERE, "tools", "old_columns.csv"), encoding="utf-8")))
    reg = json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]
    listed = {r: {v[0]: v[3][:4] for v in d["variables"] if len(v) == 4 and not v[0].isdigit()} for r, d in reg.items()}
    assert len({(r["older_file"], r["older_column"]) for r in cols}) == len(cols)
    for r in list(files.values()) + cols:
        assert r["basis"] in MARKS[r["mark"]], r
        assert len(r["evidence"]) > 5 and (r["mark"] == "guessed" or r["address"].startswith("https://www.dst.dk/")), r
    for r in cols:
        name, source = r["older_column"], r["source"].split(" ")[0]
        if r["basis"] == "on Statistics Denmark's list":
            assert name in listed[source.split(".")[0]], (name, "is not on the list of", source)
        f, sets = files[r["older_file"]], [span(r[k]) for k in ("years_filled", "years_known_to_be_empty", "years_left_out")]
        every = set(range(int(f["first_year"]), int(f["last_year"]) + 1))
        own = {y for y in every - set().union(*sets) if f["all_columns_of_the_source_too"] == "yes" and any(name in raw(n).columns for g in f["made_from"].split() for n in (f"{g}{y}", f"{g}{y}12") if os.path.exists(os.path.join(src, n + ".csv")))}      # a year in which today's file has the column itself (CVRNR in FIRE2008)
        assert own | set().union(*sets) == every and sum(map(len, sets)) == len(set().union(*sets)), (r, "the years do not add up")
        if source == "nothing:":
            assert not sets[0] and r["mark"] == "documented", r
            for g in set(f["made_from"].split()) & set(listed):        # a column DST's list still has for 2008 or later is not one that ended
                assert not listed[g].get(name) or listed[g][name] < "2010", (g, name, listed[g][name])
    done.append("tables: marks, addresses, names on the list, years")
    return files, cols


def coverage(files, cols):
    """The Stata files hold exactly today's columns and the columns of the table, in the years the table gives."""
    for f, r in files.items():
        last = int(r["last_year"]) if f != "bfl" else 2011
        for y in {int(r["first_year"]) if f != "bfl" else 2010, last}:
            n = f"{f}{y}" if has(f"{f}{y}") else r["view_or_stack"]
            got = {c.lower() for c in pd.read_stata(os.path.join(work, "plain", n + ".dta"), iterator=True, convert_categoricals=False).variable_labels()}
            want = {c["older_column"].lower() for c in cols if c["older_file"] == f and y in span(c["years_filled"])}
            empty = {c["older_column"].lower() for c in cols if c["older_file"] == f and y in span(c["years_known_to_be_empty"])}
            assert want <= got, (f, y, want - got)
            if r["all_columns_of_the_source_too"] == "no":
                assert got <= want | empty, (f, y, got - want - empty)
            elif n != r["view_or_stack"]:
                assert not got & (empty - want), (f, y, "a yearly file shows an ended column", got & empty)
    done.append("the columns of every file are those of the table")


def values():
    a = pd.read_csv(os.path.join(edu, "audd_klassifikation.csv"), dtype=str)
    months = dict(zip(num(a.AUDD), num(a.PRIA_2015)))
    code8 = dict(zip(num(a.AUDD), num(a.AFSP1E).where(num(a.MARK) != 1)))      # seven codes set by hand: no official 8-digit code, so empty
    fam, per, ida = old("familie"), old("personer"), old("idapall")
    for y in (2008, 2011, 2013):
        b, i = raw(f"BEF{y}12").set_index("PNR"), raw(f"IND{y}12")
        for n in ("indh", "indk"):
            d = old(f"{n}{y}")
            same(d.pnr, i.PNR, f"{n}{y} rows")
            for c in i.columns[1:]:
                text = c == "BESKST02"
                same(d[c.lower()] if text else num(d[c.lower()]), i[c] if text else num(i[c]), f"{n}{y}.{c}")
            same(num(d.koejd_ny05), num(i.EJENDOMSVURDERING), f"{n}{y}.KOEJD_NY05")
            same(day(d.fodtdato), b.FOED_DAG.reindex(i.PNR), f"{n}{y}.FODTDATO")
            if y >= 2010:
                same(d.disco08_alle_indk, raw(f"AKM{y}12").set_index("PNR").DISCO08_ALLE_INDK_13.reindex(i.PNR).fillna(""), f"{n}{y}.DISCO08_ALLE_INDK")
            else:
                yes(not {"disco08_alle_indk", "discoalle_indk"} & set(d), f"{n}{y}: no occupation, and it is not shown empty")
        # families: counted again from the persons. The year of FAM is that of 1 January
        g = raw(f"BEF{y-1}12")
        g["ALDER"], g["FAMILIE_ID"] = num(g.ALDER), num(g.FAMILIE_ID)
        f = old(f"fam{y}").set_index("familie_id")
        assert f.index.is_unique and set(f.index) == set(g.FAMILIE_ID)
        kid = g[g.PLADS == "3"]
        count = pd.crosstab(kid.FAMILIE_ID, kid.ALDER).reindex(index=f.index, columns=range(25)).fillna(0)
        same(f[[f"antb{k:02d}" for k in range(25)]].values.ravel(), count.values.ravel(), f"fam{y}.ANTB")
        same(f.antboernf, count.sum(axis=1), f"fam{y}.ANTBOERNF is the sum")
        same(num(f.aldaeldst), kid.groupby("FAMILIE_ID").ALDER.max().reindex(f.index), f"fam{y}.oldest")
        head = g[g.PLADS == "1"].set_index("FAMILIE_ID")
        same(f.hovedperson, head.PNR.reindex(f.index), f"fam{y}.HOVEDPERSON")
        same(f.papnr, head.E_FAELLE_ID.reindex(f.index), f"fam{y}.PAPNR is the partner of the head")
        same(f.kom, num(head.KOM.reindex(f.index)), f"fam{y}.KOM is that of the head, a number as in Datamark's BEF")
        g = b.reset_index()
        g["ALDER"], g["FAMILIE_ID"] = num(g.ALDER), num(g.FAMILIE_ID)
        kid = g[g.PLADS == "3"]
        v = fam[fam.aar == str(y)].set_index("familie_id")
        adults = g[g.PLADS != "3"].groupby("FAMILIE_ID").size()
        k17 = kid[kid.ALDER < 18].groupby("FAMILIE_ID").size().reindex(v.index).fillna(0)
        same(v.c_antboernf, k17, f"familie{y}.C_ANTBOERNF")
        same(v.c_antpersf, k17 + adults.reindex(v.index), f"familie{y}.C_ANTPERSF")
        p = per[per.aar == str(y)]
        same(p.pnr, b.index, f"personer{y} rows")
        for o, c in dict(aegte_nr="AEGTE_ID", mor_nr="MOR_ID", far_nr="FAR_ID", faelle_nr="E_FAELLE_ID", civst="CIVST").items():
            same(p[o], b[c], f"personer{y}.{o}")
        yes(p.c_status.isna().all() and p.c_type.isna().all(), f"personer{y}: the C-family columns are empty")
        # the main job
        n, q = raw(f"IDAN{y}"), raw(f"IDAP{y}").set_index("PNR")
        x = ida[ida.aar == str(y)].set_index("pnr")
        assert x.index.is_unique
        same(x.index, q.index, f"idapall{y} rows")
        m = n[n.TYPE_2008.isin(list("HASM"))]
        assert set(x.index[x.type != ""]) == set(m.PNR)
        own, status = x.type.isin(["A", "S", "M"]), q.PSOC_STATUS_KODE.reindex(x.index)
        j = m.merge(x.reset_index()[["pnr", "type", "lbnr"]], left_on=["PNR", "TYPE_2008", "LBNR"], right_on=["pnr", "type", "lbnr"])
        assert j.PNR.is_unique and len(j) == m.PNR.nunique()
        j = j.set_index("PNR")
        same(num(x.joblon.reindex(j.index)), num(j.SMALT_LOEN_BELOEB), f"idapall{y}.JOBLON")
        same(num(x.timelon.reindex(j.index)), num(j.SMAL_TIMELOEN), f"idapall{y}.TIMELON")
        two = m.groupby("PNR").TYPE_2008.nunique()
        two = two[two > 1].index
        yes((own.reindex(two) == status.reindex(two).isin(["110", "112", "120"])).all(), f"idapall{y}: of two main jobs the one of the status")
        same(num(x.akom.reindex(j.index)), num(raw(f"IDAS{y}").set_index("LBNR").KOM.reindex(j.LBNR)), f"idapall{y}.AKOM")
        some = q.PSOC_STATUS_KODE != ""
        t = pd.crosstab(q.PSOC_STATUS_KODE[some].values, x.pstill[some.values].values)
        yes((t > 0).sum(axis=1).eq(1).all() and (x.pstill.notna().values == some.values).all(), f"idapall{y}.PSTILL one code each")
        # education
        u, d = raw(f"UDDA{y}09"), old(f"uddany{y}")
        same(d.pnr, u.PNR, f"uddany{y} rows")
        h = num(u.HFAUDD)
        e = h.map(months)
        e = e - 12 * ((e > 0) & (y <= 2011))
        same(num(d.hfpria), e, f"uddany{y}.HFPRIA")
        same(num(d.hffsp), h.map(code8), f"uddany{y}.HFFSP")
        yes(e.notna().eq(h.notna()).all(), f"uddany{y}: every education has its months")
        # hospital
        l, d = raw(f"LPR_ADM{y}"), old(f"lpr_pop{y}")
        same(num(d.recnum), num(l.RECNUM), f"lpr_pop{y} rows")
        same(day(d.inddto), l.D_INDDTO, f"lpr_pop{y}.INDDTO")
        same(d.pattype, l.C_PATTYPE, f"lpr_pop{y}.PATTYPE")
        x, z = old(f"lpradmdiag{y}"), raw(f"LPR_DIAG{y}").merge(l, on="RECNUM", how="left")
        same(x.pnr, z.PNR, f"lpradmdiag{y}.PNR")
        same(x.c_diag, z.C_DIAG, f"lpradmdiag{y}.C_DIAG")
    for y in (2016, 2017):
        f, g = old(f"fam{y}").set_index("familie_id"), raw(f"BEF{y-1}12")
        kid = g[g.PLADS == "3"]
        same(num(f.aldaldbf), num(kid.ALDER).groupby(num(kid.FAMILIE_ID)).max().reindex(f.index), f"fam{y}.ALDALDBF")
        yes("aldaeldst" not in f, f"fam{y} has no ALDAELDST")
    d, o = old("dode2011"), raw("DOD2025")
    o = o[o.DODDATO <= "2011-12-31"]
    same(d.pnr, o.PNR, "dode rows")
    same(day(d.dodsdato), o.DODDATO, "dode.DODSDATO")
    t, d = raw("FTBARN2025"), old("ftdb_mother")
    w = t[t.MOR1 != ""]
    for o, c in dict(pnrb="PNR", pnrm="MOR1", pnrf="FAR1").items():
        same(d[o], w[c], f"ftdb_mother.{o}")
    v = old("indhv")
    yes("discoalle_indk" not in v and v[v.indhsourceyear < 2010].disco08_alle_indk.eq("").all() and v[v.indhsourceyear == 2010].disco08_alle_indk.ne("").any(),
        "indhv: DISCO08 empty before 2010, DISCOALLE_INDK out")
    for y in (2008, 2013, 2018):
        l = raw(f"LPR_DIAG{y}")
        same(old(f"lprdiagupd{y}").c_diag, l.C_DIAG, f"lprdiagupd{y}.C_DIAG")
        same(old(f"lpr_diag{y}").diag, l.C_DIAG, f"lpr_diag{y}.DIAG")
        same(old(f"lpr_indlaeggelser_{y}").pattype, raw(f"LPR_ADM{y}").C_PATTYPE, f"lpr_indlaeggelser_{y}.PATTYPE")
    for y in (2008, 2009):
        u, d = raw(f"UDDA{y}09"), old(f"udda{y}")
        same(num(d.hfudd), num(u.HFAUDD), f"udda{y}.HFUDD")
        same(num(d.igudd), num(u.UDD), f"udda{y}.IGUDD")
    yes("hfudd" not in old("udda2010"), "udda2010 has no HFUDD")
    for y in (2008, 2015):
        w, d = raw(f"FIRM{y}"), old(f"firm{y}")
        same(num(d.oms_firm), num(w.GF_OMS), f"firm{y}.OMS_FIRM")
        same(num(d.cvr_ansat_nov_antal), num(w.GF_ANSATTE), f"firm{y}.CVR_ANSAT_NOV_ANTAL")
    for y in (2008, 2009, 2021):                 # the key of the accounts has one name again
        w, d = raw(f"FIRE{y}"), old(f"fire{y}")
        same(d.cvrnr.astype(str), w["CVRNR" if y == 2008 else "HOVED_CVR_NR"].astype(str), f"fire{y}.CVRNR")
    for y in (2008, 2016, 2024):                 # goods sold: the year as text, and the names of older deliveries
        w, d = raw(f"VARS{y}"), old(f"vars{y}")
        for a, b in (("vare_nr", w.VARENR), ("rapport_id", w.FAG_NR), ("jurnr", w.CVRNR), ("aar", w.PERIODE.str[:4])):
            same(d[a].astype(str), b.astype(str), f"vars{y}.{a.upper()}")
    for y in (2008, 2009, 2014, 2016, 2019, 2024):     # the survey of research: what was not asked is no amount
        w, d = raw("FUI2008" if y == 2008 else f"FUI_FORSK{y}"), old(f"fui{y}")
        lots = [c for c in w if c.startswith("K_") and c != "K_TOTAL"]
        same(num(d.k_total), sum(num(w[c]).where(num(w[c]) != -9999, 0) for c in lots), f"fui{y}.K_TOTAL")
        same(num(d.u_total), num(w.U_LON) + num(w.U_OEVDRIFT) + num(w.U_ANLAEG) + num(w.U_APP), f"fui{y}.U_TOTAL")
        same(d.cvrnr.astype(str), w.CVRNR, f"fui{y}.CVRNR")
    for y in (2008, 2019, 2020, 2025):           # people's bank accounts: one name for the year, the account and the kind of owner in all years
        for n, g, owner in (("urte", "RAW_URTE_PERS", "EJERSTATUS_KOD"), ("urtepers", "RAW_URTE_PERS", "EJERSTATUS_KOD"), ("irte", "RAW_IRTE_PERS", "EJERSTATU_KOD"), ("irtepers", "RAW_IRTE_PERS", "EJERSTATU_KOD")):
            w, d = raw(f"{g}{y}12"), old(f"{n}{y}")
            same(d.kto_final.astype(str), w.KTO_NR, f"{n}{y}.KTO_FINAL")
            same(d.ejerstatu_kod.astype(str), w[owner], f"{n}{y}.EJERSTATU_KOD")
            same(d.registmp.dt.strftime("%Y-%m-%dT%H:%M:%S"), w.REGISTMP, f"{n}{y}.REGISTMP")
            yes((d.year == y).all() and (d.indk_aar == y).all(), f"{n}{y}: the year")
    d = old("fui")
    yes(sorted(d.fuisourceyear.unique()) == list(range(2008, 2025)) and d.k_u_forskinst.isna().all(), "fui: all years of the survey in one file, K_U_FORSKINST empty")


def workplaces():
    """The municipality of a job of IDAN under its older name is that of the workplace, and not the home."""
    for y in (2008, 2013, 2023):
        n, d = raw(f"IDAN{y}"), old(f"idan{y}")
        same(num(d.job_kom_kode), n.LBNR.map(num(raw(f"IDAS{y}").drop_duplicates("LBNR").set_index("LBNR").KOM)), f"idan{y}.JOB_KOM_KODE")
        yes((num(d.job_kom_kode) != num(n.KOM)).mean() > 0.2, f"idan{y}: many work in another municipality than they live in")
    yes("job_kom_kode" not in old("idan2024"), "idan2024: no JOB_KOM_KODE, because IDAS ends in 2023")


def ended():
    """Columns the real file lost in 2007: never in a yearly file, there and empty in a stack."""
    yes(not {"pstill", "lonind", "arledgr"} & set(old("idap2010")), "idap2010 has no column that ended in 2007")
    for n, cs in (("idapv", ["pstill", "lonind", "arledgr", "slon"]), ("rasv", ["socstil_kode", "novprio"])):
        d = old(n)[cs]
        yes((d.isna() | d.eq("")).all().all(), f"{n}: ended columns are there and empty")
    for n in ("lpradmv", "lprdiagupdv", "lprpopv"):
        yes(has(n), n)
    yes("lpradmsourceyear" in old("lpradmv"), "lpradmv: the year column of the views")


def options():
    for y in (2009, 2014):
        a, b = old(f"uddany{y}"), old(f"uddany{y}", "year")
        yes(set(b) == {c if c == "pnr" else f"{c}{y}" for c in a}, f"uddany{y}: the year is inside the names")
        same(num(b[f"hfpria{y}"]), num(a.hfpria), f"uddany{y}: the same months")
    d = old("mfr2010", "options")
    yes("markoer_hjemmefoedsel_beregnet" in d and "vaegt_barn2010" in d, "mfr2010: a name that would be longer than 32 letters stays")
    d = old("uddav", "options")
    yes(sorted(d.uddasourceyear.unique()) == [2014, 2015] and not {"hfpria", "almpria", "ekpria", "hffsp", "igfsp"} & set(d), "udda 2014 and 2015 without the education tables: their columns are not in the stack")
    yes(set(old("formue2008", "year")) == {"pnr", "bankakt2008", "kursakt2008"}, "formue2008: the year is inside the names")
    p = old("personer", "year")
    for y in (2009, 2010):
        b = raw(f"BEF{y-1}12")
        same(p[p.aar == str(y)].pnr, b.PNR, f"personer of 1 January {y} is BEF of {y-1}")
    for n, r in (("idapupd01v", "IDAP"), ("rasupd01v", "RAS"), ("uddaupd01v", "UDDA")):
        d = old(n, "options")
        yes(sorted(d[n[:-1] + "sourceyear"].unique()) == list(range(2008, 2013)), f"{n}: the year column")
        yes(len(d) == sum(len(raw(f"{r}{y}{dict(RAS='11', UDDA='09').get(r, '')}")) for y in range(2008, 2013)), f"{n}: rows")
    yes("pstill" in old("idapupd01v", "options"), "idapupd01v: the ended columns are in it")
    a, b = old("udda2012"), old("udda2012", "options")
    for c in ("hfpria", "almpria", "ekpria"):
        same(b[c], a[c].map(lambda x: "" if x != x else str(int(x))), f"udda2012.{c} as text")
    for n, f in (("bef2010", "BEF201012"), ("kraf2010", "KRAF201012")):
        d, r = old(n, "options"), raw(f)
        same(d.pnr, r.PNR, f"{n}: PNR is not emptied though asked for")
        yes(all(d[c].eq("").all() for c in ("cprtype", "cprtjek", "version")), f"{n}: the columns asked for are empty")
    yes({c.lower() for c in raw("KRAF201012")} | {"cprtype", "cprtjek", "version"} == set(old("kraf2010", "options")), "kraf2010: today's file and nothing else")


t = tables()
coverage(*t)
values()
workplaces()
ended()
options()
print("all", len(done), "checks passed")
