"""Find kappa, the one calibrated number of the planted child penalty, by bisection.

kappa is what each child takes from a mother's effective earnings potential (generate.py, ind() and hourly()). It is set so
that the long-run child penalty in earnings, read off the population's answer key for the sample named in planted.json, is
the target in planted.json. The answer key is exact for the seed, so the search follows no noise of an estimator. Only the
published seed is used. Each step builds the whole population in the scratch folder with a trial value in a copy of
planted.json; sandbox/out and the published files are not touched.

TWO REGISTRATIONS (see check_planted.py):

  python3 sandbox/calibrate_planted.py <scratch folder> --registration 100k [--write | --write-steps] [--size <people> [--most <builds>]]
        the registration of sandbox/planted_100k/REGISTRATION.md: 100,000 people, one build at a time (about 15 minutes
        each). The search is the one of sandbox/planted_100k/AMENDMENT_1.md (amendment_1.json, read here): bisection
        between 0.2 and 0.2525, values of four decimals, stopped within 0.002 of the target, after 8 builds, or when the
        bracket cannot be halved; the upper end is not built again at the registered size (its value on the key is in
        dev_T.json). Every step is kept in <scratch folder>/calibrate/steps.json as it is built, so a search that was
        interrupted goes on where it stopped. --write puts the value, the value reached and the steps into
        sandbox/planted_100k/planted_calibrated.json, a whole planted.json with "on": true, and the record of the
        search into sandbox/planted_100k/calibration.json; sandbox/planted.json is NOT touched (it stays "on": false
        until the owner releases). --size builds at another size to test the code and writes into the scratch folder
        only; --most then shortens the search.
  python3 sandbox/calibrate_planted.py <scratch folder>
        the registration at 10,000 people. It is CLOSED: the script says so and runs nothing. The value found there was
        0.252539 (runs/scratch_plant/calibrate_steps.json) and is not carried over.

--write-steps writes from the steps of a search already run (<scratch folder>/calibrate/steps.json), without building."""
import datetime, json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "loop"))
sys.path.insert(0, HERE)
import seeds   # noqa: E402
import check_planted as CP   # noqa: E402   (reads --registration and --size, and sets the size for generate.py)

AMEND = json.load(open(os.path.join(CP.REGDIR, "amendment_1.json")))["search"] if CP.REG is not None else {}
LOW, HIGH, CLOSE, MOST = AMEND.get("low", 0.0), AMEND.get("high", 0.4), AMEND.get("close", 0.0005), AMEND.get("most_builds", 14)   # the bracket for kappa, how close to the target is enough, and the most builds
DECIMALS = AMEND.get("decimals", 6)   # the trial values of kappa are rounded to this many decimals


SECONDS = {}


def reached(scratch, doc, kappa, seed):
    trial = json.loads(json.dumps(doc))
    trial["on"] = True
    for e in trial["effects"]:
        if e["parameter"] == "kappa":
            e["value"] = kappa
    os.environ.pop("DATAMARK_PLANT", None)
    CP.wait_for_other_builds()
    t0 = time.time()
    assert seeds.build(scratch, seed, planted=trial), "the town did not build"
    SECONDS[kappa] = round(time.time() - t0)
    return json.load(open(os.path.join(scratch, f"seed_{seed}", "data", "sandbox.json")))["planted"]["truth"]


