"""The Runner, static: would each statement of a paper's build code run on the sandbox, and do its conditions ever fire?

Nothing here executes third-party code. It takes the facts the parser read from the code (facts.csv, statements.csv)
and checks each one against a sandbox town.

  pass rate   a statement fails when it names a register file the sandbox lacks, a variable the sandbox file lacks, treats a
              variable as text or number when the sandbox stores it the other way, merges on a key the sandbox file does
              not keep unique, or keeps no rows. The first failure in a script is where a real run would stop.
  liveness    a condition is alive when it is true for some sandbox rows and false for others. Dead conditions are
              classified: the code value is never present; the key is never duplicated; the variable is never missing;
              the year branch is never reached; or the subgroup is empty only because the town is small (it is present
              in at least one of the other seed towns).

Each condition is checked one comparison at a time, not jointly with the others on the same line.

Run: python3 sandbox/loop/harness.py [folder with seed towns]
Writes scoreboard.json, statement_checks.csv (statements that touch a register), liveness.csv and gaps.csv next to this file."""
import csv, json, os, re, sys
from collections import Counter, defaultdict

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sbdata import SB, Missing   # noqa: E402

CLASSES = ["file not found", "variable not found", "type mismatch", "merge key not unique", "no observations", "other"]
SB_YEARS = (2008, 2025)


def number(lit):
    try:
        return float(lit)
    except ValueError:
        return None


class Town:
    """One sandbox town with every register stacked over its years, loaded when first asked for."""

    def __init__(self, folder=None):
        self.sb = SB(folder) if folder else SB()
        self._pool = {}

    def has(self, reg, var=None):
        if reg not in self.sb.years:
            return False
        return var is None or (reg, var) in self.sb.kind

    def kind(self, reg, var):
        return self.sb.kind[(reg, var)]

    def column(self, reg, var):
        if (reg, var) not in self._pool:
            parts = []
            for y in self.sb.years[reg]:
                if var in self.sb.columns(reg, y):
                    parts.append(self.sb.load(reg, y, [var])[var])
                if reg == "DOD":
                    break
            self._pool[(reg, var)] = pd.concat(parts, ignore_index=True) if parts else pd.Series([], dtype=object)
        return self._pool[(reg, var)]

    def count(self, reg, var, op, lit):
        """(rows where the comparison holds, rows) for one comparison of a register variable with a literal."""
        s = self.column(reg, var)
        kind = self.kind(reg, var)
        if op == "missing":
            hit = s.isna() if kind != "text" else (s == "")
            return int(hit.sum()), len(s)
        if op in ("inlist", "inrange"):
            vals = [v.strip().strip("\"'") for v in lit.split(" | ")]
            if op == "inrange" and len(vals) == 2 and kind == "number":
                hit = (s >= float(vals[0])) & (s <= float(vals[1]))
            elif kind == "number":
                hit = s.isin([number(v) for v in vals if number(v) is not None])
            else:
                hit = s.astype(str).isin(vals)
            return int(hit.sum()), len(s)
        text = lit[:1] in "\"'"
        val = lit.strip("\"'")
        if kind == "date":           # a SAS date literal such as '1jan1970'd
            day = pd.to_datetime(val, format="%d%b%Y", errors="coerce")
            if pd.isna(day):
                return None, len(s)
            hit = {"==": s == day, "=": s == day, "eq": s == day, "!=": s != day, "~=": s != day, "^=": s != day, "ne": s != day, ">": s > day, "gt": s > day,
                   ">=": s >= day, "ge": s >= day, "<": s < day, "lt": s < day, "<=": s <= day, "le": s <= day}[op]
            if op in ("!=", "~=", "^=", "ne"):      # a test for "not the sentinel": it is the sentinel that must exist
                return int((s == day).sum()), len(s)
            return int(hit.sum()), len(s)
        if kind == "number" and not text:
            v = float(val)
            hit = {"==": s == v, "=": s == v, "eq": s == v, "!=": s != v, "~=": s != v, "^=": s != v, "ne": s != v, ">": s > v, "gt": s > v, ">=": s >= v, "ge": s >= v,
                   "<": s < v, "lt": s < v, "<=": s <= v, "le": s <= v, "in": s == v}[op]
        else:
            t = s.astype(str)
            if op in ("==", "=", "eq", "in"):
                hit = t == val
            elif op in ("!=", "~=", "^=", "ne"):
                hit = t != val
            else:   # an ordered comparison of text: compare as numbers where both sides are numbers
                n = pd.to_numeric(t, errors="coerce")
                v = number(val)
                if v is None:
                    return None, len(s)
                hit = {">": n > v, "gt": n > v, ">=": n >= v, "ge": n >= v, "<": n < v, "lt": n < v, "<=": n <= v, "le": n <= v}[op]
        return int(hit.sum()), len(s)

    def duplicated(self, reg, keys, year_text):
        """Rows that repeat an earlier row on the keys, summed over the files of the register; None when a key is not there."""
        n = 0
        for y in self.sb.years[reg]:
            cols = self.sb.columns(reg, y)
            if any(k not in cols for k in keys):
                return None
            n += int(self.sb.load(reg, y, keys).duplicated().sum())
            if reg == "DOD":
                break
        return n


