"""What the build code of a paper says about the raw registers, one row per fact.

A deterministic reader of Stata and SAS code. It never runs the code and never writes any of it out: a fact is a
pointer (paper, file, line) plus what was recognised there: the register, the variable, the operation, a literal value,
and the role the statement plays.

  constraint   assert, isid, merge 1:1 on a raw register file: the real data satisfied this, so the sandbox must too
  repair       duplicates drop (and its other spellings), drop if missing, a sentinel recoded to missing, a type
               conversion: the real data had the problem being repaired, so the sandbox should too
  restriction  keep if / drop if on values, SAS where and subsetting if: defines the sample
  reference    everything else that names a register or one of its variables

Which register a variable belongs to is worked out from the files loaded earlier in the same script (and from files
the package saved and loaded again). Where that cannot be followed the row says so in `resolved`, and no register is
guessed. A file the package made itself (in a temp or intermediate folder, or a SAS work file) is marked as such: what
holds for it is not evidence about the raw register.

Version 2, after a Reviewer pass on version 1 (see PHASE1.md).

Run: python3 -I sandbox/loop/facts.py <folder with the zips> <replication_links.csv>
Writes sandbox/loop/facts.csv and sandbox/loop/statements.csv (one row per statement of build code, no source text)."""
import csv, hashlib, json, os, re, sys, zipfile
from collections import Counter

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
           "drop", "merge", "x", "y", "t", "i", "j", "k", "v", "a", "b", "c", "d", "e", "f", "g", "h", "m", "s", "p", "q", "r", "w", "z"}
WEAK = {"OF", "REG", "FORM", "FOR", "BOL", "REAL", "EJER", "LC", "DUR", "AKU", "BU", "SE", "FIRM", "FIRE", "KOM", "VAR", "UD", "TI", "ID"}
NOTRAW = re.compile(r"te?mp|interm|deriv|output|work|clean|built|sample|final|analys|result", re.I)   # a folder or library the package writes to
QUIET = r"(?:qui|quie|quiet|quietl|quietly|cap|capt|captu|captur|capture|noi|nois|noisi|noisil|noisily|xi|sortpreserve)\b\s*:?\s*"
BY = re.compile(r"^(?:" + QUIET + r")*by(?:s|so|sor|sort)?\b([^:]*):\s*", re.I)
PREFIX = re.compile(r"^(?:" + QUIET + r"|(?:by|bys|byso|bysor|bysort)\b[^:]*:\s*)+", re.I)
STATA_OPS = [(r"use?|us", "load"), (r"mer(?:ge?)?|merg", "merge"), (r"append|joinby|cross", "merge"), (r"sa(?:ve?)?|sav", "save"), (r"keep", "keep"), (r"drop", "drop"),
             (r"replace", "replace"), (r"g(?:e(?:n(?:e(?:r(?:a(?:te?)?)?)?)?)?)?|egen", "generate"), (r"assert", "assert"), (r"isid", "isid"), (r"duplicates", "duplicates"),
             (r"destring|tostring|encode|decode", "type conversion"), (r"ren(?:ame?)?|renam", "rename"), (r"recode|mvdecode|mvencode", "recode"),
             (r"collapse|contract|reshape|expand|fillin|xtset|tsset|tsfill", "reshape"), (r"clear", "clear"), (r"preserve|restore", "preserve"),
             (r"la(?:b(?:el?)?)?|note|notes|di(?:s(?:p(?:l(?:ay?)?)?)?)?|title", "label")]
