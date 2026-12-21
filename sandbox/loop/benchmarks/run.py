"""Run the four designs on the published town and on the seed towns, and keep the numbers.

Run: python3 sandbox/loop/benchmarks/run.py <folder with seed towns>
Writes results/published.json and results/seed_<n>.json."""
import json, os, sys, time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)


def one(job):
    name, folder = job
    from sbdata import SB
    from designs import DESIGNS
    sb = SB(folder) if folder else SB()
    res, t0 = {"town": name}, time.time()
    for d, fn in DESIGNS.items():
        try:
            res[d] = fn(sb)
        except Exception as e:   # a design that cannot run on the sandbox is a finding, not a crash
            res[d] = {"error": type(e).__name__ + ": " + str(e)}
    res["seconds"] = round(time.time() - t0, 1)
    json.dump(res, open(os.path.join(HERE, "results", name + ".json"), "w"))
    return name, res["seconds"], {d: res[d].get("error", "ok") for d in DESIGNS}


if __name__ == "__main__":
    seeds = sys.argv[1]
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    jobs = [("published", None)]
    for d in sorted((x for x in os.listdir(seeds) if x.startswith("seed_")), key=lambda x: int(x.split("_")[1])):
        out = os.path.join(seeds, d, "sandbox", "out")
        if os.path.exists(os.path.join(out, "variables.csv")) and len(jobs) < 21:
            jobs.append((d, out))
    with Pool(4) as p:
        for r in p.imap_unordered(one, jobs):
            print(*r, flush=True)
