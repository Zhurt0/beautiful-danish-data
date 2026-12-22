"""The register of school grades (UDFK, Grundskolekarakterer) for the town that generate.py simulates.

The register is read off lives that are already simulated, with random draws of its own, so the files of the other
registers stay exactly as they were. Labels and years come from Statistics Denmark's variable list, values from the value
sets on its documentation pages, and the mean grades, their spread and the difference between boys and girls from
published tables; fetch_grades.py reads all of it into grades.json. Everything else is marked STYLISED, as in generate.py.

Not here, although in the real register: school years before 2007/2008; grade 10; exams taken at another time than the
summer (resits and winter sessions); private candidates; FAGKODE, whose codes from 2010 on are published without the
subject they stand for; KARAKTERAARSAG_TEKST, CPRTYPE, CPRTJEK and VERSION, whose values the documentation does not give;
teacher's assessments in grade 8, in physical education and in practical subjects."""
import json, math, os
from collections import Counter, defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "grades.json")))
_LIST = {v[0]: v for v in json.load(open(os.path.join(HERE, "dst_variables.json")))["registers"]["UDFK"]["variables"][1:]}
lab = lambda v: _LIST[v][1]
ND = NormalDist()
FILE = "UDFK202607"          # the name of the real file; a new delivery gets a new name
FIRST, LAST = 2008, 2025     # the school years by the year they end
JOINT = "Fællesprøve i fysik/kemi, biologi og geografi"

SCHEMA = {
    "UDFK": ("Grundskolekarakterer",
             "Grades in primary and lower secondary school: one row per pupil, school year, subject, part of the subject and kind of assessment. One file for all years, "
             "school years 2007/2008 to 2024/2025. The real file starts in 2001/2002 and gets a new name with every delivery",
             FILE, [
        ("PNR", lab("PNR"), "Person identifier."),
        ("SKOLEAAR", lab("SKOLEAAR"), "School year, as text: 2014/2015. The exams are in the summer it ends. The first school year in the file is the first one with the seven-point scale."),
        ("KLTRIN", lab("KLTRIN"), "Class year, as text with a leading zero: 09, or 08 for the exam in a practical or musical subject from 2020/2021. The real register also has 10. STYLISED: everybody finishes grade 9 in the year they turn 16. UDDA dates grade 10 (HFAUDD 1010) in the same year, a year too early."),
        ("GRUNDSKOLEFAG", lab("GRUNDSKOLEFAG"), "Subject, as text: Dansk, Matematik, Engelsk and so on, in the words of Statistics Denmark's value set."),
        ("FAGDISCIPLIN", lab("FAGDISCIPLIN"), "Part of the subject, as text, in the words of the value set: in Danish Læsning, Retskrivning, Skriftlig, Mundtlig and, to 2011/2012, Orden (neatness, which the ministry leaves out of its averages); in mathematics Uden hjælpemidler, Med hjælpemidler and Mundtlig, for all years. "
                      "Code written on older deliveries tests for Matematiske færdigheder and Matematisk problemløsning, which the present value set does not have. Not verified: Praktisk/mundtlig for the joint science exam and the practical subjects, and Fagspecifik for a teacher's only grade in a subject."),
        ("PROEVEFORM", lab("PROEVEFORM"), "Kind of assessment, as text: Bundne prøvefag (fixed exams), Prøvefag til udtræk (exams chosen by draw), Standpunkt (the teacher's assessment), 8. kl. prøvefag. Choose one before taking an average: a pupil has both an exam grade and a teacher's grade in most subjects. In 2019/2020 all exams were cancelled and the exam grade is the teacher's; in 2020/2021 and 2021/2022 the exam grade is never below the teacher's, so the teachers' grades are lower on average."),
        ("GRUNDSKOLENIVEAU", lab("GRUNDSKOLENIVEAU"), "Level of the exam: FP9 or FP8; Uopl for teacher's assessments, as documented. The real register also has FP10."),
        ("GRUNDSKOLEKARAKTER", lab("GRUNDSKOLEKARAKTER"), "Grade on the seven-point scale: -3, 0, 2, 4, 7, 10, 12; empty when there is no grade (see KARAKTERAARSAG). The mean of each fixed exam follows the published means for 2010/2011 to 2023/2024. "
                               "STYLISED: 2007/2008 to 2009/2010 have the means of 2010/2011, moved by the change in pupils' average in Danish and mathematics (STATUSU7); 2024/2025 has those of 2023/2024; exams by draw have the nearest of the means published for 2015/2016 to 2018/2019; neatness has the mean of spelling; a teacher's assessment has the mean of the exam. The shares of the seven grades around the mean are those published for Danish and mathematics; other subjects borrow one of the two."),
        ("OPR_KARAKTER", lab("OPR_KARAKTER"), "The grade as it was given. Equal to GRUNDSKOLEKARAKTER here, because every year in the file uses the seven-point scale; before 2007/2008 the real register has grades on the 13-point scale."),
        ("SKALA", lab("SKALA"), "Scale of OPR_KARAKTER. Always 7 (the seven-point scale) here."),
        ("KARAKTERAARSAG", lab("KARAKTERAARSAG"), "Why there is no grade: N there is a grade; S sick; U absent; D exempt, reason unknown; D15 exempt because of a disability. The real register has more codes, some of them for teacher's assessments, which always have a grade here. STYLISED: 1 in 100 exams has no grade, so that about 9 in 10 pupils have every compulsory exam, as published for 2019."),
        ("PROEVEART", lab("PROEVEART"), "Exam session: Ordinær for every exam here. STYLISED: Uoplyst for teacher's assessments, which have no session; the documentation does not say what they have."),
        ("PRIVATISTER", lab("PRIVATISTER"), "Private candidate. Always N here."),
        ("KLASSETYPE", lab("KLASSETYPE"), "Type of class, as text. Here Normalklasser - fuldt årgangsopdelte, and Specialklasser for 2 in 100 pupils, in classes of their own (STYLISED). The published means leave special classes out."),
        ("KLBETEGN", "Klassebetegnelse", "Name of the class, which the school chooses; the label is from the documentation page, because the variable list has none. STYLISED: 9.a, 9.b, or 9.s for a special class (8.a and so on in grade 8)."),
        ("INSTNR", lab("INSTNR"), "Number of the school, six characters. STYLISED and made up like IGINSTNR in UDDA: the municipality the pupil lives in on 31 December of the school year, 1 for the level, and one of two schools."),
    ]),
}
TEXT = {v[0] for v in SCHEMA["UDFK"][3]} - {"GRUNDSKOLEKARAKTER", "OPR_KARAKTER", "SKALA"}
DATES = set()
for _v in SCHEMA["UDFK"][3]:
    assert _v[0] in _LIST, f"{_v[0]} is not in Statistics Denmark's list for UDFK"

