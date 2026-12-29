"""The check of tools/older_names.csv, the list of names that older code uses.
Run: python3 sandbox/check_older_names.py <CSV folder of a build>
No older name may be a variable of that register in Datamark (BOPIKOM, once in BEF, is one of BOL and BEFADR); every name of today must be on Statistics Denmark's list (dst_variables.json) for that
register in 2020 or later (for a register that has ended, in its last year), and the column that says whether Datamark has it must agree with the build's variables.csv."""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATUS = {"renamed", "same thing", "replaced", "gone"}


def main():
    rows = list(csv.DictReader(open(os.path.join(HERE, "tools", "older_names.csv"), encoding="utf-8")))
    ours = {(r["register"], r["variable"]) for r in csv.DictReader(open(os.path.join(sys.argv[1], "variables.csv"), encoding="utf-8"))}
    dst = json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]
    bad = []
    listed = {reg: {v[0]: v[3][:4] for v in d["variables"] if len(v) == 4 and not v[0].isdigit()} for reg, d in dst.items()}     # variable: the last year it is listed for, or ""
    for r in rows:
        reg, old, new = r["register"], r["older_name"], r["todays_name"]
        if (reg, old) in ours:
            bad.append(f"{reg}.{old} is a variable of Datamark")
        if listed[reg].get(old, "0") >= "2020":
            bad.append(f"{reg}.{old} is on the list of today")
        if r["status"] not in STATUS or (r["status"] == "gone") != (new == ""):
            bad.append(f"{reg}.{old}: status {r['status']!r} with today's name {new!r}")
        if new and "" != listed[reg].get(new, "0") < min("2020", dst[reg]["last"][:4]):
            bad.append(f"{reg}.{new} is not on the list of today")
        if r["todays_name_in_datamark"] != ("yes" if (reg, new) in ours else "no"):
            bad.append(f"{reg}.{new or old}: the list says todays_name_in_datamark = {r['todays_name_in_datamark']}, the build says otherwise")
    if len({(r["register"], r["older_name"]) for r in rows}) != len(rows):
        bad.append("a name twice")
    print("\n".join("FAIL  " + b for b in bad) or f"all tests pass: {len(rows)} older names, none of them a variable of its register here")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
