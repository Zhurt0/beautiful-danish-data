"""Add the papers of the December 2026 expansion to the Publication analysis, keeping the 184 earlier papers exactly as
they were (their underlying inputs were not saved, so they are not recomputed).

- analysis/top5_regression_data.csv: 33 rows appended (work/pub_new_rows.json); missing values get the same fill-in
  values the earlier rows use (the earlier medians), with the *_miss flags set
- data/publication.json: group means and median citations over all 217 papers; the regression models (not shown on the
  site) are kept as estimated on the 184 earlier papers and marked so
- data/authors_ra.json: research assistants thanked in the new papers and their current positions (work/ra_careers_new.json)
- data/acknowledgments.json: funders, any-funder shares, people thanked per paper and highly cited people thanked,
  added to the earlier totals; funders outside the site's categories are left out (US university programmes, a Swiss
  private foundation, the Canadian research council), so they add no category row
"""
import csv, json, math, os, statistics

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..", "..")
W = os.path.join(HERE, "work")
CANON = ["Independent Research Fund Denmark", "Danish National Research Foundation", "Other European public funders",
         "Economic Policy Research Network (EPRN)", "Other US foundations", "Rockwool Foundation", "European Research Council",
         "Other Danish foundations", "US National Science Foundation", "Danish Strategic Research Council / Innovation Fund",
         "Carlsberg Foundation", "Novo Nordisk Foundation", "US National Institutes of Health", "Danish Finance Institute"]
STAR_H = 60


def fisher_p(a, b, c, d):
    """Two-sided Fisher exact test for [[a, b], [c, d]]."""
    n1, n2, k, n = a + b, c + d, a + c, a + b + c + d
    lf = lambda x: math.lgamma(x + 1)
    pr = lambda x: math.exp(lf(n1) + lf(n2) + lf(k) + lf(n - k) - lf(x) - lf(n1 - x) - lf(k - x) - lf(n2 - k + x) - lf(n))
    p0 = pr(a)
    return min(1.0, sum(pr(x) for x in range(max(0, k - n2), min(k, n1) + 1) if pr(x) <= p0 * (1 + 1e-7)))


