"""Match the papers already on the site to OpenAlex records (by DOI from pdf_manifest.csv, else by title)."""
import csv, json, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from fetch_universe import get

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
OUT = os.path.join(os.path.dirname(__file__), "work", "existing.json")
norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())

papers = json.load(open(os.path.join(ROOT, "data", "papers.json")))
manifest = {r["id"]: r for r in csv.DictReader(open(os.path.join(ROOT, "analysis", "pdf_manifest.csv")))}
res = {}
for p in papers:
    doi = (manifest.get(p["id"], {}).get("doi") or "")
    w = None
    if doi.startswith("https://doi.org/"):
        try:
            w = get("https://api.openalex.org/works/doi:" + doi.replace("https://doi.org/", ""))
        except RuntimeError:
            w = None
    if w is None or norm(w.get("display_name"))[:40] != norm(p["title"])[:40]:
        q = urllib.parse.quote(re.sub(r"[^\w\s]", " ", p["title"]))
        hits = get(f"https://api.openalex.org/works?search={q}&per_page=10")["results"]
        cand = [h for h in hits if norm(h.get("display_name")) == norm(p["title"])] or \
               [h for h in hits if norm(h.get("display_name"))[:50] == norm(p["title"])[:50]]
        # prefer the journal version over a preprint
        cand.sort(key=lambda h: (h.get("type") != "article", not (h.get("doi") or "").startswith("https://doi.org/10.1")))
        w = cand[0] if cand else None
    res[p["id"]] = None if w is None else {"openalex": w["id"].split("/")[-1], "doi": (w.get("doi") or "").replace("https://doi.org/", "").lower(),
                                            "title": w.get("display_name"), "source": ((w.get("primary_location") or {}).get("source") or {}).get("display_name")}
    print(p["id"], "->", res[p["id"]] and (res[p["id"]]["openalex"], res[p["id"]]["source"]), flush=True)
json.dump(res, open(OUT, "w"), indent=1, ensure_ascii=False)
print("unmatched:", [k for k, v in res.items() if v is None])
