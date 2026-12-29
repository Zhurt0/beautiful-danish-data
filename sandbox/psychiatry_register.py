"""The psychiatric part of the patient register (Landspatientregisteret, psykiatri) for the population that generate.py simulates: PSYK_ADM, PSYK_DIAG and PSYK_PERS,
all contacts that ended from 2008 to 2018, in one file each, as Statistics Denmark has them.

PSYK_ADM has a row per contact (a stay in one ward, or a course of visits, which can run over several years), PSYK_DIAG its diagnoses, PSYK_PERS the days of the visits; RECNUM joins the three.
They are read off lives that are already simulated (BEF, DOD, FTBARN's births, LMDB and LPR_ADM), with random draws of their own, so the files of the other registers stay exactly as they were.
**A contact here changes nobody's pay, work, benefits, medicine, stays in hospital or life, and nothing of the kind brings one in that year** (check_no_effect_psychiatry.py):
the draw reads no pay and no work status, and of medicine and somatic contacts only whether a person EVER has them. The files are the same with and without the planted effect.

Names and labels are Statistics Denmark's. Codes and rules are from the reporting rules of the Danish Health Data Authority (2016, technical part:
https://cdn1.gopublic.dk/sundhedsdatastyrelsen/media/15750/FI%202016%201%20TEKN.pdf, guide, chapter 8 psychiatry: https://cdn1.gopublic.dk/sundhedsdatastyrelsen/media/15747/FI%202016%202%20VEJL.pdf).
How many people are in- and outpatients, how many stays and visits they have, and how many have a contact with each group of diagnoses is published by the Authority, Statistics Denmark and Eurostat;
fetch_psychiatry.py puts it into psychiatry.json and says what each source allows. The Authority counts a person as psychiatric also if a medical ward gave the diagnosis from chapter F. Those contacts are
in LPR_ADM, so their people are taken off the places here, and both registers together meet the published number.

STYLISED, as in generate.py, is everything about WHO it is, WHEN it is, and which code INSIDE a group:
- Run-in: RUN_IN years before the first, with the level of the first, so that courses are under way on 1 January 2008. Contacts that ended before 2008 are dropped.
- New or known: a share of the outpatients of a year (NEW, rising over the years) has never been seen before; of the others four in five (LAST_YEAR) were seen the year before.
- Who: by age and sex as published; a trait that is fixed for life; people who ever redeem medicine for the mind (N05A, N06A, N06BA) from 2008 to 2018 six times as often (MEDICINE; taken out again within sex and
  ten years of age); people who ever have a diagnosis from chapter F in LPR_ADM four times as often (CHAPTER_F). Ever, not that year: a link by year would make a jump around a first contact that nobody planted.
- Diagnosis: a new patient gets a group by the published first contacts and mostly keeps it (KEEP; only the groups in LOOSE are ever drawn again). TILT moves the groups so that the published numbers of people with
  a contact in ten years are met: these are SET, and are no test. The code inside a group is by weights set by hand (INSIDE). Most people have a second lasting group (SECOND), a further diagnosis on some contacts (FURTHER).
- Inpatients come first from the outpatients of the year, in the published share, people with psychosis or substance use more often (WARD_MORE).
- Stays and visits per person: the published classes, dealt out in the order of what is usual for the group and chance. Visits are counted as physical attendance (PHYSICAL).
- Length of a stay: the published shares of no night, one night and more; longer ones with the published mean of the diagnosis. Rows beyond one per stay are moves between wards, joined by C_UDM F.
- Days: a stay ends on any day of the year, visits are Monday to Friday. What falls on or after the day of death is dropped, never moved. No stay over a day on which the woman gives birth or
  over a stay in a somatic hospital; no visit during either. An outpatient of the next year goes on with the same contact seven times in ten (GO_ON).
Four facts were looked at when constants were set: for 2018 the ten kinds of diagnosis in ten years, first contacts in ten years, and kinds of diagnosis per person; and the number of rows of PSYK_ADM at Statistics Denmark (GO_ON). check_psychiatry_births.py has the tests.
Not verified: the form of RECNUM; that V_SENGDAGE follows the rule of IANTDG here; which contacts the real file closes when it ends.

Not here, although in the real register: psychiatric emergency visits (C_PATTYPE 3, before 2014; their number was not found in a source that can be opened, so their people and visits are among the outpatients);
the reason of the contact (C_KONTAARS: blank in the real file from 2014, required for inpatients until June 2009; it would be blank for all); acute or planned (C_INDM); hospital, ward and speciality; the referral;
the legal terms of a stay and coercion; staff, kind and place of a visit; self-harm and assault (DX60 to DY09), which are allowed here but counted nowhere; other diagnoses than chapter F and five Z codes."""
import csv, json, math, os, random
from collections import Counter, defaultdict
from patients_register import LISTED, NEVER, in_use, number, text, within

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "psychiatry.json"), encoding="utf-8"))
_LIST = {reg: {v[0]: v for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("PSYK_ADM", "PSYK_DIAG", "PSYK_PERS")}
FIRST, LAST = K["years"]
FILE_YEAR = LAST + 1            # the real files are named after 2019, though no contact here is from then

# ---------- what is set by hand (STYLISED) ----------
RUN_IN = 5
NEW = (0.02, 0.35)              # share of a year's outpatients nobody saw before, in the first and in the last year
LAST_YEAR = 0.8                 # of the others, seen the year before
PHYSICAL = 0.62                 # visits: the Authority's newer key figures, physical attendance only, are 0.60 to 0.64 of the older ones in 2016 to 2018
TRAIT = 0.6                     # standard deviation of the logarithm of a person's lasting weight
MEDICINE, CHAPTER_F = 6.0, 4.0
KEEP, LOOSE = 0.85, {"F4", "F9", "F99", "other"}
SECOND, FURTHER = 0.95, 0.7
GO_ON = 0.5
WARD_MORE = {"F1": 3.0, "F2": 3.0}
VISIT_SHAPE = 0.45              # of the chance that ranks people for the number of visits
LONG_SHAPE = 0.6                # of the spread of stays with two nights or more
OF_LPR = 1.3                    # visits in the year of a person with an outpatient contact for a diagnosis in chapter F in LPR_ADM
TILT = {"child": {"F2": 0.7, "F3": 1.15, "F4": 1.05, "F5": 1.15, "F7": 1.5, "F8": 1.05, "F9": 1.55},          # both set on the ten kinds of diagnosis in ten years, 2018
        "adult": {"F2": 0.24, "F3": 0.95, "F4": 1.35, "F5": 1.35, "F7": 0.3, "F8": 0.7, "F9": 1.65}}
OLDER = {"F0": 8, "F1": 0.5, "F2": 0.5, "F9": 0.02, "F8": 0.02}              # weight of a group from 65 on, against adults
GROUPS = ["F0", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F99", "other"]
INSIDE = {g: [("D" + c, float(w)) for c, w in zip(s.split()[::2], s.split()[1::2])] for g, s in {
    "F0": "F001 1 F009 1 F019 1.5 F039 3 F059 1.5 F067 1 F069 1 F070 .4 F079 .6",
    "F1": "F100 1 F102 4 F103 .5 F109 .5 F112 .5 F119 .1 F121 .4 F122 1 F129 .2 F132 .4 F142 .3 F152 .3 F192 1 F195 .3 F199 .2",
    "F2": "F200 4.5 F203 .8 F209 .7 F219 1.6 F220 .7 F229 .3 F231 .3 F239 .5 F250 .2 F251 .3 F259 .2 F299 1",
    "F3": "F310 .3 F313 .7 F316 .3 F319 1.1 F320 .6 F321 2.2 F322 1 F329 .7 F331 1.7 F332 .9 F334 .4 F339 .5 F341 .3",
    "F4": "F400 .3 F401 .5 F402 .3 F410 2 F411 2 F412 .5 F419 .5 F420 .3 F421 .2 F422 .45 F429 .1 F430 1.5 F431 3.5 F432 6.2 F438 .8 F439 1.2 F449 .3 F452 .2 F454 .15 F459 .15",
    "F5": "F500 3 F501 1 F502 2 F503 .5 F509 .65 F519 .5 F530 .2 F531 .1 F539 .1",
    "F6": "F603 4.5 F604 .5 F606 .8 F607 .5 F609 1.7 F610 .6 F640 .4",
    "F7": "F700 2 F709 3 F719 2 F729 .7 F799 1",
    "F8": "F840 2.5 F841 1 F845 3.5 F848 .7 F849 1.3 F819 .4 F839 .4 F899 .3",
    "F9": "F900 30 F901 3 F908 2.3 F909 4 F988 6 F913 1 F919 2 F928 1.4 F929 1.5 F938 1 F939 1.5 F941 .4 F949 .6 F952 .6 F959 .4 F989 1.5",
    "F99": "F999 1",
    "other": "Z032 7 Z004 1 Z038 .6 Z039 .6 Z865 .3"}.items()}
AGES = [("F00", 60, 999), ("F01", 55, 999), ("F03", 60, 999), ("F05", 40, 999), ("F06", 30, 999), ("F07", 18, 999), ("F10", 13, 999), ("F1", 14, 999), ("F22", 18, 999), ("F2", 12, 999), ("F31", 14, 999), ("F33", 13, 999), ("F34", 16, 999),
        ("F3", 8, 999), ("F40", 5, 999), ("F4", 3, 999), ("F50", 8, 999), ("F53", 15, 60), ("F60", 16, 999), ("F61", 16, 999), ("F64", 12, 999), ("F7", 2, 999), ("F8", 2, 999), ("F90", 3, 999), ("F988", 3, 999), ("F91", 3, 30), ("F92", 3, 30),
        ("F93", 2, 22), ("F94", 2, 22), ("F95", 2, 30), ("F98", 2, 22), ("Z865", 18, 999)]      # the first line that fits a code counts
SUBSTANCE = {"DF11": "DT401", "DF15": "DT436A", "DF16": "DT408"}       # the substance is asked for (reporting rules 2016, 4.2.9); which one is STYLISED
CHILDBED = 180                  # days after a birth on which F53 can begin
CELLS = [("child", 0, 6, "0-18"), ("child", 7, 12, "0-18"), ("child", 13, 18, "0-18"), ("adult", 19, 39, "19-39"), ("adult", 40, 64, "40-64"), ("adult", 65, 74, "65-74"), ("adult", 75, 84, "75-84"), ("adult", 85, 125, "85+")]
CHILD_WEIGHT = lambda a: 0.15 if a < 4 else 1.0 if a < 13 else 1.6              # outpatients of 0 to 18: the ages inside, by hand
MIND = (("N05A", 4), ("N06A", 4), ("N06BA", 5))

lab = lambda reg, v: _LIST[reg][v][1]
_CODE = "D and the ICD-10 code without a dot, five characters (DF200). Real codes have five or more, so test the beginning of a code and not the whole of it. "
SCHEMA = {
    "PSYK_ADM": ("Landspatientregistret psykiatri - administrative oplysninger",
                 "The patient register, psychiatry, contacts: one row per contact with a psychiatric ward that ended from 2008 to 2018, all years in one file named after 2019 as at Statistics Denmark. A stay is one row per ward: a row with C_UDM F is followed "
                 "by the next ward's row, which starts the same day. A course of visits is one row and can run over years. A contact here changes nobody's pay, work, benefits or medicine. Contacts for a diagnosis from chapter F on medical wards are in LPR_ADM; published numbers count both",
                 f"PSYK_ADM{FILE_YEAR}", [
        ("PNR", lab("PSYK_ADM", "PNR"), "Person identifier. Everybody here is in BEF."),
        ("RECNUM", lab("PSYK_ADM", "RECNUM"), "Number of the contact, the key to PSYK_DIAG and PSYK_PERS. Here it runs on after the last number of LPR_ADM, in the order of D_UDDTO; the form of the real number is not verified."),
        ("C_PATTYPE", lab("PSYK_ADM", "C_PATTYPE"), "Kind of patient, text: 0 inpatient, 2 outpatient. The real file also has 3, the emergency room, for contacts that began before 2014; not here, because their number was not found in a source that can be opened: these people are among the outpatients."),
        ("C_UDM", lab("PSYK_ADM", "C_UDM"), "How the contact ended, text: F to another ward; otherwise, for inpatients, 1 to the own doctor or A other, three to one (STYLISED). Outpatients always have 1. Nobody dies in a psychiatric ward here (8)."),
        ("C_ADIAG", lab("PSYK_ADM", "C_ADIAG"), "Main diagnosis. " + _CODE + "How many people have a contact with each group of chapter F (F0 to F9) follows published numbers; which code inside the group is by hand (STYLISED): do not study it. The group does not follow sex, though in life eating disorders, alcohol, ADHD and others do. DF (five characters or fewer from the left) covers all but DZ004, DZ032, DZ038, DZ039 and DZ865."),
        ("D_INDDTO", lab("PSYK_ADM", "D_INDDTO"), "First day of the contact; for outpatients the day of the first visit. It can lie before 2008."),
        ("D_UDDTO", lab("PSYK_ADM", "D_UDDTO"), "Last day of the contact, 2008 to 2018; for outpatients the day of the last visit. Courses that would go on after 2018 end with their last visit in 2018 here."),
        ("V_SENGDAGE", lab("PSYK_ADM", "V_SENGDAGE"), "Bed days of an inpatient: last day minus first day, and 1 if they are the same, as in LPR_ADM (not verified for this file). Empty for outpatients."),
        ("C_KOM", lab("PSYK_ADM", "C_KOM"), "Municipality of residence when the contact began, text of three digits: KOM in BEF of the December after, or of the December before if the person had not yet moved (BOP_VFRA). Before 2008 the one of 31 December 2007."),
        ("V_ALDER", lab("PSYK_ADM", "V_ALDER"), "Age in completed years when the contact began."),
    ]),
    "PSYK_DIAG": ("Landspatientregistret psykiatri - diagnoser",
                  "The patient register, psychiatry, diagnoses: one row per diagnosis of a contact in PSYK_ADM, the main one included. Join on RECNUM. The diagnoses of the referral (type H) are not here, and no codes for self-harm or assault (DX60 to DY09)",
                  f"PSYK_DIAG{FILE_YEAR}", [
        ("RECNUM", lab("PSYK_DIAG", "RECNUM"), "The contact in PSYK_ADM."),
        ("C_DIAG", lab("PSYK_DIAG", "C_DIAG"), "Diagnosis. " + _CODE),
        ("C_DIAGTYPE", lab("PSYK_DIAG", "C_DIAGTYPE"), "Kind of diagnosis, text: A main (one per contact, equal to C_ADIAG), B further. Most patients have a second lasting illness of chapter F, which is written on six contacts in ten (STYLISED)."),
        ("C_TILDIAG", lab("PSYK_DIAG", "C_TILDIAG"), "Additional code, text: the substance, which the reporting rules ask for with DF11 (here DT401), DF15 (DT436A) and DF16 (DT408); which substance is STYLISED. Empty for all other diagnoses here; in the real file many kinds of codes stand in it."),
    ]),
    "PSYK_PERS": ("Landspatientregistret psykiatri - oplysninger om ambulante besøg",
                  "The patient register, psychiatry, visits: one row per day with a visit of the outpatient contacts in PSYK_ADM, also the days before 2008 of a contact that ended later. Join on RECNUM", f"PSYK_PERS{FILE_YEAR}", [
        ("RECNUM", lab("PSYK_PERS", "RECNUM"), "The contact in PSYK_ADM."),
        ("D_AMBDTO", lab("PSYK_PERS", "D_AMBDTO"), "Day of the visit, Monday to Friday. The real file can have several rows of one contact on a day, one per service; here never."),
    ]),
}
TEXT = {"C_PATTYPE", "C_UDM", "C_ADIAG", "C_KOM", "C_DIAG", "C_DIAGTYPE", "C_TILDIAG"}
DATES = {"D_INDDTO", "D_UDDTO", "D_AMBDTO"}
COLS = {reg: [v[0] for v in d[3]] for reg, d in SCHEMA.items()}
FILES = {reg: f"{reg}{FILE_YEAR}" for reg in SCHEMA}
NEW_YEAR = {y: number(f"{y}-01-01") for y in range(FIRST - RUN_IN - 1, LAST + 3)}
_BAD = [c for v in INSIDE.values() for c, _ in v if c not in LISTED]
assert not _BAD, f"psychiatry.py: codes that are not in the list of the hospital statistics: {_BAD}"


def limits(c):
    """The ages of a code (without its D)."""
    return next(((a, b) for p, a, b in AGES if c.startswith(p)), (0, 999))


class People:
    """What the other registers say about everybody, as far as this one and the birth registers need it: birthdays, sex, deaths, births, homes, and stays in somatic hospitals."""

    def __init__(self, G, files):
        self.at = at = {v[0]: k for k, v in enumerate(G.SCHEMA["BEF"][3])}
        self.G, self.files, self._home = G, files, {}
        self.born, self.sex, self.births = {}, {}, defaultdict(set)
        for y in range(FIRST - 1, LAST + 1):
            for r in files[f"BEF{y}12"]:
                q = r[at["PNR"]]
                if q not in self.born:
                    self.born[q], self.sex[q] = number(str(r[at["FOED_DAG"]])), int(r[at["KOEN"]])
                    if r[at["MOR_ID"]] and y >= FIRST and str(r[at["FOED_DAG"]])[:4] == str(y):
                        self.births[r[at["MOR_ID"]]].add(self.born[q])
        for r in files[f"FTBARN{G.Y1}"]:                     # births before the first year, and of everybody not met above
            if r[3]:
                self.births[r[3]].add(number(str(r[1])))
        self.births = {m: sorted(v) for m, v in self.births.items()}
        self.dead = {r[0]: number(r[1]) for r in files[f"DOD{G.Y1}"]}

    def members(self, y):
        """Everybody alive on 1 January and the births of the year, in order. Before the first year: those of its 1 January who were born."""
        pnr, day = self.at["PNR"], self.at["FOED_DAG"]
        if y < FIRST:
            return sorted(r[pnr] for r in self.files[f"BEF{FIRST - 1}12"] if int(str(r[day])[:4]) <= y)
        return sorted({r[pnr] for r in self.files[f"BEF{y - 1}12"]} | {r[pnr] for r in self.files[f"BEF{y}12"] if str(r[day])[:4] == str(y)})

    def age(self, q, day):
        a, b = text(self.born[q]), text(day)
        return int(b[:4]) - int(a[:4]) - (b[5:] < a[5:])

    def kom(self, q, day):
        """The municipality on a day, as far as two Decembers tell."""
        y = max(FIRST - 1, int(text(day)[:4]))
        for t in (max(FIRST - 1, y - 1), y):
            if t not in self._home:
                self._home[t] = {r[self.at["PNR"]]: (r[self.at["KOM"]], str(r[self.at["BOP_VFRA"]])) for r in self.files[f"BEF{t}12"]}
        before, after = self._home[max(FIRST - 1, y - 1)].get(q), self._home[y].get(q)
        return f"{int((after if after and (before is None or text(day) >= after[1]) else before)[0]):03d}"


def rows_of(G, name, *columns):
    """Some columns of a file that is already on disk."""
    with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh)
        head = next(rd)
        at = [head.index(c) for c in columns]
        for r in rd:
            yield [r[k] for k in at]


def poisson(r, m):
    if m > 40:
        return max(0, round(r.gauss(m, m ** 0.5)))
    limit, k, p = math.exp(-m), 0, r.random()
    while p > limit:
        k += 1
        p *= r.random()
    return k


def target(y, who, what):
    """The published number of a year; before the first year of the tables the next one, moved by the rows of Statistics Denmark's files."""
    t = K["by_year"][who][what]
    low = min(map(int, t))
    n = t[str(max(y, low))]
    if y < low:
        rows = K["rows"]["inpatients" if what in ("inpatients", "stays") else "visits"]
        n *= rows[str(FIRST)] / rows[str(low)]
    return n * (PHYSICAL if what == "visits" else 1)


class Draw:
    """All contacts. Every year and person, and every person, has a random stream of its own; what is dealt out is dealt in a sorted order."""

    def __init__(self, G, files, seed):
        self.G, self.P, self.seed, self.count = G, People(G, files), seed, Counter()
        self.mind, self.chapter, self.somatic, self.highest = set(), {"0": defaultdict(set), "2": defaultdict(set)}, defaultdict(list), 0
        for y in range(FIRST, LAST + 1):
            for q, a in rows_of(G, f"LMDB{y}12", "PNR", "ATC"):
                if any(a[:n] == c for c, n in MIND):
                    self.mind.add(q)
            for q, n, kind, c, a, b in rows_of(G, f"LPR_ADM{y}", "PNR", "RECNUM", "C_PATTYPE", "C_ADIAG", "D_INDDTO", "D_UDDTO"):
                self.highest = max(self.highest, int(n))
                if c.startswith("DF"):
                    self.chapter["0" if kind == "0" else "2"][y].add(q)
                if kind == "0":
                    self.somatic[q].append((number(a), number(b)))
        self.ever_f = set().union(*self.chapter["0"].values(), *self.chapter["2"].values())
        self.rates()
        self.group, self.code, self.second = {}, {}, {}
        self.visits_of, self.stays_of = {}, defaultdict(list)          # (person, year) -> number of visits; person -> stays (first day, last day, code)

    def rng(self, *what):
        return random.Random(":".join(map(str, (self.seed, *what))))

    def rates(self):
        """The chance to be an outpatient and an inpatient by sex and age, up to a constant; the groups of new patients; how much more often a group comes back."""
        pop = self.G.pop
        out, ward = {}, {}
        sexes = {("child" if k == "1-17" else int(k.split("-")[0])): v for k, v in K["sex_by_age"].items()}
        for a in range(126):
            of = {}
            if a < 19:
                people = [sum(pop(LAST, s, x) for x in range(1, 18)) for s in (1, 2)]
                for s in (1, 2):
                    of[s] = CHILD_WEIGHT(a) * sexes["child"][s - 1] / people[s - 1]
                mean = sum(sexes["child"]) / sum(people)
                out.update({(s, a): of[s] / mean for s in (1, 2)})
            else:
                low, high = next((x, z) for x, z in ((18, 39), (40, 64), (65, 74), (75, 84), (85, 125)) if x <= a <= z)
                people = [sum(pop(LAST, s, x) for x in range(low, high + 1)) for s in (1, 2)]
                mean = sum(sexes[low]) / sum(people)
                _, lo, hi, name = next(c for c in CELLS if c[1] <= a <= c[2])
                level = K["by_age"][name]["outpatients"] / sum(pop(LAST, s, x) for s in (1, 2) for x in range(lo, hi + 1))
                out.update({(s, a): level * sexes[low][s - 1] / people[s - 1] / mean for s in (1, 2)})
            lo, hi, k = (0, 0, "Y_LT1") if a < 1 else (1, 4, "Y1-4") if a < 5 else (95, 125, "Y_GE95") if a >= 95 else (a // 5 * 5, a // 5 * 5 + 4, f"Y{a // 5 * 5}-{a // 5 * 5 + 4}")
            for s in (1, 2):
                ward[s, a] = K["discharges"][str(s)].get(k, 0) / max(1, sum(pop(2016, s, x) for x in range(lo, hi + 1)))
        self.out, self.ward = out, ward
        self.first, self.back = {}, {}
        for who in ("child", "adult"):
            f, g = K["ten_years"]["first"][who], {k: v["outpatients"] for k, v in K["by_group"][who].items()}
            known = {"F2": f["F2"], "F3": f["F3"], "F4": f["anxiety"] + f["OCD"] + f["stress"], "F5": f["F50"], "F7": f["F7"], "F8": f["autism"], "F9": f["ADHD"] + f["conduct"]}
            rest = sum(known.values()) / sum(g[k] for k in known)      # groups without a published number: first contacts in the proportion of all the others
            self.first[who] = {k: min(known.get(k, g[k] * rest), g[k]) for k in GROUPS}
            self.back[who] = {k: g[k] / self.first[who][k] for k in GROUPS}

    # ----- diagnosis
    def draw_group(self, r, who, age, kind):
        w = dict(self.first[who]) if kind == "2" else {g: K["by_group"][who][g]["inpatients"] for g in GROUPS}
        if age < 50:
            w["F0"] *= 0.05
        elif age >= 65:
            for g, f in OLDER.items():
                w[g] *= f
        if age < 13:
            w["F1"] = w["F2"] = w["F6"] = 0
            w["F8"] *= 1.5
            w["F9"] *= 1.6
        if age > 40:
            w["F9"] *= 0.3
            w["F8"] *= 0.4
        return r.choices(GROUPS, weights=[w[g] * TILT[who].get(g, 1) for g in GROUPS])[0]

    def fits(self, q, c, start, end):
        """Can a contact on these days have the code?"""
        lo, hi = limits(c[1:])
        if not (lo <= self.P.age(q, start) and self.P.age(q, end) <= hi and in_use(c, end)):
            return False
        return c[:4] != "DF53" or self.P.sex[q] == 2 and any(b <= start <= b + CHILDBED for b in self.P.births.get(q, ()))

    def code_of(self, r, q, g, start, end):
        fit = [(c, w) for c, w in INSIDE[g] if self.fits(q, c, start, end)]
        return r.choices([c for c, _ in fit], weights=[w for _, w in fit])[0] if fit else None

    def main_code(self, r, q, start, end):
        """The main diagnosis of a contact: mostly the one of the last contact."""
        u, c = r.random(), self.code.get(q)
        if c is None or u > KEEP or not self.fits(q, c, start, end):
            c = self.code_of(r, q, self.group[q], start, end) or "DZ032"
            if c[:4] != "DF53":
                self.code[q] = c
        return c

    # ----- who
    def choose(self):
        """Who is an in- or outpatient in each year, with how many stays and visits."""
        P, seen, before = self.P, set(), set()
        trait = {q: math.exp(self.rng("trait", q).gauss(0, TRAIT)) for q in sorted(P.born)}
        both = K["by_age"]["all"]
        both = (both["inpatients"] + both["outpatients"] - both["patients"]) / both["inpatients"]       # inpatients who are outpatients in the same year
        for y in range(FIRST - RUN_IN, LAST + 1):
            t = max(y, FIRST)
            who = P.members(y)
            age = {q: y - int(text(P.born[q])[:4]) for q in who}
            dice = {}
            for q in who:                                   # drawn for everybody, needed or not
                r = self.rng(y, q)
                dice[q] = [r.random() for _ in range(8)]
            taken, everyone = Counter((P.sex[q], age[q] // 10) for q in who if q in self.mind), Counter((P.sex[q], age[q] // 10) for q in who)

            def w_out(q):
                k = (P.sex[q], age[q] // 10)
                return self.out[k[0], min(age[q], 125)] * trait[q] * (MEDICINE if q in self.mind else 1) * (CHAPTER_F if q in self.ever_f else 1) / (1 + (MEDICINE - 1) * taken[k] / everyone[k])

            def w_in(q):
                return self.ward[P.sex[q], min(age[q], 125)] * trait[q]

            def pick(pool, w, n, k):
                """n people of the pool, by weight; k: which of a person's numbers decides."""
                keyed = sorted(((math.log(1 - dice[q][k]) / max(w(q), 1e-12), q) for q in pool), reverse=True)
                return {q for _, q in keyed[:max(0, n)]}
            now = set()
            for side in ("child", "adult"):
                everybody = [q for q in who if (age[q] <= 18) == (side == "child")]
                scale = len(everybody) / sum(self.G.pop(t, s, a) for s in (1, 2) for a in (range(19) if side == "child" else range(19, 126)))
                all_out, all_in = (sum(f[P.sex[q], min(age[q], 125)] for q in everybody) for f in (self.out, self.ward))
                table = K["by_group"][side]
                for _, low, high, name in (c for c in CELLS if c[0] == side):
                    cell = [q for q in everybody if low <= age[q] <= high]
                    if not cell:
                        continue
                    part_out, part_in = (sum(f[P.sex[q], min(age[q], 125)] for q in cell) / total for f, total in ((self.out, all_out), (self.ward, all_in)))
                    lpr = {k: {q for q in cell if q in self.chapter[k][t]} for k in "02"}
                    n_in = max(0, round(target(t, side, "inpatients") * scale * part_in - len(lpr["0"])))
                    n_out = max(0, round(target(t, side, "outpatients") * scale * part_out - len(lpr["2"])))
                    # outpatients: new ones, those of last year, others seen before
                    known, fresh = [q for q in cell if q in seen], [q for q in cell if q not in seen]
                    share = NEW[0] + (NEW[1] - NEW[0]) * max(0, y - FIRST) / (LAST - FIRST) if y > FIRST - RUN_IN else 1
                    o = pick(fresh, w_out, round(n_out * share), 0)
                    again = lambda q: w_out(q) * self.back[side][self.group[q]]
                    o |= pick([q for q in known if q in before], again, round((n_out - len(o)) * LAST_YEAR), 1)
                    o |= pick([q for q in known if q not in o], w_out, n_out - len(o), 2)
                    o |= pick([q for q in fresh if q not in o], w_out, n_out - len(o), 3)
                    twice = len(o & lpr["2"])              # who has a contact in both registers is one person for the published number: as many places again
                    self.count["people with an outpatient contact here and one for chapter F in LPR_ADM, a year"] += twice
                    o |= pick([q for q in known if q not in o and q not in lpr["2"]], w_out, twice, 4)
                    # inpatients: most are outpatients of the year too
                    i = pick(o, lambda q: w_in(q) / w_out(q) * WARD_MORE.get(self.group.get(q), 1), round(n_in * both), 5)
                    i |= pick([q for q in cell if q not in o], w_in, n_in - len(i), 6)
                    i |= pick([q for q in o if q not in i and q not in lpr["0"]], w_in, len(i & lpr["0"]), 7)
                    for q in sorted(o | i):
                        r = self.rng("group", y, q)
                        if q not in self.group or self.group[q] in LOOSE and r.random() > KEEP:
                            self.group[q] = self.draw_group(r, side, age[q], "2" if q in o else "0")
                            self.code.pop(q, None)
                    seen |= o | i
                    now |= o | i
                    # how often
                    usual = {g: v["visits"] / v["outpatients"] for g, v in table.items()}
                    older = K["by_age"][name]
                    total = [sum(v[k] for v in table.values()) for k in ("visits", "outpatients")]
                    factor = older["visits"] / older["outpatients"] / (total[0] / total[1]) if side == "adult" else 1
                    mean = (target(t, side, "visits") * scale * part_out * factor - OF_LPR * len(lpr["2"])) / max(1, n_out)
                    ranked = sorted(o, key=lambda q: (usual[self.group[q]] * self.rng("visits", y, q).gammavariate(VISIT_SHAPE, 1), q))
                    for q, n in self.classes(y, ranked, K["visits_per_patient"], ((1, 1), (2, 2), (3, 3), (4, 5), (6, 9), (10, 0)), mean, "v").items():
                        self.visits_of[y, q] = n
                    if y >= FIRST:
                        ranked = sorted(i, key=lambda q: ((2 if self.group[q] in ("F1", "F2", "F6") else 1) * self.rng("stays", y, q).gammavariate(1, 1), q))
                        self.admit(y, self.classes(y, ranked, K["stays_per_patient"], ((1, 1), (2, 2), (3, 5), (6, 0)), target(t, side, "stays") / target(t, side, "inpatients"), "s"))
            before = now

    def classes(self, y, ranked, shares, bounds, mean, what):
        """Deals the published classes (once, twice, ...) to people in their order; the open class gets what is missing to the mean."""
        n, total, at, cut, got = len(ranked), sum(shares), 0, 0, {}
        for share, (low, high) in zip(shares, bounds):
            cut += share / total * n
            to = round(cut) if high else n
            for q in ranked[at:to]:
                got[q] = self.rng(what, y, q).randint(low, high) if high else None
            at = to
        top = [q for q in ranked if got[q] is None]
        low = bounds[-1][0]
        more = max(0.1, (mean * n - sum(v for v in got.values() if v)) / max(1, len(top)) - low)
        for q in top:
            r = self.rng(what, y, q)
            got[q] = low + poisson(r, r.gammavariate(1, more))
        return got

    # ----- days
    def admit(self, y, stays):
        """The stays that end in the year."""
        P, s = self.P, K["stays_by_length"]
        total = sum(s.values())
        none, one = s["under a day"] / 2 / total, (s["under a day"] / 2 + s["one night"]) / total         # half of the stays under a day pass a midnight
        for q, n in stays.items():
            r, taken = self.rng("days", y, q), self.stays_of[q]
            for _ in range(n):
                g, c = self.group[q], self.code.get(q, "")
                nights = K["nights"]["F10" if c[:4] == "DF10" or g == "F1" and not c else {"F0": "F00-F03", "F1": "F11-F19", "F2": "F20-F29", "F3": "F30-F39"}.get(g, "F_OTH")]
                longer = max(0.5, ((1 - none) * nights - one) / (1 - none - one) - 2)
                u = r.random()
                length = 0 if u < none else 1 if u < none + one else 2 + int(r.gammavariate(LONG_SHAPE, longer / LONG_SHAPE) + 0.5)
                for _ in range(60):
                    end = NEW_YEAR[y] + r.randrange(NEW_YEAR[y + 1] - NEW_YEAR[y])
                    start = end - length
                    if end >= P.dead.get(q, NEVER):          # the person does not live to see it: dropped, not moved
                        self.count["stays that fall after the death"] += 1
                        break
                    if start < P.born[q] or any(start <= b and a <= end for a, b, *_ in taken) or any(start <= b and a <= end for a, b in self.somatic.get(q, ())) or any(start <= b <= end for b in P.births.get(q, ())):
                        continue
                    taken.append((start, end, self.main_code(r, q, start, end)))
                    break
                else:
                    self.count["stays without a free place in the year"] += 1

    def courses(self):
        """The visits, joined to contacts: (person, days)."""
        P, open_, done = self.P, {}, []
        for (y, q), n in sorted(self.visits_of.items()):
            r = self.rng("visit days", y, q)
            begin = NEW_YEAR[y]
            closed = set()
            for a, b, *_ in self.stays_of.get(q, []) + self.somatic.get(q, []) + [(b, b) for b in P.births.get(q, ())]:
                if a < NEW_YEAR[y + 1] and b >= begin:
                    closed.update(range(max(a, begin), min(b, NEW_YEAR[y + 1] - 1) + 1))
            free = [d for d in range(max(begin, P.born[q]), NEW_YEAR[y + 1]) if (d - 1) % 7 < 5 and d not in closed]      # day 1 of the calendar is a Monday
            days = [d for d in sorted(r.sample(free, min(n, len(free)))) if d < P.dead.get(q, NEVER)]
            u = r.random()
            if not days:
                self.count["outpatients of a year without a visit before their death"] += 1
                continue
            last = open_.get(q)
            if last and last[0] == y - 1 and u < GO_ON:
                open_[q] = (y, last[1] + days)
            else:
                if last:
                    done.append((q, last[1]))
                open_[q] = (y, days)
        return done + [(q, days) for q, (_, days) in open_.items()]

    def wards(self):
        """A stay as rows: (person, first day, last day, C_UDM, code). The rows beyond one per stay are moves between wards."""
        out = []
        for y in range(FIRST, LAST + 1):
            stays = sorted((q, *s) for q, l in self.stays_of.items() for s in l if NEW_YEAR[y] <= s[1] < NEW_YEAR[y + 1])
            r, moves = self.rng("wards", y), Counter()
            room = [k for k, s in enumerate(stays) if s[2] - s[1] >= 2]
            scale = len(self.P.members(y)) / sum(self.G.pop(y, s, a) for s in (1, 2) for a in range(126))
            for _ in range(max(0, round(K["rows"]["inpatients"][str(y)] * scale) - len(stays)) if room else 0):
                k = r.choice(room)
                if moves[k] < stays[k][2] - stays[k][1]:
                    moves[k] += 1
            for k, (q, a, b, c) in enumerate(stays):
                cut = [a] + sorted(r.sample(range(a, b), moves[k])) + [b]
                for j, (x, z) in enumerate(zip(cut, cut[1:])):
                    if z < NEW_YEAR[FIRST]:                  # a ward left before the first year has no row, like every contact that ended then
                        continue
                    out.append((q, x, z, "F" if j < len(cut) - 2 else "1" if r.random() < 0.75 else "A", c))
        return out

    def write(self, big):
        rows = [(b, q, a, k, "0", left, c, ()) for k, (q, a, b, left, c) in enumerate(self.wards())]
        for q, days in sorted(self.courses()):
            if days[-1] >= NEW_YEAR[FIRST]:
                rows.append((days[-1], q, days[0], 0, "2", "1", self.main_code(self.rng("contact", q, days[0]), q, days[0], days[-1]), days))
        rows.sort(key=lambda x: x[:4])
        adm, diag, pers, n = [], [], [], self.highest
        P = self.P
        for end, q, start, _, kind, left, code, days in rows:
            n += 1
            r = self.rng("second", q)
            if q not in self.second:                     # a second lasting group and code
                self.second[q] = None
                if r.random() < SECOND:
                    age = P.age(q, start)
                    for _ in range(20):
                        g = self.draw_group(r, "child" if age < 19 else "adult", age, "2")
                        if g != self.group[q] and g not in ("other", "F99"):
                            c = self.code_of(r, q, g, start, end)
                            self.second[q] = c if c and c[:4] != "DF53" else None
                            break
            adm.append([q, n, kind, left, code, text(start), text(end), max(1, end - start) if kind == "0" else "", P.kom(q, start), P.age(q, start)])
            diag.append([n, code, "A", SUBSTANCE.get(code[:4], "")])
            c = self.second[q]
            if c and c != code and self.rng("further", q, start, end).random() < FURTHER and self.fits(q, c, start, end):
                diag.append([n, c, "B", SUBSTANCE.get(c[:4], "")])
            pers += [[n, text(d)] for d in days]
        for reg, t in (("PSYK_ADM", adm), ("PSYK_DIAG", diag), ("PSYK_PERS", pers)):
            with open(os.path.join(self.G.OUT, FILES[reg] + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow(COLS[reg])
                w.writerows(t)
            big[FILES[reg]] = len(t)


def after(G, files, big, seed):
    """The register, made once LMDB and LPR_ADM are on disk."""
    d = Draw(G, files, seed)
    d.choose()
    d.write(big)
    print("   psychiatry:", ", ".join(f"{FILES[r]} {big[FILES[r]]:,}" for r in SCHEMA) + "; " + "; ".join(f"{k} {v:,}" for k, v in sorted(d.count.items())), flush=True)
    return d


# ---------- what must hold ----------
def checks(G, files, big):
    """What must hold inside the three files, and between them, the lives and LPR_ADM; read back from disk. The run stops if one fails."""
    P = People(G, files)
    assert all(v in _LIST[reg] for reg in SCHEMA for v in COLS[reg]), "psychiatry: a name that is not in Statistics Denmark's list"
    chapter, somatic, highest = {"0": defaultdict(set), "2": defaultdict(set)}, defaultdict(list), 0
    for y in range(FIRST, LAST + 1):
        for q, n, kind, c, a, b in rows_of(G, f"LPR_ADM{y}", "PNR", "RECNUM", "C_PATTYPE", "C_ADIAG", "D_INDDTO", "D_UDDTO"):
            highest = max(highest, int(n))
            if c[:2] == "DF":
                chapter["0" if kind == "0" else "2"][y].add(q)
            if kind == "0":
                somatic[q].append((number(a), number(b)))
    table = {}
    for reg in SCHEMA:
        with open(os.path.join(G.OUT, FILES[reg] + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            assert next(rd) == COLS[reg], f"{FILES[reg]}: columns"
            table[reg] = list(rd)
        assert len(table[reg]) == big[FILES[reg]], f"{FILES[reg]}: rows"
    allowed = {c for v in INSIDE.values() for c, _ in v}
    contact, stays, patients, before = {}, defaultdict(list), {"0": defaultdict(set), "2": defaultdict(set)}, 0
    for q, n, kind, left, c, a, b, days, kom, age in table["PSYK_ADM"]:
        what, n, a, b = f"PSYK_ADM, contact {n} ({q}, {c}, {a} to {b})", int(n), number(a), number(b)
        assert n == (before or highest) + 1, f"{what}: numbers do not run on after LPR_ADM"
        before = n
        assert q in P.born and P.born[q] <= a <= b < P.dead.get(q, NEVER) and FIRST <= int(text(b)[:4]) <= LAST, f"{what}: days that do not fit the life or the file"
        assert kind in "02" and left in (("1", "A", "F") if kind == "0" else ("1",)) and days == (str(max(1, b - a)) if kind == "0" else ""), f"{what}: C_PATTYPE, C_UDM or V_SENGDAGE"
        assert int(age) == P.age(q, a) and kom == P.kom(q, a), f"{what}: age or municipality"
        assert c in allowed and in_use(c, b) and limits(c[1:])[0] <= P.age(q, b) and P.age(q, a) <= limits(c[1:])[1], f"{what}: a code that is not in use, or does not fit the age"
        assert c[:4] != "DF53" or P.sex[q] == 2 and any(d <= b and a <= d + CHILDBED for d in P.births.get(q, ())), f"{what}: childbed without a birth"
        contact[n] = (q, kind, a, b, c)
        if kind == "0":
            stays[q].append((a, b, left))
            patients["0"][int(text(b)[:4])].add(q)
            assert not any(a <= z and x <= b for x, z in somatic.get(q, ())), f"{what}: in two hospitals at once"
            assert not any(a <= d <= b for d in P.births.get(q, ())), f"{what}: a stay over a birth"
    for q, l in stays.items():
        l.sort()
        for x, z in zip(l, l[1:]):
            assert z[0] > x[1] and x[2] != "F" or z[0] == x[1] and x[2] == "F", f"{q}: two stays at once, or no ward after one that was left for another"
        assert l[-1][2] != "F", f"{q}: the last ward was left for another"
    main, codes = {}, defaultdict(set)
    for n, c, kind, extra in table["PSYK_DIAG"]:
        n = int(n)
        q, _, a, b, code = contact[n]
        assert kind in "AB" and c not in codes[n] and c in allowed and in_use(c, b) and limits(c[1:])[0] <= P.age(q, b), f"PSYK_DIAG {n}: {c} twice, not in use or not for the age"
        assert extra == SUBSTANCE.get(c[:4], ""), f"PSYK_DIAG {n}: C_TILDIAG"
        codes[n].add(c)
        if kind == "A":
            assert n not in main and c == code, f"PSYK_DIAG {n}: the main diagnosis"
            main[n] = c
    assert len(main) == len(contact), "PSYK_DIAG: a contact without a main diagnosis"
    visits = defaultdict(list)
    for n, d in table["PSYK_PERS"]:
        visits[int(n)].append(number(d))
    assert set(visits) == {n for n, v in contact.items() if v[1] == "2"}, "PSYK_PERS: contacts without visits, or visits without a contact"
    for n, v in visits.items():
        q, _, a, b, _ = contact[n]
        assert v == sorted(set(v)) and (v[0], v[-1]) == (a, b) and all((d - 1) % 7 < 5 for d in v), f"PSYK_PERS {n}: visits that do not fit the contact"
        inside = stays.get(q, []) + somatic.get(q, [])
        assert not any(x[0] <= d <= x[1] for d in v for x in inside), f"PSYK_PERS {n}: a visit during a stay"
        for d in v:
            patients["2"][int(text(d)[:4])].add(q)
    # both registers together against the published number of people
    for y in range(FIRST, LAST + 1):
        who = P.members(y)
        for kind, k in (("0", "inpatients"), ("2", "outpatients")):
            want = sum(target(y, side, k) * sum((y - int(text(P.born[q])[:4]) <= 18) == (side == "child") for q in who) / sum(G.pop(y, s, a) for s in (1, 2) for a in (range(19) if side == "child" else range(19, 126))) for side in ("child", "adult"))
            got = len(patients[kind][y] | chapter[kind][y])
            assert abs(got - want) <= 5 * want ** 0.5 + 3, f"{y}: {got} psychiatric {k}, published for these people {want:.0f}"
    print(f"   psychiatry: {len(contact):,} contacts checked", flush=True)
