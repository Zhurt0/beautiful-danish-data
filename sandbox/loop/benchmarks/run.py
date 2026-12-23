"""Run the four designs on the published population and on populations built with other seeds, and keep the numbers.

Run: python3 sandbox/loop/benchmarks/run.py --published [<csv folder> <its sandbox.json>]     (default: sandbox/out, data/sandbox.json)
     python3 sandbox/loop/benchmarks/run.py <folder with populations of other seeds>
Writes results/published.json, with the version and the size of the build and what is planted in it, or results/seed_<n>.json."""
import json, os, sys, time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)


def one(job):
    name, folder, about = job
    from sbdata import SB
    from designs import DESIGNS
    sb = SB(folder) if folder else SB()
    res, t0 = {"town": name}, time.time()
    if about:
        S = json.load(open(about, encoding="utf-8"))
        res["build"] = {k: S[k] for k in ("name", "version", "size", "start", "seed", "label", "is_planted")}
    for d, fn in DESIGNS.items():
        try:
            res[d] = fn(sb)
        except Exception as e:   # a design that cannot run on the sandbox is a finding, not a crash
            res[d] = {"error": type(e).__name__ + ": " + str(e)}
    res["seconds"] = round(time.time() - t0, 1)
    json.dump(res, open(os.path.join(HERE, "results", name + ".json"), "w"))
    return name, res["seconds"], {d: res[d].get("error", "ok") for d in DESIGNS}


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    if sys.argv[1] == "--published":
        root = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
        folder, about = sys.argv[2:4] if len(sys.argv) > 3 else (os.path.join(root, "sandbox", "out"), os.path.join(root, "data", "sandbox.json"))
        print(*one(("published", folder, about)))
        sys.exit()
    seeds, jobs = sys.argv[1], []
    for d in sorted((x for x in os.listdir(seeds) if x.startswith("seed_")), key=lambda x: int(x.split("_")[1])):
        out = os.path.join(seeds, d, "sandbox", "out")
        if os.path.exists(os.path.join(out, "variables.csv")) and len(jobs) < 20:
            jobs.append((d, out, None))
    with Pool(4) as p:
        for r in p.imap_unordered(one, jobs):
            print(*r, flush=True)