def main():
    path = f"{ROOT}/analysis/top5_regression_data.csv"
    old = list(csv.DictReader(open(path)))
    cols = list(old[0].keys())
    new = json.load(open(f"{W}/pub_new_rows.json"))
    assert not ({r["id"] for r in old} & set(new)), "new papers already in the table"
    f = lambda r, c: float(r[c])
    fill = {c: next(f(r, c) for r in old if f(r, m) == 1) for c, m in (("log_n", "log_n_miss"), ("span", "span_miss"), ("log_cites", "cites_miss"))}
    fill["sen_max"] = statistics.median(f(r, "sen_max") for r in old)
    fill["sen_min"] = statistics.median(f(r, "sen_min") for r in old)
    rows = []
    for pid, x in new.items():
        r = {c: "" for c in cols}
        r.update({k: v for k, v in x.items() if k in cols and v is not None})
        r["id"] = pid
        r["log_n_miss"] = int(x["log_n"] is None)
        r["log_n"] = x["log_n"] if x["log_n"] is not None else fill["log_n"]
        r["span_miss"] = int(x["span"] is None)
        r["span"] = x["span"] if x["span"] is not None else fill["span"]
        r["cites_miss"] = int(x["cites"] is None)
        r["log_cites"] = math.log1p(x["cites"]) if x["cites"] is not None else fill["log_cites"]
        for c in ("sen_max", "sen_min"):
            r[c] = x[c] if x[c] is not None else fill[c]
        rows.append(r)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(old + rows)
    allr = old + rows
    # group means and median citations, [other journals, Top 5]
    pub = json.load(open(f"{ROOT}/data/publication.json"))
    for k in pub["means"]:
        pub["means"][k] = [round(statistics.mean(float(r[k]) for r in allr if int(float(r["top5"])) == t), 2) for t in (0, 1)]
    cites = lambda t: [math.expm1(float(r["log_cites"])) for r in allr if int(float(r["top5"])) == t and int(float(r["cites_miss"])) == 0]
    pub["median_cites"] = [round(statistics.median(cites(0))), round(statistics.median(cites(1)))]
    pub["n_papers"], pub["n_top5"] = len(allr), sum(int(float(r["top5"])) for r in allr)
    pub["models_note"] = "models estimated on the 184 papers listed before December 2026; not shown on the site"
    open(f"{ROOT}/data/publication.json", "w").write(json.dumps(pub, ensure_ascii=False, indent=1))
    # research assistants
    acks = json.load(open(f"{W}/acks_coded.json"))
    careers = json.load(open(f"{W}/ra_careers_new.json"))
    ara = json.load(open(f"{ROOT}/data/authors_ra.json"))
    R = ara["ra"]
    cats = dict(R["cats"])
    for c in careers:
        cats[c["category"]] = cats.get(c["category"], 0) + 1
    R["cats"] = [[k, cats.get(k, 0)] for k, _ in R["cats"]] + [[k, v] for k, v in cats.items() if k not in dict(R["cats"])]
    R["n_ra"] += len(careers)
    R["n_thanks"] += sum(a["n_ra"] for a in acks.values())
    R["n_papers"] += sum(1 for a in acks.values() if a["n_ra"] > 0)
    R["n_pdf"] += sum(int(x["has_pdf"]) for x in new.values())
    open(f"{ROOT}/data/authors_ra.json", "w").write(json.dumps(ara, ensure_ascii=False, indent=1))
    # funders and thanks
    hidx = json.load(open(f"{W}/hidx_new.json"))
    K = json.load(open(f"{ROOT}/data/acknowledgments.json"))
    T = K["thanks"]
    sums = {1: round(T["mean"][1] * K["n_top5"]), 0: T["n_mentions"] - round(T["mean"][1] * K["n_top5"])}
    star = {0: [T["star"][0], T["star"][1]], 1: [T["star"][2], T["star"][3]]}
    fund = {r["name"]: r for r in K["funders"]}
    anyf = {0: K["any_funder"][0], 1: K["any_funder"][1]}
    n_ack = {0: K["n_other"], 1: K["n_top5"]}
    for pid, a in acks.items():
        if not a["has_ack"] or not int(new[pid]["has_pdf"]):
            continue
        t = int(new[pid]["top5"])
        n_ack[t] += 1
        people = [n for n in a["thanked"] if hidx.get(n)]
        sums[t] += len(people)
        star[t][0] += any(hidx[n]["h"] >= STAR_H for n in people)
        star[t][1] += 1
        fs = [x for x in a["funders"] if x in CANON]
        anyf[t] += bool(a["funders"])
        for x in set(fs):
            fund[x]["n"] += 1
            fund[x]["top5" if t else "other"] += 1
    K["n_read"] += sum(int(x["has_pdf"]) for x in new.values())
    K["n_ack"] = n_ack[0] + n_ack[1]
    K["n_top5"], K["n_other"] = n_ack[1], n_ack[0]
    K["any_funder"] = [anyf[0], anyf[1]]
    for r in fund.values():
        r["share_top5"] = round(r["top5"] / n_ack[1], 3)
        r["share_other"] = round(r["other"] / n_ack[0], 3)
        r["p"] = round(fisher_p(r["top5"], n_ack[1] - r["top5"], r["other"], n_ack[0] - r["other"]), 3)
    K["funders"] = sorted(fund.values(), key=lambda r: -r["n"])
    T["mean"] = [round(sums[0] / n_ack[0], 1), round(sums[1] / n_ack[1], 1)]
    T["n_mentions"] = sums[0] + sums[1]
    T["star"] = [star[0][0], star[0][1], star[1][0], star[1][1]]
    T["note"] = ("papers added in December 2026: people thanked counted when they match an economist's OpenAlex profile; "
                 "median, p-values, regression and the thanks network are from the 184 earlier papers")
    open(f"{ROOT}/data/acknowledgments.json", "w").write(json.dumps(K, ensure_ascii=False, indent=1))
    print("papers", pub["n_papers"], "top5", pub["n_top5"], "| ack papers top5/other", n_ack[1], n_ack[0],
          "| thanks mean", T["mean"], "| star", T["star"], "| any funder", K["any_funder"], "| RAs", R["n_ra"])


if __name__ == "__main__":
    main()
