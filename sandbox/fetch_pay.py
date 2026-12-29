"""Download what the pay statistics (LON, LONN), FIDA and DREAM's months of work (pay_register.py) are built on, into pay.json.

Statistics Denmark, StatBank:
- LONS20 (from 2013) and SLON21 (2010 to 2012; 2013 there is another count): earnings an hour worked and their parts, and the number of full-time employees, by main group of occupation, sector and form of pay.
  Turned into shares: each part of the pay in all of it, and full-time employees paid by the hour in all of them. A cell that is hidden or empty gets the numbers of all occupations of its sector and form of pay.
- FRA020 (from 2013): share of the working time absent for own sickness, children's sickness and accidents at work, by sector, form of pay (private only), sex and main group of occupation. Leave after a birth is left out.
- The country codes that count as western: Statistics Denmark's definition as its population projection gives it (WEST_PAGE), the list of STAR's manual of DREAM plus the United Kingdom; compared here with the names of the codes in FOLK2.

What check_pay_registers.py tests with (quartiles of pay, who is paid by the hour by sex and age, people with a job by quarter) is NOT stored and not fetched here.
TERMS, read 28 December 2026: StatBank and dst.dk may be used with the source named, CC BY 4.0 (https://www.dst.dk/en/presse/kildeangivelse). The numbers are changed here: turned into shares.

Run: python3 sandbox/fetch_pay.py"""
import datetime, html, json, os, re, urllib.request
from fetch_calibration import CTX, data, info

HERE = os.path.dirname(os.path.abspath(__file__))
STATBANK, TERMS = "https://www.statbank.dk/", "CC BY 4.0, https://www.dst.dk/en/presse/kildeangivelse"
WEST_PAGE = "https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/befolkningsfremskrivning/indhold"
GROUPS = ["TOT"] + list("0123456789")          # main groups of occupation (DISCO-08)
NEW = {"1046": "1", "1016": "2", "1025": "3", "1020": "4"}          # sector in the table -> SEKTOR: private, state, municipality, region
OLD = {"30": "1", "25": "2", "51": "3", "54": "4"}
PARTS = {"OVERB": "OVERTID", "SYGDOM": "FRAV", "GENE": "GENE", "GODE": "PERSGODE", "UREGEL": "UREGELM", "PENS": "PENSION", "FERIE": "FERIE", "SFERIE": "SFG"}
FORM = {"FAST": "0", "TIME": "1"}
CAUSES = ["1100", "1200", "1300"]
NAMES = """Andorra|Belgium|Bulgaria|Cyprus|GDR|Estonia|Finland|France|Greece|Ireland|Iceland|Italy|Croatia|Latvia|Liechtenstein|Lithuania|Luxembourg|Malta|Monaco|Netherlands|Northern Ireland|Norway|Poland|Portugal|Romania|San Marino|
Switzerland|Slovakia|Slovenia|Spain|United Kingdom|Sweden|Czech Republic|Czechoslovakia|Germany|Hungary|Vatican City State|Austria|Europe not stated|Canada|USA|Australia|New Zealand""".replace("\n", "").split("|")


def pay(table, sectors, years):
    """year -> sector -> main group -> ({form of pay: {part: share}}, share paid by the hour)."""
    n, latest = {}, max(years)
    for r in data(table, ARBF=GROUPS, SEKTOR=list(sectors), AFLOEN=list(FORM), LONGRP=["LTOT"], **{"LØNMÅL": ["FORINKL", "ANTAL", *PARTS], "KØN": ["MOK"]}, Tid=[str(y) for y in years]):
        n[r["TID"], sectors[r["SEKTOR"]], r["ARBF"], FORM[r["AFLOEN"]], r["LØNMÅL"]] = r["n"]
    parts, hourly, filled = {}, {}, 0
    for y in map(str, years):
        for s in sectors.values():
            for g in GROUPS:
                cell = {}
                for f in "01":
                    at = g if n.get((y, s, g, f, "FORINKL")) else "TOT"
                    filled += at != g
                    all_ = n[y, s, at, f, "FORINKL"]
                    v = {p: n.get((y, s, at, f, c)) for c, p in PARTS.items()}
                    assert all(x is not None for p, x in v.items() if p != "SFG") and (f == "1") == (v["SFG"] is None), (table, y, s, at, f, v)
                    cell[f] = {p: round(max(0.0, x) / all_, 5) for p, x in v.items() if x is not None}          # a few cells of overtime are below 0 (corrections of earlier years)
                cell["1"]["SFG"] = cell["0"]["SFG"]          # published for salaries only; for those paid by the hour it is the made-up allowance in FORTJ_STAND, and SFG_PRAE is empty
                parts.setdefault(y, {}).setdefault(s, {})[g] = cell
                a, b = (n.get((y, s, g, f, "ANTAL")) for f in "01")
                if not (a or b):
                    a, b = (n[y, s, "TOT", f, "ANTAL"] for f in "01")
                elif b is None:                              # the number paid by the hour is secret: what the groups with a number leave of all, shared by the salaried employees
                    gone = [h for h in GROUPS if n[y, s, h, "0", "ANTAL"] and n[y, s, h, "1", "ANTAL"] is None]
                    left = n[y, s, "TOT", "1", "ANTAL"] - sum(n[y, s, h, "1", "ANTAL"] or 0 for h in GROUPS if h != "TOT")
                    b = max(0.5, left * a / sum(n[y, s, h, "0", "ANTAL"] for h in gone))          # at least half a person: secret is not nobody
                hourly.setdefault(y, {}).setdefault(s, {})[g] = round((b or 0) / ((a or 0) + (b or 0)), 5)
    print(table, latest, "cells that got the numbers of all occupations:", filled)
    return parts, hourly


