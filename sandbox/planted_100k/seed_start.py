"""Does a seed's starting population pass the generator's checks at this size? The start only: nothing is planted, no year is run.

Used once, to choose the judgment seeds of sandbox/planted_100k/REGISTRATION.md: the four lowest numbers from 4 upward
whose starting population passes. generate.py is read with only the seed changed (as sandbox/loop/seeds.py does), with
DATAMARK_PLANT=0, and init() is run; then the conditions that generate.checks() puts on a BEF file are applied to the
first one (BEF of the year before the first): nobody twice, partner links match, a mother is a woman and a father a man
at least 13 years older than the child, family sizes match. Nothing is written but the line printed.

Run: DATAMARK_N=100000 python3 sandbox/planted_100k/seed_start.py <seed> [<seed> ...]     (one process per seed)"""
import json, os, re, subprocess, sys, types
from collections import Counter

SB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def one(seed):
    os.environ["DATAMARK_PLANT"] = "0"
    sys.path.insert(0, SB)
    src, n = re.subn(r'(VERSION, N0, SEED = "[^"]+", [\d_]+, )\d+', rf"\g<1>{seed}", open(os.path.join(SB, "generate.py")).read())
    assert n == 1, "the seed line of generate.py was not found"
    G = types.ModuleType("generate")
    G.__file__ = os.path.join(SB, "generate.py")
    sys.modules["generate"] = G
    exec(compile(src, G.__file__, "exec"), G.__dict__)
    assert G.SEED == seed and not G.PLANT
    G.init()
    rows = G.bef(G.Y0 - 1, list(G.ALL))
    ids = {r[0]: r for r in rows}
    bad = Counter()
    bad["a person twice"] = len(rows) - len(ids)
    for r in rows:
        for other, col in ((r[17], 17), (r[16], 16)):
            if other in ids and ids[other][col] != r[0]:
                bad["partner links do not match"] += 1
        if r[14] in ids and not (ids[r[14]][3] == 2 and G.older(ids[r[14]][1], r[1])):
            bad["implausible mother"] += 1
        if r[15] in ids and not (ids[r[15]][3] == 1 and G.older(ids[r[15]][1], r[1])):
            bad["implausible father"] += 1
    size = Counter(r[9] for r in rows)
    bad["family size does not match"] = sum(size[r[9]] != r[12] for r in rows)
    bad = {k: v for k, v in bad.items() if v}
    print(json.dumps({"seed": seed, "people": G.N0, "rows": len(rows), "passes": not bad, "faults": bad}), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--one":
        one(int(sys.argv[2]))
    else:
        for s in sys.argv[1:]:
            subprocess.run([sys.executable, os.path.abspath(__file__), "--one", s])