G7 = [-3, 0, 2, 4, 7, 10, 12]
CORR = 0.62      # STYLISED: share of the variation in a grade that is the pupil's own level in every exam; set so that the spread of pupils' averages comes close to STATUSU7
SAME = 0.6       # STYLISED: share of the rest that an exam and the teacher's grade in the same part of the subject have in common
LINK = 0.6       # STYLISED: correlation of that level with the person's rank in schooling, which sets the highest education they reach
FIXED, DRAWN, TEACHER, GRADE8 = "Bundne prøvefag", "Prøvefag til udtræk", "Standpunkt", "8. kl. prøvefag"
MISS = [("N", 0.99), ("S", 0.004), ("U", 0.003), ("D", 0.002), ("D15", 0.001)]
NORMAL, SPECIAL = "Normalklasser - fuldt årgangsopdelte", "Specialklasser"
LANG = "Sprog"   # stands for the pupil's second foreign language, Tysk or Fransk
# exams that can be drawn -> the first year (the 2009, 2010 and 2012 orders; Idræt and written physics and chemistry came in 2015 and with the joint exam)
HUMAN = {"Engelsk|Skriftlig": 2008, "Historie|Mundtlig": 2008, "Samfundsfag|Mundtlig": 2008, "Kristendomskundskab|Mundtlig": 2008, LANG + "|Mundtlig": 2008, LANG + "|Skriftlig": 2011}
SCIENCE = {"Biologi|Skriftlig": 2008, "Geografi|Skriftlig": 2008, "Matematik|Mundtlig": 2013, "Idræt|Praktisk/mundtlig": 2015, "Fysik/kemi|Skriftlig": 2017}
ORDEN = "Dansk|Orden"    # a mark for neatness beside the written composition, last in the order in force to July 2012
SINGLE = {"Fysik/kemi": "Fysik/kemi|Praktisk/mundtlig", "Biologi": "Biologi|Skriftlig", "Geografi": "Geografi|Skriftlig", "Historie": "Historie|Mundtlig",
          "Samfundsfag": "Samfundsfag|Mundtlig", "Kristendomskundskab": "Kristendomskundskab|Mundtlig"}   # one teacher's grade each -> the exam whose mean it gets
