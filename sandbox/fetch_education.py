"""Download Statistics Denmark's education register, the source of the education tables (education_tables.py).

Page with all links: https://www.dst.dk/da/Statistik/dokumentation/metode/uddannelsesregistret
Terms: free reuse with the source named and further processing stated; Statistics Denmark compares them to CC BY 4.0
(https://www.dst.dk/da/presse/kildeangivelse). Source of every table made from these files: Statistics Denmark, own processing.

Written to sandbox/education/ exactly as downloaded, byte for byte (but see hfudd11_en.json), and to education/sources.json: for each file its address,
the day it was read, its SHA-256, its bytes and its encoding. Statistics Denmark renews most of these files every day, so a later run gives other
bytes; the row counts in check_education.py are those of the day in sources.json.

  Audd_klassifikation.csv, audd.csv     completed education (AUDD): codes, and titles
  Udd_klassifikation.csv, udd.csv       education in progress (UDD): codes, and titles
  Uddvej.csv                            which programme (UDD) leads to which qualification (AUDD); only read by the check
  uddannelsesregister.csv               the register as it was before DISCED-15 replaced the older classification, frozen on 26 February 2015
  Disced_*.csv, Isced2011_*.csv         texts of the groups of today's classification
  Fsp1h.csv, Fsp1m.csv, Fsp1u.csv       texts of the groups of the older one; ISCED1997_d.csv: of ISCED 1997
  disced15_2018.csv, disced15_2024.csv  DISCED-15, completed education, the versions of 2018 and 2024
  hfudd11_en.json                       StatBank's description of table HFUDD11, for its English names of the main areas; the only file that is not as
                                        downloaded: the field "contacts" (name, telephone and e-mail of an employee) is taken out before it is written

Run: python3 sandbox/fetch_education.py          (the build never uses the network)"""
import datetime, hashlib, json, os, re, ssl, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "education")
REG = "https://www.dst.dk/extranet/uddannelsesregister/"
DISCED = "https://www.dst.dk/da/Statistik/dokumentation/nomenklaturer/disced15-audd?id="
FILES = """Audd_klassifikation audd Udd_klassifikation udd Uddvej uddannelsesregister Disced_hovedomraade_over Disced_hovedomraade_mellem Disced_hovedomraade_under
Disced_hovedomraade_detaljeret Disced_uddannelsesniveau Disced_uddannelsestype_over Disced_uddannelsestype_under Disced_fagomraade_over Disced_fagomraade_mellem
Disced_fagomraade_under Isced2011_level Isced2011_category Isced2011_sub_category Isced2011_broad_field Isced2011_narrow_field Isced2011_detailed_field Fsp1h Fsp1m
Fsp1u ISCED1997_d""".split()
VERSIONS = {"disced15_2018.csv": "13156f43-f6d2-4f3f-a4f5-fa4bb665897d", "disced15_2024.csv": "d79a8df5-feeb-4e62-92ee-1ca8066b268d"}   # from the page's list "Alle versioner"
STATBANK = "https://api.statbank.dk/v1/tableinfo/HFUDD11?lang=en&format=JSON"
CTX = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE"))


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90, context=CTX).read()


def without_contacts(raw):
    """StatBank's answer without the person to ask about the table."""
    d = json.loads(raw)
    d.pop("contacts", None)
    return json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def main():
    os.makedirs(OUT, exist_ok=True)
    todo = {f + ".csv": (REG + f + ".csv", None) for f in FILES}
    for name, key in VERSIONS.items():         # the address of the file is on the page of the version: the first CSV there is the whole classification
        page = get(DISCED + key).decode("utf-8")
        todo[name] = (re.search(r'https://www\.dst\.dk/klassifikationsbilag/[^"]+(?="[^>]*data-format="csv")', page).group(0), DISCED + key)
    todo["hfudd11_en.json"] = (STATBANK, None)
    note = {"retrieved": datetime.date.today().isoformat(), "source": "Statistics Denmark (Danmarks Statistik)",
            "page": "https://www.dst.dk/da/Statistik/dokumentation/metode/uddannelsesregistret", "terms": "https://www.dst.dk/da/presse/kildeangivelse", "files": {}}
    for name, (url, page) in todo.items():
        raw = get(url)
        if raw.lstrip()[:1] == b"<":
            raise SystemExit(f"{url} gave a web page, not a file")
        try:
            raw.decode("utf-8")
            code = "utf-8"
        except UnicodeDecodeError:
            code = "cp1252"
        if url == STATBANK:
            raw = without_contacts(raw)
        with open(os.path.join(OUT, name), "wb") as fh:
            fh.write(raw)
        note["files"][name] = {"address": url, **({"page": page} if page else {}), **({"changed": "the field contacts is taken out"} if url == STATBANK else {}), "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "encoding": code}
        print(name, len(raw), code)
    with open(os.path.join(OUT, "sources.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(note, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


if __name__ == "__main__":
    main()
