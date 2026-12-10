"""Step 3c: redo the full-text check for every candidate with the title check (the PDF must be the paper itself, not an
online appendix or another paper), adding the open PDFs Semantic Scholar knows of. Kept texts are re-verified locally;
texts that were deleted (no Danish mention) are downloaded again. Output: work/fulltext_check_v2.jsonl."""
import concurrent.futures as cf, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import fulltext_check as fc

W = fc.W


def main():
    s2 = json.load(open(os.path.join(W, "s2_cache.json")))
    old = {}
    for l in open(os.path.join(W, "fulltext_check.before_s2.jsonl")):
        x = json.loads(l)
        old[x["openalex"]] = x
    uni = {}
    for l in open(os.path.join(W, "universe.jsonl")):
        w = json.loads(l)
        if w["openalex"] in old:
            uni[w["openalex"]] = w
    outp = os.path.join(W, "fulltext_check_v2.jsonl")
    done = {json.loads(l)["openalex"] for l in open(outp)} if os.path.exists(outp) else set()

    def run(oid):
        w = dict(uni[oid])
        if s2.get(oid):
            w["extra_urls"] = [s2[oid]]
        if old[oid]["status"] == "no_text" and not s2.get(oid):
            return dict(old[oid], note="no open PDF in OpenAlex or Semantic Scholar")
        if old[oid].get("source") and old[oid]["source"] != "cached":
            w["pdf_urls"] = [old[oid]["source"]] + [u for u in w["pdf_urls"] if u != old[oid]["source"]]
        return fc.check(w)

    todo = [k for k in old if k not in done]
    print("to verify:", len(todo), flush=True)
    with open(outp, "a") as f, cf.ThreadPoolExecutor(10) as ex:
        for i, r in enumerate(ex.map(run, todo)):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            if i % 250 == 0:
                print(i, flush=True)


if __name__ == "__main__":
    main()
