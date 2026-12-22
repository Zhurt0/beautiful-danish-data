"""Pack one build of the sandbox for download: eight zips by group of registers, a manifest and the checksums.

Reads a folder of CSV files (made by generate.py) and a folder of Stata files (made by export_stata.py) of the same build,
changes neither, and writes into an empty output folder:

    datamark-v<version>-<size>-<group>-<csv|stata>.zip     one per group and format; the folder inside has the same name
    manifest.json                                          what is in every zip (below)
    SHA256SUMS                                             check with: shasum -a 256 -c SHA256SUMS

Every CSV and every .dta is in exactly one group's zip, under its own name. With --all there is also one zip per format
that holds everything (group "all"), for people who want a single download; --only-all writes just those two.
Dates, order and permissions inside the zips are fixed, so the same input gives the same bytes (with the same Python and
zlib: another zlib may compress differently, and then the hashes of the zips differ although the files in them do not).

Run: python3 sandbox/package.py <csv folder> <stata folder> <output folder> [--all | --only-all] [--add] [--jobs 4]
         [--version V] [--seed S] [--base-url U] [--released D] [--commit C] [--licence L]

Version and seed are read from data/sandbox.json when that file describes a build with the same number of people;
otherwise they must be given. The number of people is counted in the BEF files. --add puts a second size of the same
version and seed beside the first, in the same folder and the same manifest.
Nothing is uploaded: --base-url only writes the address the zips will have (<U>/<name>) into the manifest.

It stops, and writes nothing that looks finished, when a file belongs to no group, when a register or a year exists in one
format only, when a CSV and its Stata file have different numbers of rows, or when a file changes while it is read.

THE MANIFEST, for a script or an agent that wants only what an exercise needs
-----------------------------------------------------------------------------
{
 "manifest_version": 1,
 "name": "Datamark", "version": "1.0.0", "seed": 20080101,
 "released", "commit", "licence", "doi":        null until known; never guessed
 "not_a_subset": true, "warning": "..."         the sizes are different people: never merge one with the other
 "sizes": {"100k": {"people_at_start": 100000,  people on 31 December of start_year (rows of the first BEF file)
                    "start_year": 2007,
                    "people_at_end": ..., "end_year": 2025,
                    "municipalities": {"start": {"101": 9735, ...}, "end": {...}}}},   people by municipality code
 "groups": {"income": {"what": "...", "registers": ["IND"], "requires": ["population"]}, ...},
 "registers": {"IND": {"group": "income",
                       "years": [2008, ...],
                       "one_file": false,       true: a single file holds all years, and "years" is the year in its name
                       "variables": ["PNR", ...],                  as in the CSV files; lower case in the Stata files
                       "not_every_year": {"LOENMV": [2008, ..., 2013], ...},       the years of a variable that some files lack
                       "files": {"csv":   {"2008": "IND200812.csv", ...},
                                 "stata": {"2008": "ind2008.dta", ...}}}, ...},
 "files": [{"name": "datamark-v1.0.0-100k-income-stata.zip",
            "size": "100k", "group": "income", "format": "stata",
            "registers": ["IND"],
            "bytes": ..., "sha256": "...",
            "url": "https://..." or null,       null: the zip lies beside the manifest
            "folder": "datamark-v1.0.0-100k-income-stata",         the folder inside the zip
            "contents": [{"file": "ind2008.dta", "register": "IND", "year": 2008,
                          "rows": ..., "bytes": ..., "sha256": "..."}, ...]}, ...]
}
In "contents", register and year are null for the lists and notes (kom, hfaudd_levels, variables, README), and rows is null
for the notes. Bytes and sha256 there are those of the unpacked file.

To read wages by education in 2015 in Stata: take the registers you need (IND, UDDA), look up their groups, add what those
groups require, and fetch the zips of that size and format. zips_for() below does it:

    m = json.load(open("manifest.json"))
    for z in zips_for(m, ["IND", "UDDA"], size="100k", fmt="stata"):
        print(z["name"], z["bytes"], z["sha256"], z["url"])        # population, income, education
"""
import argparse, csv, hashlib, json, os, re, struct, sys, zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GROUPS = {   # name: (what it holds, registers); every group but the first requires the first
    "population": ("Everyone living in the sandbox, deaths, and the lists of municipalities, education codes and variables", ["BEF", "DOD"]),
    "income": ("Income, taxes, transfers and wealth on 31 December", ["IND"]),
    "jobs": ("Jobs, workplaces, firms, labour-market status and unemployment", ["IDAN", "IDAP", "IDAS", "RAS", "AKM", "FIRM"]),
    "payroll": ("Monthly pay records", ["BFL"]),
    "education": ("Highest completed education and school grades", ["UDDA", "UDFK"]),
    "wealth": ("Pension wealth and mortgage loans", ["PENSFORM", "REAL"]),
    "health": ("Prescriptions and cancer", ["LMDB", "T_TUMOR"]),
    "crime": ("Reported offences, charges and decisions in criminal cases", ["KRAN", "KRSI", "KRAF", "KRKO"]),
}
BASE = "population"
GROUP_OF = {r: g for g, (_, regs) in GROUPS.items() for r in regs}
LISTS = {"csv": {"kom.csv", "hfaudd_levels.csv", "variables.csv", "planted_child_penalty.csv"}, "stata": {"kom.dta"}}   # not registers; they go with the population
NOTES = {"README.md", "README.txt"}
ONE_FILE = {"DOD", "T_TUMOR", "UDFK"}     # one file for all years, named after the last
EXT = {"csv": ".csv", "stata": ".dta"}
STAMP = (2026, 1, 1, 0, 0, 0)             # as in generate.py and export_stata.py
WARNING = "The sizes are different made-up people, and the quick version is not a part of the full one. Do not combine the two."
CHUNK = 1 << 20


