"""The grades of upper secondary school for the population that generate.py simulates: UDG (the average of a finished education), UDGK (its single subjects), and
three school numbers at the end of UDDA.

The registers are read off lives that are already simulated, with random draws of their own, so the files of the other registers stay exactly as they were.
Labels come from Statistics Denmark's variable list, values from the value sets on its documentation pages, the level and the spread of the averages from StatBank and two
articles, and the subjects, levels, weights, exams and scales from laws and orders. fetch_leavers.py puts them, with addresses and terms, into leavers.json; the rules of the
orders are written out below. Everything else is marked STYLISED, as in generate.py.

UDDA: HFINSTNR, ALMINSTNR and ERHINSTNR are the number IGINSTNR showed while that education ran. Nothing is drawn. Grade 9 has the school of the pupil's grades in UDFK. Empty
for educations finished before the first file, or never seen running.

UDG. Who: everybody whose upper secondary education in UDDA (ALMAUDD 1199, 1539, 5090, 5080) was taken in Denmark and lies in the coverage of the real register: stx and hf from
August 1977, hhx and htx from August 2000. An education an immigrant brought along (HF_KILDE 3 or 9) has no row: no Danish school reported it.
The scale: order 448/2006, section 26, keeps the 13-point scale for those who began before August 2005. hf takes two years and the others three, so hf changes with the exams of
2007 and stx, hhx and htx with those of 2008.
The average: the curve of all averages of an exam year is read off STATUSV6 (shares below 5 and from 9 on) and DST's article of 2018 (from 10, 11 and 12 on), and moved for each programme
to its published mean. People are ranked inside exam year and programme by a score, and the rank is read off the curve. The score has the person's rank in schooling (weight LINK), the
exam average in grade 9 as far as schooling does not explain it (weight SCHOOL), a lead for women that together with what these two bring along gives the published difference, and
chance. (Women bring more from grade 9, but at the same education their rank in schooling is lower, because in Denmark and here more of them reach each level.) Averages on the 13-point scale are turned back with the table of order 96/2008.
STYLISED: a leaver is 20, so age 25 in year t stands for the exams of t - 5; exams before 1998 have the curve of 1998, those after 2020 that of 2020; programme means between the published
years lie on a line; SCHOOL; how averages above 11.0 on the 13-point scale spread, which the table leaves open.
LINK is fitted on one table, the averages of people of 28 to 30 in 2020 by whether they finished a higher education (fit_link below). No draw reads work, pay, benefits or health.

UDGK. Who: everybody in UDG with an exam in the coverage: stx and hf from 1998, hhx and htx from 2004.
Subjects, levels, kinds of grades, weights and how the average comes out of them follow the orders in force when the person began (LAWS in leavers.json). Every person's rows give exactly
KARAKTER_UDD: first the subjects, so that the number of subjects at level A gives the bonus; then a grade for each row around the average; then single grades move one step at a time until
the result, rounded as the order says, is the number in UDG; on the 7-point scale the average before bonus and rounding is at least 2.0, or the exam was not passed.
STYLISED: which line, subjects and optional subjects a person has (typical combinations that the orders allow); which exams are drawn; how many have extra subjects at level A;
how a person's grades spread; the year a subject ended; the exam forms of those who began from 2017 are those of 2013; Mathematics at level A of the old stx has one written grade and not two.

Not here, although in the real registers. UDG: other educations than the four (health and social care, eux, bachelor projects, master's theses), several rows of a person, pupils under old rules
who finished in 2008; the scales 0 and 2 (credit without a grade, passed); OFF_DATO, VERSION, CPRTYPE, CPRTJEK. UDGK: the short internal exams of the introductory term from 2017 on (weight 0.25 each);
rows of the overall result (TESTTYPE Eksamens resultat), and with them INSTNR_BEVIS, which is filled only there; the subjects at a lower level that were continued in the old hhx stand in the file, those of the
other programmes do not count and are left out; NIVEAU of the old hf, whose orders know no A, B and C; GYM_FAG (empty from 2010), COESA, the columns STUDYPROGRAM1 to 4, OFF_DATO, VERSION, CPRTYPE, CPRTJEK."""
import csv, json, math, os, random
from bisect import bisect_left
from collections import Counter, defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "leavers.json"), encoding="utf-8"))
_LIST = {reg: {v[0]: v for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("UDG", "UDGK", "UDDA")}
lab = lambda reg, v: _LIST[reg][v][1]
ND = NormalDist()
UDG, UDGK = "UDG202609", "UDGK202609"        # the names of the real files at the end of 2026; a new delivery gets a new name
PROG = {"1199": "stx", "1539": "hf", "5090": "hhx", "5080": "htx"}

SCHEMA = {
    "UDG": ("Karakterer for afsluttede uddannelser",
            "Grades of finished educations: here one row per person with an upper secondary education taken in Denmark (stx and hf from August 1977, hhx and htx from August 2000), with its average. One file for all years. "
            "In the real file a person can have several rows, and there are more educations", UDG, [
        ("PNR", lab("UDG", "PNR"), "Person identifier."),
        ("AUDD", lab("UDG", "AUDD"), "Code of the education: 1199 stx, 1539 hf, 5090 hhx, 5080 htx. Equal to ALMAUDD in UDDA. Older leavers of stx have 1145 or 1146 in the real register, here all have 1199, as in UDDA."),
        ("INSTNR", lab("UDG", "INSTNR"), "Number of the school, six characters: IGINSTNR of UDDA while the education ran, so made up. Empty for exams before the first file of UDDA."),
        ("KARAKTER_UDD", lab("UDG", "KARAKTER_UDD"), "Average of the exam times ten: 72 is 7.2. On the scale of SKALA: divide the two apart before any mean. On the 7-point scale it holds the bonus for extra subjects at level A (1.03 or 1.06), as the published means do. "
                         "Not verified: whether the real variable holds it; its value set goes above 120, which no average without the bonus reaches. Level and spread by exam year and programme follow published numbers; who has which average is STYLISED."),
        ("KARAKTER_UDD_VTIL", lab("UDG", "KARAKTER_UDD_VTIL"), "Date the education ended. Equal to ALM_VFRA in UDDA."),
        ("SKALA", lab("UDG", "SKALA"), "Scale, a number: 13 the old 13-point scale, 7 the 7-point scale. By order 448 of 2006: hf from the exams of 2007 and the others from those of 2008 have 7. The real file also has 0 (credit without a grade) and 2 (passed or not)."),
    ]),
    "UDGK": ("Enkeltfag fra gymnasiale uddannelser",
             "Single subjects in upper secondary school: one row per person, subject, level and kind of grade. One file for all years, stx and hf from 1998, hhx and htx from 2004. By the weights of the orders the rows of a person give KARAKTER_UDD in UDG", UDGK, [
        ("PNR", lab("UDGK", "PNR"), "Person identifier."),
        ("UDD", lab("UDGK", "UDD"), "Code of the education, the same as AUDD in UDG."),
        ("BEVISAAR", lab("UDGK", "BEVISAAR"), "Year of the diploma, as text."),
        ("INSTNR", lab("UDGK", "INSTNR"), "Number of the school, as in UDG."),
        ("FAG_TXT", lab("UDGK", "FAG_TXT"), "Subject, in the words of Statistics Denmark's value set. The compulsory subjects follow the orders; optional subjects are STYLISED."),
        ("NIVEAU", lab("UDGK", "NIVEAU"), "Level: A, B or C, - for projects and groups of subjects. Empty for hf on the 13-point scale: the orders of that time divide its subjects into common and optional ones, not into A, B and C."),
        ("TESTTYPE", lab("UDGK", "TESTTYPE"), "Kind of grade, in the words of the value set: Eksamen skriftlig, Eksamen mundtlig, projects, and the grades for the year's work, called Årskarakter ... to 2019 and Afsluttende standpunktskarakter ... from 2020 (STYLISED: the year the name changed). hf has no grades for the year's work. "
                     "Choose before taking a mean: a pupil has both kinds in most subjects. Which exams are drawn is STYLISED; there are ten in the three-year programmes, and from 2020 one more for each subject at level A above four."),
        ("KARAKTER", lab("UDGK", "KARAKTER"), "The grade on the scale of SKALA: 0, 3, 5, 6, 7, 8, 9, 10, 11, 13 or -3, 0, 2, 4, 7, 10, 12. STYLISED: how a person's grades spread around the average."),
        ("KARAKTER_OMREGNET", lab("UDGK", "KARAKTER_OMREGNET"), "The grade on the 7-point scale, by the table of order 96 of 2008; equal to KARAKTER on that scale."),
        ("SKALA", lab("UDGK", "SKALA"), "Scale, a text: 13-skala or 7-trinsskala. In UDG and UDFK SKALA is a number."),
        ("KARAFGTID", lab("UDGK", "KARAFGTID"), "Year the grade was given; empty for diplomas before 2005, as documented. STYLISED."),
    ]),
}
MORE_UDDA = [
    ("HFINSTNR", lab("UDDA", "HFINSTNR"), "Number of the school of the highest completed education: IGINSTNR of the years it ran, so made up; for grade 9 INSTNR in UDFK. Empty if it was finished before the first file or was not seen running. Two schools for each level in every municipality, by chance: not for studies of schools."),
    ("ALMINSTNR", lab("UDDA", "ALMINSTNR"), "The same for the highest completed general education (ALMAUDD)."),
    ("ERHINSTNR", lab("UDDA", "ERHINSTNR"), "The same for the highest completed education that qualifies for an occupation (ERHAUDD)."),
]
TEXT = {"INSTNR", "BEVISAAR", "FAG_TXT", "NIVEAU", "TESTTYPE"} | {v[0] for v in MORE_UDDA}
DATES = {"KARAKTER_UDD_VTIL"}
KINDS = {("UDGK", "SKALA"): "text"}          # a text here and a number in UDG and UDFK
for _reg, _d in SCHEMA.items():
    for _v in _d[3]:
        assert _v[0] in _LIST[_reg], f"{_v[0]} is not in Statistics Denmark's list for {_reg}"
COLS = [v[0] for v in SCHEMA["UDGK"][3]]


def extend(schema):
    """The new variables go at the end of UDDA, so the columns before them stay as they were."""
    schema["UDDA"][3].extend(MORE_UDDA)


# ---------- UDG ----------
LINK = 0.45           # fitted: fit_link() below gives 56.9 per cent below 5 for those without a higher education (published 57.1) and 24.1 for those with one (21.7)
SCHOOL = 0.55         # STYLISED: weight of the part of the average in grade 9 that schooling does not explain; the averages of grade 9 and of upper secondary school then correlate by about 0.7
FIRST_YEAR, LAST_YEAR = min(map(int, K["spread"])), max(map(int, K["spread"]))
GRID = [i / 100 for i in range(200, 1271)]    # averages from 2.00 to 12.70, the best one with the bonus
VALUES = sorted(int(c[0]) for c in K["codes"]["KARAKTER_UDD"] if c[0].lstrip("-").isdigit())
_curve, _shift = {}, {}


def line(points, t):
    """Published years on a straight line; outside them the nearest one."""
    x = sorted(map(int, points))
    t = max(x[0], min(x[-1], t))
    for a, b in zip(x, x[1:]):
        if a <= t <= b:
            return points[str(a)] + (points[str(b)] - points[str(a)]) * (t - a) / (b - a)
    return points[str(x[0])]


def curve(t):
    """The share of an exam year's averages up to each point of GRID: a smooth curve (monotone, Fritsch and Carlson) through the published shares."""
    t = max(FIRST_YEAR, min(LAST_YEAR, t))
    if t not in _curve:
        def shares(y):
            g = K["spread"][str(y)]
            n = sum(g.values())
            return g["21"] / n, g["23"] / n
        low, high = shares(t)
        # above 9: the published shares of 2010 and 2018 as parts of the group from 9 on, whose size is known for every year
        part = {q: line({y: v / 100 / shares(int(y))[1] for y, v in d.items()}, t) for q, d in K["top"].items()}
        x, y = [2.0, 5.0, 9.0, 10.0, 11.0, 12.0, 12.7], [0.0, low, 1 - high, 1 - high * part["10"], 1 - high * part["11"], 1 - high * part["12"], 1.0]
        h = [b - a for a, b in zip(x, x[1:])]
        s = [(b - a) / d for a, b, d in zip(y, y[1:], h)]
        m = [0.0] + [(2 * h[i] + h[i - 1] + h[i] + 2 * h[i - 1]) / ((2 * h[i] + h[i - 1]) / s[i - 1] + (h[i] + 2 * h[i - 1]) / s[i]) for i in range(1, len(s))] + [0.0]

        def at(v):
            i = min(len(h) - 1, max(j for j in range(len(x)) if x[j] <= v))
            u = (v - x[i]) / h[i]
            return y[i] * (1 + 2 * u) * (1 - u) ** 2 + h[i] * m[i] * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + h[i] * m[i + 1] * u * u * (u - 1)
        _curve[t] = [at(g) for g in GRID]
    return _curve[t]


def quantile(t, z):
    """The average of somebody z standard deviations above the middle of an exam year."""
    return GRID[min(bisect_left(curve(t), ND.cdf(z)), len(GRID) - 1)]


_NODES = [ND.inv_cdf((i + 0.5) / 800) for i in range(800)]
mean_at = lambda t, d: sum(quantile(t, z + d) for z in _NODES) / len(_NODES)


def solve(f, want):
    lo, hi = -3.0, 3.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < want else (lo, mid)
    return (lo + hi) / 2


def shift(prog, t):
    """How far a programme lies above the curve of all leavers, so that its mean is the published one."""
    if prog not in _shift:
        _shift[prog] = {y: solve(lambda d: mean_at(int(y), d), m) for y, m in K["programme"][prog].items()}
    return line(_shift[prog], t)


def women(t):
    """The distance between women and men, in standard deviations of the score, that gives the published difference in means."""
    if "women" not in _shift:
        _shift["women"] = {y: solve(lambda d: mean_at(int(y), d / 2) - mean_at(int(y), -d / 2), K["sex"]["women"][y] - m) for y, m in K["sex"]["men"].items()}
    return line(_shift["women"], t)


BACK = sorted((v, int(k)) for k, v in K["thirteen"].items())      # 7-point average x 10 -> 13-point average x 10


def thirteen(g):
    """An average on the 7-point scale (x 10) as one on the 13-point scale. STYLISED above 11.0, where the table ends: 12.0 to 12.7 become 11.0 to 11.7."""
    return 110 + round(g - 120) if g >= 120 else min(BACK, key=lambda p: (abs(p[0] - g), p[1]))[1]


def normal_scores(pairs):
    """{who: score} -> {who: normal score of the rank}; ties by the number of the person."""
    order = sorted((x, p) for p, x in pairs.items())
    return {p: ND.inv_cdf((i + 0.5) / len(order)) for i, (_, p) in enumerate(order)}


def averages(leavers, ez, sex, nine, seed):
    """{person: average x 10}. leavers: {person: (programme, exam year, scale)}; nine: {person: (school year, average in the exams of grade 9)}."""
    by_year = defaultdict(dict)
    for p, (y, x) in nine.items():
        by_year[y][p] = x
    school = {p: z for d in by_year.values() for p, z in normal_scores(d).items()}
    cells = defaultdict(list)
    for p in sorted(leavers):
        cells[leavers[p][:2]].append(p)
    rank = {p: z for who in cells.values() for p, z in normal_scores({q: ez[q] for q in who}).items()}
    both = [p for p in sorted(leavers) if p in school]
    rho = max(-0.95, min(0.95, sum(rank[p] * school[p] for p in both) / max(1, len(both)))) if len(both) > 30 else 0.0
    rest = {p: (school[p] - rho * rank[p]) / math.sqrt(1 - rho * rho) for p in both}
    have = {}                                        # women's lead that the score brings along without help
    for name, value in (("rank", rank), ("rest", rest)):
        side = [[value[p] for p in sorted(value) if sex[p] == s] for s in (1, 2)]
        have[name] = sum(side[1]) / len(side[1]) - sum(side[0]) / len(side[0]) if all(side) else 0.0
    out = {}
    for (prog, t), who in sorted(cells.items()):
        score, jitter = {}, {}
        for p in who:
            rnd = random.Random(f"{seed}-{p}")
            chance, jitter[p] = rnd.gauss(0, 1), rnd.random()
            weight = SCHOOL if p in rest else 0.0
            score[p] = LINK * rank[p] + weight * rest.get(p, 0.0) + math.sqrt(1 - LINK ** 2 - weight ** 2) * chance + (0.5 if sex[p] == 2 else -0.5) * (women(t) - LINK * have["rank"] - weight * have["rest"])
        for i, p in enumerate(sorted(who, key=lambda q: (score[q], q))):
            g = round(10 * quantile(t, ND.inv_cdf(min(max((i + jitter[p]) / len(who), 1e-6), 1 - 1e-6)) + shift(prog, t)))
            g = min(VALUES, key=lambda v: (abs(v - g), v))
            out[p] = g if leavers[p][2] == 7 else thirteen(g)
    return out


# ---------- UDGK: the subjects ----------
YEARLY = ("Idræt",)                                    # a grade for the year's work and never an exam at level C
S7, S13 = [-3, 0, 2, 4, 7, 10, 12], [0, 3, 5, 6, 7, 8, 9, 10, 11, 13]
TO7 = {0: -3, 3: 0, 5: 0, 6: 2, 7: 4, 8: 7, 9: 7, 10: 10, 11: 12, 13: 12}          # order 96/2008, annex 2, table 1
LANGUAGES = [("Tysk fortsættersprog", "B", 45), ("Fransk fortsættersprog", "B", 10), ("Spansk begyndersprog", "A", 33), ("Fransk begyndersprog", "A", 7), ("Tysk begyndersprog", "A", 3), ("Italiensk begyndersprog", "A", 2)]      # STYLISED weights
ARTS = ["Billedkunst", "Mediefag", "Musik", "Dramatik"]
# STYLISED: the subjects a line of study raises to level A, in this order until the person has as many as wanted, and those at level B; and how common the line is
LINES = {
    "stx": [(["Matematik", "Fysik", "Kemi", "Biologi"], ["Fysik", "Kemi", "Matematik"], 25), (["Biologi", "Matematik", "Kemi"], ["Kemi", "Matematik"], 15), (["Samfundsfag", "Matematik", "Engelsk"], ["Matematik"], 30),
            (["Engelsk", "Samfundsfag", "2. sprog", "Matematik"], ["Matematik"], 22), (["Musik", "Matematik", "Engelsk"], ["Matematik"], 8)],
    "hhx": [(["Virksomhedsøkonomi", "Afsætning", "Matematik"], [], 45), (["International økonomi", "Matematik", "Virksomhedsøkonomi"], ["Matematik"], 25), (["Afsætning", "International økonomi", "2. sprog"], [], 30)],
    "htx": [(["Matematik", "Fysik", "Kemi"], [], 40), (["Kemi", "Matematik", "Bioteknologi"], [], 25), (["Bioteknologi", "Matematik", "Kemi"], [], 15), (["Engelsk", "Matematik", "Teknologi"], [], 20)],
}
EXTRA = [(0, 78), (1, 17), (2, 5)]                     # STYLISED: subjects at level A above the usual number, per cent of leavers
WRITTEN = {   # the subjects and levels with a written exam (the annexes of orders 776, 777, 778 and 779/2013)
    "stx": {"Dansk A", "Engelsk A", "Engelsk B", "Matematik A", "Matematik B", "Biologi A", "Fysik A", "Kemi A", "Samfundsfag A", "Musik A"} | {f"{l} A" for l, _, _ in LANGUAGES},
    "hhx": {"Dansk A", "Engelsk A", "Matematik A", "Matematik B", "International økonomi A", "Afsætning A", "Virksomhedsøkonomi A", "Virksomhedsøkonomi B"} | {f"{l} A" for l, _, _ in LANGUAGES},
    "htx": {"Dansk A", "Engelsk A", "Engelsk B", "Matematik A", "Fysik A", "Kemi A", "Bioteknologi A"},
    "hf": {"Dansk A", "Engelsk A", "Engelsk B", "Matematik C", "Matematik B", "Samfundsfag A"},
}
_FORTS = {"Tysk fortsættersprog B", "Fransk fortsættersprog B"}
YEAR_WRITTEN = {   # and those with a written grade for the year's work without one (the same orders, sections 137 and 110; from 2020 order 497/2017, section 23)
    "stx": {"Matematik C", "Biologi B", "Fysik B", "Kemi B", "Naturgeografi B"} | _FORTS, "hhx": {"Matematik C"} | _FORTS, "htx": {"Matematik B", "Fysik B", "Kemi B", "Biologi B"},
    "2020": {"Matematik C", "Matematik B", "Biologi B", "Fysik B", "Kemi B", "Naturgeografi B"} | _FORTS}
N_EXAMS = 10                                           # the law: at least nine with the project (LBK 1074 and 1076/2013), at least ten from 2020 and before 2008; STYLISED: ten for everybody, and from 2020 one more for each subject at level A
                                                       # above the usual number (the ministry's guide to exam planning, 17 December 2024, https://uvm.dk/media/kkgb0cnr/241217-vejledning-til-eksamensplanlaegning-paa-gymnasiale-uddannelser.pdf)
BIOTECHNOLOGY = 2011                                   # first diplomas: a subject of three years that schools could offer from 2008 on (https://tidsskrift.dk/mona/article/view/167427)
PASSED, NO_BONUS = 2.0, 22                             # the average before bonus and rounding must be 2.0 (orders 262/2007, section 17, and 343/2016, section 41), so an average below 2.2 has no bonus here


def pick(rnd, options):
    """One of [(..., weight)], as likely as its weight."""
    u = rnd.random() * sum(o[-1] for o in options)
    for o in options:
        u -= o[-1]
        if u < 0:
            return o
    return options[-1]


class Exam:
    """The rows of one person: [subject, level, written or oral, kind, years before the diploma, weight in the first average, weight in the second], the grade is added later."""

    def __init__(self, rnd, year):
        self.rnd, self.year, self.rows, self.bonus = rnd, year, [], 100
        self.old = False        # the 13-point scale with grades for the year's work: two averages and their mean

    def add(self, fag, level, kind, form="M", ago=0, w=0.0, w2=0.0):
        self.rows.append([fag, level, form, kind, ago, w, w2])

    def ago(self, level, length):
        """How long before the diploma a subject ended. STYLISED: A at the end, B at the end or a year before, C in any year."""
        return 0 if level == "A" else self.rnd.randrange(2) if level == "B" or length == 2 else self.rnd.randrange(3)


def modern(prog, year, average, rnd):
    """The three-year programmes on the 7-point scale (exams from 2008)."""
    e, new = Exam(rnd, year), year >= 2020          # new: began from 2017 (law 1716/2016)
    usual = 3 if prog == "htx" and not new else 4
    more = pick(rnd, EXTRA)[0]
    more = max(more, 2 if average > 123 else 1 if average > 119 else 0) if average >= NO_BONUS else 0      # an average above 12 needs the bonus
    level = {"Dansk": "A"}
    tongue = pick(rnd, LANGUAGES)
    a_line, b_line, _ = pick(rnd, LINES[prog])
    if prog == "stx":
        level |= {"Historie": "A", "Engelsk": "B", "Oldtidskundskab": "C", "Idræt": "C", "Religion": "C", "Samfundsfag": "C", "Fysik": "C", "Matematik": "B" if new else "C", rnd.choice(ARTS): "C"}
        science = "Fysik" in b_line or "Biologi" in a_line[:1]
        three = ["Biologi", "Kemi", "Naturgeografi"]
        if new and science:
            level |= dict.fromkeys(three, "C")
        else:
            level |= dict.fromkeys(rnd.sample(three + (["Informatik"] if new else []), 2), "C")
        if new and not science:
            raised = rnd.choice(sorted(f for f in level if f in three))
            level[raised] = "B"
    elif prog == "hhx":
        level |= {"Engelsk": "A", "Historie" if new else "Samtidshistorie": "B", "Afsætning": "B", "International økonomi": "B", "Virksomhedsøkonomi": "B", "Erhvervsjura" if new else "Erhvervsret": "C",
                  "Matematik": "B" if new else "C", "Samfundsfag": "C"} | ({"Informatik": "C"} if new else {})
    else:
        craft = rnd.choice(["Teknikfag - byggeri og energi", "Teknikfag - design og produktion", "Teknikfag - proces levnedsmiddel og sundhed"] if not new else ["Teknikfag - byggeri og energi", "Teknikfag - digitalt design og udvikling", "Teknikfag - proces levnedsmiddel og sundhed", "Teknikfag - udvikling og produktion"])
        level |= {craft: "A", "Engelsk": "B", "Fysik": "B", "Kemi": "B", "Matematik": "B", "Teknologi": "B", "Biologi": "C", "Samfundsfag": "C", "Idehistorie" if new else "Teknologihistorie": "B" if new else "C",
                  rnd.choice(["Kommunikation/it", "Informatik"]) if new else "Kommunikation/it": "C"}
    if prog != "htx":
        level[tongue[0]] = tongue[1]
    for fag in b_line:
        if level.get(fag, "C") == "C":
            level[fag] = "B"
    for fag in [f for f in a_line if f != "Bioteknologi" or year >= BIOTECHNOLOGY] + ["Engelsk", "Matematik", "Samfundsfag", "2. sprog", "Fysik", "Kemi"]:
        if sum(v == "A" for v in level.values()) >= usual + more:
            break
        fag = tongue[0] if fag == "2. sprog" else fag
        if prog == "htx" and fag in (tongue[0], "Samfundsfag") or prog == "hhx" and fag in ("Samfundsfag", "Fysik", "Kemi"):
            continue
        level[fag] = "A"
        if fag == "Bioteknologi":
            level.pop("Biologi", None)              # biotechnology stands for biology
    level.setdefault(rnd.choice(["Psykologi", "Filosofi", "Erhvervsøkonomi"] if prog == "stx" else ["Psykologi", "Kulturforståelse", "Innovation"] if prog == "hhx" else ["Psykologi", "Filosofi", "Innovation"]), "C")        # an optional subject
    e.bonus = (100, 103, 106)[min(2, sum(v == "A" for v in level.values()) - usual)]          # order 343/2016, section 42, and 1276/2017, section 3
    exams, must = [], []
    for fag, l in level.items():
        ago, key = e.ago(l, 3), f"{fag} {l}"
        year_forms = "SM" if key in WRITTEN[prog] or key in YEAR_WRITTEN["2020" if new else prog] else "1"
        for f in year_forms:
            e.add(fag, l, "year", f, ago)
        if fag in YEARLY:
            continue
        forms = "SM" if key in WRITTEN[prog] else "M"
        if key == "Dansk A":
            must.append((fag, l, "S", ago))
            exams.append((fag, l, "M", ago))
        elif fag.startswith("Teknikfag"):
            must.append((fag, l, "M", ago))
        elif l == "A" and forms == "SM":            # at least one exam in a subject at level A with both
            first = rnd.choice("SM")
            must.append((fag, l, first, ago))
            exams.append((fag, l, "M" if first == "S" else "S", ago))
        else:
            exams += [(fag, l, f, ago) for f in forms]
    e.add("Studieområdeprojekt" if new and prog != "stx" else "Studieretningsprojekt", "-", "project")
    n = N_EXAMS - 1 - len(must) + (max(0, sum(v == "A" for v in level.values()) - usual) if new else 0)
    if not new:
        if prog == "stx":
            e.add("Almen studieforberedelse", "-", "exam")
        elif prog == "htx":
            e.add("Studieområde", "-", "exam")
        else:
            parts = ["Studieområde - erhvervscase", "Studieområde - det internationale område"]
            for part in parts:
                e.add(part, "-", "year", "1", 1)
            e.add(rnd.choice(parts), "-", "exam", "M", 1)
        n -= 1
    elif prog == "hhx":
        e.add("Erhvervscase", "-", "year", "1", 1)
    for fag, l, f, ago in must + rnd.sample(exams, max(0, min(n, len(exams)))):
        e.add(fag, l, "exam", f, ago)
    units = defaultdict(list)                       # order 343/2016, section 40, and 1276/2017, section 1: a subject's weight is shared by its grades
    for r in e.rows:
        units["area" if r[0].startswith("Studieområde") and r[3] != "project" else r[0]].append(r)
    for unit, rows in units.items():
        w = 2.0 if unit == "area" or rows[0][3] == "project" else 1.5 if unit in ("Almen studieforberedelse", "Erhvervscase") else {"A": 2.0, "B": 1.5, "C": 1.0}[rows[0][1]]
        for r in rows:
            r[5] = w / len(rows)
    return e


def modern_hf(year, average, rnd):
    """The two-year hf on the 7-point scale (exams from 2007): exams only."""
    e, new = Exam(rnd, year), year >= 2019
    more = pick(rnd, [(0, 96), (1, 4)])[0]           # STYLISED
    more = max(more, 2 if average > 123 else 1 if average > 119 else 0) if average >= NO_BONUS else 0
    e.bonus = (100, 103, 106)[more]
    level = {"Dansk": "A", "Engelsk": "B", "Matematik": "C", rnd.choice(ARTS): "C"}
    if more == 2:
        level["Engelsk"] = "A"
    if new:
        package = {"Samfundsfag": "A", "Psykologi": "B"} if more else rnd.choice([{"Psykologi": "B", "Samfundsfag": "B"}, {"Biologi": "B", "Idræt": "B"}, {"Matematik": "B", "Erhvervsøkonomi": "C"}, {"Psykologi": "C", "Biologi": "B"}])
        optional = ["Filosofi", "Erhvervsøkonomi", "Psykologi", "Latin"]
        extra = [rnd.choice([f for f in optional if f not in package])]
    else:
        package = {"Samfundsfag": "A"} if more else rnd.choice([{"Psykologi": "B"}, {"Samfundsfag": "B"}, {"Idræt": "B"}, {"Tysk fortsættersprog": "B"}])
        optional = ["Filosofi", "Erhvervsøkonomi", "Psykologi", "Latin", "Astronomi"]
        extra = rnd.sample([f for f in optional if f not in package], 1 if "Tysk fortsættersprog" in package or more else 2)
    level |= package | dict.fromkeys(extra, "C")
    for fag, l in level.items():
        ago = 0 if fag in ("Dansk", "Engelsk") else e.ago(l, 2)
        forms = "SM" if f"{fag} {l}" in WRITTEN["hf"] else "M"
        for f in forms:
            e.add(fag, l, "exam", f, ago, {"A": 2.0, "B": 1.5, "C": 1.0}[l] / len(forms))
    for group, w, ago, parts in (("Kultur- og samfundsfaggruppe", 2.0, 0, {"Historie": "B", "Religion": "C", "Samfundsfag": "C"}), ("Naturvidenskabelig faggruppe", 1.5, 1, {"Biologi": "C", "Geografi": "C", "Kemi": "C"})):
        if new:                                       # law 1716/2016, section 46: an oral exam in the group and one in one of its subjects, chosen by draw
            part = rnd.choice([p for p in parts if p not in level])
            e.add(group, "-", "exam", "M", ago, w / 2)
            e.add(f"{group} - {part}", parts[part], "exam", "M", ago, w / 2)
        else:
            e.add(group, "-", "exam", "M", ago, w)
    e.add("Større skriftlig opgave", "-", "essay", "S", 0, 1.5)
    return e


def old_hf(year, rnd):
    """hf on the 13-point scale (orders 605/1995 and 89/2004): the plain mean of all exam grades. The orders give no levels."""
    e = Exam(rnd, year)
    tongue = pick(rnd, [("Tysk", 80), ("Fransk", 20)])[0]
    science = rnd.sample(["Biologi", "Fysik-kemi", "Geografi"], 2)
    common = {"Dansk": "SM", "Matematik": "SM", "Engelsk": "M", tongue: "M", "Historie": "M", "Religion": "M", "Samfundsfag": "M"} | dict.fromkeys(science, "M")
    choice = rnd.sample(["Psykologi", "Samfundsfag", "Biologi", "Idræt", "Filosofi", "Billedkunst", "Erhvervsøkonomi", "Engelsk", "Film & tv", "Dramatik"], 3)
    for fag, forms in (common | {f: "SM" if f == "Engelsk" else "M" for f in choice}).items():       # an optional subject takes the place of the common one
        ago = 0 if fag in choice or fag in ("Dansk", "Historie", "Religion") else 1
        for f in forms:
            e.add(fag, "", "exam", f, ago, 1.0)
    e.add("Større skriftlig opgave", "", "essay", "S", 0, 1.0)
    return e


def two_averages(e, slots, must, n, project, weight, shared):
    """Old rules of the three-year programmes: the mean of the average of the grades for the year's work and that of the exams, where a year's grade stands in for an exam that was not drawn.
    slots: (subject, level, form, years before the diploma, whether there can be an exam); weight(subject, level): weight of a level in a subject, shared by its grades or given to each."""
    e.old = True
    free = [s for s in slots if s[4] and s[:3] not in must]
    drawn = set(must) | {s[:3] for s in e.rnd.sample(free, max(0, min(n - len(must), len(free))))}
    share = Counter(s[:2] for s in slots)
    share_exam = Counter(s[:2] for s in slots if s[4])
    for fag, level, form, ago, can in slots:
        w = weight(fag, level)
        taken = (fag, level, form) in drawn
        w_year, w_exam = w / (share[fag, level] if shared else 1), w / (share_exam[fag, level] if shared else 1) if can else 0.0
        e.add(fag, level, "year", "1" if share[fag, level] == 1 and form == "M" else form, ago, w_year, 0.0 if taken else w_exam)
        if taken:
            e.add(fag, level, "exam", form, ago, 0.0, w_exam)
    e.add(*project, 0, 0.0, 1.0)
    return e


def old_stx(year, rnd):
    """stx on the 13-point scale (orders 411/1999 and 22/2004; averages: 904/1996, 544/1999, 850/2003): the language line or the mathematics line."""
    e = Exam(rnd, year)
    level = {"Dansk": "A", "Historie": "A", "Engelsk": "B", "Billedkunst": "C", "Biologi": "C", "Geografi": "C", "Idræt": "C", "Musik": "C", "Oldtidskundskab": "C", "Religion": "C"}
    kept, other = pick(rnd, [("Tysk", 75), ("Fransk", 25)])[0], pick(rnd, [("Spansk", 50), ("Fransk", 40), ("Russisk", 7), ("Italiensk", 3)])[0]
    other = "Spansk" if other == kept else other
    written = set()
    if rnd.random() < 0.35:                         # STYLISED: the language line
        level |= {kept: "B", other: "C", "Latin": "C", "Naturfag": "C"}
        written.add("Engelsk")
        high = [pick(rnd, [("Engelsk", 60), (kept, 40)])[0]]
        high.append(rnd.choice([f for f in ("Samfundsfag", "Samfundsfag", "Engelsk", kept, "Musik") if f not in high]))
        middle = ["Psykologi", "Filosofi", "Film & tv", "Dramatik", "Erhvervsøkonomi"]
    else:
        level |= {"Fysik": "B", "Kemi": "C", "Matematik": "B", **({kept: "B"} if rnd.random() < 0.6 else {other: "C"})}
        high = list(rnd.choice([("Matematik", "Fysik"), ("Matematik", "Kemi"), ("Matematik", "Biologi"), ("Matematik", "Samfundsfag"), ("Matematik", "Engelsk"), ("Biologi", "Engelsk"), ("Kemi", "Engelsk")]))
        written.add("Matematik")
        middle = ["Datalogi", "Psykologi", "Filosofi", "Erhvervsøkonomi", "Astronomi", "Film & tv"]
    level |= dict.fromkeys(high, "A") | dict.fromkeys(rnd.sample(middle, rnd.choice([1, 2])), "C")
    written |= {"Dansk", *high}
    slots = []
    for fag, l in level.items():
        ago = e.ago(l, 3) if fag not in ("Oldtidskundskab", "Religion", "Billedkunst", "Idræt", "Psykologi", "Filosofi") else 0
        can = not (fag in ("Idræt", "Musik", "Billedkunst") and l == "C")
        slots += [(fag, l, f, ago, can) for f in ("SM" if fag in written else "M")]
    must = [s[:3] for s in slots if s[2] == "S"]
    return two_averages(e, slots, must, N_EXAMS, ("Større skriftlig opgave", "-", "essay", "S"), lambda fag, l: 0.5 if fag in ("Idræt", "Musik", "Billedkunst") and l == "C" else 1.0, False)


def old_business(prog, year, rnd):
    """hhx (order 249/2000) and htx (order 524/2000) on the 13-point scale; averages: order 368/1997, sections 20 and 22."""
    e = Exam(rnd, year)
    slots, must = [], []

    def subject(fag, l, forms, ago):
        slots.extend((fag, l, f, ago, True) for f in forms)
        if l == "A" and "S" in forms:
            must.append((fag, l, "S"))
    tongue = pick(rnd, [("Tysk", 70), ("Fransk", 15), ("Spansk", 15)])[0]
    if prog == "hhx":
        subject("Dansk", "A", "SM", 0)
        for fag, forms, ago in (("Engelsk", "SM", 1), ("Erhvervsøkonomi", "S", 1), ("Afsætning", "M", 1), ("International økonomi", "M", 0), ("Samtidshistorie", "M", 0), ("Informationsteknologi", "M", 1)):
            subject(fag, "B", forms, ago)
        subject("Erhvervsret", "C", "M", 0)
        subject("Erhvervscase", "-", "M", 1)
        lower = ["Erhvervsøkonomi", "Afsætning", "Engelsk", "Informationsteknologi"]
        if tongue == "Spansk":
            subject(tongue, "C", "M", 1)
        else:
            subject(tongue, "B", "SM", 1)
            lower.append(tongue)
        if rnd.random() < 0.7:                      # STYLISED: mathematics as the second two-year subject, else the other language
            subject("Matematik", "B", "SM", 1)
            lower.append("Matematik")
        else:
            subject("Fransk" if tongue != "Fransk" else "Tysk", "B", "SM", 1)
        for fag in rnd.sample(lower, pick(rnd, [(2, 75), (3, 25)])[0]):
            subject(fag, "A", "M" if fag in ("Afsætning", "Informationsteknologi") else "SM", 0)
        for fag in rnd.sample(["Psykologi", "Mediekundskab", "Kulturforståelse", "Miljø", "Design"], 4 - sum(s[1] == "A" for s in {s[:2] for s in slots}) + 1):
            subject(fag, "C", "M", 0)
        must.append(("Erhvervscase", "-", "M") if rnd.random() < 0.5 else ("Informationsteknologi", "B", "M"))
        project = ("Større skriftlig opgave", "-", "essay", "S")
    else:
        subject("Dansk", "A", "SM", 0)
        craft = pick(rnd, [("Teknikfag Byggeri og energi", 25), ("Teknikfag Design og produktion", 35), ("Teknikfag Service og kommunikation", 10), ("Teknikfag Proces og levnedsmiddel", 25), ("Teknikfag Natur og jordbrug", 5)])[0]
        subject(craft, "A", "M", 0)
        must.append((craft, "A", "M"))
        for fag, l, forms, ago in (("Teknologi", "B", "M", 1), ("Matematik", "B", "SM", 1), ("Fysik", "B", "M", 1), ("Kemi", "C", "M", 1), ("Biologi", "C", "M", 1), ("Engelsk", "B", "M", 1), ("Samfundsfag", "C", "M", 0)):
            subject(fag, l, forms, ago)
        must += [("Teknologi", "B", "M"), ("Matematik", "B", "S")]
        side = pick(rnd, [(tongue if tongue != "Spansk" else "Tysk", 50), ("Teknologihistorie", 25), ("Filosofi", 25)])[0]
        subject(side, "C", "M", 1)
        for fag in rnd.sample(["Matematik", "Matematik", "Fysik", "Engelsk", "Teknologi"], pick(rnd, [(1, 60), (2, 40)])[0]):
            if (fag, "A", "M") not in {s[:3] for s in slots}:
                subject(fag, "A", "M" if fag == "Teknologi" else "SM", 0)
        project = ("Teknikfag afsluttende projekt", "-", "final project", "M")
    twice = Counter(f for f, l in {s[:2] for s in slots})

    def weight(fag, l):
        if twice[fag] > 1:                          # continued from B to A: 0.5 for the lower level and 1 for the higher one
            return 1.0 if l == "A" else 0.5
        return 1.5 if l == "A" else 1.0
    return two_averages(e, slots, must, N_EXAMS, project, weight, True)


# ---------- UDGK: the grades ----------
def result(e, grades):
    """The average x 10 that the grades of an exam give, rounded as the orders say: to one decimal, up when halfway."""
    tenth = lambda x: math.floor(10 * x + 0.5 + 1e-9)
    first = sum(r[5] * g for r, g in zip(e.rows, grades)) / e.total
    if not e.old:
        return tenth(first * e.bonus / 100)
    second = sum(r[6] * g for r, g in zip(e.rows, grades)) / e.total2
    return tenth((tenth(first) + tenth(second)) / 20)


def deal(e, want, scale, rnd):
    """Grades around the average that give it exactly. STYLISED: their spread, and that the grades of one subject lie closer together."""
    steps = S7 if scale == 7 else S13
    e.total, e.total2 = sum(r[5] for r in e.rows), sum(r[6] for r in e.rows)
    middle, spread, own = want / 10 / (e.bonus / 100), 2.3 if scale == 7 else 1.0, {}
    at = []
    for r in e.rows:
        x = middle + spread * (0.75 * own.setdefault(r[0], rnd.gauss(0, 1)) + 0.66 * rnd.gauss(0, 1))
        at.append(min(range(len(steps)), key=lambda k: abs(steps[k] - x)))
    for _ in range(20000):
        grades = [steps[k] for k in at]
        off = want - result(e, grades)
        if off == 0:
            if scale == 13 or sum(r[5] * g for r, g in zip(e.rows, grades)) >= (PASSED - 1e-9) * e.total:
                return grades
            off = 1                                  # rounded up to a pass: not enough
        k = rnd.randrange(len(at))
        if abs(off) <= 2 and rnd.random() < 0.3:     # close by: a step the other way now and then, so that two steps of different size can meet the number
            off = -off
        at[k] = max(0, min(len(steps) - 1, at[k] + (1 if off > 0 else -1)))
    raise AssertionError(f"UDGK: no grades give {want} on scale {scale} with {len(e.rows)} rows and bonus {e.bonus}")


def label(form, kind, year):
    """The words of TESTTYPE."""
    if kind == "year":
        return ("Årskarakter " if year < 2020 else "Afsluttende standpunktskarakter ") + {"S": "skriftlig", "M": "mundtlig", "1": "samlet"}[form]
    return {"exam": "Eksamen skriftlig" if form == "S" else "Eksamen mundtlig", "project": "Opgave/Projekt", "essay": "Større skriftlig opgave", "final project": "Eksamensprojekt"}[kind]


def subjects(prog, year, scale, want, seed):
    """The rows of one person: subject, level, kind of grade, grade, year it was given. Each person has a stream of its own."""
    rnd = random.Random(seed)
    if scale == 7:
        e = modern_hf(year, want, rnd) if prog == "hf" else modern(prog, year, want, rnd)
    else:
        e = old_hf(year, rnd) if prog == "hf" else old_stx(year, rnd) if prog == "stx" else old_business(prog, year, rnd)
    grades = deal(e, want, scale, rnd)
    rows = [(r[0], r[1], label(r[2], r[3], year), g, year - r[4]) for r, g in zip(e.rows, grades)]
    return sorted(rows, key=lambda r: (r[0], r[1], r[2]))


# ---------- the files ----------
def after(G, files, big, seed_average, seed_subjects):
    """Fill the three columns of UDDA, then make UDG and UDGK."""
    ran, nine, points = {}, {}, defaultdict(list)
    at = {v[0]: k for k, v in enumerate(G.SCHEMA["UDFK"][3])}
    for r in files["UDFK202607"]:
        if r[at["KLTRIN"]] == "09":
            nine[r[0]] = r[at["INSTNR"]]
            if r[at["PROEVEFORM"]] == "Bundne prøvefag" and r[at["GRUNDSKOLEKARAKTER"]] != "":
                points[r[0], int(r[at["SKOLEAAR"]][5:])].append(r[at["GRUNDSKOLEKARAKTER"]])
    leavers, date, abroad = {}, {}, set()
    for y in range(G.Y0, G.Y1 + 1):
        for r in files[f"UDDA{y}09"]:
            p = r[0]
            r += [nine.get(p, "") if code == "1009" else ran.get((p, code), "") for code in (r[1], r[7], r[9])]
            if r[4]:
                ran[p, r[4]] = r[6]
            if r[7] in PROG:
                leavers[p], date[p] = r[7], r[8]
                if r[3] != 15 and r[8] <= r[2]:
                    abroad.add(p)
    who = {}
    for p, code in leavers.items():
        if p not in abroad and date[p] >= ("1977-08-01" if code in ("1199", "1539") else "2000-08-01"):
            year = int(date[p][:4])
            who[p] = (PROG[code], year, 7 if year >= (2007 if code == "1539" else 2008) else 13)
    people = {q.pnr: q for q in G.ALL if q.pnr in who}
    grade = averages(who, {p: q.ez for p, q in people.items()}, {p: q.sex for p, q in people.items()}, {p: (y, sum(v) / len(v)) for (p, y), v in points.items()}, seed_average)
    files[UDG] = [[p, leavers[p], ran.get((p, leavers[p]), ""), grade[p], date[p], who[p][2]] for p in sorted(who)]
    n, m = 0, 0
    with open(os.path.join(G.OUT, UDGK + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(COLS)
        for p, code, school, g, _, scale in files[UDG]:
            prog, year, _ = who[p]
            if year < (1998 if prog in ("stx", "hf") else 2004):
                continue
            rows = subjects(prog, year, scale, g, f"{seed_subjects}-{p}")
            w.writerows([p, code, year, school, fag, level, test, k, k if scale == 7 else TO7[k], "7-trinsskala" if scale == 7 else "13-skala", when if year >= 2005 else ""] for fag, level, test, k, when in rows)
            n, m = n + len(rows), m + 1
    big[UDGK] = n
    print(f"   {UDG}: {len(files[UDG]):,} rows, {sum(r[5] == 13 for r in files[UDG]):,} on the 13-point scale; {len(abroad):,} educations from abroad left out; {UDGK}: {n:,} rows of {m:,} people")


def checks(G, files, big):
    """What must hold in the finished files; the run stops if something does not."""
    ok = {v: {c[0] for c in K["codes"][v]} for v in ("FAG_TXT", "NIVEAU", "TESTTYPE", "KARAKTER", "SKALA")}
    udda, foreign = {}, set()
    for y in range(G.Y0, G.Y1 + 1):
        for r in files[f"UDDA{y}09"]:
            assert len(r) == 14 and all(len(x) in (0, 6) for x in r[11:]) and (r[9] or not r[13]), f"UDDA{y}09: a school number"
            if r[7] in PROG:
                udda[r[0]] = (r[7], r[8])
                if r[3] in (3, 9) and r[8] <= r[2]:
                    foreign.add(r[0])
    rows = {r[0]: r for r in files[UDG]}
    want = {p for p, (code, d) in udda.items() if p not in foreign and d >= ("1977-08-01" if code in ("1199", "1539") else "2000-08-01")}
    assert len(rows) == len(files[UDG]) and set(rows) == want, f"{UDG}: not the people with an upper secondary education taken in Denmark"
    assert all((r[1], r[4]) == udda[p] for p, r in rows.items()), f"{UDG}: another education or date than in UDDA"
    assert all(r[3] in VALUES and (20 <= r[3] <= 127 if r[5] == 7 else 60 <= r[3] <= 117) for r in rows.values()), f"{UDG}: an average outside the value set"
    assert all(r[5] == (7 if int(r[4][:4]) >= (2007 if r[1] == "1539" else 2008) else 13) for r in rows.values()), f"{UDG}: the scale"
    for prog, code in ((v, k) for k, v in PROG.items()):       # the mean of a programme is the one it was drawn from
        got = [(r[3] / 10, mean_at(int(r[4][:4]), shift(prog, int(r[4][:4])))) for r in rows.values() if r[1] == code and r[5] == 7]
        if len(got) >= 30:
            a, b = (sum(x[i] for x in got) / len(got) for i in (0, 1))
            assert abs(a - b) < 6 * 2.5 / math.sqrt(len(got)), f"{UDG}: the mean of {prog} is {a:.2f}, the published numbers give {b:.2f}"
    n, seen, last = 0, set(), None
    with open(os.path.join(G.OUT, UDGK + ".csv"), encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh)
        assert next(rd) == COLS
        for p, code, year, school, fag, level, test, k, k7, scale, when in rd:
            n += 1
            if p != last:
                assert p not in seen, f"{UDGK}: not sorted"
                seen.add(p)
                last, mine = p, set()
            u = rows[p]
            assert (code, school) == (u[1], u[2]) and year == u[4][:4] and scale == ("7-trinsskala" if u[5] == 7 else "13-skala"), f"{UDGK}: not as in {UDG}"
            assert fag in ok["FAG_TXT"] and (level in ok["NIVEAU"] or level == "" and code == "1539" and u[5] == 13) and test in ok["TESTTYPE"] and k in ok["KARAKTER"], f"{UDGK}: {fag}, {level}, {test}, {k} is not in the value sets"
            assert int(k) in (S7 if u[5] == 7 else S13) and (fag, level, test) not in mine, f"{UDGK}: a grade off the scale, or a subject twice"
            assert not (code == "1539" and "karakter" in test), f"{UDGK}: a grade for the year's work in hf"
            mine.add((fag, level, test))
    assert n == big[UDGK] and seen == {p for p, r in rows.items() if r[4][:4] >= ("1998" if r[1] in ("1199", "1539") else "2004")}, f"{UDGK}: somebody missing or too many"


def fit_link(G):
    """Prints, for some values of LINK, the share below 5 and from 9 on among people of 28 to 30 in 2020 who finished a higher education and among those with none, next to STATUSV6.
    Programmes are weighted to Denmark's leavers. Run by hand in a build of 100,000: python3 -c "import generate as G, leavers_register as L; G.init(); L.fit_link(G)"; nothing in a build calls it."""
    global LINK
    weight = {"stx": 22110, "hf": 4488, "hhx": 7085, "htx": 2912}           # leavers of 2010, StatBank UDDAKT30
    who, high = {}, {}
    for p in G.ALL:
        step = next((s for s in p.path or [] if s[1] in PROG), None)
        if step and step[0].year <= 2020 and 28 <= 2020 - p.born.year <= 30 and p.ie != 2:
            who[p.pnr] = (PROG[step[1]], step[0].year, 7 if step[0].year >= (2007 if step[1] == "1539" else 2008) else 13)
            done = [s[2] for s in p.path if s[0].year <= 2020]
            running = any(s[0].year > 2020 for s in p.path)
            high[p.pnr] = "FULDFOERT" if max(done) >= "H40" else "INGENREG" if not running else "IGANG"
    ez, sex = {p.pnr: p.ez for p in G.ALL}, {p.pnr: p.sex for p in G.ALL}
    size = Counter(v[0] for v in who.values())
    table = K["status_2020"]
    print("published", {s: [round(100 * table[s][g] / sum(table[s].values()), 1) for g in ("21", "23")] for s in ("FULDFOERT", "INGENREG")})
    for LINK in (0.2, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6):
        out = defaultdict(lambda: [0.0, 0.0, 0.0])
        for k in range(5):
            g = averages(who, ez, sex, {}, f"fit{k}")
            for p, (prog, _, scale) in who.items():
                x = g[p] if scale == 7 else K["thirteen"].get(str(g[p]), 120)
                w = weight[prog] / size[prog]
                o = out[high[p]]
                o[0], o[1], o[2] = o[0] + w, o[1] + w * (x < 50), o[2] + w * (x >= 90)
        print(LINK, {s: [round(100 * out[s][1] / out[s][0], 1), round(100 * out[s][2] / out[s][0], 1)] for s in ("FULDFOERT", "INGENREG")})
