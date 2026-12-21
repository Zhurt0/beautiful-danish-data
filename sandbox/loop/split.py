"""The held-out split: about a fifth of the papers, chosen by a hash of the paper id so that it is stable and not picked.

Held-out papers are only ever scored. They are never used to choose, design or tune a change to the sandbox.
A paper is held out when the first eight hex digits of sha256(paper id), read as a number, leave remainder 0 when divided by 5.

Run: python3 sandbox/loop/split.py        (reads sandbox/loop/packages.csv, writes sandbox/loop/split.csv)"""
import csv, hashlib, os

HERE = os.path.dirname(os.path.abspath(__file__))


def held_out(paper):
    return int(hashlib.sha256(paper.encode()).hexdigest()[:8], 16) % 5 == 0


if __name__ == "__main__":
    rows = list(csv.DictReader(open(os.path.join(HERE, "packages.csv"))))
    with open(os.path.join(HERE, "split.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["paper", "split", "raw_build"])
        w.writerows([r["paper"], "held-out" if held_out(r["paper"]) else "train", r["raw_build"]] for r in rows)
    h = [r for r in rows if held_out(r["paper"])]
    print(len(rows), "papers |", len(h), "held out |", sum(r["raw_build"] == "yes" for r in h), "of them with raw-register build code")
    print("held out:", " ".join(r["paper"] for r in h))
