"""What can be checked of tools/datamark_import.sas without SAS. NOT a run in SAS: the macros, the views and the speed stay unproved.
Run: python3 sandbox/check_sas_import.py sandbox/tools/datamark_import.sas <folder of CSVs | zip of CSVs> [folder of .dta files]
It takes the program apart, reads every CSV as SAS documents it for INFILE with DSD and list input (comma, two commas = missing, quotes
removed, a value cut at its declared length) and compares names, order, types, lengths, dates and values. The program must read exactly
the files of the folder: a register or a variable added since the program was written stops the check (then run make_sas_import.py)."""
import csv, datetime, io, os, re, sys, zipfile
src = open(sys.argv[1], encoding="ascii").read(); where = sys.argv[2]; dta = sys.argv[3] if len(sys.argv) > 3 else None
bare = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
assert bare.count("%macro ") == bare.count("%mend"); assert bare.count('"') % 2 == bare.count("'") % 2 == 0
noq = re.sub(r"'[^']*'", "''", bare); assert noq.count("(") == noq.count(")")
macros, calls = {}, re.findall(r"%read_([A-Z_]+?)_(\d)\((\d+)\)", bare)
for reg, no, body in re.findall(r"%macro read_([A-Z_]+?)_(\d)\(period\);(.*?)%mend;", bare, re.S):
    st = [s.strip() for s in body.split(";")]
    get = lambda k: next((s[len(k):].split() for s in st if s.startswith(k + " ")), [])
    L = get("length"); length = dict(zip(L[::2], L[1::2])); I = get("input"); names = [w for w in I if w != "$"]
    char = {I[i] for i in range(len(I) - 1) if I[i + 1] == "$"}; inf = get("informat"); dates = set(inf[:-1])
    lab = next(s for s in st if s.startswith("label ")); labs = re.findall(r"(\w+)='([^']*)'", lab)
    assert list(length) == names == [n for n, _ in labs], (reg, "names or order differ between statements")
    assert char == {n for n, l in length.items() if l[0] == "$"}, reg
    assert all(re.fullmatch(r"[A-Za-z_]\w{0,31}", n) for n in names) and all(len(t) <= 256 for _, t in labs)
    assert not dates or inf[-1] == "yymmdd10." and not dates & char
    macros[reg, no] = names, {n: int(l.strip("$")) for n, l in length.items()}, char, dates
def files():
    if where.endswith(".zip"):
        z = zipfile.ZipFile(where)
        for n in z.namelist():
            if re.fullmatch(r"[A-Z_]+\d{4,6}\.csv", os.path.basename(n)): yield os.path.basename(n)[:-4], io.BytesIO(z.read(n))
    else:
        for n in sorted(os.listdir(where)):
            if re.fullmatch(r"[A-Z_]+\d{4,6}\.csv", n): yield n[:-4], open(os.path.join(where, n), "rb")
todo = {r + p: (r, n) for r, n, p in calls}; assert len(todo) == len(calls)
done = rows = cells = same = 0; full = {}
for name, fh in files():
    names, length, char, dates = macros[todo.pop(name)]
    raw = fh.read(); assert b"\r" not in raw and raw.endswith(b"\n") and max(map(len, raw.split(b"\n"))) <= 32767, name
    rd = csv.reader(io.StringIO(raw.decode("utf-8"), newline="")); assert next(rd) == names, (name, "header")
    data = list(rd); assert len(data) == raw.count(b"\n") - 1 and all(len(r) == len(names) for r in data), name
    col = dict(zip(names, zip(*data))) if data else {}
    for n, c in col.items():
        u = set(c); cells += len(c)
        if n in char:
            m = max(len(x.encode()) for x in u); assert m <= length[n], (name, n, "cut", m, length[n]); full[name.rstrip("0123456789"), n] = max(m, full.get((name.rstrip("0123456789"), n), 0))
            assert not any(x != x.strip() for x in u), (name, n, "blanks at the edge"); assert "." not in u, (name, n)
            for x in u: x.encode("cp1252")
        elif n in dates: assert all(not x or re.fullmatch(r"\d{4}-\d\d-\d\d", x) and datetime.date.fromisoformat(x) >= datetime.date(1582, 1, 1) for x in u), (name, n)
        else: assert all(not x or re.fullmatch(r"-?\d+(\.\d+)?", x) and len(re.sub(r"\D", "", x)) <= 15 for x in u), (name, n)
    if dta:
        import pandas as pd
        d = pd.read_stata(os.path.join(dta, re.sub(r"(\d{4})\d\d$", r"\1", name).lower() + ".dta"), convert_dates=False); base = datetime.date(1960, 1, 1)
        assert list(d.columns) == [n.lower() for n in names] and len(d) == len(data), name
        for n, c in col.items():
            s = d[n.lower()]
            if n in char and s.dtype == object: assert list(s) == list(c), (name, n)
            elif n in char: assert ['' if x != x else str(int(x)) for x in s] == list(c), (name, n)       # text by DST's history, a number in the .dta
            else:
                v = pd.Series([None if not x else (datetime.date.fromisoformat(x) - base).days if n in dates else float(x) for x in c], dtype="float64")
                a = s.astype("float64"); assert bool(((a - v).abs().fillna(0) < 1e-9).all() and (a.isna() == v.isna()).all()), (name, n)
        same += 1
    done += 1; rows += len(data)
assert not todo, ("called, no CSV", sorted(todo)[:5])
print(f"{done} files, {rows:,} rows, {cells:,} values: names, order, types, dates and lengths fit; equal to the .dta: {same}")
print("declared longer than needed:", [(r, n, macros[r, '1'][1].get(n), m) for (r, n), m in full.items() if macros[r, '1'][1].get(n, m) > m][:20])
