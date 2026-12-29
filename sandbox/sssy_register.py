"""The health insurance register (Sygesikring, SSSY) for the population that generate.py simulates: SSSY2008 to SSSY2025.

A row is one kind of service on one bill of a general practitioner, specialist, dentist, dental hygienist, physiotherapist, chiropractor, foot therapist, psychologist
or laboratory that the public health insurance pays for. The register is read off lives that are already simulated (BEF, DOD and the diabetes medicine in LMDB) with random
draws of its own (and the days of pregnancy in MFR and MFR_NYFOEDTE, which place the checks of a pregnant woman), so the files of the other registers stay exactly as they were. **It reads no pay, work, benefits, income or education, and a visit changes none of them.**
So use of care here does not differ by income, work or education, though the real one does, and the files are the same with and without the planted effect.

Names and labels are Statistics Denmark's; so are the values (https://www.dst.dk/da/Statistik/dokumentation/Times/sygesikringsstatistik/ and the name of the variable) and the rules
(https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/laegebesoeg). How many people have which kind of contact, how many contacts they have and what these cost is published
for every year (StatBank, tables SYG...); fetch_sssy.py puts it in sssy.json with all sources. The service codes in SPECIALE are those of Statistics Denmark's list for 2007, of its documentation, and of the Danish
Health Data Authority's list of dental services. Where these name no code, or a source says that the code had ended or not begun (documentation, executive orders; sssy.json has the address), SPECIALE holds the two digits of the speciality and nothing else.
Where nobody was found to say so, a code is used in all years. **Whether it was still in force is not verified**: the only full source is the one of the next line.
The fee schedules of the Danish Regions have more codes and the fee of each, but state no terms of reuse: no code, no year and no amount is taken from them. Nor is the choice of YDTYP: a rule on Statistics Denmark's own list makes it (TYPE).

STYLISED (set by hand):
- Who: a value of the person, FIXED of it for life and the rest new each year, with the weights STRENGTH; it reads nothing about the person. The two weights were set on three published totals of 2010
  (people in contact with a general practitioner, with a specialist, with anybody). How contacts spread over people: SPREAD and LEAN; no table says.
- Who is born or dies in the year has visits in proportion to the days lived; the others of the same sex and age have the rest. So visits do not rise before a death.
- The days: evenly over the days the person lives, Monday to Friday except out of hours. The week and month of the bill are those of the visit. Days whose ISO week belongs to another year are not used.
- Kind 210 of the published tables (prevention and other) in four parts: checks of small children, checks of pregnant women, talks with the general practitioner, prevention. See parts_of_210().
- The fee is the mean one of the kind and year, so a first visit costs no more than the next, and all dental services cost the same. Prevention, checks and talks have the mean fee of a daytime consultation.
- Services that are no contact: which ones, shared out evenly over EXTRA; the dental ones by the published number of each group, all of a group with one code.
- Courses: who sees a specialist, physiotherapist, chiropractor, foot therapist or psychologist is in a course that lasts LASTS years on average (exponential) and does not stop at New Year; no table says how long.
  Visits fall between the first and the last day of the course, so most people start or stop in the middle of a year. For general practice, dentists and laboratories the people are drawn anew every year (the value above brings many of them back).
- Which clinic: one practice in the municipality for everybody, kept until the person moves to another municipality; children have their mother's. No clinic closes. All numbers are made up.
  Practices have about CLINIC people and most municipalities at least two, so that clinics differ within a municipality; real practices are ten times as large. Of the other providers a person keeps one per speciality, and changes it with the chance CHANGE a year.
- Diabetes: 9 in 10 places at the foot therapist for diabetics go to people who redeem medicine for diabetes that year (a course rests in a year without), and the diabetes course 800107 to them only.
- Psychologists: who is referred for depression or anxiety, within the ages of the law of the day (REFERRAL); of those who may have either, half have each.
- Corrections: a service is added and taken back, so sums do not change. The share of rows is published to 2019 and for 2025.
The README has the full list, with what a user must not do with the register."""
import csv, heapq, json, math, os, random
from collections import Counter, defaultdict
from datetime import date
from patients_register import NO_SECOND_BIRTH, again, binomial, poisson, spread

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "sssy.json"), encoding="utf-8"))
_LIST = {v[0]: v[1] for v in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]["SSSY"]["variables"][1:]}
FIRST, LAST = K["years"]
FROM_DATES = 2021                            # from this year the real file has the day of the service, STATPOP and SPEC80
CODES = K["codes"]

# ---------- set by hand ----------
FIXED = 0.8                                  # of the variance of a person's value, for life
STRENGTH = {"gp": 1.3, "other": 0.85}        # weight of the value when the people of a cell are chosen, against a Gumbel draw and noise of the kind
NOISE = 0.6
SPREAD = 0.8                                 # shape of the gamma mean of the number of further contacts
LEAN = 0.5                                   # people with a high value also come more often
CHECK_DAYS = [35, 152, 365, 731, 1096, 1461, 1826]          # child checks 808211 to 808217: 5 weeks, 5 and 12 months, 2, 3, 4 and 5 years
LATE = {0: 21, 1: 28, 2: 42}                 # at most so many days later (the others 60)
FIFTH_LATE = 0.18                            # the check at 5 years comes in the year the child turns 6: about the published share of the two ages together
PREGNANT = [("808110", -238, -210), ("808120", -119, -105), ("808130", -63, -49), ("808140", 49, 63)]          # days from a birth at term (day TERM): weeks 6 to 10, 24 and 32, moved by the days of pregnancy the birth registers have; and 8 weeks after
TERM = 280                                   # also the length of a pregnancy whose days are not stated
ATTEND = 0.93                                # the chance of each of them
WOMEN_TO_MEN = 2.1                           # talks of women of 20 to 44 against men of the age: the ratio at 45 to 49, where hardly any woman is pregnant
TALK_FROM, PREVENT_FROM, SETTLED = 15, 40, 2015              # youngest age of a talk, on the day; from this age what a year before SETTLED has above SETTLED is prevention
DIABETICS_FIRST = 0.9
EXTRA = ["802101", "802102", "807101", "807108", "807113", "807120", "807136", "807156"]      # services of the general practitioner that are no contact, each as often
SAMPLE, SAMPLE_FROM = "802102", 20           # taking a sample (a smear): women only, from this age, on the day
REASONS_10_11 = 90_000 / 433_301             # contacts with 630211 and 630311 of all contacts with a psychologist in 2011, both published; used for all years from 2011
SECOND_2920 = 500_000 / (4_427_000 - 2_715_000)              # of the further dental contacts of 2008: the documentation says that about 500,000 of 2008 were preventive services which are no contacts from 2009
YOUNGEST = {"807113": 6, "807156": 18}        # from this age, on the day: lung function, which needs a patient who can follow what is asked, and the electrocardiogram
NUMBERS = 3                                  # provider numbers per region and speciality, other than general practices
CHANGE = 0.1                                 # the chance, in a year with a visit, of going to another provider of the speciality than last time; not in the middle of a course
CLINIC = 300                                 # people per general practice; about 3,000 in Denmark, which would leave one practice in most municipalities here
# how many years a course lasts on average. Free physiotherapy for the chronically ill (62), riding for them (65) and the foot therapist for diabetes, scars and arthritis (54, 59, 60) are for illnesses that do not pass
LASTS = {"S62": 8, "S65": 8, "S54": 8, "S59": 8, "S60": 8, "S57": 4, "S58": 4, "S64": 4, "S24": 2, "S26": 2, "S55": 1, "S63": 0.5}
SHORT_COURSE = 0.25                          # the other specialities
FEW_DAYS = 7 / 3                             # a course has at least so many days per visit, if the person lives so long
FOOT, AGREEMENT = {"S54", "S55", "S59", "S60"}, date(2011, 6, 1).toordinal()         # foot therapists: no agreement, and no contacts, before 1 June 2011 (documentation of the statistic, "Sammenlignelighed")
BEFORE = 5 / 12                              # the part of 2011 before it: who had a row in 2010 and goes on has one with this chance
# Subsidised psychologist by reason of the referral: from this day, the ages of depression (reason 10) and of anxiety (reason 11). Executive orders 674 of 26 June 2008, 300 of 7 April 2011, 663 of 25 June 2012 and 989 of 2019, section 1
# (https://www.retsinformation.dk/api/pdf/117468 and https://www.retsinformation.dk/eli/lta/2011/300, .../2012/663, .../2019/989)
REFERRAL = [(date(2008, 7, 1).toordinal(), (18, 37), None), (date(2011, 5, 1).toordinal(), (18, 37), (18, 28)), (date(2012, 7, 1).toordinal(), (18, 199), (18, 38)), (date(2019, 10, 1).toordinal(), (18, 199), (18, 199))]
NEGATIVE_FROM_2021 = 393_474 / 97_277_239    # published for 2025; used from 2021, when another supplier took over
UNDER = 5                                    # child marks: rows of children under this age are written on the mother

GP_DAY = {"140": ("800101", "70"), "151": ("800411", "74"), "160": ("800201", "72"), "180": ("800105", "76")}
OUT_OF_HOURS = {"150": ("0101", "71"), "152": ("0471", "75"), "170": ("0501", "73")}
DOCTORS = {"S1", "S4", "S6", "S7", "S8", "S9", "S18", "S19", "S20", "S21", "S23", "S24", "S25", "S26", "S28"}
ROW_A_YEAR = {"S5", "S22", "S44", "S45", "S48"}                              # X-ray and laboratories: one row a year per person; contacts only for 05 from 2021
REGIONAL = {"150", "152", "170", "S5", "S44"}                                # not the same in all regions
CHOSEN = [*GP_DAY, *OUT_OF_HOURS, "talk", "prevention", "260"] + sorted((k for k in K["people"] if k[0] == "S" and k != "S49"), key=lambda k: int(k[1:]))
FIRST_THEN = {"S21": ("0101", "0102"), "S51": ("0110", "0111"), "S62": ("0111", "0111"), "S53": ("1010", "1010"), "S64": ("1021", "1021"), "S57": ("0311", "0311"), "S65": ("0311", "0311"), "S54": ("2111", "2111"),
              "S55": ("2140", "2140"), "S59": ("2111", "2111"), "S60": ("2111", "2111"), "S63": ("0110", "0111"), **{k: ("0110", "0130") for k in DOCTORS - {"S21"}}}          # the first contact of the year, the others