def stop(why):
    sys.exit("package.py: " + why)


def size_tag(people):
    return f"{people // 1000}k" if people >= 1000 and people % 1000 == 0 else str(people)


def scan(folder, fmt):
    """The files of one format: a list of dictionaries with file, register, year and group, in a fixed order."""
    found = []
    for f in sorted(os.listdir(folder)):
        if f.startswith("."):             # the ._ files macOS keeps on an exFAT drive, .DS_Store
            continue
        entry = {"file": f, "path": os.path.join(folder, f), "register": None, "year": None, "group": BASE}
        m = re.fullmatch(r"([A-Za-z_]+?)(\d{4})(\d{2})?" + re.escape(EXT[fmt]), f)
        if m:
            entry["register"], entry["year"] = m.group(1).upper(), int(m.group(2))
            if entry["register"] not in GROUP_OF:
                stop(f"{f} belongs to no group; add the register {entry['register']} to GROUPS")
            entry["group"] = GROUP_OF[entry["register"]]
        elif f not in LISTS[fmt] and f not in NOTES:
            stop(f"{f} in {folder} is neither a register file nor a known list")
        found.append(entry)
    seen = Counter((e["register"], e["year"]) for e in found if e["register"])
    twice = [k for k, n in seen.items() if n > 1]
    if twice:
        stop(f"more than one {fmt} file for {twice}")
    for r in ONE_FILE:
        if sum(e["register"] == r for e in found) > 1:
            stop(f"{r} should be a single file")
    return found


def dta_rows(path):
    """The number of rows, from the header of a Stata file of version 118 or 119."""
    head = open(path, "rb").read(200)
    m = re.match(rb"<stata_dta><header><release>11[89]</release><byteorder>(LSF|MSF)</byteorder><K>", head)
    if not m:
        stop(f"{path} is not a Stata file of version 118")
    return struct.unpack(("<" if m.group(1) == b"LSF" else ">") + "Q", head[head.index(b"<N>") + 3:][:8])[0]


def readme(name, info, group, fmt, entries):
    regs = sorted({e["register"] for e in entries if e["register"]})
    what = "every register" if group == "all" else GROUPS[group][0]
    lines = [f"Datamark {info['version']}, {info['size']}: made-up data on {info['people']:,} people. Nobody in these files exists.", "",
             f"{name}.zip: {what[0].lower() + what[1:]}.", f"Registers: {', '.join(regs)}.", ""]
    if group not in ("all", BASE):
        lines += [f"To add age, sex, municipality or family, also fetch datamark-v{info['version']}-{info['size']}-{BASE}-{fmt}.zip.", ""]
    lines += [WARNING, "Results from these files say nothing about Denmark.", ""]
    return "\n".join(lines)


