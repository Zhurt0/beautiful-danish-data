"""Download the published tables the sandbox is calibrated to, from Statistics Denmark's StatBank API (api.statbank.dk).

Only aggregate tables that anyone can open at statbank.dk are used; no microdata. The result is sandbox/calibration.json.
Run: python3 sandbox/fetch_calibration.py"""
import csv, datetime, io, json, os, ssl, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://api.statbank.dk/v1/"
Y0, Y1 = 2008, 2025
YEARS = [str(y) for y in range(Y0, Y1 + 1)]
CA = os.environ.get("SSL_CERT_FILE") or ("/root/.ccr/ca-bundle.crt" if os.path.exists("/root/.ccr/ca-bundle.crt") else None)
CTX = ssl.create_default_context(cafile=CA)


def info(table):
    return json.load(urllib.request.urlopen(f"{API}tableinfo/{table}?format=JSON&lang=en", timeout=60, context=CTX))


def data(table, **sel):
    """Rows of a table as dicts keyed by variable code (values as codes), plus 'n' for the cell value."""
    body = {"table": table, "format": "BULK", "lang": "en", "valuePresentation": "Code",
            "variables": [{"code": k, "values": v if isinstance(v, list) else [v]} for k, v in sel.items()]}
    req = urllib.request.Request(API + "data", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        text = urllib.request.urlopen(req, timeout=300, context=CTX).read().decode("utf-8-sig")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{table}: {e.code} {e.read().decode()[:300]}")
    out = []
    for r in csv.DictReader(io.StringIO(text), delimiter=";"):
        v = r.pop("INDHOLD").replace(",", ".")
        r["n"] = float(v) if v not in ("..", "", "-") else None
        out.append(r)
    return out


def main():
    C = {"retrieved": datetime.date.today().isoformat(), "years": [Y0, Y1], "tables": {}}

    def note(t, use):
        i = info(t)
        C["tables"][t] = {"title": i["text"], "unit": i.get("unit"), "updated": i.get("updated", "")[:10], "used_for": use}
        return i

    # population on 1 January by sex, age and marital status
    note("FOLK1A", "starting population by sex, age and marital status; municipality sizes; yearly check")
    pop = {}
    for r in data("FOLK1A", **{"OMRÅDE": "000", "KØN": ["1", "2"], "ALDER": [str(a) for a in range(126)], "CIVILSTAND": ["U", "G", "E", "F"],
                               "Tid": [f"{y}K1" for y in range(Y0, Y1 + 2)]}):
        pop.setdefault(r["TID"][:4], {}).setdefault(r["KØN"], {}).setdefault(r["CIVILSTAND"], [0] * 126)[int(r["ALDER"])] = int(r["n"] or 0)
    C["pop"] = pop
    i = note("FOLK1C", "origin (Danish, immigrant, descendant) by age and sex; countries of origin")
    names, region, reg = {}, {}, None
    for v in next(x for x in info("FOLK1A")["variables"] if x["id"] == "OMRÅDE")["values"]:  # listed region by region
        if v["id"] in ("081", "082", "083", "084", "085"):
            reg = int(v["id"])
        names[v["id"]], region[v["id"]] = v["text"], reg
    C["kom"] = {r["OMRÅDE"]: [names[r["OMRÅDE"]], int(r["n"] or 0), region[r["OMRÅDE"]]]
                for r in data("FOLK1A", **{"OMRÅDE": ["*"], "KØN": "TOT", "ALDER": "IALT", "CIVILSTAND": "TOT", "Tid": f"{Y0}K1"})
                if r["OMRÅDE"].isdigit() and 101 <= int(r["OMRÅDE"]) <= 860}
    org = {}
    for r in data("FOLK1C", **{"OMRÅDE": "000", "KØN": ["1", "2"], "ALDER": ["*"], "HERKOMST": ["5", "4", "3"], "IELAND": "0000", "Tid": f"{Y0}K1"}):
        if r["ALDER"] != "IALT":
            org.setdefault(r["KØN"], {}).setdefault(r["ALDER"], {})[r["HERKOMST"]] = int(r["n"] or 0)
    C["origin"] = org
    lands = {v["id"]: v["text"] for v in next(x for x in i["variables"] if x["id"] == "IELAND")["values"]}
    C["origin_country"] = {}
    for h in ("4", "3"):
        rows = [(r["IELAND"], int(r["n"] or 0)) for r in data("FOLK1C", **{"OMRÅDE": "000", "KØN": "TOT", "ALDER": "IALT", "HERKOMST": h, "IELAND": ["*"], "Tid": f"{Y0}K1"})
                if r["IELAND"] not in ("0000", "5100") and len(r["IELAND"]) == 4 and r["IELAND"].startswith("5")]
        rows.sort(key=lambda x: -x[1])
        C["origin_country"][h] = [[c, lands[c], n] for c, n in rows[:40]]

    # births by age of mother and sex of child
    note("FOD", "births by age of the mother and sex of the child")
    births = {}
    for r in data("FOD", MODERSALDER=["*"], BARNKON=["*"], Tid=YEARS):
        births.setdefault(r["TID"], {}).setdefault(r["BARNKON"], {})[r["MODERSALDER"]] = int(r["n"] or 0)
    C["births"] = births

    # life tables: survivors per 100,000 by age and sex, two-year tables
    i = note("HISB8", "death rates by age and sex (two-year life tables)")
    periods = [v["id"] for v in next(x for x in i["variables"] if x["id"] == "Tid")["values"] if Y0 - 1 <= int(v["id"][:4]) <= Y1 - 1]
    surv = {}
    for r in data("HISB8", ALDER=["*"], KØN=["M", "K"], TAVLE="1", Tid=periods):
        surv.setdefault(r["TID"], {}).setdefault(r["KØN"], [0] * 100)[int(r["ALDER"])] = r["n"]
    C["survivors"] = surv

    # moves between municipalities by age and sex: all moves (FLY) less moves within a municipality (FLY33)
    note("FLY", "all moves by age and sex")
    note("FLY33", "moves within a municipality by age and sex, subtracted from all moves")
    age = lambda a: int(a.rstrip("-"))
    moves = {}
    for r in data("FLY", ALDER=["*"], KØN=["M", "K"], Tid=YEARS):
        moves.setdefault(r["TID"], {}).setdefault(r["KØN"], [0] * 100)[age(r["ALDER"])] = int(r["n"] or 0)
    for r in data("FLY33", **{"OMRÅDE": ["*"], "ALDER": ["*"], "KØN": ["M", "K"], "Tid": YEARS}):  # summed over municipalities
        moves[r["TID"]][r["KØN"]][age(r["ALDER"])] -= int(r["n"] or 0)
    C["moves"] = moves

    # marriages per 1,000 unmarried and divorces per 1,000 married, by sex and age group
    for t, key, use in (("VIEAND1", "marry", "marriages per 1,000 unmarried, by sex and age"), ("SKIAND1", "divorce", "divorces per 1,000 married, by sex and age")):
        note(t, use)
        d = {}
        for r in data(t, **{"KØN": ["1", "2"], "ALDER": ["U20", "2029", "3039", "4049", "5059", "6069", "70OV"], "Tid": YEARS}):
            d.setdefault(r["TID"], {}).setdefault(r["KØN"], {})[r["ALDER"]] = r["n"]
        C[key] = d

    # families by type on 1 January (to set the share of couples who live together unmarried)
    note("FAM44N", "families by type: married couples, cohabiting couples, singles")
    fam = {}
    for r in data("FAM44N", **{"OMRÅDE": "000", "FAMTYP": ["*"], "FAMSTØR": ["*"], "ANTBØRN": ["*"], "Tid": [str(y) for y in range(Y0, Y1 + 2)]}):
        f = fam.setdefault(r["TID"], {})  # summed over family size and number of children
        f[r["FAMTYP"]] = f.get(r["FAMTYP"], 0) + int(r["n"] or 0)
    C["families"] = fam

    # highest completed education by sex and age group
    note("HFUDD11", "highest completed education by sex and age group")
    edu = {}
    for r in data("HFUDD11", BOPOMR="000", HERKOMST="TOT", HFUDD=["H10", "H20", "H30", "H35", "H40", "H50", "H60", "H70", "H80", "H90"],
                  ALDER=["*"], KØN=["M", "K"], Tid=YEARS):
        if r["ALDER"] != "TOT":
            edu.setdefault(r["TID"], {}).setdefault(r["KØN"], {}).setdefault(r["ALDER"], {})[r["HFUDD"]] = int(r["n"] or 0)
    C["education"] = edu

    # incomes by type, sex and age group: mean over everyone, and number, mean, median and quartiles among those with the income
    i = note("INDKP201", "incomes by type, sex and age group (nominal prices)")
    types = ["100", "105", "110", "115", "120", "125", "130", "135", "165", "190", "205", "225", "240", "245", "250", "255", "270"]
    C["income_types"] = {v["id"]: v["text"] for v in next(x for x in i["variables"] if x["id"] == "INDKOMSTTYPE")["values"] if v["id"] in types}
    inc = {}
    for r in data("INDKP201", INDKOMSTTYPE=types, KOEN=["M", "K"], ALDER=["*"], POPU=["5000", "5020"], PRISENHED="006",
                  ENHED=["0050", "0055", "0060", "0065", "105"], Tid=YEARS):
        if r["ALDER"] == "14TOT":
            continue
        key = {"0050": "mean", "0055": "median", "0060": "q1", "0065": "q3", "105": "people"}[r["ENHED"]] + ("_all" if r["POPU"] == "5000" else "_with")
        inc.setdefault(r["TID"], {}).setdefault(r["KOEN"], {}).setdefault(r["ALDER"], {}).setdefault(r["INDKOMSTTYPE"], {})[key] = r["n"]
    C["income"] = inc

    # wealth by type, sex and age group (2014 onwards): number of people, mean, median and quartiles among those with the type
    i = note("FORMUE11", "assets and debts by type, sex and age group (nominal prices, from 2014)")
    wtypes = ["FGB1", "FGB2", "FGB3", "FGB4", "FGB5", "FGA1", "FGA3", "FGA4", "FGD1", "FGD2", "FGD3", "FGE"]
    C["wealth_types"] = {v["id"]: v["text"] for v in next(x for x in i["variables"] if x["id"] == "FORM1")["values"] if v["id"] in wtypes}
    wyears = [v["id"] for v in next(x for x in i["variables"] if x["id"] == "Tid")["values"] if int(v["id"]) <= Y1]
    wl = {}
    for r in data("FORMUE11", **{"FORM1": wtypes, "ENHED": ["220", "225", "230", "235", "240"], "ALDER": ["*"], "KØN": ["M", "K"], "POPU": ["5005", "5025"], "Tid": wyears}):
        if r["ALDER"] == "1802":
            continue
        key = {"220": "median", "225": "q1", "230": "q3", "235": "mean", "240": "people"}[r["ENHED"]] + ("_all" if r["POPU"] == "5005" else "_with")
        wl.setdefault(r["TID"], {}).setdefault(r["KØN"], {}).setdefault(r["ALDER"], {}).setdefault(r["FORM1"], {})[key] = r["n"]
    C["wealth"] = wl

    # citizenship: Danish or foreign, by origin and age (countries summed out)
    note("FOLK2", "Danish or foreign citizenship by origin and age")
    cz = {}
    for r in data("FOLK2", **{"ALDER": ["*"], "KØN": ["M", "K"], "HERKOMST": ["5", "4", "3"], "STATSB": ["DANSK", "UDLAND"], "IELAND": ["*"], "Tid": str(Y0)}):
        g = min(int(r["ALDER"]) // 10 * 10, 80)
        c = cz.setdefault(r["HERKOMST"], {}).setdefault(str(g), {"DANSK": 0, "UDLAND": 0})
        c[r["STATSB"]] += int(r["n"] or 0)
    C["citizenship"] = cz

    # jobs and firms: employees by industry section, workplaces by size, and employees and hourly earnings by occupation
    i = note("LBESK20", "employees by industry section (DB07), fourth quarter")
    secs = [v["id"] for v in next(x for x in i["variables"] if x["id"] == "BRANCHEDB071038")["values"] if v["id"].isalpha() and len(v["id"]) == 1]
    ind = {}
    for r in data("LBESK20", TAL="1020", BRANCHEDB071038=secs, Tid=[f"{y}K4" for y in range(Y0, Y1 + 1)]):
        ind.setdefault(r["TID"][:4], {})[r["BRANCHEDB071038"]] = int(r["n"] or 0)
    C["industry"] = ind
    note("ERHV3A", "workplaces and jobs by size of workplace (2018 onwards, all years pooled)")
    size = {}
    for r in data("ERHV3A", BRANCHEDB25="A-V", TAL=["ARBSTED", "ANSATTE"], ARBSTRDK=["1", "2-4", "5-9", "10-19", "20-49", "50-99", "130"], Tid=["*"]):
        size.setdefault(r["ARBSTRDK"], {"ARBSTED": 0, "ANSATTE": 0})[r["TAL"]] += int(r["n"] or 0)
    C["workplace_size"] = size
    i = note("LONS20", "employees and earnings per hour by occupation (DISCO-08) and sex, from 2013")
    occ4 = [v["id"] for v in next(x for x in i["variables"] if x["id"] == "ARBF")["values"] if len(v["id"]) == 4 and v["id"].isdigit()]
    oyears = [v["id"] for v in next(x for x in i["variables"] if x["id"] == "Tid")["values"] if int(v["id"]) <= Y1]
    occ = {}
    for r in data("LONS20", **{"ARBF": occ4, "SEKTOR": "1000", "AFLOEN": "TIFA", "LONGRP": "LTOT", "LØNMÅL": ["ANTAL", "FORINKL"], "KØN": ["M", "K"], "Tid": oyears}):
        if r["n"] is not None:
            occ.setdefault(r["TID"], {}).setdefault(r["KØN"], {}).setdefault(r["ARBF"], {})["n" if r["LØNMÅL"] == "ANTAL" else "hourly"] = r["n"]
    C["occupation"] = occ

    # prescriptions: people who redeemed one, and prescriptions, by type of medicine and age (from 2020), and by sex for adults
    i = note("MEDI1", "people with a prescription and prescriptions, by type of medicine and age (from 2020)")
    kinds = [v["id"] for v in next(x for x in i["variables"] if x["id"] == "MEDICINTYPE")["values"] if len(v["id"]) == 3 and v["id"][1:].isdigit() and v["id"][1:] != "00"]
    C["medicine_types"] = {v["id"]: v["text"] for v in next(x for x in i["variables"] if x["id"] == "MEDICINTYPE")["values"] if v["id"] in kinds}
    my = [v["id"] for v in next(x for x in i["variables"] if x["id"] == "Tid")["values"] if int(v["id"]) <= Y1]
    med = {}
    for r in data("MEDI1", **{"KOMMUNEDK": "000", "BNØGLE": ["1000", "1050"], "MEDICINTYPE": kinds, "ALERAMS": ["0117", "18-29", "30-59", "60-"], "Tid": my}):
        med.setdefault(r["TID"], {}).setdefault(r["ALERAMS"], {}).setdefault(r["MEDICINTYPE"], {})["people" if r["BNØGLE"] == "1000" else "n"] = r["n"]
    C["medicine"] = med
    note("PAAROE35", "the same by sex for adults (relationship groups summed)")
    msex = {}
    for r in data("PAAROE35", **{"PÅRØRENDEFORHOLD": ["*"], "BNØGLE": "1000", "MEDICINTYPE": kinds, "ALERAMS": ["18-29", "30-59", "60-"], "KON": ["M", "K"], "Tid": my[-1]}):
        c = msex.setdefault(r["ALERAMS"], {}).setdefault(r["MEDICINTYPE"], {"M": 0, "K": 0})
        c[r["KON"]] += r["n"] or 0
    C["medicine_sex"] = msex

    urban(C, note)
    areas(C, note)
    with open(os.path.join(HERE, "calibration.json"), "w") as f:
        json.dump(C, f, ensure_ascii=False, separators=(",", ":"))
    print("tables:", ", ".join(C["tables"]), "| size", os.path.getsize(os.path.join(HERE, "calibration.json")) // 1024, "KB")


def urban(C, note):
    """Tables by type of municipality, and unemployment. Municipalities are added up to Statistics Denmark's five groups
    (classifications.json, from fetch_classifications.py); "000" is all of Denmark."""
    grp = json.load(open(os.path.join(HERE, "classifications.json")))["komgrp"]["kom"]
    koms, areas = sorted(grp), ["000", "1", "2", "3", "4", "5"]
    i = note("LABY03", "names of the five groups of municipalities; its shares were used to check the grouping")
    C["groups"] = {v["id"]: v["text"] for v in next(x for x in i["variables"] if x["id"] == "KOMGRP")["values"] if v["id"] in areas}
    # people by single age in each group on 1 January (FOLK1A, municipality by municipality)
    where = {}
    for r in data("FOLK1A", **{"OMRÅDE": koms, "KØN": "TOT", "ALDER": [str(a) for a in range(126)], "CIVILSTAND": "TOT", "Tid": [f"{y}K1" for y in range(Y0, Y1 + 2)]}):
        where.setdefault(r["TID"][:4], {}).setdefault(grp[r["OMRÅDE"]], [0] * 126)[int(r["ALDER"])] += int(r["n"] or 0)
    C["where"] = where
    # births, deaths and population by group
    note("BEV107", "births, deaths and population by municipality, added up to the groups")
    vital = {}
    for r in data("BEV107", **{"OMRÅDE": koms, "BEVÆGELSE": ["B01A", "B02", "B03", "B20A"], "KØN": ["M", "K"], "Tid": YEARS}):
        for a in ("000", grp[r["OMRÅDE"]]):
            c = vital.setdefault(r["TID"], {}).setdefault(a, {"B01A": 0, "B02": 0, "B03": 0, "B20A": 0})
            c[r["BEVÆGELSE"]] += int(r["n"] or 0)
    C["vital"] = {y: {a: [c["B01A"], c["B02"], c["B03"], c["B20A"]] for a, c in d.items()} for y, d in vital.items()}
    # unemployment: full-time unemployed (gross) and the labour force they are measured against
    note("AUL01", "gross full-time unemployed by municipality, added up to the groups")
    note("RAS400", "labour force at the end of November by municipality, and by age and sex")
    note("AULP01", "published unemployment rate, as a check on the two tables above")
    note("AUL02", "unemployed people by the share of the year they were unemployed, by age and sex; the part in activation")
    un = {"area": {}, "published": {}, "lf": {}, "bands": {}, "activation": {}}
    for r in data("AUL01", **{"OMRÅDE": ["000"] + koms, "YDELSESTYPE": "TOT", "AKASSE": "TOT", "ALDER": "TOT", "KØN": "TOT", "Tid": YEARS}):
        a = r["OMRÅDE"] if r["OMRÅDE"] == "000" else grp[r["OMRÅDE"]]
        c = un["area"].setdefault(r["TID"], {}).setdefault(a, [0, 0])
        c[0] += r["n"] or 0
    for r in data("RAS400", **{"OMRÅDE": ["000"] + koms, "ALDER": "TOT", "KØN": ["M", "K"], "Tid": YEARS}):
        a = r["OMRÅDE"] if r["OMRÅDE"] == "000" else grp[r["OMRÅDE"]]
        un["area"][r["TID"]][a][1] += r["n"] or 0
    for r in data("AULP01", **{"OMRÅDE": "000", "ALDER": "TOT", "KØN": "TOT", "Tid": YEARS}):
        un["published"][r["TID"]] = r["n"]
    ages = ["16-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "6099"]
    for r in data("RAS400", **{"OMRÅDE": "000", "ALDER": ["*"], "KØN": ["M", "K"], "Tid": YEARS}):
        if r["ALDER"] != "TOT" and r["n"]:
            lo = int(r["ALDER"][:2])
            g = "16-24" if lo < 25 else "6099" if lo >= 60 else r["ALDER"]
            c = un["lf"].setdefault(r["TID"], {}).setdefault(r["KØN"], {})
            c[g] = c.get(g, 0) + r["n"]
    bands = ["0.001-0.100", "0.101-0.200", "0.201-0.300", "0.301-0.400", "0.401-0.500", "0.501-0.600", "0.601-0.700", "0.701-0.800", "0.801-0.900", "0.901-1.000"]
    act = {}
    for r in data("AUL02", **{"TYPE": ["DEL", "FTM"], "YDELSESTYPE": ["TOT", "ADP", "AKT"], "ALDER": ages, "KØN": ["M", "K"], "LEDGRAD": ["TOT"] + bands, "Tid": YEARS}):
        key = (r["TID"], r["KØN"], r["ALDER"])
        if r["YDELSESTYPE"] == "TOT" and r["LEDGRAD"] != "TOT":
            c = un["bands"].setdefault(key[0], {}).setdefault(key[1], {}).setdefault(key[2], {"people": [0] * 10, "fulltime": [0] * 10})
            c["people" if r["TYPE"] == "DEL" else "fulltime"][bands.index(r["LEDGRAD"])] = r["n"] or 0
        elif r["TYPE"] == "FTM" and r["LEDGRAD"] == "TOT":
            c = act.setdefault(key, [0, 0])
            c[0 if r["YDELSESTYPE"] == "TOT" else 1] += r["n"] or 0
    for (y, s, a), (gross, activated) in act.items():   # share of gross full-time unemployment that is activation
        un["activation"].setdefault(y, {}).setdefault(s, {})[a] = round(activated / gross, 4) if gross else 0
    C["unemployment"] = un
    # disposable income and education by group
    note("LABY06", "average disposable income by group of municipalities, for everyone and for people aged 30 to 59")
    C["income_area"], C["income_prime"] = {}, {}
    for r in data("LABY06", KOMGRP=areas, ALDER=["00", "30-39", "40-49", "50-59"], Tid=YEARS):
        if r["ALDER"] == "00":
            C["income_area"].setdefault(r["TID"], {})[r["KOMGRP"]] = r["n"]
        else:   # the three age groups weigh the same
            c = C["income_prime"].setdefault(r["TID"], {})
            c[r["KOMGRP"]] = round(c.get(r["KOMGRP"], 0) + r["n"] / 3, 1)
    note("LABY19A", "highest completed education (15-69 years) by group of municipalities, per cent")
    C["education_area"] = {}
    for r in data("LABY19A", KOMGRP=areas, HFUDD2=["*"], Tid=YEARS):
        if r["HFUDD2"] != "TOT":
            C["education_area"].setdefault(r["TID"], {}).setdefault(r["KOMGRP"], {})[r["HFUDD2"]] = r["n"] or 0


def areas(C, note):
    """Denmark's side of the dashboard on the page: yearly counts for the country ("000"), the five groups of municipalities
    ("1" to "5") and the five regions ("081" to "085"), every one added up from its municipalities.
    C["areas"][year][area] = {measure: [numerator, denominator]}."""
    grp = json.load(open(os.path.join(HERE, "classifications.json")))["komgrp"]["kom"]
    koms = sorted(grp)
    inside = {k: ("000", grp[k], f"0{C['kom'][k][2]}") for k in koms}
    A = {}

    def add(y, k, key, num=0, den=0):
        for a in inside[k]:
            c = A.setdefault(y, {}).setdefault(a, {}).setdefault(key, [0, 0])
            c[0] += num
            c[1] += den

    # births, deaths and the population they are set against (the average of the start and the end of the year)
    for r in data("BEV107", **{"OMRÅDE": koms, "BEVÆGELSE": ["B01A", "B02", "B03", "B20A"], "KØN": ["M", "K"], "Tid": YEARS}):
        n = int(r["n"] or 0)
        if r["BEVÆGELSE"] in ("B01A", "B20A"):
            for key in ("births", "deaths", "marriages"):
                add(r["TID"], r["OMRÅDE"], key, den=n / 2)
        else:
            add(r["TID"], r["OMRÅDE"], "births" if r["BEVÆGELSE"] == "B02" else "deaths", num=n)
    # people aged 65 or more at the end of the year (1 January of the next)
    for r in data("FOLK1A", **{"OMRÅDE": koms, "KØN": "TOT", "ALDER": ["IALT"] + [str(a) for a in range(65, 126)], "CIVILSTAND": "TOT", "Tid": [f"{y}K1" for y in range(Y0 + 1, Y1 + 2)]}):
        y, n = str(int(r["TID"][:4]) - 1), int(r["n"] or 0)
        add(y, r["OMRÅDE"], "old", num=0 if r["ALDER"] == "IALT" else n, den=n if r["ALDER"] == "IALT" else 0)
    # unemployment: gross full-time unemployed over the labour force
    for r in data("AUL01", **{"OMRÅDE": koms, "YDELSESTYPE": "TOT", "AKASSE": "TOT", "ALDER": "TOT", "KØN": "TOT", "Tid": YEARS}):
        add(r["TID"], r["OMRÅDE"], "unemployment", num=r["n"] or 0)
    for r in data("RAS400", **{"OMRÅDE": koms, "ALDER": "TOT", "KØN": ["M", "K"], "Tid": YEARS}):
        add(r["TID"], r["OMRÅDE"], "unemployment", den=r["n"] or 0)
    # employment at the end of November, people aged 16 to 64
    note("RAS201", "people aged 16 to 64 by employment at the end of November, by municipality")
    ages = ["16-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64"]
    emp_age = {}
    for r in data("RAS201", **{"OMRÅDE": koms, "SOCIO": ["*"], "HERKOMST": ["*"], "ALDER": ages, "KØN": ["M", "K"], "Tid": YEARS}):
        n = r["n"] or 0
        add(r["TID"], r["OMRÅDE"], "employment", num=n if r["SOCIO"] == "00" else 0, den=n)
        c = emp_age.setdefault(r["TID"], {}).setdefault(r["KØN"], {}).setdefault(r["ALDER"], [0, 0])
        c[0] += n if r["SOCIO"] == "00" else 0
        c[1] += n
    C["employment"] = emp_age   # the country by sex and age: [employed, everyone]
    # marriages: half a marriage is counted where each of the two lives
    note("VIE325", "marriages by the municipality each of the two lives in")
    for side in ("BOPAEGT1", "BOPAEGT2"):
        other = "BOPAEGT2" if side == "BOPAEGT1" else "BOPAEGT1"
        for r in data("VIE325", **{side: koms, other: "000", "VIMDR": ["*"], "VIMYN": ["*"], "Tid": YEARS}):
            add(r["TID"], r[side], "marriages", num=(r["n"] or 0) / 2)
    # disposable income per person aged 15 or more: the amount over the people (amount divided by the average)
    note("INDKP101", "disposable income by municipality: amount and average for all people")
    inc = {}
    for r in data("INDKP101", **{"OMRÅDE": koms, "ENHED": ["110", "116"], "KOEN": "MOK", "INDKOMSTTYPE": "100", "Tid": YEARS}):
        inc.setdefault((r["TID"], r["OMRÅDE"]), {})[r["ENHED"]] = r["n"]
    for (y, k), v in inc.items():
        add(y, k, "income", num=v["110"], den=v["110"] * 1000 / v["116"])   # thousand kroner over people
    # higher education among people aged 15 to 69
    for r in data("HFUDD11", BOPOMR=koms, HERKOMST="TOT", HFUDD=["TOT", "H40", "H50", "H60", "H70", "H80"], ALDER="TOT", **{"KØN": "TOT"}, Tid=YEARS):
        add(r["TID"], r["BOPOMR"], "education", num=0 if r["HFUDD"] == "TOT" else (r["n"] or 0), den=(r["n"] or 0) if r["HFUDD"] == "TOT" else 0)
    for y in A:   # the country's unemployment is the national figure; the municipalities leave out people with no known municipality
        A[y]["000"]["unemployment"] = list(C["unemployment"]["area"][y]["000"])
    C["areas"] = {y: {a: {k: [round(v[0], 1), round(v[1], 1)] for k, v in d.items()} for a, d in ar.items()} for y, ar in A.items()}
    C["regions"] = {"081": "Nordjylland", "082": "Midtjylland", "083": "Syddanmark", "084": "Hovedstaden", "085": "Sjælland"}


if __name__ == "__main__":
    main()