for _k in CHOSEN:
    if _k[0] == "S" and _k not in ROW_A_YEAR:
        LASTS.setdefault(_k, SHORT_COURSE)
goes_on = lambda k: LASTS[k] / (1 + LASTS[k])                                # of the people of a year, how many are still in the course at its end: a course of L years meets 1 + L years on average, and L ends of a year
# type of provider for a speciality. Statistics Denmark's list of YDTYP has several codes with one name (01 to 05 are all "Alm. laege"); here always the last one of the name. That is a rule, not a fact about the real file
TYPE = {"19": "15", "21": "20", "49": "40", "50": "40", "51": "45", "57": "45", "62": "45", "65": "45", "58": "46", "53": "50", "64": "50", "54": "60", "55": "60", "59": "60", "60": "60", "63": "94", "22": "70", "44": "70", "45": "70", "48": "70"}
DOCTOR, DUTY, OTHER = "05", "10", "35"       # general practitioner by day, doctor out of hours, other specialist: the last code of each name, too
DENTAL = {"Tandrensning": "1301", "Forebyggende undersøgelse": "2920", "Røntgen": "1300", "Parodontal undersøgelse/behandling": "1425", "Tandfyldning - Plast": "1505", "Tandfyldning - Sølv amalgam": "1501", "Tandfyldning - Glasionomer": "1507",
          "Rodbehandlinger": "1601", "Tandudtrækning": "1701", "Operation": "1801", "Biopsi": "1802"}                  # the groups that are no contacts (all but examination and control) and the code each has here
HYGIENIST = {"1301", "2920", "1425"}         # what a dental hygienist does here
SIGNS = {f"8082{n}": n - 11 for n in range(11, 18)}

_NOTE = "One mean fee per kind and year"
SCHEMA = {
    "SSSY": ("Sygesikring (6-cifret)",
             "Health insurance: one row per kind of service on a bill of a general practitioner, specialist, dentist, physiotherapist, chiropractor, foot therapist, psychologist or laboratory. The file holds the services settled in the year. "
             "A visit here changes nobody's pay, work, benefits or medicine, and who uses care does not depend on income, work or education",
             "SSSY2008 ... SSSY2025", [
        ("PNR", _LIST["PNR"], "Person identifier. Everybody here is in BEF of the December before or, born in the year, of the year. On a row with BARNMAK 1 it is the mother's here; Statistics Denmark's documentation of the statistic says that the person is set to unknown on these rows, so in the real file they may not join (not verified)."),
        ("YDERNR", _LIST["YDERNR"], "Number of the provider, text of six digits. All made up; they begin with 9, and each group of providers has its own range (97 general practices). Everybody in insurance group 1 belongs to one general practice in the municipality and keeps it until moving to another one; no practice closes. "
                             "Practices have about 300 people here, the real ones about 3,000. Of the other providers a person mostly keeps one per speciality. Length and ranges of the real numbers are not verified."),
        ("YDERSAMT", _LIST["YDERSAMT"], "Region of the provider, text: 081 Nordjylland, 082 Midtjylland, 083 Syddanmark, 084 Hovedstaden, 085 Sjælland. Here the region where the person lives; 084 for the laboratories 44, 45 and 48."),
        ("YDTYP", _LIST["YDTYP"], "Type of provider, text: 05 general practitioner, 10 doctor out of hours, 15 eye, 20 ear, nose and throat, 35 other specialist, 40 dentist and dental hygienist, 45 physiotherapist, 46 Øfeldt centre, 50 chiropractor, 60 foot therapist, 70 laboratory, 94 psychologist. "
                           "The official list has several codes with the same name (01 to 05 general practitioner, 06 to 10 out of hours, 22 to 35 other specialist); here it is always the last one, which the real file uses is not verified, so let your code take all of a name. "
                           "From 2021 the speciality no longer tells a doctor out of hours; YDTYP does (and here YDLTID 8 and 9, and SPEC80 71, 73 and 75, mark the same rows)."),
        ("SPECIALE", _LIST["SPECIALE"], "Speciality (two digits) and number of the service (four). **Where no source with terms of reuse names a code, or one says that it had ended, only the two digits are here**, so take substr(speciale,1,2) and do not expect six characters: chiropractors from 2017, foot therapists from 2011 (54, 55, 59 and 60), Øfeldt centres (58), X-ray, "
                              "laboratories, dental hygienists' contacts from 2015, and the first visit of a course with a psychologist for depression or anxiety. **A code can stand in years in which it had been replaced**: the list of the codes is of 2007, and only some ends are documented (not those of psychiatry, 24 and 26, of calls out of hours, 800501, and of 630311), so look up the codes of your years. Which code inside a kind is mostly set by hand (STYLISED): do not study it. 802147, 802148 and 804106 exist but are not here."),
        ("SPEC2", _LIST["SPEC2"], "Speciality: the first two digits of SPECIALE, text. 80 general practitioner, 81 to 83 and 89 doctors out of hours to 2020, 24 psychiatry, 26 child psychiatry, 50 dentist, 63 psychologist, and so on. The Stata files have it in small letters (spec2)."),
        ("YDLANT", _LIST["YDLANT"], "Number of the same service on the bill: 1, more if a service was given several times on a day, below 0 on a row that takes a service back."),
        ("YDLTID", _LIST["YDLTID"], "Time code, text: 1 Monday to Friday 8 to 16 (specialities 80, 19 and 21), 8 and 9 the two shifts out of hours, 0 not relevant. That 0 stands for all others is inferred from the official list."),
        ("KONTAKT", _LIST["KONTAKT"], "Contacts: YDLANT if the service counts as a contact, else 0. Statistics Denmark decides code by code every year. 0 for laboratories, for X-ray before 2021 and for foot therapists before June 2011, as in the published tables and their documentation. For dentists examinations and controls count, cleaning does not."),
        ("BRUHON", _LIST["BRUHON"], "Public fee in whole kroner, without what the patient pays. " + _NOTE + ", published expenses over contacts (STYLISED): all services of a kind cost the same, and the fee moves by one krone once in the year. The yearly basic fee of general practitioners is not in the register."),
        ("HONUGE", _LIST["HONUGE"], "Week of the bill, text YYWW (ISO week; which weeks the real one uses is not verified). Here the week of the visit; real bills come later."),
        ("AFRPER", _LIST["AFRPER"], "Month of settlement, text YYMM. Here the month of the visit; in reality later."),
        ("SIKGRUP", _LIST["SIKGRUP"], "Insurance group, text: 1 or 2. The share of group 2 by municipality and year is published; who it is, is by chance. A person keeps one random number for life, which is compared with the share of the municipality in the year: as the published shares fall, people leave group 2 for good, and few enter; a move can change the group too."),
        ("PATGRP", _LIST["PATGRP"], "Patient group, text: 01 own patients (doctors) and over 25 (dentists), 02 patients of 18 to 25 (dentists), 04 group 2. 01 for all other providers is STYLISED."),
        ("BARNMAK", _LIST["BARNMAK"], "1 for a child without a number of its own, billed on an adult's (here the mother's), else 0, text. The number of rows is published to 2019."),
        ("ALDERIMP", _LIST["ALDERIMP"], "Age on 31 December. With BARNMAK 1 imputed as documented, from the day of the month on which the adult was born."),
        ("KOENIMP", _LIST["KOENIMP"], "Sex: 1 man, 2 woman. With BARNMAK 1 imputed as documented, from the month in which the adult was born."),
        ("BEHANDLINGSDATO", "", "From 2021: day of the service. Statistics Denmark gives no label.", (FROM_DATES, None)),
        ("STATPOP", "", "From 2021: 1 if the row counts in StatBank's tables, 0 if not (here the rows with BARNMAK 1), text. Statistics Denmark gives no label.", (FROM_DATES, None)),
        ("SPEC80", "", "From 2021: kind of contact with the general practitioner or the doctor out of hours, text: 70 consultation, 71 out of hours, 72 phone, 73 phone out of hours, 74 visit, 75 visit out of hours, 76 e-mail; empty for all other rows (not verified). Statistics Denmark gives no label.", (FROM_DATES, None)),
    ]),
}
TEXT = {"YDERNR", "YDERSAMT", "YDTYP", "SPECIALE", "SPEC2", "YDLTID", "HONUGE", "AFRPER", "SIKGRUP", "PATGRP", "BARNMAK", "STATPOP", "SPEC80"}
DATES = {"BEHANDLINGSDATO"}
FILES = [f"SSSY{y}" for y in range(FIRST, LAST + 1)]
COLS = [v[0] for v in SCHEMA["SSSY"][3]]
EARLY = [v[0] for v in SCHEMA["SSSY"][3] if len(v) < 4]


# ---------- days ----------
number = lambda iso: date.fromisoformat(iso).toordinal()
NEVER = 10 ** 7
NEW_YEAR = {y: date(y, 1, 1).toordinal() for y in range(FIRST - 1, LAST + 3)}
OPEN = {y: (max(NEW_YEAR[y], date.fromisocalendar(y, 1, 1).toordinal()), min(NEW_YEAR[y + 1], date.fromisocalendar(y + 1, 1, 1).toordinal()) - 1) for y in range(FIRST, LAST + 1)}       # first and last day whose ISO week belongs to the year
WEEKDAYS = {y: [d for d in range(a, b + 1) if (d - 1) % 7 < 5] for y, (a, b) in OPEN.items()}
_DAY = {}


