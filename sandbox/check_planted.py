"""The acceptance tests of the planted child penalty.

TWO REGISTRATIONS, and this script says which one it is run for:

  --registration 100k     the registration of sandbox/planted_100k/REGISTRATION.md (100,000 people, the new geography):
                          the null files, the recovery statistic T on development and judgment seeds, the tolerance.
  (no --registration)     the registration at 10,000 people (PLANTED_TESTS.md tests 1 to 9, test 6b of PLANTED_AMENDMENTS.md).
                          It is CLOSED as recorded: the script says so and runs nothing. Its code is kept below as it was run;
                          to run it, check out commit 5e6f0d9, the last one whose generator writes the files of null_md5.json.

The registration at 100,000 (every rule is in sandbox/planted_100k/REGISTRATION.md and registration.json, which this reads):

  python3 sandbox/check_planted.py <scratch> --registration 100k --null [--write] [--reuse]
        build the null population of the published seed and compare every CSV's md5 with planted_100k/null_md5.json
        (--write makes that file, once, before the registration is committed)
  python3 sandbox/check_planted.py <scratch> --registration 100k --T <seed> [<seed> ...] --planted <planted.json> [--reuse] [--keep]
        the recovery statistic T and its bootstrap standard error on development seeds: one null and one planted build per
        seed, one build at a time; results go to planted_100k/dev_T.json, a small extract stays in <scratch>/extracts
  python3 sandbox/check_planted.py <scratch> --registration 100k --tolerance
        the registered formula applied to dev_T.json; writes planted_100k/tolerance.json, once
  python3 sandbox/check_planted.py <scratch> --registration 100k --T <seed> ... --planted <file> --judgment
        the same statistic on judgment seeds, each once, only when tolerance.json is committed; results and the verdict
        go to planted_100k/judgment_T.json. Without --judgment a planted build of a judgment seed is refused.
  --size <people>   builds at another size to test the code. Nothing is then written into sandbox/planted_100k; results go
                    to <scratch> and say that they are a test of the code and not the registration. Judgment seeds are
                    refused at every size but the registered one.

What follows describes the tests at 10,000 as they were run.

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
import csv, datetime, hashlib, inspect, json, os, re, shutil, subprocess, sys, time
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


def _arg(name):
    """The word after an option on the command line, or None."""
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv and sys.argv.index(name) + 1 < len(sys.argv) else None


REGNAME = _arg("--registration")          # None: the closed registration at 10,000; "100k": sandbox/planted_100k
REGDIR = os.path.join(HERE, "planted_100k")
REG = None
if REGNAME is not None:
    if REGNAME != "100k":
        sys.exit(f"--registration {REGNAME}: the only registration that is open is 100k (sandbox/planted_100k)")
    REG = json.load(open(os.path.join(REGDIR, "registration.json")))
    os.environ["DATAMARK_N"] = str(int(_arg("--size") or REG["size"]))   # generate.py and the line below read the size from here
PEOPLE = int(os.environ.get("DATAMARK_N") or re.search(r'VERSION, N0, SEED = "[^"]+", ([\d_]+), \d+', open(os.path.join(HERE, "generate.py")).read()).group(1))   # the size the towns are built at, as generate.py reads it
CLOSED = True   # the registration at 10,000 people is closed since the commit of the new geography (GEO_NOTE.md); the open one is sandbox/planted_100k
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
    if CLOSED:   # said before anything is built: test 1 could only fail, on every file, and say nothing
        sys.exit("check_planted.py: nothing was run. Without --registration this is the registration of the planted child penalty at 10,000 people\n"
                 "(version 0.11.1), and it is CLOSED as recorded: test 6 failed as written, test 6b failed on two of its four seeds, the plant was not released.\n"
                 "Since the new geography the generator no longer writes the files of sandbox/null_md5.json, so tests 1 to 9 and 6b cannot be judged on its files.\n"
                 "To run them as they were, check out commit 5e6f0d9. The registration that is open is at 100,000 people:\n"
                 "    python3 sandbox/check_planted.py <scratch> --registration 100k ...      (sandbox/planted_100k/REGISTRATION.md)")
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


# =====================================================================================================================
# The registration at 100,000 people (sandbox/planted_100k). Everything below reads its rules from registration.json.
# =====================================================================================================================
REGISTERED_SIZE = REG is not None and PEOPLE == REG["size"]


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def generator_as_registered():
    """Are generate.py and every input it reads the files whose sha256 is in registration.json? Returns the names that differ."""
    return sorted(f for f, h in REG["generator"]["files"].items() if not os.path.exists(os.path.join(HERE, f)) or _sha(os.path.join(HERE, f)) != h)


def estimator_hash_100k():
    import designs
    return hashlib.sha256("".join(inspect.getsource(getattr(designs, f)) for f in REG["estimator"]["functions"]).encode()).hexdigest()


def earlier_tests():
    """What every file that shows the plant at 100,000 must also say (REGISTRATION.md section 7): the two failed tests at
    10,000 and that this is a second registration. The words of the registration itself are carried along unchanged."""
    return {"words": "Tests 6 and 6b failed at 10,000 people and stay failed. This is a second registration of the same planted effect, designed after them and with their diagnosis in hand (sandbox/planted_100k/REGISTRATION.md, sections 1 and 7). "
                     "The statistic T that passed here asks a narrower question than those tests did and was built to be free of what made them fail; it is no verdict on them.",
            "designed_after": REG["designed_after"], "tests_6_and_6b_by_the_registration": REG["acceptance_tests_carried_over"]["6_and_6b"],
            "closed_records": REG["closed_records"]}


def registration_notes():
    """Dated notes beside the frozen registration.json (registration_note_*.json): corrections of WORDS only (what the paper
    prints and where). They never carry a band, a seed, a tolerance or a number that is judged."""
    notes = []
    for f in sorted(os.listdir(REGDIR)):
        if f.startswith("registration_note_") and f.endswith(".json"):
            notes.append(dict(json.load(open(os.path.join(REGDIR, f))), file=f))
    return notes


def results_file(name):
    """Results of the registered size go into sandbox/planted_100k; those of another size are a test of the code and stay in scratch."""
    return os.path.join(REGDIR, name) if REGISTERED_SIZE else os.path.join(sys.argv[1], name.replace(".json", f"_codetest_{PEOPLE}.json"))


def wait_for_other_builds():
    """Only one build at a time on the machine from 50,000 people: wait while another generate.py runs."""
    while PEOPLE >= 50_000:
        r = subprocess.run(["pgrep", "-fl", r"[Pp]ython[^ ]* /.*/sandbox/generate\.py$"], capture_output=True, text=True).stdout.strip()   # a Python running generate.py, not a shell that only names it
        if not r:
            return
        print("  another build is running; waiting a minute:", r.splitlines()[0][:120], flush=True)
        time.sleep(60)


def build_one(scratch, kind, seed, doc=None, reuse=False):
    """One population, null or planted, in <scratch>/<kind>/seed_<seed>. The only place where this registration builds."""
    if kind == "planted" and seed in REG["judgment_seeds"]:
        jt = os.path.join(REGDIR, "judgment_T.json")
        judged = REGISTERED_SIZE and os.path.exists(jt) and str(seed) in json.load(open(jt))["seeds"]   # after its judgment a seed may be built again, for the untargeted table
        if not judged and not ("--judgment" in sys.argv and judgment_allowed(doc) is None):
            sys.exit(f"seed {seed} is a judgment seed of sandbox/planted_100k/REGISTRATION.md: no planted population of it is built except by the judgment itself "
                     f"(--T {seed} --judgment), at the registered size, once, after tolerance.json is committed" + ("" if "--judgment" not in sys.argv else ": " + str(judgment_allowed(doc))))
    wait_for_other_builds()
    return _build((scratch, kind, seed, reuse, doc if kind == "planted" else None))


def judgment_allowed(doc):
    """None if a judgment may be run now, else the reason why not."""
    if not REGISTERED_SIZE:
        return f"the judgment is run at {REG['size']:,} people only, not at {PEOPLE:,}"
    tol, cal = os.path.join(REGDIR, "tolerance.json"), os.path.join(REGDIR, "planted_calibrated.json")
    if not os.path.exists(tol) or not os.path.exists(cal):
        return "planted_100k/tolerance.json and planted_100k/planted_calibrated.json must both exist"
    git = lambda *a: subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, text=True).stdout
    if git("status", "--porcelain", "--", "sandbox/planted_100k/registration.json", "sandbox/planted_100k/REGISTRATION.md", "sandbox/planted_100k/tolerance.json", "sandbox/planted_100k/planted_calibrated.json", "sandbox/planted_100k/null_md5.json").strip():
        return "the registration, the tolerance, the calibrated planted.json and the null md5 must be committed and unchanged before a judgment seed is built"
    if doc is None or doc != json.load(open(cal)):   # the whole file, not kappa alone: sex, the cap on the load, the sample and every other entry too (review of 23 December 2026)
        return "the judgment is run with planted_100k/planted_calibrated.json itself, every entry of it, and no other planted.json"
    if estimator_hash_100k() != REG["estimator"]["sha256"]:
        return "the event study of designs.py is not the registered one"
    if generator_as_registered():
        return f"the generator is not the registered one: {generator_as_registered()}"
    return None


def women_sample(sb):
    """The women's rows of the benchmark's event study, exactly as child_penalty() of designs.py selects them with its default
    arguments: PNR, YEAR, event time t, age, and Y = ERHVERVSINDK_13. Written again here because child_penalty() does not
    return its rows; statistic_T() stops if a regression on these rows does not give child_penalty()'s own coefficient."""
    import pandas as pd
    import designs
    ppl = designs.people(sb)
    born = ppl.FOED_DAG.dt.year
    first = pd.concat([ppl[ppl.MOR_ID != ""].groupby("MOR_ID").FOED_DAG.min(), ppl[ppl.FAR_ID != ""].groupby("FAR_ID").FOED_DAG.min()]).dt.year
    first = first[~first.index.duplicated() & first.index.isin(ppl.index)]
    d = sb.panel("IND", None, ["PNR", "ERHVERVSINDK_13"]).rename(columns={"ERHVERVSINDK_13": "Y"})
    d = d[d.PNR.isin(first.index)].copy()
    d["E"] = d.PNR.map(first)
    d["t"] = d.YEAR - d.E
    d["age"] = d.YEAR - d.PNR.map(born)
    d["sex"] = d.PNR.map(ppl.KOEN)
    d["age_birth"] = d.E - d.PNR.map(born)
    d = d[(d.t >= -5) & (d.t <= 10) & (d.age_birth >= 20) & (d.age_birth <= 45)]
    return d[d.sex == 2][["PNR", "YEAR", "t", "age", "Y"]].reset_index(drop=True)


