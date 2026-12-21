"""What the build code of a paper says about the raw registers, one row per fact.

A deterministic reader of Stata and SAS code. It never runs the code and never writes any of it out: a fact is a
pointer (paper, file, line) plus what was recognised there: the register, the variable, the operation, a literal value,
and the role the statement plays.

  constraint   assert, isid, merge 1:1: the real data satisfied this at that point, so the sandbox must too
  repair       duplicates drop, drop if missing, a sentinel recoded to missing, a type conversion: the real data had the
               problem being repaired, so the sandbox should too
  restriction  keep if / drop if on values: defines the sample
  reference    everything else that names a register or one of its variables

Which register a variable belongs to is worked out from the files loaded earlier in the same script (and from files
the package saved and loaded again). Where that cannot be followed the row says so in `resolved`.

Run: python3 -I sandbox/loop/facts.py <folder with the zips> <replication_links.csv>
Writes sandbox/loop/facts.csv and sandbox/loop/statements.csv (one row per statement of build code, no source text)."""
import csv, hashlib, json, os, re, sys, zipfile
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SB = os.path.dirname(HERE)
# the five training papers of Phase 1 and the part of each package that is build code from raw registers
SCOPE = {
    "bertheau2023": r"DENMARK_CODES/",
    "andersen2020": r"(0_Main|1_Data)\.do$",
    "humlum2025": r"/build/code/",
    "jensen2025": r"code/(clean_|do_all|set_globals)",
    "kleven2019": r"Programs/(0[abc]--|13a--|1a--|1b--)",
}
GENERIC = {"version", "type", "id", "start", "slut", "n", "year", "aar", "dato", "kode", "nr", "navn", "antal", "status", "kilde", "tid", "index", "time", "date", "month",
           "day", "age", "sex", "group", "level", "var", "value", "count", "sum", "mean", "min", "max", "first", "last", "obs", "data", "file", "name", "label", "format",
           "length", "sort", "by", "reg", "form", "for", "real", "total", "rate", "in", "if", "to", "on", "or", "and", "not", "end", "do", "use", "set", "run", "save", "keep",
           "drop", "merge", "kom", "x", "y", "t", "i", "j", "k", "v", "a", "b", "c", "d", "e", "f", "g", "h", "m", "s", "p", "q", "r", "w", "z"}
WEAK = {"OF", "REG", "FORM", "FOR", "BOL", "REAL", "EJER", "LC", "DUR", "AKU", "BU", "SE", "FIRM", "FIRE", "KOM", "VAR", "UD", "TI", "ID"}
PREFIX = re.compile(r"^(?:(?:qui|quie|quiet|quietl|quietly|cap|capt|captu|captur|capture|noi|nois|noisi|noisil|noisily|xi|sortpreserve)\b\s*:?\s*|(?:by|bys|byso|bysor|bysort)\b[^:]*:\s*)+", re.I)
STATA_OPS = [(r"use?|us", "load"), (r"mer(?:ge?)?|merg", "merge"), (r"append|joinby|cross", "merge"), (r"sa(?:ve?)?|sav", "save"), (r"keep", "keep"), (r"drop", "drop"),
             (r"replace", "replace"), (r"g(?:e(?:n(?:e(?:r(?:a(?:te?)?)?)?)?)?)?|egen", "generate"), (r"assert", "assert"), (r"isid", "isid"), (r"duplicates", "duplicates"),
             (r"destring|tostring|encode|decode", "type conversion"), (r"ren(?:ame?)?|renam", "rename"), (r"recode|mvdecode|mvencode", "recode"),
             (r"collapse|contract|reshape|expand|fillin|xtset|tsset|tsfill", "reshape"), (r"clear", "clear"), (r"preserve|restore", "preserve")]
