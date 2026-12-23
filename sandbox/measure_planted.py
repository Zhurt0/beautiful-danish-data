"""Measure the results of the planted paper that were NOT aimed at.

TWO REGISTRATIONS (see check_planted.py):

  python3 sandbox/measure_planted.py <scratch folder> --registration 100k [--planted <file>] [--reuse] [--keep] [--size <people>] [--extracts <folder>]
        the rows of sandbox/planted_100k/registration.json: the twelve rows of the closed registration with the same paper
        values and bands, the fathers' coefficient beside rows 2 and 3 as the noise floor, and the balanced sample as an
        extra row that is reported and not judged. Built one population at a time: the published seed, the development
        seeds 1 and 3, and the judgment seeds once each of them has been judged (check_planted.py --T ... --judgment).
        Rows are judged only at the calibrated kappa (planted_100k/planted_calibrated.json, the default); with another
        --planted file every row is printed and none is judged. Writes planted_100k/untargeted_results.json and
        UNTARGETED_RESULTS.md; with --size, into the scratch folder, marked as a test of the code.
  python3 sandbox/measure_planted.py <scratch folder>
        the registration at 10,000 people. It is CLOSED: the script says so and runs nothing. What follows describes it.

The rows, their bands and how each is read were fixed before any planted town existed (PLANTED_TESTS.md) and are only read
here. A row passes or misses; both are written, and nothing here stops a build. Each town is built twice in the scratch
folder, as planted.json says and with the switch off (the null town): the published seed and four further seeds.

Run: python3 sandbox/measure_planted.py <scratch folder> [--reuse] [--keep]
Writes sandbox/planted_results.json (read by build.py for the page), sandbox/PLANTED_RESULTS.md and the table between the
two markers in sandbox/README.md. The towns of the four further seeds are deleted afterwards unless --keep is given."""
import datetime, json, os, shutil, sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "loop"))
sys.path.insert(0, os.path.join(HERE, "loop", "benchmarks"))
import check_planted as CP   # noqa: E402   (reads --registration and --size, and sets the size for generate.py)
from check_planted import SEED, out, towns   # noqa: E402

MORE_SEEDS = [1, 3, 4, 5]   # the first four seeds of the loop's list on which the generator's own checks pass
T10 = 15                    # place of event time 10 in the event study's lists (they start at -5)


