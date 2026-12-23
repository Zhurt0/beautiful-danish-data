"""The acceptance tests of the planted effect (sandbox/PLANTED_TESTS.md, tests 1 to 9, and test 6b of
sandbox/PLANTED_AMENDMENTS.md). A failure stops the release.

CLOSED since the new geography: while sandbox/GEO_NOTE.md exists this script says so and runs nothing, because the
generator no longer writes the files of sandbox/null_md5.json. What follows describes the tests as they were run.

The published seed is built twice in a scratch folder, through sandbox/loop/seeds.py so that sandbox/out, the zips and
data/sandbox.json are left alone: once with the switch off (DATAMARK_PLANT=0, the null town) and once as planted.json says.

Run: python3 sandbox/check_planted.py <scratch folder> [--reuse]      (two builds, about two minutes; --reuse keeps towns already there)
While planted.json says "on": false only test 1 applies: the generator must still write the town of sandbox/null_md5.json.

Test 6 failed as written on the published seed and is recorded so (Amendment 1); it is still run and printed here. Test 6b
replaces it as the test of recovery that decides the release. It is run alone, one seed or several at a time:

     python3 sandbox/check_planted.py <scratch folder> --6b <seed> [<seed> ...] [--planted <file>] [--reuse] [--keep]

Only the four seeds fixed in sandbox/planted_amendments.json count, and the published seed may be run for the record (it was
seen before 6b was written and does not count); any other seed is refused. --planted names a planted.json to build with
(the calibrated one, while the committed one still says "on": false). Each seed is built twice (about two minutes); the
towns of the four seeds are deleted afterwards unless --keep is given. Results go to sandbox/planted_6b_results.json."""
import csv, hashlib, inspect, json, os, re, shutil, subprocess, sys
from collections import defaultdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "loop"))
sys.path.insert(0, os.path.join(HERE, "loop", "benchmarks"))
SAME = ("BEF", "UDDA", "DOD", "LMDB", "KRSI", "KRAF", "KRKO", "KRAN", "T_TUMOR", "UDFK", "REAL")          # registers the effect may not touch
WEALTH = ("BANKAKT", "KURSAKT", "OBLAKT", "PANTAKT", "KOEJD", "BANKGAELD", "OBLGAELD", "PANTGAELD", "EJENDOMSVURDERING", "QAKTIVF_NY05", "QPASSIVN", "FORMREST_NY05", "INDESTPI")
MEN_SAME = ("LOENMV_13", "PERINDKIALT_13", "SKATMVIALT_13", "DISPON_13")
DOCS = ("planted_child_penalty.csv",)                                                                       # documentation that only the planted town has
AMEND = json.load(open(os.path.join(HERE, "planted_amendments.json")))
T6B = AMEND["amendments"][0]["test_6b"]
SEEDS_6B = T6B["seeds"]                                                                                     # the four seeds on which test 6b is judged
RESULTS_6B = os.path.join(HERE, "planted_6b_results.json")
SEED = int(re.search(r'VERSION, N0, SEED = "[^"]+", [\d_]+, (\d+)', open(os.path.join(HERE, "generate.py")).read()).group(1))
PEOPLE = int(os.environ.get("DATAMARK_N") or re.search(r'VERSION, N0, SEED = "[^"]+", ([\d_]+), \d+', open(os.path.join(HERE, "generate.py")).read()).group(1))   # the size the towns are built at, as generate.py reads it
CLOSED = os.path.join(HERE, "GEO_NOTE.md")   # there from the commit of the new geography: the registration these tests belong to is closed
AT_ONCE = 1 if PEOPLE >= 50_000 else 4   # a build of 50,000 people or more takes most of the memory of an 18 GB machine: one at a time