def statistic_T(N, P, seed, extract=None):
    """The recovery statistic of sandbox/planted_100k/REGISTRATION.md for one pair of populations (folders of CSVs: N null, P planted).

        T = [ (women's coefficient at event time 10, null) - (the same, planted) - (the same regression run on the key's exact gaps) ]
            / the women's counterfactual at event time 10 in the planted population

    The three coefficients and the counterfactual are those of child_penalty() of sandbox/loop/benchmarks/designs.py itself:
    called on the null population, on the planted population, and on the planted population with the gap added to the
    outcome (LOENMV_13_WITHOUT_HER_LOAD - LOENMV_13 from the answer key; 0 for a person-year the key does not list): the
    coefficient of the gaps is the third minus the second.
    The bootstrap draws whole women with replacement (every row of a woman gets her count as weight), recomputes the three
    coefficients and the counterfactual by weighted least squares on the same rows, and takes the standard deviation."""
    import numpy as np
    import pandas as pd
    from sbdata import SB
    from designs import child_penalty, answer_key, dummies
    et, draws = REG["T"]["event_time"], REG["T"]["bootstrap"]["draws"]
    sbn, sbp = SB(N), SB(P)
    en, ep = child_penalty(sbn), child_penalty(sbp)
    i = ep["t"].index(et)
    key = answer_key(sbp)
    assert key is not None and "planted" in ep and "planted" not in en, "not a null and a planted population"
    ind = sbp.panel("IND", None, ["PNR", "LOENMV_13"])
    gap = ind.merge(key.rename(columns={"LOENMV_13": "KEY_LOENMV_13"}), on=["PNR", "YEAR"], how="left", validate="one_to_one")
    listed = gap.KEY_LOENMV_13.notna()
    assert int(listed.sum()) == len(key) and (gap.KEY_LOENMV_13[listed] == gap.LOENMV_13[listed]).all(), "the answer key does not list the wages of IND"
    gap["Y"] = (gap.LOENMV_13_WITHOUT_HER_LOAD - gap.LOENMV_13).fillna(0.0)
    # child_penalty() cannot be run on the gaps alone: it divides the men's coefficients by the men's counterfactual, and the
    # men's gaps are all zero. So it is run on earnings plus gap (what each person would earn without her own load), and the
    # coefficient of the gaps is that coefficient minus the one of earnings: least squares is linear in the outcome. The
    # regression on the gaps alone is run further down on the rebuilt rows, and the two must agree to a hundredth of a krone.
    both = sbp.panel("IND", None, ["PNR", "ERHVERVSINDK_13"]).merge(gap[["PNR", "YEAR", "Y"]].rename(columns={"Y": "G"}), on=["PNR", "YEAR"], how="left", validate="one_to_one")
    both["Y"] = both.ERHVERVSINDK_13 + both.G
    eg = child_penalty(sbp, outcome=both[["PNR", "YEAR", "Y"]])
    a_null, a_pl, cf_p, cf_n = en["women"]["alpha"][i], ep["women"]["alpha"][i], ep["women"]["counterfactual"][i], en["women"]["counterfactual"][i]
    g = eg["women"]["alpha"][i] - a_pl
    T = (a_null - a_pl - g) / cf_p
    # the pair is a pair: the men are the same to the krone, and the women's rows are the same rows
    assert en["men"]["alpha"] == ep["men"]["alpha"] and en["men"]["n"] == ep["men"]["n"], "the men's event study differs between the two populations"
    assert en["women"]["n"] == ep["women"]["n"] == eg["women"]["n"], "the women's rows differ between the two populations"
    # the same rows again, for the bootstrap
    W = women_sample(sbp).rename(columns={"Y": "YP"})
    W = W.merge(women_sample(sbn).rename(columns={"Y": "YN"})[["PNR", "YEAR", "YN"]], on=["PNR", "YEAR"], how="left", validate="one_to_one")
    W = W.merge(gap[["PNR", "YEAR", "Y"]].rename(columns={"Y": "G"}), on=["PNR", "YEAR"], how="left", validate="one_to_one")
    assert W.YN.notna().all() and W.G.notna().all() and int((W.t == et).sum()) == ep["women"]["n"][i]
    if extract:
        os.makedirs(os.path.dirname(extract), exist_ok=True)
        W.to_csv(extract, index=False)
    ev = dummies(W.t, drop=-1)
    X = np.column_stack([ev.to_numpy(), dummies(W.age).iloc[:, 1:].to_numpy(), dummies(W.YEAR).iloc[:, 1:].to_numpy(), np.ones(len(W))])
    k, j, at = ev.shape[1], list(ev.columns).index(et), (W.t == et).to_numpy()
    Y = np.column_stack([W.YN.to_numpy(float), W.YP.to_numpy(float), W.G.to_numpy(float)])

    def fit(w=None):
        Xw = X if w is None else X * w[:, None]
        b = np.linalg.pinv(Xw.T @ X) @ (Xw.T @ Y)
        base = X[:, k:] @ b[k:, 1]
        cf = base[at].mean() if w is None else np.average(base[at], weights=w[at])
        return b[j, 0], b[j, 1], b[j, 2], cf

    own = fit()
    same = max(abs(own[0] - a_null), abs(own[1] - a_pl), abs(own[2] - g), abs(own[3] - cf_p))
    assert same < 0.01, f"the rows rebuilt for the bootstrap do not give child_penalty()'s numbers (largest difference {same} kroner)"
    codes, ids = pd.factorize(W.PNR)
    n = len(ids)
    rng = np.random.default_rng([REG["T"]["bootstrap"]["rng_first"], int(seed)])
    boot = []
    for _ in range(draws):
        w = np.bincount(rng.integers(0, n, n), minlength=n)[codes].astype(float)
        a0, a1, a2, c = fit(w)
        boot.append((a0 - a1 - a2) / c)
    se = float(np.std(boot, ddof=1))
    paired = ep["penalty"][i] - en["penalty"][i]
    plain = ep["planted"]["penalty"][i]
    return {"T": float(T), "T_bootstrap_se": se, "bootstrap_draws": draws, "bootstrap_mean": float(np.mean(boot)),
            "womens_coefficient_null": a_null, "womens_coefficient_planted": a_pl, "coefficient_of_the_keys_gaps": g,
            "counterfactual_planted": cf_p, "counterfactual_null": cf_n, "mens_coefficient": ep["men"]["alpha"][i],
            "change_in_womens_coefficient_over_coefficient_of_gaps": (a_null - a_pl) / g if g else None,
            "women_at_event_time": ep["women"]["n"][i], "women_with_a_load_at_event_time": ep["planted"]["mothers_with_a_load"][i], "men_at_event_time": ep["men"]["n"][i],
            "women_in_the_sample": int(n), "woman_years_in_the_sample": int(len(W)), "rebuilt_rows_differ_by_at_most_kroner": float(same),
            "described_not_tested": {"what": "the quantities of the closed test 6b at this size: printed for description, never judged, no tolerance",
                                     "penalty_planted": ep["penalty"][i], "penalty_null": en["penalty"][i], "paired": paired, "key_plain_ratio_same_sample": plain, "paired_minus_key": paired - plain,
                                     "mean_gap_at_event_time": float(W.G[at].mean()), "mean_earnings_planted_at_event_time": float(W.YP[at].mean())}}


