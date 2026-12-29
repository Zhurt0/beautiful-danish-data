"""Tests of psychiatry (PSYK_ADM, PSYK_DIAG, PSYK_PERS) and of the birth registers (MFR, MFR_NYFOEDTE) against published numbers, and a second reading of their rows.

The list is tests_psychiatry_births.csv; this program counts and compares. Both were committed before the first line of psychiatry_register.py and
births_register.py in this repository and before any build with them. Prototypes outside the repository had been run on the same people: tests of kind "seen" were
compared with them, tests of kind "new" with nothing. No band was changed.

THE TESTS
- G, S, O, F, A, P, Q (psychiatry). A patient of a year has an inpatient stay in PSYK_ADM that ends in it, a visit in PSYK_PERS in it, or a contact in LPR_ADM of that year with a main
  diagnosis in chapter F: the Danish Health Data Authority counts people with such a diagnosis on a medical ward as psychiatric. Region and age: BEF of the December before.
  The ten kinds of diagnosis are those of the Authority's workbook (sheet Koder); main and further diagnoses count, in both registers. "In ten years": 2008 to 2017.
- M, C, W (births). W takes the children born at 259 days or later whose mother has no DO82; Denmark's number is for planned vaginal births, head first, of one child.
- Band: 2.576 standard errors of a binomial count (99 per cent), for the people of Datamark at 100,000.
- Not here: the numbers the draw is set on (the ten kinds of diagnosis in ten years for all of Denmark, first contacts of 2018, patients and visits a year) and
  children small or large for their weeks: the growth curve the published shares rest on (Marsal and others 1996) was not found in a source that can be opened.
- A miss stays a miss: neither the recipe nor a band is changed to pass a test.

THE ROWS (these must hold at every size; exit code 1 if one does not). Codes in use are read from patients.json (Statistics Denmark's list), allowed main
diagnoses from table 8.1 of the reporting rules (https://cdn1.gopublic.dk/sundhedsdatastyrelsen/media/15747/FI%202016%202%20VEJL.pdf), substances from section 4.2.9 of the technical part.

Run: python3 sandbox/check_psychiatry_births.py [<folder of CSVs>]     (for another size than 100,000 people the tests are shown without a verdict)"""
import csv, datetime, json, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
YEARS = range(2008, 2019)
KINDS = {"F1": r"DF9[12]", "F2": r"DF90[0189]|DF988", "F3": r"DF3", "F4": r"DF4[01]|DF93", "F5": r"DF84[01589]", "F6": r"DF7|DR418", "F7": r"DF42", "F8": r"DF2", "F9": r"DF50", "F10": r"DF43"}
KINDS = {k: re.compile(v) for k, v in KINDS.items()}
ALLOWED = re.compile(r"DF|DZ004|DZ03[289]|DZ046|DZ70[012389]|DZ71[0145689]|DZ749|DZ765|DZ81[0-48]|DZ843|DZ86[45]|DZ914")
SUBSTANCE = re.compile(r"DT40[0-57-8]$|DT40[23456][A-Z]$|DT409[A-Z]$|DT430A$|DT436[A-Z]$|DT438|DT439")
REGIONS = {"G1": "81", "G2": "82", "G3": "83", "G4": "84", "G5": "85"}
day = datetime.date.fromisoformat


def years(a, b):
    """Full years from one day to another."""
    return int(b[:4]) - int(a[:4]) - (b[5:] < a[5:])


