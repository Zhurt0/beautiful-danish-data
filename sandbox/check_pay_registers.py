"""Tests of the pay statistics (LON, LONN), of the key from person to firm (FIDA) and of DREAM's months of work against published numbers, and a second reading of their rows.

The list is tests_pay.csv; this program counts and compares. Both were committed before the first line of pay_register.py in this repository and before any build with it.
A prototype of LONN outside the repository had been run on the same people: tests of kind "seen" were compared with it (24 of 28 missed), tests of kind "new" with nothing. No band was changed.

THE TESTS
- L1, D1: rows a year. Statistics Denmark's list of datasets, over Denmark's people for one of Datamark. A band for a plain count; people have several rows, so it is narrow.
- L2, S: the share of the hours worked (TIMPRAE) that is paid at or below a published quartile, of FORTJ_PRAE (L2) and of FORTJ_STAND (S). L3: the share of women in the full-time employees.
- H: who is paid by the hour among private full-time employees. The draw knows occupation and sector, not sex or age.
- W, F: people with a job in DREAM, and the sum of GRAD, mean of October to December. They measure the jobs of 1.0 (BFL), which nothing here changes.
- A miss stays a miss: neither the recipe nor a band is changed to pass a test.

THE ROWS (these must hold at every size; exit code 1 if one does not). Everything is worked out here again from IDAN, BFL, FIRM and BEF, by code that shares nothing with the generator. Formulas and
codes: https://www.dst.dk/da/Statistik/dokumentation/Times/loenstatistik (one page a variable), and STAR's manual of DREAM, version 51, https://www.dst.dk/ext/36881106234/0/forskning/DREAM-Manual-Version-51--pdf

Run: python3 sandbox/check_pay_registers.py [<folder of CSVs>]     (for another size than 100,000 people the tests are shown without a verdict)"""
import csv, datetime, os, re, sys
from array import array
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = 100_000
day = datetime.date.fromisoformat
PRIVATE_FORMS = {"10", "30", "60", "80", "130"}
PARTS = ("OVERTID", "FRAV", "GENE", "PERSGODE", "PENSION", "UREGELM")
SAME = "PNR ARBNR CVRNR TAAR REF_FRADATO REF_TILDATO ALDER_LON SEKTOR AFLFORM JOBST OFFNTGRP BRAARB BRAFIR KOMARB KOMFIR BESKARB BESKFIR TIMBET TIMNORM TIMOVER TIMFRA TIMSH TIMPRAE TIMUGE FUNK".split()
WEST = set("5104 5105 5107 5108 5109 5110 5111 5114 5120 5124 5126 5128 5130 5134 5140 5142 5150 5153 5154 5156 5158 5159 5160 5164 5170 5174 5176 5180 5182 5184 5314 5390 5422 5502 5514 5607 5609 5611 5750 5752 5776 5778 5129".split())


def sfg(r):
    """The special holiday allowance an hour worked: worked out for salaries only (the page of SFG_PRAE), so nothing for people paid by the hour."""
    return float(r["SFG_PRAE"] or 0)


def years(a, b):
    """Full years from one day to another, both as text."""
    return int(b[:4]) - int(a[:4]) - (b[5:] < a[5:])


