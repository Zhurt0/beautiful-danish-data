"""Download what people's bank accounts (RAW_URTE_PERS, RAW_IRTE_PERS; bank_accounts.py) are built on, into bank_accounts.json.

StatBank (https://www.statbank.dk/ and the name of the table), numbers compiled by Danmarks Nationalbank; households: employees and others; December of each year, from 2013:
- DNRUUPI: agreed rate and amount of banks' loans for house purchase and for other purposes; DNRUPPPI: the lower and upper decile of the rate on loans. Whether these deciles are over banks or over loans is not said there.
- MPK18: average lending rate in the fourth quarter, from 2008. Before 2013 the rate of each purpose is that of 2013 times MPK18 of the year over MPK18 of 2013; the share for house purchase and the deciles are those of 2013.
StatBank FOLK1A: people in Denmark on 1 January 2008. Statistics Denmark's lists of datasets (LIST): rows of the real files of 2008.
European Central Bank, structural financial indicators, Denmark (SSI.A.DK.122C.S10.X.A1.Z0Z.Z and ...H10...): share of the five largest credit institutions in all assets and the Herfindahl index; here the means of the
years. They hold mortgage banks too. A made-up list of BANKS banks gets both (sizes below).
Eurostat, ilc_mdes08: per cent of people in households behind on hire purchase or other loan payments, Denmark. Another concept than unpaid interest of earlier years, which is what the register marks.

The tax agency's guides for banks (https://info.skat.dk/data.aspx?oid=2287637, 2287640 and 2287990) and Statistics Denmark's list of the columns were read for what the columns and codes mean. No text or number of the guides is
stored: they state no terms of reuse that were found.
TERMS, read 28 December 2026. Statistics Denmark: free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse). ECB: free use with the ECB cited as the source, numbers given accurately
(https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html). Eurostat: reuse with the source named and changes stated (https://ec.europa.eu/eurostat/help/copyright-notice). The numbers are changed here:
averaged, carried back and turned into the sizes of made-up banks; none of the three is responsible for the result.

Run: python3 sandbox/fetch_bank_accounts.py"""
import csv, datetime, io, json, os, re, urllib.request
from fetch_calibration import CTX, data, info

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS, BANKS = range(2008, 2026), 60
LIST = "https://www.dst.dk/extranet/ForskningVariabellister/Datasaetlister/"
TITLES = {"RAW_URTE_PERS": "Udl%C3%A5nsrenter_personer_UFST", "RAW_IRTE_PERS": "Indl%C3%A5nsrenter_personer_UFST"}
ECB = "https://data-api.ecb.europa.eu/service/data/SSI/A.DK.122C.{}.X.A1.Z0Z.Z?format=csvdata"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_mdes08?geo=DK&hhcomp=TOTAL&rskpovth=TOTAL&lang=en"


def get(url, coding="utf-8"):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120, context=CTX).read().decode(coding)


def rows(register):
    """Rows of the real file of 2008."""
    cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", get(f"{LIST}{register}%20-%20{TITLES[register]}.html", "cp1252"), re.S | re.I)
    at = next(k for k, c in enumerate(cells) if c.strip() == f"{register}200812")
    return int(cells[at + 3].replace(".", ""))


def sizes(five, herfindahl):
    """Shares of BANKS banks: the five largest fall by one factor from bank to bank and add up to five, the others by another; the first factor gives the Herfindahl index."""
    def fall(factor, n, total):
        w = [factor ** k for k in range(n)]
        return [total * x / sum(w) for x in w]
    small = fall(0.93, BANKS - 5, 1 - five)
    lo, hi = 0.05, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sum(x * x for x in fall(mid, 5, five) + small) > herfindahl else (lo, mid)
    out = fall(hi, 5, five) + small
    assert out == sorted(out, reverse=True) and abs(sum(x * x for x in out) - herfindahl) < 1e-6 and abs(sum(out) - 1) < 1e-9, "no such sizes"
    return [round(x, 6) for x in out]


