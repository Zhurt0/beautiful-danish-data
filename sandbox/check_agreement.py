"""Do the registers of version 1.2 agree with each other where they share people, homes, families, children, firms and days? Each module checks itself against the lives and the older registers; this program holds the new ones against one another.

It reads the CSV files only, with code that shares nothing with the generator. Two kinds of lines:
- RULE: must hold for every row; one that does not makes the exit code 1.
- SHOWN: places where two registers are known not to agree, or do not know each other; how often it happens. The README says so of each.
Run: python3 sandbox/check_agreement.py [<folder of CSVs>]"""
import csv, os, re, sys
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
OPEN, NONE = "9999-12-31", "1599-12-31"
broken, rules, shown = Counter(), Counter(), {}


def rule(name, ok, what=""):
    rules[name] += 1
    if not ok:
        broken[name] += 1
        if broken[name] <= 3:
            print(f"   BROKEN  {name}: {what}")


def show(name, hit):
    a = shown.setdefault(name, [0, 0])
    a[0] += bool(hit)
    a[1] += 1


def main(folder):
    def read(f, *cols):
        with open(os.path.join(folder, f + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            at = {c: k for k, c in enumerate(next(rd))}
            pick = [at[c] for c in cols]
            for r in rd:
                yield [r[k] for k in pick]
    names = sorted(f[:-4] for f in os.listdir(folder) if f.endswith(".csv") and not f.startswith("._"))
    files = lambda reg: [(int(m.group(1)), n) for n in names if (m := re.fullmatch(reg + r"(\d{4})(\d{2})?", n))]
    one = lambda reg: files(reg)[0][1]
    # ---------- people, days, homes ----------
    born, sex, family, member = {}, {}, {}, {}
    for y, n in files("BEF"):
        member[y] = set()
        family[y] = {}
        for q, b, s, f, a in read(n, "PNR", "FOED_DAG", "KOEN", "FAMILIE_ID", "ADRESSE_ID"):
            born[q], sex[q] = b, s
            member[y].add(q)
            family[y][q] = f
    dead = dict(read(one("DOD"), "PNR", "DODDATO"))
    kom = dict(read(one("BEFADR"), "ADRESSE_ID", "KOM"))
    stays = defaultdict(list)
    for q, a, d, e in read(one("BEFBOP"), "PNR", "ADRESSE_ID", "BOP_VFRA", "BOP_VTIL"):
        stays[q].append((d, e, a))
    for v in stays.values():
        v.sort()

    def home(q, d):
        k = bisect_right(stays[q], (d, "~")) - 1 if q in stays else -1
        return stays[q][k][2] if k >= 0 and d <= stays[q][k][1] else None

    def lives(q, *days):
        return q in born and all(d in ("", OPEN, NONE) or born[q] <= d <= dead.get(q, OPEN) for d in days)
    dated = [("FLYT", "PNR", ["HAEND_DATO"]), ("VEUV", "PNR", ["KURSIST_VFRA", "KURSIST_VTIL"]), ("LPR_ADM", "PNR", ["D_INDDTO", "D_UDDTO"]), ("PSYK_ADM", "PNR", ["D_INDDTO", "D_UDDTO"]), ("BUA", "PNR", ["SAG_VFRA", "SAG_VTIL"]),
             ("KROF", "PNR", ["OFR_GERFRADT"]), ("KRIN", "PNR", ["IND_FGSLDTO", "IND_LOESLDTO"]), ("UDG", "PNR", ["KARAKTER_UDD_VTIL"]), ("LON", "PNR", ["REF_FRADATO", "REF_TILDATO"]), ("LONN", "PNR", ["REF_FRADATO", "REF_TILDATO"]),
             ("FIDA", "PNR", ["FRA_DATO", "TIL_DATO"]), ("DMRB", "EJER_PNR", ["E_GYLDIGFRA"]), ("MFR", "CPR_BARN", ["FOEDSELSDATO"]), ("MFR", "CPR_MODER", ["FOEDSELSDATO"]), ("MFR_NYFOEDTE", "PNR_BARN", ["FOEDSELSDATO_BARN"]), ("MFR_NYFOEDTE", "PNR_MOR", ["FOEDSELSDATO_BARN"])]
    for reg, p, ds in dated:
        for y, n in files(reg):
            for r in read(n, p, *ds):
                rule(f"{reg}: everybody is in BEF, and no day lies before birth or after death", lives(*r), f"{n} {r}")
    for y, n in files("SSSY"):
        if y >= 2021:
            for q, d in read(n, "PNR", "BEHANDLINGSDATO"):
                rule("SSSY: everybody is in BEF, and no day lies before birth or after death", lives(q, d), f"{n} {q} {d}")
    for reg, p in (("INPI", "PNR"), ("DMRB", "EJER_PNR"), ("FORMEJER", "PNR"), ("FORMAND", "PNR"), ("EJER", "PNR"), ("DAGI", "PNR")):
        for y, n in files(reg):
            for q, in read(n, p):
                rule(f"{reg}: the people of a file are in BEF of the year or the year before", q in member[y] or q in member[y - 1], f"{n} {q}")
    # ---------- one place a day ----------
    away = defaultdict(list)
    for reg in ("LPR_ADM", "PSYK_ADM"):
        for y, n in files(reg):
            for q, k, a, b in read(n, "PNR", "C_PATTYPE", "D_INDDTO", "D_UDDTO"):
                if k == "0":
                    away[q].append((a, b, reg))
    inside = defaultdict(list)
    for y, n in files("KRIN"):
        for q, k, a, b in read(n, "PNR", "IND_FGSLKOD", "IND_FGSLDTO", "IND_LOESLDTO"):
            if k != "0":
                inside[q].append((a, b if b != NONE else a))
    birth = defaultdict(list)
    for c, d, m, f in read(one("FTBARN"), "PNR", "FOED_DAG", "MOR1", "FAR1"):
        if m:
            birth[m].append(d)
    for q, l in inside.items():
        for a, b in l:
            rule("nobody is in prison and in a hospital, a psychiatric ward or childbirth on one day", not any(s <= b and a <= e for s, e, _ in away.get(q, ())) and not any(a <= d <= b for d in birth.get(q, ())), f"{q} {a} to {b}")
    for q, l in away.items():
        psy = [x for x in l if x[2] == "PSYK_ADM"]
        for s, e, _ in psy:
            rule("nobody is in a psychiatric ward and in another hospital, or gives birth there, on one day", not any(r == "LPR_ADM" and a <= e and s <= b for a, b, r in l) and not any(s <= d <= e for d in birth.get(q, ())), f"{q} {s} to {e}")
    during = lambda q, a, b: any(s <= b and a <= e for s, e in inside.get(q, ()))
    # visits are looked at less strictly than stays: strictly inside, so that the days of arrival and release do not count
    ward = lambda q, d: any(s < d < e for s, e, r in away.get(q, ()) if r == "PSYK_ADM")
    locked = lambda q, d: any(s < d < e for s, e in inside.get(q, ()))
    who = {}
    for y, n in files("LPR_ADM"):
        for r, q, k, d in read(n, "RECNUM", "PNR", "C_PATTYPE", "D_INDDTO"):
            who[r] = q
            if k == "3":
                show("emergency visits inside a stay on a psychiatric ward", ward(q, d))
        for r, d in read(f"LPR_BES{y}", "RECNUM", "D_AMBDTO"):
            show("somatic visits inside a stay on a psychiatric ward", ward(who[r], d))
            show("somatic visits inside a stay in prison or custody", locked(who[r], d))
    who = {r: q for r, q in read(one("PSYK_ADM"), "RECNUM", "PNR")}
    for r, d in read(one("PSYK_PERS"), "RECNUM", "D_AMBDTO"):
        show("psychiatric visits inside a stay in prison or custody", locked(who[r], d))
    placed = defaultdict(list)
    for q, a, b in read(one("BUA"), "PNR", "SAG_VFRA", "SAG_VTIL"):
        placed[q].append((a, b))
    for q, l in inside.items():
        for a, b in l:
            if a < "2016":
                show("stays in prison, custody or arrest to 2015 that begin while the person is placed in care (BUA)", any(s <= a <= e for s, e in placed.get(q, ())))
    for y, n in files("VEUV"):
        for q, a, b in read(n, "PNR", "KURSIST_VFRA", "KURSIST_VTIL"):
            show("courses for adults (VEUV) that touch a night in a hospital", any(s <= b and a <= e for s, e, _ in away.get(q, ())))
            show("courses for adults (VEUV) that touch a stay in prison", during(q, a, b))
    for y, n in files("SSSY"):
        if y >= 2021:
            for q, d in read(n, "PNR", "BEHANDLINGSDATO"):
                show("services of SSSY from 2021 on a day in prison", d and during(q, d, d))
    for y, n in files("FLYT"):
        for q, d in read(n, "PNR", "HAEND_DATO"):
            show("moves (FLYT) on a day in prison", during(q, d, d))
    # ---------- homes ----------
    moved = Counter()
    for y, n in files("FLYT"):
        for q, d, a, b in read(n, "PNR", "HAEND_DATO", "ADRESSE_ID", "GL_ADRESSE_ID"):
            moved[q] += 1
            rule("FLYT: the two addresses are those of BEFBOP on the day and the day before", home(q, d) == a and home(q, (date.fromisoformat(d) - timedelta(days=1)).isoformat()) == b, f"{n} {q} {d}")
    rule("FLYT has every change of address in BEFBOP", all(sum(x[2] != z[2] for x, z in zip(v, v[1:])) == moved[q] for q, v in stays.items()))
    owner, taken = {}, {}
    for y, n in files("EJER"):
        first = f"{y}-10-01"
        valued = {(k, e) for k, e in read(f"EJVK{y}", "KOM", "EJENDOMSNUMMER")}
        for k, e, q in read(n, "KOM", "EJENDOMSNUMMER", "PNR"):
            a = home(q, first)
            rule("EJER: an owner lives on 1 October in the municipality of the property", a is not None and kom[a] == k, f"{n} {q}")
            rule("EJER: one property is one address, for all its owners and in all years", taken.setdefault((k, e), a) == a, f"{n} {k} {e} {a}")
            rule("EJVK has a valuation of every property in EJER", (k, e) in valued, f"{n} {k} {e}")
            owner[y, a] = True
    lived = {a for a in kom}
    for k, bop, e, f, let in read(one("BOL"), "KOM", "BOPIKOM", "EJENDOMSNUMMER", "EJERLEJLIGHEDSNUMMER", "UDLEJNINGSFORHOLD"):
        number = f if f != "0" else e
        if (k, number) in taken:
            rule("BOL calls the homes of EJER homes of owners", let == "2", f"{k} {number}")
    for y, n in files("FAIK"):
        mine = {f for f, in read(n, "FAMILIE_ID")}
        rule("FAIK has the families of BEF of the same day, all and no others", mine == set(family[y].values()), n)
    for y, n in files("DAGI"):
        for q, k in read(n, "PNR", "DKOM"):
            a = home(q, f"{y}-10-01")
            rule("DAGI: a child is in day care where it lives on 1 October", a is not None and kom[a] == k, f"{n} {q}")
    for reg, p, k, d in (("MFR", "CPR_MODER", "BOPAELSKOMMUNE_MODER", "FOEDSELSDATO"), ("MFR_NYFOEDTE", "PNR_MOR", "BOPAELSKOMMUNE_MOR", "FOEDSELSDATO_BARN"), ("PSYK_ADM", "PNR", "C_KOM", "D_INDDTO"), ("LPR_ADM", "PNR", "C_KOM", "D_INDDTO")):
        for y, n in files(reg):
            for q, m, day in read(n, p, k, d):
                if day >= "2008-01-01":
                    a = home(q, day)
                    show(f"{reg}: rows with another municipality than the home on that day (BEFBOP)", a is None or int(kom[a]) != int(m or 0))
    # ---------- children ----------
    child = {c: (d, m, f) for c, d, m, f in read(one("FTBARN"), "PNR", "FOED_DAG", "MOR1", "FAR1")}
    seen = set()
    for reg, cols in (("MFR", ("CPR_BARN", "FOEDSELSDATO", "CPR_MODER", "CPR_FADER")), ("MFR_NYFOEDTE", ("PNR_BARN", "FOEDSELSDATO_BARN", "PNR_MOR", "PNR_FAR"))):
        for y, n in files(reg):
            for c, d, m, f in read(n, *cols):
                rule("MFR and MFR_NYFOEDTE: day of birth and parents are those of FTBARN", child.get(c, ("",) * 3)[:2] == (d, m) and f in ("", child[c][2]), f"{n} {c}")
                seen.add(c)
    first = f"{files('MFR')[0][0]}-01-01"
    rule("every child of FTBARN with a mother and born from the first year of MFR on has its row there", {c for c, (d, m, _) in child.items() if d >= first and m} == seen, f"{len(seen)}")
    y12 = f"{files('FTDB')[0][0]}-12-31"
    rule("FTDB has the children of FTBARN born by its last day, with the same parents", {(c, m, f) for c, m, f in read(one("FTDB"), "PNRB", "PNRM", "PNRF")} == {(c, m, f) for c, (d, m, f) in child.items() if d <= y12})
    # ---------- jobs and firms ----------
    for y, n in files("FIDA"):
        jobs = Counter(map(tuple, read(f"IDAN{y}", "PNR", "ARBNR", "CVRNR")))
        rule("FIDA has the rows of IDAN", Counter(map(tuple, read(n, "PNR", "ARBNR", "CVRNR"))) == jobs, n)
        for reg in ("LON", "LONN"):
            if f"{reg}{y}" in names:
                for r in read(f"{reg}{y}", "PNR", "ARBNR", "CVRNR"):
                    rule("LON and LONN: every job is one of IDAN and FIDA", tuple(r) in jobs, f"{reg}{y} {r}")
    firm = {y: {c for c, in read(n, "CVRNR")} for y, n in files("FIRM")}
    last = max(firm)
    trade = {}
    for reg, key in (("UHDI", "CVRNR"), ("UH_VARER", "CVRNR"), ("FIRE", None), ("FIKS", "CVRNR"), ("MOMS", "CVRNR"), ("FATI", "CVRNR"), ("IFATS", "HOVED_CVR_NR"), ("OFATS", "CVRNR"), ("VARS", "CVRNR"), ("VARK", "CVRNR"), ("FUI", "CVRNR"), ("FUI_FORSK", "CVRNR")):
        for y, n in files(reg):
            k = key or ("CVRNR" if y == 2008 else "HOVED_CVR_NR")
            mine = {c for c, in read(n, k)}
            trade[reg, y] = mine
            if y <= last:
                rule(f"{reg}: every firm is in FIRM of the year", mine <= firm[y], f"{n} {sorted(mine - firm[y])[:3]}")
    for y, n in files("IFATS"):
        if ("FATI", y) in trade:
            rule("FATI and IFATS have the same firms", trade["FATI", y] == trade["IFATS", y], n)
    for y, n in files("INDSLUT"):
        rule("INDSLUT has the people of IND", [q for q, in read(n, "PNR")] == [q for q, in read(f"IND{y}12", "PNR")], n)
    for reg in ("RAW_URTE_PERS", "RAW_IRTE_PERS"):
        for y, n in files(reg):
            rule(f"{reg} has people of IND only", {q for q, in read(n, "PNR")} <= {q for q, in read(f"IND{y}12", "PNR")}, n)
            rule(f"{reg}: no lender is a firm in FIRM of the year", y > last or not {c for r in read(n, "OP_SE_NR", "IBERT_SE_NR") for c in r} & firm[y], n)
    # ---------- cars, crime ----------
    for y, n in files("FORMBIL"):
        cars = {family[y][q] for q, in read(f"DMRB{y}", "EJER_PNR") if q in family[y]}
        rule("FORMBIL has the families of the owners in DMRB", {f for f, in read(n, "FAMILIE_ID")} == cars, n)
    charge = {}
    for y, n in files("KRSI"):
        charge.update((j, q) for q, j in read(n, "PNR", "JOURNR"))
    for y, n in files("KROF"):
        for q, j, d in read(n, "PNR", "JOURNR", "OFR_GERFRADT"):
            rule("KROF: nobody is the victim of an offence they are charged with", charge.get(j) != q, f"{n} {q} {j}")
            rule("KROF: nobody is a victim on a day in prison", not during(q, d, d), f"{n} {q} {d}")
            show("victims (KROF) on a day in a hospital", any(s <= d <= e for s, e, _ in away.get(q, ())))
    print(folder)
    for name, n in rules.items():
        print(f"  {'RULE' if not broken[name] else 'BROKEN':<7} {name}: {n - broken[name]:,} of {n:,}")
    for name, (a, n) in shown.items():
        print(f"  SHOWN   {name}: {a:,} of {n:,} ({100 * a / max(n, 1):.2f} per cent)")
    print(f"{len(rules) - len(+broken)} of {len(rules)} rules hold")
    return bool(+broken)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