def make_zip(job):
    """Write one zip and return its entry in the manifest. Files are streamed, so memory does not grow with their size."""
    out, info, group, fmt, entries = job
    name = f"datamark-v{info['version']}-{info['size']}-{group}-{fmt}"
    part = os.path.join(out, name + ".zip.part")
    contents = []

    def member(file, size):
        z = zipfile.ZipInfo(f"{name}/{file}", date_time=STAMP)
        z.compress_type, z.create_system, z.external_attr, z.file_size = zipfile.ZIP_DEFLATED, 3, 0o644 << 16, size
        return z

    with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        text = readme(name, info, group, fmt, entries).encode()
        z.writestr(member("README.txt", len(text)), text, zipfile.ZIP_DEFLATED, 9)
        contents.append({"file": "README.txt", "register": None, "year": None, "rows": None, "bytes": len(text), "sha256": hashlib.sha256(text).hexdigest()})
        for e in entries:
            before = os.stat(e["path"])
            h, size, newlines, last = hashlib.sha256(), 0, 0, b"\n"
            item = member(e["file"], before.st_size)
            item._compresslevel = 9       # a ZipInfo made by hand does not take the level of the archive
            with open(e["path"], "rb") as src, z.open(item, "w") as dst:
                while block := src.read(CHUNK):
                    dst.write(block)
                    h.update(block)
                    size += len(block)
                    newlines += block.count(b"\n")
                    last = block[-1:]
            after = os.stat(e["path"])
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns) or size != before.st_size:
                raise RuntimeError(f"{e['path']} changed while it was read; is a build running?")
            if e["file"] in NOTES:
                rows = None
            elif fmt == "stata":
                rows = dta_rows(e["path"])
            else:
                rows = newlines + (last != b"\n") - 1     # one line per row and a header: generate.py writes no line breaks inside a value
            contents.append({"file": e["file"], "register": e["register"], "year": e["year"], "rows": rows, "bytes": size, "sha256": h.hexdigest()})
    return {"name": name + ".zip", "size": info["size"], "group": group, "format": fmt,
            "registers": sorted({e["register"] for e in entries if e["register"]}),
            "bytes": os.path.getsize(part), "sha256": sha256(part),
            "url": f"{info['base_url'].rstrip('/')}/{name}.zip" if info["base_url"] else None,
            "folder": name, "contents": contents}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while block := fh.read(CHUNK):
            h.update(block)
    return h.hexdigest()


def people(path):
    """Rows of a BEF file by municipality code."""
    with open(path, newline="", encoding="utf-8") as fh:
        return Counter(r["KOM"] for r in csv.DictReader(fh))


def registers_of(files):
    """The index of registers: group, years, variables and the name of each year's file in both formats."""
    variables = {}
    path = next((e["path"] for e in files["csv"] if e["file"] == "variables.csv"), None)
    if path is None:
        stop("the CSV folder has no variables.csv")
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            variables.setdefault(r["register"], []).append(r["variable"])
    index = {}
    for fmt, entries in files.items():
        for e in entries:
            if e["register"]:
                d = index.setdefault(e["register"], {"group": e["group"], "years": [], "one_file": e["register"] in ONE_FILE,
                                                     "variables": variables.get(e["register"], []),
                                                     "not_every_year": {}, "files": {f: {} for f in EXT}})
                d["files"][fmt][str(e["year"])] = e["file"]
    for r, d in index.items():
        if set(d["files"]["csv"]) != set(d["files"]["stata"]):
            stop(f"{r}: the CSV and the Stata folder do not have the same years: {sorted(set(d['files']['csv']) ^ set(d['files']['stata']))}")
        if not d["variables"]:
            stop(f"{r} is not in variables.csv")
        d["years"] = sorted(int(y) for y in d["files"]["csv"])
        years = {}                             # from the headers: variables.csv does not say when a variable starts
        for e in files["csv"]:
            if e["register"] == r:
                with open(e["path"], newline="", encoding="utf-8") as fh:
                    for v in next(csv.reader(fh)):
                        years.setdefault(v, []).append(e["year"])
        if set(years) != set(d["variables"]):
            stop(f"{r}: variables.csv and the files do not have the same variables: {sorted(set(years) ^ set(d['variables']))}")
        d["not_every_year"] = {v: years[v] for v in d["variables"] if len(years[v]) < len(d["years"])}
    gone = sorted(set(GROUP_OF) - set(index))
    if gone:
        stop(f"no files for {', '.join(gone)}")
    return dict(sorted(index.items()))


def zips_for(manifest, registers, size, fmt):
    """The entries of manifest["files"] to fetch for these registers, the groups they require included.
    A size that was packed only as one zip gives that zip."""
    groups = set()
    for r in registers:
        g = manifest["registers"][r.upper()]["group"]
        groups |= {g, *manifest["groups"][g]["requires"]}
    here = [z for z in manifest["files"] if z["size"] == size and z["format"] == fmt]
    found = [z for z in here if z["group"] in groups] or [z for z in here if z["group"] == "all"]
    if not found:
        raise KeyError(f"no {fmt} files of size {size} in this manifest")
    return found


