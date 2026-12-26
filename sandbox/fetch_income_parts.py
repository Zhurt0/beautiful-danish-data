"""Download what the income variables of version 1.1 (income_parts.py) are built on, into income_parts.json.

StatBank tables, the years 2008 to 2025:
- INDKP201, incomes: of type 160 (sickness and parental benefit), 210 (civil servants' pension) and 215 (ATP pension) the number of
  people and their average by sex and age; of type 150 (cash benefits) the average only; of type 140 (unemployment benefit) and
  230 (interest received) the amount in kroner for the whole country only. What check_additions.py tests with (medians, third
  quartiles, and the number of people with types 140, 150, 200, 220, 230, 235 and 265) is NOT stored, and nothing of types 200, 220, 235, 265 and 290 is.
- AUL01, gross unemployment in full-time people: those on unemployment benefits (in activation included), and all; for the whole country, and
  the share on unemployment benefits by age.
- MPK18, the average lending rates (compiled by Danmarks Nationalbank): mortgage credit, and lending to employees, people on
  transfers and others; the mean of the four quarters of a year.
- PSKAT2, income and deductions at assessment: all income deductions (line 3) and the employment allowance (line 3.3).
- SYGEDP01, sickness benefit: how many recipients are self-employed, from 2020. For comparison in the README; not in the draw.
Rates and ages that are facts of law are typed in below with their addresses: the employment allowance (tax ministry), ATP's A rate (ATP),
the labour market contribution, the state pension age, and from what age somebody can have unemployment benefit. The terms of these sites were not checked: the rates and ages are cited, no table is copied.

All of Statistics Denmark's tables may be reused if the source is named, as under CC BY 4.0 (https://www.dst.dk/da/presse/kildeangivelse,
read 25 December 2026). They are changed here: added up and turned into shares, and Statistics Denmark is not responsible for the result.
Run: python3 sandbox/fetch_income_parts.py"""
import datetime, json, os
from fetch_calibration import YEARS, data, info

HERE = os.path.dirname(os.path.abspath(__file__))
STATBANK = "https://www.statistikbanken.dk/"
HQ = "https://www.dst.dk/da/TilSalg/data-til-forskning/generelt-om-data/dokumentation-af-data/hoejkvalitetsvariable/personindkomster/"
TIMES = "https://www.dst.dk/da/Statistik/dokumentation/Times/personindkomst/"
LIST = "https://www.dst.dk/extranet/ForskningVariabellister/IND%20-%20Indkomst.html"
# where the meaning of each variable is documented; LIST: only a label in the list of variables, no page was found
MEANING = {**{v: HQ + v.lower() for v in ("QPENSNY", "EFTLOEN", "SLUTBID", "QRENTIND", "AKTIEINDK", "RENTEINDK", "QTILPENS", "QTJPENS", "QANDPENS", "QPENSPRI", "ARBLHUMV", "KONTHJ", "QSPLINDK")},
           "BESKST02": TIMES + "beskst02", "ADAGP": TIMES + "adagp",
           **{v: LIST for v in ("ATPSAML", "FRADRAGBES", "RENTUPRI", "RUDGBANK", "RENTUDIO", "ARBLHU", "BDAGP", "LIGNFRDP", "KAPINDKP", "PERINDKP")}}
SVMN = "https://svmn.dk/tal-og-metode/satser/"
# the employment allowance: per cent of earnings, and the most it can be, kroner
ALLOWANCE = {"2008": [4.0, 12300], "2009": [4.25, 13600], "2010": [4.25, 13600], "2011": [4.25, 13600], "2012": [4.4, 14100], "2013": [6.95, 22300],
             "2014": [7.65, 25000], "2015": [8.05, 26800], "2016": [8.3, 28000], "2017": [8.75, 30000], "2018": [9.5, 34300], "2019": [10.1, 37200],
             "2020": [10.5, 39400], "2021": [10.6, 40600], "2022": [10.65, 43500], "2023": [10.65, 45600], "2024": [10.65, 45100], "2025": [12.3, 55600]}
LAW = {"employment_allowance": ALLOWANCE,
       "employment_allowance_sources": [SVMN + "tidsserier/centrale-skattesatser-i-skattelovgivningen-" + p for p in ("2002-2009", "2010-2017", "2018-2024")]
       + [SVMN + "tidsserier/centrale-beloebsgraenser-i-skattelovgivningen-" + p for p in ("2002-2009", "2010-2017", "2018-2024")]
       + [SVMN + "regulering-af-beloebsgraenser/beloebsgraenser-i-skattelovgivningen-der-reguleres-efter-personskattelovens-20-2024-2025"],
       "atp_a_rate_a_month": {y: 243.90 if y == "2008" else 270.00 if y <= "2015" else 284.00 if y <= "2023" else 297.00 for y in YEARS},
       "atp_source": "https://virk.dk/assets/56NzjEqkO3QCuLE3ZWygWH/Historiske%20satser%20for%20ATP-bidraget.pdf",
       "contribution_per_cent": 8, "contribution_source": HQ + "slutbid",
       # the state pension age by date of birth: (born on this day or before, years). Those born before 1 July 1939 had 67 and are past it in 2008 either way
       "state_pension_age": [["1953-12-31", 65], ["1954-06-30", 65.5], ["1954-12-31", 66], ["1955-06-30", 66.5], ["1962-12-31", 67], ["1966-12-31", 68]],
       "state_pension_age_sources": ["https://www.borger.dk/pension-og-efterloen/folkepension-oversigt/foer-du-gaar-paa-folkepension", "https://danskelove.dk/pensionsloven/1a"],
       # to join an unemployment insurance fund: 18 years (section 41; younger only after a vocational education); then a year's membership (section 53)
       "insured_from_age": 18, "insured_after_years": 1,
       "insured_sources": ["https://www.retsinformation.dk/eli/lta/2008/975/pdf", "https://www.retsinformation.dk/eli/lta/2023/503/pdf"],
       "terms": "svmn.dk, virk.dk, borger.dk, danskelove.dk and retsinformation.dk: not checked; rates and ages cited as facts of law"}
