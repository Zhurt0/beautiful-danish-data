"""Publication analysis for the papers added in December 2026: the same per-paper measures as in
analysis/top5_regression_data.csv, computed for the new papers so they can be appended. The 184 existing rows are
left exactly as they were (their inputs were not kept, so they are not recomputed).

Definitions follow PUB_ROWS in build.py:
- authors based in Denmark: an author's first-listed affiliation on the paper (work/affiliations.json, from the
  byline) is a Danish institution; if the byline gave none, the author's main institution on the Author network page
- us_author / top_inst / ku / aarhus: any author's affiliation on the paper
- sen_max / sen_min: paper year minus the year of the author's first work in OpenAlex (authors without an OpenAlex id
  are left out; papers with no author found get the median)
- log_cites: log(1 + highest OpenAlex citation count among the paper's records with the same title)
- has_pdf / has_ra / n_ra: from the paper's acknowledgment as read (work/acks_coded.json)
Writes work/pub_new_rows.json.
"""
import json, math, os, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from fetch_universe import get
from merge_entries import DK_UNIS, DK_OTHER

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
W = os.path.join(os.path.dirname(__file__), "work")
US = {"Federal Reserve Bank of Chicago", "Grinnell College", "Massachusetts Institute of Technology", "New York University",
      "Northwestern University", "Princeton University", "Stanford University", "University of California, Santa Cruz",
      "University of Chicago", "University of Colorado Boulder", "University of Maryland, College Park", "University of Michigan",
      "University of Pennsylvania", "University of Rochester", "University of Virginia", "Yale University", "Harvard University",
      "Columbia University", "University of California, Berkeley"}
TOP = {"Harvard University", "University of Chicago", "University of California, Berkeley", "Princeton University",
       "Massachusetts Institute of Technology", "Stanford University", "London School of Economics and Political Science",
       "Yale University", "Northwestern University", "Columbia University", "New York University", "University College London"}
DK = DK_UNIS | DK_OTHER
THEMES = ["taxation", "household-finance", "labor", "health", "family", "firms", "children"]
norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())


def sample_n(s):
    """Largest count in the sample-size text: '8.98 million' -> 8,980,000; plain years (1900-2030 without a comma) are not counts."""
    vals = []
    for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s*(million|thousand)?", s):
        raw, unit = m.group(1), m.group(2)
        v = float(raw.replace(",", ""))
        if unit is None and "," not in raw and "." not in raw and 1900 <= v <= 2030:
            continue
        vals.append(v * (1e6 if unit == "million" else 1e3 if unit == "thousand" else 1))
    return max(vals) if vals else None


def period_years(s):
    """First year range in the period text ('1980–2010 (tax data since 1980 ...)' -> (1980, 2010)); a single year -> that year twice."""
    m = re.search(r"((?:19|20)\d\d)\s*[–-]\s*((?:19|20)\d\d)", s)
    if m:
        return [int(m.group(1)), int(m.group(2))]
    m = re.search(r"(?<!\d)((?:19|20)\d\d)(?!\d)", s)
    return [int(m.group(1))] * 2 if m else []


def first_year(aid):
    """Year of the author's first economics publication in OpenAlex: works whose main topic is in Economics,
    Econometrics and Finance (field 20), and the first year from which the author has at least two such works within
    four years, so that a stray old work wrongly attached to the profile does not count."""
    d = get(f"https://api.openalex.org/works?filter=author.id:{aid.split('/')[-1]},primary_topic.field.id:20"
            "&sort=publication_year:asc&per_page=30&select=publication_year")
    ys = sorted(r["publication_year"] for r in (d or {}).get("results", []) if r.get("publication_year"))
    for i, y in enumerate(ys):
        if sum(1 for z in ys[i:] if z <= y + 3) >= 2:
            return y
    return ys[0] if ys else None


def author_id(name):
    """OpenAlex author id for a network node without one, matched like the thanked people (same first and last name,
    works mainly in economics)."""
    from thanked_hindex import lookup
    r = lookup(name)
    return r["id"] if r else None


def cites(p, doi):
    best = None
    q = urllib.parse.quote(re.sub(r"[^\w\s]", " ", p["title"])[:200])
    for r in (get(f"https://api.openalex.org/works?search={q}&per_page=10&select=id,display_name,cited_by_count") or {"results": []})["results"]:
        if norm(r["display_name"])[:60] == norm(p["title"])[:60]:
            best = max(best or 0, r["cited_by_count"])
    if doi:
        try:
            r = get(f"https://api.openalex.org/works/doi:{doi}?select=cited_by_count")
            best = max(best or 0, r["cited_by_count"])
        except RuntimeError:
            pass
    return best