def _build(job):
    scratch, kind, seed, reuse, planted = job
    import seeds
    town = os.path.join(scratch, kind, f"seed_{seed}")
    about = os.path.join(town, "data", "sandbox.json")
    if reuse and os.path.exists(about) and json.load(open(about)).get("start") == PEOPLE:   # a town of another size is built again
        return True
    os.makedirs(os.path.join(scratch, kind), exist_ok=True)
    if kind == "null":
        os.environ["DATAMARK_PLANT"] = "0"
    else:
        os.environ.pop("DATAMARK_PLANT", None)
    return seeds.build(os.path.join(scratch, kind), seed, planted=planted)


def results_6b():
    return json.load(open(RESULTS_6B))["seeds"] if os.path.exists(RESULTS_6B) else {}


def towns(scratch, seeds_, kinds=("null", "planted"), reuse=False, planted=None, for_6b=False):
    """Build the towns asked for, at most four at a time (one at a time from 50,000 people). Returns {(kind, seed): built without an error}.
    planted: a planted.json as a dictionary, used in place of sandbox/planted.json (seeds.build).
    A planted town of one of the four seeds of test 6b is built by test 6b only, until 6b has a result for that seed:
    nobody is to see such a town before the test has been run on it (PLANTED_AMENDMENTS.md, Amendment 1)."""
    early = [s for s in seeds_ if s in SEEDS_6B and "planted" in kinds and not for_6b and str(s) not in results_6b()]
    if early:
        sys.exit(f"seeds {early} are kept unseen for test 6b (sandbox/PLANTED_AMENDMENTS.md): run  check_planted.py <scratch> --6b {' '.join(map(str, early))}  first")
    jobs = [(scratch, k, s, reuse, planted) for s in seeds_ for k in kinds]
    with Pool(min(AT_ONCE, len(jobs))) as p:
        return dict(zip([(k, s) for _, k, s, _, _ in jobs], p.map(_build, jobs)))


def out(scratch, kind, seed=SEED):
    return os.path.join(scratch, kind, f"seed_{seed}", "sandbox", "out")


def md5s(folder):
    return {f: hashlib.md5(open(os.path.join(folder, f), "rb").read()).hexdigest() for f in sorted(os.listdir(folder)) if f.endswith(".csv") and not f.startswith(".")}


def table(path):
    with open(path, newline="") as fh:
        r = csv.reader(fh)
        head = next(r)
        return head, list(r)


def shape(v):
    return "empty" if v == "" else "whole number" if re.fullmatch(r"-?\d+", v) else "number" if re.fullmatch(r"-?\d*\.\d+", v) else "date" if re.fullmatch(r"\d{4}-\d\d-\d\d", v) else "text"


def g5(a):   # the age groups in which generate.py deals incomes
    return "80-00" if a >= 80 else f"{a // 5 * 5}-{a // 5 * 5 + 4}"


def estimator_hash():
    """The benchmark's event study and the planted value it reads from the key, as code: test 6b is judged with the functions
    as they stood when it was written (the hash is in planted_amendments.json)."""
    import designs
    return hashlib.sha256("".join(inspect.getsource(getattr(designs, f)) for f in T6B["estimator"]["functions"]).encode()).hexdigest()


