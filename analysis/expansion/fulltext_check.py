"""Step 3: read the full text of each candidate that is not already decided by its abstract.

For each candidate, try the open PDFs OpenAlex lists (journal open access, NBER, IZA, RePEc, university
repositories, arXiv), convert with pdftotext and record every passage that mentions Denmark, Danish data or
a Danish register. A paper with a readable full text and no such passage is excluded as "no Danish data in
full text"; the passages of the others are what the screening decision is based on.
Output: work/text/<openalex>.txt (full text), work/fulltext_check.jsonl (one line per candidate).
"""
import concurrent.futures as cf, csv, json, os, re, subprocess, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from fetch_universe import get

HERE = os.path.dirname(__file__)
W = os.path.join(HERE, "work")
TXT = os.path.join(W, "text")
UA = {"User-Agent": "Mozilla/5.0 (beautiful-danish-data screening; https://zhurt0.github.io/beautiful-danish-data/)"}
TERMS = re.compile(r"denmark|danish|danes\b|statistics denmark|danmarks statistik|\bdst\b|copenhagen|aarhus|odense|"
                   r"\b(ida|bef|ind|lpr|cpr|fida|idan|akm|uddf|udda|bfl|dream|fire|idap|faik|lmdb|icd)\b|"
                   r"administrative (data|records|registers?)|registry|register data|population register", re.I)
DK = re.compile(r"denmark|danish|danes\b|statistics denmark|danmarks statistik", re.I)


def fetch_pdf(url, path):
    try:
        req = urllib.request.Request(url, headers=UA)
        data = urllib.request.urlopen(req, timeout=60).read(40_000_000)
        if not data.startswith(b"%PDF"):
            return False
        open(path, "wb").write(data)
        return True
    except Exception:
        return False


SKIP_URL = re.compile(r"_app\.pdf|/supp/|appendix|supplement|/attachments|_data\.|online_app|/app/", re.I)
STOP = set("the a an of and in on for to from with by at as is are do does its their under over into via vs".split())


def is_paper(text, title):
    """The PDF is the paper (or a version of it) if most title words appear on its first pages, and it is long enough
    to be a paper rather than a cover page or an online appendix."""
    if not title:
        return len(text.split()) > 3000
    words = [w for w in re.findall(r"[a-z0-9]+", title.lower()) if w not in STOP and len(w) > 2][:10]
    head = " ".join(re.findall(r"[a-z0-9]+", text[:12000].lower()))
    hit = sum(1 for w in words if w in head) / max(len(words), 1)
    return hit >= 0.7 and len(text.split()) > 3000


def text_of(oid, urls, title=""):
    out = os.path.join(TXT, oid + ".txt")
    if os.path.exists(out) and os.path.getsize(out) > 2000:
        t = open(out, errors="ignore").read()
        if is_paper(t, title):
            return t, "cached"
        os.remove(out)
    tmp = os.path.join(TXT, oid + ".pdf")
    for u in sorted(urls, key=lambda u: bool(SKIP_URL.search(u))):
        if SKIP_URL.search(u):
            continue
        if fetch_pdf(u, tmp):
            try:
                subprocess.run(["pdftotext", "-q", "-enc", "UTF-8", tmp, out], timeout=120)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
            if os.path.exists(out) and os.path.getsize(out) > 2000:
                t = open(out, errors="ignore").read()
                if is_paper(t, title):
                    return t, u
                os.remove(out)
    return None, None


REFS = re.compile(r"\n\s*(references|bibliography|works cited|literature cited)\s*\n", re.I)


def body_of(text):
    """Text before the last References heading (appendix after the references is dropped too; it rarely names the data
    for the first time). Falls back to the whole text when no heading is found."""
    heads = [m.start() for m in REFS.finditer(text)]
    return text[:heads[-1]] if heads and heads[-1] > len(text) * 0.4 else text


def other_versions(w):
    """PDF links of other OpenAlex records with the same title (working-paper versions: NBER, IZA, SSRN, RePEc...)."""
    q = urllib.parse.quote(re.sub(r"[^\w\s]", " ", w["title"])[:200])
    try:
        hits = get(f"https://api.openalex.org/works?search={q}&per_page=10&select=id,display_name,locations")["results"]
    except RuntimeError:
        return []
    norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
    urls = []
    for h in hits:
        if norm(h.get("display_name"))[:60] == norm(w["title"])[:60]:
            urls += [l["pdf_url"] for l in h.get("locations", []) if l.get("pdf_url")]
    return [u for u in dict.fromkeys(urls) if u not in w["pdf_urls"]]


def passages(text, width=220, limit=40):
    flat = re.sub(r"\s+", " ", text)
    seen, out = set(), []
    for m in DK.finditer(flat):
        s = max(0, m.start() - width)
        key = s // width
        if key in seen:
            continue
        seen.add(key)
        out.append(flat[s:m.end() + width])
        if len(out) >= limit:
            break
    return out


def check(w):
    try:
        return _check(w)
    except Exception as ex:  # a broken or huge PDF must not stop the run
        return {"openalex": w["openalex"], "status": "no_text", "error": str(ex)[:200]}


def _check(w):
    text, src = text_of(w["openalex"], w["pdf_urls"] + w.get("extra_urls", []), w["title"])
    if text is None:
        text, src = text_of(w["openalex"], other_versions(w), w["title"])
    if text is None:
        return {"openalex": w["openalex"], "status": "no_text"}
    body = body_of(text)
    n_dk, n_body = len(DK.findall(text)), len(DK.findall(body))
    if n_dk == 0:
        os.remove(os.path.join(TXT, w["openalex"] + ".txt"))  # nothing Danish: keep only the verdict
    return {"openalex": w["openalex"], "status": "read", "source": src, "words": len(text.split()), "n_dk": n_dk,
            "n_dk_body": n_body, "passages": passages(body)}


def main():
    os.makedirs(TXT, exist_ok=True)
    ids = {r["openalex"] for r in csv.DictReader(open(os.path.join(W, sys.argv[1] if len(sys.argv) > 1 else "to_read.csv")))}
    uni = {}
    for line in open(os.path.join(W, "universe.jsonl")):
        w = json.loads(line)
        if w["openalex"] in ids:
            uni[w["openalex"]] = w
    done = set()
    outp = os.path.join(W, "fulltext_check.jsonl")
    if os.path.exists(outp):
        done = {json.loads(l)["openalex"] for l in open(outp)}
    todo = [w for k, w in uni.items() if k not in done]
    print("to read:", len(todo), flush=True)
    with open(outp, "a") as f, cf.ThreadPoolExecutor(8) as ex:
        for i, r in enumerate(ex.map(check, todo)):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            if i % 100 == 0:
                print(i, flush=True)


if __name__ == "__main__":
    main()
