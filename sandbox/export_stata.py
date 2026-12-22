"""Write the sandbox as Stata files, the way most replication code expects to find the registers.

Reads sandbox/out/*.csv (made by generate.py) and writes one .dta per file: lower-case variable names, file names made of
the register and the year (bef2008.dta), text, numbers and dates stored as in generate.py, and Statistics Denmark's labels
as variable labels. Each file is read back and compared with the CSV before it is zipped.

Run: python3 sandbox/export_stata.py      (needs pandas)"""
import datetime as _dt, json, os, re, sys, zipfile
from datetime import datetime

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
S = json.load(open(os.path.join(ROOT, "data", "sandbox.json")))
TYPES = S["types"]
STAMP = datetime(2026, 1, 1)
LABEL = {(reg, v[0]): v[1] for reg, d in S["schema"].items() for v in d["vars"]}


def stata_name(name):
    """BEF200812 -> bef2008, IDAN2008 -> idan2008: register and year, as most code builds the file name."""
    m = re.fullmatch(r"([A-Z_]+)(\d{4})(\d{2})?", name)
    return m.group(1).lower() + m.group(2)


EARLY = set()   # date variables written as numbers of days (see frame)


def as_dates(path, names, which):
    """Set the display format of the variables `which` to %td in a Stata file of version 118 (formats are 57 bytes each)."""
    raw = bytearray(open(path, "rb").read())
    at = raw.index(b"<formats>") + len(b"<formats>")
    for i, n in enumerate(names):
        if n in which:
            raw[at + 57 * i: at + 57 * (i + 1)] = b"%td".ljust(57, b"\0")
    open(path, "wb").write(raw)


def frame(path):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    for c in df.columns:
        k = TYPES[c]
        if k == "text":
            df[c] = df[c].astype(str)
        elif k == "date" and (df[c].str[:4].where(df[c] != "", "9999") < "1700").any():
            # a date before 1678 does not fit pandas' dates (ANM_SLUTDATO has 1599-12-31): days since 1 January 1960,
            # as Stata counts them, and main() gives the variable its %td format in the file afterwards
            df[c] = df[c].map(lambda v: (_dt.date.fromisoformat(v) - _dt.date(1960, 1, 1)).days if v else None).astype("float64")
            EARLY.add(c.lower())
        elif k == "date":
            df[c] = pd.to_datetime(df[c].where(df[c] != "", None), format="%Y-%m-%d")
        else:
            x = pd.to_numeric(df[c].where(df[c] != "", None))
            if x.isna().any() or (x % 1 != 0).any():
                df[c] = x.astype("float64")
            else:
                df[c] = pd.to_numeric(x.astype("int64"), downcast="integer")
    return df