def main():
    A = {"retrieved": datetime.date.today().isoformat(), "years": [YEARS[0], YEARS[-1]], "tables": {}, "terms": ["https://www.dst.dk/en/presse/kildeangivelse",
         "https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html", "https://ec.europa.eu/eurostat/help/copyright-notice"]}
    for t, use in (("DNRUUPI", "rates and amounts of loans by purpose"), ("DNRUPPPI", "deciles of the rate"), ("MPK18", "rates before 2013"), ("FOLK1A", "people on 1 January 2008")):
        i = info(t)
        A["tables"][t] = {"title": i["text"], "updated": i["updated"][:10], "used_for": use, "address": f"https://www.statbank.dk/{t}"}
    new = [str(y) for y in YEARS if y >= 2013]
    loan = {(r["DATA"], r["FORMÅL"], r["TID"][:4]): r["n"] for r in data("DNRUUPI", INSTRNAT="AL00", DATA=["EFFR", "GNSB"], INDSEK="1430", VALUTA="Z01", **{"LØBETID1": "ALLE", "FORMÅL": ["ALLE", "B", "EXB"]}, Tid=[f"{y}M12" for y in new])}
    tenth = {(r["INSTRNAT"][-3:-1], r["TID"][:4]): r["n"] for r in data("DNRUPPPI", INSTRNAT=["AL00EFFRP10N", "AL00EFFRP90N"], INDSEK="1430", Tid=[f"{y}M12" for y in new])}
    mean = {r["TID"][:4]: r["n"] for r in data("MPK18", SEKTOR="S143S145", **{"UDINDLÅN": "UDLÅN"}, Tid=[f"{y}K4" for y in YEARS])}
    assert None not in [*loan.values(), *tenth.values(), *mean.values()] and len(loan) == 6 * len(new) and len(tenth) == 2 * len(new) and len(mean) == len(YEARS), "a year without a published number"
    of = {str(y): str(max(y, 2013)) for y in YEARS}
    back = {y: mean[y] / mean[k] if y != k else 1 for y, k in of.items()}
    A["rate"] = {kind: {y: round(loan["EFFR", purpose, k] * back[y], 3) for y, k in of.items()} for kind, purpose in (("53", "B"), ("56", "EXB"))}
    A["house"] = {y: round(loan["GNSB", "B", k] / loan["GNSB", "ALLE", k], 4) for y, k in of.items()}
    A["deciles"] = {y: [tenth["10", k], tenth["90", k]] for y, k in of.items()}
    j = json.loads(get(EUROSTAT))
    behind = {y: j["value"].get(str(k)) for y, k in j["dimension"]["time"]["category"]["index"].items()}
    A["arrears"] = {str(y): behind[str(y)] for y in YEARS}
    big = {k: {r["TIME_PERIOD"]: float(r["OBS_VALUE"]) for r in csv.DictReader(io.StringIO(get(ECB.format(k))))} for k in ("S10", "H10")}
    five, herfindahl = (sum(big[k][str(y)] for y in YEARS) / len(YEARS) for k in ("S10", "H10"))
    A["cr5"], A["hhi"] = round(five / 100, 4), round(herfindahl, 4)
    A["banks"] = sizes(A["cr5"], A["hhi"])
    A["other_sources"] = {"ecb": [ECB.format(k) for k in ("S10", "H10")], "eurostat": EUROSTAT, "rows": LIST}
    A["people_2008"] = int(data("FOLK1A", **{"OMRÅDE": "000", "KØN": "TOT", "ALDER": "IALT", "CIVILSTAND": "TOT"}, Tid="2008K1")[0]["n"])
    A["rows"] = {r: rows(r) for r in TITLES}
    with open(os.path.join(HERE, "bank_accounts.json"), "w", encoding="utf-8") as fh:
        json.dump(A, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    print(json.dumps(A, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