def test_6b(scratch, seed, doc, reuse=False, keep=False):
    """Test 6b on one seed (PLANTED_AMENDMENTS.md, Amendment 1): the benchmark's event study as it stands (child_penalty with
    its own outcome and sample), planted town minus null town of the same seed, at event time 10, against the planted value
    of that same sample from the answer key. Returns the result; writes it into sandbox/planted_6b_results.json."""
    from sbdata import SB
    from designs import child_penalty
    kappa = [e for e in doc["effects"] if e["parameter"] == "kappa"][0]["value"]
    counts = seed in SEEDS_6B
    r = {"seed": seed, "counts": counts, "status": "one of the four seeds of test 6b" if counts else "the published seed: seen before test 6b was written; reported, does not count",
         "kappa": kappa, "tolerance": T6B["tolerance"]}
    built = towns(scratch, [seed], reuse=reuse, planted=doc, for_6b=True)
    N, P = out(scratch, "null", seed), out(scratch, "planted", seed)
    town = os.path.dirname(os.path.dirname(P))
    same_code = estimator_hash() == T6B["estimator"]["sha256"]
    if not all(built.values()):
        r.update(passed=False, why="a town did not build: " + str({k: v for (k, _), v in built.items()}))
    else:
        used = [e for e in json.load(open(os.path.join(town, "sandbox", "planted.json")))["effects"] if e["parameter"] == "kappa"][0]["value"]
        n, p = md5s(N), md5s(P)
        bef = [f for f in n if f.startswith("BEF")]
        keys = [f for f in os.listdir(os.path.join(town, "files", "sandbox")) if f.endswith("-answer-key.csv") and not f.startswith(".")]
        # the pair must be a pair: same people and births, one town without the effect, one with this kappa and one answer key
        pair_ok = used == kappa and all(n[f] == p.get(f) for f in bef) and "planted_child_penalty.csv" in p and "planted_child_penalty.csv" not in n and len(keys) == 1
        if seed == SEED:
            base = json.load(open(os.path.join(HERE, "null_md5.json")))["files"]
            pair_ok = pair_ok and base == n
        est = {"null": child_penalty(SB(N)), "planted": child_penalty(SB(P))}
        t = est["planted"]["t"].index(T6B["event_time"])
        truth = est["planted"].get("planted")
        if truth is None or "planted" in est["null"] or not pair_ok:
            r.update(passed=False, why=f"the two towns are not a null and a planted town of the same seed with kappa {kappa} (kappa in the planted town: {used}; {len(bef)} BEF files, {sum(n[f] != p.get(f) for f in bef)} differ; answer keys beside the planted town: {len(keys)})")
        else:
            paired = est["planted"]["penalty"][t] - est["null"]["penalty"][t]
            key = truth["penalty"][t]
            r.update(estimate_planted=est["planted"]["penalty"][t], estimate_null=est["null"]["penalty"][t], paired=paired, key=key, difference=paired - key,
                     mothers=est["planted"]["women"]["n"][t], fathers=est["planted"]["men"]["n"][t], mothers_with_a_load=truth["mothers_with_a_load"][t],
                     estimator_as_fixed=same_code, passed=bool(abs(paired - key) <= T6B["tolerance"] and same_code))
            if not same_code:
                r["why"] = "the functions of sandbox/loop/benchmarks/designs.py named in planted_amendments.json are not the ones test 6b was fixed with"
    res = {"what": "Results of test 6b (sandbox/PLANTED_AMENDMENTS.md, Amendment 1), written by check_planted.py --6b; do not edit. The plant is released only if the test passes on each of the four seeds.",
           "seeds_that_count": SEEDS_6B, "seeds": results_6b()}
    res["seeds"][str(seed)] = r
    json.dump(res, open(RESULTS_6B, "w"), indent=1)
    if "paired" in r:
        print(f"  test 6b, seed {seed} ({r['status']}): {'pass' if r['passed'] else 'FAIL'} | event study of ERHVERVSINDK_13, every first birth, parents aged 20 to 45, year {T6B['event_time']}: penalty {r['estimate_planted']:.4f} in the planted town, "
              f"{r['estimate_null']:.4f} in the null town, paired {r['paired']:.4f}; the key says {r['key']:.4f} for this sample; difference {r['difference']:+.4f} (allowed {T6B['tolerance']}); {r['mothers']} mothers ({r['mothers_with_a_load']} with a load) "
              f"and {r['fathers']} fathers at year {T6B['event_time']}; kappa {kappa}; estimator as fixed: {same_code}", flush=True)
    else:
        print(f"  test 6b, seed {seed}: FAIL | {r['why']}", flush=True)
    if counts and not keep:
        for kind in ("null", "planted"):
            shutil.rmtree(os.path.join(scratch, kind, f"seed_{seed}"), ignore_errors=True)
    return r


