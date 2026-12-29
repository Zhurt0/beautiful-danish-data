"""The tests of sandbox/package.py. The input folders are only read.

Packs the build twice and checks that the two runs agree byte for byte, that every CSV and .dta is in exactly one zip with
the bytes of its source, and that the manifest and SHA256SUMS describe what is there; then small made-up folders check the
option --add and the cases in which package.py must stop.

Run: python3 sandbox/check_package.py <empty scratch folder> [<csv folder> <stata folder>]     (default: sandbox/out, sandbox/out_stata)
The zips stay in <scratch folder>/run1 and run2. No build may write to the input folders meanwhile."""
import hashlib, json, os, struct, subprocess, sys, zipfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import package as P

BAD = []


def test(name, ok, note=""):
    print(("pass  " if ok else "FAIL  ") + name + (f"  ({note})" if note != "" else ""), flush=True)
    if not ok:
        BAD.append(name)


def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()


def names(folder, ext=""):
    return sorted(f for f in os.listdir(folder) if not f.startswith(".") and f.endswith(ext))


def run(*args):
    return subprocess.run([sys.executable, os.path.join(HERE, "package.py"), *args], capture_output=True, text=True)


def small(folder, people, version="9.9.9", without=()):
    """A made-up build with one person per row and one year per register, just enough for package.py: the CSVs, real Stata
    files, the sandbox.json that generate.py writes last and the stata_of.json that export_stata.py writes last."""
    import pandas as pd
    c, s, meta = os.path.join(folder, "csv"), os.path.join(folder, "stata"), os.path.join(folder, "sandbox.json")
    os.makedirs(c), os.makedirs(s)
    date = {r: v for r, v in P.ONE_FILE.items() if v}
    def put(reg, year, n, note=True):
        cols = ["PNR", "KOM"] + ([date[reg]] if reg in date else [])
        name = f"{reg}{year}12.csv"
        with open(os.path.join(c, name), "w") as fh:
            fh.write(",".join(cols) + "\n" + "".join(",".join([str(i), "101", "2008-05-05"][:len(cols)]) + "\n" for i in range(n)))
        pd.DataFrame({v.lower(): [str(i) for i in range(n)] for v in cols}).to_stata(os.path.join(s, f"{reg.lower()}{year}.dta"), write_index=False, version=118)
        if note:
            mark()
    def mark():
        regs = [f for f in names(c, ".csv") if f not in P.LISTS["csv"]]
        json.dump({"version": version, "seed": 1, "start": people, "n_files": len(regs), "name": "Datamark", "is_planted": False, "plant_note": "Nothing is planted.", "variant": "", "label": "small"}, open(meta, "w"))
        json.dump({"version": version, "seed": 1, "start": people, "csv": {f: hashlib.sha256(open(os.path.join(c, f), "rb").read()).hexdigest() for f in regs + sorted(P.LISTS["csv"] & set(names(c)))}}, open(os.path.join(s, P.MARK), "w"))
    regs_ = [r for r in P.GROUP_OF if r not in without]
    for r in regs_:
        put(r, 2008, people, note=False)
    open(os.path.join(c, "variables.csv"), "w").write("register,variable\n" + "".join(f"{r},{v}\n" for r in regs_ for v in ["PNR", "KOM"] + ([date[r]] if r in date else [])))
    open(os.path.join(c, "kom.csv"), "w").write("KOM,name\n101,Copenhagen\n")
    pd.DataFrame({"kom": ["101"], "name": ["Copenhagen"]}).to_stata(os.path.join(s, "kom.dta"), write_index=False, version=118)
    open(os.path.join(c, "hfaudd_levels.csv"), "w").write("HFAUDD,title\n1009,Grade 9\n")
    pd.DataFrame({"hfaudd": ["1009"], "title": ["Grade 9"]}).to_stata(os.path.join(s, "hfaudd_levels.dta"), write_index=False, version=118)
    if "SYIN" in regs_:                       # the list that goes with a register
        open(os.path.join(c, "diag99_icd10.csv"), "w").write("first_code,last_code\nDA00,DA64\n")
        pd.DataFrame({"first_code": ["DA00"], "last_code": ["DA64"]}).to_stata(os.path.join(s, "diag99_icd10.dta"), write_index=False, version=118)
    pd.read_csv(os.path.join(c, "variables.csv")).to_stata(os.path.join(s, "variables.dta"), write_index=False, version=118)
    open(os.path.join(c, "README.md"), "w").write("made up\n")
    open(os.path.join(c, "._BEF200812.csv"), "w").write("not a CSV")
    mark()
    return c, s, put, meta


