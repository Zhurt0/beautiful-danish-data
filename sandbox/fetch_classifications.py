"""Download Statistics Denmark's classifications of industries (DB07) and occupations (DISCO-08).

Source: the CSV files linked from https://www.dst.dk/da/Statistik/dokumentation/nomenklaturer/db07 and .../disco-08.
The result is sandbox/classifications.json: every six-digit DB07 code with its title and section, and every DISCO-08 code.
Run: python3 sandbox/fetch_classifications.py"""
import csv, datetime, io, json, os, ssl, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://www.dst.dk/klassifikationsbilag/"
FILES = {"db07": "65339dc4-f735-4347-a0ae-6afb7410ba95", "disco08": "27573556-f064-4660-946b-53ab7938ee2b"}   # DB07 by its 19 sections; DISCO-08
CA = os.environ.get("SSL_CERT_FILE") or ("/root/.ccr/ca-bundle.crt" if os.path.exists("/root/.ccr/ca-bundle.crt") else None)
CTX = ssl.create_default_context(cafile=CA)


def rows(key):
    raw = urllib.request.urlopen(urllib.request.Request(BASE + FILES[key] + "csv_da", headers={"User-Agent": "Mozilla/5.0"}), timeout=60, context=CTX).read()
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";"))


def main():
    out = {"retrieved": datetime.date.today().isoformat(), "source": {k: BASE + v + "csv_da" for k, v in FILES.items()}, "db07_sections": {}, "db07": [], "disco08": []}
    sec = None
    for r in rows("db07"):
        if r["NIVEAU"] == "1":
            sec = r["KODE"]
            out["db07_sections"][sec] = r["TITEL"]
        else:
            out["db07"].append([r["KODE"].replace(".", ""), r["TITEL"], sec])
    out["disco08"] = [[r["KODE"], int(r["NIVEAU"]), r["TITEL"]] for r in rows("disco08")]
    json.dump(out, open(os.path.join(HERE, "classifications.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("DB07 codes:", len(out["db07"]), "in", len(out["db07_sections"]), "sections | DISCO-08 codes:", len(out["disco08"]))


if __name__ == "__main__":
    main()
