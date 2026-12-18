"""Which registers and variables does published replication code use?

Reads replication packages (zip files, never unpacked or run) and matches the words in their code against Statistics
Denmark's variable lists (sandbox/dst_variables.json). The packages themselves are kept elsewhere and are not public;
what this writes is a table of facts about the code: which paper's package loads which register and names which of its
variables. No code is copied.

Run: python3 -I sandbox/index_packages.py <folder with the zips> <replication_links.csv>
Writes sandbox/usage.json."""
import csv, json, os, re, sys, zipfile
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = (".do", ".ado", ".sas", ".r", ".rmd", ".py", ".m", ".jl")
# register variables whose names are also everyday words in code; counted only when nothing else is available
GENERIC = {"version", "type", "id", "start", "slut", "n", "year", "aar", "dato", "kode", "nr", "navn", "antal", "status", "kilde", "tid", "x", "y", "t",
           "i", "j", "k", "v", "a", "b", "c", "d", "e", "f", "g", "h", "m", "s", "p", "q", "r", "w", "z", "index", "time", "date", "month", "day", "age", "sex", "group",
           "level", "var", "value", "count", "sum", "mean", "min", "max", "first", "last", "obs", "data", "file", "name", "label", "format", "length", "sort", "by",
           "reg", "form", "for", "real", "total", "rate", "in", "if", "to", "on", "or", "and", "not", "end", "do", "use", "set", "run", "save", "keep", "drop", "merge"}


def main():
    folder, links = sys.argv[1], sys.argv[2]
    D = json.load(open(os.path.join(HERE, "dst_variables.json")))["registers"]
    paper = {r["package"]: r["paper"] for r in csv.DictReader(open(links)) if r["paper"]}
    regs = sorted(D, key=len, reverse=True)
    low = {r.lower(): r for r in regs}
    alt = "|".join(re.escape(r.lower()) for r in regs)
    # a register counts as used when its name is followed by a year or a macro, or sits in a statement that reads data
    named = re.compile(r"(?<![a-z0-9_])(" + alt + r")_?(?:(?:19|20)\d{2}|`|\$|&|\{)")
    read = re.compile(r"(?:\buse\b|\busing\b|\bmerge\b|\bset\b|\bfrom\b|read_sas|read_dta|read_parquet|fread|import\b|libname)[^\n;]{0,160}?(?<![a-z0-9_])(" + alt + r")(?![a-z_])")
    word = re.compile(r"[a-z_][a-z0-9_]*")
    in_regs = Counter(v[0] for r in D.values() for v in {x[0]: x for x in r["variables"]}.values())   # how many registers hold a variable name
    by_paper, lang = {}, {}
    for z in sorted(os.listdir(folder)):
        if not z.endswith(".zip") or z not in paper:
            continue
        words, used, dated, n_code = set(), Counter(), Counter(), Counter()
        zf = zipfile.ZipFile(os.path.join(folder, z))
        for i in zf.infolist():
            ext = os.path.splitext(i.filename)[1].lower()
            if i.is_dir() or ext not in CODE or i.file_size > 3_000_000:
                continue
            try:
                t = zf.read(i).decode("utf-8", "replace").lower()
            except Exception:
                continue
            n_code[ext] += 1
            words |= set(word.findall(t))
            for m in named.finditer(t):
                used[low[m.group(1)]] += 1
                dated[low[m.group(1)]] += 1
            for m in read.finditer(t):
                used[low[m.group(1)]] += 1
        found = {}
        for reg, n in used.items():
            vs = sorted({v[0] for v in D[reg]["variables"] if v[0].lower() in words and v[0].lower() not in GENERIC and len(v[0]) > 2})
            own = [v for v in vs if in_regs[v] <= 3]   # names that few registers share
            # counted when the register is named with a year or macro and at least one of its variables appears,
            # or when three or more of its own variables appear; a register name that is also a word is not enough
            if (dated[reg] and (own or (len(vs) >= 2 and len(reg) > 3))) or len(own) >= 3:
                found[reg] = vs
        by_paper[paper[z]] = found
        lang[paper[z]] = max(n_code, key=n_code.get).lstrip(".") if n_code else ""
    reg_papers, var_papers = defaultdict(list), defaultdict(Counter)
    for pid, found in by_paper.items():
        for reg, vs in found.items():
            reg_papers[reg].append(pid)
            for v in vs:
                var_papers[reg][v] += 1
    out = {"packages": len(by_paper), "with_register": sum(1 for f in by_paper.values() if f),
           "registers": {r: {"title": D[r]["title"], "papers": sorted(reg_papers[r]), "variables": dict(var_papers[r].most_common())}
                         for r in sorted(reg_papers, key=lambda r: -len(reg_papers[r]))},
           "by_paper": {p: by_paper[p] for p in sorted(by_paper)}, "language": lang}
    json.dump(out, open(os.path.join(HERE, "usage.json"), "w"), ensure_ascii=False, indent=1)
    print("packages:", out["packages"], "| naming at least one register:", out["with_register"], "| registers seen:", len(out["registers"]))
    for r, d in list(out["registers"].items())[:int(os.environ.get("TOP", "30"))]:
        print(f"  {r:<10} {len(d['papers']):>3} papers | {d['title'][:30]:<30} | {', '.join(f'{v} {n}' for v, n in list(d['variables'].items())[:int(os.environ.get('NV', '8'))])}")


if __name__ == "__main__":
    main()