def main(folder):
    def read(f):
        return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8", newline=""))
    wrong = Counter()
    # ---------- who there is
    born, sex, kom, reg, age = {}, {}, {}, {}, {}
    for y in range(2007, 2026):
        for r in read(f"BEF{y}12.csv"):
            q = r["PNR"]
            born[q], sex[q] = r["FOED_DAG"], r["KOEN"]
            kom[q, y] = f"{int(r['KOM']):03d}"
            if y in (2009, 2015, 2017):
                reg[q, y + 1], age[q, y + 1] = r["REG"], int(r["ALDER"])
    people = sum(1 for _ in read("BEF200712.csv"))
    dead = {r["PNR"]: r["DODDATO"] for r in read("DOD2025.csv")}
    child = {r["PNR"]: r for r in read("FTBARN2025.csv")}
    kids = defaultdict(set)
    for r in child.values():
        if r["MOR1"]:
            kids[r["MOR1"]].add(r["FOED_DAG"])
    in_use = {c[0]: (c[1], c[2] or "9999") for v in json.load(open(os.path.join(HERE, "patients.json"), encoding="utf-8"))["codes"].values() for c in v}

    def home(q, d):
        """The municipalities a person can have lived in on a day, as far as two Decembers tell."""
        y = int(d[:4])
        return {kom.get((q, max(2007, y - 1))), kom.get((q, max(2007, y)))}
    # ---------- the patient register
    somatic, f_patient, wards, other, delivery = defaultdict(set), defaultdict(set), defaultdict(list), 0, {}
    before, small, tests_of = defaultdict(list), defaultdict(set), defaultdict(list)            # tests_of: person -> first day of a contact and a diagnosis of it, both registers
    for y in YEARS:
        owner = {}
        for r in read(f"LPR_ADM{y}.csv"):
            q, c, a, b = r["PNR"], r["C_ADIAG"], r["D_INDDTO"], r["D_UDDTO"]
            other = max(other, int(r["RECNUM"]))
            owner[r["RECNUM"]] = (q, a)
            if r["C_PATTYPE"] == "0":
                wards[q].append((a, b))
            elif r["C_PATTYPE"] == "2":
                somatic[y].add(q)
            if c[:2] == "DF":
                f_patient[y].add((q, r["C_PATTYPE"]))
            if c[:2] == "DO" and "DO80" <= c[:4] <= "DO83":
                for k in kids.get(q, ()):
                    if a <= k <= b:
                        delivery[q, k] = c
            if "DO10" <= c[:4] <= "DO48":
                before[q].append((a, c))
            if c[:4] == "DP07":
                small[q].add(c[:5])
        for r in read(f"LPR_DIAG{y}.csv"):
            if r["C_DIAG"][:2] in ("DF", "DR"):
                q, a = owner[r["RECNUM"]]
                tests_of[q].append((a, r["C_DIAG"]))
            if r["C_DIAG"][:4] == "DP07":
                small[owner[r["RECNUM"]][0]].add(r["C_DIAG"])
    # ---------- psychiatry
    contact, stays, by_year, numbers = {}, defaultdict(list), defaultdict(set), []
    for r in read("PSYK_ADM2019.csv"):
        q, n, t, c, a, b = r["PNR"], int(r["RECNUM"]), r["C_PATTYPE"], r["C_ADIAG"], r["D_INDDTO"], r["D_UDDTO"]
        numbers.append(n)
        if q not in born:
            wrong["PSYK_ADM: somebody who is not in BEF"] += 1
            continue
        contact[n] = (q, t, a, b, c)
        wrong["PSYK_ADM: before the birth, on or after the day of death, or ending before it begins"] += a < born[q] or b >= dead.get(q, "9999") or b < a
        wrong["PSYK_ADM: a contact that does not end in 2008 to 2018"] += not "2008" <= b[:4] <= "2018"
        wrong["PSYK_ADM: a kind of patient or an end of the contact that cannot be"] += t not in ("0", "2") or r["C_UDM"] not in (("1", "A", "F") if t == "0" else ("1",))
        wrong["PSYK_ADM: a main diagnosis that is not allowed, not in use on the last day, or not of five characters"] += not ALLOWED.match(c) or len(c) != 5 or not in_use.get(c, ("9", "0"))[0] <= b <= in_use.get(c, ("9", "0"))[1]
        old = years(born[q], b)
        wrong["PSYK_ADM: childbed without a birth in the 180 days before"] += c[:4] == "DF53" and not any(0 <= (day(b) - day(k)).days and (day(a) - day(k)).days <= 180 for k in kids.get(q, ()))
        wrong["PSYK_ADM: dementia before 50, psychosis or alcohol before 10, or ADHD of childhood given the wrong age"] += "DF00" <= c[:4] <= "DF03" and old < 50 or "DF10" <= c[:4] <= "DF29" and old < 10 or c[:4] == "DF60" and old < 14
        wrong["PSYK_ADM: V_SENGDAGE"] += r["V_SENGDAGE"] != (str(max(1, (day(b) - day(a)).days)) if t == "0" else "")
        wrong["PSYK_ADM: V_ALDER"] += r["V_ALDER"] != str(years(born[q], a))
        wrong["PSYK_ADM: C_KOM"] += r["C_KOM"] not in home(q, a)
        if t == "0":
            stays[q].append((a, b, r["C_UDM"], n))
            by_year[int(b[:4])].add((q, "0"))
    wrong["PSYK_ADM: a number twice, or one that is in LPR_ADM"] += len(numbers) - len(set(numbers)) + sum(n <= other for n in numbers)
    somewhere = {}
    for q, l in stays.items():
        l.sort(key=lambda x: (x[0], x[3]))
        for x, z in zip(l, l[1:]):
            wrong["PSYK_ADM: two stays at once"] += z[0] < x[1] or z[0] == x[1] and x[2] != "F"
            wrong["PSYK_ADM: no ward after one that was left for another"] += x[2] == "F" and z[0] != x[1]
        wrong["PSYK_ADM: no ward after one that was left for another"] += l[-1][2] == "F"
        wrong["PSYK_ADM: a stay over a birth of the woman"] += any(a <= k <= b for a, b, *_ in l for k in kids.get(q, ()))
        wrong["PSYK_ADM: a stay while the person lies in a somatic hospital"] += any(a <= f and e <= b for a, b, *_ in l for e, f in wards.get(q, ()))
        somewhere[q] = [(a, b) for a, b, *_ in l]
    diag = defaultdict(list)
    for r in read("PSYK_DIAG2019.csv"):
        n = int(r["RECNUM"])
        diag[n].append((r["C_DIAGTYPE"], r["C_DIAG"]))
        wrong["PSYK_DIAG: a substance missing, too much, or not allowed"] += (r["C_DIAG"][:4] in ("DF11", "DF15", "DF16")) != bool(r["C_TILDIAG"]) or bool(r["C_TILDIAG"]) and not SUBSTANCE.match(r["C_TILDIAG"])
        if n in contact:
            q, t, a, b, _ = contact[n]
            tests_of[q].append((a, r["C_DIAG"]))
            wrong["PSYK_DIAG: a further diagnosis that is not in use, or does not fit"] += r["C_DIAGTYPE"] != "A" and (r["C_DIAG"][:2] != "DF" or not in_use.get(r["C_DIAG"], ("9", "0"))[0] <= b <= in_use.get(r["C_DIAG"], ("9", "0"))[1]
                                                                                                                 or "DF00" <= r["C_DIAG"][:4] <= "DF03" and years(born[q], b) < 50 or r["C_DIAG"][:4] == "DF53")
    wrong["PSYK_DIAG: contacts missing or too many"] += len(set(diag) ^ set(contact))
    for n, d in diag.items():
        wrong["PSYK_DIAG: not one main diagnosis, or not the one of PSYK_ADM"] += n in contact and [c for k, c in d if k == "A"] != [contact[n][4]]
        wrong["PSYK_DIAG: a code twice, or a kind other than A and B"] += len({c for _, c in d}) != len(d) or any(k not in "AB" for k, _ in d)
    visits = defaultdict(list)
    for r in read("PSYK_PERS2019.csv"):
        visits[int(r["RECNUM"])].append(r["D_AMBDTO"])
    wrong["PSYK_PERS: visits of a contact that is not there or not an outpatient's, or no visits of one that is"] += len(set(visits) ^ {n for n, v in contact.items() if v[1] == "2"})
    n_visits = Counter()
    for n, v in visits.items():
        if n not in contact:
            continue
        q, _, a, b, _ = contact[n]
        wrong["PSYK_PERS: the first and last visit are not the dates of the contact"] += (min(v), max(v)) != (a, b)
        wrong["PSYK_PERS: two visits of a contact on one day"] += len(set(v)) != len(v)
        wrong["PSYK_PERS: a visit at a weekend"] += sum(day(d).weekday() > 4 for d in v)
        wrong["PSYK_PERS: a visit during a stay in psychiatry"] += sum(e <= d <= f for d in v for e, f in somewhere.get(q, ()) )
        wrong["PSYK_PERS: a visit while the person lies in a somatic hospital"] += sum(e <= d <= f for d in v for e, f in wards.get(q, ()))
        for d in v:
            n_visits[d[:4]] += 1
            by_year[int(d[:4])].add((q, "2"))
    # ---------- births
    births, last, n_mfr = {}, {}, Counter()

    def birth(what, q, mother, father, when, s, days, parity, weight, length, apgar, bmi, blank):
        """What both birth registers must say about a child. blank: how "not stated" is written."""
        r = child.get(q)
        n_mfr[what] += 1
        if r is None or q in births:
            wrong[f"{what}: a child that is not in FTBARN, or twice"] += 1
            return
        births[q] = (when, mother, days, weight, apgar)
        wrong[f"{what}: other parents, day or sex than in FTBARN"] += (mother, father, when, s) != (r["MOR1"], r["FAR1"], r["FOED_DAG"], {"1": "M", "2": "K"}[r["KOEN"]])
        older = sorted(k for k in kids[mother] if k < when)
        wrong[f"{what}: PARITET is not the number of birthdays of the mother's children"] += parity != str(len(older) + 1)
        gap = (day(when) - day(older[-1])).days if older else 999
        d = None if days in ("", "-1") else int(days)
        wrong[f"{what}: a pregnancy shorter than 154 or longer than 300 days"] += d is not None and not 154 <= d <= 300
        wrong[f"{what}: a pregnancy that begins less than 30 days after the last birth"] += d is not None and d > gap - 30
        wrong[f"{what}: a weight or length that cannot be"] += weight != blank and not 300 <= int(weight) <= 7000 or length != blank and not 20 <= int(length) <= 65
        wrong[f"{what}: an Apgar score that cannot be"] += apgar not in [str(k) for k in range(11)] + ["99" if blank == "" else "-1"]
        wrong[f"{what}: a BMI that cannot be"] += bmi not in ("", "-1.0") and not (re.fullmatch(r"\d\d\.\d", bmi) and 14 <= float(bmi) <= 60)
        if bmi not in ("", "-1.0"):
            wrong[f"{what}: a mother's BMI that moves by more than 2 between two births"] += any(abs(float(bmi) - x) > 2.001 for x in last.get(mother, [])[-1:])
            last.setdefault(mother, []).append(float(bmi))
    for y in YEARS:
        for r in sorted(read(f"MFR{y}.csv"), key=lambda r: r["FOEDSELSDATO"]):
            q, m, when = r["CPR_BARN"], r["CPR_MODER"], r["FOEDSELSDATO"]
            birth("MFR", q, m, r["CPR_FADER"], when, r["KOEN_BARN"], r["GESTATIONSALDER_DAGE"], r["PARITET"], r["VAEGT_BARN"], r["LAENGDE_BARN"], r["APGARSCORE_EFTER5MINUTTER"], r["BMI_MODER"], "")
            wrong["MFR: a child in the file of another year"] += when[:4] != str(y) or r["FOEDSELSAAR"] != str(y)
            wrong["MFR: the age of a parent"] += r["ALDER_MODER"] != str(years(born[m], when)) or r["ALDER_FADER"] != (str(years(born[r["CPR_FADER"]], when)) if r["CPR_FADER"] in born else "")
            wrong["MFR: the municipality of the mother"] += r["BOPAELSKOMMUNE_MODER"] not in home(m, when)
            wrong["MFR: a smoking code that does not exist"] += r["RYGERSTATUS_MODER"] not in ("00", "10", "11", "20", "21", "22", "23", "99")
            code = delivery.get((m, when), "")
            wrong["MFR: not the diagnosis of the delivery in LPR_ADM"] += r["FOEDSELSDIAGNOSE_MODER"] != code
            wrong["MFR: a caesarean without DO82, or DO82 without one"] += r["MARKOER_KEJSERSNIT"] != ("1" if code[:4] == "DO82" else "")
            wrong["MFR: a birth at home and in hospital"] += r["MARKOER_HJEMMEFOEDSEL_BEREGNET"] not in ("", "1") or r["MARKOER_HJEMMEFOEDSEL_BEREGNET"] == "1" and code != ""
            wrong["MFR: bed days of a mother without a delivery in hospital, or none with one"] += (r["SENGEDAGE_BEREGNET_MODER"] != "") != (code != "")
            d = r["GESTATIONSALDER_DAGE"]
            wrong["MFR: DP073 (born early) with 37 weeks or more"] += "DP073" in small.get(q, ()) and d != "" and int(d) >= 259
            wrong["MFR: DP071 (low weight) with 2,500 g or more"] += "DP071" in small.get(q, ()) and r["VAEGT_BARN"] != "" and int(r["VAEGT_BARN"]) >= 2500
            for a, c in before.get(m, ()):
                x = (day(when) - day(a)).days
                if d != "" and 0 < x <= 260:
                    wrong["MFR: a contact for the pregnancy before it was 30 days old"] += int(d) - x < 30
                    wrong["MFR: overdue (DO48) before 41 weeks"] += c[:4] == "DO48" and int(d) - x < 287
            gone = dead.get(q, "9999")
            lived = (day(gone) - day(when)).days if gone < "9999" else 9999
            wrong["MFR: the death of the child is not that of DOD"] += (r["DOEDSDATO_BARN"], r["ALDERVEDDOED_DAGE_BARN"]) != ((gone, str(lived)) if lived <= 364 else ("", ""))
    for r in sorted(read("MFR_NYFOEDTE2025.csv"), key=lambda r: r["FOEDSELSDATO_BARN"]):
        q, m, f, when = r["PNR_BARN"], r["PNR_MOR"], r["PNR_FAR"], r["FOEDSELSDATO_BARN"]
        birth("MFR_NYFOEDTE", q, m, f, when, r["KOEN_BARN"], r["GESTATIONSALDER"], r["PARITET"], r["VAEGT_BARN"], r["LAENGDE_BARN"], r["APGARSCORE"], r["BMI_MOR"], "-1")
        wrong["MFR_NYFOEDTE: a child born before 2019, or in another year"] += when < "2019" or r["FOEDSELSAAR"] != when[:4]
        wrong["MFR_NYFOEDTE: weeks that are not the days"] += r["GESTATIONSALDERUGER"] != ("" if r["GESTATIONSALDER"] == "" else str(int(r["GESTATIONSALDER"]) // 7))
        wrong["MFR_NYFOEDTE: birthday or age of a parent"] += (r["FOEDSELSDATO_MOR"], r["ALDER_MOR"]) != (born[m], str(years(born[m], when))) or (r["FOEDSELSDATO_FAR"], r["ALDER_FAR"]) != ((born[f], str(years(born[f], when))) if f in born else ("", ""))
        wrong["MFR_NYFOEDTE: the municipality of the mother"] += f"{int(r['BOPAELSKOMMUNE_MOR']):03d}" not in home(m, when)
    wrong["births: a child of 2008 to 2025 is missing"] += len({q for q, r in child.items() if r["FOED_DAG"] >= "2008"} ^ set(births))
    bad = {k: v for k, v in wrong.items() if v}
    kinds = Counter(v[1] for v in contact.values())
    print(f"{folder}\nPSYK_ADM {len(numbers):,} rows ({kinds['0']:,} inpatient, {kinds['2']:,} outpatient) of {len({v[0] for v in contact.values()}):,} people, PSYK_DIAG {sum(map(len, diag.values())):,}, PSYK_PERS {sum(map(len, visits.values())):,}; "
          + ", ".join(f"{k} {v:,}" for k, v in n_mfr.items()))
    print(f"the rows: {len(wrong) - len(bad)} of {len(wrong)} rules hold" + "".join(f"\n  BROKEN {v:,} times: {k}" for k, v in bad.items()))

    # ---------- the published numbers
    def patients(y, only=None):
        return {q for q, t in by_year[y] | {(q, "0" if t == "0" else "2") for q, t in f_patient[y]} if only in (None, t)}

    def in_ten(pattern, until):
        """People with a diagnosis of the kind in a contact that began in the ten years before the day (the files begin in 2008; some contacts in them began earlier)."""
        return {q for q, l in tests_of.items() for a, c in l if "2008" <= a < until and pattern.match(c)}
    any_kind = re.compile("|".join(p.pattern for p in KINDS.values()))
    alive = {q for q, y in reg if y == 2018}
    ten = in_ten(any_kind, "2018") & alive

    def first_2016(p):
        return len({q for q, l in tests_of.items() if any(a[:4] == "2016" and p.match(c) for a, c in l)} - in_ten(p, "2016"))
    lb = Counter()
    for k, v in kids.items():
        for n, d in enumerate(sorted(v), 1):
            lb[d[:4], min(n, 4)] += 1
    term = [(w, a) for q, (when, m, d, w, a) in births.items() if when < "2016" and d not in ("", "-1") and int(d) >= 259 and delivery.get((m, when), "")[:4] != "DO82"]
    pct = lambda n, d: round(100 * n / max(1, d), 2)
    outside = {q for q, t in by_year[2018] if t == "2"}
    got = {"S1": len(in_ten(re.compile("DF20"), "2018") & alive), "O1": pct(len(outside & somatic[2018]), len(outside)), "F11": first_2016(any_kind),
           "P11": sum(sex[q] == "2" for q in ten), "P12": sum(sex[q] == "1" for q in ten), "P13": sum(age[q, 2018] <= 18 for q in ten), "P14": sum(age[q, 2018] > 18 for q in ten),
           "C1": sum(c[:4] == "DO82" and k < "2016" for (_, k), c in delivery.items()), "C2": sum(v for (y, n), v in lb.items() if "2008" <= y <= "2015" and n == 1),
           "W1": pct(sum(w != "" and int(w) < 2500 for w, _ in term), sum(w != "" for w, _ in term)), "W2": pct(sum(int(a) < 7 for _, a in term), sum(a != "99" for _, a in term)),
           **{k: first_2016(p) for k, p in KINDS.items()}}
    for j, r in enumerate(REGIONS.values(), 1):
        got[f"G{j}"] = sum(reg.get((q, 2010)) == r for q in patients(2010))
        got[f"G{j + 5}"] = sum(reg.get((q, 2018)) == r for q in patients(2018))
        got[f"A{j}"] = sum(reg[q, 2018] == r for q in ten)
    for j, (a, b) in enumerate(((19, 39), (40, 64), (65, 74), (75, 84), (85, 125)), 1):
        for k, w in ((j, "0"), (j + 5, None)):
            got[f"Q{k}"] = sum(a <= age.get((q, 2018), -1) <= b for q in patients(2018, w))
    for j, (y, n) in enumerate(((y, n) for y in ("2008", "2013", "2018", "2022") for n in (1, 2, 3, 4)), 1):
        got[f"M{j}"] = lb[y, n]
    score = Counter()
    for t in csv.DictReader(open(os.path.join(HERE, "tests_psychiatry_births.csv"), encoding="utf-8")):
        v = got[t["id"]]
        ok = "    " if people != PEOPLE else "pass" if float(t["lowest"]) <= v <= float(t["highest"]) else "MISS"
        score[t["kind"], ok] += 1
        print(f"{t['id']:<4} {ok} {v:>7}  expected {t['expected']:>7}  band {t['lowest']} to {t['highest']}  {t['kind']}  {t['what']}, {t['year']}  [{t['note']}]")
    if people == PEOPLE:
        print("; ".join(f"{k}: {score[k, 'pass']} of {score[k, 'pass'] + score[k, 'MISS']} pass" for k in ("new", "seen")))
    else:
        print(f"{people:,} people: the bands hold for {PEOPLE:,} only, so there is no verdict")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
