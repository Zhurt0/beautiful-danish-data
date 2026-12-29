"""Write the sandbox as Stata files, the way most replication code expects to find the registers.

Reads sandbox/out/*.csv (made by generate.py) and writes one .dta per file: lower-case variable names, file names made of
the register and the year (bef2008.dta), text, numbers and dates stored as in generate.py, and Statistics Denmark's labels
as variable labels. Each file is read back and compared with the CSV before it is zipped.
It stops before it touches anything when the CSV folder is not one finished build: no sandbox.json (generate.py writes it
last), another number of register files or of people than it says, or two CSVs that would become the same .dta.
The last thing written into the folder of .dta files is stata_of.json: the version, seed and size of the build and the
SHA-256 of every CSV that was read. package.py packs a Stata folder only with the CSVs it was made of.

Run: python3 sandbox/export_stata.py                      (needs pandas) the full version, sandbox/out
     DATAMARK_N=10000 python3 sandbox/export_stata.py     the quick version, sandbox/out-10k, as generate.py leaves it in the repository

The files are independent, so they are written by several processes at once (half the cores; --workers changes it, and
--workers 1 needs the least memory). The result does not depend on the number of processes.

A build outside the repository: --src (folder of CSVs), --out (folder for the .dta files), --zip (the zip) and --meta (the
sandbox.json of that build: types, labels, version, what is planted), or DATAMARK_STATA_SRC, _OUT, _ZIP, _META and _WORKERS in the
environment. The number of files and the size of the zip are noted in sandbox.json only for the repository's own folders
or when --meta is given."""
import argparse, datetime as _dt, hashlib, json, os, re, shutil, sys, zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from multiprocessing import get_context

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STAMP = datetime(2026, 1, 1)
S, TYPES, LABEL = {}, {}, {}   # filled by load(), in the main process and in each worker


def load(meta):
    S.update(json.load(open(meta)))
    TYPES.update(S["types"])
    LABEL.update({(reg, v[0]): v[1] for reg, d in S["schema"].items() for v in d["vars"]})


def stata_name(name):
    """BEF200812 -> bef2008, IDAN2008 -> idan2008: register and year, as most code builds the file name."""
    m = re.fullmatch(r"([A-Z_]+)(\d{4})(\d{2})?", name)
    return m.group(1).lower() + m.group(2)


def as_dates(path, names, which):
    """Set the display format of the variables `which` to %td in a Stata file of version 118 (formats are 57 bytes each)."""
    raw = bytearray(open(path, "rb").read())
    at = raw.index(b"<formats>") + len(b"<formats>")
    for i, n in enumerate(names):
        if n in which:
            raw[at + 57 * i: at + 57 * (i + 1)] = b"%td".ljust(57, b"\0")
    open(path, "wb").write(raw)


def kind(reg, c):
    """How a variable is stored: by its name, unless this register has it another way (SKALA is a text in UDGK)."""
    return S.get("types_in", {}).get(f"{reg}.{c}") or TYPES[c]


