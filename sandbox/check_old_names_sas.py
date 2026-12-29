"""What can be checked of tools/datamark_old_names.sas without SAS. NOT a run in SAS: that SAS accepts the program stays unproved.
Run: python3 sandbox/check_old_names_sas.py <CSV folder of the build> <work folder of check_old_names.do> <education tables as CSV> [files]
A small reader of the macro language (the part the program uses) writes out the steps of %old_file for every file and year; the SQL of the steps runs
in SQLite, in memory, on the CSV files, typed as datamark_import.sas types them; the few DATA steps are done by hand, statement by statement, and a statement
this file does not know stops it. Every yearly table must hold the rows, columns, types and values of the Stata version, every stack its columns, rows
and, year by year, its number of filled cells. A name, a join, a year or a bracket that is wrong in the program stops the check."""
import ast, csv, datetime, os, re, sqlite3, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
src, work, edu = sys.argv[1:4]
only = sys.argv[4:]
code = re.sub(r"/\*.*?\*/", "", open(os.path.join(HERE, "tools", "datamark_old_names.sas"), encoding="ascii").read(), flags=re.S)
DST_TEXT = next(set(ast.literal_eval(s.value)) for s in ast.parse(open(os.path.join(HERE, "tools", "make_sas_import.py"), encoding="utf-8").read()).body
                if isinstance(s, ast.Assign) and s.targets[0].id == "DST_CHAR")       # text in datamark_import.sas, numbers in the Stata files
stored = {(r["register"], r["variable"]): r["stored_as"] for r in csv.DictReader(open(os.path.join(src, "variables.csv"), encoding="utf-8"))}
assert code.count("%macro ") == code.count("%mend") and code.count('"') % 2 == code.count("'") % 2 == 0
macros = {m[1].lower(): ([p.strip() for p in (m[2] or "").split(",") if p.strip()], m[3]) for m in re.finditer(r"%macro (\w+)(?:\(([^)]*)\))?;(.*?)%mend;", code, re.S)}
db = sqlite3.connect(":memory:")
EPOCH = datetime.date(1960, 1, 1)
SAS_TEXT = {c.lower() for _, c in DST_TEXT} | {r["older_column"].lower() for r in csv.DictReader(open(os.path.join(HERE, "tools", "old_columns.csv"), encoding="utf-8"))
                                               if tuple(r["source"].split(" ")[0].split(".")) in DST_TEXT}      # and their copies under older names


def put(x, width):
    s = "." if x is None else str(int(x))
    assert len(s) <= width, (x, "does not fit in", width)
    return s


db.create_function("input_", 1, lambda s: None if s is None or not str(s).strip() else float(s), deterministic=True)
db.create_function("put_", 2, put, deterministic=True)
db.create_function("year_", 1, lambda d: None if d is None else (EPOCH + datetime.timedelta(days=int(d))).year, deterministic=True)

# ------------------------------------------------------------------ the macro language
WORD = re.compile(r"[A-Za-z_]\w*")


class Return(Exception):
    pass


def close(t, i):
    """Position after the bracket that closes the one at i."""
    depth = 0
    for k in range(i, len(t)):
        depth += (t[k] == "(") - (t[k] == ")")
        if depth == 0:
            return k + 1
    raise SystemExit("a bracket is not closed: " + t[i:i + 80])


def block(t, i):
    """t[i:] starts after '%do ...;': the text to its %end; and the position after it."""
    depth = 1
    for m in re.compile(r"%do\b|%end\s*;").finditer(t, i):
        depth += 1 if m[0] == "%do" else -1
        if depth == 0:
            return t[i:m.start()], m.end()
    raise SystemExit("%do without %end: " + t[i:i + 80])


def arm(t, i):
    """What stands after %then or %else: a %do group, or the text up to the semicolon, which belongs to the statement and is not handed on."""
    m = re.compile(r"\s*%do\s*;").match(t, i)
    if m:
        return block(t, m.end())
    depth, e = 0, i
    while t[e] != ";" or depth:
        depth += (t[e] == "(") - (t[e] == ")")
        e += 1
    return t[i:e] + (";" if t[i:].lstrip().startswith(("%let", "%put", "%return")) else ""), e + 1


def truth(s):
    out = []
    for w in re.findall(r"<=|>=|=|<|>|\(|\)|[^\s()<>=]+", s):
        lw = w.lower()
        out.append({"=": "=="}.get(w, w) if w in "()<=>=" else lw if lw in ("and", "or", "not") else w if re.fullmatch(r"-?\d+", w) else repr(w))
    return bool(eval(" ".join(out)))


