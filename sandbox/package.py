"""Pack one build of the sandbox for download: twelve zips by group of registers, a manifest and the checksums.

Reads a folder of CSV files (made by generate.py) and a folder of Stata files (made by export_stata.py) of the same build,
changes neither, and writes into an empty output folder:

    datamark-v<version>-<size>-<group>-<csv|stata>.zip     one per group and format; the folder inside has the same name
    datamark-v<version>-<size>-dashboard.csv               the yearly rates behind the charts of the page
    datamark-v<version>-<size>-answer-key.csv              only if an effect is planted: per mother and year, her wages with and without it
    datamark-v<version>-<size>-planted_child_penalty.csv   only if an effect is planted: the same summed up by years since the first child
    datamark-v<version>-tools.zip                          from 1.1, one for all sizes: the stacking scripts, the SAS program, the older names and the files under them (COMMON below)
    datamark-v<version>-education-tables.zip               from 1.1, one for all sizes: the education codes, made by education_tables.py (needs pandas)
    manifest.json                                          what is in every zip (below)
    SHA256SUMS                                             check with: shasum -a 256 -c SHA256SUMS

The answer key and its table are never inside a zip: who downloads the registers does not get the answer with them. A build
that is not planted as its size normally is (generate.py, DATAMARK_PLANT) has "-planted" or "-not-planted" after the size
in every name. No file may be larger than 2 GB, the limit of a GitHub release.
Every CSV and every .dta is in exactly one group's zip, under its own name. With --all there is also one zip per format
that holds everything (group "all"), for people who want a single download; --only-all writes just those two. Everything but
the groups in APART, each always a zip of its own: the health insurance register is half as large as all others together, and the bank accounts are large and not for every use.
Dates, order and permissions inside the zips are fixed, so the same input gives the same bytes (with the same Python and
zlib: another zlib may compress differently, and then the hashes of the zips differ although the files in them do not).

Run: python3 sandbox/package.py <csv folder> <stata folder> <output folder> [--all | --only-all] [--add] [--jobs 4]
         [--meta M] [--extras F] [--version V] [--seed S] [--base-url U] [--released D] [--commit C] [--licence L]

Version, seed and the number of people come from the build's own sandbox.json, which generate.py writes last: --meta, or
<csv folder>/../../data/sandbox.json (for sandbox/out that is the repository's data/sandbox.json). Without that file there
is no finished build and nothing is packed. --version and --seed are only checked against it. --add puts a second size of
the same version and seed beside the first, in the same folder and the same manifest, after checking that every zip the
manifest already lists is there with its size and SHA-256.
python3 sandbox/package.py --page-copy <output folder>/manifest.json   writes the short copy the page reads, data/datamark-manifest-<version>.json.
Nothing is uploaded: --base-url only writes the address the zips will have (<U>/<name>) into the manifest.

It stops, and writes nothing that looks finished, when
  - the CSV folder is not the build sandbox.json describes: another number of people in the first BEF file, another number
    of register files, a list (kom, hfaudd_levels, variables, README) missing, a year missing inside a register;
  - the Stata folder was not made from these CSVs: export_stata.py leaves stata_of.json there with the SHA-256 of every
    CSV it read, and each must be the hash of the CSV packed here; a .dta is cut short, or its variables are not the
    lower-cased header of its CSV, or its rows are not the CSV's;
  - a file belongs to no group, a register or a year exists in one format only, or a file changes while it is read.
Zips, manifest and SHA256SUMS are written under other names and renamed at the end, SHA256SUMS last.

THE MANIFEST, for a script or an agent that wants only what an exercise needs
-----------------------------------------------------------------------------
{
 "manifest_version": 1,
 "name": "Datamark", "version": "1.0.0", "seed": 20080101,
 "released", "commit", "licence", "doi":        null until known; never guessed
 "not_a_subset": true, "warning": "..."         the sizes are different people: never merge one with the other
 "sizes": {"100k": {"name": "Datamark", "label": "...",         the data label of the Stata files: version, size, planted or not
                    "is_planted": true, "plant_note": "...",
                    "planted": [{"id", "citation", "doi", "statistic", "page", "parameter", "value", "target"}, ...],     [] if nothing is
                    "people_at_start": 100000,  people on 31 December of start_year (rows of the first BEF file)
                    "start_year": 2007,
                    "people_at_end": ..., "end_year": 2025,
                    "covers": {"DOD": {"variable": "DODDATO", "first": "2008-01-02", "last": "2025-12-30"}, ...},
                                                the registers kept as one file: the smallest and largest value of the
                                                variable that dates a row (SKOLEAAR for UDFK), since "years" is only a name;
                                                IEPE has no such variable and is not listed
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
                          "rows": ..., "bytes": ..., "sha256": "..."}, ...]}, ...],
 "other_files": [{"name": "datamark-v1.0.0-100k-dashboard.csv", "size": "100k", "what": "...", "bytes", "sha256", "url"}, ...]     not zips
 "common_files": [{"name": "datamark-v1.1.0-tools.zip", "what": "...", "bytes", "sha256", "url", "folder",     from 1.1: zips that belong to every size and
                   "contents": [{"file": "datamark_stack.do", "bytes", "sha256"}, ...]}, ...]                  hold no data on people
}
Each zip has a note of its own, README-<name of the zip>.txt, which says the version: unpacked into one folder, the notes of
several zips do not overwrite each other. The names of the CSV files are the same in every size.
In "contents", register and year are null for the lists and notes (kom, hfaudd_levels, variables, diag99_icd10, README), and rows is null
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
    "population": ("Everyone living in the sandbox, their addresses and moves, children and their parents, children in day care and placed in care, origin, deaths, and the lists of municipalities, education codes and variables", ["BEF", "DOD", "FTBARN", "IEPE", "BEFADR", "BEFBOP", "FLYT", "FTDB", "DAGI", "BUA"]),
    "income": ("Income, taxes, transfers and wealth on 31 December, of persons and of families, and the tax deduction for work in the home", ["IND", "FAIK", "INDSLUT"]),
    "jobs": ("Jobs, workplaces, firms, labour-market status and unemployment", ["IDAN", "IDAP", "IDAS", "RAS", "AKM", "FIRM"]),
    "payroll": ("Monthly pay records", ["BFL"]),
    "earnings": ("The pay statistics by job, the key from person to firm, and DREAM's months of work, without its weeks", ["LON", "LONN", "FIDA", "DREAM"]),
    "education": ("Highest completed education, grades in primary and upper secondary school, and courses for adults", ["UDDA", "UDFK", "UDG", "UDGK", "VEUV"]),
    "wealth": ("Pension wealth, contributions to pensions, mortgage loans, cars, the housing census of 2008, owners of homes, valuations, sales, and real estate and co-operative homes in people's wealth", ["PENSFORM", "INPI", "REAL", "DMRB", "FORMBIL", "BOL", "EJER", "EJVK", "EJSA", "FORMEJER", "FORMAND"]),
    "health": ("Prescriptions, cancer, causes of death, contacts with hospitals, psychiatry and births", ["LMDB", "T_TUMOR", "DODSAASG", "LPR_ADM", "LPR_DIAG", "LPR_BES", "SYIN", "SYHB", "PSYK_ADM", "PSYK_DIAG", "PSYK_PERS", "MFR", "MFR_NYFOEDTE"]),
    "health-insurance": ("Services of general practitioners, specialists, dentists, physiotherapists, psychologists and others that the public health insurance pays for", ["SSSY"]),
    "bank-accounts": ("People's accounts in banks: loans and deposits, as banks report them to the tax agency. They only split the debt, deposits and interest of IND: not for studies of interest rates, arrears or changes of bank", ["RAW_URTE_PERS", "RAW_IRTE_PERS"]),
    "crime": ("Reported offences, their victims, charges and decisions in criminal cases, and arrests, custody and prison terms", ["KRAN", "KRSI", "KRAF", "KRKO", "KROF", "KRIN"]),
    "trade": ("What firms trade, earn, buy, sell, own and research: foreign trade in goods, accounts, purchases and sales in the VAT returns, owners abroad and affiliates abroad, the goods that manufacturers sell and buy, and the survey of research", ["UHDI", "UH_VARER", "FIRE", "FIKS", "MOMS", "FATI", "IFATS", "OFATS", "VARS", "VARK", "FUI", "FUI_FORSK"]),
}
_POPULATION_1_0 = "Everyone living in the sandbox, deaths, and the lists of municipalities, education codes and variables"
_POPULATION_1_1 = "Everyone living in the sandbox, children and their parents, origin, deaths, and the lists of municipalities, education codes and variables"
ADDED = {"DODSAASG": ((1, 1), "Prescriptions and cancer"), "FTBARN": ((1, 1), _POPULATION_1_0), "IEPE": ((1, 1), _POPULATION_1_0),
         **{r: ((1, 2), "Prescriptions, cancer and causes of death") for r in ("LPR_ADM", "LPR_DIAG", "LPR_BES", "SYIN", "SYHB", "PSYK_ADM", "PSYK_DIAG", "PSYK_PERS", "MFR", "MFR_NYFOEDTE")}, "SSSY": ((1, 2), None),
         **{r: ((1, 2), _POPULATION_1_1) for r in ("BEFADR", "BEFBOP", "FLYT", "FTDB", "DAGI", "BUA")}, **{r: ((1, 2), "Income, taxes, transfers and wealth on 31 December") for r in ("FAIK", "INDSLUT")},
         **{r: ((1, 2), "Pension wealth and mortgage loans") for r in ("INPI", "DMRB", "FORMBIL", "BOL", "EJER", "EJVK", "EJSA", "FORMEJER", "FORMAND")},
         **{r: ((1, 2), "Highest completed education and school grades") for r in ("UDG", "UDGK", "VEUV")},
         **{r: ((1, 2), "Reported offences, charges and decisions in criminal cases") for r in ("KROF", "KRIN")},
         **{r: ((1, 2), None) for r in ("LON", "LONN", "FIDA", "DREAM", "UHDI", "UH_VARER", "FIRE", "FIKS", "MOMS", "FATI", "IFATS", "OFATS", "VARS", "VARK", "FUI", "FUI_FORSK", "RAW_URTE_PERS", "RAW_IRTE_PERS")}}   # registers that came after 1.0: (first version, what their group holds without them; None: there is no such group)
APART = {"health-insurance", "bank-accounts"}   # groups that are left out of the zip "all" and packed beside it
COMMON = {   # from 1.1: zips without people in them, the same for every size: (first version, what they hold)
    "tools": ((1, 1), "Scripts that stack the yearly files in Stata and R, a program that reads the CSV files into SAS (not run in SAS), a list of the names older code uses, and programs that write the files under those names in Stata, R and SAS (the last not run in SAS), and foreign trade by year under its older name in Stata and R"),
    "education-tables": ((1, 1), "Lookup tables for the Danish education codes: titles, levels, fields and months of schooling, for all codes. Source: Statistics Denmark, own processing"),
}
TOOLS = ("datamark_stack.do", "datamark_stack.R", "datamark_import.sas", "make_sas_import.py", "older_names.csv",     # in sandbox/tools
         "datamark_old_names.do", "datamark_old_names.R", "datamark_old_names.sas", "old_files.csv", "old_columns.csv", "psoc_to_pstill.csv",
         "uhdi_from_uh_varer.do", "uhdi_from_uh_varer.R")
BASE = "population"
GROUP_OF = {r: g for g, (_, regs) in GROUPS.items() for r in regs}
LISTS = {"csv": {"kom.csv", "hfaudd_levels.csv", "variables.csv", "diag99_icd10.csv"}, "stata": {"kom.dta", "hfaudd_levels.dta", "variables.dta", "diag99_icd10.dta"}}   # not registers; they go with the population
LIST_OF = {"diag99_icd10": "SYIN"}        # but this one goes with the group of its register, and a build without that register has none
NOTES = {"README.md", "README.txt"}
TRUTH = "planted_child_penalty.csv"       # what is planted, by years since the first child: a file of its own, in no zip
LIMIT = 2 * 10 ** 9                       # bytes; a file of a GitHub release must stay under 2 GiB
NEEDED = {"csv": {"kom.csv", "hfaudd_levels.csv", "variables.csv", "README.md"}, "stata": {"kom.dta", "hfaudd_levels.dta", "variables.dta"}}   # a build without them is not whole
MARK = "stata_of.json"                    # export_stata.py: the CSVs the Stata folder was made of; read, not packed
ONE_FILE = {"DOD": "DODDATO", "T_TUMOR": "D_DIAGNOSEDATO", "UDFK": "SKOLEAAR", "DODSAASG": "D_STATDATO", "FTBARN": "FOED_DAG", "IEPE": None, "BEFADR": "ADR_VFRA", "BEFBOP": "BOP_VFRA", "FTDB": "FODTDATO", "BUA": "SAG_VFRA", "EJSA": "OVERTAG_DATO", "UDG": "KARAKTER_UDD_VTIL", "UDGK": "BEVISAAR", "VEUV": "KURSIST_VFRA", "PSYK_ADM": "D_UDDTO", "PSYK_DIAG": None, "PSYK_PERS": "D_AMBDTO", "MFR_NYFOEDTE": "FOEDSELSDATO_BARN", "DREAM": None}     # one file for all years, named after the last: the variable that dates a row (None: no row has a date)
EXT = {"csv": ".csv", "stata": ".dta"}
STAMP = (2026, 1, 1, 0, 0, 0)             # as in generate.py and export_stata.py
WARNING = "The sizes are different made-up people, and the quick version is not a part of the full one. Do not combine the two."
CHUNK = 1 << 20


def stop(why):
    sys.exit("package.py: " + why)


def size_tag(people):
    return f"{people // 1000}k" if people >= 1000 and people % 1000 == 0 else str(people)


def number(version):
    return tuple(int(x) for x in version.split("-")[0].split(".")[:2])


def groups_in(version):
    """GROUPS as they are in a version ("1.0.0", "1.1.0-dev"), so that a build of an earlier one can still be packed."""
    now = number(version)
    out = {}
    for g, (what, regs) in GROUPS.items():
        later = [r for r in regs if r in ADDED and now < ADDED[r][0]]
        if len(later) < len(regs):
            out[g] = (ADDED[later[0]][1] if later else what, [r for r in regs if r not in later])
    return out


def scan(folder, fmt):
    """The files of one format: a list of dictionaries with file, register, year and group, in a fixed order."""
    found = []
    for f in sorted(os.listdir(folder)):
        if f.startswith(".") or f == (MARK if fmt == "stata" else TRUTH):   # the ._ files macOS keeps on an exFAT drive, .DS_Store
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
        elif os.path.splitext(f)[0] in LIST_OF:
            entry["group"] = GROUP_OF[LIST_OF[os.path.splitext(f)[0]]]
        found.append(entry)
    seen = Counter((e["register"], e["year"]) for e in found if e["register"])
    twice = [k for k, n in seen.items() if n > 1]
    if twice:
        stop(f"more than one {fmt} file for {twice}")
    for r in ONE_FILE:
        if sum(e["register"] == r for e in found) > 1:
            stop(f"{r} should be a single file")
    gone = sorted((NEEDED[fmt] | {f + EXT[fmt] for f, r in LIST_OF.items() if any(e["register"] == r for e in found)}) - {e["file"] for e in found})
    if gone:
        stop(f"{folder} has no {', '.join(gone)}: not a whole build")
    return found


def dta_head(path):
    """Rows and variable names of a Stata file of version 118 or 119, from its header and its map; stops if the file is
    not as long as its own map says or does not end as a Stata file does (a file cut short, or half written)."""
    def bad(why):
        stop(f"{path} is not a whole Stata file of version 118: {why}")
    with open(path, "rb") as fh:
        head = fh.read(4096)
        m = re.match(rb"<stata_dta><header><release>11([89])</release><byteorder>(LSF|MSF)</byteorder><K>", head)
        if not m:
            bad("the header is not one")
        order, wide = "<" if m.group(2) == b"LSF" else ">", m.group(1) == b"9"
        at = m.end()
        k = struct.unpack(order + ("I" if wide else "H"), head[at:at + (4 if wide else 2)])[0]
        n_at, map_at = head.find(b"</K><N>", at), head.find(b"<map>", at)
        if n_at < 0 or map_at < 0 or len(head) < map_at + 5 + 14 * 8:
            bad("no row count or no map")
        rows = struct.unpack(order + "Q", head[n_at + 7:n_at + 15])[0]
        where = struct.unpack(order + "14Q", head[map_at + 5:map_at + 5 + 14 * 8])
        size = os.path.getsize(path)
        if where[13] != size:
            bad(f"{size} bytes on disk, {where[13]} by its own map")
        fh.seek(where[12])
        if fh.read() != b"</stata_dta>":
            bad("it does not end with </stata_dta>")
        fh.seek(where[3])
        if fh.read(10) != b"<varnames>":
            bad("no variable names where the map points")
        width = 129
        names = [fh.read(width).split(b"\0", 1)[0].decode("utf-8") for _ in range(k)]
    return rows, names


def dta_rows(path):
    return dta_head(path)[0]


def header(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return next(csv.reader(fh))


def span(path, variable):
    """The smallest and the largest value of one variable of a CSV, empty values left out."""
    lo = hi = None
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            v = r[variable]
            if v:
                lo, hi = v if lo is None or v < lo else lo, v if hi is None or v > hi else hi
    return {"variable": variable, "first": lo, "last": hi}


def readme(name, info, group, fmt, entries):
    regs = sorted({e["register"] for e in entries if e["register"]})
    apart = sorted(APART & set(info["groups"]))
    what = "every register" + (f" but those of {', '.join(apart)}, which has a zip of its own" if apart else "") if group == "all" else info["groups"][group][0]
    lines = [f"{info['name']} {info['version']}, {info['size']}: made-up data on {info['people']:,} people. Nobody in these files exists.", info["plant_note"], "",
             f"{name}.zip: {what[0].lower() + what[1:]}.", f"Registers: {', '.join(regs)}.", ""]
    if group not in ("all", BASE):
        lines += [f"Also fetch {info['stem']}-{BASE}-{fmt}.zip. It has README.md and variables.csv: what the columns mean, how to join the files, what these data must",
                  "not be used for, and the known errors. And it has age, sex, municipality and family.", ""]
    if fmt == "csv":
        lines += ["The CSV files do not say which version they are, and their names are the same in every version: keep this note beside them.", ""]
    lines += [WARNING, "Results from these files say nothing about Denmark.", ""]
    return "\n".join(lines)


def make_zip(job):
    """Write one zip and return its entry in the manifest. Files are streamed, so memory does not grow with their size."""
    out, info, group, fmt, entries = job
    name = f"{info['stem']}-{group}-{fmt}"
    part = os.path.join(out, name + ".zip.part")
    contents = []

    def member(file, size):
        z = zipfile.ZipInfo(f"{name}/{file}", date_time=STAMP)
        z.compress_type, z.create_system, z.external_attr, z.file_size = zipfile.ZIP_DEFLATED, 3, 0o644 << 16, size
        return z

    with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        text = readme(name, info, group, fmt, entries).encode()
        note = f"README-{name}.txt"            # a name of its own, so that the notes of several zips can lie in one folder
        z.writestr(member(note, len(text)), text, zipfile.ZIP_DEFLATED, 9)
        contents.append({"file": note, "register": None, "year": None, "rows": None, "bytes": len(text), "sha256": hashlib.sha256(text).hexdigest()})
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


def common(version, out, base_url, index):
    """The zips that belong to every size (COMMON), and their manifest entries; none before 1.1."""
    import shutil, tempfile
    made = []
    for tag, (since, what) in COMMON.items():
        if number(version) < since:
            continue
        name = f"datamark-v{version}-{tag}"
        lines = [f"Datamark {version}: {what[0].lower() + what[1:]}.", "The same for every size of this version. Nobody's data is in it.", ""]
        work = tempfile.mkdtemp(prefix="datamark-")
        try:
            if tag == "tools":
                files = [(f, os.path.join(HERE, "tools", f)) for f in TOOLS]
                lines += ["Each script says at its top how to run it. The SAS program is marked NOT RUN IN SAS: it was compared with the CSV files by a program, no more.",
                          "older_names.csv: names in older code, what Statistics Denmark calls them today, and where that is written.",
                          "datamark_old_names: writes the files that older code opens (indh, idapall, fam ...). old_columns.csv says for every column whether it is documented or guessed.", ""]
                program = open(files[2][1], encoding="ascii").read()
                fits = {tuple(v.split()[0] for v in re.findall(r"(\w+(?: \$)?)", body)) for body in re.findall(r"\n  input ([^;]*);", program)}
                stale = [r for r, d in index.items() if any(tuple(v for v in d["variables"] if y in d["not_every_year"].get(v, d["years"])) not in fits for y in d["years"])]
                if stale:                  # said, not stopped: check_sas_import.py is the test
                    print(f"NOTE: tools/datamark_import.sas does not fit the files of {', '.join(stale)}; run tools/make_sas_import.py on this build before a release")
            else:
                import education_tables
                education_tables.build(work)
                files = [("education_tables.py", os.path.join(HERE, "education_tables.py")), ("education_formats.sas", os.path.join(work, "education_formats.sas"))]
                files += [("sources.json", os.path.join(HERE, "education", "sources.json"))]
                files += [(f"{d}/{f}", os.path.join(work, d, f)) for d in ("csv", "stata") for f in sorted(os.listdir(os.path.join(work, d))) if not f.startswith(".")]
                lines += ["Start with audd_klassifikation: one row per education code (AUDD), to merge on HFAUDD in UDDA. The top of education_tables.py explains every file,",
                          "what we set by hand (the seven rows with MARK = 1; one state of 2015 for the older tables of all years) and what is not verified.",
                          "Source: Statistics Denmark, https://www.dst.dk/da/Statistik/dokumentation/metode/uddannelsesregistret; the day and the addresses are in sources.json.", ""]
            text = "\n".join(lines).encode()
            contents = []
            with zipfile.ZipFile(os.path.join(out, name + ".zip.part"), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for file, path in [(f"README-{name}.txt", None), *files]:
                    data = text if path is None else open(path, "rb").read()
                    item = zipfile.ZipInfo(f"{name}/{file}", date_time=STAMP)
                    item.compress_type, item.create_system, item.external_attr = zipfile.ZIP_DEFLATED, 3, 0o644 << 16
                    z.writestr(item, data, zipfile.ZIP_DEFLATED, 9)
                    contents.append({"file": file, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        finally:
            shutil.rmtree(work, ignore_errors=True)      # an exFAT drive drops its ._ files by itself, and rmtree then misses them
        part = os.path.join(out, name + ".zip.part")
        made.append({"name": name + ".zip", "what": what, "bytes": os.path.getsize(part), "sha256": sha256(part),
                     "url": f"{base_url.rstrip('/')}/{name}.zip" if base_url else None, "folder": name, "contents": contents})
    return made


def loose(S, about, csv_dir, extras, info, out):
    """The files that are no register and lie beside the zips: copies under their public names, and their manifest entries."""
    import shutil
    work = extras or os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(about))), "files", "sandbox")
    names = S.get("working_files") or {}
    todo = [("dashboard", names.get("dashboard"), work, "Yearly rates for this version and for Denmark, by group of municipalities and by region")]
    if S.get("is_planted"):
        k = next(e for e in S["planted"]["effects"] if e["parameter"] == "kappa")
        t, (b0, b1) = k["sample"]["event_time"], k["sample"]["first_births"]
        todo += [("answer-key", names.get("answer_key"), work, "The answer key: for each mother and year, her wages (LOENMV_13) and the wages she would have if she alone did not carry the planted effect (LOENMV_13_WITHOUT_HER_LOAD); "
                  f"FIRST_BIRTH is the year of her first child, CHILDREN how many she has. It holds every mother in the income files. The gap of {k['value_reached']} in the summary is for first births in {b0} to {b1}, {t} years on"),
                 (TRUTH[:-4], TRUTH, csv_dir, f"The answer key summed up by years since the first child, for mothers with a first birth in {b0} to {b1}. earnings_penalty is what they earn less, as a share of what they would earn if each alone did not carry the effect; it is not a loss against a population without the effect")]
    made = []
    for tag, f, folder, what in todo:
        if f is None:                          # a build of an older generator does not say; one with an effect must have its key
            if tag != "dashboard":
                stop(f"{about} says an effect is planted and names no answer key")
            continue
        src, name = os.path.join(folder, f), f"{info['stem']}-{tag}.csv"
        if not os.path.exists(src):
            stop(f"{src} is not there; it belongs to this build (give --extras, the folder of the build's working files)")
        shutil.copyfile(src, os.path.join(out, name + ".part"))
        made.append({"name": name, "size": info["size"], "what": what, "bytes": os.path.getsize(src), "sha256": sha256(os.path.join(out, name + ".part")),
                     "url": f"{info['base_url'].rstrip('/')}/{name}" if info["base_url"] else None})
    return made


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


def registers_of(files, groups):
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
        holes = sorted(set(range(d["years"][0], d["years"][-1] + 1)) - set(d["years"]))
        if holes:
            stop(f"{r}: no file for {holes}, between its first and last year")
        years = {}                             # from the headers: variables.csv does not say when a variable starts
        for e in files["csv"]:
            if e["register"] == r:
                with open(e["path"], newline="", encoding="utf-8") as fh:
                    for v in next(csv.reader(fh)):
                        years.setdefault(v, []).append(e["year"])
        if set(years) != set(d["variables"]):
            stop(f"{r}: variables.csv and the files do not have the same variables: {sorted(set(years) ^ set(d['variables']))}")
        d["not_every_year"] = {v: years[v] for v in d["variables"] if len(years[v]) < len(d["years"])}
    want = {r for _, regs in groups.values() for r in regs}
    gone, early = sorted(want - set(index)), sorted(set(index) - want)
    if gone:
        stop(f"no files for {', '.join(gone)}")
    if early:
        stop(f"{', '.join(early)} came later than the version of this build")
    return dict(sorted(index.items()))


def zips_for(manifest, registers, size, fmt):
    """The entries of manifest["files"] to fetch for these registers, the groups they require included.
    A size that was packed only as one zip gives that zip, and the groups in APART beside it."""
    groups = set()
    for r in registers:
        g = manifest["registers"][r.upper()]["group"]
        groups |= {g, *manifest["groups"][g]["requires"]}
    here = [z for z in manifest["files"] if z["size"] == size and z["format"] == fmt]
    found = [z for z in here if z["group"] in groups]
    if groups - {z["group"] for z in found}:
        found += [z for z in here if z["group"] == "all"]
    if not found:
        raise KeyError(f"no {fmt} files of size {size} in this manifest")
    return found


def same_build(files, stata_dir, S, about):
    """Stops unless the Stata folder was made from exactly these CSVs: export_stata.py's note of what it read, and each
    .dta's own header against its CSV. Returns the SHA-256 the note gives for every CSV, compared after the zips are made."""
    mark = os.path.join(stata_dir, MARK)
    if not os.path.exists(mark):
        stop(f"{stata_dir} has no {MARK}: the Stata export did not finish, or is older than this check; run export_stata.py again")
    made_of = json.load(open(mark, encoding="utf-8"))
    for k in ("version", "seed", "start"):
        if made_of[k] != S[k]:
            stop(f"the Stata folder was made from a build with {k} {made_of[k]} and {about} says {S[k]}")
    by_key = {(e["register"], e["year"]): e for e in files["csv"] if e["register"]}
    pairs = [(e, by_key[(e["register"], e["year"])]) for e in files["stata"] if e["register"]]
    pairs += [(e, c) for e in files["stata"] for c in files["csv"] if e["file"] in LISTS["stata"] and c["file"] == e["file"][:-4] + ".csv"]
    for e, c in pairs:
        names, want = dta_head(e["path"])[1], [v.lower() for v in header(c["path"])]
        if names != want:
            stop(f"{e['file']} does not have the variables of {c['file']} ({sorted(set(names) ^ set(want)) or 'another order'}): the Stata folder is not of this build")
    need = {c["file"] for _, c in pairs}
    if set(made_of["csv"]) != need:
        stop(f"{MARK} lists other CSVs than the folder holds: {sorted(set(made_of['csv']) ^ need)[:5]}")
    return made_of["csv"]


