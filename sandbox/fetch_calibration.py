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

    with open(os.path.join(HERE, "calibration.json"), "w") as f:
        json.dump(C, f, ensure_ascii=False, separators=(",", ":"))
    print("tables:", ", ".join(C["tables"]), "| size", os.path.getsize(os.path.join(HERE, "calibration.json")) // 1024, "KB")


if __name__ == "__main__":
    main()