def year_range(text):
    m = re.fullmatch(r"(\d{4})(?:-(\d{4}))?", text or "")
    return (int(m.group(1)), int(m.group(2) or m.group(1))) if m else None


def check_fact(f, town):
    """(error class or '', detail) for whether the statement holding this fact would run on the sandbox."""
    reg, var, op = f["register"], f["variable"], f["operation"]
    if op == "year branch" or not reg:
        return "", ""
    if not town.has(reg):
        return "file not found", f"register {reg} is not in the sandbox"
    if f["resolved"].startswith("a file the package made"):
        return "", ""
    if op in ("load", "merge") and not var:
        yr = year_range(f["file_year"])
        lo, hi = town.sb.years[reg][0], town.sb.years[reg][-1]
        if yr and reg != "DOD" and (yr[0] < lo or yr[1] > hi):   # a paper that names an earlier delivery of a one-file register (DODSAASG2017) does stop: the name has to be changed
            return "file not found", f"{reg} asked for {f['file_year']}, sandbox has {lo}-{hi}"
        return "", ""
    keys = var.split() if (op.startswith("merge ") or op.startswith("isid") or "duplicates" in op) else [var]
    if not var:
        return "", ""
    if op.startswith("merge "):
        missing = [k for k in keys if not town.has(reg, k)]
        if missing:
            return ("", "") if all(k in ("YEAR", "AAR") or k not in ALLVARS for k in missing) else ("variable not found", f"{reg}.{missing[0]}")
        d = town.duplicated(reg, keys, f["file_year"])
        if d and "unique in the file in memory" not in op:
            return "merge key not unique", f"{reg} repeats {' '.join(keys)} in {d} rows"
        return "", ""
    if op.startswith("isid") or "duplicates" in op:
        return "", ""
    if not town.has(reg, var):
        return "variable not found", f"{reg}.{var}"
    kind = town.kind(reg, var)
    if op == "text function" and kind != "text" and f["literal"] not in ("real", "input"):
        return "type mismatch", f"{reg}.{var} is used as text ({f['literal']}), sandbox stores a {kind}"
    if op == "date function" and kind == "text":
        return "type mismatch", f"{reg}.{var} is used as a date ({f['literal']}), sandbox stores text"
    if op.endswith(("if missing", "if not missing")) and f["language"] == "stata":
        if f["literal"] == 'missing ""' and kind != "text":
            return "type mismatch", f"{reg}.{var} is tested against an empty text, sandbox stores a {kind}"
        if f["literal"] == "missing ." and kind == "text":
            return "type mismatch", f"{reg}.{var} is tested against a missing number, sandbox stores text"
    if "compare" in op and f["literal"]:
        text = f["literal"][:1] in "\"'"
        if text and kind == "number":
            return "type mismatch", f"{reg}.{var} is compared with text {f['literal']}, sandbox stores a number"
        if not text and kind == "text" and f["language"] == "stata":
            return "type mismatch", f"{reg}.{var} is compared with the number {f['literal']}, sandbox stores text"
    if f["role"] == "restriction" and ("compare" in op or "inlist" in op or "inrange" in op):
        c = f["operation"].split()
        try:
            hit, n = town.count(reg, var, c[2] if "compare" in op else c[1], f["literal"])
        except (ValueError, KeyError, TypeError):
            return "", ""
        if hit is not None and n and ((c[0] in ("keep", "restrict") and hit == 0) or (c[0] == "drop" and hit == n)):
            return "no observations", f"{c[0]} on {reg}.{var} {' '.join(c[1:])} {f['literal']} leaves no rows"
    return "", ""


