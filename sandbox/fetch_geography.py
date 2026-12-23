"""Download where people live, work and move, municipality by municipality, from Statistics Denmark's StatBank API (api.statbank.dk).

Only aggregate tables that anyone can open at statbank.dk are used; no microdata. The result is sandbox/geography.json:
  pop      people by municipality and five-year age band on every 1 January, 2008 to 2026 (FOLK1A)
  commute  employed people at the end of November by municipality of residence and of the workplace, 2008 to 2025 (PEND100)
  moves    moves from municipality to municipality by age band of the mover, pooled over periods of years (FLY66)
  origin   people of Danish origin, immigrants and descendants by municipality on every 1 January, 2008 to 2026 (FOLK1C)
Numbers are as published, nothing is rounded; ages are added up to bands, sexes together, and the years of FLY66 to periods.
Every part is added up and compared with totals fetched separately; the script stops, and writes nothing, if a total that
must agree does not. The comparisons are kept in the file ("checks"), and what the tables do not hold in "missing".
Run: python3 sandbox/fetch_geography.py"""
import datetime, json, os, time, urllib.error
from fetch_calibration import data, info

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "geography.json")
Y0, Y1 = 2008, 2025
YEARS = [str(y) for y in range(Y0, Y1 + 1)]          # years of moves and jobs
DAYS = [str(y) for y in range(Y0, Y1 + 2)]           # years with a 1 January
ABROAD = "950"                                       # PEND100: workplace outside Denmark
REGIONS = ["084", "085", "083", "082", "081"]
AGE_LO = list(range(0, 95, 5))                       # 0-4, 5-9, ..., 85-89, 90 or more
MOVE_LO = [0, 18, 21, 25, 30, 40, 50, 67]            # 0-17, 18-20, 21-24, 25-29, 30-39, 40-49, 50-66, 67 or more
PERIODS = [(2008, 2013), (2014, 2019), (2020, 2025)]
SEX = {"KØN": ["M", "K"]}
PAUSE = 1.0                                          # seconds between two calls


def band(lows, a):
    return sum(a >= x for x in lows) - 1


def names(lows):
    return [f"{a}-{b - 1}" for a, b in zip(lows, lows[1:])] + [f"{lows[-1]}+"]


def calm(f, *a, **k):
    """One call to the API, after a pause; tried again if the server is busy (not if it refuses the question)."""
    for wait in (PAUSE, 10, 30, 90):
        time.sleep(wait)
        try:
            return f(*a, **k)
        except SystemExit as e:                      # data() turns an HTTP error into this
            err = e
            if ": 4" in str(e)[:20] and ": 429" not in str(e)[:20]:
                raise
        except (urllib.error.URLError, OSError) as e:
            err = e
    raise SystemExit(f"no answer from the API: {err}")