CMP = re.compile(r"(?<![a-z0-9_`$.])([a-z_][a-z0-9_]*)\s*(==|!=|~=|>=|<=|>|<|=|\^=|\bne\b|\beq\b|\bge\b|\ble\b|\bgt\b|\blt\b)\s*(-?\d+(?:\.\d+)?|\"[^\"]*\"|'[^']*')", re.I)
INLIST = re.compile(r"\b(inlist|inrange)\(\s*([a-z_][a-z0-9_]*)\s*,([^()]*)\)", re.I)
SASIN = re.compile(r"(?<![a-z0-9_.])([a-z_][a-z0-9_]*)\s+(not\s+)?in\s*\(([^()]*)\)", re.I)
MISS = re.compile(r"(!\s*|~\s*|\bnot\s+)?\b(?:missing|mi)\(\s*([a-z_][a-z0-9_]*)\s*\)|(?<![a-z0-9_])([a-z_][a-z0-9_]*)\s*(==|>=|=|!=|~=|\^=|<|\bne\b)\s*\.(?![0-9a-z_])|(?<![a-z0-9_])([a-z_][a-z0-9_]*)\s*(==|=|!=|~=|\^=|\bne\b)\s*(?:\"\"|'')", re.I)
DATEFN = re.compile(r"\b(year|month|day|mdy|yofd|mofd|dofm|date|datepart|intck|yrdif)\(\s*([a-z_][a-z0-9_]*)", re.I)
STRFN = re.compile(r"\b(substr|strpos|regexm|length|strlen|upper|lower|trim|compress|substrn|index|real|input)\(\s*([a-z_][a-z0-9_]*)", re.I)
NUMFN = re.compile(r"\b(string|strofreal|put|round|floor|ceil|int|log|ln|exp|sqrt|abs)\(\s*([a-z_][a-z0-9_]*)", re.I)
PLUS0 = re.compile(r"^([a-z_][a-z0-9_]*)\s*=\s*(?:([a-z_][a-z0-9_]*)\s*\+\s*0|0\s*\+\s*([a-z_][a-z0-9_]*))\s*$", re.I)
WORD = re.compile(r"(?<![a-z0-9_`$&.])[a-z_][a-z0-9_]*", re.I)
YEARVAR = r"(?:year|aar|yr|&[a-z_0-9]+\.?|`[a-z_0-9]+')"
YR = r"((?:19|20)\d{2})(?![0-9])"
CHAIN = re.compile(r"(?<![0-9.])" + YR + r"\s*(<=|<|=<)\s*(" + YEARVAR + r")\s*(<=|<|=<)\s*" + YR, re.I)
YEARCMP = re.compile(r"(?<![a-z0-9_.])(" + YEARVAR + r")\s*(<=|>=|==|=|<|>|\ble\b|\bge\b|\blt\b|\bgt\b|\beq\b)\s*" + YR + r"|(?<![0-9.])" + YR + r"\s*(<=|<|=<)\s*(" + YEARVAR + r")(?![a-z0-9_])", re.I)
MACRO = re.compile(r"`([a-z_0-9]+)'|\$\{?([a-z_0-9]+)\}?|&([a-z_0-9]+)\.?", re.I)
LOOP = [re.compile(r"\bforv(?:a(?:l(?:u(?:es?)?)?)?)?\s+([a-z_0-9]+)\s*=\s*((?:19|20)\d{2})\s*(?:/|\(\d+\)|\s+to\s+)\s*((?:19|20)\d{2})", re.I),
        re.compile(r"\bforeach\s+([a-z_0-9]+)\s+of\s+num(?:list)?\s+((?:19|20)\d{2})\s*(?:/|\(\d+\))\s*((?:19|20)\d{2})", re.I),
        re.compile(r"%do\s+([a-z_0-9]+)\s*=\s*((?:19|20)\d{2})\s*%to\s*((?:19|20)\d{2})", re.I)]
LIST = re.compile(r"\bforeach\s+([a-z_0-9]+)\s+(?:in|of\s+num(?:list)?)\s+((?:(?:19|20)\d{2}\s*)+)", re.I)
ONE = re.compile(r"(?:%let|\bloc(?:al)?|\bgl(?:obal)?)\s+([a-z_0-9]+)\s*=?\s*\"?((?:19|20)\d{2})\"?\s*$", re.I)


def held_out(paper):
    return int(hashlib.sha256(paper.encode()).hexdigest()[:8], 16) % 5 == 0


def squash(s, quotes):
    """Runs of blanks become one blank, except inside quoted text, which is kept as written."""
    out, quote, blank = [], None, False
    for ch in s:
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch.isspace():
            blank = True
            continue
        if blank and out:
            out.append(" ")
        blank = False
        if ch in quotes:
            quote = ch
        out.append(ch)
    return "".join(out)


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
                    out.append((start, squash(st, '"')))
                start = no if buf.strip() else None
            if not buf.strip():
                buf, start = "", None
        elif not cont:
            if buf.strip():
                out.append((start, squash(buf, '"')))
            buf, start = "", None
    if buf.strip():
        out.append((start, squash(buf, '"')))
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
            st = squash(buf, "\"'")
            if st and not st.startswith("*"):
                out.append((start or no, st))
            buf, start = "", None
            continue
        if start is None and not ch.isspace():
            start = no
        buf += ch
    return out


