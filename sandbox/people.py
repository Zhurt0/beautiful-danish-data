"""Three people of the full version of Datamark, followed from register to register, for the page (data/people.json).

Reads the published files in sandbox/out and nothing else. It draws no random number: the same files give the same three
people. Nothing in sandbox/out is written. About a minute.

    python3 sandbox/people.py                # writes data/people.json
    python3 sandbox/check_people.py          # after build.py: every value on the page against the CSV files

WHO IS CHOSEN. Each of the three must be typical, not odd. A story has conditions; among everyone who meets them, each
measure is turned into a rank between 0 and 1, and the person whose ranks lie closest to one half is taken (the sum of the
squared distances; a tie goes to the lower person number). The conditions, in the order they are counted:

THE CHILD (born in the data, traced to the parents)
  1. Born in 2009. Income files start in 2008, so the parents' wages the year before the birth are in the files, and a
     child of 2009 sits the exams of grade 9 in the school year 2024/2025, the last one in UDFK. (Children of 2008 have
     no year before the birth in IND; children of 2010 have no grades yet.)
  2. MOR_ID and FAR_ID are both filled, both parents are in every BEF file from 200712 to 202512, and the child is in
     every file from 200912.
  3. The child lives with both parents at the end of the birth year (FM_MARK 1).
  4. It is the first child of both: nobody in BEF with the same mother or the same father was born on or before that day.
  5. Both parents have wages (LOENMV_13 above 0) in 2008.
  6. The child has a grade in a fixed exam in UDFK and a row in UDDA202509.
  Measures: the mother's age at the birth, her wages in 2008, the father's wages in 2008.

THE GRADUATE (finishes an education, is unemployed, then has a job)
  1. HFAUDD in UDDA changes, in a year g from 2010 to 2019, to a vocational or higher education (levels H30 to H70 of
     hfaudd_levels.csv) dated in g, which is also ERHAUDD.
  2. No education is in progress (UDD empty) in UDDA of g or any later year.
  3. A student the year before: SOCIO13 in AKM is 310 in g - 1.
  4. BFL has no row for the person in g: nobody pays wages in the year of the degree.
  5. A job follows: after the degree there is a first month with pay in BFL, followed by pay in at least twelve months
     in a row, and it starts in 2021 or earlier, so that at least four more years of income are in the files.
  6. The whole spell is unemployment: ARLEDGR_BRUTTO in IDAP is above 0 in every year from g to the year before the job.
  Measures: the months without pay from the month after the degree to the job, the wages in the first year of the job,
  the age at the end of g (ALDER in BEF).
  What the data do not carry: a job that starts in the middle of a year. In these files a job after such a spell starts on
  1 January, so a spell is 6, 18, 30 ... months long (other new jobs do start inside a year). And somebody who is paid in the spring of g, has no pay in the
  autumn and is paid again from January is back at the SAME workplace (a job cut short by the rule for November), which
  is not finding a job; condition 4 leaves these out.

THE PENSIONER (works, retires, draws pensions)
  1. SOCIO13 in AKM is an employee (131 to 139) in every year from 2008 to r - 1 and old-age pension (322) in every year
     from r to 2025, with r from 2015 to 2021, so that PENSFORM (from 2014) has a year before and four or more after.
  2. No wages after r: LOENMV_13 is 0 in every later year.
  3. RAS agrees: the main status is an employee (131 to 136) in November of r - 1 and old-age pension (414) in every
     November from r + 1 to 2024.
  Measures: the age at the end of r, the wages in r - 1, the public pension (OFFPENS_EFTERLON_13) and the private pension
  (PRIVAT_PENSION_13) in r + 1.

THE TIMELINE of a person holds only changes: a row is one variable of one register, the year (the file) or the date at
which it has a new value, and the value before and after. A "date" comes from a date variable of the same register
(BOP_VFRA, CIV_VFRA, HF_VFRA, IG_VFRA, the job dates in BFL, EKSD, DODDATO). Every row and every fact carries its source
("src"), which check_people.py reads again from the CSV files with code of its own.

THE MEANING OF A CODE is the wording of the note in sandbox/out/variables.csv; MEANS below repeats it, and the run stops
if a phrase is no longer in the note."""
import csv, json, re, sys, time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
DEST = HERE.parent / "data" / "people.json"
FIRST, LAST = 2008, 2025
CHILD_BORN = 2009
GRAD_YEARS, GRAD_JOB_BY, GRAD_RUN = (2010, 2019), 2021, 12
GRAD_LEVELS = ("H30", "H40", "H50", "H60", "H70")
RETIRE_YEARS = (2015, 2021)
EMPLOYEE_AKM = ("131", "132", "133", "134", "135", "139")
EMPLOYEE_RAS = ("131", "132", "133", "134", "135", "136")

# code -> plain meaning, and the phrases of the note in variables.csv that say so
MEANS = {
    ("AKM", "SOCIO13"): ({"114": "self-employed", "131": "employee", "132": "employee", "133": "employee", "134": "employee", "135": "employee", "139": "employee",
                          "210": "unemployed for more than half the year", "220": "sickness or leave", "310": "in education", "321": "disability pension",
                          "322": "old-age pension", "323": "early retirement", "330": "cash benefits", "410": "other", "420": "child under 15"},
                         ["114 self-employed", "131 to 135 employee by skill level", "139 level unknown", "210 unemployed for more than half the year", "220 sickness or leave",
                          "310 in education", "321 disability pension", "322 old-age pension", "323 early retirement", "330 cash benefits", "410 other", "420 child under 15"]),
    ("AKM", "BESKST13"): ({"01": "self-employed", "04": "employee", "07": "pensioner", "08": "other", "09": "early retirement", "10": "unemployed for at least half the year",
                           "11": "recipient of sickness, leave or other benefits", "12": "cash benefits"},
                          ["01 self-employed", "04 employee", "07 pensioner", "08 other", "09 early retirement", "10 unemployed for at least half the year",
                           "11 recipient of sickness, leave or other benefits", "12 cash benefits"]),
    ("RAS", "SOC_STATUS_KODE"): ({"110": "self-employed", "131": "employee", "132": "employee", "133": "employee", "134": "employee", "135": "employee", "136": "employee",
                                  "200": "unemployed", "316": "maternity or sickness absence from unemployment", "317": "maternity or sickness absence from unemployment",
                                  "318": "cash benefits", "411": "disability pension", "412": "early retirement", "414": "old-age pension", "511": "in education",
                                  "512": "child under 16", "513": "outside the labour force, other"},
                                 ["110 self-employed", "131 to 135 employee by skill level, 136 level unknown", "200 unemployed", "316 and 317 maternity and sickness absence from unemployment",
                                  "318 cash benefits", "411 disability pension", "412 early retirement", "414 old-age pension", "511 in education", "512 children under 16",
                                  "513 others outside the labour force"]),
    ("BEF", "CIVST"): ({"U": "never married", "G": "married", "F": "divorced", "E": "widowed"}, ["U never married, G married, F divorced, E widowed"]),
    ("BEF", "FM_MARK"): ({"1": "lives with both parents", "2": "lives with the mother, who has a new partner", "3": "lives with a single mother",
                          "4": "lives with the father, who has a new partner", "5": "lives with a single father", "6": "does not live with a parent"},
                         ["1 lives with both parents, 2 with the mother who has a new partner, 3 with a single mother, 4 with the father who has a new partner, 5 with a single father",
                          "6 for everyone who does not live with a parent"]),
    ("IDAN", "TYPE_2008"): ({"H": "main job in November", "B": "second job in November", "E": "job that did not cover November", "S": "self-employed"},
                            ["H main job in November, B second job in November, E job that did not cover November, S self-employed"]),
    ("FIRM", "JUR_VIRK_FORM"): ({"10": "sole proprietorship", "30": "partnership", "60": "public limited company (A/S)", "80": "private limited company (ApS)",
                                 "110": "association", "130": "co-operative", "250": "municipality", "280": "other"},
                                ["10 sole proprietorship, 30 partnership, 60 public limited company (A/S), 80 private limited company (ApS), 110 association, 130 co-operative, 250 municipality, 280 other"]),
    ("PENSFORM", "SSKTYPKOD"): ({"A": "ATP", "D": "LD (Lønmodtagernes Dyrtidsfond)", "K": "pension fund", "L": "insurance company", "P": "bank"},
                                ["A ATP; D Lønmodtagernes Dyrtidsfond", "Here only A, D, K, L and P, for the published table's ATP, LD, pension funds, insurance companies and banks"]),
}
# FAMILIE_TYPE has other codes from BEF201512 on
FAMILIE_NOTE = "Up to 2014: 1 married couple, 3 couple with a joint child, 4 other couple living together, 5 single. From BEF201512: 7 married couple, 3, 4, 9 single, 10 child under 18 not living with a parent."
FAMILIE = {False: {"1": "married couple", "3": "couple with a joint child", "4": "other couple living together", "5": "single"},
           True: {"7": "married couple", "3": "couple with a joint child", "4": "other couple living together", "9": "single", "10": "child under 18 not living with a parent"}}