def liveness(f, town, others):
    """(alive, class when dead, rows where true, rows) for a condition; None when the fact is not a condition;
    'not evaluable' when it is one but cannot be checked against the sandbox."""
    reg, var, op = f["register"], f["variable"], f["operation"]
    if op == "year branch":
        t = f["literal"].split()
        lo, hi = town.sb.years["BEF"][0] + 1, town.sb.years["BEF"][-1]      # 2008 to 2025
        if t[0] == "between":
            reach = [y for y in range(lo, hi + 1) if int(t[1]) <= y <= int(t[2])]
        else:
            yr = int(t[1])
            reach = [y for y in range(lo, hi + 1) if {"==": y == yr, "<=": y <= yr, ">=": y >= yr, "<": y < yr, ">": y > yr}[t[0]]]
        span = hi - lo + 1       # alive like any other condition: true in some of the sandbox's years and false in others
        return (0 < len(reach) < span, "" if 0 < len(reach) < span else "year branch never reached" if not reach else "year branch always taken: the other side never happens", len(reach), span)
    if "duplicates drop" in op:
        if f["role"] != "repair":
            return None
        if not reg or not town.has(reg) or f["resolved"].startswith(("a file the package made", "columns in memory", "register not followed")):
            return "not evaluable"
        keys = var.split()
        if not keys:   # the file as loaded: whole rows
            d = sum(int(town.sb.load(reg, y).duplicated().sum()) for y in town.sb.years[reg][:1 if reg == "DOD" else None])
        else:
            d = town.duplicated(reg, keys, f["file_year"])
            if d is None:
                return "not evaluable"
        return (d > 0, "" if d > 0 else "key never duplicated", d, None)
    if not reg or not town.has(reg) or not town.has(reg, var):
        return None
    if op.endswith(("if missing", "if not missing")):
        if f["role"] != "repair":       # a fill after a merge tests rows the merge left empty, not the register
            return None
        hit, n = town.count(reg, var, "missing", "")
        return (hit > 0, "" if hit > 0 else "variable never missing", hit, n)
    if "compare" in op or "inlist" in op or "inrange" in op:
        c = op.split()
        o = c[c.index("compare") + 1] if "compare" in c else c[-1]
        try:
            hit, n = town.count(reg, var, o, f["literal"])
        except (ValueError, KeyError, TypeError):
            return "not evaluable"
        if hit is None:
            return "not evaluable"
        if "not" in c:
            hit = n - hit
        if 0 < hit < n:
            return (True, "", hit, n)
        if hit == n:
            return (False, "always true: the other side never happens", hit, n)
        for t in others:   # empty here: is it empty in every town, or only because this one is small
            try:
                h2, n2 = t.count(reg, var, o, f["literal"])
                h2 = n2 - h2 if "not" in c else h2
            except (ValueError, KeyError, TypeError):
                h2 = 0
            if h2:
                return (False, "subgroup empty because the town is small", 0, n)
        return (False, "threshold never crossed" if o in (">", ">=", "<", "<=", "gt", "ge", "lt", "le") or "inrange" in c else "code value never present", 0, n)
    return None