def structure_100k(N, P, doc):
    """What the plant may and may not touch, on one pair (the acceptance tests 2 to 5 and 7 of PLANTED_TESTS.md, carried over
    by REGISTRATION.md). One year of IND at a time, so that 100,000 people fit in memory. Returns {test: (holds, words)}."""
    import pandas as pd
    res = {}
    n, p = md5s(N), md5s(P)
    regs = [f for f in n if f.startswith(SAME)]
    bad = [f for f in regs if n[f] != p.get(f)]
    files_ok = set(n) == set(p) - set(DOCS)
    changed = [f for f in sorted(n) if n[f] != p.get(f)]
    head_bad = [f for f in changed if f in p and open(os.path.join(N, f)).readline() != open(os.path.join(P, f)).readline()]
    wbad = n_ind = cells = cell_bad = men = men_bad = pnr_bad = 0
    wages = {}
    for f in sorted(n):
        if not f.startswith("IND"):
            continue
        y = f[3:7]
        a, b = (pd.read_csv(os.path.join(d, f), dtype=str, keep_default_na=False) for d in (N, P))
        bef = pd.read_csv(os.path.join(N, f"BEF{y}12.csv"), dtype=str, keep_default_na=False, usecols=["PNR", "KOEN", "ALDER"]).set_index("PNR")
        n_ind += 1
        same_people = list(a.columns) == list(b.columns) and len(a) == len(b) and (a.PNR.to_numpy() == b.PNR.to_numpy()).all()
        pnr_bad += not same_people
        if not same_people:
            wbad += 1
            continue
        cols = [c for c in WEALTH if c in a.columns]
        wbad += not (a[cols].to_numpy() == b[cols].to_numpy()).all()
        sex, age = a.PNR.map(bef.KOEN), a.PNR.map(bef.ALDER).astype(int)
        cell = sex + "/" + age.map(g5)
        wa, wb = a.LOENMV_13.astype(int), b.LOENMV_13.astype(int)
        A = pd.DataFrame({"c": cell, "w": wa}).sort_values(["c", "w"]).reset_index(drop=True)
        B = pd.DataFrame({"c": cell, "w": wb}).sort_values(["c", "w"]).reset_index(drop=True)
        cells += cell.nunique()
        cell_bad += int(A.c[(A.w != B.w)].nunique())
        m = (sex == "1").to_numpy()
        men += int(m.sum())
        men_bad += int((a.loc[m, list(MEN_SAME)].to_numpy() != b.loc[m, list(MEN_SAME)].to_numpy()).any(axis=1).sum())
        wages[y] = dict(zip(b.PNR, wb))
    res["2"] = (not bad and not wbad, f"{len(regs)} files of {', '.join(SAME)}: {len(regs) - len(bad)} byte-identical to the null population; IND files whose wealth columns are identical: {n_ind - wbad} of {n_ind}")
    cn = json.load(open(os.path.join(os.path.dirname(os.path.dirname(N)), "data", "sandbox.json")))
    cp = json.load(open(os.path.join(os.path.dirname(os.path.dirname(P)), "data", "sandbox.json")))
    conf_ok = cn["conformance"] == cp["conformance"] and cn["types"] == cp["types"] and n["variables.csv"] == p["variables.csv"]
    res["3"] = (files_ok and not head_bad and not pnr_bad and conf_ok, f"file list the same: {files_ok} ({len(n)} files; the planted population adds {sorted(set(p) - set(n))}); {len(changed)} files changed, headers differ in {len(head_bad)}; "
                f"IND files with another list of PNR: {pnr_bad}; variables.csv, stored types and the comparison with replication code the same: {conf_ok}. Not checked at this size: the kinds of value column by column (test 3 of the closed registration did)")
    res["4"] = (not cell_bad and not men_bad, f"{cells} cells of sex, age group and year: the sorted wages differ from the null population's in {cell_bad}; {men:,} man-years: {', '.join(MEN_SAME)} differ in {men_bad}")
    truth = cp["planted"]["truth"]
    e = [x for x in doc["effects"] if x["parameter"] == "kappa"][0]
    town = os.path.dirname(os.path.dirname(P))
    key = pd.read_csv(os.path.join(town, "files", "sandbox", truth["key_file"]), dtype={"PNR": str})
    sexes = {}
    for f in n:
        if f.startswith("BEF"):
            sexes.update(pd.read_csv(os.path.join(N, f), dtype=str, usecols=["PNR", "KOEN"]).set_index("PNR").KOEN.to_dict())
    rows_ok = bool((key.PNR.map(sexes) == "2").all() and (key.CHILDREN >= 1).all() and all(wages[str(y)].get(q) == w for q, y, w in zip(key.PNR, key.YEAR, key.LOENMV_13)))
    t10, (b0, b1) = e["sample"]["event_time"], e["sample"]["first_births"]
    at = key[(key.FIRST_BIRTH >= b0) & (key.FIRST_BIRTH <= b1) & (key.YEAR - key.FIRST_BIRTH == t10)]
    value = float((at.LOENMV_13_WITHOUT_HER_LOAD - at.LOENMV_13).sum() / at.LOENMV_13_WITHOUT_HER_LOAD.sum())
    chk = truth["checked"]
    rest = sum(len(v) for v in wages.values()) - len(key)
    exact = rows_ok and chk.get("differ") == 0 and chk.get("men", 0) + chk.get("women without a load", 0) == rest and abs(value - truth["reached"]) < 1e-4
    res["5 (the key is exact)"] = (exact, f"the key lists {len(key):,} mother-years, all women with a load of 1 or more and the wages of IND: {rows_ok}; the generator compared key and wages for {chk.get('men', 0):,} man-years and "
                                   f"{chk.get('women without a load', 0):,} years of women without a load ({rest:,} person-years of IND are not in the key) and found {chk.get('differ')} that differ")
    res["5 (the value)"] = (abs(value - e["target"]) <= 0.005, f"value on the key at year {t10} over {len(at)} mothers: {value:.4f}, target {e['target']} (within 0.005: {abs(value - e['target']) <= 0.005}). Judged at the calibrated kappa only; at the kappa of the development builds it is printed and means nothing")
    need = ("id", "citation", "doi", "statistic", "page", "read_by", "read_on", "status", "parameter", "value")
    complete = all(x.get(k) not in (None, "") for x in doc["effects"] for k in need + (("target", "sample") if x["status"] == "calibrated" else ()))
    src = open(os.path.join(HERE, "generate.py")).read()
    numbers = set(re.findall(r"(?<![\w.])\d*\.\d+(?![\w.])", src))
    lit = [str(v) for x in doc["effects"] for v in (x["value"], x.get("target")) if isinstance(v, float) and (str(v) in numbers or str(v).lstrip("0") in numbers)]
    assigned = re.findall(r"^\s*(KAPPA|LOAD_SEX|LOAD_MAX) = (.*)$", src, re.M)
    from_file = len(assigned) == 3 and all(v.startswith("PLANTED[") for _, v in assigned)
    readme = open(os.path.join(HERE, "README.md")).read()
    missing = [x["id"] for x in doc["effects"] if x["id"] not in readme]
    res["7"] = (complete and not lit and from_file and not missing, f"{len(doc['effects'])} entries complete: {complete}; planted numbers found as literals in generate.py: {lit or 'none'}; KAPPA, LOAD_SEX and LOAD_MAX are read from planted.json only: {from_file}; entry ids missing from sandbox/README.md: {missing or 'none'}")
    return {k: {"holds": bool(ok), "words": w} for k, (ok, w) in res.items()}


