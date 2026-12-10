"""Step 2: run the independent nets over the article universe and merge them into one candidate list.

Nets (a candidate needs to be caught by at least one):
  text      Denmark-related words in title or abstract
  fulltext  OpenAlex full-text search hit (Denmark, Danish, Copenhagen, Aarhus, Odense, Danes)
  author    an author with a Danish affiliation on this paper, or an author already in the site's network
  cites     the paper cites at least one of the papers already on the site
Output: work/candidates.csv (one row per candidate, with the nets that caught it) and a summary on stdout.
"""
import csv, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..", "..")
W = os.path.join(HERE, "work")

TEXT = re.compile(r"\b(denmark|danish|danes|copenhagen|aarhus|odense|aalborg|jutland|zealand|statistics denmark|danmarks statistik|"
                  r"scandinavia\w*|nordic)\b", re.I)
DK_AFFIL = re.compile(r"denmark|danmark|copenhagen|k[øo]benhavn|aarhus|[åa]rhus|odense|aalborg|roskilde|lyngby|"
                      r"\bcbs\b|rockwool|\bvive\b|\bsfi\b|\bkraka\b|danmarks|danish|syddansk|\bsdu\b|\bdtu\b", re.I)
JUNK_TITLE = re.compile(r"^(front matter|back matter|frontmatter|backmatter|issue information|masthead|table of contents|"
                        r"editorial board|report of the|annual report|minutes of|errat|corrigend|retraction|correction to|"
                        r"index to volume|volume information|list of referees|referees|acknowledg|announcement|"
                        r"recent referees|forthcoming|in memoriam|obituar|call for papers|notes|books received|"
                        r"the american economic association|econometric society|program of the|report on|news)", re.I)
norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
# AER May issue = AEA Papers and Proceedings until 2017 (excluded on the site); issue numbers checked against issue sizes
PP_ISSUE = {**{y: "2" for y in range(2006, 2011)}, **{y: "3" for y in range(2011, 2014)}, **{y: "5" for y in range(2014, 2018)}}


def name_key(n):
    """Surname plus first initial, accents folded: 'Søren Leth-Petersen' -> 'lethpetersen s'."""
    import unicodedata
    n = unicodedata.normalize("NFKD", (n or "").replace("ø", "o").replace("Ø", "O").replace("æ", "ae").replace("å", "aa"))
    parts = [x for x in re.split(r"[\s.]+", "".join(ch for ch in n if not unicodedata.combining(ch)).lower()) if x]
    return (re.sub(r"[^a-z]", "", parts[-1]) + " " + parts[0][0]) if len(parts) >= 2 else ""


def load():
    uni = [json.loads(l) for l in open(os.path.join(W, "universe.jsonl"))]
    ft = json.load(open(os.path.join(W, "fulltext_hits.json"))) if os.path.exists(os.path.join(W, "fulltext_hits.json")) else {}
    existing = json.load(open(os.path.join(W, "existing.json")))
    papers = json.load(open(os.path.join(ROOT, "data", "papers.json")))
    net = json.load(open(os.path.join(ROOT, "data", "network.json")))
    return uni, ft, existing, papers, net


def main():
    uni, ft, existing, papers, net = load()
    site_ids = {v["openalex"] for v in existing.values() if v}
    site_titles = {norm(p["title"]): p["id"] for p in papers}
    site_authors = {n["openalex"].split("/")[-1] for n in net["nodes"] if n.get("openalex")}
    site_names = {name_key(n["name"]) for n in net["nodes"]} - {""}
    rows, nets_count = [], Counter()
    for w in uni:
        if JUNK_TITLE.search(w["title"].strip()) or w["type"] in ("paratext", "erratum", "retraction"):
            continue
        nets = []
        if TEXT.search(w["title"] + " " + w["abstract"]):
            nets.append("text")
        if w["openalex"] in ft:
            nets.append("fulltext")
        dk_author = any("DK" in a["countries"] for a in w["authors"]) or any(DK_AFFIL.search(s) for s in w["raw_affil"]) \
            or any(DK_AFFIL.search(i or "") for a in w["authors"] for i in a["inst"])
        known = any(a["id"] in site_authors or name_key(a["name"]) in site_names for a in w["authors"])
        if dk_author or known:
            nets.append("author")
        cited = [r for r in w["refs"] if r in site_ids]
        if cited:
            nets.append("cites")
        if not nets:
            continue
        on_site = site_titles.get(norm(w["title"])) or next((k for k, v in existing.items() if v and v["openalex"] == w["openalex"]), "")
        for n in nets:
            nets_count[n] += 1
        rows.append({"openalex": w["openalex"], "doi": w["doi"], "journal": w["journal"], "year": w["year"], "type": w["type"],
                     "title": w["title"], "nets": "+".join(nets), "dk_author": int(dk_author), "known_author": int(known),
                     "n_site_cited": len(cited), "on_site": on_site,
                     "aea_pp": int(w["journal"] == "American Economic Review" and PP_ISSUE.get(w["year"]) == ((w.get("biblio") or {}).get("issue"))),
                     "via": w.get("via", "openalex"),
                     "authors": "; ".join(a["name"] or "" for a in w["authors"])})
    with open(os.path.join(W, "candidates.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print("universe:", len(uni), " candidates:", len(rows), " already on site:", sum(1 for r in rows if r["on_site"]))
    print("caught by net:", dict(nets_count))
    print("by combination:", Counter(r["nets"] for r in rows).most_common())


if __name__ == "__main__":
    main()