def main():
    seeds = sys.argv[1] if len(sys.argv) > 1 else None
    town = Town()
    others = []
    if seeds:
        for d in sorted(os.listdir(seeds), key=lambda x: int(x.split("_")[1]) if x.startswith("seed_") else 0):
            out = os.path.join(seeds, d, "sandbox", "out")
            if d.startswith("seed_") and os.path.exists(os.path.join(out, "variables.csv")) and len(others) < 20:
                others.append(Town(out))
    facts = list(csv.DictReader(open(os.path.join(HERE, "facts.csv"))))
    sts = list(csv.DictReader(open(os.path.join(HERE, "statements.csv"))))
    global ALLVARS
    ALLVARS = {v.upper() for r in json.load(open(os.path.join(os.path.dirname(HERE), "dst_variables.json")))["registers"].values() for v in [x[0] for x in r["variables"][1:] if isinstance(x, list)]}

    # ---- statements
    by_line = defaultdict(list)
    for f in facts:
        by_line[(f["paper"], f["file"], f["line"])].append(f)
    checks, live_rows = [], []
    for s in sts:
        fs = by_line.get((s["paper"], s["file"], s["line"]), [])
        errs = [(c, d, f) for f in fs for c, d in [check_fact(f, town)] if c]
        errs.sort(key=lambda e: CLASSES.index(e[0]))
        touches = any(f["register"] for f in fs)
        checks.append({"paper": s["paper"], "file": s["file"], "line": s["line"], "operation": s["operation"], "touches_register": int(touches),
                       "passes": int(not errs), "error_class": errs[0][0] if errs else "", "detail": errs[0][1] if errs else "",
                       "resolved": errs[0][2]["resolved"] if errs else ""})
    seen, blind = set(), Counter()
    for f in facts:
        r = liveness(f, town, others)
        key = (f["paper"], f["file"], f["line"], f["register"], f["variable"], f["operation"], f["literal"])
        if r is None or key in seen:
            continue
        seen.add(key)
        if r == "not evaluable":
            blind[f["paper"]] += 1
            continue
        live_rows.append({"paper": f["paper"], "split": f["split"], "file": f["file"], "line": f["line"], "register": f["register"], "variable": f["variable"],
                          "operation": f["operation"], "literal": f["literal"], "role": f["role"], "alive": int(r[0]), "dead_class": r[1],
                          "rows_true": r[2], "rows": "" if r[3] is None else r[3], "resolved": f["resolved"]})

    # ---- scoreboard
    board = {"town": "published (seed 20080101)", "other_towns_for_small_town_test": len(others), "papers": {}}
    for paper in sorted({s["paper"] for s in sts}):
        cs = [c for c in checks if c["paper"] == paper]
        touch = [c for c in cs if c["touches_register"]]
        files = {}
        for c in cs:
            files.setdefault(c["file"], []).append(c)
        firsts, before = [], 0
        for fname, rows in files.items():
            bad = next((r for r in rows if not r["passes"]), None)
            before += rows.index(bad) if bad else len(rows)
            if bad:
                firsts.append({"file": fname, "line": int(bad["line"]), "error_class": bad["error_class"], "detail": bad["detail"], "statements_before_it": rows.index(bad),
                               "statements_in_file": len(rows), "resolved": bad["resolved"]})
        lv = [r for r in live_rows if r["paper"] == paper]
        board["papers"][paper] = {
            "split": "train",
            "statements": len(cs), "statements_touching_a_register": len(touch),
            "pass_rate_of_register_statements": round(sum(c["passes"] for c in touch) / max(1, len(touch)), 3),
            "pass_rate_of_all_statements": round(sum(c["passes"] for c in cs) / max(1, len(cs)), 3),
            "share_of_statements_before_the_first_failure_in_their_script": round(before / max(1, len(cs)), 3),
            "scripts": len(files), "scripts_with_a_failure": len(firsts),
            "errors_by_class": dict(Counter(c["error_class"] for c in cs if not c["passes"])),
            "first_failures": sorted(firsts, key=lambda x: x["file"]),
            "conditions": len(lv), "conditions_alive": sum(r["alive"] for r in lv), "conditions_not_evaluable": blind[paper],
            "conditions_without_year_branches": sum(1 for r in lv if r["operation"] != "year branch"),
            "alive_without_year_branches": sum(r["alive"] for r in lv if r["operation"] != "year branch"),
            "facts": sum(1 for f in facts if f["paper"] == paper), "facts_by_role": dict(Counter(f["role"] for f in facts if f["paper"] == paper)),
            "liveness": round(sum(r["alive"] for r in lv) / max(1, len(lv)), 3),
            "dead_by_class": dict(Counter(r["dead_class"] for r in lv if not r["alive"])),
        }
    dead = defaultdict(set)
    for r in live_rows:
        if not r["alive"]:
            dead[r["dead_class"]].add(r["paper"])
    board["dead_conditions_all_papers"] = {k: {"conditions": sum(1 for r in live_rows if r["dead_class"] == k), "papers": len(v)} for k, v in dead.items()}

    # ---- gaps: what is missing, and how many papers it blocks
    gaps = defaultdict(lambda: {"papers": set(), "statements": 0, "first": None})
    for c in checks:
        if not c["passes"]:
            g = gaps[(c["error_class"], re.sub(r" in \d+ rows$", "", c["detail"]))]
            g["papers"].add(c["paper"])
            g["statements"] += 1
    gap_rows = [{"error_class": k[0], "what": k[1], "papers": len(v["papers"]), "which": " ".join(sorted(v["papers"])), "statements": v["statements"]} for k, v in gaps.items()]
    gap_rows.sort(key=lambda r: (-r["papers"], -r["statements"]))
    board["largest_gaps"] = gap_rows[:25]

    kept = [c for c in checks if c["touches_register"] or not c["passes"]]   # the statements that say something about the registers
    for name, rows in (("statement_checks.csv", kept), ("liveness.csv", live_rows), ("gaps.csv", gap_rows)):
        with open(os.path.join(HERE, name), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    json.dump(board, open(os.path.join(HERE, "scoreboard.json"), "w"), indent=1)
    for p, b in board["papers"].items():
        print(f"{p:<14} statements {b['statements']:>5} | touching a register {b['statements_touching_a_register']:>4} pass {b['pass_rate_of_register_statements']:.0%} | "
              f"before first failure {b['share_of_statements_before_the_first_failure_in_their_script']:.0%} | conditions {b['conditions']:>3} alive {b['liveness']:.0%} | {b['errors_by_class']}")
    print("dead:", board["dead_conditions_all_papers"])
    for g in gap_rows[:14]:
        print(f"  {g['papers']} papers, {g['statements']:>3} statements | {g['error_class']}: {g['what']}")


if __name__ == "__main__":
    main()