def T_on_seed(scratch, seed, doc, reuse=False, keep=False, judgment=False):
    """One pair of builds and the statistic. Returns the result; writes it into dev_T.json or judgment_T.json."""
    kappa = [e for e in doc["effects"] if e["parameter"] == "kappa"][0]["value"]
    name = "judgment_T.json" if judgment else "dev_T.json"
    path = results_file(name)
    res = json.load(open(path)) if os.path.exists(path) else {
        "what": ("JUDGMENT of sandbox/planted_100k/REGISTRATION.md: the statistic T on the judgment seeds, each built once with the plant on. " if judgment else
                 "The statistic T of sandbox/planted_100k/REGISTRATION.md on DEVELOPMENT seeds, where anything may be looked at. ") + "Written by check_planted.py --registration 100k --T; do not edit.",
        "registered_size": REG["size"], "seeds": {}}
    if not REGISTERED_SIZE:
        res["CODE_TEST"] = f"built at {PEOPLE:,} people to test the code; this is NOT the registration at {REG['size']:,} and says nothing about it"
    if judgment and str(seed) in res["seeds"]:
        sys.exit(f"seed {seed} has been judged already (planted_100k/judgment_T.json): a judgment seed is built and judged once")
    r = {"seed": seed, "people": PEOPLE, "kappa": kappa, "date": datetime.date.today().isoformat(), "kind": "judgment" if judgment else "development",
         "estimator_as_registered": estimator_hash_100k() == REG["estimator"]["sha256"], "generator_files_that_differ_from_the_registration": generator_as_registered()}
    if judgment and REGISTERED_SIZE:
        # every attempt is written down BEFORE anything is built, so that a judgment that was interrupted cannot be run again
        # unseen: a second attempt on a seed is refused here and is for the owner to decide, in a dated amendment.
        ap = os.path.join(REGDIR, "judgment_attempts.json")
        att = json.load(open(ap)) if os.path.exists(ap) else {"what": "Every attempt at a judgment seed, written by check_planted.py before the build starts (added after the review of 23 December 2026; the judgment of seeds 4 to 7 was run before this file existed, and its order rests on logs/judgment.log). A seed listed here without a result in judgment_T.json was interrupted: it is not run again without a dated amendment.", "attempts": []}
        if any(a["seed"] == seed for a in att["attempts"]):
            sys.exit(f"seed {seed} has an attempt on record (planted_100k/judgment_attempts.json) and no result: it was interrupted. A judgment seed is built once; what happens now is for a dated amendment, not for a second run.")
        att["attempts"].append({"seed": seed, "started": datetime.datetime.now().isoformat(timespec="seconds"), "kappa": kappa, "planted_json_sha256": hashlib.sha256(json.dumps(doc, sort_keys=True, ensure_ascii=False).encode()).hexdigest()})
        json.dump(att, open(ap, "w"), indent=1)
    ok_null = build_one(scratch, "null", seed, reuse=reuse)
    if not ok_null:
        r.update(built=False, why="the null population did not build (the generator's checks stopped it). For a judgment seed the registration's replacement rule applies; no planted population of this seed was built.")
    elif not build_one(scratch, "planted", seed, doc=doc, reuse=reuse):
        r.update(built=False, why="the planted population did not build (the generator's checks stopped it)" + ("; for a judgment seed this counts as a failure of the seed" if judgment else ""))
    else:
        N, P = out(scratch, "null", seed), out(scratch, "planted", seed)
        town = os.path.dirname(os.path.dirname(P))
        used = [e for e in json.load(open(os.path.join(town, "sandbox", "planted.json")))["effects"] if e["parameter"] == "kappa"][0]["value"]
        about = json.load(open(os.path.join(town, "data", "sandbox.json")))
        n, p = md5s(N), md5s(P)
        bef = [f for f in n if f.startswith("BEF")]
        assert json.load(open(os.path.join(town, "sandbox", "planted.json"))) == doc, "the planted population in the scratch folder was built with another planted.json than the one given"
        assert used == kappa and about["start"] == PEOPLE and all(n[f] == p.get(f) for f in bef) and "planted_child_penalty.csv" in p and "planted_child_penalty.csv" not in n, "not a null and a planted population of this seed, size and kappa"
        if seed == REG["published_seed"] and REGISTERED_SIZE:
            base = json.load(open(os.path.join(REGDIR, "null_md5.json")))["files"]
            r["null_files_equal_null_md5"] = base == n
        truth = about["planted"]["truth"]
        r.update(built=True, version=about.get("version"), key_value_reached={k: truth[k] for k in ("reached", "target", "mothers", "event_time", "first_births")}, key_checked=truth["checked"])
        r.update(statistic_T(N, P, seed, extract=os.path.join(scratch, "extracts", f"T_rows_seed_{seed}_{PEOPLE}.csv.gz")))
        r["structure"] = structure_100k(N, P, doc)
        for k, v in r["structure"].items():
            print(f"  structure {k}, seed {seed}: {'holds' if v['holds'] else 'DOES NOT HOLD'} | {v['words']}", flush=True)
    if judgment:
        tol = json.load(open(os.path.join(REGDIR, "tolerance.json")))["tolerance"]
        r["tolerance"] = tol
        r["within_tolerance"] = bool(r.get("built") and abs(r["T"]) <= tol)
        r["structure_holds"] = bool(r.get("built") and all(v["holds"] for k, v in r["structure"].items() if k in REG["judgment"]["structure_checks_that_count_on_a_judgment_pair"]))
        r["passed"] = bool(r["within_tolerance"] and r["structure_holds"] and r["estimator_as_registered"] and not r["generator_files_that_differ_from_the_registration"])
    res["seeds"][str(seed)] = r
    if judgment:
        done = [s for s in REG["judgment_seeds"] if str(s) in res["seeds"]]
        res["verdict"] = ("not complete: judged so far " + str(done)) if len(done) < len(REG["judgment_seeds"]) else \
            ("PASSED on all four judgment seeds" if all(res["seeds"][str(s)]["passed"] for s in done) else "FAILED: the stop rule applies, the plant is not released at this size and there is no further recovery test for this version")
    json.dump(res, open(path, "w"), indent=1)
    if r.get("built"):
        d = r["described_not_tested"]
        print(f"  T, seed {seed} ({r['kind']}{'' if REGISTERED_SIZE else ', CODE TEST at ' + format(PEOPLE, ',') + ' people'}): T = {r['T']:+.5f}, bootstrap s.e. {r['T_bootstrap_se']:.5f} ({r['bootstrap_draws']} draws) | women's coefficient at year {REG['T']['event_time']}: "
              f"null {r['womens_coefficient_null']:,.0f}, planted {r['womens_coefficient_planted']:,.0f}, change {r['womens_coefficient_null'] - r['womens_coefficient_planted']:,.0f} kr.; the key's gaps through the same regression {r['coefficient_of_the_keys_gaps']:,.0f} kr.; "
              f"counterfactual {r['counterfactual_planted']:,.0f} | {r['women_at_event_time']} women ({r['women_with_a_load_at_event_time']} with a load) | kappa {kappa}, key value {r['key_value_reached']['reached']} | "
              f"described, not tested: paired {d['paired']:.4f}, key's plain ratio {d['key_plain_ratio_same_sample']:.4f}" + (f" | tolerance {r['tolerance']:.5f}: {'pass' if r['passed'] else 'FAIL'}" if judgment else ""), flush=True)
    else:
        print(f"  T, seed {seed}: not computed | {r['why']}", flush=True)
    if not keep:
        for kind in ("null", "planted"):
            shutil.rmtree(os.path.join(scratch, kind, f"seed_{seed}"), ignore_errors=True)
    return r