# what a variable is, in plain words
WHAT = {
    ("BEF", "KOM"): "Municipality of residence",
    ("BEF", "CIVST"): "Marital status",
    ("BEF", "FAMILIE_TYPE"): "Family type",
    ("BEF", "ANTPERSF"): "People in the family",
    ("BEF", "MOR_ID"): "Person number of the mother",
    ("BEF", "FAR_ID"): "Person number of the father",
    ("BEF", "FM_MARK"): "Which parents a child lives with",
    ("IND", "LOENMV_13"): "Wages in the year, kroner",
    ("IND", "DAGPENGE_KONTANT_13"): "Unemployment, cash, sickness and leave benefits in the year, kroner",
    ("IND", "OFFPENS_EFTERLON_13"): "Public pensions and early retirement pay in the year, kroner",
    ("IND", "PRIVAT_PENSION_13"): "Private and labour-market pensions paid out in the year, kroner",
    ("IND", "STIP"): "Student grants in the year, kroner",
    ("IND", "DISPON_13"): "Disposable income in the year, kroner",
    ("AKM", "SOCIO13"): "Main status in the year",
    ("AKM", "BESKST13"): "Main source of income in the year",
    ("RAS", "SOC_STATUS_KODE"): "Status at the end of November",
    ("IDAP", "ARLEDGR_BRUTTO"): "Share of the year unemployed, in thousandths",
    ("UDDA", "HFAUDD"): "Highest completed education",
    ("UDDA", "UDD"): "Education in progress",
    ("LMDB", "EKSD"): "First prescription redeemed",
    ("UDFK", "KLTRIN"): "First rows in the grades file, by class year",
    ("UDFK", "GRUNDSKOLEKARAKTER"): "Mean grade in the fixed exams of grade 9",
    ("BFL", "AJO_JOB_START_DATO"): "First day with pay",
    ("BFL", "AJO_JOB_SLUT_DATO"): "Last day with pay",
    ("IDAN", "ARBNR"): "Workplace of the main job in November",
    ("IDAS", "KOM"): "Municipality of the workplace",
    ("IDAS", "ANTNOV"): "Employees with their main job at the workplace in November",
    ("FIRM", "JUR_VIRK_FORM"): "Legal form of the firm",
    ("FIRM", "GF_ANSATTE"): "Employees of the firm in November",
    ("PENSFORM", "SSKTYPKOD"): "Who holds the pension schemes, by type of company",
    ("PENSFORM", "PF_FORMUE"): "Pension wealth before tax, all schemes together, kroner",
    ("PENSFORM", "PF_KTRAKNR_DST"): "Contract number of the scheme at the insurance company, pension fund or bank",
    ("DOD", "DODDATO"): "Date of death",
}
ORDER = {"UDFK": "06-01", "UDDA": "09-30", "RAS": "11-30", "IDAN": "11-30", "IDAS": "11-30", "FIRM": "11-30"}   # where a yearly file sorts within its year; the rest on 31 December


def files(reg):
    """The files of a register, oldest first, with the year in the name."""
    out = []
    for f in sorted(OUT.glob(f"{reg}*.csv")):
        m = re.fullmatch(reg + r"(\d{4})\d{0,2}", f.stem)
        if m and not f.name.startswith("."):
            out.append((int(m.group(1)), f))
    return out


def read(reg, cols=None, keep=None):
    """A register as one table with the file's year and name. `keep`: only these person numbers."""
    parts = []
    for y, f in files(reg):
        d = pd.read_csv(f, dtype=str, usecols=cols, keep_default_na=False)
        if keep is not None:
            d = d[d["PNR"].isin(keep)]
        parts.append(d.assign(year=y, file=f.stem))
    return pd.concat(parts, ignore_index=True)


def middle(df, measures):
    """Everyone who fits, the one closest to the middle first."""
    n = len(df)
    d = sum(((df[m].rank(method="average") - 0.5) / n - 0.5) ** 2 for m in measures)
    return df.assign(distance=d).rename_axis("PNR").reset_index().sort_values(["distance", "PNR"]).set_index("PNR")


def measures(df, cols, units):
    """The chosen person's value, the median of all who fit and the rank, for each measure."""
    best = df.iloc[0]
    return [{"name": c, "unit": u, "value": round(float(best[c]), 1), "median": round(float(df[c].median()), 1),
             "rank": int(df[c].rank(method="average").iloc[0] + 0.5), "of": len(df)} for c, u in zip(cols, units)]


def check_meanings():
    notes = {(r["register"], r["variable"]): r["in_the_sandbox"] for r in csv.DictReader(open(OUT / "variables.csv", encoding="utf-8"))}
    for key, (_, phrases) in MEANS.items():
        for p in phrases:
            assert p in notes[key], f"variables.csv no longer says '{p}' for {key}"
    assert notes["BEF", "FAMILIE_TYPE"] == FAMILIE_NOTE, "the note of FAMILIE_TYPE changed"


def whole_years(born, on):
    return int(on[:4]) - int(born[:4]) - (on[5:] < born[5:])