def one(job):
    """All the numbers of one seed: the answer key of the planted town, and the event studies on both towns."""
    scratch, seed, sample = job
    from sbdata import SB
    from designs import child_penalty
    t10, (b0, b1) = sample["event_time"], sample["first_births"]
    town = os.path.dirname(os.path.dirname(out(scratch, "planted", seed)))
    key = pd.read_csv(os.path.join(town, "files", "sandbox", json.load(open(os.path.join(town, "data", "sandbox.json")))["planted"]["truth"]["key_file"]), dtype={"PNR": str})
    at = key[(key.FIRST_BIRTH >= b0) & (key.FIRST_BIRTH <= b1) & (key.YEAR - key.FIRST_BIRTH == t10)]
    pen = lambda g: float((g.LOENMV_13_WITHOUT_HER_LOAD - g.LOENMV_13).sum() / g.LOENMV_13_WITHOUT_HER_LOAD.sum())
    r = {"seed": seed, "mothers": int(len(at)), "key": pen(at), "participation": float(1 - (at.LOENMV_13 > 0).sum() / (at.LOENMV_13_WITHOUT_HER_LOAD > 0).sum()),
         "with_wages": int((at.LOENMV_13 > 0).sum()), "with_wages_on_key": int((at.LOENMV_13_WITHOUT_HER_LOAD > 0).sum()),
         "by_children": [{"children": int(n), "mothers": int(len(g)), "penalty": pen(g)} for n, g in at.groupby("CHILDREN")]}
    n, p = np.array([c["children"] for c in r["by_children"]], float), np.array([c["penalty"] for c in r["by_children"]])
    w = np.array([c["mothers"] for c in r["by_children"]], float)
    r["step"] = float((w * n * p).sum() / (w * n * n).sum())                    # line through the origin, each group weighted by its mothers
    es = {}
    for kind in ("null", "planted"):
        sb = SB(out(scratch, kind, seed))
        hours = sb.panel("IDAN", None, ["PNR", "LOENTIMER"]).groupby(["PNR", "YEAR"], as_index=False).LOENTIMER.sum()
        hours = hours[hours.LOENTIMER > 0]
        rate = hours.merge(sb.panel("IND", None, ["PNR", "LOENMV_13"]), on=["PNR", "YEAR"])
        rate = rate[rate.LOENMV_13 > 0].assign(Y=lambda d: d.LOENMV_13 / d.LOENTIMER)
        es[kind] = {"hours": child_penalty(sb, hours.rename(columns={"LOENTIMER": "Y"})), "rate": child_penalty(sb, rate)}
        if kind == "planted":
            es[kind]["earnings"] = child_penalty(sb)
    for k in ("hours", "rate"):
        r[k] = es["planted"][k]["penalty"][T10] - es["null"][k]["penalty"][T10]
        r[k + "_planted"], r[k + "_null"] = es["planted"][k]["penalty"][T10], es["null"][k]["penalty"][T10]
        r[k + "_mothers"] = es["planted"][k]["women"]["n"][T10]
        r[k + "_fathers_floor"] = -es["planted"][k]["men"]["P"][T10] + es["null"][k]["men"]["P"][T10]   # fathers, planted minus null, a penalty when above zero: noise
    e = es["planted"]["earnings"]
    r["flat"] = float(np.mean(e["penalty"][8:11]) - np.mean(e["penalty"][13:16]))    # event times 3, 4, 5 against 8, 9, 10
    r["mothers_birth_year"], r["fathers_birth_year"] = -e["women"]["P"][5], -e["men"]["P"][5]
    r["fathers_long_run"], r["fathers_long_run_se"] = -e["men"]["P"][T10], e["men"]["P_se"][T10]
    r["event_study_year_10"], r["truth_benchmark_year_10"] = e["penalty"][T10], e.get("planted", {}).get("penalty", [None] * 16)[T10]
    return r


def balanced(scratch, seed):
    """The extra row of the registration at 100,000: the event study on a balanced panel, as the paper has it. Parents with a
    first birth in 2013 to 2015 and an IND row in each of the 16 years from five before to ten after. Reported, not judged."""
    from sbdata import SB
    from designs import child_penalty, answer_key, people
    r = {}
    keep = None
    for kind in ("planted", "null"):
        sb = SB(out(scratch, kind, seed))
        d = sb.panel("IND", None, ["PNR", "ERHVERVSINDK_13"]).rename(columns={"ERHVERVSINDK_13": "Y"})
        if keep is None:   # the same parents in both populations: people and births are the same
            ppl = people(sb)
            first = pd.concat([ppl[ppl.MOR_ID != ""].groupby("MOR_ID").FOED_DAG.min(), ppl[ppl.FAR_ID != ""].groupby("FAR_ID").FOED_DAG.min()]).dt.year
            first = first[~first.index.duplicated() & first.index.isin(ppl.index)]
            first = first[(first >= 2013) & (first <= 2015)]
            t = d.YEAR - d.PNR.map(first)
            rows = d[t.between(-5, 10)].groupby("PNR").size()
            keep = set(rows.index[rows == 16])
        d = d[d.PNR.isin(keep)]
        e = child_penalty(sb, d, births=(2013, 2015), ages=None)
        r[kind] = e["penalty"][T10]
        r["mothers"], r["fathers"] = e["women"]["n"][T10], e["men"]["n"][T10]
        if kind == "planted":
            key = answer_key(sb)
            m = d.merge(key, on=["PNR", "YEAR"], how="left")
            m["G"] = (m.LOENMV_13_WITHOUT_HER_LOAD - m.LOENMV_13).fillna(0.0)
            m["t"] = m.YEAR - m.PNR.map(first)
            at = m[(m.t == 10) & m.PNR.map(ppl.KOEN).eq(2)]
            r["key_plain_ratio"] = float(at.G.sum() / (at.Y.sum() + at.G.sum()))
            eg = child_penalty(sb, m.assign(Y=m.Y + m.G)[["PNR", "YEAR", "Y"]], births=(2013, 2015), ages=None)
            r["key_gaps_through_the_regression"] = (eg["women"]["alpha"][T10] - e["women"]["alpha"][T10]) / e["women"]["counterfactual"][T10]
            a_pl, cf = e["women"]["alpha"][T10], e["women"]["counterfactual"][T10]
        else:
            r["T_on_this_sample"] = (e["women"]["alpha"][T10] - a_pl) / cf - r["key_gaps_through_the_regression"]
    r["paired"] = r["planted"] - r["null"]
    return r