def tolerance_100k():
    """The registered formula, applied to dev_T.json. Writes planted_100k/tolerance.json with every input, once."""
    rule, path = REG["tolerance_rule"], results_file("tolerance.json")
    if os.path.exists(path) and REGISTERED_SIZE:
        sys.exit("planted_100k/tolerance.json exists: the tolerance is computed once and not again")
    got = json.load(open(results_file("dev_T.json")))["seeds"]
    seeds_ = REG["development_seeds"]
    miss = [s for s in seeds_ if str(s) not in got or not got[str(s)].get("built")]
    if miss:
        sys.exit(f"dev_T.json has no result for development seeds {miss}")
    rs = [got[str(s)] for s in seeds_]
    assert all(r["kappa"] == rule["development_kappa"] and r["people"] == PEOPLE and r["bootstrap_draws"] == REG["T"]["bootstrap"]["draws"] for r in rs), "the development results are not at the registered kappa, size and number of draws"
    assert all(r["estimator_as_registered"] and not r["generator_files_that_differ_from_the_registration"] for r in rs), "a development result was made with another estimator or generator"
    mean_T = sum(r["T"] for r in rs) / len(rs)
    mean_se = sum(r["T_bootstrap_se"] for r in rs) / len(rs)
    raw = abs(mean_T) + rule["multiplier"] * mean_se
    tol = min(raw, rule["cap"])
    doc = {"what": "The tolerance of the recovery statistic T, from the formula fixed in sandbox/planted_100k/registration.json before any planted population of 100,000 people was built. Written by check_planted.py --registration 100k --tolerance; do not edit.",
           "formula": rule["formula"], "date": datetime.date.today().isoformat(), "people": PEOPLE, "kappa_of_the_development_builds": rule["development_kappa"],
           "inputs": [{"seed": r["seed"], "T": r["T"], "T_bootstrap_se": r["T_bootstrap_se"], "bootstrap_draws": r["bootstrap_draws"], "women_at_event_time": r["women_at_event_time"], "key_value_reached": r["key_value_reached"]["reached"]} for r in rs],
           "mean_T": mean_T, "absolute_mean_T": abs(mean_T), "mean_bootstrap_se": mean_se, "multiplier": rule["multiplier"], "before_the_cap": raw, "cap": rule["cap"], "cap_binds": raw > rule["cap"],
           "tolerance": tol, "judged": f"|T| at most {tol} on each of the judgment seeds {REG['judgment_seeds']}"}
    if not REGISTERED_SIZE:
        doc["CODE_TEST"] = f"built at {PEOPLE:,} people to test the code; this is NOT the registered tolerance"
    json.dump(doc, open(path, "w"), indent=1)
    print(f"tolerance{'' if REGISTERED_SIZE else ' (CODE TEST at ' + format(PEOPLE, ',') + ' people)'}: |mean T| {abs(mean_T):.6f} + {rule['multiplier']} x mean bootstrap s.e. {mean_se:.6f} = {raw:.6f}; cap {rule['cap']}; tolerance {tol:.6f} -> {path}")


