"""How does published replication code treat each variable the sandbox has?

Code written on the sandbox should run unchanged on Statistics Denmark's research machines. That only works if a variable
is text where real code treats it as text, a number where it is compared with numbers, a date where date functions are
applied, and if it takes the code values real code tests for. This script reads the replication packages (zip files,
never unpacked or run) and collects that evidence for every sandbox variable, plus how the code names the data files
and whether it writes variable names in lower case.

Run: python3 -I sandbox/conformance.py <folder with the zips> <replication_links.csv>
Writes sandbox/conformance.json; generate.py reads it to check its own types and values."""
import csv, json, os, re, sys, zipfile
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = (".do", ".ado", ".sas", ".r", ".rmd", ".py")
# variables to look at: everything the sandbox has, and the prescription variables papers use (for the register being added)
EXTRA = {"LMDB": ["ATC", "ATC1", "ATC2", "ATC3", "ATC4", "EKSD", "VOLUME", "APK", "PTP", "EKSP", "SEKTOR", "PACKSIZE", "VNR", "PATT", "RECU", "VOLTYPECODE", "IBGP", "DOSO", "INDO", "STRNUM"]}


def patterns(v):
    v = re.escape(v.lower())
    b = r"(?<![a-z0-9_.$`&])" + v + r"(?![a-z0-9_])"
    q = r"""["']"""
    return {
        "text_eq": re.compile(b + r"\s*(?:==|!=|~=|\^=|=|\beq\b|\bne\b|\bin\b)\s*\(?\s*" + q + r"([^\"'\n]{0,12})" + q + r"(?!d\b)"),
        "text_inlist": re.compile(r"inlist\(\s*" + b + r"\s*,\s*" + q + r"([^\"'\n]{0,12})" + q),
        "text_fn": re.compile(r"(?:substr|strpos|strlen|length|real|upper|lower|trim|regexm|ustrregexm|strmatch|index|compress|input|prxmatch|startsWith|grepl|nchar|as\.numeric)\(\s*" + b),
        "destring": re.compile(r"\bdestring\b[^\n]{0,80}" + b),
        "num_eq": re.compile(b + r"\s*(?:==|!=|~=|\^=|>=|<=|>|<|=|\beq\b|\bne\b|\bge\b|\ble\b|\bgt\b|\blt\b)\s*(-?\d+(?:\.\d+)?)(?![\"'a-z0-9])"),
        "num_inlist": re.compile(r"(?:inlist|inrange)\(\s*" + b + r"\s*,\s*(-?\d+)"),
        "num_in": re.compile(b + r"\s+in\s*\(\s*(-?\d+)"),
        "tostring": re.compile(r"(?:\btostring\b[^\n]{0,80}" + b + r"|\bstring\(\s*" + b + r"|\bput\(\s*" + b + ")"),
        "date_fn": re.compile(r"(?:year|month|day|yofd|mofd|qofd|quarter|week|doy|dow|yrdif|intck|datepart|dofc|format_date|as\.Date)\(\s*(?:[\"'][a-z]+[\"']\s*,\s*)?" + b),
        "date_cmp": re.compile(b + r"\s*(?:==|>=|<=|>|<|=)\s*(?:mdy\(|td\(|date\(|ymd\(|d\(|[\"']\d{1,2}[a-z]{3}\d{4}[\"']d)"),
        "date_fmt": re.compile(r"\bformat\b[^\n]{0,60}" + b + r"[^\n]{0,30}(?:%t[dc]|date9|ddmmyy|yymmdd)"),
    }