TRIO = ("Fysik/kemi", "Biologi", "Geografi")


def cuts(shape):
    """Cut-offs on a standard normal scale that give the published shares of the seven grades (mean of the five years)."""
    tot = [sum(x) for x in zip(*shape)]
    acc, out = 0, []
    for t in tot[:-1]:
        acc += t
        out.append(ND.inv_cdf(min(max(acc / sum(tot), 1e-5), 1 - 1e-5)))
    return out


CUT = {k: cuts(v) for k, v in K["shape"].items()}
_shift = {}


def shift(kind, mean):
    """How far the pupils' scale must move for the mean grade to be `mean`, with the published cut-offs."""
    key = (kind, round(mean, 4))
    if key not in _shift:
        c, lo, hi = CUT[kind], -4.0, 4.0
        for _ in range(50):
            m = (lo + hi) / 2
            p = [ND.cdf(x - m) for x in c] + [1.0]
            got = sum(g * (b - a) for g, a, b in zip(G7, [0.0] + p, p))
            lo, hi = (m, hi) if got < mean else (lo, m)
        _shift[key] = (lo + hi) / 2
    return _shift[key]


def level(t):
    """Pupils' average in Danish and mathematics, read off the published groups (STATUSU7) for those who were 18 two years later.
    STYLISED: the average inside each group (1, 3.7, 7 and 10); only the change from year to year is used."""
    n = K["spread"][str(t + 2)]
    mid = {"20": 1.0, "21": 3.7, "22": 7.0, "23": 10.0}
    return sum(n[k] * m for k, m in mid.items()) / sum(n[k] for k in mid)


def published(exam, t):
    """The mean grade of an exam: the published one, or the nearest year's. STYLISED: neatness has the mean of spelling."""
    exam = "Dansk|Retskrivning" if exam == ORDEN else exam
    tab = K["fixed"].get(exam) or K["drawn"].get(exam) or K["grade8"][exam.split("|")[0]]
    near = min(sorted(map(int, tab)), key=lambda y: abs(y - t))
    return tab[str(near)] + (level(t) - level(2011) if exam in K["fixed"] and t < 2011 else 0)


def gap(exam):
    """Girls' mean less boys' (2018). Exams without a published difference have the difference in the overall average."""
    f, part = exam.split("|")
    k = ("Matematik" if f == "Matematik" and part != "Mundtlig" else "Dansk mundtlig" if exam == "Dansk|Mundtlig" else "Dansk skriftlig" if f == "Dansk"
         else "Engelsk mundtlig" if exam == "Engelsk|Mundtlig" else "Fællesprøve" if f == JOINT else "I alt")
    return K["sex"][k][1] - K["sex"][k][0]


def fixed(t):
    """The fixed exams of a school year: physics and chemistry until 2015/2016, the joint science exam from 2016/2017.
    In 2015/2016 schools could choose the joint exam already; here none does."""
    return [e for e in K["fixed"] if e.split("|")[0] != ("Fysik/kemi" if t >= 2017 else JOINT)] + ([ORDEN] if t <= 2012 else [])


def teacher(t, lang):
    """The teacher's assessments of a school year: subject|part -> the exam whose mean it has."""
    out = {e: e for e in fixed(t) if e.split("|")[0] in ("Dansk", "Matematik", "Engelsk")}
    out |= {e: e for e in ("Matematik|Mundtlig", "Engelsk|Skriftlig", lang + "|Mundtlig", lang + "|Skriftlig")}
    return out | {s + "|Fagspecifik": JOINT + "|Praktisk/mundtlig" if t >= 2017 and s in TRIO else e for s, e in SINGLE.items()}


