"""Step 4a: sort the checked candidates into groups.

  excluded_no_mention   full text read, Denmark/Danish never mentioned before the references
  excluded_in_passing   1-4 mentions in the body and none of the data phrases below (affiliation, country list, citation)
  review                a data phrase, or 5+ mentions: read the passages (screening_rubric.md)
  no_text               no open full text found anywhere: decided from title, abstract and the working-paper version
Writes work/triage.csv and work/review_batches/batch_NN.json (passages for reading).
"""
import csv, json, os, random, re

HERE = os.path.dirname(__file__)
W = os.path.join(HERE, "work")
STRONG = re.compile(
    r"statistics denmark|danmarks statistik|\bdst\b|danish (administrative|register|registry|registries|population|tax|"
    r"data|matched|employer|longitudinal|labou?r|micro|firm|worker|household|individual|resident|citizen|child|men\b|women|"
    r"mother|father|twin|adopt|hospital|national|civil|municipal|school|student|patient|medical|health|cohort|birth|"
    r"military|conscript|unemployment|pension|wealth|income|welfare|setting|context|case|reform|policy|government|"
    r"system|economy|evidence|sample|panel|census|records?)|denmark'?s? (administrative|register|population)|"
    r"(data|evidence|records?|registers?) (from|for|on|in) denmark|danish integrated|\bida\b|civil registration|\bcpr\b|"
    r"central person|in denmark,? we|we use .{0,60}denmark|denmark (provides|offers|is an ideal|is a good|has a)", re.I)
DK = re.compile(r"denmark|danish|danes\b|statistics denmark|danmarks statistik", re.I)


def main():
    import fulltext_check as fc
    cand = {r["openalex"]: r for r in csv.DictReader(open(os.path.join(W, "candidates.csv")))}
    fcl = {r["id"]: r for r in csv.DictReader(open(os.path.join(W, "forthcoming.csv")))}
    uni = {}
    for l in open(os.path.join(W, "universe.jsonl")):
        w = json.loads(l)
        uni[w["openalex"]] = w
    checks = {}
    for l in open(os.path.join(W, "fulltext_check.jsonl")):
        x = json.loads(l)
        if x["openalex"] not in checks or x["status"] == "read":
            checks[x["openalex"]] = x
    rows, review = [], []
    for oid, x in checks.items():
        w = uni[oid]
        group, strong = "no_text", ""
        if x["status"] == "read":
            path = os.path.join(W, "text", oid + ".txt")
            body = fc.body_of(open(path, errors="ignore").read()) if os.path.exists(path) else ""
            hits = sorted({m.group(0).lower() for m in STRONG.finditer(body)})
            strong = "; ".join(hits[:8])
            n = x.get("n_dk_body", 0)
            group = "excluded_no_mention" if n == 0 else ("review" if hits or n >= 5 else "excluded_in_passing")
            if group == "review":
                flat = re.sub(r"\s+", " ", body)
                ps, seen = [], set()
                for m in list(STRONG.finditer(flat)) + list(DK.finditer(flat)):
                    k = m.start() // 300
                    if k in seen:
                        continue
                    seen.add(k)
                    ps.append(flat[max(0, m.start() - 250): m.end() + 250])
                    if len(ps) >= 12:
                        break
                review.append({"id": oid, "journal": w["journal"], "year": w["year"], "title": w["title"],
                               "authors": "; ".join(a["name"] or "" for a in w["authors"])[:300], "abstract": w["abstract"][:900],
                               "n_mentions": n, "source": x.get("source"), "passages": ps})
        rows.append({"openalex": oid, "doi": w["doi"], "journal": w["journal"], "year": w["year"], "title": w["title"],
                     "group": group, "n_dk_body": x.get("n_dk_body", ""), "strong_phrases": strong, "text_source": x.get("source", ""),
                     "nets": (cand.get(oid) or {}).get("nets", "forthcoming" if oid in fcl else "")})
    with open(os.path.join(W, "triage.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    os.makedirs(os.path.join(W, "review_batches"), exist_ok=True)
    random.seed(7)
    random.shuffle(review)
    size = 80
    for i in range(0, len(review), size):
        json.dump(review[i:i + size], open(os.path.join(W, "review_batches", f"batch_{i // size:02d}.json"), "w"), ensure_ascii=False, indent=0)
    from collections import Counter
    print(Counter(r["group"] for r in rows))
    print("review batches:", (len(review) + size - 1) // size)


if __name__ == "__main__":
    main()