def null_100k(scratch):
    """The null population of the published seed against planted_100k/null_md5.json (with --write: make that file, once)."""
    seed, path = REG["published_seed"], os.path.join(REGDIR, "null_md5.json")
    if not build_one(scratch, "null", seed, reuse="--reuse" in sys.argv):
        sys.exit("the null population did not build")
    town = os.path.join(scratch, "null", f"seed_{seed}")
    about = json.load(open(os.path.join(town, "data", "sandbox.json")))
    files = md5s(out(scratch, "null", seed))
    assert about["start"] == PEOPLE and "planted" not in about and "planted_child_penalty.csv" not in files
    differ = generator_as_registered()
    if "--write" in sys.argv:
        if not REGISTERED_SIZE or os.path.exists(path) or differ:
            sys.exit(f"null_md5.json is written once, at the registered size, with the registered generator (size {PEOPLE:,}; exists: {os.path.exists(path)}; generator files that differ: {differ})")
        git = lambda *a: subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, text=True).stdout.strip()
        json.dump({"what": "md5 of every CSV that sandbox/generate.py writes with the planted effects off (DATAMARK_PLANT=0) at 100,000 people on the published seed. A later build with the switch off must reproduce every one of them; a planted build must leave the registers named in REGISTRATION.md the same.",
                   "people": PEOPLE, "seed": seed, "version": about.get("version"), "commit": git("rev-parse", "HEAD"), "commit_subject": git("log", "-1", "--format=%s"), "date": datetime.date.today().isoformat(),
                   "how": "Built in a scratch folder through sandbox/loop/seeds.py (generate.py copied with its seed line as it stands, its inputs linked), DATAMARK_N=100000 DATAMARK_PLANT=0, Python 3.12. The sha256 of generate.py and of every input are in registration.json and were checked when this was written. README.md in the output folder is not in the list (documentation, not a register).",
                   "count": len(files), "files": files}, open(path, "w"), indent=1)
        print(f"written: planted_100k/null_md5.json, {len(files)} CSVs, {PEOPLE:,} people, seed {seed}")
        return
    if not REGISTERED_SIZE:
        print(f"CODE TEST at {PEOPLE:,} people: the null population built, {len(files)} CSVs; there is no registered md5 at this size to compare with")
        return
    base = json.load(open(path))["files"]
    bad = sorted(f for f in set(base) | set(files) if base.get(f) != files.get(f))
    print(f"  null files: {'pass' if not bad and not differ else 'FAIL'} | switch off: {len(files)} CSVs, {len(base)} in planted_100k/null_md5.json, {len(bad)} differ" + (f" (first: {bad[:5]})" if bad else "") + f"; generator files that differ from the registration: {differ or 'none'}")
    sys.exit(1 if bad or differ else 0)


