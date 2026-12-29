"""Tests of the victims (KROF) and of arrests, custody and prison terms (KRIN): a second reading of their finished rows, and published numbers the draw does not use.

The list is tests_crime.csv; this program counts and compares. Both were committed before the first line of victims_register.py and imprisonment_register.py and before any build with them.

THE ROWS are read from the CSV files again by code that shares nothing with the two modules, and held against KRAN, KRSI, KRAF, BEF, BEFBOP, BEFADR, DOD, LPR_ADM, PSYK_ADM and MFR's births (FTBARN).
A rule that does not hold makes the exit code 1, at every size.

THE NUMBERS, for 100,000 people and the published seed only (72 of them scored):
- K34 to K102, from the design: of the victims of violence and threats (first two digits of the offence 12) and of theft from persons, robbery and blackmail (13), the per cent that are men or women of an age group,
  in 2008, 2013, 2018, 2023 and 2025. The draw takes the NUMBER of victims of every year and kind from the same table (StatBank STRAF5), but who they are only from the other thirteen years: these five are left out of victims.json.
  Expected is the published share, corrected by how many people of the cell the build has against Denmark (all eight cells of a kind and year are in the list for that; the small ones are not scored). Homicide is left out on both sides.
- K1 to K3: per cent women among the arrested (StatBank STRAF70). The draw takes the number of arrests by offence and how they end, and not by sex.
- Band: 99 per cent of the noise of 100,000 people, fixed in the design. A miss stays a miss: neither the recipe nor a band is changed to pass a test.
A prototype of the victims had been looked at in cells of two years over all years, so K34 to K102 are not wholly blind. K1 to K3 had not been looked at.

Sources: Statistics Denmark, StatBank (https://www.statistikbanken.dk/STRAF5, /STRAF70, /FOLK2): reuse with the source named, https://www.dst.dk/en/presse/kildeangivelse.
Run: python3 sandbox/check_crime.py [<folder of CSVs>]"""
import csv, datetime, json, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE, NEVER, OPEN = 100_000, "9999-12-31", "1599-12-31"
AGES = {"0-14": (0, 14), "15-29": (15, 29), "30-49": (30, 49), "50+": (50, 125)}
YOUTH, SERVED_BEFORE = "118", "115"


def age(born, day):
    return int(day[:4]) - int(born[:4]) - (day[5:] < born[5:])