def package(csv_dir, stata_dir, out, version=None, seed=None, all_in_one=False, groups=True, add=False, jobs=4, base_url=None, released=None, commit=None, licence=None):
    here = [os.path.realpath(d) for d in (csv_dir, stata_dir)]
    if os.path.realpath(out) in here:
        stop("the output folder must not be one of the input folders")
    files = {"csv": scan(csv_dir, "csv"), "stata": scan(stata_dir, "stata")}
    index = registers_of(files)
    bef = sorted((e for e in files["csv"] if e["register"] == "BEF"), key=lambda e: e["year"])
    start, end = people(bef[0]["path"]), people(bef[-1]["path"])
    n = sum(start.values())
    if version is None or seed is None:
        about = os.path.join(ROOT, "data", "sandbox.json")
        S = json.load(open(about, encoding="utf-8")) if os.path.exists(about) else {}
        if S.get("start") != n:
            stop(f"data/sandbox.json describes a build of {S.get('start')} people and these files have {n}: give --version and --seed")
        version, seed = version or S["version"], S["seed"] if seed is None else seed
    size = size_tag(n)
    head = {"manifest_version": 1, "name": "Datamark", "version": version, "seed": seed, "released": released, "commit": commit, "licence": licence,
            "doi": None, "not_a_subset": True, "warning": WARNING}
    old = {"sizes": {}, "files": []}
    os.makedirs(out, exist_ok=True)
    present = [f for f in os.listdir(out) if not f.startswith(".")]
    if add:
        old = json.load(open(os.path.join(out, "manifest.json"), encoding="utf-8"))
        differ = [k for k in head if old[k] != head[k]]
        if differ or old["registers"] != index:
            stop("--add: the manifest in the output folder differs in " + (", ".join(differ) or "its registers, years or variables"))
        if size in old["sizes"]:
            stop(f"--add: the size {size} is already there")
    elif present:
        stop(f"the output folder is not empty: {out}")

    info = {"version": version, "size": size, "people": n, "base_url": base_url}
    todo = []
    for fmt in EXT:
        entries = files[fmt]
        if fmt == "stata" and not any(e["file"] == "README.md" for e in entries):   # the description of the data belongs in both formats
            entries = entries + [e for e in files["csv"] if e["file"] == "README.md"]
        entries = [e for e in entries if e["file"] != "README.txt"]                  # each zip gets its own
        if groups:
            todo += [(out, info, g, fmt, [e for e in entries if e["group"] == g]) for g in GROUPS]
        if all_in_one:
            todo.append((out, info, "all", fmt, entries))
    try:
        with ProcessPoolExecutor(jobs) as pool:
            made = list(pool.map(make_zip, todo))
        rows = {}                              # a Stata folder left over from another build shows here
        for z in made:
            for c in z["contents"]:
                if c["register"]:
                    rows.setdefault((c["register"], c["year"]), set()).add(c["rows"])
        wrong = sorted(k for k, v in rows.items() if len(v) != 1)
        if wrong:
            stop(f"the CSV and Stata files have different numbers of rows, so they are not of one build: {wrong[:5]}")
    except BaseException:
        for f in os.listdir(out):
            if f.endswith(".zip.part") and not f.startswith("."):
                os.remove(os.path.join(out, f))
        raise
    for z in made:
        os.replace(os.path.join(out, z["name"] + ".part"), os.path.join(out, z["name"]))

    codes = lambda c: {k: c[k] for k in sorted(c)}
    sizes = {**old["sizes"], size: {"people_at_start": n, "start_year": bef[0]["year"], "people_at_end": sum(end.values()), "end_year": bef[-1]["year"],
                                    "municipalities": {"start": codes(start), "end": codes(end)}}}
    order = [*GROUPS, "all"]
    manifest = {**head, "sizes": dict(sorted(sizes.items(), key=lambda s: s[1]["people_at_start"])),
                "groups": {g: {"what": what, "registers": regs, "requires": [] if g == BASE else [BASE]} for g, (what, regs) in GROUPS.items()},
                "registers": index,
                "files": sorted(old["files"] + made, key=lambda z: (sizes[z["size"]]["people_at_start"], order.index(z["group"]), z["format"]))}
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    sums = {z["name"]: z["sha256"] for z in manifest["files"]}
    sums["manifest.json"] = sha256(os.path.join(out, "manifest.json"))
    with open(os.path.join(out, "SHA256SUMS"), "w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(f"{sums[f]}  {f}\n" for f in sorted(sums))
    return manifest


def main():
    a = argparse.ArgumentParser(description="Pack one build of the sandbox into zips by group of registers, with a manifest and checksums.")
    a.add_argument("csv_dir")
    a.add_argument("stata_dir")
    a.add_argument("out")
    which = a.add_mutually_exclusive_group()
    which.add_argument("--all", action="store_true", help="also one zip per format with everything")
    which.add_argument("--only-all", action="store_true", help="only the zips with everything")
    a.add_argument("--add", action="store_true", help="add this size to the manifest already in the output folder")
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--version")
    a.add_argument("--seed", type=int)
    for o in ("--base-url", "--released", "--commit", "--licence"):
        a.add_argument(o)
    o = a.parse_args()
    m = package(o.csv_dir, o.stata_dir, o.out, o.version, o.seed, o.all or o.only_all, not o.only_all, o.add, o.jobs, o.base_url, o.released, o.commit, o.licence)
    for z in m["files"]:
        print(f"{z['name']:58s} {len(z['contents']):4d} files {z['bytes'] / 1e6:8.1f} MB")
    print("written to", o.out)


if __name__ == "__main__":
    main()
