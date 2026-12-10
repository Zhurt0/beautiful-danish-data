"""Step 1c: accepted and forthcoming papers that no database lists yet.

Sources: AEA forthcoming pages (AER, AER: Insights, the four AEJs, JEL, JEP), Econometric Society forthcoming pages
(Econometrica, Quantitative Economics, Theoretical Economics, with open PDFs) and the REStud accepted-papers list.
The other journals publish accepted papers online with a DOI, so Crossref already has them.
Every item not already in the article list (by title) is added to work/universe.jsonl with id "fc:<journal>:<n>"
and to work/forthcoming.csv. All of them go to the full-text check.
"""
import csv, hashlib, html, json, os, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from fetch_universe import OUT

UA = {"User-Agent": "Mozilla/5.0 (beautiful-danish-data screening; https://zhurt0.github.io/beautiful-danish-data/)"}
AEA = {"aer": "American Economic Review", "aeri": "AER: Insights", "app": "AEJ: Applied Economics", "pol": "AEJ: Economic Policy",
       "mac": "AEJ: Macroeconomics", "mic": "AEJ: Microeconomics", "jel": "Journal of Economic Literature", "jep": "Journal of Economic Perspectives"}
ES = {"econometrica": "Econometrica", "quantitative-economics": "Quantitative Economics", "theoretical-economics": "Theoretical Economics"}
norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
clean = lambda s: html.unescape(re.sub(r"<[^>]+>", " ", s)).strip()


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "ignore")


def aea(code):
    s = fetch(f"https://www.aeaweb.org/journals/{code}/forthcoming")
    out = []
    for m in re.finditer(r"<li class='article' id=\"([^\"]+)\">(.*?)</li>\s*(?=<li class='article'|</ul>)", s, re.S):
        doi, block = m.group(1), m.group(2)
        title = clean(re.search(r"<h4 class='title'>(.*?)</h4>", block, re.S).group(1))
        authors = [clean(a) for a in re.findall(r"<li class='author'>(.*?)</li>", block, re.S)]
        out.append({"title": title, "authors": authors, "doi": doi.lower(), "url": f"https://www.aeaweb.org/articles?id={doi}", "pdf": []})
    # abstracts are on the article pages
    for it in out:
        try:
            p = fetch(it["url"])
            a = re.search(r"<section class=['\"]article-information abstract['\"]>(.*?)</section>", p, re.S)
            it["abstract"] = clean(a.group(1)).replace("Abstract", "", 1).strip() if a else ""
            if not it["authors"]:
                it["authors"] = [clean(x) for x in re.findall(r"<li class=['\"]author['\"][^>]*>(.*?)</li>", p, re.S)]
        except Exception:
            it["abstract"] = ""
    return out


def es(code):
    s = fetch(f"https://www.econometricsociety.org/publications/{code}/forthcoming-papers")
    out = []
    for m in re.finditer(r'<h3 class="article_title">(.*?)</h3><p>(.*?)</p><div class="article_actions">(.*?)</div>', s, re.S):
        pdfs = ["https://www.econometricsociety.org" + u for u in re.findall(r'href="(/publications/[^"]+/file/[^"]+\.pdf)"', m.group(3))]
        out.append({"title": clean(m.group(1)), "authors": [clean(m.group(2))], "doi": "", "url": f"https://www.econometricsociety.org/publications/{code}/forthcoming-papers",
                    "pdf": pdfs, "abstract": "", "replication": (re.findall(r'href="(https://doi\.org/10\.5281/zenodo\.[^"]+)"', m.group(3)) or [""])[0]})
    return out


def restud():
    out, page = [], 1
    while True:
        url = "https://www.restud.com/accepted-papers/" + (f"page/{page}/" if page > 1 else "")
        try:
            s = fetch(url)
        except Exception:
            break
        items = re.findall(r'<a href="(/[^"]+/)">.*?<h3>(.*?)</h3>.*?<p class="author-short">(.*?)</p><p>(.*?)</p>', s, re.S)
        if not items:
            break
        for href, t, a, ab in items:
            out.append({"title": clean(t), "authors": [clean(a)], "doi": "", "url": "https://www.restud.com" + href, "pdf": [], "abstract": clean(ab)})
        page += 1
    return out


def main():
    have = {norm(json.loads(l)["title"])[:80] for l in open(os.path.join(OUT, "universe.jsonl"))}
    rows = []
    for code, j in AEA.items():
        rows += [dict(it, journal=j) for it in aea(code)]
    for code, j in ES.items():
        rows += [dict(it, journal=j) for it in es(code)]
    rows += [dict(it, journal="Review of Economic Studies") for it in restud()]
    new = [r for r in rows if norm(r["title"])[:80] not in have]
    print("forthcoming items:", len(rows), " not yet in the article list:", len(new))
    with open(os.path.join(OUT, "universe.jsonl"), "a") as f:
        for r in new:
            oid = "fc:" + hashlib.md5((r["journal"] + r["title"]).encode()).hexdigest()[:10]
            names = [n.strip() for a in r["authors"] for n in re.split(r",\s*(?:and\s+)?|\s+and\s+", a) if n.strip()]
            r["openalex"] = oid
            f.write(json.dumps({"openalex": oid, "doi": r["doi"], "journal": r["journal"], "source_id": "", "year": 2027, "date": None,
                                "type": "forthcoming", "title": r["title"], "abstract": r["abstract"],
                                "authors": [{"name": n, "id": "", "inst": [], "countries": []} for n in names], "raw_affil": [],
                                "biblio": None, "pdf_urls": r["pdf"], "landing_urls": [r["url"]], "refs": [], "via": "forthcoming",
                                "replication": r.get("replication", "")}, ensure_ascii=False) + "\n")
    with open(os.path.join(OUT, "forthcoming.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "journal", "title", "authors", "url"])
        for r in new:
            w.writerow([r["openalex"], r["journal"], r["title"], "; ".join(r["authors"]), r["url"]])
    from collections import Counter
    print(Counter(r["journal"] for r in new))


if __name__ == "__main__":
    main()