def main():
    t0 = time.time()
    check_meanings()
    kom = {r["KOM"]: r["name"] for r in csv.DictReader(open(OUT / "kom.csv", encoding="utf-8"))}
    edu = {r["HFAUDD"]: r for r in csv.DictReader(open(OUT / "hfaudd_levels.csv", encoding="utf-8"))}

    def say(*a):
        print(f"[{time.time() - t0:5.1f}s]", *a, flush=True)

    # ---------- the registers the rules need ----------
    bef = read("BEF")
    ind = read("IND", ["PNR", "LOENMV_13", "OFF_OVERFORSEL_13", "PRIVAT_PENSION_13", "DISPON_13", "DAGPENGE_KONTANT_13", "OFFPENS_EFTERLON_13", "STIP"])
    akm = read("AKM", ["PNR", "SOCIO13", "BESKST13"])
    ras = read("RAS", ["PNR", "PRIMAER_STATUS_KODE", "SOC_STATUS_KODE"])
    ras = ras[ras["PRIMAER_STATUS_KODE"] == "1"]
    idap = read("IDAP", ["PNR", "ARLEDGR_BRUTTO"])
    udda = read("UDDA")
    udfk = pd.read_csv(OUT / "UDFK202607.csv", dtype=str, keep_default_na=False)
    dod = pd.read_csv(OUT / "DOD2025.csv", dtype=str, keep_default_na=False)
    say("read BEF, IND, AKM, RAS, IDAP, UDDA, UDFK, DOD")
    assert not ras.duplicated(["PNR", "year"]).any() and not akm.duplicated(["PNR", "year"]).any()
    years_bef = sorted(bef["year"].unique())
    assert years_bef == list(range(FIRST - 1, LAST + 1))
    person = bef.sort_values("year").drop_duplicates("PNR").set_index("PNR")     # the first row of everyone
    in_bef = bef.groupby("PNR")["year"].agg(["min", "count"])
    socio = akm.pivot(index="PNR", columns="year", values="SOCIO13")
    wage = ind.assign(v=ind["LOENMV_13"].astype(int)).pivot(index="PNR", columns="year", values="v")
    rstat = ras.pivot(index="PNR", columns="year", values="SOC_STATUS_KODE")
    unemp = idap.assign(v=idap["ARLEDGR_BRUTTO"].astype(int)).pivot(index="PNR", columns="year", values="v")
    people = []

    # ---------- the child ----------
    b = CHILD_BORN
    funnel = []
    k = person[(person["FOED_DAG"].str[:4] == str(b)) & (person["year"] == b)]
    funnel.append([f"born in {b}", len(k)])
    always = set(in_bef.index[(in_bef["min"] == FIRST - 1) & (in_bef["count"] == len(years_bef))])
    k = k[k["MOR_ID"].isin(always) & k["FAR_ID"].isin(always) & (in_bef.loc[k.index, "count"] == LAST - b + 1)]
    funnel.append(["both parents in every BEF file, the child in every file from the birth", len(k)])
    k = k[k["FM_MARK"] == "1"]
    funnel.append(["lives with both parents at the end of the birth year", len(k)])
    eldest_m = person[person["MOR_ID"] != ""].groupby("MOR_ID")["FOED_DAG"].min()
    eldest_f = person[person["FAR_ID"] != ""].groupby("FAR_ID")["FOED_DAG"].min()
    same_day = person.groupby(["MOR_ID", "FOED_DAG"]).size()
    same_day_f = person.groupby(["FAR_ID", "FOED_DAG"]).size()
    k = k[(eldest_m.loc[k["MOR_ID"]].values == k["FOED_DAG"].values) & (eldest_f.loc[k["FAR_ID"]].values == k["FOED_DAG"].values)]
    k = k[[same_day[m, d] == 1 and same_day_f[f, d] == 1 for m, f, d in zip(k["MOR_ID"], k["FAR_ID"], k["FOED_DAG"])]]
    funnel.append(["the first child of both parents", len(k)])
    k = k[(wage.reindex(k["MOR_ID"])[b - 1].fillna(0).values > 0) & (wage.reindex(k["FAR_ID"])[b - 1].fillna(0).values > 0)]
    funnel.append([f"both parents have wages in {b - 1}", len(k)])
    fixed = udfk[(udfk["PROEVEFORM"] == "Bundne prøvefag") & (udfk["GRUNDSKOLEKARAKTER"] != "")]
    k = k[k.index.isin(set(fixed["PNR"])) & k.index.isin(set(udda.loc[udda["year"] == LAST, "PNR"]))]
    funnel.append([f"a grade in a fixed exam in UDFK and a row in UDDA{LAST}09", len(k)])
    k = k.assign(mother_age=[(pd.Timestamp(d) - pd.Timestamp(person.at[m, "FOED_DAG"])).days / 365.25 for d, m in zip(k["FOED_DAG"], k["MOR_ID"])],
                 mother_wages=wage.loc[k["MOR_ID"], b - 1].values.astype(float), father_wages=wage.loc[k["FAR_ID"], b - 1].values.astype(float))
    k = middle(k, ["mother_age", "mother_wages", "father_wages"])
    child, mor, far = k.index[0], k.iloc[0]["MOR_ID"], k.iloc[0]["FAR_ID"]
    rule_child = {"fits": len(k), "funnel": funnel, "measures": measures(k, ["mother_age", "mother_wages", "father_wages"], ["years", "kroner", "kroner"])}
    say("the child:", child, "mother", mor, "father", far, funnel)

    # ---------- the pensioner ----------
    cand = []
    for r in range(RETIRE_YEARS[0], RETIRE_YEARS[1] + 1):
        ok = socio[list(range(FIRST, r))].isin(EMPLOYEE_AKM).all(axis=1) & (socio[list(range(r, LAST + 1))] == "322").all(axis=1)
        cand += [(p, r) for p in socio.index[ok]]
    pe = pd.DataFrame(cand, columns=["PNR", "r"]).set_index("PNR")
    funnel = [[f"an employee in AKM in every year before a year from {RETIRE_YEARS[0]} to {RETIRE_YEARS[1]}, old-age pension from then on", len(pe)]]
    pe = pe[[bool((wage.loc[p, list(range(r + 1, LAST + 1))] == 0).all()) for p, r in pe["r"].items()]]
    funnel.append(["no wages in any later year", len(pe)])
    last_ras = max(y for y, _ in files("RAS"))
    pe = pe[[rstat.at[p, r - 1] in EMPLOYEE_RAS and bool((rstat.loc[p, list(range(r + 1, last_ras + 1))] == "414").all()) for p, r in pe["r"].items()]]
    funnel.append(["RAS: an employee the November before, old-age pension every November after the year", len(pe)])
    age = bef.set_index(["PNR", "year"])["ALDER"]
    offp = ind.assign(v=ind["OFFPENS_EFTERLON_13"].astype(int)).pivot(index="PNR", columns="year", values="v")
    priv = ind.assign(v=ind["PRIVAT_PENSION_13"].astype(int)).pivot(index="PNR", columns="year", values="v")
    pe = pe.assign(age=[float(age[p, r]) for p, r in pe["r"].items()], last_wages=[float(wage.at[p, r - 1]) for p, r in pe["r"].items()],
                   public_pension=[float(offp.at[p, r + 1]) for p, r in pe["r"].items()], private_pension=[float(priv.at[p, r + 1]) for p, r in pe["r"].items()])
    pe = middle(pe, ["age", "last_wages", "public_pension", "private_pension"])
    pens, r_year = pe.index[0], int(pe.iloc[0]["r"])
    rule_pens = {"fits": len(pe), "funnel": funnel, "measures": measures(pe, ["age", "last_wages", "public_pension", "private_pension"], ["years", "kroner", "kroner", "kroner"])}
    say("the pensioner:", pens, "retires", r_year, funnel)

    # ---------- the graduate ----------
    u = udda.sort_values(["PNR", "year"])
    u = u.assign(before=u.groupby("PNR")["HFAUDD"].shift(), year_before=u.groupby("PNR")["year"].shift())
    g = u[(u["HFAUDD"] != u["before"]) & (u["year_before"] == u["year"] - 1) & (u["HF_VFRA"].str[:4] == u["year"].astype(str)) & u["year"].between(*GRAD_YEARS)
          & u["HFAUDD"].map(lambda c: edu.get(c, {}).get("level")).isin(GRAD_LEVELS) & (u["ERHAUDD"] == u["HFAUDD"])]
    funnel = [[f"a vocational or higher education finished in {GRAD_YEARS[0]} to {GRAD_YEARS[1]}", len(g)]]
    studying = udda[udda["UDD"] != ""].groupby("PNR")["year"].max()
    g = g[studying.reindex(g["PNR"]).fillna(0).values < g["year"].values]
    assert not g["PNR"].duplicated().any()
    g = g.set_index("PNR")
    funnel.append(["no education in progress in that year or later", len(g)])
    g = g[[socio.at[p, y - 1] == "310" for p, y in g["year"].items()]]
    funnel.append(["a student the year before (AKM 310)", len(g)])
    chosen = {child, mor, far, pens}
    bfl = read("BFL", ["PNR", "AJO_ARBNR_SENR", "AJO_CVR_NR_FRA_PROD_JOB", "AJO_ARB_KOMKODE", "AJO_JOB_START_DATO", "AJO_JOB_SLUT_DATO", "AJO_SMALT_LOENBELOEB"], keep=set(g.index) | chosen)
    say("read BFL for", len(g), "candidates")
    bfl = bfl.assign(month=bfl["AJO_JOB_START_DATO"].str[:4].astype(int) * 12 + bfl["AJO_JOB_START_DATO"].str[5:7].astype(int) - 1)
    paid = bfl.groupby("PNR")["month"].agg(lambda s: sorted(set(s))).to_dict()
    spell = {}
    for p, row in g.iterrows():
        y, after = row["year"], row["year"] * 12 + int(row["HF_VFRA"][5:7])       # the month after the degree
        ms = paid.get(p, [])
        if any(y * 12 <= m < y * 12 + 12 for m in ms):
            continue                                                                # paid in the year of the degree
        later = [m for m in ms if m >= after]
        run = next((i for i in range(1, len(later)) if later[i] != later[i - 1] + 1), len(later))
        spell[p] = (later[0] - after if later else None, run, later[0] // 12 if later else None)
    g = g[g.index.isin(spell)]
    funnel.append(["no pay in BFL in the year of the degree", len(g)])
    g = g[[spell[p][0] is not None and spell[p][1] >= GRAD_RUN and spell[p][2] <= GRAD_JOB_BY for p in g.index]]
    g = g.assign(months=[float(spell[p][0]) for p in g.index], job_year=[spell[p][2] for p in g.index])
    funnel.append([f"then a job with pay in {GRAD_RUN} months in a row, starting by {GRAD_JOB_BY}", len(g)])
    g = g[[all(unemp.at[p, y] > 0 for y in range(gy, jy)) for p, gy, jy in zip(g.index, g["year"], g["job_year"])]]
    funnel.append(["registered as unemployed in IDAP in every year of the spell", len(g)])
    g = g.assign(first_wages=[float(wage.at[p, jy]) for p, jy in g["job_year"].items()], age=[float(age[p, y]) for p, y in g["year"].items()])
    g = middle(g, ["months", "first_wages", "age"])
    grad, g_year, j_year = g.index[0], int(g.iloc[0]["year"]), int(g.iloc[0]["job_year"])
    rule_grad = {"fits": len(g), "funnel": funnel, "measures": measures(g, ["months", "first_wages", "age"], ["months", "kroner", "years"]),
                 "months_seen": sorted({int(m) for m in g["months"]}), "job_starts_in_month": sorted({int(m) % 12 + 1 for m in (g["year"] * 12 + g["HF_VFRA"].str[5:7].astype(int) + g["months"])})}
    say("the graduate:", grad, "degree", g_year, "job", j_year, funnel)

    # ---------- the rows of the chosen people ----------
    spouse = next((v for v in bef.loc[bef["PNR"] == pens, "AEGTE_ID"] if v), "")
    chosen |= {grad, spouse} - {""}
    idan = read("IDAN", keep=chosen)
    pf = read("PENSFORM", keep=chosen)
    lmdb = read("LMDB", ["PNR", "EKSD", "ATC"], keep=chosen)
    idas, firm = read("IDAS"), read("FIRM")
    say("read IDAN, PENSFORM, LMDB, IDAS, FIRM")
    one = {}                                                                      # (register, person, year) -> the row, for registers with one row per person and year
    for reg, d in (("BEF", bef), ("IND", read("IND", keep=chosen)), ("AKM", read("AKM", keep=chosen)), ("RAS", read("RAS", keep=chosen)), ("IDAP", read("IDAP", keep=chosen)), ("UDDA", udda)):
        d = d[d["PNR"].isin(chosen)]
        if reg == "RAS":
            d = d[d["PRIMAER_STATUS_KODE"] == "1"]
        for rec in d.to_dict("records"):
            one[reg, rec["PNR"], rec["year"]] = rec
    years_of = {reg: [y for y, _ in files(reg)] for reg in ("BEF", "IND", "AKM", "RAS", "IDAP", "UDDA", "IDAN", "IDAS", "FIRM", "PENSFORM", "BFL")}

    def src(file, var, where, op="value"):
        return {"files": [file] if isinstance(file, str) else list(file), "where": where, "var": var, "op": op}

    def get(reg, p, y, var):
        """(value, source) of a variable in the file of a year; the value is None when the person has no row."""
        rec = one.get((reg, p, y))
        where = {"PNR": p, "PRIMAER_STATUS_KODE": "1"} if reg == "RAS" else {"PNR": p}
        name = rec["file"] if rec else next(f.stem for yy, f in files(reg) if yy == y)
        return (rec[var] if rec else None), src(name, var, where)

    def means(reg, var, v, y=None):
        if v in (None, ""):
            return ""
        if (reg, var) in MEANS:
            return MEANS[reg, var][0][v]
        if (reg, var) == ("BEF", "FAMILIE_TYPE"):
            return FAMILIE[y >= 2015][v]
        if var in ("KOM", "AJO_ARB_KOMKODE"):
            return kom[v]
        if var in ("HFAUDD", "UDD"):
            return edu[v]["title"]
        return ""

    def at_of(reg, y):
        return f"{y}-{ORDER.get(reg, '12-31')}"

    def line(T, who, reg, var, when, at, old, new, old_src=None, new_src=None, old_year=None, new_year=None, kind="code", note=None, old_means=None, new_means=None, from_when=None):
        """One row of a timeline. old / new are the values as the files hold them; None means the person has no row there."""
        row = {"when": when, "at": at, "who": [who] if isinstance(who, str) else who, "register": reg, "variable": var, "kind": kind,
               "from": old, "to": new, "what": WHAT[reg, var],
               "from_means": means(reg, var, old, old_year) if old_means is None else old_means,
               "to_means": means(reg, var, new, new_year) if new_means is None else new_means}
        if var in ("HFAUDD", "UDD"):
            row["from_level"], row["to_level"] = (edu[v]["level_name"] if v else "" for v in (old, new))
        if from_when:
            row["from_when"] = from_when
        if note is None and var == "FAMILIE_TYPE" and row["from_means"] and row["from_means"] == row["to_means"]:   # the codes of 2015
            note = {"key": "same_meaning"}
        if note:
            row["note"] = note
        row["from_src"], row["to_src"] = old_src, new_src
        T.append(row)

    def changes(T, who, p, reg, var, years, date_var=None, first=False, kind="code"):
        """A row for every year in which the variable has another value than the year before. `first`: also the first row."""
        prev = None
        for y in years:
            v, s = get(reg, p, y, var)
            if v is None:
                prev = None
                continue
            if prev is not None and v != prev[0] or prev is None and first and not any((reg, p, yy) in one for yy in years_of[reg] if yy < y):
                when, at = str(y), at_of(reg, y)
                d = one[reg, p, y].get(date_var, "") if date_var else ""
                if d[:4] == str(y):
                    when = at = d
                line(T, who, reg, var, when, at, prev[0] if prev else None, v, prev[1] if prev else None, s, (prev[2] if prev else None), y, kind=kind)
            prev = (v, s, y)

    def amount(T, who, p, reg, var, y0, y1):
        (a, sa), (b_, sb) = get(reg, p, y0, var), get(reg, p, y1, var)
        line(T, who, reg, var, str(y1), at_of(reg, y1), a, b_, sa, sb, kind="amount", from_when=None if y0 == y1 - 1 else str(y0))

    def merge(T):
        """Rows that say the same of two people become one row."""
        out = []
        for row in T:
            twin = next((o for o in out if all(o[c] == row[c] for c in ("when", "register", "variable", "from", "to"))), None)
            if twin and twin["who"] != row["who"]:
                twin["who"] += row["who"]
                twin["from_src"], twin["to_src"] = [twin["from_src"], row["from_src"]], [twin["to_src"], row["to_src"]]
            else:
                out.append(row)
        return out

    def finish(T):
        T = sorted(T, key=lambda r: r["at"])       # stable: rows of one day stay in the order they were written
        for r in T:
            del r["at"]
        return T

    def fact(value, source=None, how=None):
        return {"value": value, **({"src": source} if source else {}), **({"how": how} if how else {})}

    def num(reg, p, y, var):
        v, s = get(reg, p, y, var)
        return fact(int(v), s)

    def bfl_spans(p):
        """The person's jobs in BFL as spells of one workplace within a year: (first day, last day, workplace, firm, municipality, file)."""
        d = bfl[bfl["PNR"] == p]
        out = []
        for (f, a), x in d.groupby(["file", "AJO_ARBNR_SENR"]):
            out.append({"first": x["AJO_JOB_START_DATO"].min(), "last": x["AJO_JOB_SLUT_DATO"].max(), "ARBNR": a, "CVRNR": x["AJO_CVR_NR_FRA_PROD_JOB"].iloc[0],
                        "KOM": x["AJO_ARB_KOMKODE"].iloc[0], "file": f})
        return sorted(out, key=lambda s: s["first"])

    def months_between(a, b_):
        """Whole calendar months after the month of day a and before the month of day b."""
        return (int(b_[:4]) * 12 + int(b_[5:7])) - (int(a[:4]) * 12 + int(a[5:7])) - 1

    bef_years = years_of["BEF"]

    # ---------- the child: facts and timeline ----------
    c0 = one["BEF", child, b]
    T = []
    parents_T = {}
    for who, p in (("mother", mor), ("father", far)):
        t = []
        changes(t, who, p, "BEF", "KOM", bef_years, date_var="BOP_VFRA")
        changes(t, who, p, "BEF", "CIVST", bef_years, date_var="CIV_VFRA")
        changes(t, who, p, "BEF", "FAMILIE_TYPE", bef_years)
        changes(t, who, p, "BEF", "ANTPERSF", bef_years, kind="count")
        parents_T[who] = t
    T += parents_T["mother"] + parents_T["father"]
    for var in ("MOR_ID", "FAR_ID", "FM_MARK"):
        v, s = get("BEF", child, b, var)
        line(T, "child", "BEF", var, c0["FOED_DAG"], c0["FOED_DAG"], None, v, None, s, new_year=b, kind="id" if var != "FM_MARK" else "code")
    changes(T, "child", child, "BEF", "FM_MARK", bef_years)
    changes(T, "child", child, "BEF", "KOM", bef_years, date_var="BOP_VFRA")
    back = {}
    for who, p in (("mother", mor), ("father", far)):
        amount(T, who, p, "IND", "LOENMV_13", b - 1, b)
        back[who] = next((y for y in range(b + 1, b + 6) if wage.at[p, y] >= wage.at[p, b - 1]), None)
        if back[who]:
            amount(T, who, p, "IND", "LOENMV_13", back[who] - 1, back[who])
        changes(T, who, p, "AKM", "SOCIO13", range(b - 1, b + 4))
    amount(T, "mother", mor, "IND", "DAGPENGE_KONTANT_13", b - 1, b)
    rx = lmdb[lmdb["PNR"] == child].sort_values("EKSD")
    if len(rx):
        f0 = rx.iloc[0]
        line(T, "child", "LMDB", "EKSD", f0["EKSD"], f0["EKSD"], None, f0["EKSD"], None, src([f.stem for _, f in files("LMDB")], "EKSD", {"PNR": child}, "min"), kind="date",
             note={"key": "rx", "atc": f0["ATC"], "n": len(rx), "src": {"n": src([f.stem for _, f in files("LMDB")], "EKSD", {"PNR": child}, "count"),
                                                                    "atc": src(f0["file"], "ATC", {"PNR": child, "EKSD": f0["EKSD"]}, "first")}})
    spans = bfl_spans(child)
    if spans:
        s0 = spans[0]
        line(T, "child", "BFL", "AJO_JOB_START_DATO", s0["first"], s0["first"], None, s0["first"], None, src([f.stem for _, f in files("BFL")], "AJO_JOB_START_DATO", {"PNR": child}, "min"), kind="date",
             note={"key": "first_pay", "ARBNR": s0["ARBNR"], "KOM": s0["KOM"], "kom_name": kom[s0["KOM"]],
                   "src": {"ARBNR": src(s0["file"], "AJO_ARBNR_SENR", {"PNR": child, "AJO_JOB_START_DATO": s0["first"]}), "KOM": src(s0["file"], "AJO_ARB_KOMKODE", {"PNR": child, "AJO_JOB_START_DATO": s0["first"]})}})
    changes(T, "child", child, "AKM", "SOCIO13", years_of["AKM"])
    first_ind = min((y for y in years_of["IND"] if ("IND", child, y) in one), default=None)
    if first_ind:
        v, s = get("IND", child, first_ind, "LOENMV_13")
        line(T, "child", "IND", "LOENMV_13", str(first_ind), at_of("IND", first_ind), None, v, None, s, kind="amount")
    cg = udfk[udfk["PNR"] == child]
    grade9 = cg[(cg["PROEVEFORM"] == "Bundne prøvefag") & (cg["GRUNDSKOLEKARAKTER"] != "") & (cg["KLTRIN"] == "09")]
    assert grade9["SKOLEAAR"].nunique() == 1
    sy9 = grade9["SKOLEAAR"].iloc[0]
    gpa = round(grade9["GRUNDSKOLEKARAKTER"].astype(int).mean() + 1e-9, 1)
    where9 = {"PNR": child, "SKOLEAAR": sy9, "KLTRIN": "09", "PROEVEFORM": "Bundne prøvefag"}
    sy_first = cg["SKOLEAAR"].min()
    first_rows = cg[cg["SKOLEAAR"] == sy_first]
    if sy_first != sy9:
        assert first_rows["KLTRIN"].nunique() == 1
        line(T, "child", "UDFK", "KLTRIN", sy_first, f"{sy_first[5:]}-{ORDER['UDFK']}", None, first_rows["KLTRIN"].iloc[0], None, src("UDFK202607", "KLTRIN", {"PNR": child, "SKOLEAAR": sy_first}, "set"), kind="code",
             note={"key": "grade_rows", "n": len(first_rows), "src": {"n": src("UDFK202607", "KLTRIN", {"PNR": child, "SKOLEAAR": sy_first}, "count")}})
    line(T, "child", "UDFK", "GRUNDSKOLEKARAKTER", sy9, f"{sy9[5:]}-{ORDER['UDFK']}", None, f"{gpa:.1f}", None, src("UDFK202607", "GRUNDSKOLEKARAKTER", where9, "mean1"), kind="mean",
         note={"key": "grades", "n": len(grade9), "rows": int((cg["SKOLEAAR"] == sy9).sum()),
               "src": {"n": src("UDFK202607", "GRUNDSKOLEKARAKTER", where9, "count"), "rows": src("UDFK202607", "KLTRIN", {"PNR": child, "SKOLEAAR": sy9}, "count")}})
    changes(T, "child", child, "UDDA", "HFAUDD", years_of["UDDA"], date_var="HF_VFRA", first=True)
    cu = one["UDDA", child, LAST]
    if cu["UDD"]:
        line(T, "child", "UDDA", "UDD", cu["IG_VFRA"], cu["IG_VFRA"], None, cu["UDD"], None, get("UDDA", child, LAST, "UDD")[1], kind="code",
             note={"key": "institution", "IGINSTNR": cu["IGINSTNR"], "src": {"IGINSTNR": get("UDDA", child, LAST, "IGINSTNR")[1]}})
    T = finish(merge(T))
    m0, f0_ = one["BEF", mor, b - 1], one["BEF", far, b - 1]
    path = [one["BEF", mor, FIRST - 1]["KOM"]] + [one["BEF", mor, y]["KOM"] for y in range(FIRST, b + 1) if one["BEF", mor, y]["KOM"] != one["BEF", mor, y - 1]["KOM"]]
    sibs = person[(person["MOR_ID"] == mor) & (person.index != child)]
    leaves = next((y for y in range(b + 1, LAST + 1) if one["BEF", child, y]["FM_MARK"] != "1"), None)
    assert c0["BOP_VFRA"] == c0["FOED_DAG"], "the child moved between the birth and 31 December: KOM is not the place of birth"
    facts = {
        "sex": fact(int(c0["KOEN"]), get("BEF", child, b, "KOEN")[1]),
        "born": fact(c0["FOED_DAG"], get("BEF", child, b, "FOED_DAG")[1]),
        "kom_birth": fact(c0["KOM"], get("BEF", child, b, "KOM")[1]), "kom_birth_name": fact(kom[c0["KOM"]], how="kom.csv"),
        "mother": fact(mor, get("BEF", child, b, "MOR_ID")[1]), "father": fact(far, get("BEF", child, b, "FAR_ID")[1]),
        "mother_born": fact(m0["FOED_DAG"], get("BEF", mor, b - 1, "FOED_DAG")[1]), "father_born": fact(f0_["FOED_DAG"], get("BEF", far, b - 1, "FOED_DAG")[1]),
        "mother_age": fact(whole_years(m0["FOED_DAG"], c0["FOED_DAG"]), how="whole years from mother_born to born"),
        "father_age": fact(whole_years(f0_["FOED_DAG"], c0["FOED_DAG"]), how="whole years from father_born to born"),
        "family_type_before": fact(m0["FAMILIE_TYPE"], get("BEF", mor, b - 1, "FAMILIE_TYPE")[1]), "family_type_before_means": fact(means("BEF", "FAMILIE_TYPE", m0["FAMILIE_TYPE"], b - 1), how="variables.csv"),
        "parents_from": fact(FIRST - 1, how="the first BEF file"),
        "year_before": fact(b - 1, how="born - 1"), "birth_year": fact(b, how="born"),
        "path": fact(path, src([f"BEF{y}12" for y in range(FIRST - 1, b + 1)], "KOM", {"PNR": mor}, "changes")), "path_names": fact([kom[c] for c in path], how="kom.csv"),
        "together_before": fact(all(one["BEF", far, y]["FAMILIE_ID"] == one["BEF", mor, y]["FAMILIE_ID"] for y in range(FIRST - 1, b + 1)), how="the parents share FAMILIE_ID in every BEF file up to the birth year"),
        "mother_wages_before": num("IND", mor, b - 1, "LOENMV_13"), "mother_wages_birth": num("IND", mor, b, "LOENMV_13"),
        "father_wages_before": num("IND", far, b - 1, "LOENMV_13"), "father_wages_birth": num("IND", far, b, "LOENMV_13"),
        "mother_back": fact(back["mother"], how="the first of the five years after the birth in which the mother's LOENMV_13 is at least that of the year before the birth; null if none"),
        "siblings": fact(len(sibs), src([f"BEF{y}12" for y in bef_years], "PNR", {"MOR_ID": mor}, "distinct less one")),
        "last_sibling": fact(int(sibs["FOED_DAG"].max()[:4]) if len(sibs) else None, how="birth year of the youngest other child of the mother"),
        "leaves_both": fact(leaves, how="the first year in which FM_MARK of the child is not 1; null if none"),
        "fm_then": fact(one["BEF", child, leaves]["FM_MARK"] if leaves else None, get("BEF", child, leaves, "FM_MARK")[1] if leaves else None),
        "fm_then_means": fact(means("BEF", "FM_MARK", one["BEF", child, leaves]["FM_MARK"]) if leaves else None, how="variables.csv"),
        "parents_civst_then": fact(one["BEF", mor, leaves]["CIVST"] if leaves else None, get("BEF", mor, leaves, "CIVST")[1] if leaves else None),
        "parents_civ_date": fact(one["BEF", mor, leaves]["CIV_VFRA"] if leaves else None, get("BEF", mor, leaves, "CIV_VFRA")[1] if leaves else None),
        "first_prescription": fact(rx.iloc[0]["EKSD"] if len(rx) else None, src([f.stem for _, f in files("LMDB")], "EKSD", {"PNR": child}, "min")),
        "prescriptions": fact(len(rx), src([f.stem for _, f in files("LMDB")], "EKSD", {"PNR": child}, "count")),
        "first_pay": fact(spans[0]["first"] if spans else None, src([f.stem for _, f in files("BFL")], "AJO_JOB_START_DATO", {"PNR": child}, "min")),
        "school_year": fact(sy9, how="SKOLEAAR of the fixed exams of grade 9"),
        "class_year": fact(grade9["KLTRIN"].iloc[0], src("UDFK202607", "KLTRIN", where9, "set")),
        "fixed_exams": fact(len(grade9), src("UDFK202607", "GRUNDSKOLEKARAKTER", where9, "count")),
        "mean_grade": fact(f"{gpa:.1f}", src("UDFK202607", "GRUNDSKOLEKARAKTER", where9, "mean1")),
        "school_done": fact(cu["HF_VFRA"], get("UDDA", child, LAST, "HF_VFRA")[1]),
        "school_code": fact(cu["HFAUDD"], get("UDDA", child, LAST, "HFAUDD")[1]), "school_title": fact(edu[cu["HFAUDD"]]["title"], how="hfaudd_levels.csv"),
        "next_code": fact(cu["UDD"] or None, get("UDDA", child, LAST, "UDD")[1]), "next_title": fact(edu[cu["UDD"]]["title"] if cu["UDD"] else None, how="hfaudd_levels.csv"),
        "next_start": fact(cu["IG_VFRA"] or None, get("UDDA", child, LAST, "IG_VFRA")[1]),
        "last_year": fact(LAST, how="the last BEF file"),
    }
    people.append({"key": "child", "label": "The child", "PNR": child, "relatives": [{"role": "mother", "PNR": mor}, {"role": "father", "PNR": far}],
                   "registers": sorted({r["register"] for r in T}, key=lambda x: [r["register"] for r in T].index(x)), "rule": rule_child, "facts": facts, "timeline": T})

    # ---------- the graduate ----------
    T = []
    g0 = one["UDDA", grad, g_year]
    changes(T, "graduate", grad, "UDDA", "HFAUDD", range(g_year - 1, g_year + 1), date_var="HF_VFRA")
    changes(T, "graduate", grad, "UDDA", "UDD", range(g_year - 1, g_year + 1))
    amount(T, "graduate", grad, "IND", "STIP", g_year - 1, g_year)
    amount(T, "graduate", grad, "IND", "DAGPENGE_KONTANT_13", g_year - 1, g_year)
    changes(T, "graduate", grad, "IDAP", "ARLEDGR_BRUTTO", range(g_year - 1, j_year + 1), kind="count")
    changes(T, "graduate", grad, "RAS", "SOC_STATUS_KODE", range(g_year - 1, j_year + 1))
    changes(T, "graduate", grad, "AKM", "SOCIO13", range(g_year - 1, LAST + 1))
    spans = bfl_spans(grad)
    job = next(s for s in spans if s["first"] > g0["HF_VFRA"])
    before = [s for s in spans if s["last"] < g0["HF_VFRA"]]
    gap = months_between(g0["HF_VFRA"], job["first"])
    all_bfl = [f.stem for _, f in files("BFL")]
    line(T, "graduate", "BFL", "AJO_JOB_START_DATO", job["first"], job["first"], None, job["first"], None, src(all_bfl, "AJO_JOB_START_DATO", {"PNR": grad}, f"min after {g0['HF_VFRA']}"), kind="date",
         note={"key": "gap", "months": gap, "last_before": before[-1]["last"] if before else None,
               "src": {"last_before": src(all_bfl, "AJO_JOB_SLUT_DATO", {"PNR": grad}, f"max before {g0['HF_VFRA']}")}})
    main_job = lambda y: next((r for r in idan[(idan["PNR"] == grad) & (idan["year"] == y) & (idan["TYPE_2008"] == "H")].to_dict("records")), None)
    j0 = main_job(j_year)
    assert j0 and j0["ARBNR"] == job["ARBNR"], "the main job in IDAN is not the job that starts in BFL"
    prev = None
    for y in [yy for yy in years_of["IDAN"] if yy >= j_year - 1]:
        r = main_job(y)
        s = src(f"IDAN{y}", "ARBNR", {"PNR": grad, "TYPE_2008": "H"})
        if y >= j_year and (r["ARBNR"] if r else None) != prev[0] and r:
            line(T, "graduate", "IDAN", "ARBNR", str(y), at_of("IDAN", y), prev[0], r["ARBNR"], prev[1], s, kind="id",
                 note={"key": "job", "CVRNR": r["CVRNR"], "LBNR": r["LBNR"], "days": int(r["ANSDAGE_2008"]), "since": prev[2] if prev[0] and prev[2] != y - 1 else None,
                       "src": {"CVRNR": src(f"IDAN{y}", "CVRNR", {"PNR": grad, "TYPE_2008": "H"}), "LBNR": src(f"IDAN{y}", "LBNR", {"PNR": grad, "TYPE_2008": "H"}),
                               "days": src(f"IDAN{y}", "ANSDAGE_2008", {"PNR": grad, "TYPE_2008": "H"})}},
                 from_when=str(prev[2]) if prev[0] and prev[2] != y - 1 else None)
        if r or prev is None:
            prev = (r["ARBNR"] if r else None, s, y)
    wp = idas[(idas["LBNR"] == j0["LBNR"]) & (idas["year"] == j_year)].to_dict("records")
    home, home_src = get("BEF", grad, j_year, "KOM")
    if wp:
        w_ = wp[0]
        assert w_["ARBNR"] == j0["ARBNR"] and w_["CVRNR"] == j0["CVRNR"]
        line(T, "workplace", "IDAS", "KOM", str(j_year), at_of("IDAS", j_year), None, w_["KOM"], None, src(f"IDAS{j_year}", "KOM", {"LBNR": j0["LBNR"]}), new_year=j_year,
             note={"key": "home", "KOM": home, "kom_name": kom[home], "src": {"KOM": home_src}})
        line(T, "workplace", "IDAS", "ANTNOV", str(j_year), at_of("IDAS", j_year), None, w_["ANTNOV"], None, src(f"IDAS{j_year}", "ANTNOV", {"LBNR": j0["LBNR"]}), kind="count")
    fm = firm[(firm["CVRNR"] == j0["CVRNR"]) & (firm["year"] == j_year)].to_dict("records")
    if fm:
        line(T, "firm", "FIRM", "JUR_VIRK_FORM", str(j_year), at_of("FIRM", j_year), None, fm[0]["JUR_VIRK_FORM"], None, src(f"FIRM{j_year}", "JUR_VIRK_FORM", {"CVRNR": j0["CVRNR"]}))
        line(T, "firm", "FIRM", "GF_ANSATTE", str(j_year), at_of("FIRM", j_year), None, fm[0]["GF_ANSATTE"], None, src(f"FIRM{j_year}", "GF_ANSATTE", {"CVRNR": j0["CVRNR"]}), kind="count")
    amount(T, "graduate", grad, "IND", "LOENMV_13", j_year - 1, j_year)
    amount(T, "graduate", grad, "IND", "DAGPENGE_KONTANT_13", j_year - 1, j_year)
    changes(T, "graduate", grad, "BEF", "KOM", range(g_year - 1, LAST + 1), date_var="BOP_VFRA")
    amount(T, "graduate", grad, "IND", "LOENMV_13", j_year, LAST)
    T = finish(T)
    gb = one["BEF", grad, g_year]
    spell_years = list(range(g_year, j_year))
    after_years = [y for y in years_of["AKM"] if y >= j_year]
    last_job = main_job(years_of["IDAN"][-1])
    facts = {
        "sex": fact(int(gb["KOEN"]), get("BEF", grad, g_year, "KOEN")[1]),
        "born": fact(gb["FOED_DAG"], get("BEF", grad, g_year, "FOED_DAG")[1]),
        "degree_date": fact(g0["HF_VFRA"], get("UDDA", grad, g_year, "HF_VFRA")[1]),
        "degree_code": fact(g0["HFAUDD"], get("UDDA", grad, g_year, "HFAUDD")[1]), "degree_title": fact(edu[g0["HFAUDD"]]["title"], how="hfaudd_levels.csv"),
        "degree_level": fact(edu[g0["HFAUDD"]]["level_name"], how="hfaudd_levels.csv"),
        "before_code": fact(one["UDDA", grad, g_year - 1]["HFAUDD"], get("UDDA", grad, g_year - 1, "HFAUDD")[1]),
        "age": fact(int(gb["ALDER"]), get("BEF", grad, g_year, "ALDER")[1]),
        "degree_year": fact(g_year, how="year of degree_date"), "job_year": fact(j_year, how="year of job_start"),
        "months_without_pay": fact(gap, how="whole calendar months after the month of degree_date and before the month of job_start"),
        "no_pay_from": fact(f"{g_year}-{int(g0['HF_VFRA'][5:7]) + 1:02d}" if g0["HF_VFRA"][5:7] != "12" else f"{g_year + 1}-01", how="the month after degree_date"),
        "no_pay_to": fact(f"{int(job['first'][:4]) - (job['first'][5:7] == '01')}-{(int(job['first'][5:7]) - 2) % 12 + 1:02d}", how="the month before job_start"),
        "job_start": fact(job["first"], src(all_bfl, "AJO_JOB_START_DATO", {"PNR": grad}, f"min after {g0['HF_VFRA']}")),
        "benefits": fact(sum(int(one["IND", grad, y]["DAGPENGE_KONTANT_13"]) for y in spell_years), src([f"IND{y}12" for y in spell_years], "DAGPENGE_KONTANT_13", {"PNR": grad}, "sum")),
        "spell_first": fact(spell_years[0], how="degree_year"), "spell_last": fact(spell_years[-1], how="job_year - 1"),
        "unemployed_share": fact(int(one["IDAP", grad, g_year]["ARLEDGR_BRUTTO"]), get("IDAP", grad, g_year, "ARLEDGR_BRUTTO")[1]),
        "ras_code": fact(one["RAS", grad, g_year]["SOC_STATUS_KODE"], get("RAS", grad, g_year, "SOC_STATUS_KODE")[1]),
        "ras_means": fact(means("RAS", "SOC_STATUS_KODE", one["RAS", grad, g_year]["SOC_STATUS_KODE"]), how="variables.csv"),
        "workplace": fact(j0["ARBNR"], src(f"IDAN{j_year}", "ARBNR", {"PNR": grad, "TYPE_2008": "H"})), "workplace_serial": fact(j0["LBNR"], src(f"IDAN{j_year}", "LBNR", {"PNR": grad, "TYPE_2008": "H"})),
        "firm": fact(j0["CVRNR"], src(f"IDAN{j_year}", "CVRNR", {"PNR": grad, "TYPE_2008": "H"})),
        "work_kom": fact(wp[0]["KOM"] if wp else None, src(f"IDAS{j_year}", "KOM", {"LBNR": j0["LBNR"]})), "work_kom_name": fact(kom[wp[0]["KOM"]] if wp else None, how="kom.csv"),
        "home_kom": fact(home, home_src), "home_kom_name": fact(kom[home], how="kom.csv"),
        "first_wages": num("IND", grad, j_year, "LOENMV_13"), "last_wages": num("IND", grad, LAST, "LOENMV_13"), "last_year": fact(LAST, how="the last IND file"),
        "years_after": fact(len(after_years), how="AKM files from job_year on"),
        "years_employee": fact(sum(one["AKM", grad, y]["SOCIO13"] in EMPLOYEE_AKM for y in after_years), src([f"AKM{y}12" for y in after_years], "SOCIO13", {"PNR": grad}, "count in " + " ".join(EMPLOYEE_AKM))),
    }
    people.append({"key": "graduate", "label": "The graduate", "PNR": grad,
                   "relatives": [{"role": "workplace", "ARBNR": j0["ARBNR"], "LBNR": j0["LBNR"]}, {"role": "firm", "CVRNR": j0["CVRNR"]}],
                   "registers": sorted({r["register"] for r in T}, key=lambda x: [r["register"] for r in T].index(x)), "rule": rule_grad, "facts": facts, "timeline": T})

    # ---------- the pensioner ----------
    T, r = [], r_year
    changes(T, "pensioner", pens, "BEF", "KOM", bef_years, date_var="BOP_VFRA")
    changes(T, "pensioner", pens, "BEF", "CIVST", bef_years, date_var="CIV_VFRA")
    changes(T, "pensioner", pens, "BEF", "FAMILIE_TYPE", bef_years)
    widowed = next((one["BEF", pens, y] for y in bef_years[1:] if one["BEF", pens, y]["CIVST"] == "E" and one["BEF", pens, y - 1]["CIVST"] == "G"), None)
    dead = dod[dod["PNR"] == spouse].to_dict("records") if spouse else []
    if dead:
        line(T, "spouse", "DOD", "DODDATO", dead[0]["DODDATO"], dead[0]["DODDATO"], None, dead[0]["DODDATO"], None, src("DOD2025", "DODDATO", {"PNR": spouse}), kind="date")
    spans = bfl_spans(pens)
    last_pay = spans[-1]
    all_bfl = [f.stem for _, f in files("BFL")]
    line(T, "pensioner", "BFL", "AJO_JOB_SLUT_DATO", last_pay["last"], last_pay["last"], last_pay["last"], None, src(all_bfl, "AJO_JOB_SLUT_DATO", {"PNR": pens}, "max"), src(f"BFL{r}12", "AJO_JOB_SLUT_DATO", {"PNR": pens}, "count"),
         kind="date", note={"key": "last_pay", "ARBNR": last_pay["ARBNR"], "src": {"ARBNR": src(last_pay["file"], "AJO_ARBNR_SENR", {"PNR": pens, "AJO_JOB_SLUT_DATO": last_pay["last"]})}})
    for var in ("LOENMV_13", "OFFPENS_EFTERLON_13", "PRIVAT_PENSION_13", "DISPON_13"):
        amount(T, "pensioner", pens, "IND", var, r - 1, r)
    changes(T, "pensioner", pens, "AKM", "SOCIO13", range(r - 1, LAST + 1))
    changes(T, "pensioner", pens, "AKM", "BESKST13", range(r - 1, LAST + 1))
    changes(T, "pensioner", pens, "RAS", "SOC_STATUS_KODE", [y for y in years_of["RAS"] if y >= r - 1])
    schemes = {y: d for y, d in pf[pf["PNR"] == pens].groupby("year")}
    y_pf = years_of["PENSFORM"]
    types = lambda y: " ".join(sorted(set(schemes[y]["SSKTYPKOD"]))) if y in schemes else None
    wealth = lambda y: str(schemes[y]["PF_FORMUE"].astype(int).sum()) if y in schemes else None
    psrc = lambda y, var, op: src(f"PENSFORM{y}", var, {"PNR": pens}, op)
    prev = None
    for y in y_pf:
        if types(y) != prev and types(y) is not None:
            line(T, "pensioner", "PENSFORM", "SSKTYPKOD", str(y), at_of("PENSFORM", y), prev, types(y), psrc(y - 1, "SSKTYPKOD", "set") if prev else None, psrc(y, "SSKTYPKOD", "set"),
                 old_means="; ".join(f"{c} {MEANS['PENSFORM', 'SSKTYPKOD'][0][c]}" for c in prev.split()) if prev else "",
                 new_means="; ".join(f"{c} {MEANS['PENSFORM', 'SSKTYPKOD'][0][c]}" for c in types(y).split()),
                 note={"key": "first_file"} if y == y_pf[0] else None)
        prev = types(y)
    for y0, y1 in ((r - 1, r), (r, LAST)):
        line(T, "pensioner", "PENSFORM", "PF_FORMUE", str(y1), at_of("PENSFORM", y1), wealth(y0), wealth(y1), psrc(y0, "PF_FORMUE", "sum"), psrc(y1, "PF_FORMUE", "sum"), kind="amount",
             from_when=None if y0 == y1 - 1 else str(y0))
    for y in y_pf[1:]:                                 # a scheme that goes on under a new contract number
        if y - 1 in schemes and y in schemes:
            for t_ in sorted(set(schemes[y]["SSKTYPKOD"]) & set(schemes[y - 1]["SSKTYPKOD"])):
                a, b_ = (sorted(set(schemes[yy].loc[schemes[yy]["SSKTYPKOD"] == t_, "PF_KTRAKNR_DST"])) for yy in (y - 1, y))
                if a != b_ and len(a) == len(b_) == 1:
                    line(T, "pensioner", "PENSFORM", "PF_KTRAKNR_DST", str(y), at_of("PENSFORM", y), a[0], b_[0], src(f"PENSFORM{y - 1}", "PF_KTRAKNR_DST", {"PNR": pens, "SSKTYPKOD": t_}, "set"),
                         src(f"PENSFORM{y}", "PF_KTRAKNR_DST", {"PNR": pens, "SSKTYPKOD": t_}, "set"), kind="id", note={"key": "new_number", "type": t_, "type_means": MEANS["PENSFORM", "SSKTYPKOD"][0][t_]})
    T = finish(T)
    pb = one["BEF", pens, r]
    pu = one.get(("UDDA", pens, r))
    jobs_before = idan[(idan["PNR"] == pens) & (idan["year"] < r)]
    moves = [(one["BEF", pens, y - 1]["KOM"], one["BEF", pens, y]["KOM"], y) for y in bef_years[1:] if one["BEF", pens, y]["KOM"] != one["BEF", pens, y - 1]["KOM"]]
    facts = {
        "sex": fact(int(pb["KOEN"]), get("BEF", pens, r, "KOEN")[1]),
        "born": fact(pb["FOED_DAG"], get("BEF", pens, r, "FOED_DAG")[1]),
        "first_year": fact(FIRST, how="the first IND file"), "retires": fact(r, how="the first year with SOCIO13 322"), "last_work_year": fact(r - 1, how="retires - 1"),
        "age": fact(int(pb["ALDER"]), get("BEF", pens, r, "ALDER")[1]),
        "education_code": fact(pu["HFAUDD"] if pu else None, get("UDDA", pens, r, "HFAUDD")[1]), "education_title": fact(edu[pu["HFAUDD"]]["title"] if pu else None, how="hfaudd_levels.csv"),
        "workplaces": fact(int(jobs_before["ARBNR"].nunique()), src([f"IDAN{y}" for y in years_of["IDAN"] if y < r], "ARBNR", {"PNR": pens}, "distinct")),
        "last_wages": num("IND", pens, r - 1, "LOENMV_13"), "wages_then": num("IND", pens, r, "LOENMV_13"),
        "public_pension": num("IND", pens, r, "OFFPENS_EFTERLON_13"), "private_pension": num("IND", pens, r, "PRIVAT_PENSION_13"),
        "disposable_before": num("IND", pens, r - 1, "DISPON_13"), "disposable_then": num("IND", pens, r, "DISPON_13"),
        "akm_before": fact(one["AKM", pens, r - 1]["SOCIO13"], get("AKM", pens, r - 1, "SOCIO13")[1]), "akm_before_means": fact(means("AKM", "SOCIO13", one["AKM", pens, r - 1]["SOCIO13"]), how="variables.csv"),
        "akm_then": fact(one["AKM", pens, r]["SOCIO13"], get("AKM", pens, r, "SOCIO13")[1]), "akm_then_means": fact(means("AKM", "SOCIO13", one["AKM", pens, r]["SOCIO13"]), how="variables.csv"),
        "ras_then": fact(one["RAS", pens, r]["SOC_STATUS_KODE"], get("RAS", pens, r, "SOC_STATUS_KODE")[1]), "ras_then_means": fact(means("RAS", "SOC_STATUS_KODE", one["RAS", pens, r]["SOC_STATUS_KODE"]), how="variables.csv"),
        "last_pay": fact(last_pay["last"], src(all_bfl, "AJO_JOB_SLUT_DATO", {"PNR": pens}, "max")),
        "schemes": fact(len(schemes[r]) if r in schemes else None, psrc(r, "PF_FORMUE", "count")),
        "pension_wealth": fact(int(wealth(r)) if r in schemes else None, psrc(r, "PF_FORMUE", "sum")),
        "moves": fact([[a, c, y] for a, c, y in moves], src([f"BEF{y}12" for y in bef_years], "KOM", {"PNR": pens}, "moves")), "move_names": fact([[kom[a], kom[c]] for a, c, _ in moves], how="kom.csv"),
        "widowed": fact(widowed["CIV_VFRA"] if widowed else None, get("BEF", pens, widowed["year"], "CIV_VFRA")[1] if widowed else None),
        "spouse": fact(spouse or None, how="AEGTE_ID in the first BEF file that has one"),
        "spouse_died": fact(dead[0]["DODDATO"] if dead else None, src("DOD2025", "DODDATO", {"PNR": spouse}) if dead else None),
    }
    people.append({"key": "pensioner", "label": "The pensioner", "PNR": pens, "relatives": [{"role": "spouse", "PNR": spouse}] if spouse else [],
                   "registers": sorted({r_["register"] for r_ in T}, key=lambda x: [r_["register"] for r_ in T].index(x)) + ["UDDA", "IDAN"], "rule": rule_pens, "facts": facts, "timeline": T})

    readme = (OUT / "README.md").read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
    doc = {"made_by": "sandbox/people.py", "build": readme, "people_at_start": int((bef["year"] == FIRST - 1).sum()), "years": [FIRST, LAST],
           "rule_years": {"child": CHILD_BORN, "graduate": list(GRAD_YEARS), "run": GRAD_RUN, "job_by": GRAD_JOB_BY, "pensioner": list(RETIRE_YEARS)}, "people": people}
    DEST.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for p in people:
        say(p["label"], p["PNR"], "fits:", p["rule"]["fits"], "rows:", len(p["timeline"]), "registers:", " ".join(p["registers"]))
    say("wrote", DEST)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
