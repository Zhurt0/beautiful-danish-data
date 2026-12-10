"""Step 3d: candidates with no downloadable PDF but whose full text OpenAlex indexes (has_fulltext). Run phrase searches
for Danish data signals inside OpenAlex's full-text index. Writes work/phrase_check.json: id -> phrases found."""
import json, os, sys, urllib.parse
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
from fetch_universe import get
W = os.path.join(os.path.dirname(__file__), "work")
PHRASES = ['"Statistics Denmark"', '"Danmarks Statistik"', '"Danish register"', '"Danish registers"', '"Danish registry"',
           '"Danish administrative"', '"Danish data"', '"Danish population"', '"Danish tax"', '"Danish workers"',
           '"Danish firms"', '"Danish labor market"', '"Danish labour market"', '"data from Denmark"', '"evidence from Denmark"',
           '"Integrated Database for Labour Market Research"', '"Danish National Patient"', '"Danish Civil Registration"',
           '"register data"', '"administrative registers"', '"Danish matched"', '"Danish micro"', '"in Denmark"', '"Danish children"',
           '"Danish men"', '"Danish women"', '"Danish households"', '"Danish municipalities"', '"Danish reform"', '"Danish policy"']
hf = json.load(open(os.path.join(W, "has_fulltext.json")))
ids = [k for k, v in hf.items() if v[0]]
found = {k: [] for k in ids}
for p in PHRASES:
    for i in range(0, len(ids), 50):
        d = get("https://api.openalex.org/works?filter=openalex:" + "|".join(ids[i:i + 50]) + ",fulltext.search:" + urllib.parse.quote(p)
                + "&select=id&per_page=50")
        for w in d["results"]:
            found[w["id"].split("/")[-1]].append(p.strip('"'))
json.dump(found, open(os.path.join(W, "phrase_check.json"), "w"), indent=0)
print("checked:", len(ids), " with any phrase:", sum(1 for v in found.values() if v))
print(Counter(x for v in found.values() for x in v).most_common())