FULL, SOME = "5000", "5020"             # everybody aged 15 or more; only people with the income


def main():
    Y = YEARS
    got = {}
    for r in data("INDKP201", INDKOMSTTYPE=["140", "150", "160", "210", "215", "230"], KOEN=["M", "K"], ALDER=["*"], POPU=SOME, PRISENHED="006", ENHED=["0050", "105"], Tid=Y):
        got[(r["INDKOMSTTYPE"], r["TID"], r["KOEN"], r["ALDER"], r["ENHED"])] = r["n"]
    everybody = {(r["TID"], r["KOEN"], r["ALDER"]): int(r["n"]) for r in data("INDKP201", INDKOMSTTYPE="100", KOEN=["M", "K"], ALDER=["*"], POPU=FULL, PRISENHED="006", ENHED="105", Tid=Y)}
    ages = sorted({a for _, _, a in everybody} - {"14TOT"})
    assert len(ages) == 14 and len(everybody) == len(Y) * 2 * 15, "INDKP201 has other age groups than before"
    cells = {t: {y: {s: {a: [round(got[(t, y, s, a, "105")] / everybody[(y, s, a)], 6), int(got[(t, y, s, a, "0050")] or 0)] for a in ages if got.get((t, y, s, a, "105"))}
                     for s in "MK"} for y in Y} for t in ("160", "210", "215")}
    mean = {"150": {y: {s: {a: int(got[("150", y, s, a, "0050")]) for a in ages if got.get(("150", y, s, a, "0050"))} for s in "MK"} for y in Y}}
    total = {t: {y: round(sum((got[(t, y, s, a, "105")] or 0) * (got[(t, y, s, a, "0050")] or 0) for s in "MK" for a in ages)) for y in Y} for t in ("140", "230")}

    un = {}
    for r in data("AUL01", **{"OMRÅDE": "000", "YDELSESTYPE": ["TOT", "LDP", "ADP"], "AKASSE": "TOT", "ALDER": ["*"], "KØN": "TOT", "Tid": Y}):
        un.setdefault(r["TID"], {}).setdefault(r["ALDER"], {})[r["YDELSESTYPE"]] = int(r["n"])
    insured = lambda d: d["LDP"] + d["ADP"]
    rate = {}
    for r in data("MPK18", SEKTOR=["50", "S143S145"], **{"UDINDLÅN": "UDLÅN"}, Tid=[f"{y}K{q}" for y in Y for q in range(1, 5)]):
        rate.setdefault(r["TID"][:4], {}).setdefault(r["SEKTOR"], []).append(r["n"])
    assert all(len(v) == 4 and None not in v for d in rate.values() for v in d.values()) and len(rate) == len(Y), "MPK18: a quarter without a rate"
    ded = {}
    for r in data("PSKAT2", TYPE=["3", "33"], Tid=Y):
        ded.setdefault(r["TID"], {})[r["TYPE"]] = int(r["n"])
    sick = {}
    for r in data("SYGEDP01", DFFEKOM="000", KOEN="10", ALERAMS="IALT", YDELSESMODTAGER=["TOT", "SELV"], **{"MÆNGDE6": "000", "Tid": ["*"]}):
        sick.setdefault(r["TID"], {})[r["YDELSESMODTAGER"]] = int(r["n"])
    use = {"INDKP201": "benefits, pensions and interest received", "AUL01": "gross unemployment, all and on unemployment benefits, by age", "MPK18": "average lending rates",
           "PSKAT2": "all deductions and the employment allowance", "SYGEDP01": "self-employed recipients of sickness benefit, for comparison only"}
    json.dump({"retrieved": datetime.date.today().isoformat(), "terms": "https://www.dst.dk/da/presse/kildeangivelse", "meaning": MEANING,
               "tables": {t: {"title": info(t)["text"], "url": STATBANK + t, "use": u} for t, u in use.items()},
               "adults": {y: sum(everybody[(y, s, a)] for s in "MK" for a in ages) for y in Y},
               "share_and_mean": cells, "mean": mean, "total": total,
               "unemployed": {y: [insured(un[y]["TOT"]), un[y]["TOT"]["TOT"]] for y in Y},
               "insured_share": {y: {a: round(insured(d) / d["TOT"], 6) for a, d in sorted(un[y].items()) if a != "TOT"} for y in Y},
               "lending_rate": {y: {"mortgage": round(sum(rate[y]["50"]) / 4, 4), "bank": round(sum(rate[y]["S143S145"]) / 4, 4)} for y in Y},
               "deductions_mkr": {y: {"all": ded[y]["3"], "employment_allowance": ded[y]["33"]} for y in Y},
               "sickness_benefit_people": {y: [d["SELV"], d["TOT"]] for y, d in sorted(sick.items())}, "law": LAW},
              open(os.path.join(HERE, "income_parts.json"), "w"), ensure_ascii=False, indent=0)
    print("written: income_parts.json;", {t: sum(len(c) for y in cells[t].values() for c in y.values()) for t in cells}, "cells")


if __name__ == "__main__":
    main()
