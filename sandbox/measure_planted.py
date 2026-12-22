"""Measure every row of sandbox/planted_tests.json: the results of the planted paper that were NOT aimed at.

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
    e = es["planted"]["earnings"]
    r["flat"] = float(np.mean(e["penalty"][8:11]) - np.mean(e["penalty"][13:16]))    # event times 3, 4, 5 against 8, 9, 10
    r["mothers_birth_year"], r["fathers_birth_year"] = -e["women"]["P"][5], -e["men"]["P"][5]
    r["fathers_long_run"], r["fathers_long_run_se"] = -e["men"]["P"][T10], e["men"]["P_se"][T10]
    r["event_study_year_10"], r["truth_benchmark_year_10"] = e["penalty"][T10], e.get("planted", {}).get("penalty", [None] * 16)[T10]
    return r


def main():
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
    main()