def holidays(y):
    """Danish public holidays that fall on a weekday. Easter Sunday by the rule of the Gregorian calendar as Meeus gives it."""
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    n = h + k - 7 * m + 114
    e = datetime.date(y, n // 31, n % 31 + 1)
    days = [e + datetime.timedelta(d) for d in (-3, -2, 1, 39, 50)] + ([e + datetime.timedelta(26)] if y < 2024 else [])          # the fourth Friday after Easter was a holiday until 2023
    return [d.isoformat() for d in days + [datetime.date(y, 1, 1), datetime.date(y, 12, 25), datetime.date(y, 12, 26)] if d.weekday() < 5]


def main(folder):
    def read(f):
        return csv.DictReader(open(os.path.join(folder, f), encoding="utf-8", newline=""))
    there = {f[:-4] for f in os.listdir(folder) if f.endswith(".csv") and not f.startswith(".")}
    of = lambda reg: sorted(int(f[len(reg):][:4]) for f in there if re.fullmatch(reg + r"\d{4}(\d{2})?", f))
    wrong, got, rows = Counter(), {}, Counter()
    born, sex, kom, last, origin = {}, {}, {}, {}, {}
    for y in of("BEF"):
        for r in read(f"BEF{y}12.csv"):
            q = r["PNR"]
            born[q], sex[q], last[q] = r["FOED_DAG"], r["KOEN"], y
            kom[q, y], origin[q] = r["KOM"], (r["IE_TYPE"], r["OPR_LAND"], r["STATSB"])
    people = sum(1 for _ in read(f"BEF{of('BEF')[0]}12.csv"))
    dead = {r["PNR"]: r["DODDATO"] for r in read(f"DOD{of('BEF')[-1]}.csv")}
    first, final = of("BFL")[0], of("BFL")[-1]
    months = 12 * (final - first + 1)
    place, industry, code_i, work, share = {}, {}, {}, {}, {}          # DREAM worked out again from BFL
    in_dream = set()
    form = {}          # (person, workplace) -> (year, occupation, AFLFORM)
    for y in range(first, final + 1):
        # ---------- the months of BFL
        span, pay = {}, defaultdict(list)
        for r in read(f"BFL{y}12.csv"):
            k, a, b = (r["PNR"], r["AJO_ARBNR_SENR"]), r["AJO_JOB_START_DATO"], r["AJO_JOB_SLUT_DATO"]
            s = span.setdefault(k, [a, b, set(), r["AJO_ARB_KOMKODE"], r["AJO_BRANCHE07"].zfill(6)])
            s[0], s[1] = min(s[0], a), max(s[1], b)
            s[2].add(r["VMO_DISCO_KODE"])
            p = int(r["AJO_SMALT_LOENBELOEB"])
            if p > 0:
                pay[k[0], 12 * (y - first) + int(a[5:7]) - 1].append((p, r["AJO_BRANCHE07"].zfill(6), int(r["AJO_ARB_KOMKODE"]), float(r["AJO_LOENTIMER"])))
        for (q, m), l in pay.items():
            if q not in work:
                work[q], place[q], share[q] = array("H", bytes(2 * months)), array("H", bytes(2 * months)), array("d", bytes(8 * months))
            top = max(l, key=lambda x: x[0])          # the first of equals
            code_i.setdefault(top[1], len(code_i) + 1)
            work[q][m], place[q][m], share[q][m] = code_i[top[1]], top[2], sum(min(1.0, h / 160.33) for *_, h in l)
        in_dream |= set(q for q, _ in pay)
        for r in read(f"IND{y}12.csv"):
            if any(float(r[v] or 0) > 0 for v in ("KONTHJ", "ADAGP", "BDAGP", "STIP", "EFTLOEN", "OFFPENS_EFTERLON_13", "ARBLHUMV")):
                in_dream.add(r["PNR"])
        if f"IDAP{y}" in there:
            in_dream |= {r["PNR"] for r in read(f"IDAP{y}.csv") if float(r["ARLEDGR_BRUTTO"]) > 0}
        if f"IDAN{y}" not in there:
            continue
        # ---------- the jobs of IDAN and the firms
        idan, at_work, in_firm, per = defaultdict(list), Counter(), Counter(), Counter()
        for r in read(f"IDAN{y}.csv"):
            idan[r["PNR"], r["ARBNR"]].append(r)
            at_work[r["ARBNR"]] += r["TYPE_2008"] == "H"
            in_firm[r["CVRNR"]] += r["TYPE_2008"] == "H"
            if r["TYPE_2008"] != "S":
                per[r["CVRNR"], r["PNR"]] += float(r["LOENTIMER"])
        fy = max(z for z in of("FIRM") if z <= y)
        firm = {r["CVRNR"]: r for r in read(f"FIRM{fy}.csv")}
        full = Counter()
        for (c, _), h in per.items():
            full[c] += min(h, 1924)

        def sector(c):
            f = firm.get(c)
            if f is None or not (f["JUR_VIRK_FORM"] == "250" or f["GF_GR019_DB07"] == "O" and f["JUR_VIRK_FORM"] not in PRIVATE_FORMS):
                return "1"
            b = f["GF_BRANCHE"].zfill(6)
            return "2" if b[:3] == "842" or b[:4] == "8542" else "4" if b[:3] == "861" and y >= 2013 else "3"

        def large(c, b):
            f = firm.get(c)
            size = float(f["GF_AARSV"]) if fy == y else round(full[c] / 1924, 2)
            farm = f["GF_GR019_DB07"] == "A" if f else b[:2] in ("01", "02", "03")
            return size >= 10 and not farm
        # ---------- FIDA
        fida = Counter()
        for r in read(f"FIDA{y}.csv"):
            k, a, b = (r["PNR"], r["ARBNR"]), r["FRA_DATO"], r["TIL_DATO"]
            rows["FIDA", y] += 1
            fida[(*k, r["CVRNR"])] += 1
            j = idan.get(k, [])
            own = all(x["TYPE_2008"] == "S" for x in j)
            s = [f"{y}-01-01", f"{y}-12-31"] if own else span.get(k, ["9", "0"])[:2]
            wrong["FIDA: dates that are not those of the months in BFL"] += (a, b) != tuple(s) if len(j) == 1 else not s[0] <= a <= b <= s[1]
            covers = a <= f"{y}-11-30" <= b
            wrong["FIDA: a job of the end of November that does not cover it, or the other way round"] += len(j) == 1 and covers != (j[0]["TYPE_2008"] in "HBS")
            wrong["FIDA: a firm that is not in FIRM"] += fy == y and r["CVRNR"] not in firm
            wrong["FIDA: a day after death or before birth"] += b >= dead.get(k[0], "9999") or a < born[k[0]]
        wrong["FIDA: not the rows of IDAN"] += sum(((fida - (c := Counter((x["PNR"], x["ARBNR"], x["CVRNR"]) for l in idan.values() for x in l))) + (c - fida)).values())
        # ---------- LONN, or LON before it, and both where they overlap
        name = "LONN" if f"LONN{y}" in there else "LON"
        old = f"LON{y}" in there and name == "LONN"
        twin = iter(read(f"LON{y}.csv")) if old else None
        seen, sectors, hol, jobs = Counter(), defaultdict(set), holidays(y), []
        for r in read(f"{name}{y}.csv"):
            rows[name, y] += 1
            v = lambda n: float(r[n])
            t = next(twin, None) if old else r if name == "LON" else None
            q, k = r["PNR"], (r["PNR"], r["ARBNR"])
            bt, no, ov, fr, sh, pr = (v(n) for n in ("TIMBET", "TIMNORM", "TIMOVER", "TIMFRA", "TIMSH", "TIMPRAE"))
            hourly = {p: (float(t[o]) if name == "LON" else v(p + "_PRAE")) for p, o in (("FORTJ", "GW"), ("FRAV", "W_ABS"), ("PENSION", "PENSION"), ("PERSGODE", "PERSGODE"))}
            if t is not None:          # the older names
                wrong["LON: another row than in LONN"] += any(t[n] != r[n] for n in SAME)
                year_sum = lambda n: round(float(t[n]) * float(t["TIMPRAE"]))
                wrong["LON: a sum for the year that is not the hourly amount times the hours worked"] += any(abs(float(t[a]) - year_sum(b)) > 1 for a, b in (("SFTJ", "GW"), ("BFRA", "W_ABS"), ("PENS", "PENSION"), ("PGOD", "PERSGODE"), ("GTIL", "GENE")))
                wrong["LON: SMFTJ is not what is left"] += float(t["SMFTJ"]) != float(t["SFTJ"]) - sum(float(t[n]) for n in ("GTIL", "BFRA", "BFER", "PGOD", "PENS"))
                wrong["LON: holiday hours that are not what is missing between paid hours and hours worked"] += abs(bt - fr - sh - float(t["TIMFERIE"]) - pr) > 0.011
                if name == "LONN":
                    wrong["LON: another amount than in LONN"] += any(t[a] != r[b] for a, b in (("GW", "FORTJ_PRAE"), ("W_ABS", "FRAV_PRAE"), ("PENSION", "PENSION_PRAE"), ("PERSGODE", "PERSGODE_PRAE"))) \
                        or abs(float(t["GENE"]) - v("GENE_PRAE") - v("OVERTID_PRAE")) > 0.006 or abs(float(t["UREGLM"]) - v("UREGELM_PRAE") * pr) > 1 or abs(float(t["BFER"]) - (v("FERIE_PRAE") + sfg(r)) * pr) > 1
            match = [x for x in idan.get(k, []) if x["TYPE_2008"] != "S" and x["CVRNR"] == r["CVRNR"] and float(x["LOENTIMER"]) == bt]
            wrong["LONN: not a job of IDAN with these hours at this workplace and firm"] += not match
            if not match:
                continue
            seen[k] += 1
            j = min(match, key=lambda x: abs(float(x["BREDT_LOEN_BELOEB"]) - float(x["ATP_BELOEB"]) - (hourly["FORTJ"] - hourly["PENSION"]) * pr))
            wrong["LONN: pay an hour that does not give the pay of the job in IDAN"] += abs(float(j["BREDT_LOEN_BELOEB"]) - float(j["ATP_BELOEB"]) - (hourly["FORTJ"] - hourly["PENSION"]) * pr) > 0.0101 * pr + 1
            a, b = r["REF_FRADATO"], r["REF_TILDATO"]
            s = span.get(k, ["9", "0", (), "", ""])
            one = len(idan[k]) == 1
            n = (day(b) - day(a)).days + 1
            wrong["LONN: dates that are not those of the months in BFL"] += (a, b) != (s[0], s[1]) if one else not s[0] <= a <= b <= s[1]
            wrong["LONN: a job of a month or less, or of 8 hours a week or less"] += n <= 31 or bt / (n / 7) <= 8
            wrong["LONN: occupation, industry or municipality that is not that of BFL"] += r["FUNK"] not in s[2] or r["BRAARB"] != s[4] or int(r["KOMARB"] or 0) != int(s[3] or 0)
            f = firm.get(r["CVRNR"])
            wrong["LONN: the firm's industry or municipality is not that of FIRM"] += (r["BRAFIR"], r["KOMFIR"]) != ((f["GF_BRANCHE"].zfill(6), f["JUR_BEL_KOM_KODE"].zfill(3)) if f else ("", ""))
            wrong["LONN: employees that are not those of IDAN"] += (int(r["BESKARB"]), int(r["BESKFIR"])) != (at_work[r["ARBNR"]], in_firm[r["CVRNR"]])
            sec = r["SEKTOR"]
            sectors[r["CVRNR"]].add(sec)
            wrong["LONN: SEKTOR"] += sec != sector(r["CVRNR"])
            wrong["LONN: a private firm with fewer than 10 full-time employees, or a farm"] += sec == "1" and not large(r["CVRNR"], r["BRAARB"])
            middle = f"{y}-07-01" if sec == "1" else (day(a) + datetime.timedelta((n - 1) // 2)).isoformat()
            old_ = years(born[q], middle)
            wrong["LONN: ALDER_LON"] += int(r["ALDER_LON"]) != old_
            boss, hand = r["FUNK"][0] == "1", r["FUNK"][0] in "23456789"
            wrong["LONN: JOBST"] += r["JOBST"] != ("" if sec == "3" and y < 2010 else "3" if boss else "9")
            group = "" if sec == "3" and y < 2009 else "2" if boss and old_ >= 18 else "1" if hand and old_ >= 18 else "6" if hand and 13 <= old_ <= 17 else "9"
            wrong["LONN: OFFNTGRP"] += r["OFFNTGRP"] != group
            fix = r["AFLFORM"] == "0"
            wrong["LONN: AFLFORM that is not 0 or 1"] += r["AFLFORM"] not in "01" or not r["AFLFORM"]
            was = form.get(k)
            wrong["LONN: another form of pay in the same job and occupation as the year before"] += one and was is not None and was[0] == y - 1 and was[1] == r["FUNK"][:4] and was[2] != r["AFLFORM"]
            form[k] = (y, r["FUNK"][:4], r["AFLFORM"]) if one else (0, "", "")
            wrong["LONN: hours that do not add up"] += abs(no + ov - bt) > 0.006 or min(no, ov, fr, sh) < 0 or not 0 < pr < bt
            week = no / (n / 7)
            wrong["LONN: hours a week, or the share of a full-time year"] += abs(v("TIMUGE") - week) > 0.0051 or name == "LONN" and abs(v("BESKBROK") - no / 1924) > 0.000051
            wrong["LONN: hours of public holidays"] += abs(sh - 7.4 * week / 37 * sum(a <= d <= b for d in hol)) > 0.0051
            wrong["LONN: holidays of another length than 25 days a year"] += abs(bt - fr - sh - pr - 25 * 7.4 * n / (366 if y % 4 == 0 else 365) * week / 37) > 0.025
            wrong["LONN: more than a sixth of the hours absent"] += fr > bt / 6
            jobs.append((sex[q], old_, sec, r["AFLFORM"], no, pr, hourly["FORTJ"], v("FORTJ_STAND") if name == "LONN" else 0))
            if name == "LONN":
                p = {n: v(n + "_PRAE") for n in PARTS}
                wrong["LONN: parts that do not add up to the pay"] += abs(v("BASIS_PRAE") + sum(p.values()) - hourly["FORTJ"]) > 0.0061 or min(p.values()) < 0 or v("FERIE_PRAE") + sfg(r) >= v("BASIS_PRAE")
                wrong["LONN: overtime hours that do not go with the overtime payment at half the basic pay"] += abs(ov - 2 * p["OVERTID"] * pr / v("BASIS_PRAE")) > 0.0052 * 2 * pr / v("BASIS_PRAE") * 1.2 + 0.02
                wrong["LONN: MAANED_STAND"] += abs(v("MAANED_STAND") - 160.33 * v("FORTJ_STAND")) > 0.0061
                w = pr / (bt - ov)
                stand = {"GENE": p["GENE"] * pr / bt, "PERSGODE": p["PERSGODE"] * w, "UREGELM": p["UREGELM"] * w, "PENSION": p["PENSION"] * (pr / bt if sec == "1" else w), "BASIS": v("BASIS_PRAE") * pr / (bt - fr - ov)}
                wrong["LONN: a part an ordinary hour that is not DST's formula"] += any(abs(v(n + "_STAND") - x) > 0.0112 for n, x in stand.items()) or r["SFG_STAND"] != "" and abs(v("SFG_STAND") - sfg(r) * w) > 0.0112
                wrong["LONN: SFG_PRAE or SFG_STAND for somebody paid by the hour, or none for a salary"] += (r["SFG_PRAE"] != "", r["SFG_STAND"] != "") != (fix, fix)
                total = (v("BASIS_PRAE") - sfg(r)) * pr / (bt - fr - ov) + stand["GENE"] + stand["PERSGODE"] + stand["UREGELM"] + stand["PENSION"] + sfg(r) * w
                least = total if fix else total - 0.05 * v("BASIS_PRAE") * (pr / (bt - fr - ov) - pr / bt)          # by the hour the formula has a made-up holiday allowance in it, which no column shows: a few per cent of the basic pay
                wrong["LONN: FORTJ_STAND is not DST's formula"] += not least - 0.05 <= v("FORTJ_STAND") <= total + 0.05
        if old:
            wrong["LON: another number of rows than LONN"] += next(twin, None) is not None
        wrong["LONN: a firm with two sectors"] += sum(len(s) > 1 for s in sectors.values())
        want = 0
        for k, l in idan.items():
            if len(l) == 1 and l[0]["TYPE_2008"] != "S":
                s = span[k]
                n = (day(s[1]) - day(s[0])).days + 1
                should = n > 31 and float(l[0]["LOENTIMER"]) / (n / 7) > 8 and (sector(l[0]["CVRNR"]) != "1" or large(l[0]["CVRNR"], s[4]))
                want += should != bool(seen[k])
            else:
                want += seen[k] > len(l)
        wrong["LONN: a job that should be there and is not, or the other way round"] += want
        # ---------- the counts for the tests
        for s in "pa":
            g = [x for x in jobs if s == "a" or x[2] == "1"]
            for m in ("NEDRE", "MEDIAN", "OVRE"):
                got[f"L2-{y}-{s}-{m}"], got[f"S-{y}-{s}-{m}"] = (g, 6), (g, 7)
        full_time = lambda c: sum(x[4] for x in jobs if c(x))          # ordinary hours: BESKBROK, which counts full-time employees by its page, is TIMNORM over 1,924
        if jobs:
            got[f"L3-{y}"] = 100 * full_time(lambda x: x[0] == "2") / full_time(lambda x: True)
            for i, c in (("M", lambda x: x[0] == "1"), ("K", lambda x: x[0] == "2"), ("20", lambda x: 20 <= x[1] <= 24), ("25", lambda x: 25 <= x[1] <= 29), ("40", lambda x: 40 <= x[1] <= 44), ("60", lambda x: x[1] >= 60)):
                got[f"H-{y}-{i}"] = 100 * full_time(lambda x: x[2] == "1" and c(x) and x[3] == "1") / (full_time(lambda x: x[2] == "1" and c(x)) or 1)
        got[f"L1-{y}"], got[f"D1-{y}"] = rows[name, y], rows["FIDA", y]
        if f"L2-{y}-p-MEDIAN" in LIMITS:          # only the years with tests keep their rows
            for i in [i for i in got if i.startswith((f"L2-{y}", f"S-{y}"))]:
                g, at = got[i]
                got[i] = 100 * sum(x[5] for x in g if x[at] <= LIMITS[i]) / sum(x[5] for x in g)
        else:
            for i in [i for i in got if i.startswith((f"L2-{y}", f"S-{y}"))]:
                del got[i]
    # ---------- DREAM
    name = max(f for f in there if re.fullmatch(r"DREAM\d{6}", f))
    ms = [f"{y}_{m:02d}" for y in range(first, final + 1) for m in range(1, 13)]
    codes = {i: c for c, i in code_i.items()}
    with open(os.path.join(folder, name + ".csv"), encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh)
        head = next(rd)
        at = {c: i for i, c in enumerate(head)}
        wrong["DREAM: columns"] += head != ["PNR", "FOEDDT", "STATSBORGERSKAB", "HERKOMST"] + [f"NYKOM{y}" for y in range(first, final + 1)] + [f"{v}_{m}" for v in ("BRANCHE", "ARBSTED", "GRAD") for m in ms]
        b0, a0, g0 = (at[f"{v}_{ms[0]}"] for v in ("BRANCHE", "ARBSTED", "GRAD"))
        met, quarter = set(), Counter()
        none = array("H", bytes(2 * months))
        for r in rd:
            q = r[0]
            wrong["DREAM: a person twice, or one who is not in BEF"] += q in met or q not in born
            met.add(q)
            w, p, h = work.get(q, none), place.get(q, none), share.get(q)
            wrong["DREAM: industry of the job with the most pay in the month"] += sum(r[b0 + m] != (codes[w[m]] if w[m] else "") for m in range(months))
            wrong["DREAM: municipality of that job"] += sum(r[a0 + m] != (f"{p[m]:03d}" if w[m] else "") for m in range(months))
            wrong["DREAM: degree of work"] += sum((r[g0 + m] != "") != (w[m] > 0) or w[m] > 0 and abs(float(r[g0 + m]) - h[m]) > 0.000051 * 3 for m in range(months))
            wrong["DREAM: FOEDDT"] += r[1] != born[q][:7] + "-01"
            ie, land, own = origin[q]
            wrong["DREAM: STATSBORGERSKAB"] += r[2] != ("1" if own == "5100" else "2" if own in WEST else "3")
            wrong["DREAM: HERKOMST"] += r[3] != ("1" if ie == "1" else str(int(ie) + (0 if land in WEST else 2)))
            for y in range(first, final + 1):
                here = kom.get((q, y)) or (kom.get((q, y - 1), "") if dead.get(q, "")[:4] == str(y) else "")
                wrong["DREAM: NYKOM"] += r[at[f"NYKOM{y}"]] != here
            for t in {i[2:6] for i in LIMITS_OF if i[0] in "WF" and int(i[2:6]) <= final}:
                m0 = 12 * (int(t) - first) + 9
                s = "M" if sex[q] == "1" else "K"
                quarter["W", t, s] += sum(r[b0 + m] != "" for m in range(m0, m0 + 3)) / 3
                quarter["F", t, s] += sum(float(r[g0 + m] or 0) for m in range(m0, m0 + 3)) / 3
    wrong["DREAM: people who worked or got a benefit and are missing, or the other way round"] += len(met ^ in_dream)
    rows["DREAM", final] = len(met)
    got.update({f"{a}-{t}-{s}": v for (a, t, s), v in quarter.items()})
    bad = {k: v for k, v in wrong.items() if v}
    total = Counter()
    for (reg, _), n in rows.items():
        total[reg] += n
    print(f"{folder}\n" + ", ".join(f"{k} {v:,}" for k, v in total.items()) + f" rows (LONN with the year of LON before it); LONN by year: " + " ".join(f"{y}:{n:,}" for (reg, y), n in rows.items() if reg != "FIDA" and reg != "DREAM"))
    print(f"the rows: {len(wrong) - len(bad)} of {len(wrong)} rules hold" + "".join(f"\n  BROKEN {v:,} times: {k}" for k, v in bad.items()))
    score = Counter()
    for t in TESTS:
        v = round(got.get(t["id"], 0), 2)
        ok = "    " if people != PEOPLE else "pass" if float(t["lowest"]) <= v <= float(t["highest"]) else "MISS"
        score[t["kind"], ok] += 1
        print(f"{t['id']:<16} {ok} {v:>9}  expected {t['expected']:>8}  band {t['lowest']} to {t['highest']}  {t['kind']}  {t['what']}, {t['year']}  [{t['note']}]")
    if people == PEOPLE:
        print("; ".join(f"{k}: {score[k, 'pass']} of {score[k, 'pass'] + score[k, 'MISS']} pass" for k in ("new", "seen")))
    else:
        print(f"{people:,} people: the bands hold for {PEOPLE:,} only, so there is no verdict")
    return bool(bad)


TESTS = list(csv.DictReader(open(os.path.join(HERE, "tests_pay.csv"), encoding="utf-8")))
LIMITS_OF = [t["id"] for t in TESTS]
LIMITS = {t["id"]: float(re.search(r"\(([\d.]+) kr\.\)", t["what"]).group(1)) for t in TESTS if "kr.)" in t["what"]}          # the published quartiles stand in the text of a test


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")))
