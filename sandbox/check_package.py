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


def small(folder, people):
    """A made-up build with one person per row and one year per register, just enough for package.py."""
    c, s = os.path.join(folder, "csv"), os.path.join(folder, "stata")
    os.makedirs(c), os.makedirs(s)
    def put(reg, year, n):
        with open(os.path.join(c, f"{reg}{year}12.csv"), "w") as fh:
            fh.write("PNR,KOM\n" + "".join(f"{i},101\n" for i in range(n)))
        with open(os.path.join(s, f"{reg.lower()}{year}.dta"), "wb") as fh:
            fh.write(b"<stata_dta><header><release>118</release><byteorder>LSF</byteorder><K>\x02\x00</K><N>" + struct.pack("<Q", n) + b"</N>")
    for r in P.GROUP_OF:
        put(r, 2008, people)
    open(os.path.join(c, "variables.csv"), "w").write("register,variable\n" + "".join(f"{r},PNR\n{r},KOM\n" for r in P.GROUP_OF))
    open(os.path.join(c, "._BEF200812.csv"), "w").write("not a CSV")
    return c, s, put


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
    c1, s1, put1 = small(os.path.join(made, "a"), 1000)
    c2, s2, _ = small(os.path.join(made, "b"), 2000)
    v = ["--version", "9.9.9", "--seed", "1"]
    two = [os.path.join(made, "two"), os.path.join(made, "two_other_order")]
    codes = [run(c1, s1, two[0], *v, "--all").returncode, run(c2, s2, two[0], *v, "--only-all", "--add").returncode,
             run(c2, s2, two[1], *v, "--only-all").returncode, run(c1, s1, two[1], *v, "--all", "--add").returncode]
    test("--add: two sizes in one manifest, in either order", codes == [0] * 4 and open(os.path.join(two[0], "SHA256SUMS")).read() == open(os.path.join(two[1], "SHA256SUMS")).read())
    m2 = json.load(open(os.path.join(two[0], "manifest.json")))
    test("... 18 zips of one size and 2 of the other", Counter(z["size"] for z in m2["files"]) == {"1k": 18, "2k": 2})
    test("... and a size packed as one zip gives that zip", [z["group"] for z in P.zips_for(m2, ["IND"], "2k", "csv")] == ["all"])

    def stops(name, why, *args, out=None):
        o = out or os.path.join(made, "stop")
        r = run(*args, o, *([] if "sandbox.json" in why else v))
        left = names(o) if os.path.isdir(o) and not out else []
        test(f"stops: {name}", r.returncode != 0 and why in r.stderr and not left, r.stderr.strip().splitlines()[-1][-110:] if r.stderr else "no message")
    stops("the output folder is not empty", "not empty", c1, s1, out=two[0])
    stops("version unknown for this number of people", "sandbox.json", c1, s1)
    stops("Stata files of another build", "different numbers of rows", c1, s2)
    put1("NEWREG", 2008, 5)
    stops("a register without a group", "belongs to no group", c1, s1)
    os.remove(os.path.join(c1, "NEWREG200812.csv")), os.remove(os.path.join(s1, "newreg2008.dta"))
    put1("IND", 2009, 5)
    os.remove(os.path.join(s1, "ind2009.dta"))
    stops("a year in one format only", "same years", c1, s1)
    print("all tests pass" if not BAD else f"{len(BAD)} FAILED: {BAD}")
    sys.exit(bool(BAD))


if __name__ == "__main__":
    main()