def verdict_6b(kappa):
    """Passed on each of the four seeds, with the kappa given? Returns (verdict, sentence)."""
    got = results_6b()
    run = [s for s in SEEDS_6B if str(s) in got and got[str(s)]["kappa"] == kappa]
    ok = [s for s in run if got[str(s)]["passed"]]
    if len(run) < len(SEEDS_6B):
        return False, f"not run yet with kappa {kappa} on seeds {[s for s in SEEDS_6B if s not in run]}" + (f"; passed on {ok}, failed on {[s for s in run if s not in ok]}" if run else "")
    return len(ok) == len(SEEDS_6B), f"seeds {SEEDS_6B}: passed on {ok}, failed on {[s for s in run if s not in ok]}" + ("" if len(ok) == len(SEEDS_6B) else ". The stop rule applies: the plant is not released")


def main_6b():
    scratch, args = sys.argv[1], sys.argv[2:]
    seeds_ = []
    for a in args[args.index("--6b") + 1:]:
        if a.startswith("--"):
            break
        seeds_.append(int(a))
    path = args[args.index("--planted") + 1] if "--planted" in args else os.path.join(HERE, "planted.json")
    doc = json.load(open(path))
    kappa = [e for e in doc["effects"] if e["parameter"] == "kappa"][0]["value"]
    if not doc.get("on") or not kappa:
        sys.exit(f"{path} plants nothing (on: {doc.get('on')}, kappa {kappa}): test 6b needs the planted town. Give the calibrated file with --planted.")
    other = [s for s in seeds_ if s not in SEEDS_6B + [SEED]]
    if other or not seeds_:
        sys.exit(f"test 6b is judged on seeds {SEEDS_6B} only (the published seed {SEED} may be run for the record); refused: {other or 'no seed given'}")
    rs = [test_6b(scratch, s, doc, "--reuse" in args, "--keep" in args) for s in seeds_]
    ok, said = verdict_6b(kappa)
    print(f"test 6b: {'PASS' if ok else 'not passed'} | {said}")
    sys.exit(0 if all(r["passed"] for r in rs) else 1)


