"""Do manufacturers export the goods of their own industry? Checks of UHDI and UH_VARER, and of the kinds of goods in trade.json that they are drawn from.

Written and committed before the repair of fetch_trade.py and trade_register.py that it tests (28 December 2026), with the bars of tests_trade_goods.csv.
The fault: figures that Statistics Denmark keeps secret were read as 0, so in the build before the repair clothing makers export steel goods and shoe makers plants,
and only a fifth of what manufacturers export are goods that their industry makes.

A good **fits** a firm if its heading (the first four digits) is made by the firm's division of industry (two digits). Who makes what is tests_goods_industry.csv: 1,073 headings from the
annex of Commission Regulation (EU) 2015/1711, which gives for every industrial product its industry (the first four digits of its number) and its codes of the Combined Nomenclature
(https://www.legislation.gov.uk/eur/2015/1711; reuse under Commission Decision 2011/833/EU), and 11 headings of coal, oil and gas, which the regulation leaves out, tied by hand (STYLISED).
A firm's industry is the one it has in most years of FIRM, as in trade_register.py. Manufacturers: divisions 05 to 33 without 09 and 33, which sell services and make no goods of the key.
**So repair and installation (33) is not in F.** Its firms export goods, and none can fit. The share with them is printed beside it, without a bar (added on 29 December 2026 after a review).

- F: the share of the exports of manufacturers that fits, at least 75 per cent. The design expects 81. All manufacturers, and those that report their sales to Statistics Denmark (10 full-time employees or 100 million
  kroner of turnover, no bakeries).
- H: exports that do not fit are goods bought and sold again. Over the turnover of the firms that report they are at most the published share of goods bought and sold again (StatBank OMS6, line HANDEL over SAMLET).
- K: four industries whose total is secret: the published share of their own kind of goods is not known, the design expects 99 per cent of clothes and shoes (kind "other"), 99 of medicine (chemicals), most of fuel at refineries. Bar 90. Weak: this follows from the rule.
The bars of F and H hold for 100,000 people and the published seed; for another size the numbers are shown without a verdict. K is about trade.json and holds always. A miss stays a miss.

Run: python3 sandbox/check_trade_goods.py [<folder of CSVs>]"""
import csv, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
read = lambda folder, name: csv.DictReader(open(os.path.join(folder, name + ".csv"), encoding="utf-8", newline=""))
KEY = defaultdict(set)
for _r in csv.DictReader(open(os.path.join(HERE, "tests_goods_industry.csv"), encoding="utf-8")):
    KEY[_r["heading"]].add(_r["industry"])


def main(folder):
    tests = list(csv.DictReader(open(os.path.join(HERE, "tests_trade_goods.csv"), encoding="utf-8")))
    people = sum(1 for _ in read(folder, "BEF200712"))
    seen, firm = defaultdict(Counter), {}
    for y in range(2008, 2023):
        firm[y] = {r["CVRNR"]: r for r in read(folder, f"FIRM{y}")}
        for c, r in firm[y].items():
            seen[c][r["GF_BRANCHE"].zfill(6)] += 1
    industry = {c: min(v, key=lambda b: (-v[b], b)) for c, v in seen.items()}
    maker = lambda c: 5 <= int(industry[c][:2]) <= 32 and industry[c][:2] != "09"
    got, by = {}, defaultdict(lambda: [0.0, 0.0])
    for y in sorted({int(t["year"]) for t in tests if t["id"][0] in "FH"}):
        reports = lambda c: c in firm[y] and (float(firm[y][c]["GF_AARSV"]) >= 10 or float(firm[y][c]["GF_OMS"]) > 1e8) and industry[c] not in ("107120", "321100")
        s = Counter()
        for r in read(folder, f"UHDI{y}" if y < 2010 else f"UH_VARER{y}"):
            c = r["CVRNR"]
            if r["IE"] == "2" and industry[c][:2] == "33":
                s["repair"] += int(r["VRD"])
            if r["IE"] != "2" or not maker(c):
                continue
            made, v = KEY.get(r["VARE"][:4], ()), int(r["VRD"])
            fits = any(n[:2] == industry[c][:2] for n in made)
            for g in ("all", "report") if reports(c) else ("all",):
                s[g] += v
                s[g, "fits"] += v * fits
                s[g, "class"] += v * (industry[c][:4] in made)
            by[industry[c][:2]][0] += v
            by[industry[c][:2]][1] += v * fits
        turnover = sum(float(r["GF_OMS"]) for c, r in firm[y].items() if maker(c) and reports(c))
        for g, k in (("all", "Fa"), ("report", "Fr")):
            got[f"{k}-{y}"] = 100 * s[g, "fits"] / s[g] if s[g] else 0.0
        got[f"H-{y}"] = 100 * (s["report"] - s["report", "fits"]) / turnover if turnover else 0.0
        print(f"{y}: exports of manufacturers {s['all'] / 1e6:,.0f} million kr.; fits the division {got[f'Fa-{y}']:.1f}%, the class {100 * s['all', 'class'] / max(1, s['all']):.1f}%; of firms that report {s['report'] / 1e6:,.0f} million, {got[f'Fr-{y}']:.1f}%; "
              f"with repair and installation ({s['repair'] / 1e6:,.0f} million) {100 * s['all', 'fits'] / max(1, s['all'] + s['repair']):.1f}% fits")
    kinds = json.load(open(os.path.join(HERE, "trade.json"), encoding="utf-8"))["kinds"]["2"]
    miss = 0
    for t in tests:
        if t["id"][0] == "K":
            g = 100 * kinds[t["id"].split("-")[1]][t["id"].split("-")[2]]
        else:
            g = got[t["id"]]
        ok = float(t["lowest"]) <= g <= float(t["highest"])
        verdict = t["id"][0] == "K" or people == PEOPLE
        miss += verdict and not ok
        print(f"{t['id']:<16} {g:6.1f}  [{t['lowest']} to {t['highest']}]  {('pass' if ok else 'MISS') if verdict else 'no verdict'}  {t['what']}")
    print("by division, all these years: " + "; ".join(f"{d} {100 * b / a:.0f}% of {a / 1e6:,.0f} million" for d, (a, b) in sorted(by.items()) if a))
    print(f"{miss} miss" + ("" if people == PEOPLE else f" ({people:,} people: only K has a verdict)"))
    return bool(miss)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