def sysfunc(t, v):
    name, arg = re.fullmatch(r"\s*(\w+)\((.*)\)\s*", t, re.S).groups()
    a = [x.strip() for x in expand(arg.replace("%str( )", "\0"), v).split(",")]
    name = name.lower()
    if name == "putn":
        assert a[1] == "z2."
        return f"{int(a[0]):02d}"
    if name == "findw":
        return str(a[0].split().index(a[1]) + 1 if a[1] in a[0].split() else 0)
    if name == "countw":
        return str(len(a[0].split()))
    if name in ("open", "close"):
        return a[0]
    if name == "varnum":
        cs = [c.upper() for c in columns(a[0])]
        return str(cs.index(a[1].upper()) + 1 if a[1].upper() in cs else 0)
    raise SystemExit("%sysfunc of " + name)


def expand(t, v):
    """The text that the macro processor hands to SAS. DATA and PROC steps are run as soon as they are complete, as SAS does."""
    out, i = [], 0

    def step():
        s = "".join(out)
        if v.get("*run") and re.search(r"\b(run|quit)\s*;\s*$", s):
            submit(s)
            out.clear()
    while i < len(t):
        ch = t[i]
        if ch == "&" and WORD.match(t, i + 1):
            m = WORD.match(t, i + 1)
            assert m[0].lower() in v, ("no such macro variable", m[0])
            out.append(v[m[0].lower()])
            i = m.end() + (t[m.end():m.end() + 1] == ".")
        elif ch == "%" and WORD.match(t, i + 1):
            m = re.compile(r"\w+(?:&\w+)?").match(t, i + 1)      # %old_&file(...) is a call whose name is put together first
            w, j = re.sub(r"&(\w+)", lambda x: v[x[1].lower()], m[0]).lower(), m.end()
            if w == "let":
                e = t.index(";", j)
                name, val = t[j:e].split("=", 1)
                v[name.strip().lower()] = expand(val, dict(v, **{"*run": ""})).strip()
                i = e + 1
            elif w in ("local", "put"):
                e = t.index(";", j)
                if w == "local":
                    v.update({n.lower(): "" for n in t[j:e].split()})
                else:
                    text = expand(t[j:e], dict(v, **{"*run": ""})).strip()
                    if text.startswith("ERROR"):
                        raise SystemExit(text)
                i = e + 1
            elif w == "return":
                raise Return
            elif w == "if":
                th = t.index("%then", j)
                ok, i = truth(expand(t[j:th], dict(v, **{"*run": ""}))), th + 5
                yes, i = arm(t, i)
                m = re.compile(r"\s*%else\b").match(t, i)
                no, i = arm(t, m.end()) if m else ("", i)
                out.append(expand(yes if ok else no, v))
            elif w == "do":
                e = t.index(";", j)
                name, a, z = re.fullmatch(r"\s*(\w+)\s*=(.*)%to(.*)", t[j:e], re.S).groups()
                body, i = block(t, e + 1)
                a, z = (int(expand(x, dict(v, **{"*run": ""}))) for x in (a, z))
                for k in range(a, z + 1):
                    v[name.lower()] = str(k)
                    out.append(expand(body, v))
                    step()
            elif t[j:j + 1] == "(":
                e = close(t, j)
                inner = t[j + 1:e - 1]
                quiet = dict(v, **{"*run": ""})
                if w == "eval":
                    x = re.sub(r"\s", "", expand(inner, quiet))
                    out.append(str(int(eval(re.sub(r"([<>])", r"\1", x)))))
                elif w == "sysfunc":
                    out.append(sysfunc(inner, quiet))
                elif w in ("lowcase", "upcase"):
                    out.append(getattr(expand(inner, quiet), w.replace("case", "er"))())
                elif w == "length":
                    out.append(str(len(expand(inner, quiet).strip())))
                elif w == "str":
                    out.append(expand(inner, quiet))
                elif w == "scan":
                    a = [x.strip() for x in expand(inner.replace("%str( )", "\0"), quiet).split(",")]
                    out.append((a[0].split() + [""] * int(a[1]))[int(a[1]) - 1])
                else:
                    out.append(call(w, [x.strip() for x in expand(inner, quiet).split(",")], v))
                i = e + (t[e:e + 1] == ";" and w in macros)
            else:
                raise SystemExit("%" + w)
        else:
            out.append(ch)
            i += 1
            if ch == ";":
                step()
    return "".join(out)