def no_rows(t):
    """Share of a year's pupils without any grade: the share whose average is unknown in STATUSU7 (the last year known for the later ones)."""
    n = K["spread"][str(min(t + 2, max(map(int, K["spread"]))))]
    return n["99"] / n["00"]


def after(G, files, rnd):
    """Make the file. STYLISED: which exams are drawn (one in the humanities and one in science, each of the pool as
    likely, the same for a class apart from the second language), which pupils have no grades, which second language and which subject in grade 8 a pupil takes.
    The pandemic: in 2020 every exam grade is the teacher's grade; in 2021 and 2022 the exams in Danish, mathematics and
    English were held and the higher of the two grades counts, and the other exams are the teacher's grades; the joint
    science exam is the mean of the three teacher's grades (order 402/2022, taken to hold for all three years). Drawn exams in
    physical education, which has no teacher's grade here, get a grade of their own."""
    rows, draw = [], {}
    where = {y: {r[0]: r[4] for r in files[f"BEF{y}12"]} for y in range(G.Y0 - 1, G.Y1 + 1)}
    for p in sorted(G.ALL, key=lambda q: q.pnr):
        if not p.path or p.path[0][2] != "H10" or not FIRST <= p.path[0][0].year <= LAST + 1:
            continue
        done, t = p.path[0][0], p.path[0][0].year
        if rnd.random() < no_rows(t):
            continue
        ability = LINK * p.ez + math.sqrt(1 - LINK ** 2) * rnd.gauss(0, 1)
        letter, nr = "s" if rnd.random() < 0.02 else rnd.choice("ab"), rnd.randrange(1, 3)
        lang = "Tysk" if rnd.random() < 0.8 else "Fransk"
        here = lambda tt: p.pnr in where[tt - 1] and (p.died is None or p.died > done.replace(year=tt))

        both = defaultdict(lambda: rnd.gauss(0, 1))       # part of a subject -> what its exam and its teacher's grade have in common

        def grade(exam, tt, part=None):
            kind = "Dansk" if exam.split("|")[0] in ("Dansk", "Engelsk", "Tysk", "Fransk", "Historie", "Samfundsfag", "Kristendomskundskab") else "Matematik"
            x = math.sqrt(CORR) * ability + math.sqrt(1 - CORR) * (math.sqrt(SAME) * both[part or exam] + math.sqrt(1 - SAME) * rnd.gauss(0, 1)) + shift(kind, published(exam, tt) + (0.5 if p.sex == 2 else -0.5) * gap(exam))
            return G7[sum(x > c for c in CUT[kind])]

        def why():
            return rnd.choices([m[0] for m in MISS], weights=[m[1] for m in MISS])[0]

        def add(exam, tt, form, niveau, g, reason="N"):
            subject, part = exam.split("|")
            klt = "08" if niveau == "FP8" else "09"
            g = g if reason == "N" else ""
            rows.append([p.pnr, f"{tt - 1}/{tt}", klt, subject, part, form, niveau, g, g, 7, reason, "Uoplyst" if form == TEACHER else "Ordinær", "N",
                         SPECIAL if letter == "s" else NORMAL, f"{int(klt)}.{letter}", f"{int(where[tt - 1][p.pnr]):03d}1{nr:02d}"])

        if 2021 <= t - 1 <= LAST and here(t - 1):
            e = rnd.choice(sorted(K["grade8"])) + "|Praktisk/mundtlig"
            add(e, t - 1, GRADE8, "FP8", grade(e, t - 1), why())
        if t > LAST or not here(t):
            continue
        key = (where[t - 1][p.pnr], nr, letter, t)
        if key not in draw:                               # a class has the same exams
            draw[key] = [rnd.choice([e for e, first in pool.items() if first <= t]) for pool in (HUMAN, SCIENCE)]
        drawn = [e.replace(LANG, lang) for e in draw[key]]
        covid = 2020 <= t <= 2022
        mine = {e: grade(src, t, e) for e, src in teacher(t, lang).items()}
        written = "N"
        for e in fixed(t):
            if e.startswith(JOINT) and covid:             # the mean of three grades, given as the nearest grade on the scale, the higher when halfway
                m = sum(mine[s + "|Fagspecifik"] for s in TRIO) / 3
                add(e, t, FIXED, "FP9", min(G7, key=lambda g: (abs(g - m), -g)))
            elif t == 2020:
                add(e, t, FIXED, "FP9", mine[e])
            else:
                g, reason = grade(e, t), why() if e != ORDEN else written    # one paper, two marks
                written = reason if e == "Dansk|Skriftlig" else written
                if covid and e in mine and reason == "N":  # the published means are of the grades after the rule, so the teacher's grade gives way
                    mine[e] = min(mine[e], g)
                add(e, t, FIXED, "FP9", g, reason)
        for e in drawn:
            own = mine.get(e, mine.get(e.split("|")[0] + "|Fagspecifik")) if covid else None
            add(e, t, DRAWN, "FP9", grade(e, t) if own is None else own, "N" if covid else why())
        for e, g in mine.items():
            add(e, t, TEACHER, "Uopl", g)
    files[FILE] = sorted(rows, key=lambda r: (r[0], r[1], r[3], r[4], r[5]))


