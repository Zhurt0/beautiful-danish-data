"""Step 1b: second source for the article list. Every Crossref DOI in the same journals (2006+) that is not in the
OpenAlex list is looked up in OpenAlex by DOI and added; DOIs OpenAlex does not know at all are kept with the Crossref
title, authors, affiliations and abstract. Appends to work/universe.jsonl and writes work/crossref_only.csv."""
import csv, json, os, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from fetch_universe import get, trim, JOURNALS, START, FIELDS, OUT

uni_path = os.path.join(OUT, "universe.jsonl")
have = {json.loads(l)["doi"] for l in open(uni_path)}
have_ids = {json.loads(l)["openalex"] for l in open(uni_path)}
added, cr_only = [], []
for journal, issn in JOURNALS:
    cursor, missing = "*", []
    while True:
        d = get(f"https://api.crossref.org/journals/{issn}/works?filter=from-pub-date:{START}&rows=1000&cursor={urllib.parse.quote(cursor)}"
                "&select=DOI,title,type,author,published,abstract,container-title")["message"]
        for it in d["items"]:
            if it["DOI"].lower() not in have:
                missing.append(it)
        if not d["items"]:
            break
        cursor = d["next-cursor"]
    found = 0
    for i in range(0, len(missing), 50):
        chunk = missing[i:i + 50]
        q = "|".join("https://doi.org/" + it["DOI"].lower() for it in chunk)
        res = get(f"https://api.openalex.org/works?filter=doi:{urllib.parse.quote(q, safe=':/|')}&select={FIELDS}&per_page=50")["results"]
        got = {}
        for w in res:
            got[(w.get("doi") or "").replace("https://doi.org/", "").lower()] = w
        for it in chunk:
            w = got.get(it["DOI"].lower())
            if w is not None and w["id"].split("/")[-1] not in have_ids:
                t = trim(w, journal, "")
                t["via"] = "crossref"
                added.append(t)
                have_ids.add(t["openalex"])
                found += 1
            elif w is None:
                y = (it.get("published") or {}).get("date-parts", [[None]])[0][0]
                abstract = re.sub(r"<[^>]+>", " ", it.get("abstract") or "")
                cr_only.append({"openalex": "doi:" + it["DOI"].lower(), "doi": it["DOI"].lower(), "journal": journal, "source_id": "",
                                "year": y, "date": None, "type": it.get("type"), "title": " ".join(it.get("title") or []),
                                "abstract": abstract,
                                "authors": [{"name": f'{a.get("given", "")} {a.get("family", "")}'.strip(), "id": "", "inst": [x.get("name", "") for x in a.get("affiliation", [])], "countries": []} for a in it.get("author", [])],
                                "raw_affil": [x.get("name", "") for a in it.get("author", []) for x in a.get("affiliation", [])],
                                "biblio": None, "pdf_urls": [], "landing_urls": ["https://doi.org/" + it["DOI"]], "refs": [], "via": "crossref-only"})
    print(f"{journal:52s} crossref DOIs not in list: {len(missing):5d}  found in OpenAlex: {found:5d}", flush=True)
with open(uni_path, "a") as f:
    for t in added + cr_only:
        f.write(json.dumps(t, ensure_ascii=False) + "\n")
with open(os.path.join(OUT, "crossref_only.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["doi", "journal", "year", "type", "title"])
    for t in cr_only:
        w.writerow([t["doi"], t["journal"], t["year"], t["type"], t["title"]])
print("added from OpenAlex by DOI:", len(added), " Crossref only:", len(cr_only))
