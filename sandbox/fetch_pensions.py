"""Download what the register of pension wealth (PENSFORM, pensions_register.py) is built on, into pensions.json.

- Code lists: the value sets on Statistics Denmark's documentation pages (TIMES), with the dates each code is valid.
- Two figures that those pages give in their text: the share of bonuses in all pension wealth in 2020, and the share of
  contract numbers that are new in a year. They are read from the page, not copied; the script stops if the sentence changes.
- The number of rows of the real files: Statistics Denmark's list of the register's datasets.
- Published tables (StatBank, api.statbank.dk; aggregate tables anyone can open, no microdata): PENFOR20 (people and sums
  by kind of pension, type of company and age), PENFOR11 (average, median and quartiles by kind, age and sex), PENFOR12
  (people by band of wealth after tax), LABY15 and LIGEII8 (medians). Only PENFOR20 and the population in PENFOR11 are
  built on; the others are there to compare with.
Run: python3 sandbox/fetch_pensions.py"""
import datetime, html, json, os, re, urllib.request
from fetch_calibration import CTX, data, info
from fetch_more import TIMES, value_set

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = "moduldata-for-formue-og-gaeld/pensionsformue/"
CODES = {"CPSSKATKOD": "cpsskatkod", "SSKTYPKOD": "ssktypkod"}
READ = {v: v.lower().replace("_", "-") for v in ("PENSDEPOTBLB", "ANDAKKRGUBLB", "ANDKOLBONUSBLB", "ANDSAEBONUSBLB", "PF_BONUS_DST", "PF_FORMUE", "PF_FORMUEX",
                                                 "PF_KTRAKNR_DST", "INDKAAR")}   # pages whose text gives the meaning; they have no value set
DATASETS = "https://www.dst.dk/extranet/ForskningVariabellister/Datasaetlister/PENSFORM%20-%20Pensionsformuer.html"
STATBANK = "https://www.statistikbanken.dk/"
YEARS = [str(y) for y in range(2014, 2026)]


def page(url):
    t = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90, context=CTX).read().decode("utf-8", "replace")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def number(s):
    return float(s.replace(".", "").replace(",", "."))