CMP = re.compile(r"(?<![a-z0-9_`$.])([a-z_][a-z0-9_]*)\s*(==|!=|~=|>=|<=|>|<|=|\^=|\bne\b|\beq\b|\bge\b|\ble\b|\bgt\b|\blt\b|\bin\b)\s*(\(?\s*-?\d+(?:\.\d+)?|\(?\s*\"[^\"]*\"|\(?\s*'[^']*'|\.(?![0-9a-z_])|\"\")", re.I)
INLIST = re.compile(r"\b(inlist|inrange)\(\s*([a-z_][a-z0-9_]*)\s*,([^()]*)\)", re.I)
MISS = re.compile(r"\b(?:missing|mi)\(\s*([a-z_][a-z0-9_]*)\s*\)|(?<![a-z0-9_])([a-z_][a-z0-9_]*)\s*(?:==|>=|=)\s*\.(?![0-9a-z_])|(?<![a-z0-9_])([a-z_][a-z0-9_]*)\s*(?:==|=)\s*(?:\"\"|'')", re.I)
DATEFN = re.compile(r"\b(year|month|day|mdy|yofd|mofd|dofm|date|datepart|intck|yrdif|mdy)\(\s*([a-z_][a-z0-9_]*)", re.I)
STRFN = re.compile(r"\b(substr|strpos|regexm|length|strlen|upper|lower|trim|compress|substrn|index|real|input)\(\s*([a-z_][a-z0-9_]*)", re.I)
NUMFN = re.compile(r"\b(string|strofreal|put|round|floor|ceil|int|log|ln|exp|sqrt|abs)\(\s*([a-z_][a-z0-9_]*)", re.I)
WORD = re.compile(r"(?<![a-z0-9_`$&.])[a-z_][a-z0-9_]*", re.I)


def held_out(paper):
    return int(hashlib.sha256(paper.encode()).hexdigest()[:8], 16) % 5 == 0


def stata_statements(text):
    """(line, statement) for a do-file: comments gone, continuation lines joined, #delimit ; honoured."""
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    out, buf, start, semi = [], "", None, False
    for no, raw in enumerate(text.split("\n"), 1):
        line = re.sub(r"(^|\s)//(?!/).*$", "", raw)
        if re.match(r"\s*\*", line) and not buf:
            continue
        m = re.match(r"\s*#\s*d(?:e(?:l(?:i(?:m(?:it?)?)?)?)?)?\s*(;|cr)?", line, re.I)
        if m and not buf:
            semi = m.group(1) == ";"
            continue
        cont = bool(re.search(r"///.*$", line))
        line = re.sub(r"///.*$", "", line)
        if not line.strip() and not buf:
            continue
        if start is None:
            start = no
        buf += " " + line
        if semi:
            while ";" in buf:
                st, buf = buf.split(";", 1)
                if st.strip():
                    out.append((start, " ".join(st.split())))
                start = no if buf.strip() else None
            if not buf.strip():
                buf, start = "", None
        elif not cont:
            if buf.strip():
                out.append((start, " ".join(buf.split())))
            buf, start = "", None
    if buf.strip():
        out.append((start, " ".join(buf.split())))
    return out


def sas_statements(text):
    """(line, statement) for a SAS file: comments gone, statements split at ; outside quotes."""
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    out, buf, start, no, quote = [], "", None, 1, None
    for ch in text:
        if ch == "\n":
            no += 1
        if quote:
            buf += ch
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
        if ch == ";":
            st = " ".join(buf.split())
            if st and not st.startswith("*"):
                out.append((start or no, st))
            buf, start = "", None
            continue
        if start is None and not ch.isspace():
            start = no
        buf += ch
    return out


