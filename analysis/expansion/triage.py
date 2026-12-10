"""Step 4a: sort every candidate into a group, using the best evidence available for it.

With a full text we downloaded (PDF checked to be the paper itself):
  excluded_no_mention   Denmark/Danish never mentioned before the references
  excluded_in_passing   1-4 mentions in the body and none of the data phrases (affiliation, country list, citation)
  review_text           a data phrase or 5+ mentions: decide from the passages
Without a PDF but with OpenAlex's full-text index:
  excluded_ft_no_mention   the index has no Denmark/Danish/Copenhagen/Aarhus/Odense/Danes
  excluded_ft_passing      mentions, but none of the specific Danish-data phrases
  review_phrases           a Danish-data phrase: decide from the abstract, the phrases and the paper itself
Without any full text:
  review_abstract       decide from title, abstract and authors; unclear cases are looked up by hand
Writes work/triage.csv and work/review_batches/<kind>_NN.json.
"""
import csv, json, os, random, re, shutil, sys
from collections import Counter

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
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
WEAK_PHRASES = {"in Denmark", "evidence from Denmark", "register data", "administrative registers"}


def main():
    import fulltext_check as fc
    cand = {r["openalex"]: r for r in csv.DictReader(open(os.path.join(W, "candidates.csv")))}
    uni = {}
    for l in open(os.path.join(W, "universe.jsonl")):
        w = json.loads(l)
        uni[w["openalex"]] = w
    checks = {}
    for l in open(os.path.join(W, "fulltext_check_v2.jsonl")):
        x = json.loads(l)
        checks[x["openalex"]] = x
    hf = json.load(open(os.path.join(W, "has_fulltext.json")))
    ft_dk = set(json.load(open(os.path.join(W, "ft_dk_hits.json"))))
    phrases = json.load(open(os.path.join(W, "phrase_check.json")))
    rows, review = [], {"text": [], "phrases": [], "abstract": []}
    for oid, x in checks.items():
        w = uni[oid]
        group, evidence = "", ""
        item = {"id": oid, "journal": w["journal"], "year": w["year"], "title": w["title"],
                "authors": "; ".join(a["name"] or "" for a in w["authors"])[:300], "abstract": w["abstract"][:1200],
                "doi": w["doi"], "link": (w.get("landing_urls") or [""])[0]}
        if x["status"] == "read":
            path = os.path.join(W, "text", oid + ".txt")
            body = fc.body_of(open(path, errors="ignore").read()) if os.path.exists(path) else ""
            hits = sorted({m.group(0).lower() for m in STRONG.finditer(body)})
            evidence = "; ".join(hits[:8])
            n = x.get("n_dk_body", 0)
            group = "excluded_no_mention" if n == 0 else ("review_text" if hits or n >= 5 else "excluded_in_passing")
            if group == "review_text":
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
                review["text"].append(dict(item, n_mentions=n, text_source=x.get("source"), passages=ps))
        elif hf.get(oid, [False])[0]:
            strong = [p for p in phrases.get(oid, []) if p not in WEAK_PHRASES]
            evidence = "; ".join(phrases.get(oid, []))
            if oid not in ft_dk:
                group = "excluded_ft_no_mention"
            elif not strong:
                group = "excluded_ft_passing"
            else:
                group = "review_phrases"
                review["phrases"].append(dict(item, phrases_in_full_text=phrases.get(oid, [])))
        else:
            group = "review_abstract"
            review["abstract"].append(dict(item, nets=(cand.get(oid) or {}).get("nets", "forthcoming")))
        rows.append({"openalex": oid, "doi": w["doi"], "journal": w["journal"], "year": w["year"], "title": w["title"],
                     "group": group, "n_dk_body": x.get("n_dk_body", ""), "evidence": evidence, "text_source": x.get("source", ""),
                     "nets": (cand.get(oid) or {}).get("nets", "forthcoming" if oid.startswith("fc:") else "")})
    with open(os.path.join(W, "triage.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    bd = os.path.join(W, "review_batches")
    shutil.rmtree(bd, ignore_errors=True)
    os.makedirs(bd)
    random.seed(7)
    sizes = {"text": 60, "phrases": 120, "abstract": 160}
    for kind, items in review.items():
        random.shuffle(items)
        s = sizes[kind]
        for i in range(0, len(items), s):
            json.dump(items[i:i + s], open(os.path.join(bd, f"{kind}_{i // s:02d}.json"), "w"), ensure_ascii=False, indent=0)
    print(Counter(r["group"] for r in rows))
    print({k: (len(v), (len(v) + sizes[k] - 1) // sizes[k]) for k, v in review.items()}, "(items, batches)")


if __name__ == "__main__":
    main()