def package(csv_dir, stata_dir, out, version=None, seed=None, all_in_one=False, groups=True, add=False, jobs=4, base_url=None, released=None, commit=None, licence=None, meta=None, extras=None):
    here = [os.path.realpath(d) for d in (csv_dir, stata_dir)]
    if os.path.realpath(out) in here:
        stop("the output folder must not be one of the input folders")
    about = meta or os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(csv_dir))), "data", "sandbox.json")
    if not os.path.exists(about):
        stop(f"{about} is not there, so these files are not a finished build (generate.py writes it last); build again, or give --meta")
    S = json.load(open(about, encoding="utf-8"))
    files = {"csv": scan(csv_dir, "csv"), "stata": scan(stata_dir, "stata")}
    has = groups_in(S["version"])
    index = registers_of(files, has)
    bef = sorted((e for e in files["csv"] if e["register"] == "BEF"), key=lambda e: e["year"])
    start, end = people(bef[0]["path"]), people(bef[-1]["path"])
    n = sum(start.values())
    if S["start"] != n:
        stop(f"{about} describes a build of {S['start']} people and these files have {n}: give --meta, the sandbox.json of this build")
    registers = sum(1 for e in files["csv"] if e["register"])
    if S["n_files"] != registers:
        stop(f"{about} describes a build with {S['n_files']} register files and the CSV folder has {registers}: not a whole build")
    for said, own, what in ((version, S["version"], "version"), (seed, S["seed"], "seed")):
        if said is not None and said != own:
            stop(f"--{what} {said}, and {about} says these files are {what} {own}")
    version, seed = S["version"], S["seed"]
    made_of = same_build(files, stata_dir, S, about)
    size = size_tag(n)
    head = {"manifest_version": 1, "name": "Datamark", "version": version, "seed": seed, "released": released, "commit": commit, "licence": licence,
            "doi": None, "not_a_subset": True, "warning": WARNING}
    old = {"sizes": {}, "files": [], "other_files": []}
    os.makedirs(out, exist_ok=True)
    present = [f for f in os.listdir(out) if not f.startswith(".")]
    if add:
        old = json.load(open(os.path.join(out, "manifest.json"), encoding="utf-8"))
        differ = [k for k in head if old[k] != head[k]]
        if differ or old["registers"] != index:
            stop("--add: the manifest in the output folder differs in " + (", ".join(differ) or "its registers, years or variables"))
        if size in old["sizes"]:
            stop(f"--add: the size {size} is already there")
        for z in old["files"] + old["other_files"] + old.get("common_files", []):                 # what the manifest already offers must be there, and as it says
            path = os.path.join(out, z["name"])
            if not os.path.exists(path) or os.path.getsize(path) != z["bytes"] or sha256(path) != z["sha256"]:
                stop(f"--add: {z['name']} is listed in the manifest and is missing or not the file it describes; pack that size again in an empty folder")
    elif present:
        stop(f"the output folder is not empty: {out}")

    if "is_planted" not in S:
        stop(f"{about} does not say whether an effect is planted; it is of an older generator")
    if S["is_planted"] != os.path.exists(os.path.join(csv_dir, TRUTH)):
        stop(f"{about} says planted: {S['is_planted']}, and {TRUTH} in the CSV folder says otherwise")
    info = {"version": version, "size": size, "people": n, "base_url": base_url, "name": S["name"], "plant_note": S["plant_note"], "groups": has,
            "stem": f"datamark-v{version}-{size}" + (f"-{S['variant']}" if S["variant"] else "")}
    todo = []
    for fmt in EXT:
        entries = files[fmt]
        if fmt == "stata" and not any(e["file"] == "README.md" for e in entries):   # the description of the data belongs in both formats
            entries = entries + [e for e in files["csv"] if e["file"] == "README.md"]
        entries = [e for e in entries if e["file"] != "README.txt"]                  # each zip gets its own
        if groups or all_in_one:
            todo += [(out, info, g, fmt, [e for e in entries if e["group"] == g]) for g in GROUPS if g in has and (groups or g in APART)]
        if all_in_one:
            todo.append((out, info, "all", fmt, [e for e in entries if e["group"] not in APART]))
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
        packed = {c["file"]: c["sha256"] for z in made if z["format"] == "csv" for c in z["contents"]}
        wrong = sorted(f for f, h in made_of.items() if packed.get(f) != h)
        if wrong:
            stop(f"the Stata folder was made from other CSVs than these (SHA-256 in {MARK}): {wrong[:5]}")
        others = loose(S, about, csv_dir, extras, info, out)
        shared = common(version, out, base_url, index)
        if add and old.get("common_files", []) != shared:
            stop("--add: the tools or the education tables are not those packed with the other size; pack that size again in an empty folder")
        big = [z["name"] for z in made + others if z["bytes"] >= LIMIT]
        if big:
            stop(f"too large for a release (2 GB): {big}")
        covers = {r: span(next(e["path"] for e in files["csv"] if e["register"] == r), v) for r, v in sorted(ONE_FILE.items()) if r in index and v}
    except BaseException:
        for f in os.listdir(out):
            if f.endswith((".zip.part", ".csv.part")) and not f.startswith("."):
                os.remove(os.path.join(out, f))
        raise

    codes = lambda c: {k: c[k] for k in sorted(c)}
    sizes = {**old["sizes"], size: {"name": S["name"], "label": S["label"], "is_planted": S["is_planted"], "plant_note": S["plant_note"],
                                    "planted": [{k: e.get(k) for k in ("id", "citation", "doi", "statistic", "page", "parameter", "value", "target")} for e in S.get("planted", {}).get("effects", [])],
                                    "people_at_start": n, "start_year": bef[0]["year"], "people_at_end": sum(end.values()), "end_year": bef[-1]["year"], "covers": covers,
                                    "municipalities": {"start": codes(start), "end": codes(end)}}}
    order = [*GROUPS, "all"]
    manifest = {**head, "sizes": dict(sorted(sizes.items(), key=lambda s: s[1]["people_at_start"])),
                "groups": {g: {"what": what, "registers": regs, "requires": [] if g == BASE else [BASE]} for g, (what, regs) in has.items()},
                "registers": index,
                "files": sorted(old["files"] + made, key=lambda z: (sizes[z["size"]]["people_at_start"], order.index(z["group"]), z["format"])),
                "other_files": sorted(old["other_files"] + others, key=lambda z: (sizes[z["size"]]["people_at_start"], z["name"])),
                **({"common_files": shared} if shared else {})}
    with open(os.path.join(out, "manifest.json.part"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    sums = {z["name"]: z["sha256"] for z in manifest["files"] + manifest["other_files"] + shared}
    sums["manifest.json"] = sha256(os.path.join(out, "manifest.json.part"))
    with open(os.path.join(out, "SHA256SUMS.part"), "w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(f"{sums[f]}  {f}\n" for f in sorted(sums))
    # everything is written: now the names. With --add the old SHA256SUMS goes first, so that at no moment a list of
    # checksums describes other files than those beside it; the new one comes last and says the folder is whole.
    if os.path.exists(os.path.join(out, "SHA256SUMS")):
        os.remove(os.path.join(out, "SHA256SUMS"))
    for z in made + others + shared:
        os.replace(os.path.join(out, z["name"] + ".part"), os.path.join(out, z["name"]))
    for f in ("manifest.json", "SHA256SUMS"):
        os.replace(os.path.join(out, f + ".part"), os.path.join(out, f))
    return manifest


def page_copy(path):
    """data/datamark-manifest-<version>.json: the manifest without the list of files inside each zip, for the page (build.py)."""
    m = json.load(open(path, encoding="utf-8"))
    for z in m["files"] + m.get("common_files", []):
        z["n_files"] = len(z.pop("contents"))
    for d in m["sizes"].values():
        d.pop("municipalities")
    m["note"] = "A short copy of the release's manifest.json, made by sandbox/package.py --page-copy: the contents of the zips and the people by municipality are left out."
    to = os.path.join(ROOT, "data", f"datamark-manifest-{m['version']}.json")
    with open(to, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(m, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("written:", os.path.relpath(to, ROOT))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--page-copy":
        return page_copy(sys.argv[2])
    a = argparse.ArgumentParser(description="Pack one build of the sandbox into zips by group of registers, with a manifest and checksums.")
    a.add_argument("csv_dir")
    a.add_argument("stata_dir")
    a.add_argument("out")
    which = a.add_mutually_exclusive_group()
    which.add_argument("--all", action="store_true", help="also one zip per format with everything")
    which.add_argument("--only-all", action="store_true", help="only the zips with everything")
    a.add_argument("--add", action="store_true", help="add this size to the manifest already in the output folder")
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--meta", help="the build's sandbox.json (default: <csv folder>/../../data/sandbox.json)")
    a.add_argument("--extras", help="folder with the build's dashboard and answer key (default: files/sandbox beside the data folder of --meta)")
    a.add_argument("--version")
    a.add_argument("--seed", type=int)
    for o in ("--base-url", "--released", "--commit", "--licence"):
        a.add_argument(o)
    o = a.parse_args()
    m = package(o.csv_dir, o.stata_dir, o.out, o.version, o.seed, o.all or o.only_all, not o.only_all, o.add, o.jobs, o.base_url, o.released, o.commit, o.licence, o.meta, o.extras)
    for z in m["files"]:
        print(f"{z['name']:58s} {len(z['contents']):4d} files {z['bytes'] / 1e6:8.1f} MB")
    for z in m.get("common_files", []):
        print(f"{z['name']:58s} {len(z['contents']):4d} files {z['bytes'] / 1e6:8.1f} MB")
    for z in m["other_files"]:
        print(f"{z['name']:58s}            {z['bytes'] / 1e6:8.1f} MB")
    for size, d in m["sizes"].items():
        print(f"{size}: {d['label']}")
    print("written to", o.out)


if __name__ == "__main__":
    main()
