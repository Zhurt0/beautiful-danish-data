"""Download what the deduction for work in the home (INDSLUT; deduction_register.py) is built on, into deduction.json.

Statistics Denmark, StatBank (https://www.statbank.dk/PSKAT2): "3.7 Expenditures with service deduction", million kroner a year from 2011, and "9. Taxpayers", thousands.
The ceiling of a person and year, for services and work by craftsmen together, is a rule of law (section 8 V of the Tax Assessment Act, ligningsloven) and no statistic:
- 2011 to 2015: 15,000 kroner for both together; 2016 to 2018: 6,000 for services and 12,000 for craftsmen; 2021: 25,000 and 25,000. The Ministry of Taxation's report of 2021, table 10.1
  (REPORT), read 28 December 2026;
- 2019, 2020 and from 2022: basic amounts at the level of 2010 (BASIC, with the acts that changed them in the tax agency's legal guide, GUIDE) times the regulation number of the year (REGULATION, the ministry's page of
  these numbers, read when this program runs), rounded up to whole hundreds. For 2019, 2020 and 2025 this gives the amounts that the report and the guide state; the program stops if it does not.
  Work by craftsmen gave a deduction to the end of March 2022, and again, for green work only, from 2025.
Statistics Denmark's own page of the variable stops at "18,000 from 2016" (https://www.dst.dk/da/Statistik/dokumentation/Times/moduldata-for-indkomst--forbrug-og-priser/srvicfrdblb).

TERMS, read 28 December 2026. Statistics Denmark: free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse). The ministry and the tax agency state no terms of reuse that were found; acts and the amounts
they fix are free of copyright (section 9 of the Danish Copyright Act), and no text of theirs is stored.
How many people have the deduction is published by the ministry too, without terms: it is not used and not stored.

Run: python3 sandbox/fetch_deduction.py"""
import datetime, html, json, math, os, re, urllib.request
from fetch_calibration import CTX, data, info

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = range(2011, 2026)
REPORT = "https://www.skm.dk/media/Skatteministeriet/Dokumenter/PDF'er/Regnemetoder_-_kapitler_af_Skatteøkonomisk_Redegørelse/sr21-kap-10.pdf"
GUIDE = "https://info.skat.dk/data.aspx?oid=2061725"
REGULATION = "https://svmn.dk/tal-og-metode/satser/skattehistorik/reguleringstallet-i-psl-20-en-historisk-oversigt"
STATED = {**{y: 15_000 for y in range(2011, 2016)}, **{y: 18_000 for y in range(2016, 2019)}, 2019: 18_300, 2020: 18_700, 2021: 50_000, 2025: 26_100}
BASIC = {**{y: (5_400, 10_900) for y in (2019, 2020, 2022)}, 2023: (5_400,), 2024: (9_400,), 2025: (13_300, 6_500)}      # services, work by craftsmen


def regulation():
    """{year: regulation number of section 20 of the Personal Tax Act (100 in 2010)}, from the ministry's table."""
    text = urllib.request.urlopen(urllib.request.Request(REGULATION, headers={"User-Agent": "Mozilla/5.0"}), timeout=60, context=CTX).read().decode("utf-8")
    text = re.sub(r"\s*\n\s*", "|", html.unescape(re.sub(r"<[^>]+>", "\n", text)))
    return {int(y): float(n.replace(",", ".")) for y, n in re.findall(r"\|(20[12]\d)\|(1\d\d,\d)\|", text)}


def main():
    A = {"retrieved": datetime.date.today().isoformat(), "years": [YEARS[0], YEARS[-1]], "terms": ["https://www.dst.dk/en/presse/kildeangivelse"], "tables": {}, "ceiling_sources": [REPORT, GUIDE, REGULATION]}
    i = info("PSKAT2")
    A["tables"]["PSKAT2"] = {"title": i["text"], "updated": i["updated"][:10], "used_for": "the sum of the year and the number of taxpayers", "address": "https://www.statbank.dk/PSKAT2"}
    n = {(r["TYPE"], r["TID"]): r["n"] for r in data("PSKAT2", TYPE=["37", "9"], Tid=[str(y) for y in YEARS])}
    assert all(n.values()), "a year without a published number"
    A["amount"], A["taxpayers"] = ({str(y): n[t, str(y)] for y in YEARS} for t in ("37", "9"))
    r = regulation()
    law = {y: sum(100 * math.ceil(round(b * r[y] / 10_000, 6)) for b in parts) for y, parts in BASIC.items()}
    assert all(STATED.get(y, v) == v for y, v in law.items()), f"the rule does not give the stated amounts: {law}"
    A["ceiling"] = {str(y): STATED.get(y, law.get(y)) for y in YEARS}
    with open(os.path.join(HERE, "deduction.json"), "w", encoding="utf-8") as fh:
        json.dump(A, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    print(A)


if __name__ == "__main__":
    main()