def main_100k():
    scratch, args = sys.argv[1], sys.argv[2:]
    if not REGISTERED_SIZE:
        print(f"CODE TEST: building at {PEOPLE:,} people, not the registered {REG['size']:,}. Nothing is written into sandbox/planted_100k.", flush=True)
    if "--null" in args:
        return null_100k(scratch)
    if "--tolerance" in args:
        return tolerance_100k()
    if "--T" not in args:
        sys.exit("say what to do: --null, --T <seeds> --planted <file>, or --tolerance (see the top of this file)")
    seeds_ = []
    for a in args[args.index("--T") + 1:]:
        if a.startswith("--"):
            break
        seeds_.append(int(a))
    judgment = "--judgment" in args
    doc = json.load(open(_arg("--planted") or os.path.join(HERE, "planted.json")))
    kappa = [e for e in doc["effects"] if e["parameter"] == "kappa"][0]["value"]
    if not doc.get("on") or not kappa:
        sys.exit(f"the planted.json given plants nothing (on: {doc.get('on')}, kappa {kappa}): give one with --planted")
    allowed = REG["judgment_seeds"] if judgment else REG["development_seeds"]
    other = [s for s in seeds_ if s not in allowed]
    if other or not seeds_:
        sys.exit(f"{'judgment' if judgment else 'development'} seeds are {allowed}; refused: {other or 'no seed given'}" + ("" if judgment else f". Judgment seeds {REG['judgment_seeds']} are built with the plant on by --judgment only."))
    if judgment and judgment_allowed(doc) is not None:
        sys.exit("no judgment: " + judgment_allowed(doc))
    if generator_as_registered() and REGISTERED_SIZE:
        sys.exit(f"the generator is not the registered one, so nothing is measured under this registration: {generator_as_registered()}")
    for s in seeds_:
        T_on_seed(scratch, s, doc, "--reuse" in args, "--keep" in args, judgment)
    if judgment:
        print("judgment:", json.load(open(results_file("judgment_T.json")))["verdict"])


if __name__ == "__main__":
    main_100k() if REG is not None else main()