def cause(n, y, sector, sex, group, k):
    """Hours absent for one cause; where it is secret for the occupation, that of all occupations (STYLISED)."""
    x = n.get((y, sector, sex, group, k))
    return n[y, sector, sex, "TOT", k] if x is None else x


def absence(years):
    """year -> sector -> form of pay -> sex -> main group -> share of the working time."""
    n = {}
    for r in data("FRA020", SEKTOR=["1047", "1048", "1016", "1025", "1020"], **{"KØN": ["1", "2"]}, FRAVAER=CAUSES, ARBF=GROUPS, FRAVAER1=["10"], Tid=[str(y) for y in years]):
        n[r["TID"], r["SEKTOR"], r["KØN"], r["ARBF"], r["FRAVAER"]] = r["n"]
    out = {}
    for y in map(str, years):
        for s, codes in (("1", ("1047", "1048")), ("2", ("1016",) * 2), ("3", ("1025",) * 2), ("4", ("1020",) * 2)):
            for f, c in zip("01", codes):
                for x in "12":
                    for g in GROUPS:
                        at = g if all(n.get((y, c, x, g, k)) is not None for k in CAUSES[:1]) else "TOT"
                        out.setdefault(y, {}).setdefault(s, {}).setdefault(f, {}).setdefault(x, {})[g] = round(sum(cause(n, y, c, x, at, k) for k in CAUSES) / 100, 5)
    return out


def main():
    lands = {v["text"].strip(): v["id"] for x in info("FOLK2")["variables"] if x["id"] == "IELAND" for v in x["values"]}
    assert not [x for x in NAMES if x not in lands], [x for x in NAMES if x not in lands]
    page = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", urllib.request.urlopen(urllib.request.Request(WEST_PAGE, headers={"User-Agent": "Mozilla/5.0"}), timeout=60, context=CTX).read().decode("utf-8", "replace"))))
    assert re.search(r"Andorra, Island, Liechtenstein, Monaco, Norge, San Marino, Schweiz, Storbritannien, Vatikanstaten, Canada, USA, Australien og New Zealand", page), "the definition of western countries has changed"
    last = min(int(v["id"]) for v in [info(t)["variables"][-1]["values"][-1] for t in ("LONS20", "FRA020")])
    parts, hourly = pay("SLON21", OLD, range(2010, 2013))
    p, h = pay("LONS20", NEW, range(2013, last + 1))
    today = datetime.date.today().isoformat()
    J = {"retrieved": today,
         "sources": [{"name": f"StatBank {t}: {info(t)['text']}", "address": STATBANK + t, "terms": TERMS, "retrieved": today, "used_for": u} for t, u in (
             ("SLON21", "parts of the pay and form of pay, 2010 to 2012"), ("LONS20", "the same from 2013"), ("FRA020", "hours absent"), ("FOLK2", "names of the country codes"))]
         + [{"name": "Statistics Denmark, documentation of the population projection", "address": WEST_PAGE, "terms": TERMS, "retrieved": today, "used_for": "which countries are western"}],
         "parts": {**parts, **p}, "hourly": {**hourly, **h}, "absence": absence(range(2013, last + 1)), "west": sorted(lands[x] for x in NAMES)}
    with open(os.path.join(HERE, "pay.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(J, fh, ensure_ascii=False, separators=(",", ":"))
    print(os.path.getsize(os.path.join(HERE, "pay.json")) // 1024, "KB;", {k: J["hourly"][k]["1"] for k in ("2010", "2015")}, J["absence"]["2015"]["1"], len(J["west"]), "western codes")


if __name__ == "__main__":
    main()
