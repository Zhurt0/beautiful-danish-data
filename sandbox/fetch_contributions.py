"""Download what the register of pension contributions (INPI; contributions_register.py) is built on, into contributions.json.

Statistics Denmark, StatBank PENINDB1 (https://www.statbank.dk/PENINDB1): how many people have contributions to labour-market pensions and to private pensions, and how much on
average, by sex, six age groups and year, 2008 to 2025.
The yearly limits in law, single amounts typed in below:
- instalment pensions and pensions that end: 100,000 kr. from 2010, 50,000 from 2012; 65,500 in 2025 and 63,100 in 2024: the Danish tax agency's legal guide, section
  C.A.10.2.2.3.3 (https://info.skat.dk/data.aspx?oid=2048285). 2013 to 2023: the table of limits 2011 to 2025 of the publisher Themis
  (https://themis.dk/synopsis/docs/Oversigt_over_beloebsgraenser_2011_2025.html), which agrees with the agency's in 2011, 2012, 2024 and 2025.
- lump-sum pensions to 2012: the same publisher's tables (also https://themis.dk/synopsis/docs/oversigt_over_beloebsgraenser_1997_2010.html).
- old-age savings (aldersopsparing) from 2013: the same table; 9,400 and 61,200 in 2025 also in the agency's section C.A.10.2.6.3.3.1 (https://info.skat.dk/data.aspx?oid=2090384).
  5,100 and 46,000 in 2018: law no. 1682 of 26 December 2017, by the edition 2018-1 of that section (https://tax.dk/jv-2018-1/ca/C_A_10_2_6_3_3_1.htm, read in a search result only).

What check_pensions_cars.py tests with (people with either kind of contribution, the rows of the real files) is not stored.
TERMS. Statistics Denmark: free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse, read 27 December 2026). The limits are single facts of law; the terms
of the two sites were not looked for. Nothing else is taken from them.

Run: python3 sandbox/fetch_contributions.py"""
import datetime, json, os
from fetch_calibration import data, info

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = [str(y) for y in range(2008, 2026)]
AGES = {"25UN": 0, "2534": 25, "3544": 35, "4554": 45, "5564": 55, "65-": 65}
INSTALMENTS = {2010: 100000, 2011: 100000, 2012: 50000, 2013: 50000, 2014: 50900, 2015: 51700, 2016: 52400, 2017: 53500, 2018: 54700, 2019: 55900, 2020: 57200, 2021: 58500, 2022: 59200, 2023: 60900, 2024: 63100, 2025: 65500}
LUMP = {2008: 44500, 2009: 46000, 2010: 46000, 2011: 46000, 2012: 46000}
# far from the pension age, and from the 5th (from 2023 the 7th) year before it
OLD_AGE = {2013: [27600, 27600], 2014: [28100, 28100], 2015: [28600, 28600], 2016: [28900, 28900], 2017: [29600, 29600], 2018: [5100, 46000], 2019: [5200, 48000], 2020: [5300, 50200], 2021: [5400, 52400],
           2022: [5500, 54200], 2023: [8800, 56900], 2024: [9100, 58900], 2025: [9400, 61200]}


def main():
    i = info("PENINDB1")
    A = {"retrieved": datetime.date.today().isoformat(), "years": [int(YEARS[0]), int(YEARS[-1])], "terms": ["https://www.dst.dk/en/presse/kildeangivelse"], "ages_from": list(AGES.values()),
         "tables": {"PENINDB1": {"title": i["text"], "updated": i["updated"][:10], "used_for": "how many pay in, and how much", "address": "https://www.statbank.dk/PENINDB1"}},
         "limits": {"instalments": INSTALMENTS, "lump_sum": LUMP, "old_age_savings": OLD_AGE}, "paying": {}}
    for r in data("PENINDB1", **{"OMRÅDE": "000", "ENHED": ["123", "126"], "KOEN": ["M", "K"], "ALDER1": list(AGES), "PENTYP": ["21", "22"], "Tid": YEARS}):
        cell = A["paying"].setdefault({"21": "employer", "22": "private"}[r["PENTYP"]], {}).setdefault(r["TID"], {}).setdefault({"M": "1", "K": "2"}[r["KOEN"]], [[None, None] for _ in AGES])
        cell[list(AGES).index(r["ALDER1"])][r["ENHED"] == "126"] = int(r["n"])
    assert all(v and v > 0 for k in A["paying"].values() for y in k.values() for s in y.values() for c in s for v in c)
    with open(os.path.join(HERE, "contributions.json"), "w", encoding="utf-8") as fh:
        json.dump(A, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    for y in ("2008", "2013", "2025"):
        print(y, {k: sum(c[0] for s in A["paying"][k][y].values() for c in s) for k in A["paying"]})


if __name__ == "__main__":
    main()