YEARVAR = r"(?:year|aar|yr|&[a-z_0-9]+\.?|`[a-z_0-9]+')"
YEARCMP = re.compile(r"(?<![a-z0-9_.])(" + YEARVAR + r")\s*(<=|>=|==|=|<|>|\ble\b|\bge\b|\blt\b|\bgt\b|\beq\b)\s*((?:19|20)\d{2})(?![0-9])|(?<![0-9.])((?:19|20)\d{2})\s*(<=|<|=<)\s*(" + YEARVAR + r")(?![a-z0-9_])", re.I)
MACRO = re.compile(r"`([a-z_0-9]+)'|\$\{?([a-z_0-9]+)\}?|&([a-z_0-9]+)\.?", re.I)
LOOP = [re.compile(r"\bforv(?:a(?:l(?:u(?:es?)?)?)?)?\s+([a-z_0-9]+)\s*=\s*((?:19|20)\d{2})\s*(?:/|\(\d+\)|\s+to\s+)\s*((?:19|20)\d{2})", re.I),
        re.compile(r"\bforeach\s+([a-z_0-9]+)\s+of\s+num(?:list)?\s+((?:19|20)\d{2})\s*(?:/|\(\d+\))\s*((?:19|20)\d{2})", re.I),
        re.compile(r"%do\s+([a-z_0-9]+)\s*=\s*((?:19|20)\d{2})\s*%to\s*((?:19|20)\d{2})", re.I)]
LIST = re.compile(r"\bforeach\s+([a-z_0-9]+)\s+(?:in|of\s+num(?:list)?)\s+((?:(?:19|20)\d{2}\s*)+)", re.I)
ONE = re.compile(r"(?:%let|\bloc(?:al)?|\bgl(?:obal)?)\s+([a-z_0-9]+)\s*=?\s*\"?((?:19|20)\d{2})\"?\s*$", re.I)