def call(name, args, outer):
    assert name in macros, ("no such macro", name)
    params, body = macros[name]
    v = dict(outer)
    pos = [p for p in params if "=" not in p]
    v.update({p.split("=")[0].lower(): p.split("=")[1] if "=" in p else "" for p in params})
    k = 0
    for a in args:
        m = re.match(r"(\w+)\s*=(.*)", a)
        if m:
            assert m[1].lower() in [p.split("=")[0].lower() for p in params], (name, a)
            v[m[1].lower()] = m[2].strip()
        else:
            assert k < len(pos), (name, args)
            v[pos[k].lower()] = a
            k += 1
    v["*run"] = "yes"
    rest = expand(body, v).strip()
    assert not rest.strip(" ;\n"), (name, "leaves text behind", rest[:300])
    return ""


# ------------------------------------------------------------------ the steps
def table(n):
    n = n.strip().lower().replace(".", "_", 1)
    if n.startswith("raw_"):
        load(n)
    return n


def columns(n):
    return [r[1] for r in db.execute(f'pragma table_info("{table(n)}")')]


def load(n):
    if db.execute("select 1 from sqlite_master where name = ?", (n,)).fetchone():
        return
    f = n[4:].upper()
    reg = re.sub(r"\d{4,6}$", "", f)
    d = pd.read_csv(os.path.join(src, f + ".csv"), dtype=str, keep_default_na=False)
    for c in d:
        kind = "text" if (reg, c) in DST_TEXT else stored[reg, c]
        if kind == "date":
            d[c] = (pd.to_datetime(d[c].where(d[c] != "")) - pd.Timestamp(EPOCH)).dt.days
        elif kind == "number":
            d[c] = pd.to_numeric(d[c])
    d.to_sql(n, db, index=False)


def submit(s):
    s = s.strip()
    if s.lower().startswith("proc sql"):
        for q in s.split(";")[1:]:
            q = q.strip()
            if not q or q.lower() == "quit":
                continue
            if " into :" in q:
                raise SystemExit("into: is answered by the caller")
            q = re.sub(r"\b(raw|old|work)\.(\w+)", lambda m: table(m[0]), q)
            q = re.sub(r"\blength=\d+", "", q).replace("' '", "''")
            q = re.sub(r"\bne\b", "<>", q)
            q = re.sub(r"\bis missing\b", "is null", q)
            q = re.sub(r"\binput\((\w+\.\w+), 8\.\)", r"input_(\1)", q)
            q = re.sub(r"\bput\((.*?), (\d)\.(?: -l)?\)", r"put_(\1, \2)", q)
            q = re.sub(r"\byear\(", "year_(", q)
            q = re.sub(r"(?<![\w.)])\.(?![\w.])", "null", q)
            m = re.match(r"create table (\w+)", q)
            if m:
                db.execute(f"drop table if exists {m[1]}")
            db.execute(re.sub(r"^alter table (\w+) drop (\w+)$", r"alter table \1 drop column \2", q))
            if m:
                cs = [c.lower() for c in columns(m[1])]
                assert not [c for c in cs if ":" in c] and len(set(cs)) == len(cs), (m[1], "a column twice", [c for c in cs if ":" in c])
        return
    assert s.lower().startswith("data "), s[:200]
    st = [x.strip() for x in s.split(";") if x.strip()]
    target, frames, lengths, drop, first, year, kom = st[0][5:].strip(), [], [], [], None, None, False
    for x in st[1:]:
        w = x.split()[0].lower()
        if w == "set":
            for n, ren in re.findall(r"((?:raw|old|work)\.\w+)\s*(?:\(rename=\((\w+=\w+)\)\))?", x):
                d = pd.read_sql(f"select * from {table(n)}", db)
                if ren:
                    a, b = ren.split("=")
                    assert a in d, (n, "has no", a)
                    d = d.rename(columns={a: b})
                frames.append((n, d))
            left = re.sub(r"((?:raw|old|work)\.\w+)\s*(?:\(rename=\((\w+=\w+)\)\))?", "", x[3:]).strip()
            assert left in ("", "indsname=dm_from"), left
        elif w == "length":
            names, now = x.split()[1:], []
            for y in names:
                if y == "$":
                    continue
                if y.isdigit():
                    lengths += [(c, "$" in names) for c in now]
                    now = []
                else:
                    now.append(y)
            assert not now, x
        elif w == "drop":
            drop += x.split()[1:]
        elif w == "by":
            first = x.split()[1]
        elif w == "if" and x.startswith("if first."):
            assert first and x == f"if first.{first}"
        elif x == "if dm_kom ne . then KOM = put(dm_kom, 3.)":
            kom = True
        elif re.fullmatch(r"\w+ = input\(substr\(dm_from, length\(dm_from\)-3\), 4\.\)", x):
            year = x.split()[0]
        elif w != "run":
            raise SystemExit("a statement this check does not know: " + x)
    kind = {}
    for n, d in frames:            # SAS stops if a variable is text in one table and a number in another
        for c in d:
            k = {isinstance(z, str) for z in d[c].dropna().unique()[:50]}
            assert len(k) < 2 and (not k or kind.setdefault(c.upper(), next(iter(k))) in k), (target, n, c, "text in one table, a number in another")
        if year:
            d[year] = int(n[-4:])
        if kom and "dm_kom" in d:
            d["KOM"] = d.dm_kom.map(lambda z: None if z != z else str(int(z)))
    d = pd.concat([d for _, d in frames], ignore_index=True)
    if first:
        d = d.drop_duplicates(first)
    for c, text in lengths:
        if c in d:
            assert kind.get(c, text) == text, (target, c, "length of another type")
        else:
            d[c] = "" if text else np.nan
    n = table(target)
    d.drop(columns=drop, errors="ignore").to_sql(n, db, index=False, if_exists="replace")


