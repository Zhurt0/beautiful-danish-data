"""Step 6: merge the reviewed entries in new_entries/ into the site data.

- data/papers.json: the `paper` entry (appended; the site sorts papers itself)
- data/papers_zh.json: the `zh` companion
- data/stages.json: the `stages` placement
- data/network.json: authors from OpenAlex authorships of the paper (journal record, else a working-paper record with
  the same title). An author already in the network (same OpenAlex id, or same name) gets the paper added; a new author
  gets a node coloured like the existing ones (Danish university, other Danish institution, institution abroad).
  Research networks (NBER, CEPR, IZA, CESifo) are left out of affiliations, as for the existing nodes.
Run once; it refuses to add a paper id that is already in papers.json.
"""
import glob, json, os, re, sys, unicodedata, urllib.parse
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
from fetch_universe import get

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
NEW = os.path.join(os.path.dirname(__file__), "new_entries")
NETWORKS = re.compile(r"National Bureau of Economic Research|Centre for Economic Policy Research|CEPR|IZA|Institute of Labor Economics|"
                      r"CESifo|Ifo Institute|Institute for the Study of Labor|Center for Economic Studies", re.I)
DK_UNI = re.compile(r"University|Universitet|Business School|Copenhagen Business School|Aarhus|Technical University of Denmark|IT University", re.I)


AFF = json.load(open(os.path.join(os.path.dirname(__file__), "work", "affiliations.json")))
NEW_NODES, NEW_AFF = set(), {}
DK_UNIS = {"University of Copenhagen", "Aarhus University", "Aarhus School of Business", "Copenhagen Business School",
           "University of Southern Denmark", "Aalborg University", "Roskilde University", "Technical University of Denmark",
           "IT University of Copenhagen"}
DK_OTHER = {"Danmarks Nationalbank", "Rockwool Foundation", "VIVE - The Danish Center for Social Science Research",
            "Danish Institute of Governmental Research", "Statistics Denmark", "The Danish National Centre for Social Research"}


def group_of(inst):
    return "Danish universities" if inst in DK_UNIS else "Other Danish institutions" if inst in DK_OTHER else "Institutions abroad"


def key(name):
    """Full first name plus surname, accents and hyphen variants folded: 'Søren Leth‐Petersen' -> 'soren lethpetersen'.
    (First initial plus surname is too loose: it merged Simon Calmar Andersen with Steffen Andersen.)"""
    n = unicodedata.normalize("NFKD", name.replace("ø", "o").replace("Ø", "O").replace("æ", "ae").replace("å", "aa"))
    n = "".join(c for c in n if not unicodedata.combining(c)).lower()
    n = re.sub(r"[\u2010-\u2015-]", "", n)
    parts = [p for p in re.split(r"[\s.]+", n) if p]
    return parts[0] + " " + parts[-1] if len(parts) >= 2 else n


def cite(p):
    a = [x.strip() for x in re.split(r",\s*|\s+and\s+", p["authors"]) if x.strip()]
    last = lambda s: s.split()[-1]
    return (f"{last(a[0])} ({p['year']})" if len(a) == 1 else f"{last(a[0])} and {last(a[1])} ({p['year']})" if len(a) == 2
            else f"{last(a[0])} et al. ({p['year']})")


def authorships(p):
    """OpenAlex authorships for the paper: the journal record by DOI, else the record with the same title that has
    the most authorships with institutions."""
    norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
    recs = []
    doi = p.get("doi", "")
    if doi:
        try:
            r = get("https://api.openalex.org/works/doi:" + doi + "?select=id,display_name,authorships")
        except RuntimeError:  # DOI not in OpenAlex yet (accepted papers): fall back to the title search below
            r = None
        if r:
            recs.append(r)
    q = urllib.parse.quote(re.sub(r"[^\w\s]", " ", p["title"])[:200])
    for r in (get(f"https://api.openalex.org/works?search={q}&per_page=10&select=id,display_name,authorships") or {"results": []})["results"]:
        if norm(r["display_name"])[:60] == norm(p["title"])[:60]:
            recs.append(r)
    recs.sort(key=lambda r: -sum(1 for a in r["authorships"] if a.get("institutions")))
    return recs[0]["authorships"] if recs else []