def paren_span(s, i):
    """End of the parenthesis that opens at s[i]."""
    depth = 0
    for k in range(i, len(s)):
        depth += s[k] == "("
        depth -= s[k] == ")"
        if depth == 0:
            return k
    return len(s) - 1


def year_tests(text):
    """Tests on the year in a condition: ('==', 2014), ('<=', 1989), ('between', 1994, 1995, variable). Two-sided tests are kept as one."""
    out, t = [], text
    for m in CHAIN.finditer(text):
        lo, hi = int(m.group(1)) + (m.group(2) == "<"), int(m.group(5)) - (m.group(4) == "<")
        out.append(("between", lo, hi, m.group(3).lower()))
        t = t[:m.start()] + " " * (m.end() - m.start()) + t[m.end():]
    single = []
    for m in YEARCMP.finditer(t):
        if m.group(1):
            c, y, v = {"le": "<=", "ge": ">=", "lt": "<", "gt": ">", "eq": "==", "=": "=="}.get(m.group(2).lower(), m.group(2)), int(m.group(3)), m.group(1).lower()
        else:
            c, y, v = {"<=": ">=", "=<": ">=", "<": ">"}[m.group(5)], int(m.group(4)), m.group(6).lower()
        single.append((c, y, v, m.start(), m.end()))
    i = 0
    while i < len(single):
        a = single[i]
        b = single[i + 1] if i + 1 < len(single) else None
        between = t[a[4]:b[3]].lower() if b else ""
        if b and a[2] == b[2] and {a[0][0], b[0][0]} == {">", "<"} and re.fullmatch(r"[\s()]*(&|and|%and)[\s()]*", between):
            lo, hi = (a, b) if a[0][0] == ">" else (b, a)
            out.append(("between", lo[1] + (lo[0] == ">"), hi[1] - (hi[0] == "<"), a[2]))
            i += 2
        else:
            out.append((a[0], a[1], a[2]))
            i += 1
    return out


def year_window(tests):
    """The years a set of tests allows, as (low, high); None when it cannot be said."""
    lo, hi = 1900, 2100
    for t in tests:
        if t[0] == "between":
            lo, hi = max(lo, t[1]), min(hi, t[2])
        elif t[0] == "==":
            lo, hi = max(lo, t[1]), min(hi, t[1])
        elif t[0] in (">=", ">"):
            lo = max(lo, t[1] + (t[0] == ">"))
        elif t[0] in ("<=", "<"):
            hi = min(hi, t[1] - (t[0] == "<"))
    return (lo, hi) if (lo, hi) != (1900, 2100) and lo <= hi else None