def frame(path, reg):
    """The CSV as a data frame, and the names of its date variables that are written as numbers of days."""
    early = set()
    number = S.get("number_in", {}).get(os.path.basename(path)[:-4], [])     # text in the other years and a number in this file
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    for c in df.columns:
        k = "number" if c in number else kind(reg, c)
        if k == "text":
            df[c] = df[c].astype(str)
        elif k == "date" and not df[c].str[:4].where(df[c] != "", "2000").between("1700", "2200").all():
            # a date before 1678 or after 2261 does not fit pandas' dates (ANM_SLUTDATO has 1599-12-31, BOP_VTIL 9999-12-31): days since 1 January 1960,
            # as Stata counts them, and export() gives the variable its %td format in the file afterwards
            df[c] = df[c].map(lambda v: (_dt.date.fromisoformat(v) - _dt.date(1960, 1, 1)).days if v else None).astype("float64")
            early.add(c.lower())
        elif k == "datetime":
            df[c] = pd.to_datetime(df[c].where(df[c] != "", None), format="%Y-%m-%dT%H:%M:%S")
        elif k == "date":
            df[c] = pd.to_datetime(df[c].where(df[c] != "", None), format="%Y-%m-%d")
        else:
            x = pd.to_numeric(df[c].where(df[c] != "", None))
            if x.isna().any() or (x % 1 != 0).any():
                df[c] = x.astype("float64")
            else:
                df[c] = pd.to_numeric(x.astype("int64"), downcast="integer")
    return df, early


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while block := fh.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def export(job):
    """One register file: CSV in, .dta out, read back and compared. Runs in a worker; returns the names of the two files and the SHA-256 of the CSV."""
    src, out, f = job
    name = f[:-4]
    reg = re.match(r"[A-Z_]+", name).group(0)
    df, early = frame(os.path.join(src, f), reg)
    n_rows, cols = len(df), list(df.columns)
    dates = {c.lower(): "td" for c in cols if kind(reg, c) == "date" and c.lower() not in early} | {c.lower(): "tc" for c in cols if kind(reg, c) == "datetime"}
    labels = {c.lower(): LABEL[(reg, c)][:80] for c in cols}
    df.columns = [c.lower() for c in cols]
    target = os.path.join(out, stata_name(name) + ".dta")
    df.to_stata(target, write_index=False, version=118, convert_dates=dates, variable_labels=labels, data_label=S["label"], time_stamp=STAMP)   # fixed stamp: the same input gives the same files
    if early:
        as_dates(target, [c.lower() for c in cols], early)
    back = pd.read_stata(target, convert_dates=not early)   # read it back: same shape, same names, same first and last person
    assert len(back) == n_rows and list(back.columns) == [c.lower() for c in cols], f
    first = back.iloc[0, 0], back.iloc[-1, 0]
    assert (str(first[0]), str(first[1])) == (str(df.iloc[0, 0]), str(df.iloc[-1, 0])), f
    return os.path.basename(target), f, sha256(os.path.join(src, f))


