"""For candidates without a readable PDF: does OpenAlex hold the full text (has_fulltext)? Writes work/has_fulltext.json."""
import json, os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from fetch_universe import get
W = os.path.join(os.path.dirname(__file__), "work")
r = {}
for l in open(os.path.join(W, "fulltext_check_v2.jsonl")):
    x = json.loads(l); r[x["openalex"]] = x
ids = [k for k, x in r.items() if x["status"] == "no_text" and k.startswith("W")]
out = {}
for i in range(0, len(ids), 50):
    q = "|".join(ids[i:i + 50])
    for w in get(f"https://api.openalex.org/works?filter=openalex:{q}&select=id,has_fulltext,fulltext_origin&per_page=50")["results"]:
        out[w["id"].split("/")[-1]] = [w.get("has_fulltext"), w.get("fulltext_origin")]
json.dump(out, open(os.path.join(W, "has_fulltext.json"), "w"))
from collections import Counter
print(len(ids), Counter(tuple(v) for v in out.values()))
