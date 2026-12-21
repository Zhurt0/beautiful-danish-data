"""Phase 0 of the improvement loop: what is in each replication package?

For every package: the languages of its code, and how many statements load a raw register file by name (bef2010,
ind`year', raw.idan&aar ...). A package whose code loads registers by name has build code that starts from the raw
registers; one that only opens its own intermediate files does not. Packages are zip files read in place, never
unpacked or run. Nothing from their source is written out, only counts.

Run: python3 -I sandbox/loop/scan_packages.py <folder with the zips> <replication_links.csv>
Writes sandbox/loop/packages.csv."""
import csv, json, os, re, sys, zipfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SB = os.path.dirname(HERE)
LANG = {".do": "stata", ".ado": "stata", ".sas": "sas", ".r": "r", ".rmd": "r", ".py": "python", ".m": "matlab", ".jl": "julia"}
# words that are register names and also ordinary words or commands; a load only counts for them with a year or macro attached
WEAK = {"OF", "REG", "FORM", "FOR", "IND", "DOD", "BOL", "REAL", "EJER", "LC", "DUR", "AKU", "BU", "SE", "FIRM", "FIRE", "KOM", "VAR", "UD", "TI", "ID"}


def main():
    folder, links = sys.argv[1], sys.argv[2]
    D = json.load(open(os.path.join(SB, "dst_variables.json")))["registers"]
    have = set(json.load(open(os.path.join(SB, "..", "data", "sandbox.json")))["schema"])
    paper = {r["package"]: r["paper"] for r in csv.DictReader(open(links)) if r["paper"]}
    regs = sorted(D, key=len, reverse=True)
    low = {r.lower(): r for r in regs}
    alt = "|".join(re.escape(r.lower()) for r in regs)
    # a register name with a year or a macro attached, inside a statement that reads data
    load = re.compile(r"(?:^|[\s;(])(?:use|using|merge|append|joinby|set|from|join|read_sas|read_dta|read_stata|haven::read_\w+|fread|import\s+\w+)\b[^\n;]{0,200}?"
                      r"(?<![a-z0-9_])(" + alt + r")_?((?:19|20)\d{2}(?:\d{2})?|`[a-z_0-9]+'|\$\{?[a-z_0-9]+\}?|&[a-z_0-9]+\.?)", re.M)
    rows = []
    for z in sorted(os.listdir(folder)):
        if not z.endswith(".zip") or z not in paper:
            continue
        zf = zipfile.ZipFile(os.path.join(folder, z))
        files, lines, loads, years, load_files = Counter(), Counter(), Counter(), set(), 0
        for i in zf.infolist():
            ext = os.path.splitext(i.filename)[1].lower()
            if i.is_dir() or ext not in LANG or i.file_size > 3_000_000:
                continue
            t = zf.read(i).decode("utf-8", "replace")
            files[LANG[ext]] += 1
            lines[LANG[ext]] += t.count("\n") + 1
            hit = False
            for m in load.finditer(t.lower()):
                reg = low[m.group(1)]
                if reg in WEAK and not re.match(r"(?:19|20)\d{2}", m.group(2)) and reg not in have:
                    continue
                loads[reg] += 1
                hit = True
                if m.group(2)[:2] in ("19", "20"):
                    years.add(int(m.group(2)[:4]))
            load_files += hit
        n = sum(loads.values())
        mine = sorted(r for r in loads if r in have)
        other = sorted(r for r in loads if r not in have)
        rows.append({"paper": paper[z], "package": z, "main_language": max(lines, key=lines.get) if lines else "", "code_files": sum(files.values()), "code_lines": sum(lines.values()),
                     "stata_lines": lines["stata"], "sas_lines": lines["sas"], "r_lines": lines["r"], "other_lines": lines["python"] + lines["matlab"] + lines["julia"],
                     "raw_loads": n, "files_with_raw_loads": load_files, "registers_loaded": len(loads), "sandbox_registers": " ".join(mine), "other_registers": " ".join(other),
                     "sandbox_share_of_loads": round(sum(loads[r] for r in mine) / n, 2) if n else "", "first_year": min(years) if years else "", "last_year": max(years) if years else "",
                     "raw_build": "yes" if n >= 3 and len(loads) >= 2 else "some" if n else "no"})
    with open(os.path.join(HERE, "packages.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["paper"]))
    c = Counter(r["raw_build"] for r in rows)
    print(len(rows), "packages | raw-register build code:", dict(c), "| main language:", dict(Counter(r["main_language"] for r in rows)))


if __name__ == "__main__":
    main()