def options():
    env = os.environ.get
    p = argparse.ArgumentParser(description="Write the sandbox's CSVs as Stata files and zip them.")
    p.add_argument("--src", default=env("DATAMARK_STATA_SRC"), help="folder of CSVs (sandbox/out)")
    p.add_argument("--out", default=env("DATAMARK_STATA_OUT"), help="folder for the .dta files (sandbox/out_stata); .dta files already there are removed")
    p.add_argument("--zip", default=env("DATAMARK_STATA_ZIP"), help="the zip (files/sandbox/dst-sandbox-v<version>-stata.zip)")
    p.add_argument("--meta", default=env("DATAMARK_STATA_META"), help="the build's sandbox.json (data/sandbox.json)")
    p.add_argument("--workers", type=int, default=int(env("DATAMARK_STATA_WORKERS") or max(1, (os.cpu_count() or 2) // 2)), help="processes at once (half the cores)")
    o = p.parse_args()
    if o.workers < 1:
        p.error("--workers must be 1 or more")
    if (o.src or o.out) and not (o.src and o.out and o.zip):
        p.error("give --src, --out and --zip together, so that a build elsewhere does not overwrite the repository's files")
    return o


def main():
    o = options()
    note = bool(o.meta) or not (o.src or o.out or o.zip)   # a build elsewhere leaves the repository's sandbox.json alone
    side = "-10k" if os.environ.get("DATAMARK_N") == "10000" and os.path.exists(os.path.join(ROOT, ".git")) else ""   # as in generate.py
    meta = o.meta or os.path.join(ROOT, "data", f"sandbox{side}.json")
    src = o.src or os.path.join(HERE, "out" + side)
    out = o.out or os.path.join(HERE, "out_stata" + side)
    if not os.path.exists(meta):
        sys.exit(f"export_stata.py: {meta} is not there, so no build is finished (generate.py writes it last); build again, or give --meta")
    load(meta)
    zpath = o.zip or os.path.join(ROOT, "files", "sandbox", f"dst-sandbox-v{S['version']}{side}-stata.zip")
    files = [f for f in sorted(os.listdir(src)) if re.fullmatch(r"[A-Z_]+\d{4}(\d{2})?\.csv", f)]
    # is the folder the build that sandbox.json describes, and a whole one? Asked before anything is removed.
    if len(files) != S["n_files"]:
        sys.exit(f"export_stata.py: {src} has {len(files)} register files and {meta} describes a build with {S['n_files']}: not the same build, or not a finished one (give --meta for a build elsewhere)")
    twice = sorted(t for t, n in Counter(stata_name(f[:-4]) for f in files).items() if n > 1)
    if twice:
        sys.exit(f"export_stata.py: more than one CSV would become {', '.join(t + '.dta' for t in twice)}; a file of another build lies in {src}")
    first = f"BEF{S['years'][0] - 1}12.csv"
    with open(os.path.join(src, first), "rb") as fh:
        people = sum(block.count(b"\n") for block in iter(lambda: fh.read(1 << 20), b"")) - 1
    if people != S["start"]:
        sys.exit(f"export_stata.py: {first} has {people} people and {meta} describes a build of {S['start']}: give --meta, the sandbox.json of this build")
    os.makedirs(out, exist_ok=True)
    mark = os.path.join(out, "stata_of.json")           # removed first and written last: without it the folder is not a finished export
    if os.path.exists(mark):
        os.remove(mark)
    for f in os.listdir(out):
        if f.endswith(".dta") and not f.startswith("."):    # on an exFAT drive macOS keeps a ._ file beside each file and removes it with the file
            os.remove(os.path.join(out, f))
    # map() returns the names in the order of the sorted list, whichever process finishes first: the zip's order is fixed
    with ProcessPoolExecutor(o.workers, mp_context=get_context("spawn"), initializer=load, initargs=(meta,)) as pool:
        made = list(pool.map(export, [(src, out, f) for f in files]))
    done, read = [m[0] for m in made], {m[1]: m[2] for m in made}
    read["kom.csv"] = sha256(os.path.join(src, "kom.csv"))
    # the list of municipalities, with region and Statistics Denmark's group (1 capital ... 5 rural), to merge on kom
    kom = pd.read_csv(os.path.join(src, "kom.csv"), dtype=str, keep_default_na=False)
    kom.columns = [c.lower() for c in kom.columns]
    for c in ("kom", "reg", "komgrp"):
        kom[c] = pd.to_numeric(kom[c].where(kom[c] != "", None))
    kom.to_stata(os.path.join(out, "kom.dta"), write_index=False, version=118, data_label=S["label"], time_stamp=STAMP,
                 variable_labels={"kom": "Kommunekode", "name": "Municipality", "reg": "Region", "komgrp": "Kommunegruppe (1 capital ... 5 rural)", "group": "Group of municipalities"})
    assert len(pd.read_stata(os.path.join(out, "kom.dta"))) == len(kom)
    done.append("kom.dta")
    # the level of each education code (merge on hfaudd), and the list of all variables with what the sandbox puts in them
    for name, numbers, labels in (("hfaudd_levels", ("hfaudd",), {"hfaudd": "Code of the education", "title": "Name of the education", "level": "Level", "level_name": "Name of the level"}),
                                  ("variables", ("last_year",), {"register": "Register", "variable": "Variable (lower case in the Stata files)", "stored_as": "Text, number, date, or date and time", "label_dst": "Statistics Denmark's label",
                                                                 "in_the_sandbox": "What the sandbox puts there", "last_year": "Last year in the files, if it ends early"}),
                                  ("diag99_icd10", (), {"first_code": "First code of the range", "last_code": "Last code of the range", "diag99": "Group (diag99 in syin, pdomd in syhb)", "name_dst": "Statistics Denmark's name of the group"})):
        if not os.path.exists(os.path.join(src, name + ".csv")) and name == "diag99_icd10":     # a build without the patient register
            continue
        d = pd.read_csv(os.path.join(src, name + ".csv"), dtype=str, keep_default_na=False)
        read[name + ".csv"] = sha256(os.path.join(src, name + ".csv"))
        d.columns = [c.lower() for c in d.columns]
        for c in set(numbers) & set(d.columns):
            d[c] = pd.to_numeric(d[c].where(d[c] != "", None))
        d.to_stata(os.path.join(out, name + ".dta"), write_index=False, version=118, data_label=S["label"], time_stamp=STAMP, variable_labels=labels)
        back = pd.read_stata(os.path.join(out, name + ".dta"))
        assert back.shape == d.shape and all((back[c].fillna(-1) == d[c].fillna(-1)).all() for c in d.columns), name
        done.append(name + ".dta")
    readme = f"""{S['name']} {S['version']}, {S['start']:,} people, Stata files. Made-up data: nobody in these files exists.
{S['plant_note']}

One file per register and year, named the way most replication code builds the name: bef2008.dta, ind2008.dta,
udda2008.dta, idan2008.dta, idas2008.dta, idap2008.dta, akm2008.dta, lmdb2008.dta, dod{S['years'][1]}.dta, and from
version 0.7 ras2008.dta, bfl2008.dta, firm2008.dta, krsi2008.dta, kraf2008.dta, krko2008.dta, real2012.dta and
t_tumor{S['years'][1]}.dta (the cancer register, one file for all years).
From version 0.9 kran2008.dta (reported offences; no end date is 31dec1599, as in the real register).
From version 0.10 udfk2026.dta (school grades, one file for all school years; the real file is udfk202607).
From version 0.11 pensform2014.dta to pensform2025.dta (pension wealth, one row per scheme; the real register starts in 2014).
From version 1.1 dodsaasg2022.dta (causes of death, one file for all years; it ends with the deaths of 2022, like the real one),
ftbarn2025.dta (children and their parents) and iepe2025.dta (origin), one file each, copied from bef.
From version 1.2 the patient register, 2008 to 2018: lpr_adm2008.dta (contacts), lpr_diag2008.dta (diagnoses) and
lpr_bes2008.dta (visits), joined on recnum, and syin2008.dta (admissions) and syhb2008.dta (inpatients) computed from them.
A stay in hospital here changes nobody's pay, work or medicine. diag99_icd10.dta has the 101 groups of diagnoses.
Also from version 1.2 the health insurance register, sssy2008.dta to sssy2025.dta: services of general practitioners, specialists,
dentists, physiotherapists, psychologists and others. Who uses care does not depend on income, work or education here.
From version 1.2 the homes: adresse_id in bef, befbop2025.dta (who lived at which address from when to when) and befadr2026.dta (the
addresses), one file each; flyt2008.dta to flyt2025.dta (moves); bol2008.dta (the housing census, which ends in 2008). To bring bol to
people: bef (adresse_id) to befadr (kom, bopikom) to bol. An address or a stay that still lasts ends on 31dec9999.
From version 1.2 faik2008.dta to faik2025.dta (income of families; merge on familie_id; famhoejstudda is text, and a number in
faik2015), ftdb2012.dta (the closed fertility database, one file), dagi2008.dta to dagi2014.dta (children in day care on 1 October)
and bua2015.dta (children placed in care, one file of spells). The last two follow the child's age and not the parents.
From version 1.2 ejer2008.dta to ejer2023.dta (who owns which home on 1 October), ejvk2008.dta to ejvk2023.dta (public valuation of these
homes), ejsa2024.dta (sales since 2009, one file), formejer2008.dta to formejer2025.dta (real estate in people's wealth; adds up to koejd in
ind) and formand2008.dta to formand2025.dta (shares in co-operative homes). ejer and koejd disagree about who owns: do not join them.
And udg2026.dta (averages of upper secondary school), udgk2026.dta (its single subjects; skala is a text there and a number in udg)
and veuv2025.dta (courses for adults), one file each for all years. A course here changes nobody's pay or work, and does not follow schooling.
And psyk_adm2019.dta (contacts with psychiatric wards that ended from 2008 to 2018), psyk_diag2019.dta (their diagnoses) and
psyk_pers2019.dta (days of visits), one file each, joined on recnum; mfr2008.dta to mfr2018.dta (births, one file a year) and
mfr_nyfoedte2025.dta (births from 2019). A contact changes nobody's pay, work or medicine; weight at birth follows nothing about the parents.
And lon2008.dta to lon2010.dta and lonn2009.dta to lonn2024.dta (the pay statistics: one row per job, the same jobs in both in 2009 and 2010),
fida2008.dta to fida2024.dta (the key from person to firm, with dates) and dream2025.dta (industry, municipality and degree of work of every
month, one row per person; the weekly benefits y_... are not there). Wages and hours are those of idan.
Also from version 1.2 what the firms of firm do: uhdi2008.dta and uhdi2009.dta, and by month uh_varer2010.dta to uh_varer2024.dta
(foreign trade in goods), fire2008.dta to fire2021.dta (accounts), fiks2008.dta to fiks2022.dta and moms2008.dta, moms2009.dta
(purchases and sales in the VAT returns). Trade changes nobody's pay. The key of fire is cvrnr in 2008 and hoved_cvr_nr from 2009.
Which of them are owned abroad is in fati2008.dta to fati2020.dta and ifats2009.dta to ifats2021.dta (key hoved_cvr_nr), what they own abroad
in ofats2009.dta to ofats2024.dta. Also from version 1.2, about people: inpi2008.dta to inpi2025.dta (contributions to pensions; a contribution through an
employer is a share of the wage), dmrb2008.dta to dmrb2025.dta (their cars, joined on ejer_pnr) and formbil2008.dta to formbil2018.dta (what a family's
cars are worth, joined on familie_id).
And krof2008.dta to krof2025.dta (victims of the crimes in kran, joined on journr) and krin2008.dta to krin2025.dta (arrests, custody and prison
terms). People here go on working and earning while they are in prison: do not study work, pay or health around it. A day of release that the
real file would not know is 31dec1599.
Also from version 1.2 vars2008.dta to vars2024.dta and vark2008.dta to vark2024.dta (what manufacturers sell by quarter and good, and buy by year and good,
in thousands of kroner; uh_varer is in kroner), fui2008.dta and fui_forsk2009.dta to fui_forsk2024.dta (the survey of research: use the weight cw, and take -9999,
not asked, out before you add up) and indslut2011.dta to indslut2025.dta (the tax deduction for work in the home; hardly any pensioners among its users).
And raw_urte_pers2008.dta to raw_urte_pers2025.dta (loans) and raw_irte_pers2008.dta to raw_irte_pers2025.dta (deposits): people's bank accounts, one row per
person, account and entry. They only split the debt, deposits and interest of ind. Do not study interest rates, arrears or changes of bank with them. Add up the
rows of an account first: a correction is an entry with minus and a new one. That a joint account (code 4) has half its balance on each row is a guess.
kom.dta lists the municipalities with their region and Statistics Denmark's group of municipalities (komgrp: 1 capital,
2 metropolitan, 3 provincial, 4 commuter, 5 rural); merge it on kom to split anything into urban and rural.
Variable names are in lower case. Text, numbers and dates are stored the way published replication code treats them;
dates are Stata daily dates (%td), and registmp of the bank accounts is a date and time (%tc). Variable labels are Statistics Denmark's. The CSV download has the same content,
with the official dataset names (BEF200812) and upper-case variable names. variables.dta lists every variable,
hfaudd_levels.dta the level of each education code (merge it on hfaudd).
"""
    with zipfile.ZipFile(zpath + ".part", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr(zipfile.ZipInfo(f"dst-sandbox-v{S['version']}-stata/README.txt", date_time=(2026, 1, 1, 0, 0, 0)), readme, zipfile.ZIP_DEFLATED, 9)
        for name in done:
            path = os.path.join(out, name)
            info = zipfile.ZipInfo(f"dst-sandbox-v{S['version']}-stata/{name}", date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type, info._compresslevel, info.file_size = zipfile.ZIP_DEFLATED, 9, os.path.getsize(path)
            with open(path, "rb") as r, z.open(info, "w") as w:    # from disk, a megabyte at a time
                shutil.copyfileobj(r, w, 1 << 20)
    os.replace(zpath + ".part", zpath)
    S["stata"] = {"files": len(files), "zip_mb": round(os.path.getsize(zpath) / 1e6, 1)}   # register files, without the three lists
    if note:
        with open(meta + ".part", "w", encoding="utf-8") as w:
            json.dump(S, w, ensure_ascii=False, indent=1)
        os.replace(meta + ".part", meta)
    with open(mark, "w", encoding="utf-8", newline="\n") as w:
        json.dump({"version": S["version"], "seed": S["seed"], "start": S["start"], "csv": read}, w, indent=1)
        w.write("\n")
    print("Stata files:", len(done), "| zip", S["stata"]["zip_mb"], "MB |", done[0], "...", done[-1])


if __name__ == "__main__":
    main()