def write(path, doc, entry, steps, version, seed, stopped=None):
    """Put the value, the value reached and every step into the calibrated planted.json, switch the effects on, and write the record of the search beside it."""
    full, steps = steps, [{k: v for k, v in s.items() if k != "truth"} for s in steps]   # what the generator printed about each step goes into calibration.json only
    best = min(steps, key=lambda s: abs(s["reached"] - entry["target"]))
    order = sorted(steps, key=lambda s: s["kappa"])
    doc["on"] = True
    entry["value"], entry["value_reached"] = best["kappa"], best["reached"]
    entry["calibration"] = {"method": f"bisection on the answer key, in the bracket {LOW} to {HIGH}, trial values of {DECIMALS} decimals, stopped within {CLOSE} of the target, after {MOST} builds or when the bracket cannot be halved; the step closest to the target is kept (sandbox/planted_100k/AMENDMENT_1.md)",
                            "stopped": stopped,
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
    below, above = [s for s in order if s["kappa"] < best["kappa"]], [s for s in order if s["kappa"] > best["kappa"]]
    near = ([below[-1]] if below else []) + [best] + ([above[0]] if above else [])
    slope = (near[-1]["reached"] - near[0]["reached"]) / (near[-1]["kappa"] - near[0]["kappa"]) if len(near) > 1 else None
    rec = {"what": "The calibration of kappa, the one calibrated number of the planted child penalty, at 100,000 people on the answer key of the published seed (sandbox/planted_100k/REGISTRATION.md section 3, with the search of AMENDMENT_1.md). Written by calibrate_planted.py --registration 100k --write; do not edit. The value is NOT in sandbox/planted.json, which stays \"on\": false with kappa 0.0 until the owner releases; the whole calibrated planted.json is planted_calibrated.json beside this file.",
           "date": datetime.date.today().isoformat(), "people": CP.PEOPLE, "seed": int(seed), "generator_version": version, "generator_commit": CP.REG["generator"]["commit"],
           "generator_files_that_differ_from_the_registration": CP.generator_as_registered(),
           "target": entry["target"], "target_page": entry["page"], "citation": entry["citation"], "measured_on": entry["measured_on"], "sample": entry["sample"],
           "search": {"low": LOW, "high": HIGH, "close": CLOSE, "most_builds": MOST, "decimals": DECIMALS},
           "kappa": best["kappa"], "value_reached_on_the_key": best["reached"], "reached_minus_target": round(best["reached"] - entry["target"], 4),
           "within_0.002_of_the_target": abs(best["reached"] - entry["target"]) <= 0.002, "within_0.005_of_the_target_(acceptance, check 5)": abs(best["reached"] - entry["target"]) <= 0.005,
           "stopped": stopped, "builds_of_this_search": sum(1 for s in steps if s.get("built", True) is True),
           "monotone_over_the_steps": entry["calibration"]["monotone"],
           "precision": {"kappa_is_given_to_decimals": DECIMALS, "the_key_is_printed_by_the_generator_to_decimals": 4,
                         "steps_next_to_the_kept_one": near, "change_of_the_key_per_0.0001_of_kappa_between_them": None if slope is None else round(slope * 0.0001, 6),
                         "words": "kappa is one of the values that was built, so the value reached is the answer key of that very population and not an interpolation. Finer digits of kappa would claim more than the search found: it stopped at the first step inside the stop distance, and the key moves in small jumps."},
           "not_looked_at": "T, an event study or any judgment seed. No judgment seed was built. The search read one number per build: planted.truth.reached in data/sandbox.json of the published seed.",
           "steps_in_the_order_built": full}
    if not CP.REGISTERED_SIZE:
        rec["CODE_TEST"] = doc["CODE_TEST"]
    rp = os.path.join(CP.REGDIR, "calibration.json") if CP.REGISTERED_SIZE else os.path.join(os.path.dirname(path), f"calibration_codetest_{CP.PEOPLE}.json")
    json.dump(rec, open(rp, "w"), ensure_ascii=False, indent=1)
    open(rp, "a").write("\n")
    print(f"written to {rp}")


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
    sfile = os.path.join(scratch, "steps.json")
    kept = json.load(open(sfile)) if os.path.exists(sfile) else {"steps": [], "stopped": None}
    if "--write-steps" in sys.argv:   # the search was already run without --write: take its steps from the scratch folder
        write(path, doc, entry, kept["steps"], version, seed, kept["stopped"])
        sys.exit()
    target, steps = entry["target"], kept["steps"]

    def step(kappa):
        """The value on the key at this kappa: from the steps already kept, or from a build."""
        old = [s for s in steps if s["kappa"] == kappa]
        if old:
            print(f"kappa {kappa}: {old[0]['reached']} (kept from before)", flush=True)
            return old[0]["reached"]
        t = reached(scratch, doc, kappa, int(seed))
        steps.append({"kappa": kappa, "reached": t["reached"], "mothers": t["mothers"], "built": True, "seconds": SECONDS.get(kappa), "truth": t})
        json.dump({"steps": steps, "stopped": None}, open(sfile, "w"), indent=1)
        print(f"kappa {kappa}: {t['reached']} (target {target}, {t['mothers']} mothers)", flush=True)
        return t["reached"]

    builds = lambda: sum(1 for s in steps if s["built"] is True)
    known = AMEND.get("high_is_known")
    if CP.REGISTERED_SIZE and known and not [s for s in steps if s["kappa"] == HIGH]:   # the upper end was built for the development T; it is read, not built again
        d = json.load(open(os.path.join(CP.REGDIR, known["file"])))["seeds"][str(seed)]
        assert d["kappa"] == HIGH and d["people"] == CP.PEOPLE and d["built"] and not d["generator_files_that_differ_from_the_registration"] and d["key_value_reached"]["reached"] == known["reached"], "the upper end in dev_T.json is not the one of the amendment"
        steps.append({"kappa": HIGH, "reached": d["key_value_reached"]["reached"], "mothers": d["key_value_reached"]["mothers"], "built": f"not built again: the planted population of the published seed at this kappa was built for the development T on {d['date']}; value from sandbox/planted_100k/{known['file']}"})
        print(f"kappa {HIGH}: {steps[-1]['reached']} (from {known['file']}, not built again)", flush=True)
    lo, hi, stopped = LOW, HIGH, None
    assert step(hi) > target, "the upper end of the bracket does not reach the target"
    if abs(step(lo) - target) <= CLOSE:
        stopped = f"within {CLOSE} of the target"
    elif step(lo) > target:   # the lower end is above the target as well: the bracket becomes 0.0 (where the penalty is 0 by construction) to the lower end
        lo, hi = 0.0, lo
    while stopped is None:
        mid = round((lo + hi) / 2, DECIMALS)
        if mid in (lo, hi):
            stopped = f"the bracket {lo} to {hi} cannot be halved at {DECIMALS} decimals: the search can no longer improve"
        elif builds() >= MOST and not [s for s in steps if s["kappa"] == mid]:
            stopped = f"{MOST} builds used"
        else:
            r = step(mid)
            if abs(r - target) <= CLOSE:
                stopped = f"within {CLOSE} of the target"
            lo, hi = (mid, hi) if r < target else (lo, mid)
    json.dump({"steps": steps, "stopped": stopped}, open(sfile, "w"), indent=1)
    print("closest:", {k: v for k, v in min(steps, key=lambda s: abs(s["reached"] - target)).items() if k != "truth"}, "| builds:", builds(), "| stopped:", stopped)
    if "--write" in sys.argv:
        write(path, doc, entry, steps, version, seed, stopped)