def of_day(d):
    """day -> (YYWW, YYMM, YYYY-MM-DD)"""
    if d not in _DAY:
        t = date.fromordinal(d)
        w = t.isocalendar()
        _DAY[d] = (f"{w[0] % 100:02d}{w[1]:02d}", f"{t.year % 100:02d}{t.month:02d}", t.isoformat())
    return _DAY[d]


year_of = lambda d: date.fromordinal(d).year


def between(days, lo, hi):
    """The part of a sorted list of days from lo to hi."""
    from bisect import bisect_left, bisect_right
    return days[bisect_left(days, lo):bisect_right(days, hi)]


def weekday_near(d):
    """The day itself, or the next one that is a weekday and lies in the ISO weeks of its own year; at the end of a year the last such day before it."""
    y = year_of(d)
    if y not in OPEN:
        return d
    a, b = WEEKDAYS[y][0], WEEKDAYS[y][-1]
    d = min(max(d, a), b)
    while (d - 1) % 7 >= 5:
        d += 1
    return d if d <= b else b


# ---------- the published numbers ----------
total = lambda t: sum(map(sum, t))
_ZERO = [[0] * 100, [0] * 100]
_at = lambda what, k, y: K[what].get(k, {}).get(str(y), _ZERO)
band = lambda a: min(18, a // 5)


def parts_of_210(y):
    """Kind 210 of a year: people per head and contacts per person of the talks and of prevention, [sex][age], and the share of prevention that is the diabetes course.
    The published table joins checks of small children, checks of pregnant women, talks and prevention. Children: child_checks(). Pregnant women: from the births in BEF. **Talks are drawn from everybody of
    the sex and age, women who give birth like all others**; how many: what the table holds at ages without births, for women of 20 to 44 the number of the men of their age times WOMEN_TO_MEN. Prevention: what the ages from
    PREVENT_FROM have above the level of SETTLED."""
    base = lambda a: max(y, SETTLED) if a >= PREVENT_FROM else y
    p = lambda t, s, a: _at("people", "210", t)[s][a] / max(1, K["population"][str(t)][s][a])
    c = lambda t, s, a: _at("contacts", "210", t)[s][a] / max(1, K["population"][str(t)][s][a])
    talk, more = [[0.0] * 100, [0.0] * 100], [[1.0] * 100, [1.0] * 100]
    prevent, often = [[0.0] * 100, [0.0] * 100], [[1.0] * 100, [1.0] * 100]
    for a in range(TALK_FROM, 100):
        for s in (0, 1):
            t, women = base(a), s == 1 and 20 <= a <= 44
            x, z = p(t, 0 if women else s, a), c(t, 0 if women else s, a)
            talk[s][a], more[s][a] = x * (WOMEN_TO_MEN if women else 1), z / x if x else 1.0
            if a >= PREVENT_FROM and y < SETTLED:
                x, z = p(y, s, a) - p(t, s, a), c(y, s, a) - c(t, s, a)
                if x > 0 and z > 0:
                    prevent[s][a], often[s][a] = x, max(1.0, z / x)
    return talk, more, prevent, often


def _course():
    """The diabetes course: contacts per person of Denmark, all ages. 2012 to 2014: all prevention; before: the mean of these years."""
    out = {}
    for y in range(2012, 2015):
        _, _, p, o = parts_of_210(y)
        pop = K["population"][str(y)]
        out[y] = sum(p[s][a] * o[s][a] * pop[s][a] for s in (0, 1) for a in range(100)) / total(pop)
    return {**{y: sum(out.values()) / 3 for y in range(FIRST, 2012)}, **out}


COURSE = _course()


def _attendance():
    """year -> age reached (0 to 6) -> the chance that a check of that age takes place: published contacts over the checks that are due."""
    due = Counter()
    for day in range(1, 366):                # born evenly over the year
        for n, d in enumerate(CHECK_DAYS):
            for extra in range(0, LATE.get(n, 60) + 1, 7):
                due[(day + d + extra - 1) // 365.25 // 1 if n < 6 else 5] += 1 / 365 / len(range(0, LATE.get(n, 60) + 1, 7))
    out = {}
    for y in range(FIRST, LAST + 1):
        c, n = _at("contacts", "210", y), K["population"][str(y)]
        share = [(c[0][a] + c[1][a]) / (n[0][a] + n[1][a]) for a in range(7)]
        out[y] = [min(1.0, share[a] / due[a]) for a in range(5)] + [min(1.0, share[5] / (1 - FIFTH_LATE)), min(1.0, share[6] / FIFTH_LATE)]
    return out


ATTENDANCE = _attendance()


def region_factor(k, y):
    """(region, sex, band) -> people per head of the region over that of all regions together; contacts per person the same way, by region."""
    pop = K["population_region"][str(y)]
    out, often = {}, {}
    if k[0] == "S":
        people = K["region"]["people"][k].get(str(y), {})
        everyone = sum(people.values()) / sum(total(pop[r]) for r in pop) or 1
        for r in pop:
            f = people.get(r, 0) / total(pop[r]) / everyone
            out.update({(r, s, b): f for s in (0, 1) for b in range(19)})
            often[r] = 1.0
        return out, often
    people = K["region"]["people_by_age"][k][str(y)]
    for s in (0, 1):
        for b in range(19):
            all_ = sum(people[r][s][b] for r in pop) / max(1, sum(pop[r][s][b] for r in pop))
            for r in pop:
                out[r, s, b] = people[r][s][b] / max(1, pop[r][s][b]) / all_ if all_ else 0.0
    p, c = (K["region"][w][k][str(y)] for w in ("people", "contacts"))
    each = sum(c.values()) / sum(p.values())
    for r in pop:
        often[r] = c.get(r, 0) / p[r] / each if p.get(r) else 1.0
    return out, often


class Year:
    """What the tables say about a year: for each kind of care the chance of a person and the contacts of those who have any, by sex and age (and region); the fees."""

    def __init__(self, y):
        self.y, Y = y, str(y)
        pop = K["population"][Y]
        self.chance, self.often, self.by_region = {}, {}, {}
        talk, more, prevent, often = parts_of_210(y)
        for k in CHOSEN:
            if k == "talk":
                self.chance[k], self.often[k] = talk, more
            elif k == "prevention":
                here = sum(prevent[s][a] * often[s][a] * pop[s][a] for s in (0, 1) for a in range(100)) / total(pop)
                rest = 1 - min(1, COURSE[y] / here) if here and y < 2012 else 0          # 2012 to 2014 all of it is the diabetes course
                self.chance[k], self.often[k] = [[x * rest for x in v] for v in prevent], often
            else:
                p, c = _at("people", k, y), _at("contacts", k, y)
                if not any(map(any, p)):
                    continue
                self.chance[k] = [[min(1.0, p[s][a] / pop[s][a]) if pop[s][a] else 0.0 for a in range(100)] for s in (0, 1)]
                self.often[k] = [[c[s][a] / p[s][a] if p[s][a] else 0.0 for a in range(100)] for s in (0, 1)]          # below 1: not everybody with a service has a contact
                if k in REGIONAL:
                    self.by_region[k] = region_factor(k, y)
        self.chance.get("S7", [[0]])[0][:] = [0.0] * 100          # no man at the gynaecologist
        # out of hours: which speciality, by region
        at = lambda s, r: K["region"]["contacts_by_speciality"][s].get(Y, {}).get(r, 0)
        self.duty = {}
        for r in K["regions"]:
            evening = sum(K["region"]["contacts"][k][Y].get(r, 0) for k in OUT_OF_HOURS)
            self.duty[r] = ([(s, at(s, r) / evening) for s in ("82", "83", "81", "89") if at(s, r)], at("85", r) / max(1, K["region"]["contacts"]["152"][Y].get(r, 0)))
        t8, t9 = (K["rows"][f"time_{n}"].get(Y) or K["rows"][f"time_{n}"][max(K["rows"][f"time_{n}"])] for n in (8, 9))
        self.first_shift = t8 / (t8 + t9)
        # fees: published expenses over contacts, or over rows where there are none
        fee = {}
        for k in [*GP_DAY, *OUT_OF_HOURS, *(k for k in self.chance if k[0] == "S")]:
            p, c = _at("people", k, y), _at("contacts", k, y)
            rows = sum(p[s][a] * max(1, self.often[k][s][a] if self.often.get(k) else 1) for s in (0, 1) for a in range(100))
            if k in FOOT and y == year_of(AGREEMENT):          # and the rows before the agreement
                rows += total(_at("people", k, y - 1)) * goes_on(k) * BEFORE
            fee[k] = K["expenses"][k][Y] * 1000 / (rows or total(c))
        fee["210"] = fee["140"]
        # services of the general practitioner that are no contact: published rows less contacts, to 2019; later the money at the mean fee of 2019
        contacts = lambda t: sum(total(_at("contacts", k, t)) for k in [*GP_DAY, *OUT_OF_HOURS, "210"])
        money = lambda t: K["expenses"]["190"][str(t)] * 1000 - total(_at("contacts", "210", t)) * K["expenses"]["140"][str(t)] * 1000 / total(_at("contacts", "140", t))
        rows = lambda t: K["rows"]["general_practice"][str(t)] - contacts(t)
        t = min(y, int(max(K["rows"]["general_practice"])))
        fee["extra"] = money(t) / rows(t)
        extra, c140, c210 = money(y) / fee["extra"], _at("contacts", "140", y), _at("contacts", "210", y)
        cell = [[max(0.0, K["expenses_190"][Y][s][a] * 1000 - c210[s][a] * fee["210"]) for a in range(100)] for s in (0, 1)]
        part = extra / (total(cell) / fee["extra"])
        self.extra = [[cell[s][a] / fee["extra"] * part / c140[s][a] if c140[s][a] else 0.0 for a in range(100)] for s in (0, 1)]          # per daytime consultation
        # dentist: people with any service, and with a service of each group
        d = K["dental"]
        t = str(max(y, 2014))
        self.dental_people = d["people"].get(Y) or d["people_before"][Y]
        self.dental = {g: (v[t][0] / d["people"][t], v[t][1] / v[t][0]) for g, v in d["groups"].items() if g in DENTAL and t in v}
        if y == 2008:
            del self.dental["Forebyggende undersøgelse"]          # still a contact in this year, see SECOND_2920
        fee["dental"] = K["expenses"]["260"][Y] * 1000 / (total(_at("contacts", "260", y)) + sum(p * n for p, n in self.dental.values()) * self.dental_people)
        self.hygienist = total(_at("people", "S49", y)) / total(_at("people", "260", y))
        self.fee = {}
        for k, x in fee.items():             # whole kroner: the fee goes up by one on a day, so that the mean of the year is right
            low = math.floor(x)
            self.fee[k] = (low, NEW_YEAR[y] + round((1 - (x - low)) * 365))
        c, p = total(_at("contacts", "S63", y)), total(_at("people", "S63", y))
        self.reasons = 0.0                   # of the people whom the law lets in, how many are referred for depression or anxiety: so that the share of all contacts is right, though the first of a course has no code
        if y >= 2011:
            at_age = [m + w for m, w in zip(*_at("contacts", "S63", y))]
            let_in = sum(n * sum(any(reasons_of(x, date(y, m, 15).toordinal())) for x in (a - 1, a) for m in (2, 5, 8, 11)) / 8 for a, n in enumerate(at_age)) / c
            self.reasons = min(1.0, REASONS_10_11 * c / (c - p * (1 - goes_on("S63"))) / let_in)
        n = K["rows"]
        self.negative = n["negative"].get(Y, n["negative"]["2019"]) / n["all"].get(Y, n["all"]["2019"]) if y < 2021 else NEGATIVE_FROM_2021
        self.marked = n["child_mark"].get(Y, n["child_mark"]["2019"]) / total(pop)

    def price(self, k, day, n=1):
        low, up = self.fee[k]
        return (low + (day >= up)) * n


def code(spec, service, y):
    """SPECIALE: the six digits if a list names the code and no source says that it had ended or not begun, else the speciality alone."""
    c = CODES.get(spec + service)
    return spec + service if c and c[2] <= y <= c[3] else spec


def reasons_of(age, day):
    """(depression, anxiety): may somebody of the age be referred for it on the day?"""
    of = next((x[1:] for x in reversed(REFERRAL) if x[0] <= day), (None, None))
    return tuple(bool(x) and x[0] <= age <= x[1] for x in of)


def age_on(born, day):
    b, t = date.fromordinal(born), date.fromordinal(day)
    return t.year - b.year - ((t.month, t.day) < (b.month, b.day))


# ---------- the lives ----------
class Lives:
    """What the other registers say about everybody, as far as this one needs it. Read by the draw and by the checks."""

    def __init__(self, G, files):
        at = {v[0]: k for k, v in enumerate(G.SCHEMA["BEF"][3])}
        q_, b_, s_, m_, k_, r_, v_ = (at[v] for v in ("PNR", "FOED_DAG", "KOEN", "MOR_ID", "KOM", "REG", "BOP_VFRA"))
        self.files, self.cols = files, (q_, k_, r_, v_)
        self.born, self.sex, self.mother, births = {}, {}, {}, defaultdict(set)
        for y in range(FIRST - 1, G.Y1 + 1):
            for r in files[f"BEF{y}12"]:
                q = r[q_]
                if q not in self.born:
                    self.born[q], self.sex[q] = number(str(r[b_])), int(r[s_])
                if r[m_] and q not in self.mother:
                    self.mother[q] = r[m_]
                    births[r[m_]].add(self.born[q])
        self.births = {m: sorted(v) for m, v in births.items()}
        # a flaw of BEF: births so soon after the mother's last one that there was no time for a pregnancy. As in the patient register they bring the mother nothing
        self.real_births = {m: [b for b in v if not any(0 < b - x < NO_SECOND_BIRTH for x in v)] for m, v in self.births.items()}
        self.birth_year = {q: year_of(d) for q, d in self.born.items()}
        self.dead = {r[0]: number(str(r[1])) for r in files[f"DOD{G.Y1}"]}
        self._home, self.days_pregnant = {}, {}                       # (mother, birthday) -> days of pregnancy, from the birth registers on disk
        for name in sorted(n for n in os.listdir(G.OUT) if n.startswith("MFR") and n.endswith(".csv")):
            m_, b_, g_ = ("PNR_MOR", "FOEDSELSDATO_BARN", "GESTATIONSALDER") if name.startswith("MFR_") else ("CPR_MODER", "FOEDSELSDATO", "GESTATIONSALDER_DAGE")
            with open(os.path.join(G.OUT, name), encoding="utf-8", newline="") as fh:
                for r in csv.DictReader(fh):
                    if r[g_]:
                        self.days_pregnant[r[m_], number(r[b_])] = int(r[g_])

    def moved(self, m, b, lo):
        """How many days later than for a birth at term a check of a pregnant woman is; none for the check after the birth."""
        return TERM - self.days_pregnant.get((m, b), TERM) if lo < 0 else 0

    def home(self, y):
        """31 December: person -> (municipality, region, day of moving in)."""
        if y not in self._home:
            for t in [t for t in self._home if t < y - 1]:
                del self._home[t]
            q_, k_, r_, v_ = self.cols
            self._home[y] = {r[q_]: (int(r[k_]), str(r[r_]), str(r[v_])) for r in self.files[f"BEF{y}12"]}
        return self._home[y]

    def places(self, y):
        """person -> [(first day, municipality, region), ...] in the year, as far as two Decembers tell: everybody of the December before and the births of the year."""
        before, after = self.home(y - 1), self.home(y)
        out = {}
        for q, (k, r, _) in before.items():
            a = after.get(q)
            if a and a[0] != k:
                d = number(a[2])
                out[q] = [(0, k, r), (d, a[0], a[1])] if d > NEW_YEAR[y] else [(0, a[0], a[1])]
            else:
                out[q] = [(0, k, r)]
        for q, (k, r, _) in after.items():
            if q not in before and self.birth_year[q] == y:
                out[q] = [(0, k, r)]
        return out


def practices(G):
    """municipality -> the numbers of its general practices: in proportion to the published practices of 2014, about CLINIC people each, and at least two where Denmark has two."""
    share = G.N0 / CLINIC / sum(K["practices"].values())
    out, n = {}, 0
    for k in sorted({int(k) for k in G.C["kom"]}):
        real = K["practices"].get(str(k), 1)
        many = max(min(2, real), round(real * share))
        out[k] = [f"97{n + i + 1:04d}" for i in range(many)]
        n += many
    return out


def diabetes_medicine(G):
    """year -> who redeems medicine for diabetes (A10), from LMDB on disk."""
    out = {}
    for y in range(FIRST, LAST + 1):
        with open(os.path.join(G.OUT, f"LMDB{y}12.csv"), encoding="utf-8") as fh:
            k = next(fh).rstrip("\n").split(",").index("ATC2")
            out[y] = {c[0] for c in (line.rstrip("\n").split(",") for line in fh if ",A10" in line) if c[k] == "A10"}
    return out


# ---------- the draw ----------
class Draw:
    """The register, year by year; each file is written as it is made. Every kind and year, and every person and year, has a random stream of its own."""

    def __init__(self, G, files, big, rnd):
        self.G, self.big, self.base = G, big, rnd.getrandbits(64)
        self.lives, self.a10, self.practices = Lives(G, files), diabetes_medicine(G), practices(G)
        self.value, self.practice, self.count = {}, {}, Counter()
        self.going, self.goes_on = defaultdict(dict), {}               # kind -> who is in a course that goes on after the end of the last year drawn, and which share of its people that should be
        self.why, self.provider = {}, {}     # the reason of a course with a psychologist; person, speciality and region -> which provider
        self.planned = self.checks_by_appointment()

    def rng(self, *what):
        return random.Random(":".join(map(str, (self.base, *what))))

    def checks_by_appointment(self):
        """year -> person -> [(day, code)]: checks of small children and of pregnant women, which follow from the day of a birth."""
        out, L = defaultdict(lambda: defaultdict(list)), self.lives
        for q in sorted(L.born):
            b = L.born[q]
            if b < NEW_YEAR[FIRST] - 2300:
                continue
            r = self.rng("child", q)
            for n, days in enumerate(CHECK_DAYS):
                late, u, fifth = r.randint(0, LATE.get(n, 60)), r.random(), r.random()
                d = b + days + late
                if n == 6:                   # at five years: in that year, or in the first half of the next
                    y = L.birth_year[q] + 5
                    if fifth < FIFTH_LATE:
                        d = NEW_YEAR.get(y + 1, date(y + 1, 1, 1).toordinal()) + r.randint(0, 180)
                    else:
                        d = min(d, date(y, 12, 31).toordinal())
                d = weekday_near(d)
                y = year_of(d)
                if FIRST <= y <= LAST and d < L.dead.get(q, NEVER) and u < ATTENDANCE[y][min(6, y - L.birth_year[q])]:
                    out[y][q].append((d, f"8082{11 + n}"))
        for m in sorted(L.births):
            if m not in L.born:
                continue
            for b in L.real_births[m]:
                r, last = self.rng("mother", m, b), max((x for x in L.births[m] if x < b), default=0)
                for c, lo, hi in PREGNANT:
                    d, u = weekday_near(b + self.lives.moved(m, b, lo) + r.randint(lo, hi)), r.random()
                    y = year_of(d)
                    if u < ATTEND and FIRST <= y <= LAST and d < L.dead.get(m, NEVER) and d > last + 42 and (d < b) == (lo < 0):
                        out[y][m].append((d, c))
        return out

    def scores(self, r, who, strength):
        """A score for everybody: the value of the person, noise of the kind, a Gumbel draw, and the log of the share of the year in which the person can have a visit,
        so that a child born in December or somebody who dies in January does not have the visits of a whole year in a few days. The highest of a cell are chosen."""
        v, t, g, u, ln = self.now, self.time, r.gauss, r.random, math.log
        return {i: strength * v[i] + NOISE * g(0, 1) - ln(-ln(u() or 0.5)) + (ln(t[i]) if t[i] < 1 else 0) for i in who}

    def run(self):
        for y in range(FIRST, LAST + 1):
            self.year(y)

    def choose(self, y, T, who, sex, age, region, cells):
        """person -> [(kind, rows, contacts, first and last day of the course or None, had it begun before the year?)] of the year."""
        out, a10 = defaultdict(list), self.a10[y]
        for k in CHOSEN:
            if k not in T.chance:
                continue
            r, gp = self.rng(y, "who", k), not (k[0] == "S" or k == "260")
            strength = STRENGTH["gp" if gp else "other"]
            chance, often = T.chance[k], T.often[k]
            parts = [((s, a), i, 1.0, 1.0) for (s, a), i in cells.items() if chance[s][a] > 0]
            if k in REGIONAL:
                f, g = T.by_region[k]
                split = []
                for (s, a), i, *_ in parts:
                    by = defaultdict(list)
                    for j in i:
                        by[region[j]].append(j)
                    split += [((s, a), by[x], f[x, s, band(a)], g[x]) for x in sorted(by)]
                parts = split
            course, late = k in LASTS, k in FOOT and y == year_of(AGREEMENT)
            if late:                         # who does not live to see the agreement has no contact
                parts = [(c, [j for j in i if self.days[j][1] >= AGREEMENT + 7], f, g) for c, i, f, g in parts]
            # who is in a course since last year stays; the others come in so many that the published share of the year and age is right
            before, self.going[k] = self.going[k], {}
            stays, places, goes, freed = [], [], self.goes_on.get(k, 0.0), 0
            if k == "S54" and before:        # only about two in three who redeem medicine for diabetes in a year do so in the next, a trait of LMDB. The course rests in a year without it and goes on in the next one with it
                here = set(who)
                freed = sum(v == "medicine" and q in here and q not in a10 for q, v in before.items()) - sum(v == "rests" and q in a10 for q, v in before.items())          # their places are taken on 1 January, or January would have fewer visits than December
                for q, v in before.items():
                    if v != "none" and q not in a10 and r.random() < math.exp(-1 / LASTS[k]):
                        self.going[k][q] = "rests"
                before = {q: v for q, v in before.items() if q in a10 or v == "none"}
                was, pop = _at("people", k, y - 1), K["population"][str(y - 1)]
                goes = sum(q in before for q in who) / sum(len(i) * was[s][max(0, a - 1)] / pop[s][max(0, a - 1)] for (s, a), i, *_ in parts)
            for (s, a), i, f, _ in parts:
                p, old, visit = min(1.0, chance[s][a] * f), 0.0, 1.0
                if course and before:
                    was = _at("people", k, y - 1)[s], K["population"][str(y - 1)][s]
                    visit = max(1, often[s][a]) * (1 + LASTS[k])
                    visit /= 1 + visit       # the last weeks of a course may have no visit any more: 1 - exp(-visits expected), over all lengths
                    old = goes * visit * min(1.0, sum(was[0][max(0, a - 1):a + (a == 99)]) / max(1, sum(was[1][max(0, a - 1):a + (a == 99)])))
                fits = min(1.0, p / old) if old else 0.0
                stay = {j for j in i if who[j] in before and r.random() < fits * visit * min(1, self.time[j] * max(1, often[s][a]))} if old else set()          # who dies early in the year may have no visit any more
                stays.append(stay)
                places.append(len(stay) + binomial(r, len(i) - len(stay), max(0.0, p - old) / (1 - old)))
            new, freed = Counter(), max(0, freed) / max(1, sum(places) - sum(map(len, stays)))
            first = self.diabetics(r, [c for c, *_ in parts], places, stays, [{j for j in i if who[j] in a10} for _, i, *_ in parts]) if k == "S54" else None
            for c, ((s, a), i, f, g) in enumerate(parts):
                m, stay = places[c], stays[c]
                if not m:
                    continue
                score, mean = self.scores(r, i, strength), often[s][a] * g
                best = lambda n, some: heapq.nlargest(n, some, key=score.__getitem__)
                rest = [j for j in i if j not in stay] if stay else i
                if first:                    # foot therapist for diabetics
                    n, some = first[c]
                    mine = sorted(stay) + best(n, [j for j in rest if j in some])
                    mine += best(m - len(mine), [j for j in rest if j not in some])
                    have = set(mine)
                    mine += best(m - len(mine), [j for j in rest if j not in have])
                elif stay:
                    mine = sorted(stay) + best(m - len(stay), rest)
                else:
                    mine = i if m == len(i) else best(m, i)
                spans = [self.course(r, y, k, j, who[j], j in stay, late or freed and j not in stay and r.random() < freed) for j in mine] if course else [(None, False)] * len(mine)
                new.update(x for _, x in spans)
                if late:                     # in a course since 2010: perhaps a row before the agreement, which is no contact
                    for j in mine:
                        if j in stay and self.days[j][0] < AGREEMENT - 7 and r.random() < BEFORE:
                            out[j].append((k, 1, 0, (self.days[j][0], AGREEMENT - 1), True))
                if mean <= 1:                # a row without a contact for some, or for all
                    for j, x in zip(mine, spans):
                        out[j].append((k, 1, int(mean > 0 and r.random() < mean), *x))
                    continue
                w = [math.exp(LEAN * self.now[j]) * (self.time[j] if x is None else (x[1] - x[0] + 1) / 365) for j, (x, _) in zip(mine, spans)]
                scale = (mean - 1) * len(w) / sum(w)
                for j, x, (span, begun) in zip(mine, w, spans):
                    n = 1 + spread(r, scale * x, SPREAD)
                    if span:                 # room for the visits
                        (lo, hi), (a_, b_), need = span, self.days[j], math.ceil(n * FEW_DAYS)
                        if late:
                            a_ = max(a_, AGREEMENT)
                        if hi - lo + 1 < need and hi < b_ and (begun or lo == a_):
                            hi = min(b_, lo + need - 1)
                        if hi - lo + 1 < need:
                            lo = max(a_, hi - need + 1)
                        if hi - lo + 1 < need:
                            hi = min(b_, lo + need - 1)
                        span = lo, hi
                    out[j].append((k, n, n, span, begun))
            if course:                       # of courses that had begun exp(-1/L) last another year, of those that begin in the year L (1 - exp(-1/L)) go on at its end
                begun, more = new[True] / max(1, sum(new.values())), math.exp(-1 / LASTS[k])
                self.goes_on[k] = math.exp((AGREEMENT - OPEN[y][1]) / 365 / LASTS[k]) if late else begun * more + (1 - begun) * LASTS[k] * (1 - more)
        return out

    def course(self, r, y, k, j, q, stays, at_once):
        """((first day, last day) of the course in the year, had it begun before?). The length is exponential with mean LASTS; whether the course goes on after the year follows from it, and is remembered."""
        a, b = self.days[j]
        if k in FOOT and y == year_of(AGREEMENT):
            a = max(a, AGREEMENT)
        begun = stays or y == FIRST and self.lives.birth_year[q] < y and r.random() < goes_on(k)
        lo = a if begun or at_once else r.randint(a, b)           # in 2011 the agreement took in everybody who was with a foot therapist already
        hi = lo + int(365 * r.expovariate(1 / LASTS[k]))
        if hi > OPEN[y][1] == b:
            self.going[k][q] = "medicine" if k == "S54" and q in self.a10[y] else "none"
        return (lo, min(hi, b)), begun

    def diabetics(self, r, cells, places, stays, some):
        """For each cell how many of its new places at the foot therapist go to people who redeem medicine for diabetes, and who they are: so many that they have DIABETICS_FIRST of all places, in any cell that has room.
        If there are too few cells with room, as with 10,000 people, places move to the nearest age of the same sex where such people are left."""
        want = round(DIABETICS_FIRST * sum(places)) - sum(len(i & stay) for i, stay in zip(some, stays))
        new, left = [m - len(stay) for m, stay in zip(places, stays)], [len(i - stay) for i, stay in zip(some, stays)]
        short = want - sum(map(min, new, left))
        for c in r.sample(range(len(cells)), len(cells)):
            while short > 0 and new[c] > left[c]:
                there = [(abs(cells[d][1] - cells[c][1]), d) for d in range(len(cells)) if cells[d][0] == cells[c][0] and left[d] > new[d]]
                if not there:
                    break
                for x, one in ((c, -1), (min(there)[1], 1)):
                    new[x] += one
                    places[x] += one
                short -= 1
        room = [c for c in range(len(cells)) for _ in range(min(new[c], left[c]))]
        n = Counter(r.sample(room, max(0, min(len(room), want))))
        return [(n[c], i) for c, i in enumerate(some)]

    def special(self, y, T, who, sex, age, picks):
        """The diabetes course 800107, and people with dental services but no dental contact."""
        r = self.rng(y, "course")
        if y in COURSE:
            some = [i for i in range(len(who)) if who[i] in self.a10[y] and age[i] >= PREVENT_FROM]
            here = sum(p * o * K["population"][str(y)][s][a] for s in (0, 1) for a, (p, o) in enumerate(zip(*(v[s] for v in parts_of_210(y)[2:])))) / total(K["population"][str(y)])
            n = min(len(some), round(min(COURSE[y], here) * len(who)))
            score = self.scores(r, some, STRENGTH["gp"])
            for i in heapq.nlargest(n, some, key=score.__getitem__):
                picks[i].append(("course", 1, 1, None, False))
        r = self.rng(y, "dental")
        adult = lambda i: age[i] >= (22 if y - age[i] >= 2004 else 18)          # who was born from 2004 on goes to the municipal dentist until 22
        rest = [i for i in range(len(who)) if adult(i) and not any(k == "260" for k, *_ in picks.get(i, ()))]
        have = sum(any(k == "260" for k, *_ in v) for v in picks.values())
        pop = K["population"][str(y)]
        want = T.dental_people / sum(sum(v[18:]) for v in pop) * sum(age[i] >= 18 for i in range(len(who)))
        score = self.scores(r, rest, STRENGTH["other"])
        for i in heapq.nlargest(max(0, round(want) - have), rest, key=score.__getitem__):
            picks[i].append(("dental", 1, 0, None, False))

    def year(self, y):
        T, L = Year(y), self.lives
        places, (first, last) = L.places(y), OPEN[y]
        self.settle(y, places)
        alive = {}
        for q in places:                     # the days on which the person can have a visit: from the day after the birth to the day before death
            a, b = max(first, L.born[q] + 1), min(last, L.dead.get(q, NEVER) - 1)
            days = WEEKDAYS[y] if a == first and b == last else between(WEEKDAYS[y], a, b) if a <= b else []
            if days:
                alive[q] = (a, b, days)
        who = sorted(alive)
        sex, age, region = [L.sex[q] - 1 for q in who], [min(99, y - L.birth_year[q]) for q in who], [places[q][0][2] for q in who]
        self.now, self.time, self.days = [], [len(alive[q][2]) / len(WEEKDAYS[y]) for q in who], [alive[q][:2] for q in who]
        for q in who:
            if q not in self.value:
                r = self.rng("person", q)
                self.value[q] = (r.gauss(0, 1), [r.gauss(0, 1) for _ in range(FIRST, LAST + 1)], r.random())
            v = self.value[q]
            self.now.append(math.sqrt(FIXED) * v[0] + math.sqrt(1 - FIXED) * v[1][y - FIRST])
        cells = defaultdict(list)
        for i in range(len(who)):
            cells[(sex[i], age[i])].append(i)
        cells = dict(sorted(cells.items()))
        picks = self.choose(y, T, who, sex, age, region, cells)
        self.special(y, T, who, sex, age, picks)
        planned = self.planned.pop(y, {})
        group = {q: "2" if self.value[q][2] < K["insurance_group_2"][str(y)].get(str(places[q][0][1]), 0) else "1" for q in who}
        make = lambda i: self.rows(y, T, who[i], sex[i], age[i], places[who[i]], alive[who[i]], picks.get(i, ()), planned.get(who[i], ()), group[who[i]])
        # small children first: some of their rows are written on the mother
        small = {who[i]: make(i) for i in range(len(who)) if age[i] < UNDER}
        r = self.rng(y, "mark")
        at = lambda q, d: next(x for x in reversed(places[q]) if x[0] <= d)[1]
        can = [(q, n) for q in sorted(small) for n, x in enumerate(small[q]) if L.mother.get(q) in alive and alive[L.mother[q]][0] <= x[0] <= alive[L.mother[q]][1] and at(q, x[0]) == at(L.mother[q], x[0])]          # the child lives where the mother does
        move = r.sample(can, min(len(can), poisson(r, T.marked * len(places))))
        given = defaultdict(list)
        for q, n in sorted(move):
            given[L.mother[q]].append(small[q][n])
        gone = set(move)
        name, later, n_rows = f"SSSY{y}", y >= FROM_DATES, 0
        p_back = T.negative / (1 - 2 * T.negative)
        with open(os.path.join(self.G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(",".join(COLS if later else EARLY) + "\n")
            for i, q in enumerate(who):
                mine = [x for n, x in enumerate(small[q]) if (q, n) not in gone] if q in small else make(i)
                mine = [(*x, "0") for x in mine] + [(*x, "1") for x in given.get(q, ())]
                if not mine:
                    continue
                mine.sort()
                r, sik, out = self.rng(y, "back", q), group[q], []
                old, man = y - L.birth_year[q], L.sex[q]
                for d, c, typ, nr, samt, tid, k, n, fee, s80, mark in mine:
                    s = c[:2]
                    week, month, iso = of_day(d)
                    pat = "04" if sik == "2" else "02" if s in ("49", "50") and 18 <= old <= 25 else "01"
                    a, g = (old, man) if mark == "0" else imputed(L.born[q])
                    if mark == "1" and nr[:2] == "97":
                        nr = self.practice_on(q, places[q], d)[0]
                    tail = f",{tid},%d,%d,{week},{month},{sik},{pat},{mark},{a},{g}" + (f",{iso},{1 - int(mark)},{s80}\n" if later else "\n")
                    row = f"{q},{nr},{samt},{typ},{c},{s},"
                    out.append(row + str(n) + tail % (k * n, fee))
                    if r.random() < p_back:          # a service that is taken back: once more, and once with a minus
                        out += [out[-1], row + str(-n) + tail % (-k * n, -fee)]
                fh.writelines(out)
                n_rows += len(out)
        self.big[name] = n_rows
        self.count["rows"] += n_rows

    def settle(self, y, places):
        """The general practice of everybody: drawn at the start, at a move to another municipality, and for the newborn; a child under 18 goes where the mother goes."""
        L, P = self.lives, self.practice
        for q in sorted(places, key=lambda q: (L.born[q], q)):
            now = P.get(q)
            for n, (d, k, _) in enumerate(places[q]):
                if now is None or now[-1][0] != k:
                    m = P.get(L.mother.get(q)) if y - L.birth_year[q] < 18 else None
                    nr = next((x[1] for x in reversed(m or ()) if x[0] == k), None) or self.rng("practice", q, y, n).choice(self.practices[k])
                    now = (now or [])[-1:] + [(k, nr, d)]
            P[q] = now

    def practice_on(self, q, places, day):
        """(practice, region) on a day of the year."""
        d, k, r = next(x for x in reversed(places) if x[0] <= day)
        return next(x[1] for x in reversed(self.practice[q]) if x[0] == k), r, k

    def rows(self, y, T, q, s, a, places, alive, picks, planned, sik):
        """The rows of a person: (day, SPECIALE, YDTYP, YDERNR, YDERSAMT, YDLTID, contact or not, number, fee, SPEC80)."""
        if not picks and not planned:
            return []
        r, (lo, hi, days), out = self.rng(y, "days", q), alive, []
        other, at = self.rng(y, "provider", q), {}

        def where(d, spec, begun=False):
            if len(places) == 1:
                reg = places[0][2]
            else:
                reg = next(x for x in reversed(places) if x[0] <= d)[2]
            reg = "84" if spec in ("44", "45", "48") else reg
            if (spec, reg) not in at:        # the provider of last time, or another one
                key = int(q) * 10_000 + int(spec) * 100 + int(reg)
                old, new, u = self.provider.get(key), other.randrange(NUMBERS), other.random()
                if old is None:
                    old = new
                elif u < CHANGE and not begun:
                    old = (old + 1 + new % (NUMBERS - 1)) % NUMBERS
                self.provider[key] = at[spec, reg] = old
            return f"9{spec}{reg[1]}0{at[spec, reg] + 1}", "0" + reg

        def own(d):
            nr, reg, k = self.practice_on(q, places, d)
            return (r.choice(self.practices[k]) if sik == "2" else nr), "0" + reg
        some = lambda n, days=days: r.sample(days, min(n, len(days)))
        born = self.lives.born[q]
        services = lambda old: [e for e in EXTRA if (e != SAMPLE or s == 1 and old >= SAMPLE_FROM) and old >= YOUNGEST.get(e, 0)]
        extra = services(a)
        add = out.append
        talks = None
        for k, n, contacts, span, begun in picks:
            if k in GP_DAY:
                c, s80 = GP_DAY[k]
                for d in some(n):
                    nr, samt = own(d)
                    add((d, c, DOCTOR, nr, samt, "1", 1, 1, T.price(k, d), s80))
                    if k == "140":
                        more, can = Counter(), extra if a not in (*YOUNGEST.values(), SAMPLE_FROM) else services(age_on(born, d))          # in the year of the birthday: only from that day on
                        for _ in range(poisson(r, T.extra[s][a])):
                            more[r.choice(can)] += 1
                        for e, m in more.items():
                            add((d, e, DOCTOR, nr, samt, "1", 0, m, T.price("extra", d, m), ""))
            elif k in OUT_OF_HOURS:
                service, s80 = OUT_OF_HOURS[k]
                for d in r.sample(range(lo, hi + 1), min(n, hi - lo + 1)):
                    reg = next(x for x in reversed(places) if x[0] <= d)[2]
                    shares, visit = T.duty[reg]
                    u, spec = r.random(), "80"
                    if k == "152" and u < visit:
                        spec = "85"
                    else:
                        u = r.random()
                        for x, p in shares:
                            if u < p:
                                spec = x
                                break
                            u -= p
                    c = code(spec, service, y)
                    add((d, c, DUTY, f"9{'10' if spec == '80' else spec}{reg[1]}01", "0" + reg, "8" if r.random() < T.first_shift else "9", 1, 1, T.price(k, d), s80))
            elif k in ("talk", "prevention", "course"):
                c = {"talk": "806101", "course": "800107", "prevention": "800106" if y <= 2010 else "800120"}[k]
                got = some(n) if k != "talk" or a != TALK_FROM else some(n, [d for d in days if age_on(born, d) >= TALK_FROM])
                for d in got:
                    nr, samt = own(d)
                    add((d, c, DOCTOR, nr, samt, "1", 1, 1, T.price("210", d), ""))
                if k == "talk" and got:
                    talks = min(got)
            elif k in ("260", "dental"):
                self.teeth(y, T, r, a, k, some(n), where, add)
            else:
                spec = f"{int(k[1:]):02d}"
                typ, tid = TYPE.get(spec, OTHER), "1" if spec in ("19", "21") else "0"
                one, two = FIRST_THEN.get(k, ("", ""))
                got = sorted(some(n, between(days, *span) or days if span else days))
                if k == "S63" and y >= 2011:
                    if not begun or y == 2011:          # in 2011 these reasons got codes of their own, in running courses too
                        low, anxious = reasons_of(age_on(self.lives.born[q], got[0]), got[0])
                        self.why[q] = ("" if not (low or anxious) or r.random() >= T.reasons else "anxiety" if anxious and (not low or r.random() < 0.5) else "depression")
                    if self.why.get(q):
                        one, two = "", "0311" if self.why[q] == "anxiety" and y <= CODES["630311"][3] else "0211"
                one, two = code(spec, one, y), code(spec, two, y)
                for m, d in enumerate(got):
                    nr, samt = where(d, spec, begun)
                    add((d, two if m or begun else one, typ, nr, samt, tid, int(m < contacts), 1, T.price(k, d), ""))
        if talks is not None:                # the test for mental illness goes with the first talk of the year
            nr, samt = own(talks)
            add((talks, "802149", DOCTOR, nr, samt, "1", 0, 1, T.price("extra", talks), ""))
        for d, c in planned:
            if lo <= d <= hi:
                nr, samt = own(d)
                add((d, c, DOCTOR, nr, samt, "1", 1, 1, T.price("210", d), ""))
        return out

    def teeth(self, y, T, r, a, k, days, where, add):
        """Dentist or dental hygienist: examinations and controls, which are contacts, and the services of the other groups."""
        main, days = "49" if r.random() < T.hygienist else "50", sorted(days)
        young = 18 <= a <= 25
        if k == "260":
            for m, d in enumerate(days):
                if y >= 2015:
                    c = "1116" if m else "1115" if young else "1114"
                    c = c if main == "50" else ""
                elif m and y <= 2013:
                    c = "2920" if y == 2008 and r.random() < SECOND_2920 else "1171" if young else "1170"
                else:
                    c = "1141" if young else "1140"
                nr, samt = where(d, main)
                add((d, code(main, c, y), TYPE[main], nr, samt, "0", 1, 1, T.price("dental", d), ""))
        got = Counter()
        while True:
            for g, (p, each) in T.dental.items():
                if r.random() < p:
                    for _ in range(1 + again(r, each - 1)):
                        got[(r.choice(days), DENTAL[g])] += 1
            if got or k == "260":
                break                        # who is here for a service without a contact has one
        for (d, c), n in got.items():
            spec = main if c in HYGIENIST else "50"
            nr, samt = where(d, spec)
            add((d, code(spec, c, y), TYPE[spec], nr, samt, "0", 0, n, T.price("dental", d, n), ""))


def imputed(born):
    """ALDERIMP and KOENIMP of a child without a number, from the day on which the adult was born: as documented (the page of BARNMAK)."""
    t = date.fromordinal(born)
    return 0 if t.day <= 15 else 1 if t.day <= 19 else 2 if t.day <= 23 else 3 if t.day <= 27 else 4, 1 if t.month % 2 else 2


def after(G, files, big, rnd):
    """The register, made once all lives and the prescriptions (on disk) are there. Each file is written at once and not kept."""
    d = Draw(G, files, big, rnd)
    d.run()
    print(f"   health insurance register: {d.count['rows']:,} rows", flush=True)


# ---------- what must hold ----------
def checks(G, files, big):
    """What must hold inside the files, between them and the lives, and against the published numbers of the draw; read back from disk. The run stops if one fails."""
    L, a10, P = Lives(G, files), diabetes_medicine(G), practices(G)
    place = {nr: k for k, v in P.items() for nr in v}
    assert sorted(n for n in big if n.startswith("SSSY")) == FILES and all(os.path.exists(os.path.join(G.OUT, n + ".csv")) for n in FILES), "SSSY: a file is missing or too many"
    assert all(v in _LIST for v in COLS), "SSSY: a name that is not in Statistics Denmark's list"
    gp_kind = {c: k for k, (c, _) in GP_DAY.items()}
    child, pregnant, practice, away, n_rows, talkers, dental_money = Counter(), Counter(), {}, set(), 0, [[0, 0, 0.0], [0, 0, 0.0]], {}
    seen, anxious, sorry, a10_places, kind_210 = defaultdict(set), {}, {}, [0, 0], []
    for y in range(FIRST, LAST + 1):
        T, places, later = Year(y), L.places(y), y >= FROM_DATES
        people, contacts, money, rows, marked, back = defaultdict(set), Counter(), Counter(), 0, 0, 0
        yy, talk, of_210, n_210, diabetics = f"{y % 100:02d}", set(), set(), 0, set()
        away |= {q for q, nr in practice.items() if q in places and any(x[1] != place[nr] for x in places[q])}          # has lived in another municipality since the last visit: may come back to another practice
        months = {}                          # week -> its months, first and last day
        for d in range(OPEN[y][0], OPEN[y][1] + 1):
            w, m, _ = of_day(d)
            v = months.setdefault(w, [set(), d, d])
            v[0].add(m)
            v[2] = d
        with open(os.path.join(G.OUT, f"SSSY{y}.csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            assert next(rd) == (COLS if later else EARLY), f"SSSY{y}: columns"
            before, groups, plus = "", set(), Counter()
            for r in rd:
                rows += 1
                q, nr, samt, typ, c, s, n, tid, k, fee, week, month, sik, pat, mark, a, g = r[:17]
                bad = lambda why: f"SSSY{y}, row {rows} ({r}): {why}"
                n, k, fee = int(n), int(k), int(fee)
                if q != before:
                    assert q > before and q in places, bad("the order of people, or somebody who does not live in the year")
                    assert len(groups) <= 1, f"SSSY{y}: {before} is in two insurance groups"
                    before, groups, plus = q, set(), Counter()
                    born, dead, sex, old, home = L.born[q], L.dead.get(q, NEVER), L.sex[q], y - L.birth_year[q], {str(x[1]) for x in places[q]}
                    regions, whom = {"0" + x[2] for x in places[q]}, {}
                groups.add(sik)
                # days
                assert week in months and week[:2] == yy and month in months[week][0], bad("week or month")
                assert months[week][2] > born and months[week][1] < dead, bad("a service before the day after birth, or on or after the day of death")
                if later:
                    iso, pop, s80 = r[17:]
                    d = number(iso)
                    assert of_day(d)[:2] == (week, month) and born < d < dead, bad("the day")
                    assert pop == ("0" if mark == "1" else "1") and (s80 == "" or s == "80"), bad("STATPOP or SPEC80")
                # codes
                known = CODES.get(c)
                assert c[:2] == s and (len(c) == 2 or known and known[2] <= y <= known[3]), bad("a code that is not in the lists, or had ended or not begun")
                duty = typ == DUTY
                assert typ == (DUTY if duty else DOCTOR if s == "80" else TYPE.get(s, OTHER)) and (not duty or s in ("80", "81", "82", "83", "85", "89")) and (duty or s not in ("81", "82", "83", "85", "89")), bad("YDTYP")
                assert tid in (("8", "9") if duty else ("1",) if s in ("80", "19", "21") else ("0",)), bad("YDLTID")
                assert not (s == "83" and y > 2020 or s in ("81", "89") and y > 2012 or s == "82" and y > 2014 or s == "44" and y > 2015), bad("a speciality that had ended")
                assert len(nr) == 6 and nr[0] == "9" and nr.isdigit() and (samt in regions or s in ("44", "45", "48") and samt == "084"), bad("provider or region")
                # numbers
                assert n != 0 and k in (0, n) and (fee > 0) == (n > 0) and fee != 0, bad("YDLANT, KONTAKT or BRUHON")
                assert k == 0 or not ("S" + s in FOOT and month < of_day(AGREEMENT)[1] or s == "05" and y < 2021 or s in ("22", "44", "45", "48")), bad("a contact where the tables have none")
                assert sik in ("1", "2") and pat == ("04" if sik == "2" else "02" if s in ("49", "50") and 18 <= old <= 25 else "01"), bad("insurance or patient group")
                assert mark in ("0", "1") and (int(a), int(g)) == ((old, sex) if mark == "0" else imputed(born)), bad("age, sex or child mark")
                if mark == "1":
                    marked += n > 0
                    assert any(NEW_YEAR[y] - 366 * UNDER < b < NEW_YEAR[y + 1] for b in L.births.get(q, ())), bad("a child mark without a small child")
                key = (nr, samt, typ, c, n, tid, k, fee, week, month, mark, *r[17:])
                if n > 0:
                    plus[key] += 1
                else:
                    back += 1
                    twin = (nr, samt, typ, c, -n, tid, -k, -fee, week, month, mark, *r[17:])
                    assert plus[twin] > 1, bad("a correction without the service that it takes back")
                    plus[twin] -= 1
                own = mark == "0"
                if nr[:2] == "97":
                    assert s == "80" and not duty and str(place.get(nr)) in home, bad("a practice of another municipality")
                    if sik == "1":
                        had = practice.get(q)
                        if had != nr:
                            assert had is None or place[had] != place[nr] or q in away, bad("another practice without a move")
                            practice[q] = nr
                            away.discard(q)
                else:
                    assert s != "80" or duty, bad("a general practitioner without a practice")
                    assert duty or not own or whom.setdefault((s, samt), nr) == nr, bad("two providers of a speciality in one year and region")
                # who can have it
                if s == "07" or c == SAMPLE:
                    assert sex == 2 or not own, bad("a man")
                if own and (c in YOUNGEST or c in (SAMPLE, "806101")):          # on the day, or on the last one of the week
                    assert age_on(born, d if later else months[week][2]) >= {**YOUNGEST, SAMPLE: SAMPLE_FROM, "806101": TALK_FROM}[c], bad("too young for the service")
                if own and c in ("630211", "630311"):          # the ages of the law at the start of the course, which is in the first year with the code or shortly before it
                    first = anxious if c == "630311" else sorry
                    if first.get(q, (0, 0))[1] < y - 1:
                        first[q] = y, y
                    first[q] = first[q][0], y
                    ages = [x[2 if c == "630311" else 1] for n_, x in enumerate(REFERRAL) if x[0] <= months[week][2] and (n_ + 1 == len(REFERRAL) or REFERRAL[n_ + 1][0] >= NEW_YEAR[first[q][0] - 1])]
                    assert age_on(born, months[week][2]) >= 18 and first[q][0] - L.birth_year[q] - 1 <= max(x[1] for x in ages if x), bad("depression or anxiety outside the ages of the law")
                if own and k and s in ("24", "62", "63", "65"):
                    seen[s, 6 * y + (int(month[2:]) - 1) // 2].add(q)
                if own and s == "54":
                    diabetics.add(q)
                if own and c in ("806101", "800106", "800107", "800120", *SIGNS, *(x[0] for x in PREGNANT)):
                    of_210.add(q)
                    n_210 += k
                if own and c[:4] == "8082":
                    assert old <= 6, bad("a child check at the wrong age")
                    assert len(c) == 6 and months[week][2] >= born + CHECK_DAYS[SIGNS[c]] - 4, bad("a child check too early")
                    child[q, c] += n
                if own and c[:4] == "8081":
                    lo, hi = next((a_, b_) for x, a_, b_ in PREGNANT if x == c)
                    assert any(b + L.moved(q, b, lo) + lo - 7 <= months[week][2] and months[week][1] <= b + L.moved(q, b, lo) + hi + 7 for b in L.real_births.get(q, ())), bad("a check of a pregnant woman without a birth, or for one that no pregnancy came before")
                    pregnant[q, c] += n
                if c == "806101" and own:
                    assert old >= TALK_FROM, bad("a talk with a child")
                    talk.add(q)
                if c == "800107":
                    assert q in a10[y], bad("the diabetes course without medicine for diabetes")
                if s in ("49", "50") and k:
                    assert c[2:] in ("", "1140", "1141", "1170", "1171", "1114", "1115", "1116") or c[2:] == "2920" and y == 2008, bad("a dental contact that is no examination or control")
                # against the tables
                kind = ("260" if s in ("49", "50") else "S" + str(int(s)) if s not in ("80", "81", "82", "83", "85", "89") else gp_kind.get(c) if not duty else {"0101": "150", "0471": "152"}.get(c[2:], "170"))
                if kind:
                    contacts[kind] += k
                    money[kind] += fee
                    if k or kind[0] == "S":
                        people[kind].add(q if own else ("child", q))
                elif not k:
                    contacts["extra"] += n
                    money["extra"] += fee
        assert len(groups) <= 1 and rows == big[f"SSSY{y}"], f"SSSY{y}: {rows} rows, {big[f'SSSY{y}']} written"
        n_rows += rows
        # people, contacts and expenses against the published numbers of the draw, by kind, with the spread of the draw
        cells = Counter()
        for q, x in places.items():
            a, b = max(OPEN[y][0], L.born[q] + 1), min(OPEN[y][1], L.dead.get(q, NEVER) - 1)
            if a <= b and between(WEEKDAYS[y], a, b):
                cells[L.sex[q] - 1, min(99, y - L.birth_year[q]), x[0][2]] += 1
        for k in T.chance:
            if k in ("talk", "prevention"):
                continue
            e = v = ec = vc = 0.0
            for (s, a, x), n in cells.items():
                f, g = (T.by_region[k][0][x, s, band(a)], T.by_region[k][1][x]) if k in REGIONAL else (1, 1)
                p, m = min(1, T.chance[k][s][a] * f), T.often[k][s][a] * g
                e, v = e + n * p, v + n * p * (1 - p)
                ec, vc = ec + n * p * m, vc + n * p * (m ** 2 * (1 - p) + (max(0, m - 1) + 2.5 * max(0, m - 1) ** 2 if m > 1 else m * (1 - m)))
            got = len(people[k])
            assert abs(got - e) <= 5 * v ** 0.5 + 3, f"SSSY{y}, kind {k}: {got} people, published for these people {e:.0f}"
            assert abs(contacts[k] - ec) <= 5 * vc ** 0.5 + 3 + 0.004 * ec, f"SSSY{y}, kind {k}: {contacts[k]} contacts, published for these people {ec:.0f} (one standard error {vc ** 0.5:.0f})"
            if k in K["expenses"] and k != "260":
                share = ec / total(_at("contacts", k, y)) if ec else e / total(_at("people", k, y))
                want = K["expenses"][k][str(y)] * 1000 * share
                assert abs(money[k] / want - 1) <= 5 * (vc ** 0.5 / ec if ec else v ** 0.5 / e) + 0.02 + 3 / max(1, e), f"SSSY{y}, kind {k}: {money[k]} kroner, published for these people {want:.0f}"
        a10_places = [a10_places[0] + len(diabetics), a10_places[1] + len(diabetics & a10[y])]
        want = [sum(n * _at(w, "210", y)[s][a] / K["population"][str(y)][s][a] for (s, a, _), n in cells.items()) for w in ("contacts", "people")]          # not forced: parts_of_210() leaves gaps on purpose
        kind_210.append(f"{y}: {100 * (n_210 / want[0] - 1):+.0f} and {100 * (len(of_210) / want[1] - 1):+.0f}")
        want = K["expenses"]["260"][str(y)] * 1000 * sum(cells.values()) / total(K["population"][str(y)])
        dental_money[y] = money["260"] / want
        assert 0.85 < dental_money[y] < 1.2, f"SSSY{y}: dental services cost {money['260']}, published for as many people {want:.0f}"
        want = T.marked * len(places)
        assert abs(marked - want) <= 5 * want ** 0.5 + 3 + 0.02 * want, f"SSSY{y}: {marked} rows with a child mark, published {want:.0f}"
        assert abs(back / rows - T.negative) <= 5 * (T.negative / rows) ** 0.5 + 0.0002, f"SSSY{y}: {back} corrections in {rows} rows"
        for q in places:                     # talks: women who gave birth in the year like all others
            if L.sex[q] == 2 and 25 <= y - L.birth_year[q] <= 39 and L.dead.get(q, NEVER) > NEW_YEAR[y + 1]:
                t = talkers[any(NEW_YEAR[y] <= b < NEW_YEAR[y + 1] for b in L.births.get(q, ()))]
                t[0] += 1
                t[1] += q in talk
                t[2] += T.chance["talk"][1][y - L.birth_year[q]]
    assert all(0 <= n <= len(L.real_births[m]) for (m, _), n in pregnant.items()), "SSSY: more checks of a kind than pregnancies"
    assert all(0 <= n <= 1 for n in child.values()), "SSSY: a child check twice"
    for n, t, e in talkers:              # by the chance of their ages
        assert abs(t - e) <= 3 * (e * (1 - e / n)) ** 0.5, f"SSSY: {t} women of 25 to 39 with talks, {e:.0f} expected from their ages; those who gave birth in the year and the others: {talkers}"
    if LAST - FIRST > 5:                     # a course does not stop at New Year: of the patients of two months as many are seen in the next two at the turn of the year as in summer
        for s in ("24", "62", "63", "65"):
            now, then = ([(len(seen[s, 6 * y + t]), len(seen[s, 6 * y + t] & seen[s, 6 * y + t + 1])) for y in range(FIRST, LAST)] for t in (5, 2))
            (n, x), (m, z) = (map(sum, zip(*v)) for v in (now, then))
            assert x / n > z / m - 0.05 - 3 * (0.25 / n + 0.25 / m) ** 0.5, f"SSSY: speciality {s}: {100 * x / n:.0f} per cent of the patients of November and December are seen in January or February, {100 * z / m:.0f} per cent of those of May and June in July or August"
        assert abs(a10_places[1] / a10_places[0] - DIABETICS_FIRST) < 0.04, f"SSSY: {a10_places[1]} of {a10_places[0]} at the foot therapist for diabetics redeem medicine for diabetes"
    (n0, t0, _), (n1, t1, _) = talkers
    p, q_ = t0 / n0, t1 / n1
    print(f"   health insurance register: {n_rows:,} rows checked; talks among women of 25 to 39: {100 * q_:.1f} per cent of those who gave birth in the year, {100 * p:.1f} of the others; "
          f"dental expenses against the published {min(dental_money.values()):.2f} to {max(dental_money.values()):.2f}", flush=True)
    print("   health insurance register: kind 210 (talks, prevention, checks) against the published numbers, contacts and people, per cent (not forced): " + "; ".join(kind_210), flush=True)
