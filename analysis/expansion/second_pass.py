"""Step 3b: candidates with no open PDF in OpenAlex. Ask Semantic Scholar (batch lookup by DOI, then by title) for an
open-access PDF and run the same full-text check. Rewrites the no_text lines of work/fulltext_check.jsonl."""
import concurrent.futures as cf, json, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import fulltext_check as fc

W = fc.W
UA = {"User-Agent": "beautiful-danish-data screening script", "Content-Type": "application/json"}


def s2_batch(dois):
    body = json.dumps({"ids": ["DOI:" + d for d in dois]}).encode()
    for i in range(6):
        try:
            req = urllib.request.Request("https://api.semanticscholar.org/graph/v1/paper/batch?fields=openAccessPdf,externalIds,title",
                                         data=body, headers=UA)
            return json.load(urllib.request.urlopen(req, timeout=120))
        except Exception as ex:
            print("  s2 retry", i, ex, file=sys.stderr)
            time.sleep(5 * (i + 1))
    return [None] * len(dois)


def s2_title(title):
    q = urllib.parse.quote(title[:250])
    for i in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(
                f"https://api.semanticscholar.org/graph/v1/paper/search/match?query={q}&fields=openAccessPdf,title", headers=UA), timeout=60))
            d = (r.get("data") or [None])[0]
            return ((d or {}).get("openAccessPdf") or {}).get("url")
        except urllib.error.HTTPError as ex:
            if ex.code == 404:
                return None
            time.sleep(4 * (i + 1))
        except Exception:
            time.sleep(4 * (i + 1))
    return None


def main():
    lines = [json.loads(l) for l in open(os.path.join(W, "fulltext_check.jsonl"))]
    todo = {x["openalex"] for x in lines if x["status"] == "no_text"}
    uni = {}
    for l in open(os.path.join(W, "universe.jsonl")):
        w = json.loads(l)
        if w["openalex"] in todo:
            uni[w["openalex"]] = w
    cache_path = os.path.join(W, "s2_cache.json")
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    urls = {k: [v] for k, v in cache.items() if v}
    with_doi = [w for w in uni.values() if w["doi"] and w["openalex"] not in cache]
    for i in range(0, len(with_doi), 400):
        chunk = with_doi[i:i + 400]
        for w, r in zip(chunk, s2_batch([w["doi"] for w in chunk])):
            u = ((r or {}).get("openAccessPdf") or {}).get("url")
            cache[w["openalex"]] = u if u else cache.get(w["openalex"])
            if u:
                urls[w["openalex"]] = [u]
        json.dump(cache, open(cache_path, "w"))
        time.sleep(2)
    print("DOI lookups done:", len(urls), flush=True)
    for n, w in enumerate(uni.values()):
        if w["openalex"] not in urls and ("t:" + w["openalex"]) not in cache:
            u = s2_title(w["title"])
            cache["t:" + w["openalex"]] = u or ""
            if u:
                urls[w["openalex"]] = [u]
                cache[w["openalex"]] = u
            time.sleep(1.1)
            if n % 100 == 0:
                json.dump(cache, open(cache_path, "w"))
                print("title lookups:", n, flush=True)
    json.dump(cache, open(cache_path, "w"))
    print("no_text:", len(uni), " open PDF found by Semantic Scholar:", len(urls), flush=True)

    def run(oid):
        w = dict(uni[oid], pdf_urls=urls[oid])
        return fc.check(w)
    res = {}
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(run, list(urls)):
            res[r["openalex"]] = r
    out = [res.get(x["openalex"], x) if x["status"] == "no_text" else x for x in lines]
    with open(os.path.join(W, "fulltext_check.jsonl"), "w") as f:
        for x in out:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print("now read:", sum(1 for r in res.values() if r["status"] == "read"), " still no text:", sum(1 for x in out if x["status"] == "no_text"))


if __name__ == "__main__":
    main()
