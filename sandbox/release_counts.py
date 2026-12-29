"""Adds up the check programs of the registers new in 1.2 for the pages. It reads the logs that the programs left and counts nothing itself.

A log is <program>.txt, the output of check_<program>.py on the full version. In it the last line with "<a> of <b> pass" counts; a line with several
of them is added up, unless it gives the sum itself after the word "together". The number of tests must be the one below: a log that is missing, or that
broke off before its last line, stops this program, and nothing is written.

Run after the checks:  python3 sandbox/release_counts.py <folder with the logs> --loads <today> <found> <statements> <papers>
It writes data/datamark-checks.json, which build.py reads. --loads is the count of what papers' code finds (not in this repository): the statements that find all they need under today's names, those that
do once tools/datamark_old_names has written the older ones, all statements, and the papers."""
import argparse, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = {"homes": 541, "families": 99, "owners": 195, "education_registers": 18, "trade": 25, "pensions_cars": 317, "psychiatry_births": 62, "pay_registers": 74, "crime": 72,
         "foreign_firms": 57, "sales": 27, "research": 12, "deduction": 6, "bank_accounts": 9}          # the tests that count in tests_*.csv
HEALTH = {"patients": 38, "sssy": 111}


def count(log, tests):
    """[pass, tests] of one log."""
    lines = [line for line in log.read_text(encoding="utf-8").splitlines() if re.search(r"\d+ of \d+ pass", line)] if log.exists() else []
    pairs = re.findall(r"(\d+) of (\d+) pass", lines[-1].partition("together")[2] or lines[-1]) if lines else []
    passed, n = (sum(int(p[k]) for p in pairs) for k in (0, 1))
    if n != tests:
        raise SystemExit(f"{log}: {n} tests counted, {tests} expected: is the log missing, or did it break off? Nothing is written.")
    return [passed, n]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("logs", type=Path)
    a.add_argument("--loads", type=int, nargs=4, required=True, metavar=("TODAY", "FOUND", "STATEMENTS", "PAPERS"))
    a = a.parse_args()
    out = {}
    for part, names in (("tests", TESTS), ("tests_health", HEALTH)):
        out[part] = {x: count(a.logs / f"{x}.txt", n) for x, n in names.items()}
        print(part, " of ".join(str(sum(v[k] for v in out[part].values())) for k in (0, 1)), "pass")
    out["loads"] = dict(zip(("todays_names", "satisfied", "statements", "papers"), a.loads))
    (ROOT / "data" / "datamark-checks.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