def main():
    folder, links = sys.argv[1], sys.argv[2]
    S = json.load(open(os.path.join(HERE, "..", "data", "sandbox.json")))["schema"]
    U = json.load(open(os.path.join(HERE, "usage.json")))
    regs = {r: [v[0] for v in d["vars"]] for r, d in S.items()}
    regs.update(EXTRA)
    paper = {r["package"]: r["paper"] for r in csv.DictReader(open(links)) if r["paper"]}
    names = sorted({v for vs in regs.values() for v in vs})
    pats = {v: patterns(v) for v in names}
    ev = {v: {k: Counter() for k in ("text", "number", "date", "destring", "tostring")} for v in names}
    lit = {v: {"text": Counter(), "number": Counter()} for v in names}
    files = {r: Counter() for r in regs}
    case = Counter()
    fpat = {r: re.compile(r"(?<![a-z0-9_])" + r.lower() + r"_?(?:((?:19|20)\d{2})(0[1-9]|1[0-2])?(?!\d)|([`$&{]))(\.dta|\.sas7bdat|\.csv|\.parquet)?") for r in regs}
    for z in sorted(os.listdir(folder)):
        if not z.endswith(".zip") or z not in paper:
            continue
        pid = paper[z]
        used = {v for vs in U["by_paper"].get(pid, {}).values() for v in vs}
        zf = zipfile.ZipFile(os.path.join(folder, z))
        seen = {v: set() for v in names}
        fseen = {r: set() for r in regs}
        for i in zf.infolist():
            ext = os.path.splitext(i.filename)[1].lower()
            if i.is_dir() or ext not in CODE or i.file_size > 3_000_000:
                continue
            try:
                raw = zf.read(i).decode("utf-8", "replace")
            except Exception:
                continue
            t = raw.lower()
            if ext in (".do", ".ado") and re.search(r"\bpnr\b", t):   # is the person number written in lower or upper case?
                case["lower" if len(re.findall(r"\bpnr\b", raw)) >= len(re.findall(r"\bPNR\b", raw)) else "upper"] += 1
            for r, fp in fpat.items():
                if r.lower() in t:
                    for m in fp.finditer(t):
                        fseen[r].add(("year+month" if m.group(2) else "year" if m.group(1) else "macro") + (" " + m.group(4) if m.group(4) else ""))
            for v in names:
                if v not in used or v.lower() not in t:
                    continue
                for k, p in pats[v].items():
                    for m in p.finditer(t):
                        kind = "text" if k.startswith("text") else "number" if k.startswith("num") else "date" if k.startswith("date") else k
                        seen[v].add(kind)
                        if k in ("text_eq", "text_inlist"):
                            lit[v]["text"][m.group(1).upper()] += 1
                        elif k in ("num_eq", "num_inlist", "num_in"):
                            lit[v]["number"][m.group(1)] += 1
        for v in names:
            for kind in seen[v]:
                ev[v][kind][pid] += 1
        for r in regs:
            for f in fseen[r]:
                files[r][f] += 1
    out = {"packages": sum(1 for z in os.listdir(folder) if z.endswith(".zip") and z in paper), "stata_case": dict(case), "files": {r: dict(c.most_common()) for r, c in files.items()}, "variables": {}}
    for r, vs in regs.items():
        for v in vs:
            e = ev[v]
            out["variables"].setdefault(v, {"registers": [], "text": len(e["text"]), "number": len(e["number"]), "date": len(e["date"]), "destring": len(e["destring"]),
                                            "tostring": len(e["tostring"]), "text_values": dict(lit[v]["text"].most_common(14)), "number_values": dict(lit[v]["number"].most_common(14))})
            out["variables"][v]["registers"].append(r)
    json.dump(out, open(os.path.join(HERE, "conformance.json"), "w"), ensure_ascii=False, indent=1)
    print("Stata files writing pnr in lower / upper case:", dict(case))
    for r, c in out["files"].items():
        print(f"  {r:<5} file names:", dict(list(c.items())[:6]))
    print(f"{'variable':<22}{'text':>5}{'num':>5}{'date':>5}{'destr':>6}{'tostr':>6}  values the code tests for")
    for v, d in out["variables"].items():
        if d["text"] + d["number"] + d["date"] + d["destring"] + d["tostring"] == 0:
            continue
        vals = ", ".join(f'"{k}"' for k in list(d["text_values"])[:7]) + (" | " if d["text_values"] and d["number_values"] else "") + ", ".join(list(d["number_values"])[:9])
        print(f"{v:<22}{d['text']:>5}{d['number']:>5}{d['date']:>5}{d['destring']:>6}{d['tostring']:>6}  {vals[:110]}")


if __name__ == "__main__":
    main()
