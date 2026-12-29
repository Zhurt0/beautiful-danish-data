"""Download what the grades of upper secondary school (UDG and UDGK, leavers_register.py) are built on, into leavers.json.

Statistics Denmark:
- StatBank STATUSV6 (https://www.statistikbanken.dk/STATUSV6): how many of the people of one age have an average from upper secondary school below 5, 5 to 8.99 and 9 or more.
  Age 25 in all years and ages 26 to 30 in 2008 give the curve of each exam year; ages 28 to 30 in 2020 by status in education set how strongly the average follows schooling.
- Two articles, ARTICLES: means by programme and sex and the shares with at least 10, 11 and 12, typed in below.
- The value sets of FAG_TXT, NIVEAU, TESTTYPE, KARAKTER, KARAKTER_UDD and SKALA on the documentation pages (TIMES).
Laws and orders on https://www.retsinformation.dk (LAWS): who has which scale, subjects, levels, weights, which grades there are, and the table that turns an average on the
13-point scale into one on the 7-point scale (order 96/2008, annex 2, table 2), typed in below. The rules themselves are in leavers_register.py.

TERMS, read 27 December 2026. Statistics Denmark: free reuse with the source named, CC BY 4.0 (https://www.dst.dk/en/presse/kildeangivelse). Laws and orders carry no copyright
(ophavsretsloven, section 9, https://www.retsinformation.dk/eli/lta/2023/1093). Not used, because no terms were found: the ministry's own statistics by subject.

Run: python3 sandbox/fetch_leavers.py"""
import datetime, json, os
from fetch_calibration import data, info
from fetch_more import value_set

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = "uddannelsesdata/karakterer--"
CODES = {"FAG_TXT": "fag-i-gymnasiet/fag-txt", "NIVEAU": "fag-i-gymnasiet/niveau", "TESTTYPE": "fag-i-gymnasiet/testtype", "KARAKTER": "fag-i-gymnasiet/karakter",
         "KARAKTER_UDD": "hele-uddannelser/karakter-udd", "SKALA": "hele-uddannelser/skala"}
ARTICLES = {"2018": "https://www.dst.dk/da/Statistik/nyheder-analyser-publ/bagtal/2018/2018-06-26-karaktergennemsnittet-stiger-for-alle-grupper-af-studenter",
            "2022": "https://www.dst.dk/da/Statistik/nyheder-analyser-publ/bagtal/2022/2022-06-30-studenter-karaktergennemsnit"}
# Means on the 7-point scale with the bonus for extra subjects at level A, by exam year. The number for hhx in 2021 has no figure on its bar: about 7.2, read off the picture.
PROGRAMME = {"stx": {"2010": 6.9, "2018": 7.4, "2021": 7.7}, "htx": {"2010": 6.6, "2018": 7.5, "2021": 7.7}, "hhx": {"2010": 6.1, "2018": 6.8, "2021": 7.2}, "hf": {"2010": 5.9, "2018": 6.1, "2021": 6.3}}
SEX = {"men": {"2010": 6.4, "2018": 6.9, "2021": 7.0}, "women": {"2010": 6.8, "2018": 7.4, "2021": 7.7}}
TOP = {"10": {"2010": 8.8, "2018": 15.1}, "11": {"2010": 2.3, "2018": 6.0}, "12": {"2010": 0.1, "2018": 0.6}}          # per cent with at least this average
# order 96/2008, annex 2, table 2: average x 10 on the 13-point scale from 6.0 to 11.0 (which stands for 11.0 and above) -> on the 7-point scale
THIRTEEN = dict(zip(range(60, 111), (20, 22, 24, 26, 28, 30, 32, 34, 36, 37, 39, 41, 43, 45, 47, 49, 51, 53, 55, 58, 60, 62, 64, 66, 68, 71, 73, 75, 77, 80, 82, 84, 86, 88, 90, 92, 94, 96, 98, 100, 102,
                                     104, 105, 107, 108, 110, 112, 114, 116, 118, 120)))
STATUS, GROUPS = ["AA_TOTAL", "FULDFOERT", "IGANG", "AFBRUDT", "INGENREG"], ["21", "22", "23"]
LAWS = {   # number/year: what it is used for; the address is https://www.retsinformation.dk/eli/lta/<year>/<number>
    "448/2006": "the 7-point scale, and who keeps the 13-point scale (section 26)", "96/2008": "from an average on the 13-point scale to one on the 7-point scale, and from grade to grade",
    "411/1999, 22/2004": "stx on the 13-point scale: subjects and levels", "904/1996, 544/1999, 850/2003": "the averages of stx and hf on the 13-point scale",
    "605/1995, 89/2004": "hf on the 13-point scale: subjects", "368/1997": "the averages of hhx and htx on the 13-point scale", "249/2000": "hhx on the 13-point scale: subjects, exams",
    "462/1995, 524/2000": "htx on the 13-point scale: subjects, exams", "776/2013 (797/2007, 741/2008, 692/2010)": "stx for those who started from 2005 to 2016",
    "777/2013 (742/2008)": "hhx, the same", "778/2013 (743/2008)": "htx, the same", "779/2013 (745/2008)": "hf, the same", "1074, 1075 and 1076/2013": "at least nine exams",
    "343/2016": "weights of the levels and the bonus for extra subjects at level A", "1716/2016": "all programmes for those who started from 2017, at least ten exams",
    "497/2017": "year grades, for those who started from 2017", "1276/2017": "weights and bonus, the same"}


def main():
    codes = {v: [[r[2], r[3]] for r in value_set(PAGE + p)] for v, p in CODES.items()}
    years = [v["id"] for v in next(x for x in info("STATUSV6")["variables"] if x["id"] == "Tid")["values"] if int(v["id"]) >= 2008]
    spread, status = {}, {}
    ask = dict(GRUNDKAR=GROUPS)
    for r in data("STATUSV6", UDDSTAT=STATUS[0], ALDER="25", Tid=years, **ask) + data("STATUSV6", UDDSTAT=STATUS[0], ALDER=["26", "27", "28", "29", "30"], Tid="2008", **ask):
        spread.setdefault(str(int(r["TID"]) - int(r["ALDER"]) + 20), {}).setdefault(r["TID"], {})[r["GRUNDKAR"]] = int(r["n"])
    for r in data("STATUSV6", UDDSTAT=STATUS[1:], ALDER=["28", "29", "30"], Tid="2020", **ask):
        d = status.setdefault(r["UDDSTAT"], dict.fromkeys(GROUPS, 0))
        d[r["GRUNDKAR"]] += int(r["n"])
    out = {"retrieved": datetime.date.today().isoformat(), "times": "https://www.dst.dk/da/Statistik/dokumentation/Times/" + PAGE, "statbank": "https://www.statistikbanken.dk/STATUSV6", "articles": ARTICLES, "laws": LAWS,
           "terms": "Statistics Denmark: CC BY 4.0, https://www.dst.dk/en/presse/kildeangivelse; laws and orders: no copyright", "codes": codes,
           "spread": {t: next(iter(d.values())) for t, d in sorted(spread.items())}, "status_2020": status, "programme": PROGRAMME, "sex": SEX, "top": TOP, "thirteen": THIRTEEN}
    assert all(len(d) == 1 for d in spread.values()), "two ages for one exam year"
    json.dump(out, open(os.path.join(HERE, "leavers.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print({k: len(v) for k, v in codes.items()}, min(spread), max(spread), status)


if __name__ == "__main__":
    main()