# the two DATA steps that read the education tables: the names of INPUT must be the header of the file
for name, body in re.findall(r"data work\.(dm_audd|dm_udd);(.*?)run;", code, re.S):
    f = re.search(r"&dm_edu\\(\w+\.csv)", body)[1]
    d = pd.read_csv(os.path.join(edu, f), dtype=str, keep_default_na=False)
    names = [w for w in re.search(r"\binput (.*?);", body, re.S)[1].split() if w != "$"]
    assert names == [c.upper() for c in d.columns][:len(names)], (f, "INPUT is not the header", names, list(d.columns))
    keep = re.search(r"\bkeep (.*?);", body)[1].split()
    d.columns = [c.upper() for c in d.columns]
    d = d.apply(lambda s: pd.to_numeric(s, errors="coerce") if s.name in keep + ["MARK"] else s)
    if "MARK" in body:
        assert "if MARK = 1 then AFSP1E = .;" in body
        d.loc[d.MARK == 1, "AFSP1E"] = np.nan
    d[keep].to_sql("work_" + name, db, index=False)

macros["old_today"] = (["file", "y"], "data old.&file&y; set raw.&ds; run;")      # the look-up in the list of tables is SAS's own; its answer is given below
glob = {"dm_months": "number", "ds": ""}


def compare(n, folder, stata, sums=False):
    a = pd.read_sql(f'select * from "old_{n}"', db)
    b = pd.read_stata(os.path.join(work, folder, stata + ".dta"), convert_categoricals=False)
    a.columns, b.columns = [c.lower() for c in a.columns], [c.lower() for c in b.columns]
    assert sorted(a.columns) == sorted(b.columns), (n, "only in SAS", sorted(set(a) - set(b)), "only in Stata", sorted(set(b) - set(a)))
    assert len(a) == len(b), (n, len(a), len(b))
    A, B = {}, {}
    for c in b:
        x, y = a[c], b[c]
        if str(y.dtype).startswith("datetime"):
            y = y.dt.strftime("%Y-%m-%dT%H:%M:%S") if (y.dropna().dt.normalize() != y.dropna()).any() else (y - pd.Timestamp(EPOCH)).dt.days      # a date and time stays text here
        text = x.dropna().map(lambda z: isinstance(z, str)).any()
        assert text == (y.dtype == object) or not x.notna().any() or not (x != "").any() or text and c in SAS_TEXT, (n, c, "text in one, a number in the other")
        if y.dtype == object:
            A[c], B[c] = x.fillna("").astype(str), y.fillna("").astype(str)
        else:
            A[c], B[c] = pd.to_numeric(x.replace("", np.nan)).astype(float), y.astype(float)
    if sums:
        year = [c for c in B if c == "aar" or c.endswith("sourceyear")]
        for c in B:
            u, w = ((z[c] != "" if b[c].dtype == object else z[c].notna()).groupby(z[year[0]] if year else np.zeros(len(b))).sum() for z in (A, B))
            assert u.equals(w), (n, c, "filled cells by year", u.to_dict(), w.to_dict())
        return
    A, B = pd.DataFrame(A), pd.DataFrame(B)
    key = [c for c in ("pnr", "recnum", "lbnr", "familie_id", "pnrb") if c in B] + [c for c in B if c in ("c_diag", "diag", "arbnr", "c_diagtype")] + [c for c in B if B[c].dtype == object]
    key = list(dict.fromkeys(key)) + [c for c in B if c not in key]
    A, B = (z.sort_values(key, kind="stable", ignore_index=True) for z in (A, B))
    for c in B:
        ok = A[c] == B[c] if B[c].dtype == object else np.isclose(A[c], B[c], equal_nan=True, rtol=1e-6, atol=1e-3)
        assert np.all(ok), (n, c, int((~np.asarray(ok)).sum()), "values differ")