def main_100k():
    """The untargeted rows under sandbox/planted_100k/registration.json. One population at a time."""
    REG, scratch, reuse = CP.REG, sys.argv[1], "--reuse" in sys.argv
    U = REG["untargeted"]
    cal = os.path.join(CP.REGDIR, "planted_calibrated.json")
    path = CP._arg("--planted") or cal
    if not os.path.exists(path):
        sys.exit("there is no planted_100k/planted_calibrated.json yet: calibrate first, or give a planted.json with --planted (then no row is judged)")
    doc = json.load(open(path))
    entry = [e for e in doc["effects"] if e["parameter"] == "kappa"][0]
    assert doc.get("on") and entry["value"], "the planted.json given plants nothing"
    kappa_of = lambda f: [e for e in json.load(open(f))["effects"] if e["parameter"] == "kappa"][0]["value"]
    judged_kappa = CP.REGISTERED_SIZE and os.path.exists(cal) and kappa_of(cal) == entry["value"]
    jt = os.path.join(CP.REGDIR, "judgment_T.json")
    done = json.load(open(jt))["seeds"] if CP.REGISTERED_SIZE and os.path.exists(jt) else {}
    judged_seeds = [s for s in REG["judgment_seeds"] if str(s) in done]
    more = [s for s in REG["development_seeds"] if s != SEED] + (judged_seeds if len(judged_seeds) == len(REG["judgment_seeds"]) else [])
    waiting = [s for s in REG["judgment_seeds"] if s not in more]
    if CP.REGISTERED_SIZE and (CP.generator_as_registered() or CP.estimator_hash_100k() != REG["estimator"]["sha256"]):
        sys.exit(f"the generator or the event study is not the registered one, so nothing is measured under this registration: {CP.generator_as_registered() or 'designs.py'}")
    # Extracts are numbers taken from pairs that no longer exist. They are taken only if their sha256 is the one pinned in
    # planted_100k/extracts_sha256.json, and if the record of the pair they came from (judgment_T.json for a judgment seed,
    # calibrated_T_seed_<seed>.json beside the extract for the others) says: this seed, size and kappa, the registered
    # estimator, the registered generator. (Review of 23 December 2026: before, seed, size and kappa were all that was asked.)
    pins = json.load(open(os.path.join(CP.REGDIR, "extracts_sha256.json")))["files"] if CP.REGISTERED_SIZE and os.path.exists(os.path.join(CP.REGDIR, "extracts_sha256.json")) else None

    def pinned(f):
        name = os.path.basename(f)
        if pins is None or name not in pins or CP._sha(f) != pins[name]["sha256"]:
            sys.exit(f"the extract {name} is not the file pinned in planted_100k/extracts_sha256.json: it is not read")

    def pair_record(s, kept):
        if s in REG["judgment_seeds"]:
            rec = done.get(str(s))
        else:
            f = os.path.join(os.path.dirname(kept), f"calibrated_T_seed_{s}.json")
            if not os.path.exists(f):
                sys.exit(f"no record of the pair of seed {s} beside its extract ({os.path.basename(f)})")
            pinned(f)
            rec = json.load(open(f))
        ok = rec and rec.get("built", True) and rec["seed"] == s and rec["people"] == CP.PEOPLE and rec["kappa"] == entry["value"] and rec["estimator_as_registered"] and not rec["generator_files_that_differ_from_the_registration"]
        if not ok:
            sys.exit(f"the record of the pair of seed {s} does not say this seed, size and kappa with the registered estimator and generator: its extract is not read")

    R = {}
    extracts = CP._arg("--extracts")   # a folder of numbers taken from pairs that were built, measured with one() and balanced() and deleted (untargeted_seed_<seed>_<people>.json)
    for s in [SEED] + more:
        kept = extracts and os.path.join(extracts, f"untargeted_seed_{s}_{CP.PEOPLE}.json")
        if kept and os.path.exists(kept):
            if CP.REGISTERED_SIZE:
                pinned(kept)
                pair_record(s, kept)
            R[s] = json.load(open(kept))
            assert R[s]["seed"] == s and R[s]["kappa"] == entry["value"] and R[s]["people"] == CP.PEOPLE, f"the extract of seed {s} is of another seed, kappa or size"
            print(f"seed {s}: read from {kept}", flush=True)
            continue
        ok = CP.build_one(scratch, "null", s, reuse=reuse) and CP.build_one(scratch, "planted", s, doc=doc, reuse=reuse)
        assert ok, f"a population of seed {s} did not build"
        used = [e for e in json.load(open(os.path.join(os.path.dirname(os.path.dirname(out(scratch, "planted", s))), "sandbox", "planted.json")))["effects"] if e["parameter"] == "kappa"][0]["value"]
        assert used == entry["value"], f"the planted population of seed {s} in the scratch folder was built with kappa {used}, not {entry['value']}"
        R[s] = one((scratch, s, entry["sample"]))
        R[s]["balanced"] = balanced(scratch, s)
        print(f"seed {s}: measured", flush=True)
        if s != SEED and "--keep" not in sys.argv:
            for kind in ("null", "planted"):
                shutil.rmtree(os.path.join(scratch, kind, f"seed_{s}"), ignore_errors=True)
    pub, rest, all_seeds = R[SEED], [R[s] for s in more], [SEED] + more
    spread = lambda k: [round(min(r[k] for r in rest), 4), round(max(r[k] for r in rest), 4)] if rest else None
    mean_se = lambda k: (float(np.mean([R[s][k] for s in all_seeds])), float(np.std([R[s][k] for s in all_seeds], ddof=1) / np.sqrt(len(all_seeds))) if len(all_seeds) > 1 else None)
    total = pub["key"]
    vals = {1: ("participation", pub["participation"]), 2: ("hours", pub["hours"]), 3: ("rate", pub["rate"]), 5: ("flat", float(np.mean([R[s]["flat"] for s in all_seeds]))),
            6: ("mothers_birth_year", pub["mothers_birth_year"]), 7: ("fathers_birth_year", pub["fathers_birth_year"]), 8: ("step", pub["step"]), 9: ("fathers_long_run", pub["fathers_long_run"])}
    rows = []
    notes = CP.registration_notes()
    reworded = {int(i): dict(w, note_file=n["file"]) for n in notes for i, w in n.get("row_wording", {}).items()}   # words about the paper corrected in a dated note; bands and readings stay those of registration.json
    for t in U["rows"]:
        row = {k: t[k] for k in ("id", "result", "paper_value", "paper_text", "paper_page", "measured", "pass_band", "scored", "counts_as")}
        row.update(value=None, passed=None, other_seeds=None, note="")
        i = t["id"]
        if i in reworded:
            row["as_registered"] = {k: row[k] for k in ("paper_text", "paper_page")}
            row.update({k: reworded[i][k] for k in ("paper_text", "paper_page")}, corrected_by=reworded[i]["note_file"])
        if i in vals:
            k, v = vals[i]
            row["value"], row["other_seeds"] = round(v, 4), spread(k)
            if i == 9:
                se = pub["fathers_long_run_se"]
                row["passed"] = bool(abs(v) <= 2 * se)
                row["note"] = f"standard error {se:.4f}; two standard errors {2 * se:.4f}"
            else:
                row["passed"] = bool(t["band_low"] <= v <= t["band_high"])
            if i == 1:
                row["note"] = f"{pub['with_wages']} of the {pub['mothers']} mothers have wages; {pub['with_wages_on_key']} would without their own load"
            if i in (2, 3):
                m, se = mean_se(k)
                floor = pub[k + "_fathers_floor"]
                near = min(abs(v - t["band_low"]), abs(v - t["band_high"]))
                row.update(fathers_noise_floor=round(floor, 4), mean_over_pairs=round(m, 4), se_over_pairs=None if se is None else round(se, 4), pairs=len(all_seeds))
                row["note"] = (f"penalty {pub[k + '_planted']:.4f} in the planted population, {pub[k + '_null']:.4f} in the null population; {pub[k + '_mothers']} mothers at year 10; noise floor (fathers, planted minus null): {floor:+.4f}; "
                               f"mean over the {len(all_seeds)} pairs built {m:.4f}" + ("" if se is None else f" (standard error {se:.4f})") + ("; the verdict cannot be told from noise: the nearer end of the band is closer than the fathers' coefficient" if near < abs(floor) else ""))
            if i == 5:
                row["note"] = f"mean of the {len(all_seeds)} planted populations built (seeds {all_seeds}); published seed alone {pub['flat']:.4f}"
                row["other_seeds"] = spread("flat")
            if i == 8:
                row["note"] = "; ".join(f"{c['children']} children: {c['penalty']:.3f} ({c['mothers']} mothers)" if c["children"] > 1 else f"1 child: {c['penalty']:.3f} ({c['mothers']} mothers)" for c in pub["by_children"])
        elif i == 4:
            v = (pub["participation"] + pub["hours"] + pub["rate"]) / total
            row["value"], row["passed"] = round(v, 4), bool(t["band_low"] <= v <= t["band_high"])
            row["other_seeds"] = [round(f(((r["participation"] + r["hours"] + r["rate"]) / r["key"]) for r in rest), 4) for f in (min, max)] if rest else None
            row["note"] = (f"({pub['participation']:.4f} + {pub['hours']:.4f} + {pub['rate']:.4f}) / {total:.4f}; from the paper's figures: (0.097 + 0.130 + 0.091) / 0.194 = 0.318 / 0.194 = 1.64, "
                           "our sum and our ratio of Figure 1, panels A to D (p. 190); the paper prints neither 0.318 nor the ratio, and its footnote 7 (p. 189) says only that the three penalties do not sum up to the overall one")
        else:
            row["note"] = {10: "not measured", 11: "absent: the population has no mechanism for it", 12: "cannot appear: the effect is a step per child, and the population has 18 years"}[i]
        if not judged_kappa:
            row["passed"] = None
        rows.append(row)
    b = pub["balanced"]
    extra = dict(U["extra_reported_row"], value=round(b["paired"], 4), passed=None, other_seeds=[round(f(r["balanced"]["paired"] for r in rest), 4) for f in (min, max)] if rest else None,
                 note=f"event study {b['planted']:.4f} in the planted population, {b['null']:.4f} in the null population, paired {b['paired']:.4f}; the key's plain ratio on the same {b['mothers']} mothers {b['key_plain_ratio']:.4f}; "
                      f"the key's gaps through the same regression {b['key_gaps_through_the_regression']:.4f}; {b['fathers']} fathers")
    named = [r for r in rows if r["id"] in U["named_test"]["rows"]]
    why = "" if judged_kappa else (f"CODE TEST at {CP.PEOPLE:,} people: no row is judged" if not CP.REGISTERED_SIZE else f"kappa {entry['value']} is not the calibrated kappa of planted_100k/planted_calibrated.json: every row is printed, none is judged")
    res = {"what": "The results of the planted paper that were not aimed at, under sandbox/planted_100k/registration.json; written by measure_planted.py --registration 100k; do not edit.",
           "made_on": datetime.date.today().isoformat(), "people": CP.PEOPLE, "kappa": entry["value"], "target": entry["target"], "judged": bool(judged_kappa), "not_judged_because": why,
           "earlier_tests": CP.earlier_tests(), "registration_notes": [n["file"] for n in notes],
           "published_seed": SEED, "other_seeds": more, "judgment_seeds_not_in_yet": waiting,
           "calibrated": {"value_on_the_answer_key": round(total, 4), "mothers": pub["mothers"], "other_seeds": spread("key")},
           "named_test": {"rows": U["named_test"]["rows"], "passes_if": U["named_test"]["passes_if"], "right_sign": sum(r["value"] > 0 for r in named), "in_band": sum(bool(r["passed"]) for r in named),
                          "passed": bool(all(r["value"] > 0 for r in named) and sum(bool(r["passed"]) for r in named) >= 2) if judged_kappa else None},
           "rows": rows, "extra_reported_row": extra, "limits": U["limits"], "per_seed": [R[s] for s in all_seeds]}
    target = CP.results_file("untargeted_results.json")
    json.dump(res, open(target, "w"), ensure_ascii=False, indent=1)
    word = lambda r: "not scored" if not r["scored"] else "not judged" if r["passed"] is None else "pass" if r["passed"] else "miss"
    paper = lambda r: (r["paper_text"] or format(r["paper_value"], ".3f")) + f" ({r['paper_page']})"
    rng = lambda r: "" if not r["other_seeds"] else format(r["other_seeds"][0], ".3f") + " to " + format(r["other_seeds"][1], ".3f")
    lines = ["| # | Result | Paper | Pass band | Published seed | Other seeds | Noise floor (fathers) | |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {r['result']} | {paper(r)} | {r['pass_band'] or ''} | {'' if r['value'] is None else format(r['value'], '.3f')} | {rng(r)} | {format(r['fathers_noise_floor'], '+.3f') if 'fathers_noise_floor' in r else ''} | {word(r)} |")
    lines.append(f"| B | {extra['result']} | {extra['paper']} | | {extra['value']:.3f} | {rng(extra)} | | reported, not judged |")
    nt = res["named_test"]
    text = "\n".join(lines) + "\n\n" + ("" if nt["passed"] is None else f"The named test (rows 1 to 3: all three of the right sign and at least two in their band): **{'pass' if nt['passed'] else 'miss'}** ({nt['right_sign']} of the right sign, {nt['in_band']} in band).\n\n") + \
        "\n".join(f"- Row {r['id']}: {r['note']}." for r in rows + [extra] if r["note"]) + "\n"
    head = f"# The planted child penalty at {CP.PEOPLE:,} people: what the population shows\n\nWritten by `measure_planted.py --registration 100k` on {res['made_on']}; do not edit. Rows and bands: `registration.json`, fixed before any planted population of this size existed. " + (f"**{why}.** " if why else "") + \
           f"Published seed {SEED}; other seeds {more}" + (f"; judgment seeds not in yet: {waiting}" if waiting else "") + f".\n\n**{res['earlier_tests']['words']}**" + ("".join(f" Words about the paper in row {i} are those of `{w['note_file']}`, a dated correction beside the registration; the registration's own are kept in `untargeted_results.json`." for i, w in sorted(reworded.items()))) + f"\n\nAimed at: the earnings penalty at year 10, {entry['target']}. On the answer key of the published seed with kappa {entry['value']}: {total:.4f} ({pub['mothers']} mothers).\n\nNot aimed at:\n\n"
    open(target.replace("untargeted_results", "UNTARGETED_RESULTS").replace(".json", ".md"), "w").write(head + text + "\nLimits:\n\n" + "\n".join("- " + x for x in res["limits"]) + "\n")
    print(head + text)