def main():
    codes = {v: [[r[2], re.sub(r"^%s - " % re.escape(r[2]), "", r[3]), r[0], r[1]] for r in value_set(PAGE + p)] for v, p in CODES.items()}
    text = {v: page(TIMES + PAGE + p) for v, p in READ.items()}
    m = re.search(r"Værdien af bonusserne er i (\d{4}) på ([\d.]+) mia\. kr\. Det svarer til ([\d,]+) pct\. af den samlede pensionsformue", text["PF_BONUS_DST"])
    assert m, "the page of PF_BONUS_DST no longer gives the bonuses' share"
    n = re.search(r"er (\d+) pct\. af kontraktnumrene nye i forhold til året før, hvor det normalt kun plejer at være (\d+) pct", text["PF_KTRAKNR_DST"])
    y = re.search(r"I (\d{4}) har der været lidt flere sammenlægninger", text["PF_KTRAKNR_DST"])
    assert n and y, "the page of PF_KTRAKNR_DST no longer gives the share of new contract numbers"
    for v, words in {"PENSDEPOTBLB": "for ATP er beløbet 0", "PF_FORMUE": "PENSDEPOTBLB+PF_BONUS_DST", "PF_FORMUEX": "('33','44','45','81','82')",
                     "PF_BONUS_DST": "proportionalt med værdien af det enkelte pensionsdepot", "ANDAKKRGUBLB": "det samme beløb medtaget på hver record"}.items():
        assert words in text[v], f"the page of {v} no longer says: {words}"   # the rules that pensions_register.py builds on
    rows = {}
    for r in re.findall(r"PENSFORM(\d{4}) (\S+) (\d+) ([\d.]+) ", page(DATASETS)):
        rows[r[0]] = {"made": r[1], "variables": int(r[2]), "rows": int(r[3].replace(".", ""))}
    assert sorted(rows) == YEARS, "the list of datasets has changed"

    tables = {}
    for t in ("PENFOR20", "PENFOR11", "PENFOR12", "LABY15", "LIGEII8"):
        i = info(t)
        tables[t] = {"title": i["text"], "updated": i.get("updated", "")[:10], "url": STATBANK + t}
    p20 = {}     # year -> age -> kind of pension -> type of company -> {ANTOPS people, SUMOPS 1,000 kroner, GNSOPS kroner}; residents on 31 December, before tax
    for r in data("PENFOR20", PENSIONSFORM=["*"], SELTYPE=["*"], ALDER=["*"], POPU="DK", BESKAT="30", ENHED=["ANTOPS", "SUMOPS", "GNSOPS"], Tid=YEARS):
        if r["n"] is not None:
            p20.setdefault(r["TID"], {}).setdefault(r["ALDER"], {}).setdefault(r["PENSIONSFORM"], {}).setdefault(r["SELTYPE"], {})[r["ENHED"]] = r["n"]
    tot = {}     # year -> population (DK residents, ALLE everybody with savings) -> taxation (30 before, 32 after) -> {people, sum}; all kinds, all companies, 18 and over
    for r in data("PENFOR20", PENSIONSFORM="31", SELTYPE=["*"], ALDER="TOT18", POPU=["DK", "ALLE"], BESKAT=["30", "32"], ENHED=["ANTOPS", "SUMOPS"], Tid=YEARS):
        tot.setdefault(r["TID"], {}).setdefault(r["POPU"], {}).setdefault(r["BESKAT"], {}).setdefault(r["SELTYPE"], {})[r["ENHED"]] = r["n"]
    p11 = {}     # year -> age -> sex -> kind -> taxation -> {ANT population on 31 December, GNS average, Q1, MED, Q3}
    for r in data("PENFOR11", PENSIONSFORM=["*"], BESKAT=["30", "32"], ALDER=["*"], KOEN=["*"], ENHED=["*"], Tid=YEARS):
        if r["n"] is not None:
            p11.setdefault(r["TID"], {}).setdefault(r["ALDER"], {}).setdefault(r["KOEN"], {}).setdefault(r["PENSIONSFORM"], {}).setdefault(r["BESKAT"], {})[r["ENHED"]] = r["n"]
    p12 = {}     # year -> age -> band of wealth after tax (its lower limit) -> people; all family types, both sexes, nominal prices
    for r in data("PENFOR12", FAMTYP="ALL", ALDER=["*"], KOEN="MOK", PRISENHED="006", PENFORMUE=["*"], Tid=YEARS):
        p12.setdefault(r["TID"], {}).setdefault(r["ALDER"], {})[r["PENFORMUE"]] = r["n"]
    laby = {}    # year -> all Denmark, group of municipalities or municipality -> median, kroner
    for r in data("LABY15", KOMGRP=["*"], Tid=YEARS):
        laby.setdefault(r["TID"], {})[r["KOMGRP"]] = r["n"]
    lige = {}    # year -> age -> {LAK1 men, LAK2 women: median in kroner; LAP3: gap in per cent}
    for r in data("LIGEII8", INDIKATOR=["*"], ALDER=["*"], Tid=YEARS):
        lige.setdefault(r["TID"], {}).setdefault(r["ALDER"], {})[r["INDIKATOR"]] = r["n"]
    names = {v["id"]: {x["id"]: x["text"] for x in v["values"]} for v in info("PENFOR20")["variables"] if v["id"] in ("PENSIONSFORM", "SELTYPE")}

    json.dump({"retrieved": datetime.date.today().isoformat(), "times": TIMES + PAGE, "pages": {v: TIMES + PAGE + p for v, p in {**CODES, **READ}.items()},
               "codes": codes,
               "bonus": {"year": int(m.group(1)), "billion_kroner": number(m.group(2)), "per_cent_of_all": number(m.group(3)), "source": TIMES + PAGE + READ["PF_BONUS_DST"]},
               "new_contracts": {"usual_per_cent": int(n.group(2)), "year": int(y.group(1)), "per_cent_that_year": int(n.group(1)), "source": TIMES + PAGE + READ["PF_KTRAKNR_DST"]},
               "datasets": {"source": DATASETS, "files": rows}, "tables": tables, "names": names,
               "penfor20": p20, "total": tot, "penfor11": p11, "penfor12": p12, "laby15": laby, "ligeii8": lige},
              open(os.path.join(HERE, "pensions.json"), "w"), ensure_ascii=False, indent=0)
    print({k: len(v) for k, v in codes.items()}, m.groups(), n.groups(), len(rows), {t: len(x) for t, x in (("penfor20", p20), ("penfor11", p11), ("penfor12", p12), ("laby15", laby), ("ligeii8", lige))})


if __name__ == "__main__":
    main()
