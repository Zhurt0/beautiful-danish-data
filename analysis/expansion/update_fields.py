"""Copy edited fields from new_entries/<id>.json back into the merged site data (after the merge has run):
paper summary, variables and data in data/papers.json; zh summary and variables in data/papers_zh.json."""
import glob, json, os
ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
NEW = os.path.join(os.path.dirname(__file__), "new_entries")
papers = json.load(open(f"{ROOT}/data/papers.json"))
zh = json.load(open(f"{ROOT}/data/papers_zh.json"))
by = {p["id"]: p for p in papers}
n = 0
for f in glob.glob(f"{NEW}/*.json"):
    if os.path.basename(f).startswith(("tasks_", "id_map")):
        continue
    d = json.load(open(f))
    if d.get("exclude"):
        continue
    p = d["paper"]
    assert p["id"] in by, p["id"]
    assert len(d["zh"]["variables"]) == len(p["variables"]), p["id"]
    for k in ("summary", "variables", "data"):
        by[p["id"]][k] = p[k]
    for k in ("summary", "variables"):
        zh[p["id"]][k] = d["zh"][k]
    n += 1
open(f"{ROOT}/data/papers.json", "w").write(json.dumps(papers, ensure_ascii=False, indent=2))
open(f"{ROOT}/data/papers_zh.json", "w").write(json.dumps(zh, ensure_ascii=False, indent=1))
print("updated", n)