def main():
    scratch = os.path.abspath(sys.argv[1])
    src = {"csv": sys.argv[2], "stata": sys.argv[3]} if len(sys.argv) > 3 else {"csv": os.path.join(HERE, "out"), "stata": os.path.join(HERE, "out_stata")}
    if os.path.isdir(scratch) and names(scratch):
        sys.exit("give an empty scratch folder")
    before = {(f, n): md5(os.path.join(src[f], n)) for f in src for n in names(src[f])}
    out = [os.path.join(scratch, r) for r in ("run1", "run2")]
    for o, jobs in zip(out, ("4", "2")):      # another number of processes must not matter
        r = run(src["csv"], src["stata"], o, "--jobs", jobs)
        test(f"package.py finishes ({os.path.basename(o)})", r.returncode == 0, r.stderr.strip()[-300:])
        if r.returncode:
            sys.exit(1)
    print(r.stdout, end="")
    sums = [open(os.path.join(o, "SHA256SUMS")).read() for o in out]
    test("two runs give the same SHA256SUMS", sums[0] == sums[1], f"{len(sums[0].splitlines())} lines")
    for o in out:
        r = subprocess.run(["shasum", "-a", "256", "-c", "SHA256SUMS"], cwd=o, capture_output=True, text=True)
        test(f"shasum -c accepts {os.path.basename(o)}", r.returncode == 0, f"{r.stdout.count(': OK')} files")
    test("SHA256SUMS lists every file in the folder", sorted(l.split("  ")[1] for l in sums[0].splitlines()) == [f for f in names(out[0]) if f != "SHA256SUMS"])

    m = json.load(open(os.path.join(out[0], "manifest.json")))
    where, differ, wrong, dates = Counter(), [], [], set()
    for z in m["files"]:
        with zipfile.ZipFile(os.path.join(out[0], z["name"])) as a:
            dates |= {i.date_time for i in a.infolist()}
            if a.namelist() != [f"{z['folder']}/{c['file']}" for c in z["contents"]]:
                wrong.append(z["name"])
            for c in z["contents"]:
                data = a.read(f"{z['folder']}/{c['file']}")
                if (len(data), hashlib.sha256(data).hexdigest()) != (c["bytes"], c["sha256"]):
                    wrong.append(c["file"])
                if c["file"].endswith((".csv", ".dta")):
                    where[(z["format"], c["file"])] += 1
                    if hashlib.md5(data).hexdigest() != before.get((z["format"], c["file"])):
                        differ.append(c["file"])
    for fmt, ext in P.EXT.items():
        want = {(fmt, n) for n in names(src[fmt], ext)}
        got = {k: v for k, v in where.items() if k[0] == fmt}
        want.discard((fmt, P.TRUTH))          # the answer is in no zip
        test(f"every {ext} is in exactly one zip", set(got) == want and set(got.values()) == {1}, f"{len(want)} files")
    test("every one has the md5 of its source", not differ, differ[:3] or f"{sum(where.values())} files")
    test("the manifest's contents, bytes and hashes are those in the zips", not wrong, wrong[:3] or f"{len(m['files'])} zips")
    test("one fixed date in all zips", dates == {P.STAMP})
    test("the input folders are as before", before == {(f, n): md5(os.path.join(src[f], n)) for f in src for n in names(src[f])})

    import pandas as pd                       # rows counted a second way: with pandas, for one file of each register and format
    off = []
    rows = {c["file"]: c["rows"] for z in m["files"] for c in z["contents"]}
    for r, d in m["registers"].items():
        y = str(d["years"][-1])
        a, b = d["files"]["csv"][y], d["files"]["stata"][y]
        table = pd.read_csv(os.path.join(src["csv"], a), dtype=str)
        if len(table) != rows[a] or len(pd.read_stata(os.path.join(src["stata"], b), convert_dates=False)) != rows[b] or list(table.columns) != [v for v in d["variables"] if int(y) in d["not_every_year"].get(v, d["years"])]:
            off.append(r)
    test("rows and variables agree with pandas, last year of each register", not off, off or f"{len(m['registers'])} registers")
    off = []
    for r, d in m["registers"].items():
        for y, f in d["files"]["csv"].items():
            if open(os.path.join(src["csv"], f)).readline().strip().split(",") != [v for v in d["variables"] if int(y) in d["not_every_year"].get(v, d["years"])]:
                off.append(f)
    test("variables and not_every_year give the header of every CSV", not off, off[:3])
    size = next(iter(m["sizes"]))
    pick = [z["group"] for z in P.zips_for(m, ["IND", "udda"], size, "stata")]
    test("zips_for: IND and UDDA need population, income, education", pick == ["population", "income", "education"], pick)
    s = m["sizes"][size]
    test("people by municipality add up", all(sum(s["municipalities"][k].values()) == s[f"people_at_{k}"] for k in ("start", "end")), f"{s['people_at_start']} and {s['people_at_end']}")

    # small folders: a second size, and the cases that must stop
    made = os.path.join(scratch, "small")
    c1, s1, put1, m1 = small(os.path.join(made, "a"), 1000)
    c2, s2, _, m2_ = small(os.path.join(made, "b"), 2000)
    v1, v2 = ["--meta", m1], ["--meta", m2_]
    two = [os.path.join(made, "two"), os.path.join(made, "two_other_order")]
    codes = [run(c1, s1, two[0], *v1, "--all").returncode, run(c2, s2, two[0], *v2, "--only-all", "--add").returncode,
             run(c2, s2, two[1], *v2, "--only-all").returncode, run(c1, s1, two[1], *v1, "--all", "--add").returncode]
    test("--add: two sizes in one manifest, in either order", codes == [0] * 4 and open(os.path.join(two[0], "SHA256SUMS")).read() == open(os.path.join(two[1], "SHA256SUMS")).read())
    m2 = json.load(open(os.path.join(two[0], "manifest.json")))
    test("... 26 zips of one size and 6 of the other", Counter(z["size"] for z in m2["files"]) == {"1k": 26, "2k": 6})
    test("... and a size packed as one zip gives that zip", [z["group"] for z in P.zips_for(m2, ["IND"], "2k", "csv")] == ["all"])
    test("... which has all registers but those with a zip of their own", all(("SSSY" in z["registers"]) == (z["group"] == "health-insurance") and ({"RAW_URTE_PERS", "RAW_IRTE_PERS"} & set(z["registers"]) != set()) == (z["group"] == "bank-accounts") for z in m2["files"]) and [z["group"] for z in P.zips_for(m2, ["SSSY"], "2k", "csv")] == ["health-insurance", "all"]
         and [z["group"] for z in P.zips_for(m2, ["SSSY"], "1k", "csv")] == ["population", "health-insurance"])
    test("... and the one-file registers say what they cover", m2["sizes"]["1k"]["covers"]["DOD"] == {"variable": "DODDATO", "first": "2008-05-05", "last": "2008-05-05"})
    test("... but not the one whose rows have no date", {r for r, v in P.ONE_FILE.items() if not v} == {"IEPE", "PSYK_DIAG", "DREAM"} and set(m2["sizes"]["1k"]["covers"]) == {r for r, v in P.ONE_FILE.items() if v} and m2["registers"]["IEPE"]["one_file"])
    c0, s0, _, m0 = small(os.path.join(made, "old"), 1000, "1.0.0", tuple(P.ADDED))     # a build of 1.0, before the later registers
    r = run(c0, s0, os.path.join(made, "old_out"), "--meta", m0)
    head = json.load(open(os.path.join(made, "old_out", "manifest.json"))) if r.returncode == 0 else {"registers": P.ADDED, "groups": {}}
    test("a build of 1.0.0 without the registers added since is packed", not set(P.ADDED) & set(head["registers"]) and head["groups"]["health"] == {"what": "Prescriptions and cancer", "registers": ["LMDB", "T_TUMOR"], "requires": ["population"]} and head["groups"]["population"]["registers"] == ["BEF", "DOD"] and "origin" not in head["groups"]["population"]["what"] and not {"earnings", "trade", "health-insurance", "bank-accounts"} & set(head["groups"]), r.stderr.strip()[-110:])
    c0, s0, _, m0 = small(os.path.join(made, "short"), 1000, "1.1.0-dev", tuple(P.ADDED))
    r = run(c0, s0, os.path.join(made, "short_out"), "--meta", m0)
    test("... and a build of 1.1 without them is not", r.returncode != 0 and "no files for DODSAASG, FTBARN, IEPE" in r.stderr, r.stderr.strip()[-110:])
    later = tuple(r for r, (v, _) in P.ADDED.items() if v > (1, 1))
    c0, s0, _, m0 = small(os.path.join(made, "one_one"), 1000, "1.1.0", later)     # a build of 1.1, before the patient register
    r = run(c0, s0, os.path.join(made, "one_one_out"), "--meta", m0)
    head = json.load(open(os.path.join(made, "one_one_out", "manifest.json"))) if r.returncode == 0 else {"groups": {"health": None}}
    test("... and one of 1.1.0 without the patient register", head["groups"]["health"] == {"what": "Prescriptions, cancer and causes of death", "registers": ["LMDB", "T_TUMOR", "DODSAASG"], "requires": ["population"]} and head["groups"]["education"]["registers"] == ["UDDA", "UDFK"] and not {"health-insurance", "bank-accounts"} & set(head["groups"]), r.stderr.strip()[-110:])
    c0, s0, _, m0 = small(os.path.join(made, "long"), 1000, "1.0.0")
    r = run(c0, s0, os.path.join(made, "long_out"), "--meta", m0)
    test("... nor a build of 1.0.0 with them", r.returncode != 0 and "came later" in r.stderr, r.stderr.strip()[-110:])
    test("nothing is left under a temporary name", not [f for f in names(two[0]) if f.endswith(".part")])

    def stops(name, why, *args, out=None, meta=v1):
        o = out or os.path.join(made, "stop")
        before = {f: md5(os.path.join(o, f)) for f in names(o)} if out else {}
        r = run(*args, o, *meta)
        left = names(o) if os.path.isdir(o) and not out else []
        same = not out or before == {f: md5(os.path.join(o, f)) for f in names(o)}
        test(f"stops: {name}", r.returncode != 0 and why in r.stderr and not left and same, r.stderr.strip().splitlines()[-1][-110:] if r.stderr else "no message")
    stops("the output folder is not empty", "not empty", c1, s1, out=two[0])
    stops("no sandbox.json beside the build", "not a finished build", c1, s1, meta=[])
    stops("the sandbox.json of another build", "describes a build of 2000 people", c1, s1, meta=v2)
    stops("a seed that is not the build's", "--seed 7", c1, s1, meta=v1 + ["--seed", "7"])
    stops("Stata files of another build", "made from a build with start 2000", c1, s2)
    # a Stata folder left from an earlier build of the same size: same rows, other values; then other variables; then a file cut short
    import pandas as pd, shutil
    stale = os.path.join(made, "stale")
    shutil.copytree(s1, stale)
    note = json.load(open(os.path.join(stale, P.MARK)))
    note["csv"]["IND200812.csv"] = "0" * 64
    json.dump(note, open(os.path.join(stale, P.MARK), "w"))
    stops("Stata files made from other CSVs of the same size", "made from other CSVs", c1, stale)
    shutil.copy(os.path.join(s1, P.MARK), os.path.join(stale, P.MARK))
    pd.DataFrame({"pnr": [str(i) for i in range(1000)]}).to_stata(os.path.join(stale, "ind2008.dta"), write_index=False, version=118)
    stops("a Stata file without one of the CSV's variables", "does not have the variables", c1, stale)
    shutil.copy(os.path.join(s1, "ind2008.dta"), os.path.join(stale, "ind2008.dta"))
    whole = open(os.path.join(s1, "bef2008.dta"), "rb").read()
    open(os.path.join(stale, "bef2008.dta"), "wb").write(whole[:len(whole) // 2])
    stops("a Stata file cut short", "not a whole Stata file", c1, stale)
    os.remove(os.path.join(stale, P.MARK))
    stops("a Stata export that did not finish", "has no stata_of.json", c1, stale)
    os.rename(os.path.join(s1, "kom.dta"), os.path.join(made, "kom.dta"))
    stops("no list of municipalities", "has no kom.dta", c1, s1)
    os.rename(os.path.join(made, "kom.dta"), os.path.join(s1, "kom.dta"))
    # --add when a zip the manifest lists is no longer what it says: nothing in the folder changes
    broken = os.path.join(made, "broken")
    run(c1, s1, broken, *v1)
    z = [f for f in names(broken, ".zip")][0]
    open(os.path.join(broken, z), "wb").write(b"broken")
    stops("--add beside a zip that is not what the manifest says", "missing or not the file it describes", c2, s2, "--add", out=broken, meta=v2)
    put1("NEWREG", 2008, 5, note=False)
    stops("a register without a group", "belongs to no group", c1, s1)
    os.remove(os.path.join(c1, "NEWREG200812.csv")), os.remove(os.path.join(s1, "newreg2008.dta"))
    put1("IND", 2010, 5)
    stops("a year missing inside a register", "between its first and last year", c1, s1)
    os.remove(os.path.join(s1, "ind2010.dta"))
    stops("a year in one format only", "same years", c1, s1)
    os.remove(os.path.join(c1, "IND201012.csv"))
    stops("fewer register files than sandbox.json says", "not a whole build", c1, s1)
    print("all tests pass" if not BAD else f"{len(BAD)} FAILED: {BAD}")
    sys.exit(bool(BAD))


if __name__ == "__main__":
    main()