class Reader:
    def __init__(self):
        D = json.load(open(os.path.join(SB, "dst_variables.json")))["registers"]
        self.regvars = {r: {v[0].lower(): v[0] for v in d["variables"][1:] if isinstance(v, list)} for r, d in D.items()}
        for r in csv.DictReader(open(os.path.join(SB, "out", "variables.csv"))) if os.path.exists(os.path.join(SB, "out", "variables.csv")) else ():
            self.regvars.setdefault(r["register"], {}).setdefault(r["variable"].lower(), r["variable"])
        regs = sorted(D, key=len, reverse=True)
        self.low = {r.lower(): r for r in regs}
        alt = "|".join(re.escape(r.lower()) for r in regs)
        self.file = re.compile(r"(?<![a-z0-9_])(" + alt + r")_?((?:19|20)\d{2}(?:(?:19|20)\d{2}|\d{2})?|`[a-z_0-9]+'|\$\{?[a-z_0-9]+\}?|&[a-z_0-9]+\.?)?(?![a-z])", re.I)
        self.span = re.compile(r"(?<![a-z0-9_])(" + alt + r")_?((?:19|20)\d{2})\s*-\s*\1_?((?:19|20)\d{2})(?![0-9])", re.I)
        self.saved = {}    # name of a file the package saved -> registers that were in memory
        self.ranges = {}   # macro name -> years it runs over, as far as the code says

    def year_of(self, y, branch):
        """The year part of a file name as text: 2012, 1995-2017 for a loop, ? when the macro cannot be followed.
        A loop range is cut to the year branch the statement sits in."""
        if not y:
            return ""
        if y[:2] in ("19", "20"):
            return y[:4] + "-" + y[4:] if len(y) == 8 else y[:4]
        m = MACRO.fullmatch(y)
        name = next(g for g in m.groups() if g).lower() if m else ""
        r = self.ranges.get(name, "?")
        m = re.fullmatch(r"(\d{4})-(\d{4})", r)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            for w in (b["window"] for b in branch):
                if w and max(lo, w[0]) <= min(hi, w[1]):
                    lo, hi = max(lo, w[0]), min(hi, w[1])
            r = f"{lo}-{hi}"
        return r

    def registers_in(self, s, need_year, branch=()):
        """(register, year text) for every register file named in a piece of text."""
        found = []
        for m in self.file.finditer(s):
            reg, y = self.low[m.group(1).lower()], m.group(2)
            if (need_year or reg in WEAK) and not y:
                continue
            found.append((reg, self.year_of(y, branch)))
        return found

    def files_in(self, low, lang, branch=()):
        """(register, year text, raw or not) for the files a load or merge statement names, and the bare file names."""
        found = []
        if lang == "stata":
            part = low.split(" using ", 1)[1] if " using " in low else low.split(None, 1)[1] if " " in low else ""
            names = part.split(",")[0].replace('"', " ").split()
        else:
            for m in self.span.finditer(low):     # a range list of yearly work files: ind1988-ind2017
                found.append((self.low[m.group(1).lower()], m.group(2) + "-" + m.group(3), False))
            low = self.span.sub(" ", low)
            names = re.findall(r"(?:\b(?:from|join)\s+|\bdata\s*=\s*)([a-z0-9_.&]+)", low)
            if re.match(r"(set|merge)\b", low):
                names += re.sub(r"\([^()]*(\([^()]*\)[^()]*)*\)", " ", low).split()[1:]
        bare = []
        for n in names:
            parts = re.split(r"[/\\]", n)
            base = re.sub(r"\.(dta|sas7bdat)$", "", parts[-1])
            if lang == "sas":
                m = re.match(r"&?([a-z_0-9]+)\.(.+)", base)      # library.member; the full stop after &i. only ends a macro name
                lib, member = (m.group(1), m.group(2)) if m else ("", base)
                raw = bool(lib) and not NOTRAW.search(lib)
            else:
                m = re.match(r"(\$\{?[a-z_0-9]+\}?)(.*)", base)       # ${datatemp}idap19802017: the macro is the folder
                folder = "/".join(parts[:-1]) + (m.group(1) if m and m.group(2) else "")
                member = m.group(2) if m and m.group(2) else base
                raw = not NOTRAW.search(folder)
            bare.append(base)
            got = self.registers_in(member, True, branch)
            if not got and member in self.low and self.low[member] not in WEAK:
                got = [(self.low[member], "")]
            found += [(r, y, raw) for r, y in got]
        return found, bare

    def dataset_before(self, low, i, branch):
        """For a SAS dataset option at position i: the register of the dataset it is written on, 'an output table', or None."""
        depth, k = 0, i - 1
        while k >= 0:
            depth += low[k] == ")"
            if low[k] == "(":
                if depth == 0:
                    break
                depth -= 1
            k -= 1
        m = re.search(r"((?:out\s*=\s*)?)([a-z0-9_.&]+)\s*$", low[:max(k, 0)])
        if not m:
            return None
        if m.group(1):
            return "an output table"
        base = re.sub(r"^&?[a-z_0-9]+\.(?=.)", "", m.group(2))
        got = self.registers_in(base, True, branch)
        return got[0][0] if len(got) == 1 else self.low.get(base.strip("."))

    def read(self, paper, fname, text, lang):
        facts, sts = [], []
        ctx, pristine, alias, nodup, kept, branch, closed = set(), False, {}, None, None, [], None

        def fact(line, reg, var, op, lit="", role="reference", year="", how="script"):
            facts.append({"paper": paper, "file": fname, "line": line, "language": lang, "register": reg, "file_year": year, "variable": var, "operation": op,
                          "literal": lit, "role": role, "split": "held-out" if held_out(paper) else "train", "resolved": how})

        def owner(tok):
            """(register, variable, how decided) for a name in the code, or (None, None, None). No guess among registers."""
            t = tok.lower()
            if t in GENERIC or len(t) < 3:
                return None, None, None
            if t in alias:   # renamed or made in this script: what the name means now
                return (alias[t][0], alias[t][1], "script, through a rename") if alias[t] else (None, None, None)
            own = [r for r in ctx if r != "?" and t in self.regvars.get(r, {})]
            if len(own) == 1:
                return own[0], self.regvars[own[0]][t], "script"
            if len(own) > 1:
                return None, None, None
            if not ctx or "?" in ctx:   # nothing followed: only if a single register this package loads has the variable
                own = [r for r in self.pkg_regs if t in self.regvars.get(r, {})]
                if len(own) == 1:
                    return own[0], self.regvars[own[0]][t], "package"
            return None, None, None

        def keys_of(names):
            """Register and variable names for a list of key columns; register '' when they are not all from one register."""
            got = [owner(k) for k in names]
            regs = {g[0] for g in got}
            if names and None not in regs and len(regs) == 1:
                return got[0][0], " ".join(g[1] for g in got), True
            one = sorted(r for r in ctx if r != "?")
            return (one[0] if len(one) == 1 and all(k.lower() in self.regvars.get(one[0], {}) for k in names) and names else ""), " ".join(k.upper() for k in names), False

        statements = stata_statements(text) if lang == "stata" else sas_statements(text)
        for line, st in statements:
            by = BY.match(st) if lang == "stata" else None
            by_keys = WORD.findall(re.sub(r"\([^()]*\)", " ", by.group(1))) if by else []
            body = PREFIX.sub("", st) if lang == "stata" else st
            low = body.lower()
            first = low.split(None, 1)[0] if low.split() else ""
            # ---- loops and year branches
            for rx in LOOP:
                for m in rx.finditer(low):
                    self.ranges[m.group(1)] = m.group(2) + "-" + m.group(3)
            for m in LIST.finditer(low):
                ys = m.group(2).split()
                self.ranges.setdefault(m.group(1), ys[0] if len(ys) == 1 else min(ys) + "-" + max(ys))
            m = ONE.search(low)
            if m:
                self.ranges[m.group(1)] = m.group(2)
            macro_tests = [t for t in year_tests(low) if t[-1][0] in "&`"] if re.match(r"(%if|if)\b", low) and not re.search(r"\||%or\b|\bor\b", low) else []
            closes = (first == "%end") if lang == "sas" else low.startswith("}")
            opens = ("%do" in low) if lang == "sas" else low.endswith("{")
            choice = first in ("%if", "%else") if lang == "sas" else (first in ("if", "else") or low.startswith("} else"))
            if closes and branch:
                b = branch.pop()
                if b["base"] is not None:      # the end of one arm of an if: what follows may have come through any arm
                    union = (b["union"][0] | ctx, {**b["union"][1], **alias})
                    ctx, alias = set(b["base"][0]) | union[0], {**b["base"][1], **union[1]}
                    closed = {"base": b["base"], "union": union}
            if opens:
                if choice and closed is not None:   # the next arm starts from what was in memory before the first
                    branch.append({"window": year_window(macro_tests) if first in ("%if", "if") else None, "base": closed["base"], "union": closed["union"]})
                    ctx, alias = set(closed["base"][0]), dict(closed["base"][1])
                elif choice:
                    branch.append({"window": year_window(macro_tests) if first in ("%if", "if") else None, "base": (set(ctx), dict(alias)), "union": (set(), {})})
                else:
                    branch.append({"window": None, "base": None, "union": None})
            if not (closes and not opens):
                closed = None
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
                      "%if": "control", "%else": "control", "run": "control", "quit": "control", "format": "label", "label": "label", "length": "other", "retain": "other",
                      "array": "other", "output": "other", "else": "if", "create": "load", "select": "load", "delete": "drop", "title": "label",
                      "footnote": "label"}.get(first, "generate" if re.match(r"[a-z_][a-z0-9_]*\s*=", low) else "other")
            row = {"paper": paper, "file": fname, "line": line, "language": lang, "operation": op, "registers": "", "variables": 0, "conditions": 0}
            # ---- files
            if lang == "sas" and op == "data":
                ctx, pristine, alias, kept = set(), False, {}, None
            export = lang == "sas" and op == "proc" and re.match(r"proc\s+(export|print|contents|means|freq|datasets)\b", low)
            if (op in ("load", "merge") or (lang == "sas" and re.search(r"\b(from|join)\s|\bdata\s*=", low))) and not export:
                loads, names = self.files_in(low, lang, branch)
                back = [self.saved[n] for n in names if n in self.saved]
                if op == "load" and lang == "stata":
                    ctx, alias = set(), {}
                    pristine = len(loads) == 1 and loads[0][2]
                    cols = low.split(" using ")[0].split()[1:] if " using " in low else []
                    kept = [c for c in cols if c != "if"] if cols and "if" not in cols and not any(ch in " ".join(cols) for ch in "*?-") else None
                elif op == "merge":
                    ku = re.search(r"keepus(?:ing)?\(([^()]*)\)", low)
                    kept = kept + ku.group(1).split() if kept is not None and ku and not any(ch in ku.group(1) for ch in "*?-") else None
                for reg, y, raw in loads:
                    ctx.add(reg)
                    fact(line, reg, "", op if op in ("load", "merge") else "load", role="reference", year=y, how="script" if raw else "a file the package made, named after the register")
                for b in back:
                    ctx |= b
                if not loads and not back and op == "load":
                    ctx.add("?")
                if op == "merge" and lang == "stata":
                    m = re.search(r"\b(1:1|m:1|1:m)\b", low)
                    if m:
                        keys = WORD.findall(low.split(m.group(1), 1)[1].split("using", 1)[0])
                        side = {"1:1": "key unique in both files", "m:1": "key unique in the file merged in", "1:m": "key unique in the file in memory"}[m.group(1)]
                        for reg, y, raw in loads:
                            fact(line, reg, " ".join(k.upper() for k in keys), "merge " + m.group(1) + ", " + side, role="constraint" if raw and m.group(1) != "1:m" else "reference", year=y,
                                 how="script" if raw else "a file the package made, named after the register")
                    pristine = False
            if lang == "sas":   # proc sort ... nodupkey; by keys;  is the SAS way of dropping duplicates
                if op == "by" and nodup:
                    fact(nodup[0], nodup[1], " ".join(w.upper() for w in low.split()[1:] if w != "descending"), "nodupkey (duplicates drop)", role="repair", year=nodup[2], how=nodup[3])
                if op != "by":
                    nodup = None
                if op == "proc" and "nodupkey" in low:
                    got, names = self.files_in(low, lang, branch)
                    rawgot = [g for g in got if g[2]]
                    work = [self.low[n] for n in names if n in self.low]
                    nodup = ((line, rawgot[0][0], rawgot[0][1], "script, straight after load") if rawgot else
                             (line, (got[0][0] if got else work[0]), "", "a file the package made, named after the register") if got or work else (line, "", "", "register not followed"))
            if op == "save":
                nm = low.split(None, 1)[1].split(",")[0].replace('"', " ").split() if " " in low else []
                if nm:
                    self.saved[re.sub(r"\.dta$", "", re.split(r"[/\\]", nm[0])[-1])] = set(ctx)
            if op == "clear":
                ctx, pristine, alias, kept = set(), False, {}, None
            if op == "rename":
                pairs = re.findall(r"([a-z_][a-z0-9_]*)\s*=\s*([a-z_][a-z0-9_]*)", low) if lang == "sas" else [tuple(low.split()[1:3])] if len(low.split()) == 3 else []
                for old, new in pairs:
                    reg, var, how = owner(old)
                    alias[new] = (reg, var) if reg else None
                    alias.setdefault(old, None)        # the old name is gone
                    if kept is not None:
                        kept = [new if k == old else k for k in kept]
            for m in re.finditer(r"rename\s*=\s*\(([^()]*)\)", low) if lang == "sas" else ():   # a rename in a dataset option
                for old, new in re.findall(r"([a-z_][a-z0-9_]*)\s*=\s*([a-z_][a-z0-9_]*)", m.group(1)):
                    reg, var, how = owner(old)
                    alias[new] = (reg, var) if reg else None
            made = re.match(r"(?:egen|g(?:e(?:n(?:e(?:r(?:a(?:te?)?)?)?)?)?)?)\s+(?:(?:byte|int|long|float|double|str\d*)\s+)?([a-z_][a-z0-9_]*)\s*=\s*(.*)$", low) if lang == "stata" and op == "generate" else None
            if made:      # a new variable; if it takes a register variable's name, it is no longer that variable
                src = re.fullmatch(r"[a-z_][a-z0-9_]*", made.group(2).split(" if ")[0].strip())
                reg, var, how = owner(src.group(0)) if src else (None, None, None)
                alias[made.group(1)] = (reg, var) if reg else None
                if kept is not None:
                    kept.append(made.group(1))
            if lang == "stata" and op == "keep" and not re.search(r"(?:^|\s)if\s", low):
                cols = low.split()[1:]
                kept = cols if cols and not any(ch in " ".join(cols) for ch in "*?-") else None
                pristine = False
            if lang == "stata" and op == "drop" and not re.search(r"(?:^|\s)if\s", low) and kept is not None:
                kept = [k for k in kept if k not in low.split()[1:]]
            if op == "reshape":
                kept = None
            # ---- conditions: (text, what the statement does with it, role)
            segs = []
            if lang == "stata":
                m_if = re.search(r"(?:^|\s)if\s", low)
                if op != "label":
                    if m_if:
                        segs.append((body[m_if.end():], op, {"assert": "constraint"}.get(op, "restriction" if op in ("keep", "drop") else "reference")))
                    elif op == "assert":
                        segs.append((body[len(first):], op, "constraint"))
            elif op != "label":
                rest = body
                for m in list(re.finditer(r"where\s*=\s*\(", low))[::-1]:
                    end = paren_span(body, m.end() - 1)
                    on = self.dataset_before(low, m.start(), branch)
                    if on != "an output table":
                        segs.append((body[m.end():end], "keep", "restriction", on))
                    rest = rest[:m.start()] + " " * (end + 1 - m.start()) + rest[end + 1:]
                rl = rest.lower()
                if op == "restrict":
                    segs.append((rest[len(first):], "keep", "restriction"))
                elif op == "if":
                    then = re.search(r"\bthen\b", rl)
                    start = re.search(r"\bif\b", rl)
                    if start and not then:
                        segs.append((rest[start.end():], "keep", "restriction"))            # subsetting if
                    elif start and re.search(r"\bthen\s+delete\b", rl):
                        segs.append((rest[start.end():then.start()], "drop", "restriction"))
                    elif start:
                        segs.append((rest[start.end():then.start()], "if", "reference"))
                elif re.search(r"\bwhere\s", rl) and op in ("load", "proc"):
                    segs.append((rest[re.search(r"\bwhere\s", rl).end():], "keep", "restriction"))
            seen, n_cond = set(), 0
            target = (re.match(r"replace\s+([a-z_][a-z0-9_]*)\s*=\s*\.\s", low) or [None, None])[1] if op == "replace" else None
            for seg, what, role, *on in segs:
                only = on[0] if on and on[0] else None      # the register whose dataset option this is
                owner_ = (lambda tok, only=only: (only, self.regvars[only][tok.lower()], "script") if only and tok.lower() in self.regvars.get(only, {}) else owner(tok))
                for m in MISS.finditer(seg):
                    v = m.group(2) or m.group(3) or m.group(5)
                    reg, var, how = owner_(v)
                    if reg:
                        n_cond += 1
                        seen.add(v.lower())
                        form = "missing()" if m.group(2) else "missing ." if m.group(3) else 'missing ""'      # how the code tests it says what type it expects
                        negated = bool(m.group(1)) or (m.group(4) or m.group(6) or "").lower() in ("!=", "~=", "^=", "<", "ne")
                        drops_missing = (what == "drop" and not negated) or (what == "keep" and negated)
                        fact(line, reg, var, what + (" if not missing" if negated else " if missing"), lit=form, role="repair" if drops_missing else role, how=how)
                for m in INLIST.finditer(seg):
                    reg, var, how = owner_(m.group(2))
                    if reg:
                        n_cond += 1
                        seen.add(m.group(2).lower())
                        fact(line, reg, var, what + " " + m.group(1).lower(), lit=" | ".join(x.strip() for x in m.group(3).split(",")), role=role, how=how)
                for m in SASIN.finditer(seg) if lang == "sas" else ():
                    reg, var, how = owner_(m.group(1))
                    if reg:
                        n_cond += 1
                        seen.add(m.group(1).lower())
                        fact(line, reg, var, what + (" not" if m.group(2) else "") + " inlist", lit=" | ".join(x.strip() for x in re.split(r"[,\s]+(?=(?:[^\"']*[\"'][^\"']*[\"'])*[^\"']*$)", m.group(3).strip()) if x.strip()), role=role, how=how)
                for m in CMP.finditer(seg):
                    v, lit = m.group(1), m.group(3)
                    if lit in ('""', "''"):
                        continue
                    reg, var, how = owner_(v)
                    if reg:
                        n_cond += 1
                        seen.add(v.lower())
                        fact(line, reg, var, what + " compare " + m.group(2).lower(), lit=lit, role="repair" if target == v.lower() else role, how=how)
                for t in year_tests(seg.lower()):   # branches on the year: which ones can the sandbox reach
                    fact(line, "", "YEAR", "year branch", lit=" ".join(str(x) for x in t[:-1]), role="reference", how="script")
            if op == "control" and first in ("if", "%if"):
                for t in year_tests(low):
                    fact(line, "", "YEAR", "year branch", lit=" ".join(str(x) for x in t[:-1]), role="reference", how="script")
            # ---- duplicates, in their several spellings
            if op in ("isid", "duplicates"):
                verb = (low.split() + ["", ""])[1] if op == "duplicates" else "isid"
                keys = [w for w in WORD.findall(low.split(",")[0])[1:] if w not in ("report", "drop", "tag", "list", "examples", "force")]
                if op == "duplicates" and verb != "drop":
                    pass                                                    # a report or a tag changes nothing
                elif keys or pristine:
                    reg, var, ok = keys_of(keys) if keys else (sorted(ctx)[0], "", True)
                    fact(line, reg, var, "isid" if op == "isid" else "duplicates drop", role="constraint" if op == "isid" else "repair",
                         how="script, straight after load" if pristine and reg else "script" if reg else "register not followed")
                else:                                                       # every column in memory: only known if the script said which it kept
                    reg, var, ok = keys_of(kept) if kept else ("", "", False)
                    fact(line, reg if ok else "", var if ok else "", "duplicates drop, on the columns in memory", role="repair", how="script" if ok else "columns in memory not followed")
            if lang == "stata" and by_keys and re.match(r"(keep\s+if\s+_n\s*==\s*(1|_n)\b|drop\s+if\s+_n\s*(>|!=|~=)\s*1\b)", low):
                reg, var, ok = keys_of(by_keys)
                fact(line, reg, var, "one row kept per key (duplicates drop)", role="repair", how="script, straight after load" if pristine and reg else "script" if reg else "register not followed")
            if lang == "sas" and op == "if":
                m = re.match(r"if\s+(?:not\s+)?(first|last)\.([a-z_][a-z0-9_]*)\s*(?:then\s+output\s*)?$", low)
                if m:
                    reg, var, ok = keys_of([m.group(2)])
                    fact(line, reg, var, "first./last. row kept per key (duplicates drop)", role="repair", how="script" if reg else "register not followed")
            # ---- types
            for rx, kind in ((DATEFN, "date function"), (STRFN, "text function"), (NUMFN, "number function")):
                for m in rx.finditer(body) if op != "label" else ():
                    reg, var, how = owner(m.group(2))
                    if reg:
                        seen.add(m.group(2).lower())
                        fact(line, reg, var, kind, lit=m.group(1).lower(), role="repair" if m.group(1).lower() in ("real", "input", "string", "strofreal") else "reference", how=how)
            if op == "type conversion":
                for w in WORD.findall(low.split(",")[0])[1:]:
                    reg, var, how = owner(w)
                    if reg:
                        seen.add(w.lower())
                        fact(line, reg, var, first, role="repair", how=how)
            m = PLUS0.match(low) if lang == "sas" else None
            if m:
                reg, var, how = owner(m.group(2) or m.group(3))
                if reg:
                    seen.add((m.group(2) or m.group(3)).lower())
                    fact(line, reg, var, "x+0 (text to number, as it reads)", role="repair", how=how)
            # ---- every other register variable named
            n_var = len(seen)
            for w in set(WORD.findall(re.sub(r"\"[^\"]*\"|'[^']*'", " ", low))) if op not in ("label", "duplicates", "isid") else ():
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
