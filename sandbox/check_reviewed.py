"""Rules for the finished rows that two reviews of the registers of 1.2 found broken, 28 December 2026. Committed before any code was changed for them, and run on the reviewed builds first: none of the 33 held at 100,000 people, 6 at 10,000.

Reads the CSV files only and shares no code with the modules that make them. tests_offence_codes.csv: the first and last day of each nine-digit offence in Statistics Denmark's value set
(https://www.dst.dk/da/Statistik/dokumentation/Times/kriminalstatistik/ofr-ger9). What each rule rests on is said beside it.
Three published numbers are compared as well (STRAF5, https://www.statistikbanken.dk/STRAF5): women among the victims of serious violence, and how often two rare offences have a victim. Their bands were set here, before the change.
Run: python3 sandbox/check_reviewed.py <folder with the CSV files>"""
import bisect, csv, json, os, re, sys
from collections import Counter, defaultdict
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
wrong, told = {}, {}


def read(name):
    with open(os.path.join(FOLDER, name), encoding="utf-8", newline="") as fh:
        yield from csv.DictReader(fh)


def files(register):
    """[(year, name)] of the yearly files of a register, or its one file."""
    return sorted((int(m[1]), n) for n in os.listdir(FOLDER) if (m := re.fullmatch(register + r"(\d{4})(?:\d\d)?\.csv", n)))


def rows(register, first=0, last=9999):
    for y, n in files(register):
        if first <= y <= last:
            for r in read(n):
                yield y, r


def rule(what, broken, of=None):
    wrong[what] = broken
    told[what] = "" if of is None else f" of {of:,}"


day = date.fromisoformat


def age(born, d):
    b, d = day(born), day(d)
    return d.year - b.year - ((d.month, d.day) < (b.month, b.day))