def main():
    out = os.path.join(HERE, "out_stata")
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if not f.startswith("."):    # on an exFAT drive macOS keeps a ._ file beside each file and removes it with the file
            os.remove(os.path.join(out, f))
    src = os.path.join(HERE, "out")
    done = []
    for f in sorted(os.listdir(src)):
        name = f[:-4]
        if not re.fullmatch(r"[A-Z_]+\d{4,6}", name):
            continue
        df = frame(os.path.join(src, f))
        n_rows, cols = len(df), list(df.columns)
        dates = {c.lower(): "td" for c in cols if TYPES[c] == "date" and c.lower() not in EARLY}
        reg = re.match(r"[A-Z_]+", name).group(0)
        labels = {c.lower(): LABEL[(reg, c)][:80] for c in cols}
        df.columns = [c.lower() for c in cols]
        target = os.path.join(out, stata_name(name) + ".dta")
        df.to_stata(target, write_index=False, version=118, convert_dates=dates, variable_labels=labels, data_label=f"DST sandbox {S['version']}: made-up data", time_stamp=STAMP)   # fixed stamp: the same input gives the same files
        early = EARLY & {c.lower() for c in cols}
        if early:
            as_dates(target, [c.lower() for c in cols], early)
        back = pd.read_stata(target, convert_dates=not early)   # read it back: same shape, same names, same first and last person
        assert len(back) == n_rows and list(back.columns) == [c.lower() for c in cols], f
        first = back.iloc[0, 0], back.iloc[-1, 0]
        assert (str(first[0]), str(first[1])) == (str(df.iloc[0, 0]), str(df.iloc[-1, 0])), f
        done.append(os.path.basename(target))
    # the list of municipalities, with region and Statistics Denmark's group (1 capital ... 5 rural), to merge on kom
    kom = pd.read_csv(os.path.join(src, "kom.csv"), dtype=str, keep_default_na=False)
    kom.columns = [c.lower() for c in kom.columns]
    for c in ("kom", "reg", "komgrp"):
        kom[c] = pd.to_numeric(kom[c].where(kom[c] != "", None))
    kom.to_stata(os.path.join(out, "kom.dta"), write_index=False, version=118, data_label=f"DST sandbox {S['version']}: municipalities", time_stamp=STAMP,
                 variable_labels={"kom": "Kommunekode", "name": "Municipality", "reg": "Region", "komgrp": "Kommunegruppe (1 capital ... 5 rural)", "group": "Group of municipalities"})
    assert len(pd.read_stata(os.path.join(out, "kom.dta"))) == len(kom)
    done.append("kom.dta")
    readme = f"""DST sandbox {S['version']}, Stata files. Made-up data: nobody in these files exists.

One file per register and year, named the way most replication code builds the name: bef2008.dta, ind2008.dta,
udda2008.dta, idan2008.dta, idas2008.dta, idap2008.dta, akm2008.dta, lmdb2008.dta, dod{S['years'][1]}.dta, and from
version 0.7 ras2008.dta, bfl2008.dta, firm2008.dta, krsi2008.dta, kraf2008.dta, krko2008.dta, real2012.dta and
t_tumor{S['years'][1]}.dta (the cancer register, one file for all years).
From version 0.9 kran2008.dta (reported offences; no end date is 31dec1599, as in the real register).
From version 0.10 udfk2026.dta (school grades, one file for all school years; the real file is udfk202607).
From version 0.11 pensform2014.dta to pensform2025.dta (pension wealth, one row per scheme; the real register starts in 2014).
kom.dta lists the municipalities with their region and Statistics Denmark's group of municipalities (komgrp: 1 capital,
2 metropolitan, 3 provincial, 4 commuter, 5 rural); merge it on kom to split anything into urban and rural.
Variable names are in lower case. Text, numbers and dates are stored the way published replication code treats them;
dates are Stata daily dates (%td). Variable labels are Statistics Denmark's. The CSV download has the same content,
with the official dataset names (BEF200812) and upper-case variable names, and lists every variable in variables.csv.
"""
    zpath = os.path.join(ROOT, "files", "sandbox", f"dst-sandbox-v{S['version']}-stata.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr(zipfile.ZipInfo(f"dst-sandbox-v{S['version']}-stata/README.txt", date_time=(2026, 1, 1, 0, 0, 0)), readme, zipfile.ZIP_DEFLATED, 9)
        for name in done:
            z.writestr(zipfile.ZipInfo(f"dst-sandbox-v{S['version']}-stata/{name}", date_time=(2026, 1, 1, 0, 0, 0)), open(os.path.join(out, name), "rb").read(), zipfile.ZIP_DEFLATED, 9)
    S["stata"] = {"files": len(done) - 1, "zip_mb": round(os.path.getsize(zpath) / 1e6, 1)}   # register files, without the list of municipalities
    json.dump(S, open(os.path.join(ROOT, "data", "sandbox.json"), "w"), ensure_ascii=False, indent=1)
    print("Stata files:", len(done), "| zip", S["stata"]["zip_mb"], "MB |", done[0], "...", done[-1])


if __name__ == "__main__":
    main()
