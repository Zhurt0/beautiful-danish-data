"""How much of the population survives a changed number in where.py? Two builds, and a count.

    python3 sandbox/loop/geo_streams.py <scratch folder> [people, default 10000] [NAME=value, default SHORT_SD=0.6]

The generator's random streams keep a new register from changing old files. They do not keep the lives apart from the
geography: a partner is drawn with weights that read where the two live (where.near), so a change of any number in
where.py changes who lives with whom and, through the draws that follow, who dies and what everyone earns. Stage 1
(before the new geography) kept the lives fixed when a geography number moved; the review of 23 December 2026 measured
that stage 2 does not (10,000 people: 149 of 1,803 deaths the same after SHORT_SD 0.5 -> 0.6), and that two repairs
(the date of a move and the partner drawn from the stream of where people live) do not restore it.
So every number in where.py is part of the population, and is frozen before a null registration. This script is the
check to run when someone proposes otherwise: it copies sandbox/ twice into the scratch folder, changes one constant
of where.py in the second copy, builds both with the planted effect off, and prints how many deaths, people and wages
are the same. It changes nothing in the repository. Standard library only; two builds, one after the other."""
import csv, os, re, shutil, subprocess, sys

SB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(folder, n, change=None):
    for d in ("sandbox", "files/sandbox", "data"):
        os.makedirs(os.path.join(folder, d), exist_ok=True)
    for f in os.listdir(SB):
        if not f.startswith(".") and f.endswith((".py", ".json", ".md")):   # on an exFAT drive macOS keeps a ._ file beside each file
            shutil.copy(os.path.join(SB, f), os.path.join(folder, "sandbox", f))
    if change:
        name, value = change
        p = os.path.join(folder, "sandbox", "where.py")
        src = open(p, encoding="utf-8").read()
        m = re.search(rf"^((?:[A-Z][A-Z_]*, )*{name}(?:, [A-Z][A-Z_]*)*) = (.+?)(\s*#.*)?$", src, re.M)   # the assignment at the left margin, not the docstring's list
        if not m:
            sys.exit(f"where.py has no constant {name}")
        names = [x.strip() for x in m.group(1).split(",")]
        new = src[:m.end()] + f"\n{name} = {value}   # changed by geo_streams.py" + src[m.end():]
        open(p, "w", encoding="utf-8", newline="\n").write(new)
        print(f"   second build: {name} = {value} (it was one of {', '.join(names)} = {m.group(2)})")
    env = dict(os.environ, DATAMARK_N=str(n), DATAMARK_PLANT="0")
    r = subprocess.run([sys.executable, os.path.join(folder, "sandbox", "generate.py")], capture_output=True, text=True, env=env)
    if r.returncode:
        sys.exit(f"the build in {folder} failed: {r.stderr.strip().splitlines()[-1][:300]}")
    return os.path.join(folder, "sandbox", "out")


def table(folder, name, key, cols):
    with open(os.path.join(folder, name + ".csv"), encoding="utf-8", newline="") as f:
        return {r[key]: tuple(r[c] for c in cols) for r in csv.DictReader(f)}


def main():
    scratch = sys.argv[1]
    rest = sys.argv[2:]
    n = int(next((a for a in rest if a.isdigit()), 10000))
    name, value = next((a for a in rest if "=" in a), "SHORT_SD=0.6").split("=")
    a = build(os.path.join(scratch, "streams_a"), n)
    b = build(os.path.join(scratch, "streams_b"), n, (name, value))
    files = sorted(f for f in os.listdir(a) if f.endswith(".csv") and not f.startswith("."))
    same = sum(open(os.path.join(a, f), "rb").read() == open(os.path.join(b, f), "rb").read() for f in files if os.path.exists(os.path.join(b, f)))
    print(f"{n:,} people, where.py {name} -> {value}: {same} of {len(files)} files byte for byte the same")
    for reg, key, cols, what in (("DOD2025", "PNR", None, "deaths (person and date)"), ("BEF202512", "PNR", ("AEGTE_ID", "MOR_ID"), "people of BEF2025 (with the same spouse and mother)"),
                                 ("IND200812", "PNR", ("LOENMV_13",), "wages of 2008 (LOENMV_13)"), ("IND202512", "PNR", ("LOENMV_13",), "wages of 2025 (LOENMV_13)")):
        with open(os.path.join(a, reg + ".csv"), encoding="utf-8", newline="") as f:
            head = next(csv.reader(f))
        cs = cols or tuple(c for c in head if c != key)
        ta, tb = table(a, reg, key, cs), table(b, reg, key, cs)
        print(f"   {what}: {sum(1 for k, v in ta.items() if tb.get(k) == v):,} of {len(ta):,} the same ({len(tb):,} in the second build)")
    for d in ("streams_a", "streams_b"):
        shutil.rmtree(os.path.join(scratch, d), ignore_errors=True)   # on an exFAT drive macOS removes a ._ file with its file, under rmtree's feet


if __name__ == "__main__":
    main()