def clean():
    for (n,) in db.execute("select name from sqlite_master where name like 'raw_%' or name like 'old_%'").fetchall():
        db.execute(f'drop table "{n}"')


years = tables = stacks = 0
files = {r["older_file"]: r for r in csv.DictReader(open(os.path.join(HERE, "tools", "old_files.csv"), encoding="utf-8"))}
for f, r in files.items():
    if only and f not in only:
        continue
    a, z = (int(r["first_year"]), int(r["last_year"])) if f != "bfl" else (2010, 2011)
    call("old_file", [f, str(a), str(z)], glob)
    if a == z and not os.path.exists(os.path.join(work, "plain", f"{f}{a}.dta")):
        compare(r["view_or_stack"].lower(), "plain", r["view_or_stack"])
    else:
        for y in range(a, z + 1):
            compare(f"{f}{y}", "plain", f"{f}{y}")
            years += 1
        compare(r["view_or_stack"] or f, "plain", r["view_or_stack"] or f, sums=True)
        stacks += 1
    tables += 1
    clean()
    print(f, "as in Stata", flush=True)
if not only:
    call("old_file", ["personer", "2009", "2010", "1"], glob)
    compare("personer", "year", "personer", sums=True)
    call("old_file", ["idap", "2008", "2012", "view=upd01"], glob)
    compare("idapupd01v", "options", "idapupd01v", sums=True)
    call("old_file", ["udda", "2008", "2012", "view=upd01"], dict(glob, dm_months="text"))
    compare("udda2012", "options", "udda2012")
    compare("uddaupd01v", "options", "uddaupd01v", sums=True)
    call("old_file", ["bef", "2010", "2011", "empty=CPRTYPE CPRTJEK VERSION PNR"], glob)
    compare("bef2010", "options", "bef2010")
    call("old_today", ["kraf", "2010"], dict(glob, ds="KRAF201012"))
    call("old_empty", ["old.kraf2010", "CPRTYPE CPRTJEK VERSION PNR"], glob)
    compare("kraf2010", "options", "kraf2010")
    for f in ("akm", "udda"):          # stacks that begin late
        call("old_file", [f, "2014", "2016"], glob)
        compare(f + "v", "late", f + "v", sums=True)
    for ys in (("2008", "2011"), ("2025", "2025")):      # one file for all years: the years asked for change nothing
        call("old_file", ["dode", *ys], glob)
        compare("dode2011", "plain", "dode2011")
        call("old_file", ["ftdb_father", *ys], glob)
        compare("ftdb_father", "plain", "ftdb_father")
    call("old_file", ["ofre", "2012", "2012", "1"], glob)      # 1 January is only for the files made from BEF
    compare("ofre2012", "plain", "ofre2012")
    for y in (2015, 2016):      # the municipality of FAM is text, but a number in the file of 2016
        call("old_fam", [str(y), str(y - 1)], glob)
        kinds = {t for (t,) in db.execute(f"select typeof(KOM) from old_fam{y}")} - {"null"}
        assert kinds == ({"text"} if y != 2016 else {"real"}), (y, kinds)
    try:
        call("old_file", ["nosuchfile", "2008", "2009"], glob)
        raise AssertionError("a file it does not know was not refused")
    except SystemExit:
        pass
print(f"{tables} files, {years} yearly tables equal to Stata's, {stacks} stacks with the same columns, rows and filled cells. SAS itself was NOT run")