def main():
    papers = json.load(open(f"{ROOT}/data/papers.json"))
    zh = json.load(open(f"{ROOT}/data/papers_zh.json"))
    stages = json.load(open(f"{ROOT}/data/stages.json"))
    net = json.load(open(f"{ROOT}/data/network.json"))
    have = {p["id"] for p in papers}
    by_id = {n["id"]: n for n in net["nodes"]}
    by_key = {}
    for n in net["nodes"]:
        by_key.setdefault(key(n["name"]), n)
    # institution -> group, from existing nodes whose affiliations are all in one group
    inst_group = {}
    for n in net["nodes"]:
        for i in n["institutions"]:
            inst_group.setdefault(i, n["group"]) if i in n["primary"] else None
    dois = {}
    for f in glob.glob(f"{NEW}/tasks_*.json"):
        for t in json.load(open(f)):
            dois[t["title"]] = t["doi"]
    added = []
    for f in sorted(glob.glob(f"{NEW}/*.json")):
        if os.path.basename(f).startswith(("tasks_", "id_map")):
            continue
        d = json.load(open(f))
        if d.get("exclude"):
            print("skip (exclude):", os.path.basename(f), "-", d["reason"])
            continue
        p = d["paper"]
        assert p["id"] not in have, p["id"]
        papers.append(p)
        have.add(p["id"])
        zh[p["id"]] = d["zh"]
        stages[p["id"]] = d["stages"]
        net["papers"][p["id"]] = {"cite": cite(p), "title": p["title"], "journal": p["journal"]}
        # authors
        names = [x.strip() for x in re.split(r",\s*|\s+and\s+", p["authors"]) if x.strip()]
        aus = authorships(dict(p, doi=next((v for k, v in dois.items() if re.sub(r'\W', '', k.lower()) == re.sub(r'\W', '', p["title"].lower())), "")))
        oa = {key(a["author"]["display_name"]): a for a in aus}
        ids = []
        for name in names:
            a = oa.get(key(name))
            aid = (a or {}).get("author", {}).get("id") or ""
            if p["id"] in AFF:   # affiliations as printed on the paper (work/affiliations.json), preferred over OpenAlex
                insts = AFF[p["id"]]["authors"].get(name, [])
            else:
                insts = [i["display_name"] for i in (a or {}).get("institutions", []) if not NETWORKS.search(i["display_name"])]
            node = by_id.get(aid)
            if node is not None and key(node["name"]) != key(name):
                print(f"  {p['id']}: OpenAlex id of {name} belongs to node '{node['name']}' - not merged")
                node, aid = None, ""
            node = node or by_key.get(key(name))
            if node is None:
                node = {"id": aid or f"name:{name}", "name": name, "papers": [], "primary": [], "group": "",
                        "institutions": [], "openalex": aid}
                NEW_NODES.add(node["id"])
                net["nodes"].append(node)
                by_id[node["id"]] = node
                by_key[key(name)] = node
            node["papers"].append(p["id"])
            for i in insts:
                if i not in node["institutions"]:
                    node["institutions"].append(i)
            if node["id"] in NEW_NODES:
                NEW_AFF.setdefault(node["id"], []).extend(insts)
            ids.append(node["id"])
            if a is None:
                print(f"  {p['id']}: no OpenAlex authorship matched for {name}")
        # co-author links
        links = {(l["source"], l["target"]): l for l in net["links"]}
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                s, t = ids[i], ids[j]
                l = links.get((s, t)) or links.get((t, s))
                if l is None:
                    l = {"source": s, "target": t, "weight": 0, "papers": []}
                    net["links"].append(l)
                    links[(s, t)] = l
                l["weight"] += 1
                l["papers"].append(p["id"])
        added.append(p["id"])
    # new authors: main affiliation = most frequent on their new papers; colour group from that institution
    for n in net["nodes"]:
        if n["id"] in NEW_NODES:
            c = Counter(NEW_AFF.get(n["id"], []))
            top = max(c.values()) if c else 0
            n["primary"] = [i for i in dict.fromkeys(NEW_AFF.get(n["id"], [])) if c[i] == top] if c else []
            n["group"] = group_of(n["primary"][0]) if n["primary"] else "Institutions abroad"
    # same formatting as the files already have (no trailing newline)
    open(f"{ROOT}/data/papers.json", "w").write(json.dumps(papers, ensure_ascii=False, indent=2))
    open(f"{ROOT}/data/papers_zh.json", "w").write(json.dumps(zh, ensure_ascii=False, indent=1))
    open(f"{ROOT}/data/stages.json", "w").write(json.dumps(stages, ensure_ascii=False, indent=1))
    open(f"{ROOT}/data/network.json", "w").write(json.dumps(net, ensure_ascii=False))
    print("added:", len(added), added)


if __name__ == "__main__":
    main()