def main():
    today = datetime.date.today().isoformat()
    G = {"retrieved": today, "tables": {}}
    unknown = {}                                     # table -> cells published as unknown ("..")
    checks = []

    def note(t, use):
        i = calm(info, t)
        G["tables"][t] = {"title": i["text"], "unit": i.get("unit"), "updated": i.get("updated", ""), "fetched": today,
                          "address": f"https://www.statbank.dk/{t}", "api": "https://api.statbank.dk/v1/data", "used_for": use}
        return i

    def get(t, **sel):
        rows = calm(data, t, **sel)
        for r in rows:
            if r["n"] is None:
                unknown.setdefault(t, []).append({k: v for k, v in r.items() if k != "n"})
                r["n"] = 0
            assert r["n"] == int(r["n"]), f"{t}: not a whole number {r}"
            r["n"] = int(r["n"])
        return rows

    def check(what, source, ours, published, must=True):
        """ours and published are {key: number}; every key of either is compared."""
        keys = sorted(set(ours) | set(published))
        off = {k: ours.get(k, 0) - published.get(k, 0) for k in keys if ours.get(k, 0) != published.get(k, 0)}
        c = {"what": what, "against": source, "compared": len(keys), "unequal": len(off), "largest_gap": max(map(abs, off.values()), default=0),
             "sum_ours": sum(ours.values()), "sum_published": sum(published.values())}
        checks.append(c)
        print(f"{'ok ' if not off else 'OFF'} {what} | {source} | {len(keys)} compared, {len(off)} unequal, largest gap {c['largest_gap']}", flush=True)
        if off and must:
            raise SystemExit(f"does not add up: {what}: {dict(list(off.items())[:10])}")

    def total(rows, *by):
        d = {}
        for r in rows:
            k = "|".join(str(r[b]) for b in by)
            d[k] = d.get(k, 0) + r["n"]
        return d

    ids = lambda i, var: [v["id"] for v in next(x for x in i["variables"] if x["id"] == var)["values"]]
    absent = {}                                      # table -> wanted years the table does not list

    def listed(t, i, want):
        have = set(ids(i, "Tid"))
        absent[t] = [y for y in want if y not in have]
        return [y for y in want if y in have]

    # (a) people by municipality and age
    i = note("FOLK1A", "people by municipality and five-year age band on 1 January; names and regions of the municipalities")
    kom, reg = {}, None
    for v in next(x for x in i["variables"] if x["id"] == "OMRÅDE")["values"]:   # listed region by region
        if v["id"] in REGIONS:
            reg = v["id"]
        elif v["id"] != "000":
            kom[v["id"]] = [v["text"], reg]
    codes = sorted(kom)
    at = {k: n for n, k in enumerate(codes)}
    K = len(codes)
    assert K == 99, K
    G["codes"], G["kom"], G["christianso"] = codes, {k: kom[k] for k in codes}, "411"
    G["age_bands"], G["move_bands"] = names(AGE_LO), names(MOVE_LO)
    ages = [str(a) for a in range(126)]
    pop, days = {}, listed("FOLK1A", i, [f"{y}K1" for y in DAYS])
    for d in days:                                   # one year at a time: 99 x 126 cells
        c = pop[d[:4]] = {k: [0] * len(AGE_LO) for k in codes}
        for r in get("FOLK1A", **{"OMRÅDE": codes, "KØN": "TOT", "ALDER": ages, "CIVILSTAND": "TOT", "Tid": d}):
            c[r["OMRÅDE"]][band(AGE_LO, int(r["ALDER"]))] += r["n"]
    G["pop"] = pop
    ours = {f"{y}|{AGE_LO[b]}": sum(pop[y][k][b] for k in codes) for y in pop for b in range(len(AGE_LO))}
    pub = {}
    for r in get("FOLK1A", **{"OMRÅDE": "000", "KØN": "TOT", "ALDER": ages, "CIVILSTAND": "TOT", "Tid": days}):
        k = f"{r['TID'][:4]}|{AGE_LO[band(AGE_LO, int(r['ALDER']))]}"
        pub[k] = pub.get(k, 0) + r["n"]
    check("pop: the country by year and age band", "FOLK1A, all Denmark by age", ours, pub)
    size = {f"{y}|{k}": sum(pop[y][k]) for y in pop for k in codes}
    rows = get("FOLK1A", **{"OMRÅDE": codes + REGIONS + ["000"], "KØN": "TOT", "ALDER": "IALT", "CIVILSTAND": "TOT", "Tid": days})
    for r in rows:
        r["Y"] = r["TID"][:4]
    check("pop: every municipality by year", "FOLK1A, age total", size, total([r for r in rows if r["OMRÅDE"] in kom], "Y", "OMRÅDE"))
    byreg = {}
    for y in pop:
        for k in codes:
            for a in (kom[k][1], "000"):
                byreg[f"{y}|{a}"] = byreg.get(f"{y}|{a}", 0) + sum(pop[y][k])
    check("pop: regions and the country by year", "FOLK1A, regions and all Denmark", byreg, total([r for r in rows if r["OMRÅDE"] not in kom], "Y", "OMRÅDE"))

    # (b) where people work, by where they live
    i = note("PEND100", "employed people at the end of November by municipality of residence and of the workplace")
    work = codes + [ABROAD]
    wat = {k: n for n, k in enumerate(work)}
    G["work_codes"] = work
    commute, years = {}, listed("PEND100", i, YEARS)
    for y in years:                                  # one year at a time: 99 x 100 x 2 cells
        m = commute[y] = [[0] * len(work) for _ in codes]
        for r in get("PEND100", BOPKOM=codes, ARBEJDSSTED=work, **SEX, Tid=y):
            m[at[r["BOPKOM"]]][wat[r["ARBEJDSSTED"]]] += r["n"]
    G["commute"] = commute
    ours = {}
    for y, m in commute.items():
        for k in codes:
            for w in work:
                key = f"{y}|{kom[k][1]}|{kom[w][1] if w in kom else w}"
                ours[key] = ours.get(key, 0) + m[at[k]][wat[w]]
    pub = total(get("PEND100", BOPKOM=REGIONS, ARBEJDSSTED=REGIONS + [ABROAD], **SEX, Tid=years), "TID", "BOPKOM", "ARBEJDSSTED")
    check("commute: region of residence by region of the workplace and year", "PEND100, the regions' own rows", ours, pub)
    i = note("RAS210", "check: employed people at the end of November by municipality of residence")
    ry = listed("RAS210", i, years)                  # a year a checking table lacks is written into "missing" like the others
    rows = get("RAS210", BOPKOM=codes + ["000"], SOCIO="00", ALERAMS="TOT", KON=["M", "K"], Tid=ry)
    check("commute: employed people in the country by year", "RAS210, all Denmark", {y: sum(map(sum, commute[y])) for y in ry}, total([r for r in rows if r["BOPKOM"] == "000"], "TID"))
    check("commute: employed people by municipality of residence and year", "RAS210", {f"{y}|{k}": sum(commute[y][at[k]]) for y in ry for k in codes},
          total([r for r in rows if r["BOPKOM"] in kom], "TID", "BOPKOM"), must=False)
    i = note("PEND101", "check: employed people working in, living in, commuting into and out of every municipality at the end of November")
    ry = listed("PEND101", i, years)
    pub = total(get("PEND101", **{"OMRÅDE": codes, "BRANCHE07": "TOT", "PENDLING": ["NAT", "IND", "UD", "DAG"], **SEX, "Tid": ry}), "PENDLING", "TID", "OMRÅDE")
    ours = {}
    for y in ry:
        m = commute[y]
        for k in codes:
            night, day, own = sum(m[at[k]]), sum(row[at[k]] for row in m), m[at[k]][at[k]]
            ours.update({f"NAT|{y}|{k}": night, f"DAG|{y}|{k}": day, f"IND|{y}|{k}": day - own, f"UD|{y}|{k}": night - own})
    ras, pend = [y for y in years if y not in absent["RAS210"]], ry
    for part, what in (("NAT", "living in"), ("DAG", "working in"), ("IND", "commuting into"), ("UD", "commuting out of")):
        pick = lambda d: {k: n for k, n in d.items() if k.startswith(part + "|")}
        check(f"commute: employed people {what} every municipality, {ry[0]} to {ry[-1]}", f"PEND101, {part}", pick(ours), pick(pub), must=False)

    # (c) moves from municipality to municipality
    i = note("FLY66", "moves between municipalities by municipality left, municipality moved to and age, added up to age bands and periods")
    years = listed("FLY66", i, YEARS)
    assert years == YEARS, "a period would be incomplete"
    pname = {str(y): f"{a}-{b}" for a, b in PERIODS for y in range(a, b + 1)}
    moves = {f"{a}-{b}": [[[0] * K for _ in codes] for _ in MOVE_LO] for a, b in PERIODS}
    byage, into, out, border, inside = {}, {}, {}, {}, 0
    for y in years:                                  # one year at a time: 99 x 99 x 126 x 2 = 2.5 million cells, of which about 140,000 are not zero
        for r in get("FLY66", TILKOMMUNE=codes, FRAKOMMUNE=codes, ALDER=ages, **SEX, Tid=y):
            t, f, b, n = r["TILKOMMUNE"], r["FRAKOMMUNE"], band(MOVE_LO, int(r["ALDER"])), r["n"]
            moves[pname[y]][b][at[f]][at[t]] += n
            inside += n * (t == f)
            for d, k in ((byage, f"{y}|{MOVE_LO[b]}"), (into, f"{y}|{t}"), (out, f"{y}|{f}"), (border, f"{y}|{kom[f][1]}|{kom[t][1]}")):
                d[k] = d.get(k, 0) + n
    assert inside == 0, "FLY66 is about moves between two municipalities"
    G["moves"] = moves
    note("FLY", "check: all moves by age and year")
    note("FLY33", "check: moves within a municipality by age and year")
    pub = {}
    for sign, rows in ((1, get("FLY", ALDER=["*"], **SEX, Tid=years)), (-1, get("FLY33", **{"OMRÅDE": ["*"], "ALDER": ["*"], **SEX, "Tid": years}))):
        for r in rows:
            k = f"{r['TID']}|{MOVE_LO[band(MOVE_LO, int(r['ALDER'].rstrip('-')))]}"
            pub[k] = pub.get(k, 0) + sign * r["n"]
    check("moves: the country by year and age band", "FLY less FLY33", byage, pub)
    note("BEV107", "check: moves into and out of every municipality by year")
    for what, code, ours in (("into", "B05", into), ("out of", "B06", out)):
        rows = get("BEV107", **{"OMRÅDE": codes, "BEVÆGELSE": code, **SEX, "Tid": years})
        check(f"moves: {what} every municipality by year", f"BEV107, {code}", ours, total(rows, "TID", "OMRÅDE"))
    note("FLY55", "check: moves between regions by year")
    rows = [r for r in get("FLY55", KOEN=["*"], ALDER=["*"], FRAREG=["*"], TILREG=["*"], Tid=years) if r["FRAREG"] != r["TILREG"]]
    check("moves: from region to region by year", "FLY55", {k: n for k, n in border.items() if k.split("|")[1] != k.split("|")[2]}, total(rows, "TID", "FRAREG", "TILREG"))
    back = sum(n for p in moves.values() for b in p for row in b for n in row)
    check("moves: the periods against the years they are made of", "this file", {"all": back}, {"all": sum(into.values())})

    # (d) origin
    i = note("FOLK1C", "people of Danish origin, immigrants and descendants by municipality on 1 January")
    kinds = ["5", "4", "3"]                          # Danish origin, immigrants, descendants
    G["origin_columns"] = ["danish", "immigrants", "descendants"]
    days = listed("FOLK1C", i, [f"{y}K1" for y in DAYS])
    origin = {d[:4]: {k: [0, 0, 0] for k in codes} for d in days}
    for r in get("FOLK1C", **{"OMRÅDE": codes, "KØN": "TOT", "ALDER": "IALT", "HERKOMST": kinds, "IELAND": "0000", "Tid": days}):
        origin[r["TID"][:4]][r["OMRÅDE"]][kinds.index(r["HERKOMST"])] += r["n"]
    G["origin"] = origin
    rows = get("FOLK1C", **{"OMRÅDE": "000", "KØN": "TOT", "ALDER": "IALT", "HERKOMST": kinds, "IELAND": "0000", "Tid": days})
    for r in rows:
        r["Y"] = r["TID"][:4]
    check("origin: the country by year and origin", "FOLK1C, all Denmark", {f"{y}|{h}": sum(origin[y][k][j] for k in codes) for y in origin for j, h in enumerate(kinds)}, total(rows, "Y", "HERKOMST"))
    check("origin: the three together, every municipality by year", "FOLK1A", {f"{y}|{k}": sum(origin[y][k]) for y in origin for k in codes}, size)

    G["checks"] = checks
    G["missing"] = {"years_not_in_the_table": absent, "cells_published_as_unknown": unknown,
                    "note": "The API leaves a cell of zero out of its answer, so a cell that is not there is written as 0 here; the totals above show that nothing else is lost."}
    G["about"] = {
        "pop": "pop[year][municipality] = people on 1 January in each of age_bands",
        "commute": "commute[year][i][j] = employed people at the end of November living in codes[i] and working in work_codes[j]; 950 is a workplace outside Denmark; men and women together"
                   + (f"; employed people by municipality of residence are checked against RAS210 for {ras[0]} to {ras[-1]} only" if absent["RAS210"] else "")
                   + (f"; the workplace totals by municipality are checked against PEND101 for {pend[0]} to {pend[-1]} only" if absent["PEND101"] else ""),
        "moves": "moves[period][b][i][j] = moves in the period (all its years added up) from codes[i] to codes[j] by people in move_bands[b]; men and women together; moves within a municipality are not in the table, so i = j is 0",
        "origin": "origin[year][municipality] = people on 1 January by origin_columns",
        "codes": "the 98 municipalities and Christiansø (411), which belongs to none; kom[code] = [name, region]",
        "rounding": "none: every number is the published count or a sum of published counts"}
    with open(OUT, "w") as f:
        json.dump(G, f, ensure_ascii=False, separators=(",", ":"))
    print("tables:", ", ".join(G["tables"]), "| missing years", absent, "| unknown cells", {t: len(v) for t, v in unknown.items()}, "| size", os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
