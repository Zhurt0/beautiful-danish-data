"""Net A2: works in the listed journals (2006+) where OpenAlex finds Denmark/Danish/Copenhagen/Aarhus
in the title, abstract or full text (full text is indexed for part of the articles only)."""
import json, os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from fetch_universe import get, JOURNALS, START

OUT = os.path.join(os.path.dirname(__file__), "work", "fulltext_hits.json")
TERMS = ["Denmark", "Danish", "Copenhagen", "Aarhus", "Odense", "Danes"]
hits = {}
for journal, issn in JOURNALS:
    sid = get("https://api.openalex.org/sources?filter=issn:" + issn)["results"][0]["id"].split("/")[-1]
    for term in TERMS:
        page = 1
        while True:
            d = get(f"https://api.openalex.org/works?filter=primary_location.source.id:{sid},from_publication_date:{START},"
                    f"fulltext.search:{urllib.parse.quote(term)}&select=id&per_page=200&page={page}")
            for w in d["results"]:
                hits.setdefault(w["id"].split("/")[-1], []).append(term)
            if page * 200 >= d["meta"]["count"]:
                break
            page += 1
    print(journal, len(hits), flush=True)
json.dump(hits, open(OUT, "w"))