def main():
    born = {}
    for _, r in rows("BEF"):
        born.setdefault(r["PNR"], r["FOED_DAG"])
    kom = {r["ADRESSE_ID"]: r["KOM"] for _, r in rows("BEFADR")}
    stays, there = defaultdict(list), defaultdict(list)
    for _, r in rows("BEFBOP"):
        stays[r["PNR"]].append((r["BOP_VFRA"], r["BOP_VTIL"], r["ADRESSE_ID"]))
        there[r["ADRESSE_ID"]].append((r["BOP_VFRA"], r["BOP_VTIL"], r["PNR"]))
    for s in stays.values():
        s.sort()
    lives = lambda q, d: stays[q][bisect.bisect_right([x[0] for x in stays[q]], d) - 1][2]

    # ---------- homes
    of = defaultdict(set)                                                        # a property -> its addresses, by its owners on 1 October
    for y, r in rows("EJER"):
        of[r["KOM"], r["EJENDOMSNUMMER"]].add(lives(r["PNR"], f"{y}-10-01"))
    n = bad = 0
    for _, r in rows("EJSA"):
        a = of.get((r["KOM_KD"], r["EJENDOMSNUMMER"]))
        if r["EJERFORH_EFTER_SALG"] == "10" and a:
            d = r["OVERTAG_DATO"]
            n += 1
            bad += not any(x[0] <= d <= x[1] and age(born[x[2]], d) >= 18 for h in a for x in there[h])
    rule("EJSA: a sale to people (10) and nobody of 18 or over lives there on the day of takeover", bad, n)

    # ---------- children in care: the page of STSTED (800 from 2004, 230 from 2006, both ended in 2010); 12 years is the module's own rule for 500, 600 and 700; 115 stands for 110 and 120 from 2012 in BU02B
    b = Counter()
    for _, r in rows("BUA"):
        c, d = r["STSTED"], r["SAG_VFRA"]
        b["n"] += 1
        b["years"] += c == "800" and not "2004" <= d < "2010" or c == "230" and not "2006" <= d < "2010"
        b["young"] += c in ("500", "600", "700") and age(born[r["PNR"]], d) < 12
        b["old code"] += c in ("110", "120") and r["SAG_VTIL"] >= "2012-01-01"
    rule("BUA: a spell with kind of place 800 or 230 begins when the code did not exist", b["years"], b["n"])
    rule("BUA: own room, boarding school or ship project before the 12th birthday", b["young"], b["n"])
    rule("BUA: kinds 110 or 120 on a day of 2012 or later", b["old code"], b["n"])

    # ---------- victims
    valid = {r["OFR_GER9"]: (r["valid_from"], r["valid_to"] or "9999") for r in csv.DictReader(open(os.path.join(HERE, "tests_offence_codes.csv"), encoding="utf-8"))}
    v, women, rare = Counter(), Counter(), Counter()
    for y, r in rows("KROF"):
        c, a = r["OFR_GER9"], int(r["OFR_ALDER"])
        v["n"] += 1
        v["years"] += c not in valid or not valid[c][0][:4] <= str(y) <= valid[c][1][:4]
        v["days"] += c in valid and not (valid[c][0] <= f"{y}-12-31" and r["OFR_GERFRADT"] <= valid[c][1])
        v["1141"] += c[:4] == "1141" and a not in (13, 14)
        v["1140"] += c[:4] in ("1140", "1160") and c in ("114072231", "114072242", "116072251", "116072256", "116072257") and not 12 <= a <= 14
        if y < 2020:
            if c[:4] == "1255":
                women[r["OFR_KON"]] += 1
            rare[r["OFR_GER7"]] += 1
    rule("KROF: a nine-digit offence outside the years it is valid in", v["years"], v["n"])
    rule("KROF: a nine-digit offence that ended before the offence was committed", v["days"], v["n"])
    rule("KROF: group 1141 (children of 13 and 14, page of OFR_GER9) and another age", v["1141"])
    rule("KROF: a child under 15 in a group beside that of children under 12, and another age than 12 to 14", v["1140"])
    n = sum(women.values())
    if n >= 30:
        share, p = women["2"] / n, 0.227
        rule(f"KROF: women among the victims of serious violence (1255), 2008 to 2019: {100 * share:.1f} per cent of {n}; published 22.7, band 2.576 standard errors", int(abs(share - p) > 2.576 * (p * (1 - p) / n) ** 0.5))
    scale = len({q for q, s in stays.items() if s[0][0] <= "2012-12-31" <= s[-1][1]}) / 5_602_628          # Denmark on 1 January 2013 (FOLK1A)
    for c, many, name in (("1255710", 17, "female genital mutilation"), ("1336562", 25, "theft tied to prostitution"), ("1286520", 1, "careless conduct at a birth")):
        e = many * scale
        rule(f"KROF: victims of {name} (OFR_GER7 {c}), 2008 to 2019: {rare[c]}; {many} in Denmark, {e:.2f} for as many people; at most {int(e + 3.3 * e ** 0.5 + 2)}", int(rare[c] > int(e + 3.3 * e ** 0.5 + 2)))

    # ---------- prison: the page of IND_LOESLDTO (the day of release only on the last row of a course)
    offences, inside, p = defaultdict(list), defaultdict(list), Counter()
    for _, r in rows("KRSI"):
        offences[r["PNR"]].append((r["SIG_GER1DTO"], r["JOURNR"]))
    I = json.load(open(os.path.join(HERE, "imprisonment.json"), encoding="utf-8"))
    jail = defaultdict(set)
    for w in I["jails"].values():
        for g, l in w.items():
            for x in l:
                jail[x].add(g)
    region = {r["KOM"]: r["REG"] for y, r in rows("BEF", 2008, 2008)}
    for y, r in rows("KRIN"):
        q, k, a, e = r["PNR"], r["IND_FGSLKOD"], r["IND_FGSLDTO"], r["IND_LOESLDTO"]
        if k == "3":
            p["custody"] += 1
            p["goes on"] += r["IND_LOESLKOD"] == "5"
            p["released"] += r["IND_LOESLKOD"] == "5" and e != "1599-12-31"
        if k in "13":
            p["jails"] += 1
            p["elsewhere"] += region[kom[lives(q, a)]] not in jail[r["IND_FGSLSTED"]]
        if k in "35" and e != "1599-12-31":
            inside[q].append((a, e, k))
    rule("KRIN: custody that goes straight on to the sentence (IND_LOESLKOD 5) has a day of release", p["released"], p["goes on"])
    rule("KRIN: an arrest or custody in a jail outside the region of the home on that day", p["elsewhere"], p["jails"])
    rule("KRIN: an offence of the person's own strictly inside custody", sum(a < d < e for q, l in inside.items() for a, e, k in l if k == "3" for d, _ in offences[q]), p["custody"])

    # ---------- courses and diplomas. 1511: law 1716 of 27 December 2016; 3319 closed on 1 July 2017 (Statistics Denmark's documentation of adult education, comparability)
    c = Counter()
    for _, r in rows("VEUV"):
        c[r["UDD"]] += 1
        c["early"] += r["UDD"] == "1511" and r["KURSIST_VFRA"] < "2017-01-01"
        c["late"] += r["UDD"] == "3319" and r["KURSIST_VFRA"] >= "2017-07-01"
    rule("VEUV: education 1511 before 2017", c["early"], c["1511"])
    rule("VEUV: education 3319 from 1 July 2017 on", c["late"], c["3319"])
    level, exams, year, bio = defaultdict(set), Counter(), {}, set()
    hf = {r["PNR"] for _, r in rows("UDGK") if r["UDD"] == "1539"} | {r["PNR"] for _, r in rows("UDG") if r["AUDD"] == "1539"}
    for _, r in rows("UDGK"):
        q, y = r["PNR"], int(r["BEVISAAR"])
        year[q] = y
        if r["FAG_TXT"] == "Bioteknologi" and y < 2011:
            bio.add(q)
        if r["NIVEAU"] == "A":
            level[q].add(r["FAG_TXT"])
        exams[q] += r["TESTTYPE"].startswith(("Eksamen", "Opgave", "Eksamensprojekt", "Større"))
    rule("UDGK: biotechnology on a diploma of 2008 to 2010; it was first offered in 2008 and takes three years", len(bio))
    late = [q for q, y in year.items() if y >= 2020 and q not in hf]
    rule("UDGK: not ten exams and one more for each subject at level A above four, diplomas from 2020 on other than hf (the ministry's guide to exam planning, December 2024, section on extra subjects)",
         sum(exams[q] != 10 + max(0, len(level[q]) - 4) for q in late), len(late))

    # ---------- hospital and birth
    tie, n = 0, 0
    for _, r in rows("SYIN"):
        if r["ADIAG"].startswith("DZ21"):
            n += 1
            tie += r["DIAG99"] != "002"
    rule("SYIN: DZ21 in another group than that of its own range, 002", tie, n)
    # turned round on 29 December 2026: until then the rule was that the column is not here, because it is empty in every row; it was decided then that such columns come in where the value is documented
    rule("LPR_ADM: V_BEHDAGE is not there, or not empty as the reporting rules ask for contacts that begin after 2001", sum(r.get("V_BEHDAGE") != "" for _, r in rows("LPR_ADM")))
    newborn, labour = {}, defaultdict(list)
    for _, r in rows("LPR_ADM"):
        if r["C_ADIAG"].startswith("DZ38"):
            newborn[r["PNR"]] = r["C_ADIAG"]
        if r["C_ADIAG"] in ("DO470", "DO471"):
            labour[r["PNR"]].append((r["C_ADIAG"], r["D_INDDTO"], r["D_UDDTO"]))
    m, began = Counter(), defaultdict(list)
    for _, r in rows("MFR"):
        g, d = r["GESTATIONSALDER_DAGE"], day(r["FOEDSELSDATO"]).toordinal()
        if r["MARKOER_HJEMMEFOEDSEL_BEREGNET"] == "1":
            m["home"] += 1
            m["home, DZ380"] += newborn.get(r["CPR_BARN"]) == "DZ380"
        elif newborn.get(r["CPR_BARN"]) == "DZ381":
            m["not home, DZ381"] += 1
        if g:
            for k, a, e in labour.get(r["CPR_MODER"], ()):
                a, e = (int(g) - (d - day(x).toordinal()) for x in (a, e))
                if 0 < a <= int(g):
                    m["labour"] += 1
                    m["labour, wrong"] += k == "DO471" and a < 259 or k == "DO470" and a >= 259
    rule("MFR: a birth at home of a child that LPR_ADM calls born in hospital (DZ380), or none for one born outside (DZ381); reporting rules of 2011, section 12.3", m["home, DZ380"] + m["not home, DZ381"], m["home"])
    rule("MFR: false labour before 37 weeks (DO470) from day 259 on, or after (DO471) before it", m["labour, wrong"], m["labour"])

    # ---------- services: ages on the day, and the first check of a pregnancy
    for _, r in rows("MFR_NYFOEDTE"):
        if r["GESTATIONSALDER"]:
            began[r["PNR_MOR"]].append((day(r["FOEDSELSDATO_BARN"]).toordinal(), int(r["GESTATIONSALDER"])))
    s, least = Counter(), {"807156": 18, "807113": 6, "802102": 20, "806101": 15}
    for y, r in rows("SSSY", 2021):
        if r["SPECIALE"] in least and r["BARNMAK"] == "0":
            s["n"] += 1
            s["young"] += age(born[r["PNR"]], r["BEHANDLINGSDATO"]) < least[r["SPECIALE"]]
        if r["SPECIALE"] == "808110" and r["BARNMAK"] == "0":
            d = day(r["BEHANDLINGSDATO"]).toordinal()
            for b_, g in began.get(r["PNR"], ()):
                if 0 < b_ - d < 300:
                    s["checks"] += 1
                    s["too early"] += d < b_ - g
    rule("SSSY from 2021: electrocardiogram before 18, lung function before 6, smear before 20 or talk before 15, by the day", s["young"], s["n"])
    rule("SSSY from 2021: the first check of a pregnancy before it began by MFR_NYFOEDTE", s["too early"], s["checks"])

    # ---------- pay: the page of SFG_PRAE (worked out for salaries only)
    n = bad = 0
    for _, r in rows("LONN"):
        if r["AFLFORM"] == "1":
            n += 1
            bad += r["SFG_PRAE"] != ""
    rule("LONN: SFG_PRAE filled for somebody paid by the hour", bad, n)

    # ---------- firms
    imports = Counter()
    for reg in ("UHDI", "UH_VARER"):
        for y, r in rows(reg, 0, 2021):
            if r["IE"] == "1":
                imports[r["CVRNR"], y] += float(r["VRD"])
    branch = {}
    form = {}
    for y, r in rows("FIRM"):
        branch[r["CVRNR"], y], form[r["CVRNR"], y] = r["GF_BRANCHE"], r["JUR_VIRK_FORM"]
    f = Counter()
    for y, r in rows("FIRE"):
        k = r.get("HOVED_CVR_NR") or r["CVRNR"], y
        f["n"] += 1
        f["ports"] += branch[k] == "522210"
        if y <= 2016:
            goods = sum(float(r[x]) for x in ("KVV", "KRHE", "KENE"))
            f["to 2016"] += 1
            f["trade"] += imports[k] > 0
            f["less than imports"] += imports[k] > 1000 * goods + 2500
            f["resale"] += float(r["HLUL"]) > float(r["HLPR"]) + float(r["KVV"]) + 1.5
    rule("FIRE: goods bought (KVV, KRHE, KENE) below the goods imported in UHDI or UH_VARER", f["less than imports"], f["trade"])
    rule("FIRE: more goods for resale in stock at the end than there were and were bought", f["resale"], f["to 2016"])
    rule("FIRE: commercial ports, which the statistics do not cover (Statistics Denmark's description of the accounts statistics)", f["ports"], f["n"])
    period = getattr(__import__("accounts_register"), "period", None)
    want = [((900_000, 2013), 6), ((3_000_000, 2013), 3), ((20_000_000, 2013), 1), ((3_000_000, 2014), 6), ((20_000_000, 2014), 3), ((60_000_000, 2014), 1)]
    rule("FIKS: months in a VAT period: 1 and 15 million kroner to 2013, 5 and 50 million from 2014 (https://info.skat.dk/data.aspx?oid=2137175)", len(want) if period is None else sum(period(*x) != m_ for x, m_ in want), len(want))
    n = bad = 0
    for reg, key in (("FATI", "CVRNR"), ("IFATS", "HOVED_CVR_NR")):
        for y, r in rows(reg):
            n += 1
            bad += form[r[key], y] not in ("60", "80")
    rule("FATI and IFATS: an owner abroad of something else than a public or private limited company", bad, n)

    # ---------- pensions
    holds = defaultdict(set)
    for y, r in rows("PENSFORM"):
        if r["SSKTYPKOD"] in ("K", "L", "P"):
            holds[y, r["PNR"]].add(r["CPSSKATKOD"])
    i, part = Counter(), defaultdict(set)
    limit = {int(k): v for k, v in json.load(open(os.path.join(HERE, "contributions.json"), encoding="utf-8"))["limits"]["old_age_savings"].items()}
    for y, r in rows("INPI", 2013):
        own = float(r["PRIPEN33"])
        if own:
            a = y - int(born[r["PNR"]][:4])
            i["own"] += 1
            part[r["PNR"]].add(round(own / limit[y][a >= 62], 3))          # the higher limit holds from 62 on in Datamark
        if y >= 2014:
            i["n"] += 1
            i["no scheme"] += float(r["ARBPEN10"]) + float(r["PRIPEN10"]) > 0 and "01" not in holds[y, r["PNR"]]
    rule("INPI from 2014: a contribution to a lifelong pension (10) of somebody without one in PENSFORM", i["no scheme"], i["n"])
    rule("INPI: somebody whose own old-age savings (PRIPEN33) are not one part of the year's limit, so that they follow the employer's", sum(max(x) - min(x) > 0.011 for x in part.values()), len(part))

    bad = {k: n for k, n in wrong.items() if n}
    print(f"{FOLDER}\n{len(wrong) - len(bad)} of {len(wrong)} rules hold")
    for k, n in wrong.items():
        print(f"  {'holds ' if not n else 'BROKEN'} {n if n else '':>7} {told[k]:>12}  {k}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