def main(folder):
    def read(f):
        with open(os.path.join(folder, f), encoding="utf-8", newline="") as fh:
            yield from csv.DictReader(fh)
    names = {f[:-4] for f in os.listdir(folder) if f.endswith(".csv") and not f.startswith("._")}
    years = lambda reg, tail: sorted(int(n[len(reg):len(reg) + 4]) for n in names if re.fullmatch(reg + r"\d{4}" + tail, n))
    one = lambda reg: next(n for n in sorted(names) if re.fullmatch(reg + r"\d{4,6}", n)) + ".csv"
    broken, asked = Counter(), Counter()

    def rule(name, ok, what=""):
        asked[name] += 1
        if not ok:
            broken[name] += 1
            if broken[name] <= 3:
                print(f"   BROKEN  {name}: {what}")

    # ---------- the lives ----------
    ys = years("KROF", "12")
    rule("the years of KROF and KRIN are those of KRAF", ys == years("KRIN", "12") == years("KRAF", "12"), str(ys))
    born, sex, people, cell = {}, {}, 0, Counter()
    for y in years("BEF", "12"):
        for r in read(f"BEF{y}12.csv"):
            born[r["PNR"]], sex[r["PNR"]] = r["FOED_DAG"], r["KOEN"]
            people += y == ys[0] - 1
            cell[y, r["KOEN"], next(g for g, (a, b) in AGES.items() if a <= int(r["ALDER"]) <= b)] += 1
    dead = {r["PNR"]: r["DODDATO"] for r in read(one("DOD"))}
    kom = {r["ADRESSE_ID"]: r["KOM"] for r in read(one("BEFADR"))}
    home = defaultdict(list)
    for r in read(one("BEFBOP")):
        home[r["PNR"]].append((r["BOP_VFRA"], r["BOP_VTIL"], kom[r["ADRESSE_ID"]]))
    away = defaultdict(list)                                  # nights in a hospital or a psychiatric ward, and births: (first day, last day)
    for y in years("LPR_ADM", ""):
        for r in read(f"LPR_ADM{y}.csv"):
            if r["C_PATTYPE"] == "0":
                away[r["PNR"]].append((r["D_INDDTO"], r["D_UDDTO"]))
    for r in read(one("PSYK_ADM")):
        if r["C_PATTYPE"] == "0":
            away[r["PNR"]].append((r["D_INDDTO"], r["D_UDDTO"]))
    for r in read(one("FTBARN")):
        if r["MOR1"]:
            away[r["MOR1"]].append((r["FOED_DAG"], r["FOED_DAG"]))
    report, charge, decision = {}, {}, {}
    for y in ys:
        for r in read(f"KRAN{y}12.csv"):
            report[r["JOURNR"]] = (y, r["ANM_GER7"], r["ANM_STARTDTO"], r["ANM_KOMKOD"])
        for r in read(f"KRSI{y}12.csv"):
            charge[r["JOURNR"]] = (r["PNR"], r["SIG_SIGTDTO"], r["SIG_GER7"])
        for r in read(f"KRAF{y}12.csv"):
            decision[r["JOURNR"]] = (r["PNR"], r["AFG_AFGOEDTO"], r["AFG_GER7"], r["AFG_AFGTYP3"], int(r["AFG_UBSTRFLG"]), r["AFG_AFGTYPKO"])

    # ---------- the victims ----------
    text7 = {c[2]: c[3] for c in json.load(open(os.path.join(HERE, "more_codes.json"), encoding="utf-8"))["variables"]["AFG_GER7"]["codes"]}
    nine = json.load(open(os.path.join(HERE, "victims.json"), encoding="utf-8"))["codes"]
    plain = lambda s: re.sub(r"[^a-zæøå0-9]", "", s.lower())
    pairs, victims, day_of = set(), Counter(), defaultdict(set)
    for y in ys:
        for r in read(f"KROF{y}12.csv"):
            q, j, d, code = r["PNR"], r["JOURNR"], r["OFR_GERFRADT"], r["OFR_GER9"]
            who = f"KROF{y}12 {q} {j}"
            rule("a victim's case is a report of the same year, with the same offence, day and municipality", report.get(j) == (y, r["OFR_GER7"], d, r["OFR_KOMKOD"]), who)
            rule("a victim is once in a case", (q, j) not in pairs, who)
            pairs.add((q, j))
            rule("a victim is born and alive on the day", q in born and born[q] <= d < dead.get(q, NEVER), who)
            rule("a victim lived in the municipality of the case on that day", any(a <= d <= b and k == r["OFR_KOMKOD"] for a, b, k in home[q]), who)
            rule("age on the day, and sex", q in born and int(r["OFR_ALDER"]) == age(born[q], d) and r["OFR_KON"] == sex[q], who)
            rule("nobody is the victim of a case and charged in it", charge.get(j, ("",))[0] != q and decision.get(j, ("",))[0] != q, who)
            rule("the nine digits begin with the first four of the seven", code[:4] == r["OFR_GER7"][:4] and code in nine, who)
            if code in nine:
                lo, hi = nine[code]["ages"]
                rule("the victim has the age the offence names", lo <= int(r["OFR_ALDER"]) <= hi, f"{who} {code}")
                words = nine[code]["text"].lower()
                rule("no offence that kills its victim", code[:4] != "1230" and "døden til følge" not in words and not words.startswith("drab") and "selvmord" not in words, f"{who} {code}")
                if r["OFR_GER7"][4:] != "000":
                    rule("nine and seven digits have the same text", plain(nine[code]["text"]) == plain(text7[r["OFR_GER7"]]), f"{who} {code}")
            victims[y, code[:2], r["OFR_KON"], next(g for g, (a, b) in AGES.items() if a <= int(r["OFR_ALDER"]) <= b)] += 1
            day_of[q].add(d)

    # ---------- arrests, custody and prison ----------
    rows, arrested = defaultdict(list), Counter()
    for y in ys:
        for r in read(f"KRIN{y}12.csv"):
            q, j, a, b, k = r["PNR"], r["JOURNR"], r["IND_FGSLDTO"], r["IND_LOESLDTO"], r["IND_FGSLKOD"]
            who = f"KRIN{y}12 {q} {j} {k} {a}"
            rule("a row stands in the file of the year it begins in", a[:4] == str(y), who)
            rule("only the codes 0, 1, 3 and 5", k in ("0", "1", "3", "5"), who)
            src = decision.get(j) if k in ("0", "5") else charge.get(j) or decision.get(j)
            rule("the case is the person's own charge or decision", src is not None and src[0] == q, who)
            if src:
                rule("the same offence as there", r["IND_GER7"][:4] == src[2][:4] and (y < 2020 or r["IND_GER7"][4:] == "000") and (y >= 2020 or src[2][4:] == "000" or src[2] == r["IND_GER7"]), who)
                rule("nothing before the charge", j not in charge or a >= charge[j][1], who)
            rule("nobody under 15, before birth or after death", q in born and age(born[q], a) >= 15 and a < dead.get(q, NEVER) and (b == OPEN or b <= dead.get(q, NEVER)), who)
            rule("age on the day, and sex", q in born and int(r["IND_FGSLALD"]) == age(born[q], a) and r["IND_KOEN"] == sex[q], who)
            rule("released after it begins, and by the end of January after the year if a day is given", b == OPEN or a <= b <= f"{y + 1}-01-31", who)
            rule("how it ended: only for arrests and custody, and only with a day", r["IND_LOESLKOD"] in {"1": ("2", "") if b != OPEN else ("",), "3": ("4",) if b != OPEN else ("5", "")}.get(k, ("",)) and (k != "1" or b == OPEN or r["IND_LOESLKOD"] == "2"), who)
            rule("the decision's day and kind on sentences, nothing on the others", (r["IND_AFGOEDTO"], r["IND_AFGTYPKO"]) == ((decision[j][1], decision[j][5]) if k in ("0", "5") and j in decision else ("", "")), who)
            rule("a place", re.fullmatch(r"[AF0-9][0-9][A0-9][0-9]", r["IND_FGSLSTED"]) is not None and (r["IND_FGSLSTED"][0] in "AF") == (a >= "2009-08-25"), who)
            if k in "0135":
                rows[q].append((a, {"1": 0, "3": 1, "0": 2, "5": 3}[k], b, k, j, r["IND_LOESLKOD"]))
            arrested[y, r["IND_KOEN"]] += k == "1"
    first, terms, served = {}, Counter(), 0
    for q, l in rows.items():
        l.sort()
        inside = []                                           # (first day, last day or None if the file does not know it, case)
        for i, (a, _, b, k, j, how) in enumerate(l):
            after = l[i + 1] if i + 1 < len(l) else None
            who = f"{q} {j} {k} {a}"
            if k == "1":
                on = after is not None and after[3] == "3" and after[4] == j and a <= after[0] <= max(a, next_day(a))
                rule("an arrest ends within a day, or goes on as custody the same or the next day", b in (a, next_day(a)) if b != OPEN else on or a[5:] == "12-31", who)
                inside.append((a, b if b != OPEN else a, j))
            elif k == "3":
                rule("custody follows an arrest in the same case", any(x[3] == "1" and x[4] == j and x[0] <= a <= next_day(x[0]) for x in l[:i]) or a == f"{ys[0]}-01-01", who)
                rule("custody ends by the decision", j not in decision or b <= decision[j][1], who)
                rule("straight on to prison: no day of release on the custody, and the sentence of the case is the person's next row", how != "5" or b == OPEN and (after is not None and after[3] in "05" and any(x[3] in "05" and x[4] == j and x[0] == after[0] for x in l) or a[:4] == str(ys[-1])), who)
                inside.append((a, b if b != OPEN else None, j))
            elif k == "5":
                got = decision.get(j)
                together = [x for x in l if x[3] == "0" and x[0] == a]
                rule("a sentence is an unsuspended one that was not served before the decision, and begins on its day or later", got is not None and got[4] > 0 and got[3] not in (YOUTH, SERVED_BEFORE) and got[1] <= a, who)
                if got:
                    before = sum(days(x[0], x[2]) for x in l if x[3] == "3" and x[4] == j and x[2] != OPEN)
                    whole = got[4] + sum(decision[x[4]][4] for x in together if x[4] in decision)
                    rule("no more days inside than the sentence", b == OPEN or days(a, b) + before <= whole + 1, f"{who} to {b}, {whole} days")
                    rule("sentences served together: the row with the days is the youngest", all(decision[x[4]][1] <= got[1] for x in together if x[4] in decision), who)
                terms[j] += 1
                served += b != OPEN
                first[q] = min(a, first.get(q, NEVER))
                inside.append((a, b if b != OPEN else None, j))
            else:
                got = decision.get(j)
                rule("code 0 has no day of release and stands beside a 5 of the same day", b == OPEN and any(x[3] == "5" and x[0] == a for x in l), who)
                rule("a sentence is an unsuspended one that was not served before the decision, and begins on its day or later", got is not None and got[4] > 0 and got[3] not in (YOUTH, SERVED_BEFORE) and got[1] <= a, who)
                terms[j] += 1
        for x, z in zip(inside, inside[1:]):
            rule("nobody is in two places at once", (x[1] or x[0]) <= z[0] and (x[1] is not None or x[0] < z[0]), f"{q} {x} {z}")
        for a, b, j in inside:
            b = b or a
            rule("no night in a hospital, no birth and no victim's day inside", not any(s <= b and a <= e for s, e in away.get(q, ())) and not any(a <= d <= b for d in day_of.get(q, ())), f"{q} {a} to {b}")
    rule("one row for one sentence", max(terms.values(), default=1) == 1)
    due = [j for j, v in decision.items() if v[4] > 0 and v[3] not in (YOUTH, SERVED_BEFORE)]
    missing = [j for j in due if j not in terms]
    early = [j for j in missing if decision[j][1] < f"{ys[-1] - 1}-01-01" and dead.get(decision[j][0], NEVER) > f"{int(decision[j][1][:4]) + 1}-12-31"]
    rule("of the sentences given more than a year before the last, at most one in a hundred never begins", len(early) <= max(2, 0.01 * len(due)), f"{len(early)} of {len(due)}")
    good = len(asked) - len(broken)
    n = Counter(x[3] for l in rows.values() for x in l)
    print(f"{folder}\n{sum(victims.values()):,} victims; {sum(n.values()):,} rows in KRIN: {n['1']:,} arrests, {n['3']:,} in custody, {n['5']:,} sentences and {n['0']:,} served with another; {len(missing):,} of {len(due):,} sentences have not begun")
    print(f"the rows: {good} of {len(asked)} rules hold" + ("" if not broken else "; BROKEN: " + "; ".join(f"{k} ({v:,} of {asked[k]:,})" for k, v in broken.items())))

    # ---------- the published numbers ----------
    tests = list(csv.DictReader(open(os.path.join(HERE, "tests_crime.csv"), encoding="utf-8")))
    score = defaultdict(Counter)
    for t in tests:
        if t["register"] == "KRIN":
            a, b = map(int, t["year"].split("-"))
            here = {s: sum(arrested[y, s] for y in range(a, b + 1)) for s in "12"}
            got, want = 100 * here["2"] / max(sum(here.values()), 1), float(t["published"])
        else:
            y = int(t["year"])
            of = [x for x in tests if (x["year"], x["kind"]) == (t["year"], t["kind"])]
            here = {(x["sex"], x["ages"]): victims[y, x["kind"], x["sex"], x["ages"]] for x in of}
            lean = {(x["sex"], x["ages"]): float(x["published"]) * (cell[y, x["sex"], x["ages"]] + cell[y - 1, x["sex"], x["ages"]]) / 2 / float(x["people_in_denmark"]) for x in of}
            got, want = 100 * here[t["sex"], t["ages"]] / max(sum(here.values()), 1), 100 * lean[t["sex"], t["ages"]] / sum(lean.values())
        half = float(t["half_band"] or 0)
        ok = "shown" if t["scored"] != "yes" or people != PEOPLE else "pass" if abs(got - want) <= half else "MISS"
        score[t["register"]][ok] += 1
        print(f"{t['id']:<8} {ok:<5} {got:>7.2f}  expected {want:>7.2f}  band {want - half:>7.2f} to {want + half:>7.2f}  {t['year']}  {t['what']}")
    if people != PEOPLE:
        print(f"\n{people:,} people: the bands hold for {PEOPLE:,} only, so there is no verdict")
    else:
        print("\n" + "; ".join(f"{g}: {c['pass']} of {c['pass'] + c['MISS']}" for g, c in score.items()))
        print(f"{sum(c['pass'] for c in score.values())} of {sum(c['pass'] + c['MISS'] for c in score.values())} pass")
    return bool(broken)


def next_day(d):
    return (datetime.date.fromisoformat(d) + datetime.timedelta(days=1)).isoformat()


def days(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
