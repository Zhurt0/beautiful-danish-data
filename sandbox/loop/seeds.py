"""Build the town with other seeds, without touching the generator or the published files.

A benchmark tests whether the generator contains a mechanism, and the generator can be run as often as needed. This
copies sandbox/generate.py into a scratch folder with only the seed changed, links its inputs next to it, and runs it
there, so that sandbox/out, the zip and data/sandbox.json of the published town are left alone.

Run: python3 sandbox/loop/seeds.py <scratch folder> <seed> [<seed> ...]
The size is 10,000 people unless DATAMARK_N says otherwise. The planted effects (sandbox/planted.json) are in a town of the size
they were calibrated at and in no other, unless DATAMARK_PLANT is 0 (never) or 1 (always).
Each town ends up in <scratch folder>/seed_<seed>/sandbox/out/*.csv. Prints the time and peak memory of every build."""
import json, os, re, resource, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SB = os.path.dirname(HERE)


def build(scratch, seed, planted=None):
    """planted: None links sandbox/planted.json like the other inputs; a dictionary is written in its place (calibrate_planted.py).
    The environment passes through, so DATAMARK_PLANT=0 builds the town without the planted effects."""
    town = os.path.join(scratch, f"seed_{seed}")
    for d in ("sandbox", "files/sandbox", "data"):
        os.makedirs(os.path.join(town, d), exist_ok=True)
    src = open(os.path.join(SB, "generate.py")).read()
    new, n = re.subn(r'(VERSION, N0, SEED = "[^"]+", [\d_]+, )\d+', rf"\g<1>{seed}", src)
    assert n == 1, "the seed line of generate.py was not found"
    open(os.path.join(town, "sandbox", "generate.py"), "w").write(new)
    for f in ("calibration.json", "classifications.json", "conformance.json", "README.md", "more_registers.py", "calibration_more.json", "more_codes.json", "dst_variables.json", "cancer_register.py", "cancer.json", "grades_register.py", "grades.json", "pensions_register.py", "pensions.json", "deaths_register.py", "deaths.json", "children_register.py", "experience.py", "experience.json", "income_parts.py", "income_parts.json", "patients_register.py", "patients.json", "sssy_register.py", "sssy.json", "homes_register.py", "homes.json", "families_register.py", "families.json", "owners_register.py", "owners.json", "leavers_register.py", "leavers.json", "courses_register.py", "courses.json", "psychiatry_register.py", "psychiatry.json", "births_register.py", "births.json", "pay_register.py", "pay.json", "trade_register.py", "trade.json", "accounts_register.py", "accounts.json", "contributions_register.py", "contributions.json", "cars_register.py", "cars.json", "foreign_firms.py", "foreign_firms.json", "sales_register.py", "sales.json", "research_register.py", "research.json", "deduction_register.py", "deduction.json", "bank_accounts.py", "bank_accounts.json", "victims_register.py", "victims.json", "imprisonment_register.py", "imprisonment.json", "where.py", "work_geo.py", "geography.json", "planted.json"):
        link = os.path.join(town, "sandbox", f)
        if f == "planted.json" and planted is not None:
            if os.path.lexists(link):
                os.remove(link)
            json.dump(planted, open(link, "w"))
        elif not os.path.lexists(link):
            os.symlink(os.path.join(SB, f), link)
    t0 = time.time()
    env = {**os.environ, "DATAMARK_N": os.environ.get("DATAMARK_N") or "10000"}
    r = subprocess.run([sys.executable, os.path.join(town, "sandbox", "generate.py")], capture_output=True, text=True, env=env)
    mem = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / (1024 ** 2 if sys.platform == "darwin" else 1024)   # macOS counts bytes, Linux kilobytes
    ok = r.returncode == 0
    print(f"seed {seed}: {'ok' if ok else 'FAILED'} in {time.time() - t0:.0f} s, peak memory of the largest build so far {f'{mem / 1024:.2f} GB' if mem > 1024 else f'{mem:.0f} MB'}" + ("" if ok else " | " + r.stderr.strip().splitlines()[-1][:200]), flush=True)
    return ok


if __name__ == "__main__":
    scratch = sys.argv[1]
    done = [build(scratch, int(s)) for s in sys.argv[2:]]
    print(sum(done), "of", len(done), "towns built")