def checks(G, files):
    """What must hold in the file; the run stops if one fails."""
    rows, cols = files[FILE], [v[0] for v in SCHEMA["UDFK"][3]]
    born = {p.pnr: p.born.year for p in G.ALL}
    for v in ("SKOLEAAR", "KLTRIN", "GRUNDSKOLEFAG", "FAGDISCIPLIN", "PROEVEFORM", "GRUNDSKOLENIVEAU", "PROEVEART", "PRIVATISTER", "KLASSETYPE"):
        ok = {c[0] for c in K["codes"][v]}
        odd = {r[cols.index(v)] for r in rows} - ok
        assert not odd, f"UDFK: {v} has values that are not in Statistics Denmark's value set: {odd}"
    assert len({(r[0], r[1], r[3], r[4], r[5]) for r in rows}) == len(rows), "UDFK: a pupil has the same assessment twice"
    assert all((r[7] == "") == (r[10] != "N") and r[7] == r[8] and (r[7] == "" or r[7] in G7) for r in rows), "UDFK: a grade and its reason do not agree"
    assert all(int(r[1][5:]) - born[r[0]] == (16 if r[2] == "09" else 15) for r in rows), "UDFK: a pupil of the wrong age"
    by, kom = defaultdict(dict), {t: {r[0]: r[4] for r in files[f"BEF{t - 1}12"]} for t in range(FIRST, LAST + 1)}
    for r in rows:
        by[(r[0], int(r[1][5:]))][(f"{r[3]}|{r[4]}", r[5])] = r[7]
        assert int(r[15][:3]) == int(kom[int(r[1][5:])][r[0]]), "UDFK: a school outside the municipality the pupil lives in"
    for (_, t), g in by.items():
        ex = {k: v for k, v in g.items() if k[1] != TEACHER}
        if any(k[1] == GRADE8 for k in g):
            assert len(g) == 1 and t >= 2021, "UDFK: grade 8"
            continue
        assert {k[0] for k in ex if k[1] == FIXED} == set(fixed(t)) and sum(k[1] == DRAWN for k in ex) == 2, f"UDFK: the exams of {t}"
        for (e, form), v in ex.items():
            mine = g.get((e, TEACHER), g.get((e.split("|")[0] + "|Fagspecifik", TEACHER)))
            if mine is not None and v != "" and (t == 2020 or t in (2021, 2022) and form == DRAWN):
                assert v == mine, "UDFK: a cancelled exam without the teacher's grade"
            assert not (t in (2021, 2022) and mine is not None and v != "") or v >= mine, "UDFK: an exam grade below the teacher's in 2021 or 2022"
    got = defaultdict(list)
    for r in rows:
        if r[5] == FIXED and r[7] != "" and r[4] != "Orden":
            got[f"{r[3]}|{r[4]}"].append((r[7], published(f"{r[3]}|{r[4]}", int(r[1][5:]))))
    for e, xs in got.items():
        a, b = (sum(x[i] for x in xs) / len(xs) for i in (0, 1))
        assert abs(a - b) < 7 * 3.4 / math.sqrt(len(xs)), f"UDFK: the mean of {e} is {a:.2f}, the published ones give {b:.2f}"
