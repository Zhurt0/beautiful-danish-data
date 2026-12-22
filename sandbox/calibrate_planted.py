"""Find kappa, the one calibrated number of the planted child penalty, by bisection.

kappa is what each child takes from a mother's effective earnings potential (generate.py, ind() and hourly()). It is set so
that the long-run child penalty in earnings, read off the town's answer key for the sample named in planted.json, is the
target in planted.json. The answer key is exact for the seed, so the search follows no noise of an estimator. Only the
published seed is used. Each step builds the whole town in the scratch folder (about a minute) with a trial value in a
copy of planted.json; sandbox/out and the published files are not touched.

Run: python3 sandbox/calibrate_planted.py <scratch folder> [--write | --write-steps]
--write puts the value, the value reached and the steps into sandbox/planted.json and sets "on": true.
--write-steps does the same from the steps of a search already run (<scratch folder>/calibrate/steps.json), without building."""
import datetime, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "loop"))
import seeds   # noqa: E402

LOW, HIGH, CLOSE, MOST = 0.0, 0.4, 0.0005, 14   # the bracket for kappa, how close to the target is enough, and the most builds


def reached(scratch, doc, kappa, seed):
    trial = json.loads(json.dumps(doc))
    trial["on"] = True
    for e in trial["effects"]:
        if e["parameter"] == "kappa":
            e["value"] = kappa
    os.environ.pop("DATAMARK_PLANT", None)
    assert seeds.build(scratch, seed, planted=trial), "the town did not build"
    return json.load(open(os.path.join(scratch, f"seed_{seed}", "data", "sandbox.json")))["planted"]["truth"]


def write(path, doc, entry, steps, version, seed):
    """Put the value, the value reached and every step into sandbox/planted.json, and switch the effects on."""
    best = min(steps, key=lambda s: abs(s["reached"] - entry["target"]))
    order = sorted(steps, key=lambda s: s["kappa"])
    doc["on"] = True
    entry["value"], entry["value_reached"] = best["kappa"], best["reached"]
    entry["calibration"] = {"method": f"bisection on the answer key, from the bracket {LOW} to {HIGH}, stopped within {CLOSE} of the target or after {MOST} builds; the step closest to the target is kept",
                            "monotone": all(a["reached"] <= b["reached"] for a, b in zip(order, order[1:])),
                            "note": "The value reached moves in small jumps and not always upwards with kappa, because wages are dealt by rank among a few thousand women and last year's work feeds this year's. Where 'monotone' is false, the last steps of the search follow those jumps and the value is good to about the spread of the steps nearest the target.",
                            "seed": int(seed), "generator_version": version, "date": datetime.date.today().isoformat(), "steps": steps}
    json.dump(doc, open(path, "w"), ensure_ascii=False, indent=1)
    open(path, "a").write("\n")
    print("written to sandbox/planted.json:", best)


if __name__ == "__main__":
    scratch = os.path.join(sys.argv[1], "calibrate")
    os.makedirs(scratch, exist_ok=True)
    path = os.path.join(HERE, "planted.json")
    doc = json.load(open(path))
    entry = [e for e in doc["effects"] if e["parameter"] == "kappa"][0]
    version, seed = re.search(r'VERSION, N0, SEED = "([^"]+)", [\d_]+, (\d+)', open(os.path.join(HERE, "generate.py")).read()).groups()
    if "--write-steps" in sys.argv:   # the search was already run without --write: take its steps from the scratch folder
        write(path, doc, entry, json.load(open(os.path.join(scratch, "steps.json"))), version, seed)
        sys.exit()
    target, steps = entry["target"], []
    lo, hi = LOW, HIGH          # at kappa = 0 the penalty is 0 by construction (the key is then the wage itself)
    t = reached(scratch, doc, hi, int(seed))
    steps.append({"kappa": hi, "reached": t["reached"]})
    print(f"kappa {hi}: {t['reached']} (target {target}, {t['mothers']} mothers)", flush=True)
    assert t["reached"] > target, "the upper end of the bracket does not reach the target"
    while len(steps) < MOST:
        mid = round((lo + hi) / 2, 6)
        t = reached(scratch, doc, mid, int(seed))
        steps.append({"kappa": mid, "reached": t["reached"]})
        print(f"kappa {mid}: {t['reached']} (target {target}, {t['mothers']} mothers)", flush=True)
        if abs(t["reached"] - target) <= CLOSE:
            break
        lo, hi = (mid, hi) if t["reached"] < target else (lo, mid)
    print("closest:", min(steps, key=lambda s: abs(s["reached"] - target)), "| steps:", len(steps))
    json.dump(steps, open(os.path.join(scratch, "steps.json"), "w"), indent=1)
    if "--write" in sys.argv:
        write(path, doc, entry, steps, version, seed)
