"""Run the papers' Stata build code on a copy of the sandbox and read the logs.

    python3 -I sandbox/loop/dynamic.py <private clone>/replication <work folder> [paper ...]

What it does, per paper in PAPERS:

1. Unpacks the package's code into <work folder>/<paper>/ (outside this repository; the
   source is never committed) and copies the sandbox's Stata files next to it.
2. Changes path configuration only, mechanically: the literal Windows paths listed in
   PAPERS are replaced by the run folder, and backslashes become forward slashes (Stata
   on macOS takes a backslash as part of a file name). Every changed line is counted.
3. Runs each build script with `do <script>, nostop` under `set trace on`, inside a
   macOS sandbox profile that denies network access and writing outside the work
   folder, with a timeout. `nostop` makes Stata carry on after an error, so one run
   gives both the first failing line and every later error. Everything after the first
   failure in a script is unreliable, and is marked so.
4. Parses the log: which statements ran, which ended in an error and of what class, and
   how many rows each drop, keep, replace and duplicates statement touched.

Writes dynamic_statements.csv, dynamic_liveness.csv and dynamic_summary.json next to this
file. They hold file, line, the command's first word and Stata's own messages; no source.

Only Stata is run. SAS is not installed, so build code in SAS stays with the static
numbers of harness.py.
"""
import csv
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STATA = "/Applications/Stata/StataSE.app/Contents/MacOS/stata-se"
SB_STATA = os.path.join(HERE, "..", "out_stata")
TIMEOUT = 3600

# literal path replacements are applied longest first; {RUN} is the run folder, {DATA} the registers
PAPERS = {
    "andersen2020": {
        "zip": "openicpsr-118762-V1.zip", "root": "",
        "replace": [("F:\\data\\workdata\\703278\\RefinancingAER", "{RUN}"),
                    ("X:\\Rawdata\\703278\\", "{DATA}/")],
        "head": ("0_Main.do", r"^\s*do\s"),      # the master's own settings, up to its first `do`
        "preamble": [],
        "mkdir": [],
        "data": {"data": None},
        "scripts": ["1_Data.do"],
    },
    "jensen2025": {
        "zip": "openicpsr-201304-V1.zip", "root": "",
        "replace": [("F:\\Data\\Workdata\\707737\\Mathias & Alan\\replication_package\\set_globals.do",
                     "{RUN}/code/set_globals.do"),
                    ("F:\\Data\\Workdata\\707737\\Mathias & Alan\\replication_package", "{RUN}"),
                    ("X:\\Rawdata\\707737\\Grunddata", "{DATA}")],
        "head": None,
        "preamble": ['do "{RUN}/code/set_globals.do"'],
        "mkdir": ["intermediate", "output"],
        "data": {"data": None},
        "scripts": ["code/clean_%d_%s.do" % (i, n) for i, n in enumerate(
            ["parental_characteristics", "prison_sentence", "crime_charges", "cohabitation_with_parents",
             "foedreg_kode", "immigration_year", "children_marriage", "final"], 1)],
    },
    "bertheau2023": {
        "zip": "openicpsr-172381-V1.zip",
        "root": "NEW REPLICATION PACKAGE/01 - country-level runs/DENMARK_CODES/",
        "replace": [("D:\\Data\\workdata\\706695\\AntoineB\\JobDisplacement\\", "{RUN}/"),
                    ("D:\\Data\\workdata\\706695\\AntoineB\\JobDisplacement", "{RUN}"),
                    ("D:\\Data\\workdata\\706695\\OrganizedRawData\\", "{RUN}/src/"),
                    ("D:\\Data\\workdata\\706695\\OrganizedRawData", "{RUN}/src")],
        "head": None,
        "preamble": ['global home "{RUN}"', 'global programs "{RUN}/Programs_AERi/"',
                     'do "${programs}00_Global"'],
        "mkdir": ["Data", "tempData", "rawData", "Graphs", "Tables", "log", "tempGraph", "src/FIRM/RAW_STATA"],
        # the package's SAS steps for IDAN, IDAS and IND only convert each yearly register to Stata,
        # so the sandbox's Stata files stand in for their output; IDAP is read as Stata by the package
        "data": {"rawData": ["idan", "idas", "ind"], "src/IDAP/RAW_STATA": ["idap"], "src/FIRM/RAW_STATA": ["firm"]},
        "scripts": ["Programs_AERi/" + s + ".do" for s in [
            "00-Importdata_IDAN_IND_check", "00-Importdata_IDAP", "00-Importdata_IDAS_EstablishmentPanel",
            "01_aConstruction_Yearly_Panel_Worker", "01_bConstruction_Yearly_Panel_Esta",
            "02_Define_Masslayoffs", "03_Merge_WorkerPanel_EstaPanel",
            "04_aRestrictionTreatedControl_Baseline", "04_bRestrictionsTreatedControl_Control_Never_Treated",
            "04_cRestrictionsTreatedControl_DisplacedSameFirm", "05_aSelect_Control_Workers_1to1Matching",
            "06_a_Merge_Event_Study_with_AdditionalVar", "06_b_Final_dataset"]],
    },
}
NOT_RUN = {"humlum2025": "raw build is SAS (20 scripts load registers); SAS is not installed",
           "kleven2019": "raw build is SAS (2 scripts load registers); SAS is not installed"}