def main():
    if os.path.exists(CLOSED):   # said before anything is built: test 1 could only fail, on every file, and say nothing
        sys.exit("check_planted.py: nothing was run. The registration of the planted child penalty (10,000 people, version 0.11.1) is closed as recorded.\n"
                 "From the commit that adds sandbox/GEO_NOTE.md the generator has the new geography, and the files it writes at 10,000 people are no longer\n"
                 "those of sandbox/null_md5.json, with the switch off or on; tests 1 to 9 and 6b belong to the old files and cannot be judged on the new ones.\n"
                 "A new registration must be committed at 100,000 people before any planted build. To run the old tests, check out the last commit before\n"
                 "GEO_NOTE.md. See sandbox/GEO_NOTE.md.")
    if "--6b" in sys.argv:
        main_6b()
    scratch, reuse = sys.argv[1], "--reuse" in sys.argv
    doc = json.load(open(os.path.join(HERE, "planted.json")))
    on = bool(doc.get("on"))
    built = towns(scratch, [SEED], ("null", "planted") if on else ("null",), reuse)
    res = []

    def test(n, ok, what):
        res.append((n, bool(ok)))
        print(f"  test {n}: {'pass' if ok else 'FAIL'} | {what}", flush=True)

    # 1. the switch off gives the town that was pinned before any planting code existed
    base = json.load(open(os.path.join(HERE, "null_md5.json")))["files"]
    null = md5s(out(scratch, "null")) if built[("null", SEED)] else {}
    bad = sorted(f for f in set(base) | set(null) if base.get(f) != null.get(f))
    test(1, built[("null", SEED)] and not bad, f"switch off: {len(null)} CSVs, {len(base)} in null_md5.json, {len(bad)} differ" + (f" (first: {bad[:5]})" if bad else ""))
    if not on:
        print("planted.json says on: false. Nothing is planted, so tests 2 to 9 do not apply.")
        sys.exit(0 if all(ok for _, ok in res) else 1)
    if not built[("planted", SEED)]:
        test(8, False, "the planted town did not build: its own checks stopped it")
        sys.exit(1)
    N, P = out(scratch, "null"), out(scratch, "planted")
    plant = md5s(P)
    # the files offered for download must be this generator's planted town
    here = md5s(os.path.join(HERE, "out"))
    kf = [f for f in os.listdir(os.path.join(os.path.dirname(os.path.dirname(P)), "files", "sandbox")) if f.endswith("-answer-key.csv") and not f.startswith(".")][0]
    key_scratch = os.path.join(os.path.dirname(os.path.dirname(P)), "files", "sandbox", kf)
    key_here = os.path.join(ROOT, "files", "sandbox", kf)
    same_key = os.path.exists(key_here) and open(key_here, "rb").read() == open(key_scratch, "rb").read()
    test("0 (the published files)", here == plant and same_key, f"sandbox/out has {len(here)} CSVs, the planted town built in scratch {len(plant)}; {sum(here.get(f) != plant.get(f) for f in set(here) | set(plant))} differ; the answer key {'is' if same_key else 'is NOT'} the same file")

    # 2. registers that must not change, and the wealth columns of IND
    regs = [f for f in null if f.startswith(SAME)]
    bad = [f for f in regs if null[f] != plant.get(f)]
    wbad = n_ind = 0
    ind = {}
    for f in sorted(null):
        if f.startswith("IND"):
            (h0, r0), (h1, r1) = table(os.path.join(N, f)), table(os.path.join(P, f))
            ind[f] = (h0, r0, h1, r1)
            cols = [h0.index(c) for c in WEALTH if c in h0]
            n_ind += 1
            wbad += h0 != h1 or len(r0) != len(r1) or any(a[0] != b[0] or any(a[c] != b[c] for c in cols) for a, b in zip(r0, r1))
    test(2, not bad and not wbad, f"{len(regs)} files of {', '.join(SAME)} byte-identical to the null town: {len(regs) - len(bad)}; IND files whose wealth columns ({len(WEALTH)} names) are identical: {n_ind - wbad} of {n_ind}")

    # 3. same files, headers, types and people; the comparison with replication code unchanged
    files_ok = set(null) == set(plant) - set(DOCS)
    changed = [f for f in sorted(null) if null[f] != plant.get(f)]
    head_bad, type_bad = [], []
    for f in changed:
        (h0, r0), (h1, r1) = (ind[f][:2], ind[f][2:]) if f in ind else (table(os.path.join(N, f)), table(os.path.join(P, f)))
        if h0 != h1:
            head_bad.append(f)
            continue
        for c in range(len(h0)):
            if {shape(r[c]) for r in r0} != {shape(r[c]) for r in r1}:
                type_bad.append((f, h0[c], sorted({shape(r[c]) for r in r0}), sorted({shape(r[c]) for r in r1})))
    pnr_bad = [f for f in null if f.startswith(("BEF", "IND")) and (null[f] != plant[f]) and [r[0] for r in ind[f][1]] != [r[0] for r in ind[f][3]]]
    cn = json.load(open(os.path.join(os.path.dirname(os.path.dirname(N)), "data", "sandbox.json")))
    cp = json.load(open(os.path.join(os.path.dirname(os.path.dirname(P)), "data", "sandbox.json")))
    conf_ok = cn["conformance"] == cp["conformance"] and cn["types"] == cp["types"] and null["variables.csv"] == plant["variables.csv"]
    test(3, files_ok and not head_bad and not type_bad and not pnr_bad and conf_ok,
         f"file list the same: {files_ok} ({len(null)} files; the planted town adds {sorted(set(plant) - set(null))}); {len(changed)} files changed, headers differ in {len(head_bad)}, "
         f"columns whose kinds of value differ: {len(type_bad)}{' ' + str(type_bad[:4]) if type_bad else ''}; BEF or IND files with another list of PNR: {len(pnr_bad)}; variables.csv, stored types and the comparison with replication code (generate.conformance) the same: {conf_ok}")

    # 4. the wage distribution of every sex and age cell, and the men
    cell_bad = cells = men = men_bad = 0
    for f, (h0, r0, h1, r1) in sorted(ind.items()):
        y = f[3:7]
        head, bef = table(os.path.join(N, f"BEF{y}12.csv"))
        who = {r[0]: (r[head.index("KOEN")], int(r[head.index("ALDER")])) for r in bef}
        w = h0.index("LOENMV_13")
        a, b = defaultdict(list), defaultdict(list)
        for r in r0:
            a[(who[r[0]][0], g5(who[r[0]][1]))].append(int(r[w]))
        for r in r1:
            b[(who[r[0]][0], g5(who[r[0]][1]))].append(int(r[w]))
        cells += len(a)
        cell_bad += sum(sorted(a[k]) != sorted(b.get(k, [])) for k in a)
        cols = [h0.index(c) for c in MEN_SAME]
        for x, z in zip(r0, r1):
            if who[x[0]][0] == "1":
                men += 1
                men_bad += any(x[c] != z[c] for c in cols)
    test(4, not cell_bad and not men_bad, f"{cells} cells of sex, age group and year: the sorted wages differ from the null town's in {cell_bad}; {men:,} man-years: {', '.join(MEN_SAME)} differ in {men_bad}")

    # 5. the answer key
    truth = cp["planted"]["truth"]
    e = [x for x in doc["effects"] if x["parameter"] == "kappa"][0]
    kh, key = table(key_scratch)
    sex = {}
    kids = defaultdict(list)
    for f in null:
        if f.startswith("BEF"):
            head, bef = table(os.path.join(N, f))
            for r in bef:
                sex[r[0]] = r[head.index("KOEN")]
                if r[head.index("MOR_ID")]:
                    kids[r[head.index("MOR_ID")]].append(r[0])
    wages = {(r[0], f[3:7]): r[h1.index("LOENMV_13")] for f, (h0, r0, h1, r1) in ind.items() for r in r1}
    rows_ok = all(sex[r[0]] == "2" and int(r[2]) >= 1 and wages[(r[0], r[1])] == r[4] for r in key)
    t10, (b0, b1) = e["sample"]["event_time"], e["sample"]["first_births"]
    at = [r for r in key if b0 <= int(r[3]) <= b1 and int(r[1]) - int(r[3]) == t10]
    value = sum(int(r[5]) - int(r[4]) for r in at) / sum(int(r[5]) for r in at)
    chk = truth["checked"]
    in_key = {(r[0], r[1]) for r in key}
    rest = sum(1 for k in wages if k not in in_key)   # person-years of IND that the key does not list: the people without a load
    ok5 = rows_ok and chk.get("differ") == 0 and chk.get("men", 0) + chk.get("women without a load", 0) == rest and abs(value - e["target"]) <= 0.005 and abs(value - truth["reached"]) < 1e-4
    test(5, ok5, f"the key lists {len(key):,} mother-years, all women with a load of 1 or more and the wages of IND: {rows_ok}; the generator compared key and wages for {chk.get('men', 0):,} man-years and {chk.get('women without a load', 0):,} years of women without a load "
                 f"({rest:,} person-years of IND are not in the key) and found {chk.get('differ')} that differ; value at year {t10} over {len(at)} mothers: {value:.4f}, target {e['target']} (within 0.005: {abs(value - e['target']) <= 0.005})")

    # 6. recovery: the event study, planted minus null, against the key
    from sbdata import SB
    from designs import child_penalty
    est = {}
    for kind, folder in (("null", N), ("planted", P)):
        sb = SB(folder)
        est[kind] = child_penalty(sb, sb.panel("IND", None, ["PNR", "LOENMV_13"]).rename(columns={"LOENMV_13": "Y"}), births=(b0, b1), ages=None)
    paired = est["planted"]["penalty"][15] - est["null"]["penalty"][15]
    test("6 (as written; recorded as FAILED on the published seed in PLANTED_AMENDMENTS.md, Amendment 1)", abs(paired - value) <= 0.03, f"event study of LOENMV_13, first births {b0} to {b1}, year {t10}: penalty {est['planted']['penalty'][15]:.4f} in the planted town, {est['null']['penalty'][15]:.4f} in the null town, "
                                         f"paired {paired:.4f}; the key says {value:.4f}; difference {paired - value:+.4f} (allowed 0.03); {est['planted']['women']['n'][15]} mothers and {est['planted']['men']['n'][15]} fathers at year {t10}")

    # 7. the constants file, no planted number in generate.py, every entry named in the README
    need = ("id", "citation", "doi", "statistic", "page", "read_by", "read_on", "status", "parameter", "value")
    complete = all(x.get(k) not in (None, "") for x in doc["effects"] for k in need + (("target", "sample", "value_reached") if x["status"] == "calibrated" else ()))
    src = open(os.path.join(HERE, "generate.py")).read()
    numbers = set(re.findall(r"(?<![\w.])\d*\.\d+(?![\w.])", src))
    lit = [str(v) for x in doc["effects"] for v in (x["value"], x.get("target")) if isinstance(v, float) and (str(v) in numbers or str(v).lstrip("0") in numbers)]
    assigned = re.findall(r"^\s*(KAPPA|LOAD_SEX|LOAD_MAX) = (.*)$", src, re.M)
    from_file = len(assigned) == 3 and all(v.startswith("PLANTED[") for _, v in assigned)
    readme = open(os.path.join(HERE, "README.md")).read()
    missing = [x["id"] for x in doc["effects"] if x["id"] not in readme]
    test(7, complete and not lit and from_file and not missing, f"{len(doc['effects'])} entries complete: {complete}; planted numbers found as literals in generate.py: {lit or 'none'}; KAPPA, LOAD_SEX and LOAD_MAX are read from planted.json only: {from_file}; entry ids missing from sandbox/README.md: {missing or 'none'}")

    # 8. the generator's own checks
    test(8, all(built.values()), "both towns built to the end, so generate.checks, more_registers.checks and the checks of the cancer, grades and pensions registers passed (a failed check stops generate.py)")

    # 9. the tests were committed before kappa had a value
    git = lambda *a: subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, text=True)
    added = git("log", "--diff-filter=A", "--format=%H", "--", "sandbox/planted_tests.json").stdout.split()
    untouched = bool(added) and git("diff", "--quiet", added[-1], "--", "sandbox/planted_tests.json", "sandbox/PLANTED_TESTS.md", "sandbox/null_md5.json").returncode == 0
    first = None
    for c in reversed(git("log", "--format=%H", "--", "sandbox/planted.json").stdout.split()):
        old = json.loads(git("show", f"{c}:sandbox/planted.json").stdout)
        if old.get("on") and any(x["parameter"] == "kappa" and x.get("value") for x in old["effects"]):
            first = c
            break
    before = bool(added) and (first is None or (first != added[-1] and git("merge-base", "--is-ancestor", added[-1], first).returncode == 0))
    test(9, untouched and before, f"planted_tests.json was added in commit {added[-1][:7] if added else 'none'}; it, PLANTED_TESTS.md and null_md5.json are unchanged since: {untouched}; "
                                  f"kappa first has a value in {'commit ' + first[:7] if first else 'the working copy only (not committed yet)'}, after that commit: {before}")

    # 6b. recovery on the benchmark's own sample, on four seeds nobody had seen planted (Amendment 1): run with --6b, read here
    ok6b, said = verdict_6b(e["value"])
    test("6b", ok6b, said + f" (results: {os.path.basename(RESULTS_6B)}; run with --6b)")

    # Test 6 keeps its result as written and is listed apart: by the owner's decision of 22 December 2026 test 6b decides the release.
    failed = [n for n, ok in res if not ok and not str(n).startswith("6 ")]
    six = [ok for n, ok in res if str(n).startswith("6 ")][0]
    print(f"test 6 as written: {'pass' if six else 'FAILED (Amendment 1); test 6b stands in its place'}")
    print("all acceptance tests that decide the release pass" if not failed else f"FAILED: tests {failed}")
    json.dump({"tests": [{"test": n, "pass": ok} for n, ok in res], "key_value": value, "paired_estimate": paired}, open(os.path.join(scratch, "check_planted.json"), "w"), indent=1)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
