"""Download Statistics Denmark's classifications of industries (DB07), occupations (DISCO-08) and groups of municipalities.

Source: the CSV files linked from https://www.dst.dk/da/Statistik/dokumentation/nomenklaturer/db?id=de614784-e9b1-4a52-b1d8-be24ce29e12e (DB07, v3:2014),
.../disco-08 and .../kommunegrupper.
The result is sandbox/classifications.json: every six-digit DB07 code with its title and section, every DISCO-08 code, and the
group (capital, metropolitan, provincial, commuter or rural) of each municipality.
Run: python3 sandbox/fetch_classifications.py"""
import csv, datetime, html, io, json, os, re, ssl, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://www.dst.dk/klassifikationsbilag/"
# DB07 (v3:2014) in Statistics Denmark's standard grouping into 19 sections, linked from .../nomenklaturer/db?id=de614784-e9b1-4a52-b1d8-be24ce29e12e.
# Until version 0.7 this was 65339dc4-..., the file linked from .../nomenklaturer/db07: that address now shows the 2025 edition (DB25),
# so the sandbox carried DB25 codes and section letters under DB07's name.
FILES = {"db07": "2aedc848-f1c0-43cb-9ebb-463638dbb67b", "disco08": "27573556-f064-4660-946b-53ab7938ee2b",   # DB07 by its 19 sections; DISCO-08
         "komgrp": "edaa83b4-6045-4708-9493-bff4d71282d8"}                                                       # Kommunegrupper, v1:2018
CA = os.environ.get("SSL_CERT_FILE") or ("/root/.ccr/ca-bundle.crt" if os.path.exists("/root/.ccr/ca-bundle.crt") else None)
CTX = ssl.create_default_context(cafile=CA)


def rows(key):
    raw = urllib.request.urlopen(urllib.request.Request(BASE + FILES[key] + "csv_da", headers={"User-Agent": "Mozilla/5.0"}), timeout=60, context=CTX).read()
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";"))


ATC = "https://atcddd.fhi.no/atc_ddd_index/"   # ATC/DDD Index, WHO Collaborating Centre for Drug Statistics Methodology


def atc_codes(have=None):
    """Seven-character ATC codes with their names, read level by level from the WHO index (non-commercial use, with reference)."""
    if have and "--atc" not in sys.argv:
        return have
    link = re.compile(r'href="\./\?code=([A-Z0-9]+)[^"]*"[^>]*>([^<]+)</a>')

    def children(code):
        for wait in (0, 3, 10):
            time.sleep(wait)
            try:
                t = urllib.request.urlopen(urllib.request.Request(ATC + "?code=" + code, headers={"User-Agent": "Mozilla/5.0"}), timeout=60, context=CTX).read().decode("utf-8", "replace")
                break
            except Exception:
                t = ""
        time.sleep(0.15)
        return [(c, html.unescape(n).strip()) for c, n in link.findall(t) if c.startswith(code) and len(c) > len(code)]

    out, seen = [], set()
    for top in "ABCDGHJLMNPRSV":
        for c2, _ in children(top):
            if len(c2) != 3:
                continue
            for c3, _ in children(c2):
                if len(c3) != 4:
                    continue
                for c4, _ in children(c3):
                    if len(c4) != 5:
                        continue
                    for c5, name in children(c4):
                        if len(c5) == 7 and c5 not in seen:
                            seen.add(c5)
                            out.append([c5, name])
        print(top, len(out), flush=True)
    return out


def main():
    p_ = os.path.join(HERE, "classifications.json")
    prev = json.load(open(p_)) if os.path.exists(p_) else {}
    out = {"retrieved": datetime.date.today().isoformat(), "source": {k: BASE + v + "csv_da" for k, v in FILES.items()}, "db07_sections": {}, "db07": [], "disco08": []}
    sec = None
    for r in rows("db07"):
        if r["NIVEAU"] == "1":
            sec = r["KODE"]
            out["db07_sections"][sec] = r["TITEL"]
        else:
            out["db07"].append([r["KODE"].replace(".", ""), r["TITEL"], sec])
    out["disco08"] = [[r["KODE"], int(r["NIVEAU"]), r["TITEL"]] for r in rows("disco08")]
    out["komgrp"] = {"groups": {}, "kom": {}}   # listed group by group: a group, then its municipalities
    for r in rows("komgrp"):
        if r["NIVEAU"] == "1":
            grp = r["KODE"]
            out["komgrp"]["groups"][grp] = r["TITEL"]
        else:
            out["komgrp"]["kom"][r["KODE"]] = grp
    out["atc_source"] = ATC
    out["atc"] = atc_codes(prev.get("atc"))
    json.dump(out, open(os.path.join(HERE, "classifications.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("DB07 codes:", len(out["db07"]), "in", len(out["db07_sections"]), "sections | DISCO-08 codes:", len(out["disco08"]), "| ATC codes:", len(out["atc"]),
          "| municipalities in groups:", len(out["komgrp"]["kom"]))


if __name__ == "__main__":
    main()
