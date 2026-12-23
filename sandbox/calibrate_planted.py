"""Find kappa, the one calibrated number of the planted child penalty, by bisection.

kappa is what each child takes from a mother's effective earnings potential (generate.py, ind() and hourly()). It is set so
that the long-run child penalty in earnings, read off the population's answer key for the sample named in planted.json, is
the target in planted.json. The answer key is exact for the seed, so the search follows no noise of an estimator. Only the
published seed is used. Each step builds the whole population in the scratch folder with a trial value in a copy of
planted.json; sandbox/out and the published files are not touched.

TWO REGISTRATIONS (see check_planted.py):

  python3 sandbox/calibrate_planted.py <scratch folder> --registration 100k [--write | --write-steps] [--size <people> [--most <builds>]]
        the registration of sandbox/planted_100k/REGISTRATION.md: 100,000 people, one build at a time (about 15 minutes
        each, up to 14). --write puts the value, the value reached and the steps into
        sandbox/planted_100k/planted_calibrated.json, a whole planted.json with "on": true; sandbox/planted.json is NOT
        touched (it stays "on": false until the owner releases). --size builds at another size to test the code and
        writes into the scratch folder only; --most then shortens the search.
  python3 sandbox/calibrate_planted.py <scratch folder>
        the registration at 10,000 people. It is CLOSED: the script says so and runs nothing. The value found there was
        0.252539 (runs/scratch_plant/calibrate_steps.json) and is not carried over.

--write-steps writes from the steps of a search already run (<scratch folder>/calibrate/steps.json), without building."""
import datetime, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "loop"))
sys.path.insert(0, HERE)
import seeds   # noqa: E402
import check_planted as CP   # noqa: E402   (reads --registration and --size, and sets the size for generate.py)

LOW, HIGH, CLOSE, MOST = 0.0, 0.4, 0.0005, 14   # the bracket for kappa, how close to the target is enough, and the most builds


def reached(scratch, doc, kappa, seed):
    trial = json.loads(json.dumps(doc))
    trial["on"] = True
    for e in trial["effects"]:
        if e["parameter"] == "kappa":
            e["value"] = kappa
    os.environ.pop("DATAMARK_PLANT", None)
    CP.wait_for_other_builds()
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
    entry["calibration"]["people"] = CP.PEOPLE
    entry["calibration"]["registration"] = "sandbox/planted_100k/REGISTRATION.md"
    entry["calibration"]["within_0.005_of_the_target"] = abs(best["reached"] - entry["target"]) <= 0.005
    if not CP.REGISTERED_SIZE:
        doc["CODE_TEST"] = f"built at {CP.PEOPLE:,} people to test the code; this is NOT the calibration of the registration at {CP.REG['size']:,}"
    else:
        doc["what"] = "The calibrated planted.json of sandbox/planted_100k/REGISTRATION.md: sandbox/planted.json with the switch on and kappa as found by calibrate_planted.py --registration 100k on the published seed at 100,000 people. Written by that script; do not edit. sandbox/planted.json itself stays as it is until the owner releases. | " + doc["what"]
    json.dump(doc, open(path, "w"), ensure_ascii=False, indent=1)
    open(path, "a").write("\n")
    print(f"written to {path}:", best)


if __name__ == "__main__":
    if CP.REG is None:
        sys.exit("calibrate_planted.py: nothing was run. Without --registration this is the calibration of the planted child penalty at 10,000 people,\n"
                 "and that registration is CLOSED as recorded (kappa 0.252539; tests 6 and 6b failed; the plant was not released). The value is not carried over.\n"
                 "The registration that is open is at 100,000 people:  python3 sandbox/calibrate_planted.py <scratch> --registration 100k   (sandbox/planted_100k/REGISTRATION.md)")
    if CP.REGISTERED_SIZE and CP.generator_as_registered():
        sys.exit(f"the generator is not the registered one, so nothing is calibrated under this registration: {CP.generator_as_registered()}")
    if not CP.REGISTERED_SIZE:
        print(f"CODE TEST: building at {CP.PEOPLE:,} people, not the registered {CP.REG['size']:,}. Nothing is written into sandbox/planted_100k.", flush=True)
        MOST = int(CP._arg("--most") or MOST)
    scratch = os.path.join(sys.argv[1], "calibrate")
    os.makedirs(scratch, exist_ok=True)
    path = os.path.join(CP.REGDIR, "planted_calibrated.json") if CP.REGISTERED_SIZE else os.path.join(scratch, f"planted_calibrated_codetest_{CP.PEOPLE}.json")
    if os.path.exists(path) and CP.REGISTERED_SIZE:
        sys.exit("planted_100k/planted_calibrated.json exists: kappa is calibrated once under this registration")
    doc = json.load(open(os.path.join(HERE, "planted.json")))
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