def main():
    if CP.CLOSED:
        sys.exit("measure_planted.py: nothing was run. Without --registration this is the table of the planted child penalty at 10,000 people, and that registration\n"
                 "is CLOSED as recorded (sandbox/GEO_NOTE.md). The registration that is open is at 100,000 people:\n"
                 "    python3 sandbox/measure_planted.py <scratch> --registration 100k      (sandbox/planted_100k/REGISTRATION.md)")
    scratch, reuse = sys.argv[1], "--reuse" in sys.argv
    tests = json.load(open(os.path.join(HERE, "planted_tests.json")))
    doc = json.load(open(os.path.join(HERE, "planted.json")))
    assert doc.get("on"), "planted.json says on: false: there is nothing to measure"
    entry = [e for e in doc["effects"] if e["parameter"] == "kappa"][0]
    all_seeds = [SEED] + MORE_SEEDS
    built = {}
    built.update(towns(scratch, [SEED], reuse=True))                              # the pair of the published seed is kept for check_planted.py
    for i in range(0, len(MORE_SEEDS), 2):                                        # four towns at a time
        built.update(towns(scratch, MORE_SEEDS[i:i + 2], reuse=reuse))
    assert all(built.values()), f"a town did not build: {built}"
    from multiprocessing import Pool
    with Pool(5) as pool:
        R = {r["seed"]: r for r in pool.map(one, [(scratch, s, entry["sample"]) for s in all_seeds])}
    pub, rest = R[SEED], [R[s] for s in MORE_SEEDS]
    spread = lambda k: [round(min(r[k] for r in rest), 4), round(max(r[k] for r in rest), 4)]
    total = pub["key"]
    vals = {1: ("participation", pub["participation"]), 2: ("hours", pub["hours"]), 3: ("rate", pub["rate"]), 5: ("flat", float(np.mean([R[s]["flat"] for s in all_seeds]))),
            6: ("mothers_birth_year", pub["mothers_birth_year"]), 7: ("fathers_birth_year", pub["fathers_birth_year"]), 8: ("step", pub["step"]), 9: ("fathers_long_run", pub["fathers_long_run"])}
    rows = []
    for t in tests["rows"]:
        row = {k: t[k] for k in ("id", "result", "paper_value", "paper_text", "paper_page", "measured", "pass_band", "scored", "counts_as")}
        row.update(value=None, passed=None, other_seeds=None, note="")
        i = t["id"]
        if i in vals:
            k, v = vals[i]
            row["value"], row["other_seeds"] = round(v, 4), spread(k)
            if i == 9:
                se = pub["fathers_long_run_se"]
                row["passed"] = bool(abs(v) <= 2 * se)
                row["note"] = f"standard error {se:.4f}; two standard errors {2 * se:.4f}"
            else:
                row["passed"] = bool(t["band_low"] <= v <= t["band_high"])
            if i == 1:
                row["note"] = f"{pub['with_wages']} of the {pub['mothers']} mothers have wages; {pub['with_wages_on_key']} would without their own load"
            if i in (2, 3):
                row["note"] = f"penalty {pub[k + '_planted']:.4f} in the planted town, {pub[k + '_null']:.4f} in the null town; {pub[k + '_mothers']} mothers at year 10"
            if i == 5:
                row["note"] = "mean of the published seed and the four further seeds; published seed alone " + f"{pub['flat']:.4f}"
                row["other_seeds"] = spread("flat")
            if i == 8:
                row["note"] = "; ".join(f"{c['children']} children: {c['penalty']:.3f} ({c['mothers']} mothers)" if c["children"] > 1 else f"1 child: {c['penalty']:.3f} ({c['mothers']} mothers)" for c in pub["by_children"])
        elif i == 4:
            v = (pub["participation"] + pub["hours"] + pub["rate"]) / total
            row["value"], row["passed"] = round(v, 4), bool(t["band_low"] <= v <= t["band_high"])
            row["other_seeds"] = [round(f(((r["participation"] + r["hours"] + r["rate"]) / r["key"]) for r in rest), 4) for f in (min, max)]
            row["note"] = f"({pub['participation']:.4f} + {pub['hours']:.4f} + {pub['rate']:.4f}) / {total:.4f}; the paper: 0.318 / 0.194 = 1.64"
        else:
            row["note"] = {10: "not measured", 11: "absent: the town has no mechanism for it", 12: "cannot appear: the effect is a step per child, and the town has 18 years"}[i]
        rows.append(row)
    named = [r for r in rows if r["id"] in tests["named_test"]["rows"]]
    res = {"what": "The results of the planted paper that were not aimed at, measured by sandbox/measure_planted.py. The rows, bands and readings are those of planted_tests.json, fixed before any planted town existed.",
           "made_on": datetime.date.today().isoformat(), "kappa": entry["value"], "target": entry["target"], "published_seed": SEED, "other_seeds": MORE_SEEDS,
           "calibrated": {"value_on_the_answer_key": round(total, 4), "mothers": pub["mothers"], "other_seeds": spread("key"),
                          "event_study_year_10_published_seed": round(pub["event_study_year_10"], 4), "planted_value_for_the_benchmark_sample_year_10": round(pub["truth_benchmark_year_10"], 4)},
           "named_test": {"rows": tests["named_test"]["rows"], "passes_if": tests["named_test"]["passes_if"], "right_sign": sum(r["value"] > 0 for r in named), "in_band": sum(bool(r["passed"]) for r in named),
                          "passed": bool(all(r["value"] > 0 for r in named) and sum(bool(r["passed"]) for r in named) >= 2)},
           "rows": rows, "limits": tests["limits_printed_with_the_table"], "per_seed": [R[s] for s in all_seeds]}
    json.dump(res, open(os.path.join(HERE, "planted_results.json"), "w"), ensure_ascii=False, indent=1)
    # the same as a table
    word = lambda r: "not scored" if not r["scored"] else "pass" if r["passed"] else "miss"
    paper = lambda r: (r["paper_text"] or format(r["paper_value"], ".3f")) + f" ({r['paper_page']})"
    lines = ["| # | Result | Paper | Pass band | Datamark | Four other seeds | |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {r['result']} | {paper(r)} | {r['pass_band'] or ''} | {'' if r['value'] is None else format(r['value'], '.3f')} | {'' if not r['other_seeds'] else format(r['other_seeds'][0], '.3f') + ' to ' + format(r['other_seeds'][1], '.3f')} | {word(r)} |")
    nt = res["named_test"]
    text = "\n".join(lines) + f"\n\nThe named test (rows 1 to 3: all three of the right sign and at least two in their band): **{'pass' if nt['passed'] else 'miss'}** ({nt['right_sign']} of the right sign, {nt['in_band']} in band).\n\n" + \
        "\n".join(f"- Row {r['id']}: {r['note']}." for r in rows if r["note"]) + "\n"
    head = f"# The planted child penalty: what the town shows\n\nWritten by `measure_planted.py` on {res['made_on']}; do not edit. The rows and bands were fixed in `PLANTED_TESTS.md` before any planted town existed. " \
           f"Datamark is the published town (seed {SEED}); the four other seeds are {', '.join(map(str, MORE_SEEDS))}, each built with and without the effect.\n\n" \
           f"Aimed at: the earnings penalty at year 10, {entry['target']}. On the answer key of the published town: {total:.4f} ({pub['mothers']} mothers); on the four other seeds with the same kappa: {spread('key')[0]:.3f} to {spread('key')[1]:.3f}.\n\nNot aimed at:\n\n"
    open(os.path.join(HERE, "PLANTED_RESULTS.md"), "w").write(head + text + "\nLimits:\n\n" + "\n".join("- " + x for x in res["limits"]) + "\n")
    a, b = "<!-- planted results: written by measure_planted.py -->", "<!-- end of planted results -->"
    readme = open(os.path.join(HERE, "README.md")).read()
    if a in readme and b in readme:
        open(os.path.join(HERE, "README.md"), "w").write(readme[:readme.index(a) + len(a)] + "\n" + text + readme[readme.index(b):])
    print(head + text)
    if "--keep" not in sys.argv:
        for s in MORE_SEEDS:
            for kind in ("null", "planted"):
                shutil.rmtree(os.path.join(scratch, kind, f"seed_{s}"), ignore_errors=True)
        print("the towns of the four further seeds are deleted")


if __name__ == "__main__":
    main_100k() if CP.REG is not None else main()