class Reader:
    def __init__(self):
        D = json.load(open(os.path.join(SB, "dst_variables.json")))["registers"]
        self.regvars = {r: {v[0].lower(): v[0] for v in d["variables"][1:] if isinstance(v, list)} for r, d in D.items()}
        regs = sorted(D, key=len, reverse=True)
        self.low = {r.lower(): r for r in regs}
        alt = "|".join(re.escape(r.lower()) for r in regs)
        self.file = re.compile(r"(?<![a-z0-9_])(" + alt + r")_?((?:19|20)\d{2}(?:(?:19|20)\d{2}|\d{2})?|`[a-z_0-9]+'|\$\{?[a-z_0-9]+\}?|&[a-z_0-9]+\.?)?(?![a-z])", re.I)
        self.saved = {}    # name of a file the package saved -> registers that were in memory
        self.ranges = {}   # macro name -> years it runs over, as far as the code says

    def year_of(self, y):
        """The year part of a file name as text: 2012, 1995-2017 for a loop, ? when the macro cannot be followed."""
        if not y:
            return ""
        if y[:2] in ("19", "20"):
            return y[:4] + "-" + y[4:] if len(y) == 8 else y[:4]
        m = MACRO.fullmatch(y)
        name = next(g for g in m.groups() if g).lower() if m else ""
        return self.ranges.get(name, "?")

    def registers_in(self, s, need_year):
        """(register, year text) for every register file named in a piece of text."""
        found = []
        for m in self.file.finditer(s):
            reg, y = self.low[m.group(1).lower()], m.group(2)
            if (need_year or reg in WEAK) and not y:
                continue
            found.append((reg, self.year_of(y)))
        return found

    def files_in(self, low, op, lang):
        """Registers among the files a load or merge statement names: with a year or a macro, or the whole file name."""
        if lang == "stata":
            part = low.split(" using ", 1)[1] if " using " in low else low.split(None, 1)[1] if " " in low else ""
            names = part.split(",")[0].replace('"', " ").split()
        else:
            names = re.findall(r"(?:\b(?:from|join)\s+|\bdata\s*=\s*)([a-z0-9_.&]+)", low)
            if re.match(r"(set|merge)\b", low):
                names += re.sub(r"\([^()]*(\([^()]*\)[^()]*)*\)", " ", low).split()[1:]
        found = []
        for n in names:
            base = re.split(r"[/\\]", n)[-1]
            base = re.sub(r"\.(dta|sas7bdat)$", "", base)
            got = self.registers_in(base, need_year=True)
            whole = base.split(".")[-1] if lang == "sas" and "." in base else base
            if not got and whole in self.low and self.low[whole] not in WEAK and (lang == "stata" or "." in base):
                got = [(self.low[whole], "")]
            found += got
        return found, [re.sub(r"\.(dta|sas7bdat)$", "", re.split(r"[/\\]", n)[-1]) for n in names]

    def read(self, paper, fname, text, lang):
        facts, sts = [], []
        ctx, pristine, alias, nodup = set(), False, {}, None

        def fact(line, reg, var, op, lit="", role="reference", year="", how="script"):
            facts.append({"paper": paper, "file": fname, "line": line, "language": lang, "register": reg, "file_year": year, "variable": var, "operation": op,
                          "literal": lit, "role": role, "split": "held-out" if held_out(paper) else "train", "resolved": how})

        def owner(tok):
            """(register, variable, how decided) for a name in the code, or (None, None, None)."""
            t = tok.lower()
            if t in GENERIC or len(t) < 3:
                return None, None, None
            own = [r for r in ctx if r != "?" and t in self.regvars.get(r, {})]
            if own:
                return sorted(own)[0], self.regvars[sorted(own)[0]][t], "script"
            if t in alias:
                return alias[t][0], alias[t][1], "script, through a rename"
            if not ctx or "?" in ctx:   # nothing followed: any register this package loads that has the variable
                own = [r for r in self.pkg_regs if t in self.regvars.get(r, {})]
                if len(own) == 1:
                    return own[0], self.regvars[own[0]][t], "package"
                if own:
                    return sorted(own)[0], self.regvars[sorted(own)[0]][t], "package, several registers have it"
            return None, None, None

        statements = stata_statements(text) if lang == "stata" else sas_statements(text)
        for line, st in statements:
            body = PREFIX.sub("", st) if lang == "stata" else st
            low = body.lower()
            first = low.split(None, 1)[0] if low.split() else ""
            for rx in LOOP:
                for m in rx.finditer(low):
                    self.ranges[m.group(1)] = m.group(2) + "-" + m.group(3)
            for m in LIST.finditer(low):
                ys = m.group(2).split()
                self.ranges.setdefault(m.group(1), ys[0] if len(ys) == 1 else min(ys) + "-" + max(ys))
            m = ONE.search(low)
            if m:
                self.ranges[m.group(1)] = m.group(2)
            op = "other"
            if lang == "stata":
                for pat, name in STATA_OPS:
                    if re.fullmatch(pat, first):
                        op = name
                        break
                if first in ("foreach", "forvalues", "forv", "while", "if", "else", "program", "end", "}", "{", "local", "loc", "global", "gl", "tempfile", "tempvar", "scalar", "matrix"):
                    op = "control"
            else:
                op = {"set": "load", "merge": "merge", "from": "load", "keep": "keep", "drop": "drop", "where": "restrict", "if": "if", "rename": "rename", "by": "by",
                      "data": "data", "proc": "proc", "libname": "control", "%let": "control", "%macro": "control", "%mend": "control", "%do": "control", "%end": "control",
                      "run": "control", "quit": "control", "format": "other", "length": "other", "retain": "other", "array": "other", "output": "other", "else": "if",
                      "create": "load", "select": "load", "delete": "drop"}.get(first, "generate" if re.match(r"[a-z_][a-z0-9_]*\s*=", low) else "other")
            row = {"paper": paper, "file": fname, "line": line, "language": lang, "operation": op, "registers": "", "variables": 0, "conditions": 0}
            # ---- files
            if lang == "sas" and op == "data":
                ctx, pristine = set(), False
            if op in ("load", "merge") or (lang == "sas" and re.search(r"\b(from|join)\s|\bdata\s*=", low)):
                loads, names = self.files_in(low, op, lang)
                back = [self.saved[n] for n in names if n in self.saved]
                if op == "load" and lang == "stata":
                    ctx, pristine = set(), bool(loads)
                for reg, y in loads:
                    ctx.add(reg)
                    fact(line, reg, "", op if op in ("load", "merge") else "load", role="reference", year=y)
                for b in back:
                    ctx |= b
                if not loads and not back and op == "load":
                    ctx.add("?")
                if op == "merge" and lang == "stata":
                    m = re.search(r"\b(1:1|m:1|1:m)\b", low)
                    if m:
                        keys = WORD.findall(low.split(m.group(1), 1)[1].split("using", 1)[0])
                        side = {"1:1": "key unique in both files", "m:1": "key unique in the file merged in", "1:m": "key unique in the file in memory"}[m.group(1)]
                        for reg, y in loads:
                            fact(line, reg, " ".join(k.upper() for k in keys), "merge " + m.group(1) + ", " + side, role="constraint", year=y)
                    pristine = False
            if lang == "sas":   # proc sort ... nodupkey; by keys;  is the SAS way of dropping duplicates
                if op == "by" and nodup:
                    fact(nodup[0], nodup[1], " ".join(w.upper() for w in low.split()[1:] if w != "descending"), "nodupkey (duplicates drop)", role="repair", year=nodup[2], how=nodup[3])
                if op != "by":
                    nodup = None
                if op == "proc" and "nodupkey" in low:
                    got, names = self.files_in(low, op, lang)
                    work = [self.low[n] for n in names if n in self.low]
                    nodup = (line, got[0][0], got[0][1], "script, straight after load") if got else (line, work[0], "", "script, work file named after the register") if work else (line, "", "", "register not followed")
            if op == "save":
                nm = low.split(None, 1)[1].split(",")[0].replace('"', " ").split() if " " in low else []
                if nm:
                    self.saved[re.sub(r"\.dta$", "", re.split(r"[/\\]", nm[0])[-1])] = set(ctx)
            if op == "clear":
                ctx, pristine = set(), False
            if op == "rename":
                pairs = re.findall(r"([a-z_][a-z0-9_]*)\s*=\s*([a-z_][a-z0-9_]*)", low) if lang == "sas" else [tuple(low.split()[1:3])] if len(low.split()) == 3 else []
                for old, new in pairs:
                    reg, var, how = owner(old)
                    if reg:
                        alias[new] = (reg, var)
            # ---- conditions and variables (the text is searched in its own case, so code values keep theirs)
            m_if = re.search(r"(?:^|\s)if\s", low) if lang == "stata" else None
            cond = body[m_if.end():] if m_if else body if op in ("assert", "restrict", "if", "drop") or lang == "sas" else ""
            role = {"assert": "constraint", "isid": "constraint", "duplicates": "repair", "type conversion": "repair", "recode": "repair"}.get(op, "restriction" if op in ("keep", "drop", "restrict") and cond else "reference")
            seen = set()
            if op in ("isid", "duplicates"):
                keys = [w for w in WORD.findall(low.split(",")[0])[1:] if w not in ("report", "drop", "tag", "list", "examples", "force")]
                regs_ = sorted(r for r in ctx if r != "?")
                fact(line, regs_[0] if len(regs_) == 1 else "", " ".join(k.upper() for k in keys), op + (" drop" if " drop" in low else ""), role=role,
                     how="script, straight after load" if pristine and len(regs_) == 1 else "script" if len(regs_) == 1 else "register not followed")
            n_cond = 0
            target = (re.match(r"replace\s+([a-z_][a-z0-9_]*)\s*=\s*\.\s", low) or [None, None])[1] if op == "replace" else None
            for m in MISS.finditer(cond):
                v = m.group(1) or m.group(2) or m.group(3)
                reg, var, how = owner(v)
                if reg:
                    n_cond += 1
                    seen.add(v.lower())
                    fact(line, reg, var, op + " if missing", lit="missing", role="repair" if op in ("drop", "keep", "replace", "if") else role, how=how)
            for m in INLIST.finditer(cond or body):
                reg, var, how = owner(m.group(2))
                if reg:
                    n_cond += 1
                    seen.add(m.group(2).lower())
                    fact(line, reg, var, op + " " + m.group(1).lower(), lit=" ".join(x.strip() for x in m.group(3).split(",")), role=role, how=how)
            for m in CMP.finditer(cond or (body if op in ("generate", "replace") else "")):
                v, lit = m.group(1), m.group(3).strip("( ")
                if lit in (".", '""', "''"):
                    continue
                reg, var, how = owner(v)
                if reg:
                    n_cond += 1
                    seen.add(v.lower())
                    fact(line, reg, var, op + " compare " + m.group(2).lower(), lit=lit, role="repair" if target == v.lower() else role, how=how)
            if op not in ("control", "other") or re.match(r"(%?if|else|%else)\b", low):   # branches on the year: which ones can the sandbox reach
                for m in YEARCMP.finditer(low):
                    if m.group(1):
                        cmp_, yr = {"le": "<=", "ge": ">=", "lt": "<", "gt": ">", "eq": "==", "=": "=="}.get(m.group(2), m.group(2)), m.group(3)
                    else:
                        cmp_, yr = {"<=": ">=", "=<": ">=", "<": ">"}[m.group(5)], m.group(4)
                    fact(line, "", "YEAR", "year branch", lit=cmp_ + " " + yr, role="reference", how="script")
            for rx, kind in ((DATEFN, "date function"), (STRFN, "text function"), (NUMFN, "number function")):
                for m in rx.finditer(body):
                    reg, var, how = owner(m.group(2))
                    if reg:
                        seen.add(m.group(2).lower())
                        fact(line, reg, var, kind, lit=m.group(1).lower(), role="repair" if m.group(1).lower() in ("real", "input", "string", "strofreal", "put") else "reference", how=how)
            if op == "type conversion":
                for w in WORD.findall(low.split(",")[0])[1:]:
                    reg, var, how = owner(w)
                    if reg:
                        seen.add(w.lower())
                        fact(line, reg, var, first, role="repair", how=how)
            n_var = len(seen)
            for w in set(WORD.findall(re.sub(r"\"[^\"]*\"|'[^']*'", " ", low))):   # words inside quoted text are labels, not variables
                if w in seen:
                    continue
                reg, var, how = owner(w)
                if reg:
                    n_var += 1
                    fact(line, reg, var, op, role="reference", how=how)
            if op in ("keep", "drop", "reshape", "duplicates", "merge"):
                pristine = False
            row.update(registers=" ".join(sorted(r for r in ctx if r != "?")), variables=n_var, conditions=n_cond)
            sts.append(row)
        return facts, sts