def main():
    papers = {p["id"]: p for p in json.load(open(f"{ROOT}/data/papers.json"))}
    net = json.load(open(f"{ROOT}/data/network.json"))
    af = json.load(open(f"{W}/affiliations.json"))
    acks = json.load(open(f"{W}/acks_coded.json"))
    dois = {}
    for f in os.listdir(os.path.join(os.path.dirname(__file__), "new_entries")):
        if f.startswith("tasks_"):
            for t in json.load(open(os.path.join(os.path.dirname(__file__), "new_entries", f))):
                dois[norm(t["title"])[:60]] = t["doi"]
    sv_ids = {pid for s in json.load(open(f"{ROOT}/data/surveys.json")) for pid in (s.get("papers") or [])}
    # papers whose analysed data include a survey linked to the registers (read from each entry's data list)
    LINKED_SURVEY = {"andersen2021jeea", "clark2009jeea", "caplin2026mac", "fan2026", "gu2024", "andersen2020jeea"}
    nodes = {}
    for n in net["nodes"]:
        for pid in n["papers"]:
            nodes.setdefault(pid, []).append(n)
    rows, start_cache = {}, {}
    for pid in af:
        p = papers[pid]
        names = [x.strip() for x in re.split(r",\s*|\s+and\s+", p["authors"]) if x.strip()]
        firsts, all_aff = [], []
        for nm in names:
            aff = af[pid]["authors"].get(nm, [])
            if not aff:  # byline not found: the author's main institution on the network page
                node = next((n for n in nodes.get(pid, []) if n["name"] == nm), None)
                aff = (node or {}).get("primary", [])
            firsts.append(aff[0] if aff else None)
            all_aff += aff
        known = [f for f in firsts if f]
        n_dk = sum(1 for f in known if f in DK)
        sen = []
        for n in nodes.get(pid, []):
            aid = n.get("openalex") or author_id(n["name"])
            if aid:
                if aid not in start_cache:
                    start_cache[aid] = first_year(aid)
                y0 = start_cache[aid]
                if y0:
                    sen.append(max(0, p["year"] - y0))
        n_obs = sample_n(p.get("sample_size", ""))
        years = period_years(p.get("period", ""))
        a = acks.get(pid, {})
        c = cites(p, dois.get(norm(p["title"])[:60], ""))
        rows[pid] = {
            "id": pid, "top5": int(p["group"] == "top5"), "mixed": int(0 < n_dk < len(known)), "abroad_only": int(n_dk == 0),
            "us_author": int(any(x in US for x in all_aff)), "n_authors": len(names), "year": p["year"] - 2015,
            "firm": int(p["level"] in ("firm", "both")), "has_ra": int(a.get("n_ra", 0) > 0),
            "has_pdf": int(p.get("sample_confidence") == "paper" and a.get("has_ack", False)),
            **{f"th_{t}": int(t in p["themes"]) for t in THEMES},
            "top_inst": int(any(x in TOP for x in all_aff)), "ku": int("University of Copenhagen" in all_aff),
            "aarhus": int(any(x in ("Aarhus University", "Aarhus School of Business") for x in all_aff)),
            "log_n": math.log10(n_obs) if n_obs else None, "span": (years[1] - years[0] + 1) if len(years) == 2 else None,
            "n_data": len(p["data"]), "dk_title": int(bool(re.search(r"denmark|danish", p["title"], re.I))),
            "survey": int(pid in sv_ids or pid in LINKED_SURVEY), "repl_pkg": int(bool(p.get("replication_package"))),
            "n_ra": a.get("n_ra", 0), "sen_max": max(sen) if sen else None, "sen_min": min(sen) if sen else None, "cites": c,
            "team": "DK only" if n_dk == len(known) and known else ("Abroad only" if n_dk == 0 else "Mixed"),
        }
        print(pid, rows[pid]["team"], "sen", rows[pid]["sen_max"], rows[pid]["sen_min"], "cites", c, "log_n", rows[pid]["log_n"], "span", rows[pid]["span"], flush=True)
    json.dump(rows, open(f"{W}/pub_new_rows.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
