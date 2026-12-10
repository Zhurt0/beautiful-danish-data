"""Step 1 of the journal expansion: the full list of articles in every journal on the list, 2006 onwards.

Source: OpenAlex (one record per work, with abstract and author affiliations). Crossref counts are
fetched next to it as a check that OpenAlex is not missing issues. Output (not committed, large):
  work/universe.jsonl   one OpenAlex work per line, trimmed to the fields used in screening
  work/counts.csv       per journal and year: OpenAlex works vs Crossref works
Run with python3 from the repo root. Standard library only.
"""
import json, os, sys, time, urllib.parse, urllib.request

START = "2006-01-01"
OUT = os.path.join(os.path.dirname(__file__), "work")
UA = {"User-Agent": "beautiful-danish-data screening script (https://zhurt0.github.io/beautiful-danish-data/)"}

# name used on the site, print ISSN (OpenAlex/Crossref lookup)
JOURNALS = [
    ("American Economic Review", "0002-8282"),
    ("Annals of Statistics", "0090-5364"),
    ("Econometrica", "0012-9682"),
    ("Journal of Political Economy", "0022-3808"),
    ("Quarterly Journal of Economics", "0033-5533"),
    ("Review of Economic Studies", "0034-6527"),
    ("AEJ: Applied Economics", "1945-7782"),
    ("AEJ: Macroeconomics", "1945-7707"),
    ("Biometrika", "0006-3444"),
    ("Econometric Theory", "0266-4666"),
    ("Economic Journal", "0013-0133"),
    ("International Economic Review", "0020-6598"),
    ("Journal of Business and Economic Statistics", "0735-0015"),
    ("Journal of Econometrics", "0304-4076"),
    ("Journal of Economic Literature", "0022-0515"),
    ("Journal of Economic Perspectives", "0895-3309"),
    ("Journal of Economic Theory", "0022-0531"),
    ("Journal of International Economics", "0022-1996"),
    ("Journal of Labor Economics", "0734-306X"),
    ("Journal of Monetary Economics", "0304-3932"),
    ("Journal of the American Statistical Association", "0162-1459"),
    ("Journal of the European Economic Association", "1542-4766"),
    ("Journal of the Royal Statistical Society: Series B", "1369-7412"),
    ("Quantitative Economics", "1759-7323"),
    ("RAND Journal of Economics", "0741-6261"),
    ("Review of Economics and Statistics", "0034-6535"),
    ("Theoretical Economics", "1933-6837"),
    ("AEJ: Economic Policy", "1945-7731"),
    ("AEJ: Microeconomics", "1945-7669"),
    ("AER: Insights", "2640-205X"),
    ("Journal of Public Economics", "0047-2727"),
]

FIELDS = "id,doi,title,display_name,publication_year,publication_date,type,authorships,abstract_inverted_index,primary_location,locations,biblio,referenced_works,ids"


def get(url):
    for i in range(6):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90))
        except Exception as ex:
            print("  retry", i, ex, file=sys.stderr)
            time.sleep(3 * (i + 1))
    raise RuntimeError(url)


def abstract(inv):
    if not inv:
        return ""
    pos = {}
    for w, idx in inv.items():
        for i in idx:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))


def trim(w, journal, sid):
    return {
        "openalex": w["id"].split("/")[-1], "doi": (w.get("doi") or "").replace("https://doi.org/", "").lower(),
        "journal": journal, "source_id": sid, "year": w.get("publication_year"), "date": w.get("publication_date"),
        "type": w.get("type"), "title": w.get("display_name") or w.get("title") or "",
        "abstract": abstract(w.get("abstract_inverted_index")),
        "authors": [{"name": a["author"].get("display_name"), "id": (a["author"].get("id") or "").split("/")[-1],
                     "inst": [i.get("display_name") for i in a.get("institutions", [])],
                     "countries": sorted(set(a.get("countries") or []))} for a in w.get("authorships", [])],
        "raw_affil": [s for a in w.get("authorships", []) for s in (a.get("raw_affiliation_strings") or [])],
        "biblio": w.get("biblio"),
        "pdf_urls": sorted({l.get("pdf_url") for l in w.get("locations", []) if l.get("pdf_url")}),
        "landing_urls": sorted({l.get("landing_page_url") for l in w.get("locations", []) if l.get("landing_page_url")}),
        "refs": [r.split("/")[-1] for r in w.get("referenced_works", [])],
    }


def fname(journal):
    return os.path.join(OUT, "universe", journal.replace(":", "").replace(" ", "_") + ".jsonl")


def fetch_journal(journal, issn):
    """All works of one journal, one year at a time with page-based paging (cursor paging needs an API key)."""
    path = fname(journal)
    if os.path.exists(path):
        return journal, sum(1 for _ in open(path))
    sid = get("https://api.openalex.org/sources?filter=issn:" + issn)["results"][0]["id"].split("/")[-1]
    seen, lines = set(), []
    for year in range(int(START[:4]), time.gmtime().tm_year + 2):
        page = 1
        while True:
            d = get(f"https://api.openalex.org/works?filter=primary_location.source.id:{sid},publication_year:{year}"
                    f"&select={FIELDS}&per_page=200&page={page}")
            for w in d["results"]:
                if w["id"] not in seen:
                    seen.add(w["id"])
                    lines.append(json.dumps(trim(w, journal, sid), ensure_ascii=False) + "\n")
            if page * 200 >= d["meta"]["count"]:
                break
            page += 1
    open(path + ".part", "w").writelines(lines)
    os.replace(path + ".part", path)
    return journal, len(lines)


def crossref_counts():
    """Per journal and year: OpenAlex works against Crossref works, to spot missing issues."""
    rows = []
    for journal, issn in JOURNALS:
        per_year = {}
        for l in open(fname(journal)):
            y = json.loads(l)["year"]
            per_year[y] = per_year.get(y, 0) + 1
        for y in sorted(k for k in per_year if k):
            cr = get(f"https://api.crossref.org/journals/{issn}/works?filter=from-pub-date:{y},until-pub-date:{y}&rows=0")["message"]["total-results"]
            rows.append((journal, y, per_year[y], cr))
    with open(os.path.join(OUT, "counts.csv"), "w") as f:
        f.write("journal,year,openalex,crossref\n")
        for r in rows:
            f.write(f'"{r[0]}",{r[1]},{r[2]},{r[3]}\n')


def main():
    import concurrent.futures as cf
    os.makedirs(os.path.join(OUT, "universe"), exist_ok=True)
    with cf.ThreadPoolExecutor(4) as ex:
        for journal, n in ex.map(lambda j: fetch_journal(*j), JOURNALS):
            print(f"{journal:52s} {n:6d}", flush=True)
    seen = set()
    with open(os.path.join(OUT, "universe.jsonl"), "w") as out:
        for journal, _ in JOURNALS:
            for l in open(fname(journal)):
                oid = json.loads(l)["openalex"]
                if oid not in seen:
                    seen.add(oid)
                    out.write(l)
    print("universe written:", len(seen), flush=True)
    crossref_counts()
    print("counts written", flush=True)


if __name__ == "__main__":
    main()
