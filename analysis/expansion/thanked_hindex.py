"""h-index of the people thanked in the new papers' acknowledgments, from OpenAlex author profiles. A name counts as
matched when an OpenAlex author has the same first and last name (accents folded) and works mainly in economics
(Economics, Econometrics and Finance among their top topic fields); of several such profiles the one with most works is
taken. Unmatched names are not counted, as one-off unmatched names were not counted for the existing papers.
Writes work/hidx_new.json: name -> {"h", "id", "display_name"} or null."""
import json, os, re, sys, time, unicodedata, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from fetch_universe import get

W = os.path.join(os.path.dirname(__file__), "work")


def k(n):
    n = unicodedata.normalize("NFKD", n.replace("ø", "o").replace("Ø", "O").replace("æ", "ae").replace("å", "aa"))
    n = "".join(c for c in n if not unicodedata.combining(c)).lower()
    parts = [p for p in re.split(r"[\s.\-‐]+", n) if p]
    return (parts[0], parts[-1]) if len(parts) >= 2 else (n, n)


def lookup(name):
    d = get("https://api.openalex.org/authors?search=" + urllib.parse.quote(name) +
            "&per_page=15&select=id,display_name,display_name_alternatives,works_count,summary_stats,topics") or {"results": []}
    best = None
    for a in d["results"]:
        names = [a["display_name"]] + (a.get("display_name_alternatives") or [])
        if not any(k(x) == k(name) for x in names):
            continue
        fields = [t.get("field", {}).get("display_name") for t in (a.get("topics") or [])[:5]]
        if "Economics, Econometrics and Finance" not in fields:
            continue
        if best is None or a["works_count"] > best["works_count"]:
            best = a
    return None if best is None else {"h": best["summary_stats"]["h_index"], "id": best["id"], "display_name": best["display_name"]}


def main():
    acks = json.load(open(f"{W}/acks_coded.json"))
    names = sorted({n for v in acks.values() for n in v["thanked"]})
    path = f"{W}/hidx_new.json"
    out = json.load(open(path)) if os.path.exists(path) else {}
    for n in names:
        if n not in out:
            out[n] = lookup(n)
            time.sleep(0.15)
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
    m = [v for v in out.values() if v]
    print(len(names), "names;", len(m), "matched;", sum(1 for v in m if v["h"] >= 60), "with h >= 60:",
          sorted(n for n, v in out.items() if v and v["h"] >= 60))


if __name__ == "__main__":
    main()