RC_CLASS = {601: "file not found", 111: "variable not found", 109: "type mismatch", 106: "type mismatch",
            107: "type mismatch", 459: "merge key not unique", 2000: "no observations"}
SHIMS = ["cls", "br", "browse", "edit"]
KEEP_BACKSLASH = re.compile(r"regex|esttab|estout|file write|\\\$|\\_|\\&|\\%", re.I)


def profile(work):
    return ('(version 1)\n(allow default)\n(deny network*)\n(deny file-write* (subpath "%s"))\n'
            '(allow file-write* (subpath "%s"))\n' % (os.path.expanduser("~"), os.path.realpath(work)))


def prepare(paper, cfg, repl_dir, work):
    run = os.path.join(work, paper)
    shutil.rmtree(run, ignore_errors=True)
    os.makedirs(run)
    with zipfile.ZipFile(os.path.join(repl_dir, cfg["zip"])) as z:
        for info in z.infolist():
            name = info.filename
            if info.is_dir() or not name.startswith(cfg["root"]) or ".." in name:
                continue
            rel = name[len(cfg["root"]):]
            if rel.lower().endswith((".dta", ".sas7bdat")) and info.file_size > 50e6:
                continue
            dest = os.path.join(run, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with z.open(info) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
    for d in cfg["mkdir"]:
        os.makedirs(os.path.join(run, d), exist_ok=True)
    data = None
    for sub, regs in cfg["data"].items():
        dest = os.path.join(run, sub)
        os.makedirs(dest, exist_ok=True)
        if regs is None:
            data = dest
        for f in sorted(glob.glob(os.path.join(SB_STATA, "*.dta"))):
            base = os.path.basename(f)
            if regs is None or re.sub(r"\d.*", "", base) in regs:
                shutil.copy(f, dest)
    data = data or os.path.join(run, list(cfg["data"])[0])
    fill = lambda s: s.replace("{RUN}", run).replace("{DATA}", data)
    changed = {"path": 0, "backslash": 0}
    for path in glob.glob(os.path.join(run, "**", "*.do"), recursive=True):
        text = open(path, encoding="latin-1").read()
        lines = []
        for line in text.split("\n"):
            new = line
            for old, to in sorted(cfg["replace"], key=lambda p: -len(p[0])):
                new = re.sub(re.escape(old), lambda m: fill(to), new, flags=re.I)
            if new != line:
                changed["path"] += 1
            if "\\" in new and not KEEP_BACKSLASH.search(new):
                new = new.replace("\\\\", "/").replace("\\", "/")
                changed["backslash"] += 1
            lines.append(new)
        open(path, "w", encoding="latin-1").write("\n".join(lines))
    wrap = ["set more off", "set linesize 255", 'cd "%s"' % run]
    for name in SHIMS:       # commands of the Stata window that do not exist in batch mode: make them do nothing
        wrap += ["capture program drop %s" % name, "program define %s\n\tsyntax [anything] [if] [in] [, *]\nend" % name]
    if cfg["head"]:
        name, stop = cfg["head"]
        head = []
        for line in open(os.path.join(run, name), encoding="latin-1").read().split("\n"):
            if re.search(stop, line):
                break
            head.append(line)
        open(os.path.join(run, "_head.do"), "w", encoding="latin-1").write("\n".join(head) + "\n")
        wrap.append("do _head.do")
    wrap += [fill(p) for p in cfg["preamble"]]
    for s in cfg["scripts"]:
        wrap += ["set trace on", "set tracedepth 1", 'display "@@SCRIPT %s"' % s,
                 'capture noisily do "%s", nostop' % s, "set trace off", 'cd "%s"' % run]
    wrap += ['display "@@DONE"']
    open(os.path.join(run, "_wrap.do"), "w").write("\n".join(wrap) + "\n")
    return run, changed


def execute(run, work):
    prof = os.path.join(work, "nonet.sb")
    open(prof, "w").write(profile(work))
    t0 = time.time()
    try:
        subprocess.run(["sandbox-exec", "-f", prof, STATA, "-b", "do", "_wrap.do"], cwd=run, timeout=TIMEOUT)
        timed_out = False
    except subprocess.TimeoutExpired:
        timed_out = True
    return time.time() - t0, timed_out


def norm(s):
    s = re.sub(r"\s//.*$", "", " " + s)          # trailing comment
    s = re.sub(r"/\*.*?\*/", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def statements(path):
    """Logical statements of a do-file, closing braces included: (first line number, normalised text)."""
    out, buf, start, in_block = [], "", None, False
    for n, raw in enumerate(open(path, encoding="latin-1").read().split("\n"), 1):
        line = raw
        if in_block:
            if "*/" not in line:
                continue
            line, in_block = line.split("*/", 1)[1], False
        line = re.sub(r"/\*.*?\*/", " ", line)
        if "/*" in line:
            line, in_block = line.split("/*", 1)[0], True
        if not buf and re.match(r"\s*\*", line):
            continue
        cont = bool(re.search(r"///.*$", line))
        line = re.sub(r"///.*$", "", line)
        line = re.sub(r"(^|\s)//.*$", "", line)
        if start is None and line.strip():
            start = n
        buf += " " + line
        if cont:
            continue
        text = norm(buf)
        if text:
            out.append((start, text))
        buf, start = "", None
    return out


def brace(text):
    t = norm(text)
    if t.startswith(("*", "//")):
        return 0
    return (1 if t.endswith("{") else 0) - (1 if t.startswith("}") else 0)


def block_ends(stmts):
    """For each statement that opens a block, the index of the statement that closes it."""
    ends, stack = {}, []
    for k, (_, t) in enumerate(stmts):
        if t.startswith("}") and stack:
            ends[stack.pop()] = k
        if t.endswith("{"):
            stack.append(k)
    for k in stack:
        ends[k] = len(stmts) - 1
    return ends


def countable(text):
    return not text.startswith("}")


def verb(text):
    words = re.sub(r"^(cap(ture)?|qui(etly)?|noi(sily)?|by\s[^:]*:|bys(ort)?\s[^:]*:)\s*", "", text.strip(), flags=re.I)
    m = re.match(r"[A-Za-z_]+", words)
    return m.group(0).lower() if m else ""


EFFECT = [(re.compile(r"\(([\d,]+) observations? deleted\)"), "deleted"),
          (re.compile(r"\(([\d,]+) real changes? made"), "changed"),
          (re.compile(r"\(([\d,]+) missing values? generated\)"), "missing generated"),
          (re.compile(r"\(([\d,]+) observations? (?:are|is) duplicates?\)"), "duplicates"),
          (re.compile(r"\(all observations deleted\)"), "deleted all")]


class Source:
    """One do-file's statements and where the log reader stands in it."""

    def __init__(self, path):
        self.stmts = statements(path)
        self.ends = block_ends(self.stmts)
        self.top = -1            # last statement matched outside any loop
        self.blocks = []         # open blocks being executed: [start, end], outermost first
        self.tptr = -1           # last statement matched inside the open blocks

    def find(self, text, lo, hi):
        for k in range(max(lo, 0), min(hi, len(self.stmts) - 1) + 1):
            if self.stmts[k][1] == text:
                return k
        return None

    def top_level(self, text):
        k = self.find(text, self.top + 1, len(self.stmts))
        if k is None:
            k = self.find(text, 0, self.top)
        if k is not None:
            self.top, self.blocks, self.tptr = k, [], k
            if k in self.ends:
                self.blocks, self.top = [[k, self.ends[k]]], self.ends[k]
        return k

    def traced(self, text):
        while self.blocks and self.tptr > self.blocks[-1][1]:
            self.blocks.pop()
        for start, end in reversed(self.blocks):
            k = self.find(text, self.tptr + 1, end)
            if k is None:
                k = self.find(text, start, self.tptr)          # the loop came round again
            if k is not None:
                while self.blocks and not (self.blocks[-1][0] <= k <= self.blocks[-1][1]):
                    self.blocks.pop()
                if k in self.ends and [k, self.ends[k]] not in self.blocks:
                    self.blocks.append([k, self.ends[k]])
                self.tptr = k
                return k
        return None


def parse(run, cfg):
    """Walk the log; return one record per executed statement of the package's own files."""
    log = open(os.path.join(run, "_wrap.log"), encoding="latin-1").read().split("\n")
    src = {}

    def source(rel):
        if rel not in src:
            path = os.path.join(run, rel)
            src[rel] = Source(path) if os.path.isfile(path) else None
        return src[rel]

    def resolve(name):
        name = name.strip().strip('"')
        for cand in (name, name + ".do"):
            full = cand if os.path.isabs(cand) else os.path.join(run, cand)
            if os.path.isfile(full):
                return os.path.relpath(os.path.realpath(full), os.path.realpath(run))
        base = os.path.basename(name)
        hits = glob.glob(os.path.join(run, "**", base), recursive=True) + \
            glob.glob(os.path.join(run, "**", base + ".do"), recursive=True)
        return os.path.relpath(hits[0], run) if hits else "<not found> " + base

    records, script, stack, cur = [], None, [], None
    depth = 0          # > 0 while Stata echoes the body of a loop or block it is still reading
    codes = lost = 0   # every r(N); line, and those no statement could take
    i = 0

    def open_record(k, text, traced):
        nonlocal cur
        file = stack[-1]
        cur = {"script": script, "file": file, "line": source(file).stmts[k][0] if k is not None else "",
               "verb": verb(text), "traced": int(traced), "rc": 0, "message": "", "expanded": "",
               "effects": [], "out": [], "header": k is not None and text.endswith("{"), "text": text, "seen": False}
        records.append(cur)

    while i < len(log):
        line = log[i]
        m = re.match(r"@@SCRIPT (.*)", line)
        if m:
            script, stack, cur, depth = m.group(1), [], None, 0
        elif line.startswith("@@DONE"):
            script = None
        elif depth > 0 and (line.startswith(".") or re.match(r"\s*\d+\.(\s|$)", line)):
            depth = max(0, depth + brace(re.sub(r"^(\.|\s*\d+\.)", "", line)))
        elif line.startswith(". ") or line == ".":
            text = line[2:]
            while i + 1 < len(log) and log[i + 1].startswith("> "):
                i += 1
                text = re.sub(r"///.*$", " ", text) + log[i][2:]
            text = norm(re.sub(r"///", " ", text))
            if script and text and not text.startswith(("*", "//")):
                if text.startswith("capture noisily do") and not stack:
                    stack.append(script)
                    cur = None
                elif stack:
                    S = source(stack[-1])
                    open_record(S.top_level(text) if S else None, text, False)
                    depth = max(0, brace(text))
                    d = re.match(r'(?:do|run)\s+("[^"]+"|[^,\s]+)', text, re.I)
                    if d and cur["verb"] in ("do", "run"):
                        stack.append(resolve(d.group(1)))
        elif re.match(r"\s+- ", line) and script and stack:
            text = norm(re.sub(r"^\s+- ", "", line))
            S = source(stack[-1])
            if text and not text.startswith(("}", "*", "//")) and S:
                if cur is not None and cur["header"] and not cur["traced"] and not cur["rc"] \
                        and cur["text"] == text and not cur["seen"]:
                    cur["seen"] = True
                    # the loop Stata has just read now starts: same statement
                else:
                    k = S.traced(text)
                    if k is not None:                  # lines that match nothing are Stata's own internals
                        open_record(k, text, True)
        elif re.match(r"\s+= ", line) and cur is not None:
            cur["expanded"] = norm(re.sub(r"^\s+= ", "", line))
        elif line.startswith("end of do-file"):
            if stack:
                stack.pop()
            cur = None
        else:
            r = re.match(r"r\((\d+)\);", line)
            if r and script:
                codes += 1
                if cur is None or cur["rc"]:
                    lost += 1
                else:
                    cur["rc"] = int(r.group(1))
                    out = cur["out"]
                    if cur["traced"] or cur["header"]:      # after an error Stata prints the rest of the loop, indented
                        cut = next((n for n, x in enumerate(out) if x.startswith("    ")), len(out))
                        out = out[:cut]
                    msgs = [x.strip() for x in out if x.strip() and not x.startswith(("> ", "    "))]
                    cur["message"] = (" | ".join(msgs[-2:]) if msgs and msgs[-1].startswith("(") else "".join(msgs[-1:]))[:200]
            elif cur is not None:
                cur["out"].append(line)
                for rx, kind in EFFECT:
                    e = rx.search(line)
                    if e:
                        cur["effects"].append((kind, int(e.group(1).replace(",", "")) if e.groups() else -1))
        i += 1
    stmts = {s: [x for x in source(s).stmts if countable(x[1])] for s in cfg["scripts"] if source(s)}
    return records, stmts, {"return_codes_in_log": codes, "return_codes_not_attached": lost}


def classify(rec, run):
    rc, msg = rec["rc"], rec["message"]
    if rc == 0:
        return ""
    if rc == 601:
        f = re.search(r"file(?:\(s\))? (.*?)(\.dta)? not found", msg)
        if not f:
            return "other"                       # for example "no Graph window open"
        path = f.group(1)
        if "srvfsenas1" in path or "Formater" in path:
            return "file not found: Statistics Denmark's format library"
        if re.search(r"/(data|rawData|src)/", path) and re.fullmatch(r"[A-Za-z_]+\d{4}(_\d+)?", os.path.basename(path)):
            return "file not found: register"
        return "file not found: made by the package or supplied with it"
    if rc == 199:
        return "other: command not installed"
    if rc == 111:
        if "no variables defined" in msg:
            return "no data in memory"
        if "ambiguous" in msg:
            return "other"
    return RC_CLASS.get(rc, "other")


def main():
    repl_dir, work = sys.argv[1], os.path.abspath(sys.argv[2])
    papers = sys.argv[3:] or list(PAPERS)
    os.makedirs(work, exist_ok=True)
    st_rows, lv_rows, summary = [], [], {}
    for paper in papers:
        cfg = PAPERS[paper]
        run, changed = prepare(paper, cfg, repl_dir, work)
        seconds, timed_out = execute(run, work)
        records, src, recon = parse(run, cfg)
        per_script = {}
        upstream = False
        for s in cfg["scripts"]:
            recs = [r for r in records if r["script"] == s]
            own = [r for r in recs if r["file"] == s and r["verb"] not in SHIMS]
            total = len(src.get(s, []))
            lines_run = {r["line"] for r in own if r["line"] != ""}
            lines_err = {r["line"] for r in own if r["line"] != "" and r["rc"]}
            first = next((r for r in recs if r["rc"]), None)
            before = set()
            for r in recs:
                if r["rc"]:
                    break
                if r["file"] == s and r["line"] != "":
                    before.add(r["line"])
            before = len(before)
            per_script[s] = {
                "statements": total, "statements_run": len(lines_run), "run_without_error": len(lines_run - lines_err),
                "executions": len(recs), "executions_unmapped": len([r for r in own if r["line"] == ""]),
                "errors": len([r for r in recs if r["rc"]]),
                "first_failure": None if first is None else {
                    "file": first["file"], "line": first["line"], "verb": first["verb"], "rc": first["rc"],
                    "class": classify(first, run), "message": first["message"].replace(run, "<run>")},
                "statements_before_first_failure": before,
            }
            failed = False
            for r in recs:
                cls = classify(r, run)
                if r["verb"] in SHIMS and not r["rc"]:
                    cls = "skipped: command of the Stata window"
                st_rows.append([paper, r["file"], r["line"], r["verb"], r["traced"], r["rc"], cls,
                                int(failed), int(upstream), r["message"].replace(run, "<run>")])
                for kind, n in r["effects"]:
                    if r["verb"] in ("drop", "keep", "replace", "duplicates", "recode", "merge", "destring"):
                        lv_rows.append([paper, r["file"], r["line"], r["verb"], kind, n, int(n != 0), int(failed)])
                failed = failed or bool(r["rc"])
            upstream = upstream or failed
        classes = {}
        for row in st_rows:
            if row[0] == paper and row[5]:
                classes[row[6]] = classes.get(row[6], 0) + 1
        tot = sum(v["statements"] for v in per_script.values())
        summary[paper] = {
            "ran": True, "seconds": round(seconds), "timed_out": timed_out,
            "lines_changed_for_paths": changed, "log_check": recon, "scripts": per_script,
            "statements": tot,
            "statements_run_without_error": sum(v["run_without_error"] for v in per_script.values()),
            "statements_before_first_failure": sum(v["statements_before_first_failure"] for v in per_script.values()),
            "errors_by_class": classes,
        }
        print(paper, json.dumps({k: v for k, v in summary[paper].items() if k != "scripts"}))
    for paper, why in NOT_RUN.items():
        if not sys.argv[3:]:
            summary[paper] = {"ran": False, "why": why}
    with open(os.path.join(HERE, "dynamic_statements.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["paper", "file", "line", "verb", "inside_loop", "rc", "error_class", "after_first_failure",
                    "earlier_script_failed", "stata_message"])
        w.writerows(st_rows)
    with open(os.path.join(HERE, "dynamic_liveness.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["paper", "file", "line", "verb", "effect", "rows", "alive", "after_first_failure"])
        w.writerows(lv_rows)
    json.dump(summary, open(os.path.join(HERE, "dynamic_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
