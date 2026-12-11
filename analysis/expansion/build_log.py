"""Step 5: the screening log. One row per candidate (every article caught by any search, plus accepted papers), with
the stage that decided it, the decision and the reason. Writes analysis/expansion/screening_log.csv (committed) and
prints the included papers.

Decision order (later stages override earlier ones):
  triage (automatic, from full text or OpenAlex's full-text index) -> reading of passages/abstracts ->
  source check of unclear cases and of includes that rested on an abstract -> manual decisions (MANUAL below).
"""
import csv, glob, json, os
from collections import Counter

HERE = os.path.dirname(__file__)
W = os.path.join(HERE, "work")
AUTO_REASON = {
    "excluded_no_mention": "Full text read: Denmark/Danish never mentioned before the references",
    "excluded_in_passing": "Full text read: Denmark mentioned only in passing (affiliation, country list, citation), no data phrase",
    "excluded_ft_no_mention": "OpenAlex full-text index: no Denmark/Danish/Copenhagen/Aarhus/Odense/Danes",
    "excluded_ft_passing": "OpenAlex full-text index: Denmark mentioned, but none of the Danish-data phrases",
}
# Manual decisions after reading the sources (id -> (decision, reason)). The four borderline cases were decided by
# the maintainer on 11 December 2026: historical records, review essays and the GRID overview are out; a paper that
# analyses register data for its motivating facts is in.
MANUAL = {
    "fc:8cfda4073e": ("exclude", "Pseudo-event method validated on US panel data (PSID); Danish evidence only cited (NBER w30176)"),
    "W2949000660": ("exclude", "Weekly HPV vaccination counts by birth cohort (Statens Serum Institut): aggregate series, not register microdata"),
    "W1544710532": ("unsure", "Published abstract: model matched to 'detailed Danish household data' (wages, time use, sorting); source not named; read the article"),
    "W4402077745": ("exclude", "Field experiment; CPR used only to draw the sample and correct for attrition (same rule as other experiments on the site)"),
    "W4308473136": ("exclude", "JEP review essay on Danish flexicurity; one figure from monthly payroll records, otherwise aggregates"),
    "W4411023422": ("exclude", "Historical Sound Toll records 1668-1857 (Danish customs), aggregated to city-level trade flows"),
    "W7160115874": ("exclude", "Danish data are annual country-level dividend-withholding tax revenue; firm data from Compustat (aggregate + commercial)"),
    "W4312358542": ("exclude", "GRID overview: analyses harmonised statistics produced by country teams from their registers; the Danish register analysis is the separate QE paper (included)"),
    "W1511648356": ("include", "Danish ownership register and property sales (Statistics Denmark) used for the motivating facts; the rest is a model"),
}


def main():
    tri = {r["openalex"]: r for r in csv.DictReader(open(os.path.join(W, "triage.csv")))}
    cand = {r["openalex"]: r for r in csv.DictReader(open(os.path.join(W, "candidates.csv")))}
    read = {}
    for f in glob.glob(os.path.join(W, "review_decisions", "*.csv")):
        for r in csv.DictReader(open(f)):
            read[r["id"]] = r
    ver = {}
    for f in glob.glob(os.path.join(W, "verify_decisions_*.csv")):
        for r in csv.DictReader(open(f)):
            ver[r["id"]] = r
    rows = []
    for oid, t in tri.items():
        stage, dec, reason, src = "automatic", "exclude", AUTO_REASON.get(t["group"], ""), t["text_source"]
        if oid in read:
            stage, dec, reason = "reading (" + t["group"] + ")", read[oid]["decision"].strip().lower(), read[oid]["reason"]
        if oid in ver:
            stage, dec = "source check", ver[oid]["decision"].strip().lower()
            reason, src = (ver[oid]["data_quote"] or ver[oid]["note"])[:300], ver[oid]["source_url"]
        if oid in MANUAL:
            stage, (dec, reason) = "manual", MANUAL[oid]
        rows.append({"id": oid, "doi": t["doi"], "journal": t["journal"], "year": t["year"] if not oid.startswith("fc:") else "forthcoming",
                     "title": t["title"], "searches": t["nets"], "stage": stage, "decision": dec, "reason": reason, "source": src})
    # papers already on the site, and AEA P&P / book reviews dropped before the full-text step
    for oid, c in cand.items():
        if oid in tri:
            continue
        if c["on_site"]:
            d, r = "on site", "Already on the site (" + c["on_site"] + ")"
        elif c["aea_pp"] == "1":
            d, r = "exclude", "AEA Papers and Proceedings issue"
        else:
            d, r = "exclude", "Not a research article (" + c["type"] + ")"
        rows.append({"id": oid, "doi": c["doi"], "journal": c["journal"], "year": c["year"], "title": c["title"], "searches": c["nets"],
                     "stage": "automatic", "decision": d, "reason": r, "source": ""})
    # papers already on the site (forthcoming items were added after the on-site check, so match every row by title)
    import re
    norm = lambda x: re.sub(r"[^a-z0-9]", "", (x or "").lower())
    site = {norm(p["title"]): p["id"] for p in json.load(open(os.path.join(HERE, "..", "..", "data", "papers.json")))}
    for r in rows:
        if norm(r["title"]) in site and r["decision"] != "on site":
            r["decision"], r["reason"], r["stage"] = "on site", "Already on the site (" + site[norm(r["title"])] + ")", "automatic"
    rows.sort(key=lambda r: (r["journal"], str(r["year"]), r["title"]))
    with open(os.path.join(HERE, "screening_log.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(Counter(r["decision"] for r in rows))
    for r in rows:
        if r["decision"] in ("include", "unsure", "borderline"):
            print(f'{r["decision"]:7s} {r["journal"][:28]:28s} {r["year"]} | {r["title"][:90]}')


if __name__ == "__main__":
    main()