def main():
    folder, links = sys.argv[1], sys.argv[2]
    pk = {r["paper"]: r["package"] for r in csv.DictReader(open(links)) if r["paper"]}
    rd = Reader()
    facts, sts = [], []
    for paper, scope in SCOPE.items():
        zf = zipfile.ZipFile(os.path.join(folder, pk[paper]))
        files = sorted(i.filename for i in zf.infolist() if re.search(scope, i.filename) and os.path.splitext(i.filename)[1].lower() in (".do", ".ado", ".sas"))
        texts = {f: zf.read(f).decode("utf-8", "replace") for f in files}
        rd.saved, rd.ranges = {}, {}
        rd.pkg_regs = sorted({r for t in texts.values() for r, y in rd.registers_in(t.lower(), need_year=True)})
        for f in files:
            lang = "sas" if f.lower().endswith(".sas") else "stata"
            a, b = rd.read(paper, f, texts[f], lang)
            facts += a
            sts += b
        print(f"{paper:<14} files {len(files):>3} | statements {sum(1 for s in sts if s['paper'] == paper):>6} | facts {sum(1 for x in facts if x['paper'] == paper):>6} | registers named with a year or macro: {' '.join(rd.pkg_regs)}")
    seen, uniq = set(), []
    for x in facts:
        k = tuple(x.values())
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    facts = uniq
    for name, rows in (("facts.csv", facts), ("statements.csv", sts)):
        with open(os.path.join(HERE, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    print("roles:", dict(Counter(x["role"] for x in facts)), "| resolved:", dict(Counter(x["resolved"] for x in facts)))


if __name__ == "__main__":
    main()
