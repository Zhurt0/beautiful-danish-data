"""The patient register (Landspatientregisteret) for the population that generate.py simulates: LPR_ADM, LPR_DIAG and LPR_BES, 2008 to 2018,
and Statistics Denmark's two files of admissions computed from it, SYIN and SYHB.

LPR_ADM has a row per contact with a public somatic hospital that ended in the year (an admission to one ward, a course of outpatient visits, a
visit to an emergency room), LPR_DIAG its diagnoses, LPR_BES the days of its outpatient visits; RECNUM joins the three. The files end in 2018, because the register changed
in 2019 (LPR3), and the new one is not here. The register is read off lives that are already simulated (BEF, DOD, AKM, LMDB, T_TUMOR and
DODSAASG) with random draws of its own, so the files of the other registers stay exactly as they were. **A stay here changes nobody's pay, work,
benefits or medicine, and nothing of the kind changes the chance of a stay:** the draw reads no pay and no work status. So an event study around a stay finds
nothing but births and deaths (check_no_effect.py), and the files are the same with and without the planted effect, which moves wages and what is worked out from them.

Names and labels are Statistics Denmark's. Codes and rules are from the reporting rules of the Danish Health Data Authority (2013: https://cdn1.gopublic.dk/sundhedsdatastyrelsen/media/15760/FI%202013%201%20TEKN.pdf,
2016: https://cdn1.gopublic.dk/sundhedsdatastyrelsen/media/15750/FI%202016%201%20TEKN.pdf) and Statistics Denmark's pages on its hospital statistics
(https://www.dst.dk/da/Statistik/dokumentation/Times/sygehusbenyttelse). How many people are inpatients, outpatients and emergency patients with a diagnosis of each of 101 groups, by year, sex and age,
how many admissions, bed days and visits they have, how many are acute and why they came to the emergency room is StatBank; fetch_patients.py puts it in
patients.json and says what each source allows. STYLISED, as in generate.py, is everything about WHO it is, WHEN it is, and which code INSIDE a group:
- Frailty: a weight for each person, mostly fixed for life (FRAILTY, FIXED). It depends on nothing else, so it is related to nothing. In Denmark people out of work are in hospital more often (StatBank INDP04); that is left out on purpose.
- First in line for a place: people who will soon die of cancer and had no contact for it, people with a tumour of the group in T_TUMOR, women before or after a birth, people who redeem medicine for diabetes,
  people who had a lasting illness before, and for outpatients the inpatients of the year. Everybody else by weight. Another contact for a heart attack or a broken thigh (ADMITTED) goes to somebody admitted with it, on the day of the admission or later.
- T_TUMOR starts in 2008, so older cancers are missing there: such a place makes somebody without a tumour an "old case", fixed for good to that group and to one code.
- The number of admissions and visits per patient and the length of a stay have the published means of the cell; the form of their spread is set by hand (LENGTH_SHAPE, VISIT_SHAPE).
- Moves between wards (MOVES) and stays without a night (SAME_DAY): Statistics Denmark counts an admission per ward, Eurostat a stay with a night. How the gap is split is not
  published; the two numbers from which it could be bounded give 50 to 100 per cent moves, and two thirds is a choice.
- Days: any day of the year for the end of a stay and for an emergency visit, Monday to Friday for other visits. Nothing on the day of death but the stay it ends.
- Births: a diagnosis of pregnancy lies as many days before a birth as BEFORE_BIRTH allows, taking every birth to be at term (births_register.py then gives false labour before and after 37 weeks, DO470 and DO471, days of pregnancy that fit); one of childbed within six weeks after it; a pregnancy that is lost never near a birth. Preterm birth and low weight (P07) are found in the first week.
  A child whose mother has no contact for the delivery can be born at home: as many as published (births.json), and its contact has DZ381, born outside a hospital, and not DZ380 (reporting rules of 2011, section 12.3). Which child is STYLISED.
- What no code of a group fits (sex, AGES) is left out; NOT_DRAWN lists codes that are never drawn, such as smallpox.
- The code inside a group: Eurostat's discharges by diagnosis where it has a line; inside a line eight tenths go to the categories in LEADING, a list made by hand without a source (an empty set gives equal shares).
- Deaths: 38 per cent (published for 2016) die in hospital, with the cause in DODSAASG as the main diagnosis if it is a code that can be one, or after a cause from outside an injury that
  goes with it (INJURY_OF). People found dead (R989) do not die in hospital.
- Further diagnoses (type B): tumours in T_TUMOR and lasting illnesses met before, by the chances in FURTHER. The reason of the contact: published for emergency visits; admissions get the proportions of the same sex and age.
Three totals of 2010 were looked at when constants were set, of StatBank tables IND05 (LENGTH_SHAPE), AMB05 (VISIT_SHAPE) and INDAMP01 (LINK_GROUP, LINK_ANY); SAME_DAY was set on
Eurostat's total of stays with a night. check_patients.py has the tests.
Not verified: which year's file a contact lies in (here the year it ends; unfinished contacts have files of their own in the real register); the form of RECNUM; that V_SENGDAGE
follows the rule of IANTDG; C_INDM of emergency-room contacts; whether INDLAEGDTO holds a time of day.

V_BEHDAGE is empty in every row: the reporting rules say it must be blank for contacts that begin after 2001.
Not here, although in the real register: hospital, ward and speciality (no published counts; real codes would invite merges); hours and minutes; the referral (D_HENDTO, C_HENM, diagnoses of type H; no
published waiting times); C_TILDIAG; C_SEX (stored values not found; use KOEN in BEF); operations and examinations; unfinished contacts (UAF_ADM) and private hospitals (PRIV_ADM),
which have files of their own; the codes every newborn has (birth weight, length, week of pregnancy: see MFR). Psychiatry (PSYK_ADM) is made by psychiatry_register.py."""
import bisect, csv, json, math, os, random
from collections import Counter, defaultdict
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "patients.json"), encoding="utf-8"))
_LIST = {reg: {v[0]: v for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("LPR_ADM", "LPR_DIAG", "LPR_BES", "SYIN", "SYHB")}
FIRST, LAST = K["years"]

# ---------- what is set by hand (STYLISED); each can be taken out by itself ----------
FRAILTY, FIXED = 0.8, 0.8  # the variance of the logarithm of a person's weight, and the part of it that is fixed for life
OLD_CASE_AGAIN = 0.7       # an old case of cancer takes a further place of its group
DIABETES_MEDICINE = 0.9    # places for diabetes that go to people who redeem A10
CHRONIC_AGAIN = 0.5        # places of a lasting group that go to people who had it in an earlier year
LINK_GROUP, LINK_ANY = 0.4, 0.4     # outpatient places that go to an inpatient of the same group and year; failing that, to any inpatient of the cell
PREGNANT_CHECK = 0.8       # outpatient places of group 100 for pregnant women's ages that go to a pregnant woman (Z34 to Z36)
NO_SECOND_BIRTH = 240      # days: a birth this soon after the mother's last one is a flaw of BEF, and gives her no contact
MOVES = 2 / 3              # of the gap between Statistics Denmark's admissions and Eurostat's stays: moves to another ward; the rest are stays without a night
SAME_DAY = 0.37            # stays of one ward and one bed day that end on the day they begin
SAME_DAY_WARD = 0.25       # the same for a ward before the last
LENGTH_SHAPE, VISIT_SHAPE = 0.3, 0.7        # bed days and visits are 1 + Poisson with a gamma mean of this shape
SOON = 0.4                 # further stays that begin within 30 days of the last one
KEEP_CODE = 0.7            # somebody with a lasting illness has the same code again
FURTHER = {"0": 0.5, "other": 0.08}         # the chance that a known illness is a further diagnosis (type B) of an admission, of another contact
MOST_FURTHER = 5
LEADING_SHARE = 0.8        # of a line of Eurostat's table, to the categories of the line that are in LEADING; an empty LEADING gives equal shares
LEADING = set("""A04 A08 A41 B34 B99 D50 D64 E03 E04 E66 E86 E87 G43 G62 H90 H91 H81 H25 H26 I10 I26 I35 I42 I48 I63 I64 I71 I80 J06 J18 J32 J34 J44 J45 J69 J90 J93 J96 J98 K21 K29 K35 K81 K85 L02 L03 M05 M06 M48 M51 M75 M80 M81
                 N17 N18 N39 N20 N80 N92 N95 O04 O14 O20 O26 O36 O42 O47 O48 S00 S01 S22 S32 S42 S62 T39 T42 T43 T81 T84""".split())
I25_SHARE = 0.98           # of Eurostat's line I23 to I25; the rest in equal parts to I23 and I24
LATE_ABORTION = 0.05       # of group 071 (abortion on request): after week 12 (O05). STYLISED: StatBank has no table of abortions by week
PRETERM_DAYS = 6           # days after the birth on which preterm birth or low weight (P07) can be a main diagnosis for the first time
FOUND_DEAD = "R989"        # the cause of the people found dead in DODSAASG (deaths_register.py): they did not die in hospital
IN_HOSPITAL = K["died"]["in_hospital"] / K["died"]["deaths"]        # published for 2016, used for all years

with open(os.path.join(HERE, "births.json"), encoding="utf-8") as _fh:
    AT_HOME = json.load(_fh)["home"]         # year -> share of births at home (fetch_births.py); the first year stands for those before

lab = lambda reg, v: _LIST[reg][v][1]
_CODE_NOTE = "D and the ICD-10 code without a dot, five characters (DI219). Real codes have five or more, so test the beginning of a code and not the whole of it. "
SCHEMA = {
    "LPR_ADM": ("Landspatientregistret - administrative oplysninger",
                "The patient register, contacts: one row per contact with a public somatic hospital that ended in the year. A stay in hospital is one row per ward: a row with C_UDM F is followed by the next ward's row, which starts the same day. "
                "A contact here changes nobody's pay, work, benefits or medicine. The files end in 2018 because the register changed in 2019. Psychiatric wards are in PSYK_ADM. Unfinished contacts and private hospitals have other files at Statistics Denmark and are not here",
                "LPR_ADM2008 ... LPR_ADM2018", [
        ("PNR", lab("LPR_ADM", "PNR"), "Person identifier. Everybody here is in BEF."),
        ("RECNUM", lab("LPR_ADM", "RECNUM"), "Number of the contact, the key to LPR_DIAG and LPR_BES. Here a running number over all years in the order of D_UDDTO; the form of the real number is not verified."),
        ("C_PATTYPE", lab("LPR_ADM", "C_PATTYPE"), "Kind of patient, text: 0 inpatient, 2 outpatient, 3 emergency room. 3 only for contacts that began before 2014; from 2014 an emergency visit is 2 with C_INDM 1, as documented."),
        ("C_INDM", lab("LPR_ADM", "C_INDM"), "Acute or planned, text: 1 acute, 2 planned. Always for inpatients; for outpatients from 2014, empty before; empty for the emergency room (not verified). Drawn for each ward by itself."),
        ("C_UDM", lab("LPR_ADM", "C_UDM"), "How the contact ended, text: 8 dead (only for a stay that ends on DODDATO), F to another ward; otherwise, for inpatients, 1 to the own doctor or A other, three to one (STYLISED). Outpatients and the emergency room always have 1 here. The real codes also tell a missed appointment (7), which nobody has here."),
        ("C_KONTAARS", lab("LPR_ADM", "C_KONTAARS"), "Reason of the contact, text: 1 illness, 2 accident, 3 violence, 4 attempted suicide, 5 late effect (only contacts begun before 2014), 8 other. 8 stands for the published 'other reasons', which join several codes (STYLISED). "
                       "Empty for outpatients before 2014, for planned contacts from 2014, and for admissions before 2014 whose main diagnosis is not in DS000 to DT799. Published numbers for emergency visits; for admissions the proportions of the same sex and age (STYLISED)."),
        ("C_ADIAG", lab("LPR_ADM", "C_ADIAG"), "Main diagnosis. " + _CODE_NOTE + "How many people have a diagnosis of each of 101 groups follows StatBank by year, sex and age. The code inside a group is mostly shared out by rule (STYLISED): do not study it. diag99_icd10.csv has the groups."),
        ("D_INDDTO", lab("LPR_ADM", "D_INDDTO"), "First day of the contact. For outpatients the day of the first visit. No outpatient contact here goes on over New Year, so this day lies in the year of the file; real courses can run for years, and a real yearly file holds many that began earlier."),
        ("D_UDDTO", lab("LPR_ADM", "D_UDDTO"), "Last day of the contact. It lies in the year of the file (inferred from the documentation, not verified). For outpatients the day of the last visit."),
        ("V_SENGDAGE", lab("LPR_ADM", "V_SENGDAGE"), "Bed days of an inpatient: last day minus first day, and 1 if they are the same. That is the documented rule of IANTDG in SYIN; that this variable follows it is not verified. Empty for others."),
        ("C_KOM", lab("LPR_ADM", "C_KOM"), "Municipality of residence when the contact began, text of three digits: KOM in BEF of the December after, or of the December before if the person had not yet moved (BOP_VFRA). A second move in the year is missed."),
        ("V_ALDER", lab("LPR_ADM", "V_ALDER"), "Age in completed years when the contact began."),
        ("V_BEHDAGE", lab("LPR_ADM", "V_BEHDAGE"), "Days of treatment: empty in every row. There is one value here, so it cannot be analysed: the reporting rules say that it must be blank for contacts that begin after 2001. The real files have numbers for older contacts only; for later years count V_SENGDAGE or the days in LPR_BES."),
    ]),
    "LPR_DIAG": ("Landspatientregistret - diagnoser",
                 "The patient register, diagnoses: one row per diagnosis of a contact in LPR_ADM of the same year, the main one included. Join on RECNUM. The codes every newborn has in the real register (birth weight, length, weeks) are not here, nor are the diagnoses of the referral (type H)",
                 "LPR_DIAG2008 ... LPR_DIAG2018", [
        ("RECNUM", lab("LPR_DIAG", "RECNUM"), "The contact in LPR_ADM."),
        ("C_DIAG", lab("LPR_DIAG", "C_DIAG"), "Diagnosis. " + _CODE_NOTE),
        ("C_DIAGTYPE", lab("LPR_DIAG", "C_DIAGTYPE"), "Kind of diagnosis, text: A main (one per contact, equal to C_ADIAG), B further. Further diagnoses are DZ370 (a live-born child) on every delivery, as documented; and by rule (STYLISED) tumours of the person in T_TUMOR and lasting illnesses the person had as a main diagnosis before. Do not study them."),
    ]),
    "LPR_BES": ("Landspatientregistret - ambulante besøgsdatoer",
                "The patient register, visits: one row per day with a visit of the outpatient contacts in LPR_ADM of the same year. Join on RECNUM. None for inpatients and the emergency room, and none for acute outpatients from 2014, for whom the date of the visit is voluntary",
                "LPR_BES2008 ... LPR_BES2018", [
        ("RECNUM", lab("LPR_BES", "RECNUM"), "The contact in LPR_ADM."),
        ("D_AMBDTO", lab("LPR_BES", "D_AMBDTO"), "Day of the visit. The real file can have two visits of one contact on a day; here never. A person with several contacts can have several visits on one day, here too."),
    ]),
    "SYIN": ("Sygehusbenyttelse person indlæggelse",
             "Admissions: one row per admission to a ward, computed from the inpatients (C_PATTYPE 0) in LPR_ADM of the same year. A move to another ward is a new admission, as in Statistics Denmark's own counts", "SYIN2008 ... SYIN2018", [
        ("PNR", lab("SYIN", "PNR"), "Person identifier."),
        ("ADIAG", lab("SYIN", "ADIAG"), "Main diagnosis: C_ADIAG in LPR_ADM."),
        ("DIAG99", lab("SYIN", "DIAG99"), "Group of the main diagnosis, text of three digits: 001 to 099, 100 no sign of illness, 101 live-born. The groups are in diag99_icd10.csv."),
        ("INDLAEGDTO", lab("SYIN", "INDLAEGDTO"), "Day of admission. The documentation says that the real one also holds the hour and minute."),
        ("UDDTO", lab("SYIN", "UDDTO"), "Day of discharge."),
        ("IANTDG", lab("SYIN", "IANTDG"), "Days of the admission: last day minus first day, and 1 if they are the same, as documented."),
        ("INDM", lab("SYIN", "INDM"), "Acute (1) or planned (2), text."),
        ("ALDIND", lab("SYIN", "ALDIND"), "Age in completed years on the day of admission."),
    ]),
    "SYHB": ("Sygehusbenyttelse person",
             "Inpatients: one row per person with an admission that ended in the year, computed from SYIN. So somebody admitted before New Year and discharged after it is in the later year only", "SYHB2008 ... SYHB2018", [
        ("PNR", lab("SYHB", "PNR"), "Person identifier."),
        ("KOEN", lab("SYHB", "KOEN"), "Sex: 1 man, 2 woman."),
        ("ALDULT", lab("SYHB", "ALDULT"), "Age on 31 December of the year, also for somebody who died in it."),
        ("IANTS", lab("SYHB", "IANTS"), "Admissions for illness and injury: groups 001 to 068, 076 to 099 and 101. In the years here admissions only: the label also names outpatient contacts."),
        ("IANTF", lab("SYHB", "IANTF"), "Admissions for pregnancy and childbirth: groups 069 to 075."),
        ("IANTY", lab("SYHB", "IANTY"), "Admissions without a sign of illness: group 100."),
        ("PDGS", lab("SYHB", "PDGS"), "Days (sum of IANTDG) of the admissions in IANTS."),
        ("PDGF", lab("SYHB", "PDGF"), "Days of the admissions in IANTF."),
        ("PDGY", lab("SYHB", "PDGY"), "Days of the admissions in IANTY."),
        ("PDOMD", lab("SYHB", "PDOMD"), "Dominant diagnosis, text: the group (DIAG99) with most days in the year; of equal ones the highest number, as documented."),
        ("DAGE_PDOMD", lab("SYHB", "DAGE_PDOMD"), "Days of the admissions with that group."),
    ]),
}
TEXT = {"C_PATTYPE", "C_INDM", "C_UDM", "C_KONTAARS", "C_ADIAG", "C_KOM", "C_DIAG", "C_DIAGTYPE", "ADIAG", "DIAG99", "INDM", "PDOMD"}
DATES = {"D_INDDTO", "D_UDDTO", "D_AMBDTO", "INDLAEGDTO", "UDDTO"}
FILES = [f"{reg}{y}" for reg in SCHEMA for y in range(FIRST, LAST + 1)]
COLS = {reg: [v[0] for v in d[3]] for reg, d in SCHEMA.items()}


# ---------- days and draws ----------
number = lambda iso: date.fromisoformat(iso).toordinal()          # days are whole numbers in here, and text in the files
_ISO = {}


def text(n):
    if n not in _ISO:
        _ISO[n] = date.fromordinal(n).isoformat()
    return _ISO[n]


year_of = lambda n: int(text(n)[:4])
NEW_YEAR = {y: number(f"{y}-01-01") for y in range(FIRST - 2, LAST + 3)}
FROM_2014 = NEW_YEAR[2014]
NEVER = 10 ** 7                              # a day after all others: somebody who does not die
band = lambda a: 0 if a == 0 else 1 if a < 5 else min(18, a // 5 + 1)            # the place of an age in K["ages"]
assert [band(a) for a in (0, 1, 4, 5, 84, 85, 110)] == [0, 1, 1, 2, 17, 18, 18] and len(K["ages"]) == 19


def poisson(r, m):
    if m <= 0:
        return 0
    if m > 30:
        return max(0, round(r.gauss(m, m ** 0.5)))
    limit, k, p = math.exp(-m), 0, r.random()
    while p > limit:
        k += 1
        p *= r.random()
    return k


def again(r, m):
    """0, 1, 2 ... with mean m, geometric."""
    return 0 if m <= 0 else int(math.log(1 - r.random()) / math.log(m / (1 + m)))


def spread(r, m, shape):
    """0, 1, 2 ... with mean m: Poisson with a gamma mean."""
    return 0 if m <= 0 else poisson(r, r.gammavariate(shape, m / shape))


def binomial(r, n, p):
    return max(0, min(n, round(r.gauss(n * p, (n * p * (1 - p)) ** 0.5)))) if n >= 200 and n * p > 30 else sum(r.random() < p for _ in range(n))


# ---------- codes ----------
def within(code, pairs):
    """Is the code (without its D) in one of the ranges?"""
    return any(a <= code[:len(a)] and code[:len(b)] <= b for a, b in pairs)


_GROUP = {}


def group(code):
    """The group (DIAG99) of a code without its D: of the ranges of Statistics Denmark's key that hold it, the one whose first code is longest (N950 before N95); of two as long, the one that begins later, which is the narrower one (Z21 before Z20 to Z29)."""
    if code not in _GROUP:
        _GROUP[code] = max(((len(a), a, g) for a, b, g in K["ranges"] if a <= code[:len(a)] and code[:len(b)] <= b), default=(0, "", None))[2]
    return _GROUP[code]


WOMEN = [("A34", "A34"), ("C51", "C58"), ("D06", "D06"), ("D070", "D073"), ("D25", "D28"), ("D39", "D39"), ("E28", "E28"), ("F53", "F53"), ("L292", "L292"), ("M800", "M801"), ("M810", "M811"), ("N70", "N98"),
         ("N992", "N993"), ("B373", "B373"), ("C796", "C796"), ("E894", "E894"), ("F525", "F525"), ("I863", "I863"), ("M830", "M830"), ("P546", "P546"), ("Q562", "Q562"), ("Z127", "Z127"), ("Z306", "Z307"), ("Z437", "Z437"), ("Z917", "Z917"), ("O00", "O99"), ("Q50", "Q52"), ("Q96", "Q97"), ("R87", "R87"), ("S314", "S314"), ("S374", "S376"), ("T192", "T193"), ("T213", "T213"), ("T833", "T833"), ("Z014", "Z014"), ("Z124", "Z124"),
         ("Z31", "Z37"), ("Z39", "Z39"), ("Z875", "Z875"), ("Z975", "Z975"), ("Z640", "Z641"), ("Z301", "Z301"), ("Z303", "Z303"), ("Z305", "Z305")]
MEN = [("B260", "B260"), ("P835", "P835"), ("Q561", "Q561"), ("C60", "C63"), ("D074", "D076"), ("D176", "D176"), ("D29", "D29"), ("D40", "D40"), ("E29", "E29"), ("E895", "E895"), ("F524", "F524"), ("I861", "I861"), ("L291", "L291"), ("N40", "N51"),
       ("Q53", "Q55"), ("Q98", "Q98"), ("R86", "R86"), ("S312", "S313"), ("Z125", "Z125")]
OF_PREGNANCY = [("Z32", "Z37"), ("Z39", "Z39"), ("Z640", "Z641")]            # only through the rules for pregnancy, never by chance
# never drawn, although the codes are open: diseases that are gone from the world or are not caught in Denmark, kwashiorkor and marasmus, the dust lung of coal miners; pregnancies with several children (BEF has none here) or a dead
# child; the smallest newborns (P070, P072) and a caesarean that takes the womb (O822), which are rare and have no published count here. A cause of death or a tumour can still be one of them. STYLISED
NOT_DRAWN = [("A00", "A00"), ("A20", "A20"), ("A22", "A22"), ("A24", "A24"), ("A30", "A30"), ("A33", "A34"), ("A36", "A36"), ("A65", "A67"), ("A75", "A75"), ("A80", "A80"), ("A82", "A82"), ("A95", "A96"), ("A98", "A99"), ("B03", "B04"),
             ("B38", "B42"), ("B56", "B57"), ("B72", "B73"), ("B92", "B92"), ("E40", "E42"), ("E52", "E52"), ("J60", "J60"), ("J65", "J65"), ("O30", "O31"), ("O364", "O364"), ("O632", "O632"), ("O661", "O661"), ("O822", "O822"), ("P070", "P070"), ("P072", "P072")]
SAYS_DEAD = [("I461", "I461"), ("O95", "O97"), ("P95", "P95"), ("R95", "R96"), ("R98", "R99")]
NOT_ALONE = [("B95", "B98"), ("S18", "S18"), ("X", "Y")]                     # B95 to B98 go with another code (WHO); a decapitated person (S18) cannot live on; X and Y are causes from outside
# ages at which a code can be a main diagnosis: (beginning of the code, from, to), STYLISED
AGES = [("R54", 60, 999), ("F00", 50, 999), ("F01", 50, 999), ("F02", 50, 999), ("F03", 50, 999), ("G30", 50, 999), ("P", 0, 17), ("M80", 40, 999), ("M81", 40, 999), ("N40", 40, 999), ("N950", 40, 999), ("N951", 40, 999),
        ("N952", 40, 999), ("H25", 45, 999), ("R62", 0, 17), ("Z003", 10, 18), ("Z001", 0, 5), ("Z002", 3, 14), ("Z761", 0, 2), ("Z762", 0, 14), ("L22", 0, 3), ("F9", 0, 25), ("F1", 12, 999), ("F64", 15, 999), ("F52", 15, 999),
        ("J41", 35, 999), ("J42", 35, 999), ("J43", 35, 999), ("J44", 35, 999), ("J21", 0, 4), ("J05", 0, 12), ("I2", 30, 999), ("I70", 30, 999), ("K70", 18, 999), ("M15", 30, 999), ("M16", 30, 999), ("M17", 30, 999), ("M18", 30, 999), ("M19", 30, 999),
        ("G20", 40, 999), ("G35", 12, 999), ("F20", 12, 999), ("M91", 0, 25), ("M92", 0, 25), ("N91", 10, 55), ("N92", 10, 60), ("N93", 10, 60), ("N94", 10, 60), ("N97", 16, 55), ("N46", 16, 75), ("N80", 12, 60), ("Z30", 12, 60), ("Z31", 16, 60),
        ("N953", 20, 999), ("N958", 40, 999), ("N959", 40, 999), ("N922", 10, 20), ("N924", 35, 60), ("C61", 40, 999), ("E300", 10, 20), ("E301", 0, 10), ("E308", 0, 20), ("E309", 0, 20), ("E344", 0, 25), ("E45", 0, 17), ("A500", 0, 2), ("A501", 0, 2), ("A502", 0, 2),
        ("F80", 0, 17), ("F81", 0, 25), ("F82", 0, 17), ("F83", 0, 17), ("G311", 60, 999), ("H260", 0, 40), ("H911", 50, 999), ("K006", 0, 25), ("K007", 0, 3), ("L122", 0, 17), ("L211", 0, 2), ("L574", 60, 999), ("L704", 0, 3), ("M08", 0, 25), ("M09", 0, 25),
        ("M302", 0, 25), ("M330", 0, 25), ("M410", 0, 17), ("M411", 10, 25), ("M420", 0, 25), ("M831", 60, 999), ("M930", 5, 20), ("R681", 0, 2), ("Z037", 0, 1), ("Z134", 0, 17), ("Z137", 0, 1), ("Z553", 5, 25), ("Z62", 0, 17)]
# a diagnosis that says there will be no further birth: after the menopause, without womb or ovaries, sterilised
NO_MORE_BIRTHS = [("E894", "E894"), ("M800", "M801"), ("M810", "M811"), ("N95", "N95"), ("N993", "N993"), ("Z302", "Z302"), ("Z907", "Z907")]
# on how many days before a birth a diagnosis of pregnancy can be made, (least, most); the longest beginning of the code counts. BEF has no weeks of pregnancy, so every birth is taken to be at term
# (day 280): week 12 ends 196 days before it, week 20 140, week 22 126, week 37 21. A code of chapter O that is in none of the lists needs a birth on a day of the contact. STYLISED, from the titles of the codes
BEFORE_BIRTH = {"O10": (1, 250), "O11": (1, 140), "O12": (1, 250), "O13": (1, 140), "O14": (1, 140), "O150": (1, 140), "O159": (1, 140), "O16": (1, 250), "O20": (126, 250), "O21": (60, 250), "O212": (1, 126), "O22": (1, 250), "O23": (1, 250), "O24": (1, 250), "O244": (1, 196),
                "O25": (1, 250), "O26": (1, 250), "O28": (1, 250), "O29": (1, 250), "O32": (1, 60), "O33": (1, 60), "O34": (1, 250), "O35": (1, 200), "O36": (1, 196), "O40": (1, 160), "O41": (1, 160), "O42": (1, 126), "O420": (21, 126), "O421": (1, 21), "O422": (21, 126), "O423": (1, 21),
                "O424": (21, 126), "O425": (1, 21), "O43": (1, 196), "O44": (1, 196), "O45": (1, 126), "O46": (1, 126), "O47": (1, 126), "O470": (21, 126), "O471": (1, 21), "O472": (21, 126), "O48": (1, 14), "O61": (1, 14), "O98": (1, 250), "O99": (1, 250)}
AFTER_BIRTH = [("O152", "O152"), ("O85", "O92")]        # from the day of the birth
CHILDBED, CHILDBED_ENDS = 42, 60             # a contact for them begins less than so many days after the birth, and ends at most so many days after it
LOST = [("O00", "O08")]                      # a pregnancy that ends without a child: never from 300 days before a birth to 60 days after one (O20, bleeding early in pregnancy, can also end so)
DELIVERY = [("O80", "O84")]
OLDEST = 76                                  # no limit changes above this age
assert all(a < OLDEST and (b < OLDEST or b == 999) for _, a, b in AGES)
LISTED = {c[0]: (number(c[1]), number(c[2]) if c[2] else NEVER) for v in [*K["codes"].values(), [K["live_birth"]]] for c in v}      # every code of the hospital statistics -> first and last day in use
CODES = {g: [c[0] for c in v if not c[3] and not within(c[0][1:], NOT_ALONE + SAYS_DEAD)] for g, v in K["codes"].items()}       # what can be drawn as a main diagnosis; c[3]: the title says "classified elsewhere"
MAIN = {c for v in CODES.values() for c in v}
BY_CHANCE = {g: [c for c in v if not within(c[1:], OF_PREGNANCY + NOT_DRAWN)] for g, v in CODES.items()}
CATEGORY = defaultdict(list)
for _c in sorted(LISTED):
    CATEGORY[_c[1:4]].append(_c)
in_use = lambda c, day: c in LISTED and LISTED[c][0] <= day <= LISTED[c][1]
_LIMITS, _SEX = {}, {}


def fits_age(c, age, was=None):
    """Is somebody of this age neither too young nor too old for the code? was: the age on 1 January, for the upper limit."""
    if c not in _LIMITS:
        _LIMITS[c] = [(a, b) for p, a, b in AGES if c[1:].startswith(p)]
    return all(a <= age and (age if was is None else was) <= b for a, b in _LIMITS[c])


def fits_sex(c, s):
    if c not in _SEX:
        _SEX[c] = (not within(c[1:], WOMEN), not within(c[1:], MEN))
    return _SEX[c][s - 1]


def _weights():
    """category (I21) -> its weight as a main diagnosis: Eurostat's discharges of the line it lies in, shared out inside the line."""
    of = defaultdict(set)
    for c in MAIN:
        if within(c[1:], NOT_DRAWN):
            continue
        of[K["line_of"][c[1:4]]].add(c[1:4])
    out = {}
    for line, cats in of.items():
        if line is None:                     # no line: never drawn
            continue
        n, lead = K["eurostat_lines"][line], cats & LEADING
        rest = cats - lead
        for c in cats:
            if line == "I23-I25":
                out[c] = n * (I25_SHARE if c == "I25" else (1 - I25_SHARE) / 2)
            else:
                out[c] = n / len(cats) if not lead or not rest else LEADING_SHARE * n / len(lead) if c in lead else (1 - LEADING_SHARE) * n / len(rest)
    out["O05"] = out["O04"] * LATE_ABORTION / (1 - LATE_ABORTION)        # they are the whole of group 071
    return out


WEIGHT = _weights()
_TABLE = {}


def table(g, s, age, y):
    """The codes of a group that fit sex and age and are in use all year, with cumulated weights."""
    age = min(age, OLDEST)
    k = (g, s, age, y)
    if k not in _TABLE:
        fit = [c for c in BY_CHANCE[g] if WEIGHT.get(c[1:4]) and LISTED[c][0] <= NEW_YEAR[y] and LISTED[c][1] >= NEW_YEAR[y + 1] - 1 and fits_sex(c, s) and fits_age(c, age)]
        n, t, cum = Counter(c[1:4] for c in fit), 0, []
        for c in fit:
            t += WEIGHT[c[1:4]] / n[c[1:4]]
            cum.append(t)
        _TABLE[k] = (fit, cum)
    return _TABLE[k]


def draw_code(r, g, s, age, y, only=None, fits=None):
    """A code of the group, or None; only: categories to choose from, if the group has one of them; fits: what else the code must fit."""
    ok, cum = table(g, s, age, y)
    if only:
        some = [c for c in ok if c[1:4] in only and (not fits or fits(c))]
        if some:
            return r.choice(some)
    for _ in range(10 if ok else 0):
        c = ok[min(len(ok) - 1, bisect.bisect(cum, r.random() * cum[-1]))]
        if not fits or fits(c):
            return c
    some = [(c, t - t0) for c, t, t0 in zip(ok, cum, [0, *cum]) if fits(c)] if ok else []
    return r.choices([c for c, _ in some], weights=[w for _, w in some])[0] if some else None


def can_have(g, s, b, y):
    """Has the group a code for somebody of this sex and age band?"""
    ages = [0] if b == 0 else range(1, 5) if b == 1 else range((b - 1) * 5, (b - 1) * 5 + 5 + 30 * (b == 18))
    return any(table(g, s, a, y)[0] for a in ages)


def usable(code, day):
    """The code itself if it is in use on the day, else the last one of its category that is, else None. Codes of T_TUMOR can be closed or unknown to the hospital statistics."""
    if in_use(code, day):
        return code
    return next((c for c in reversed(CATEGORY.get(code[1:4], [])) if in_use(c, day) and group(c[1:]) == group(code[1:])), None)


names = lambda a, b: {f"{g:03d}" for g in range(a, b + 1)}
CANCER, PREGNANCY, ABORTION, INJURY = names(3, 15), names(69, 75), {"071", "072", "073"}, names(88, 99)
CHRONIC = {"021", "022", "023", "024", "026", "027", "029", "033", "035", "036", "037", "045", "055", "061", "078", "079", "081", "082"}
LASTING = CHRONIC | {f"{g:03d}" for g in (1, 2, 18, 19, 20, 25, 31, 32, 38, 39, 40, 41, 47, 48, 49, 50, 51, 53, 56, 57, 58, 60, 62, 63, 64, 65, 66, 68, 77, 80, 83, 84)}
FERTILE = range(band(15), band(54) + 1)      # women whose age at the end of the year is 15 to 54
BEFORE_LABOUR = {"O61", "O98", "O99"}        # of group 075 (complications of childbirth), what a contact other than the birth can be for
ADMITTED = ("I21", "I22", "S72")             # a heart attack and a broken thigh are treated in hospital: another contact has one of them only after an admission with it. STYLISED
FOLLOWED = ("034", "090")                    # the groups made up of them
BENIGN = {f"D{n}" for n in range(10, 37)}
KNOWN = {"DE10", "DE11", "DE13", "DE14", "DI10", "DI48", "DI50", "DI25", "DJ44", "DJ45", "DM05", "DM06", "DF00", "DF01", "DF03", "DG20", "DG30", "DG35", "DG40", "DN18"}       # lasting illnesses that come back as a further diagnosis
KINDS = ("inpatients", "outpatients", "emergency")


def _phases(y):
    """For group 070 (other illness in pregnancy and childbed): when, and the weight of the codes that say so. None: a pregnancy that was lost."""
    w = Counter()
    for c in table("070", 2, 30, y)[0]:
        k = "after" if within(c[1:], AFTER_BIRTH) else None if within(c[1:], LOST) else "before"
        w[k] += WEIGHT[c[1:4]] / sum(x[1:4] == c[1:4] for x in table("070", 2, 30, y)[0])
    return ["before", "after", None], [w["before"], w["after"], w[None]]


PHASES = {y: _phases(y) for y in range(FIRST, LAST + 1)}
_external = lambda c: c[0] in "VWXY"
_reason_of = lambda c: "4" if "X60" <= c[:3] <= "X84" else "3" if "X85" <= c[:3] <= "Y09" else "2"
is_injury = lambda c, start: "S00" <= c[1:4] <= ("T79" if start < FROM_2014 else "T89")
is_poisoning = lambda c: "T36" <= c[1:4] <= "T65"


_of = lambda text: tuple(text.split())
_HIT, _CUT, _SHOT, _BURNT = _of("S061 S062 S063 S064 S065 S066 S068 S12 S224 S26 S27 S327 S36"), _of("S11 S15 S211 S217 S26 S27 S35 S36"), _of("S062 S068 S21 S26 S27 S35 S36"), _of("T20 T21 T293 T589 T598")
# the first and last category of a cause from outside -> what it does to a body, beginnings of codes S and T, read off the titles of both. STYLISED
INJURY_OF = [(a, b, _of(v) if isinstance(v, str) else v) for a, b, v in (
    ("V01", "V99", _HIT), ("W00", "W19", "S062 S065 S066 S068 S12 S224 S27 S327 S720 S721"), ("W20", "W24", _HIT), ("W25", "W29", _CUT), ("W30", "W31", _HIT), ("W32", "W34", _SHOT), ("W35", "W40", _HIT + _BURNT), ("W41", "W64", _HIT), ("W65", "W74", "T751"),
    ("W75", "W77", "T71"), ("W78", "W80", "T174 T175 T179"), ("W81", "W84", "T71"), ("W85", "W87", "T754"), ("W88", "W91", "T66"), ("W92", "W92", "T67"), ("W93", "W93", "T68"), ("W94", "W94", "T70"), ("W99", "W99", "T758"),
    ("X00", "X09", _BURNT), ("X10", "X19", "T20 T21 T293"), ("X20", "X29", "T63"), ("X30", "X30", "T67"), ("X31", "X31", "T68"), ("X32", "X32", "T67"), ("X33", "X33", "T750"), ("X34", "X39", _HIT), ("X40", "X40", "T39"), ("X41", "X41", "T42 T43"), ("X42", "X42", "T40"),
    ("X43", "X43", "T44"), ("X44", "X44", "T46 T50"), ("X45", "X45", "T51"), ("X46", "X46", "T52 T53"), ("X47", "X47", "T58 T59"), ("X48", "X48", "T60"), ("X49", "X49", "T54 T56 T65"), ("X50", "X50", "T733"), ("X51", "X52", "T758"), ("X53", "X53", "T730"), ("X54", "X54", "T731"),
    ("X57", "X57", "T73"), ("X58", "X59", _HIT + ("S720", "S721")), ("X60", "X60", "T39"), ("X61", "X61", "T42 T43"), ("X62", "X62", "T40"), ("X63", "X63", "T44"), ("X64", "X64", "T46 T50"), ("X65", "X65", "T51"), ("X66", "X66", "T52 T53"), ("X67", "X67", "T58 T59"),
    ("X68", "X68", "T60"), ("X69", "X69", "T54 T56 T65"), ("X70", "X70", "T71"), ("X71", "X71", "T751"), ("X72", "X74", _SHOT), ("X75", "X75", _HIT + _BURNT), ("X76", "X76", _BURNT), ("X77", "X77", "T20 T21 T293"), ("X78", "X78", _CUT), ("X79", "X84", _HIT),
    ("X85", "X85", "T50"), ("X86", "X86", "T54"), ("X87", "X87", "T60"), ("X88", "X88", "T59"), ("X89", "X90", "T65"), ("X91", "X91", "T71"), ("X92", "X92", "T751"), ("X93", "X95", _SHOT), ("X96", "X96", _HIT + _BURNT), ("X97", "X97", _BURNT), ("X98", "X98", "T20 T21 T293"),
    ("X99", "X99", _CUT), ("Y00", "Y09", _HIT), ("Y10", "Y10", "T39"), ("Y11", "Y11", "T42 T43"), ("Y12", "Y12", "T40"), ("Y13", "Y13", "T44"), ("Y14", "Y14", "T46 T50"), ("Y15", "Y15", "T51"), ("Y16", "Y16", "T52 T53"), ("Y17", "Y17", "T58 T59"), ("Y18", "Y18", "T60"),
    ("Y19", "Y19", "T54 T56 T65"), ("Y20", "Y20", "T71"), ("Y21", "Y21", "T751"), ("Y22", "Y24", _SHOT), ("Y25", "Y25", _HIT + _BURNT), ("Y26", "Y26", _BURNT), ("Y27", "Y27", "T20 T21 T293"), ("Y28", "Y28", _CUT), ("Y29", "Y36", _HIT), ("Y40", "Y59", "T886 T887"),
    ("Y60", "Y84", "T810 T811 T812 T814 T817 T818"), ("Y85", "Y86", "T905 T913 T914 T915"), ("Y87", "Y87", "T905 T96 T97"), ("Y88", "Y88", "T983"), ("Y89", "Y89", "T981"))]


def injuries_of(cause):
    """The beginnings of the codes that somebody who dies of this cause from outside can have as the last main diagnosis."""
    return next((v for a, b, v in INJURY_OF if a <= cause[:3] <= b), _HIT)


def injury_of(r, cause, s, age, day):
    """One of them as a code in use: first the beginning, each with the same chance, then a code."""
    some = {p: [c for c in sorted(MAIN) if c[1:].startswith(p) and in_use(c, day) and fits_sex(c, s) and fits_age(c, age)] for p in injuries_of(cause)}
    return r.choice(some[r.choice([p for p in some if some[p]])])


def diabetes_medicine(G):
    """Who redeems medicine for diabetes (A10) in each year, and over all years who redeems insulin (A10A) and who another kind; from LMDB on disk."""
    each, insulin, other = {y: set() for y in range(FIRST, LAST + 1)}, set(), set()
    for y in each:
        with open(os.path.join(G.OUT, f"LMDB{y}12.csv"), encoding="utf-8") as fh:
            head = next(fh).rstrip("\n").split(",")
            k2, k3 = head.index("ATC2"), head.index("ATC3")
            for line in fh:
                if ",A10" in line:
                    c = line.rstrip("\n").split(",")
                    if c[k2] == "A10":
                        each[y].add(c[0])
                        (insulin if c[k3] == "A10A" else other).add(c[0])
    return each, insulin, other


def share_moved(y):
    """The chance that a further admission is a move: of the gap between the admissions of IND04 and Eurostat's stays with a night (both without newborns and psychiatry), MOVES,
    over the admissions beyond each person's first. Eurostat's table ends in 2016 for this use; 2017 and 2018 have the share of 2016."""
    y = str(min(y, max(map(int, K["stays_with_a_night"]))))
    t = {g: sum(sum(K["inpatients"]["times"][y][s].get(g, ())) for s in "12") for g in K["codes"]}
    everyone = sum(sum(K["inpatients"]["people"][y][s]) for s in "12")
    return MOVES * (sum(n for g, n in t.items() if g not in ("101", "024", "025")) - K["stays_with_a_night"][y]) / (sum(t.values()) - everyone)


def each(times, patients, s, g, b):
    """Visits per patient of a group in a cell; of the whole group if the cell has no patient (somebody of another cell took a place, see self.spare)."""
    t, p = (x[str(s)].get(g, [0] * 19)[b] for x in (times, patients))
    return t / p if p else sum(sum(times[k].get(g, ())) for k in "12") / sum(sum(patients[k].get(g, ())) for k in "12")


# ---------- the lives ----------
class Lives:
    """What the other registers say about everybody, as far as this one needs it. Read by the draw and by the checks."""

    def __init__(self, G, files):
        at = {v[0]: k for k, v in enumerate(G.SCHEMA["BEF"][3])}
        self.at, self.files = at, files
        self.born, self.sex, self.mother = {}, {}, {}
        self.births = defaultdict(set)       # mother -> days of births, from the year before the first
        for y in range(FIRST - 1, G.Y1 + 1):      # all births, because some diagnoses rule out a later one
            for r in files[f"BEF{y}12"]:
                q = r[at["PNR"]]
                if q not in self.born:
                    self.born[q], self.sex[q] = number(str(r[at["FOED_DAG"]])), int(r[at["KOEN"]])
                    if str(r[at["FOED_DAG"]])[:4] == str(y) and r[at["MOR_ID"]]:
                        m, d = r[at["MOR_ID"]], self.born[q]
                        assert not FIRST <= y <= LAST + 1 or d not in self.births[m], f"{m} has two children born on {text(d)}: twins need a rule of their own (DZ383, DO84, DZ372)"
                        self.births[m].add(d)
                        self.mother[q] = m
        self.births = {m: sorted(v) for m, v in self.births.items()}
        self.dead = {r[0]: number(r[1]) for r in files[f"DOD{G.Y1}"]}
        self.tumours = defaultdict(list)
        t = {v[0]: k for k, v in enumerate(G.SCHEMA["T_TUMOR"][3])}
        for r in files[f"T_TUMOR{G.Y1}"]:
            self.tumours[r[t["K_CPRNR"]]].append((number(r[t["D_DIAGNOSEDATO"]]), r[t["C_ICD10"]]))
        for v in self.tumours.values():
            v.sort()
        c = {v[0]: k for k, v in enumerate(G.SCHEMA["DODSAASG"][3])}
        self.cause = {r[0]: r[c["C_DODTILGRUNDL_ACME"]] for r in files["DODSAASG2022"]}
        self._home = {}

    def people(self, y):
        """Everybody of 1 January and the births of the year, in order."""
        at = self.at
        return sorted({r[at["PNR"]] for r in self.files[f"BEF{y - 1}12"]} | {r[at["PNR"]] for r in self.files[f"BEF{y}12"] if str(r[at["FOED_DAG"]])[:4] == str(y)})

    def age(self, q, day):
        a, b = text(self.born[q]), text(day)
        return int(b[:4]) - int(a[:4]) - (b[5:] < a[5:])

    def kom(self, q, day):
        """The municipality on a day, as far as two Decembers tell."""
        y = year_of(day)
        for t in [t for t in self._home if t < y - 2]:
            del self._home[t]
        for t in (y - 1, y):
            if t not in self._home and t >= FIRST - 1:
                self._home[t] = {r[self.at["PNR"]]: (r[self.at["KOM"]], str(r[self.at["BOP_VFRA"]])) for r in self.files[f"BEF{t}12"]}
        before, after = self._home.get(y - 1, {}).get(q), self._home[y].get(q)
        return f"{int((after if after and (before is None or text(day) >= after[1]) else before)[0]):03d}"

    def near_birth(self, q, day):
        """Is the day at most 300 days before or 60 days after a birth of the woman?"""
        return any(-300 <= day - b <= 60 for b in self.births.get(q, ()))

    def fits_births(self, q, c, start, end):
        """Can a contact on these days have the code (without its D), given the days on which the woman gives birth?"""
        births = self.births.get(q, ())
        if within(c, NO_MORE_BIRTHS):
            return not births or births[-1] <= start
        if c[0] != "O":
            return True
        if within(c, DELIVERY):
            return any(start <= b <= end for b in births)
        if within(c, LOST) or c[:3] == "O20" and not self.near_birth(q, start):
            return not self.near_birth(q, start) and not self.near_birth(q, end)
        if within(c, AFTER_BIRTH):
            return any(b <= start and end <= b + CHILDBED_ENDS for b in births) and not any(start < b <= end for b in births)
        least, most = next((BEFORE_BIRTH[c[:n]] for n in (4, 3) if c[:n] in BEFORE_BIRTH), (1, 0))
        return any(end + least <= b <= start + most for b in births)


# ---------- the draw ----------
class Draw:
    """The register, year by year. A year's people, groups and stays are drawn first; its visits after the stays of the next year, which can begin before New
    Year; then its files are written and forgotten. Every cell of year, kind, sex and age, and every person and year, has a random stream of its own."""

    def __init__(self, G, files, big, rnd):
        self.G, self.big, self.base = G, big, rnd.getrandbits(64)
        self.lives = Lives(G, files)
        self.a10, self.insulin, self.tablets = diabetes_medicine(G)
        causes = [c for q, c in self.lives.cause.items() if NEW_YEAR[FIRST] <= self.lives.dead[q] < NEW_YEAR[LAST + 1]]
        self.die_here = IN_HOSPITAL / (1 - causes.count(FOUND_DEAD) / sum(NEW_YEAR[FIRST] <= d < NEW_YEAR[LAST + 1] for d in self.lives.dead.values()))       # who is found dead did not die in hospital; the published share is of all deaths
        self.treated, self.home, self.preterm, self.admitted = set(), {}, {}, {}      # had a contact for cancer; day a healthy newborn went home; first day with P07; (person, category or group) -> first day of an admission with it
        self.frailty, self.last, self.code, self.had, self.old = {}, {}, {}, defaultdict(set), {}
        self.info, self.pairs, self.stays, self.contacts = {}, {}, {}, defaultdict(list)
        self.known, self.recnum, self.turn, self.count = defaultdict(dict), 0, 0, Counter()
        for q, l in self.lives.tumours.items():
            for d, c in l:
                if c[1] == "C":
                    self.known[q].setdefault(c, d)

    def rng(self, *what):
        return random.Random(":".join(map(str, (self.base, *what))))

    def run(self):
        for y in range(FIRST, LAST + 1):
            self.choose(y)
            self.admit(y)
            if y > FIRST:
                self.visits(y - 1)
                self.write(y - 1)
        self.visits(LAST)
        self.write(LAST)

    # ----- who has a contact, and with which group
    def weights(self, y, who):
        """person -> weight, the same for all three kinds of patient."""
        out = {}
        for q in who:
            if q not in self.frailty:
                r = self.rng("person", q)
                self.frailty[q] = (r.gauss(0, 1), [r.gauss(0, 1) for _ in range(FIRST, LAST + 1)])
            z, e = self.frailty[q]
            out[q] = math.exp(math.sqrt(FRAILTY) * (math.sqrt(FIXED) * z + math.sqrt(1 - FIXED) * e[y - FIRST]))
        return out

    def choose(self, y):
        """The places of the year: self.pairs[y][kind] is a list of (person, group, what is known about it, sex, band), self.fixed the stays that belong to a birth or a death."""
        L, Y, begin, end, n_ = self.lives, str(y), NEW_YEAR[y], NEW_YEAR[y + 1] - 1, self.count
        who = L.people(y)
        info = self.info[y] = {q: (L.sex[q], y - year_of(L.born[q]), max(begin, L.born[q]), min(end, L.dead.get(q, NEVER))) for q in who}       # sex, age reached, first and last day alive in the year
        W, cells = self.weights(y, who), defaultdict(list)
        for q in who:
            cells[(info[q][0], band(info[q][1]))].append(q)
        fixed = self.fixed = defaultdict(list)            # person -> [group, code or None, how, day]
        pairs = self.pairs[y] = {kind: [] for kind in KINDS}
        # births: the child and the mother
        times = K["inpatients"]["times"][Y]
        here = sum(times[s]["101"][0] for s in "12") / sum(K["births"][Y])                      # admissions of newborns per live birth
        no_delivery = []                                  # children with a contact at birth whose mother has none
        for child in who:
            if info[child][1]:
                continue
            r, d, m = self.rng("birth", child), L.born[child], L.mother.get(child)
            n_["births"] += 1
            if r.random() < here:
                fixed[child].append(["101", "DZ380", "birth", d])
            outside = child in fixed
            if m in info:
                b = band(info[m][1])
                a74, a75 = (times["2"].get(g, [0] * 19)[b] for g in ("074", "075"))
                u, v, born = r.random(), r.random(), K["births"][Y][b]
                if any(0 < d - x < NO_SECOND_BIRTH for x in L.births[m]):
                    n_["births too soon after another"] += 1
                elif born and u < min(1, (a74 + a75) / born):
                    fixed[m].append(["074" if v < a74 / (a74 + a75) else "075", None, "delivery", d])
                    n_["deliveries"] += 1
                    outside = False
            if outside:
                no_delivery.append(child)
        r = self.rng(y, "born at home")
        for child in r.sample(sorted(no_delivery), min(len(no_delivery), math.floor(AT_HOME.get(Y, AT_HOME[min(AT_HOME) if Y < min(AT_HOME) else max(AT_HOME)]) * sum(not info[q][1] for q in who) + r.random()))):
            fixed[child][0][1] = "DZ381"                  # reported as born outside a hospital
            n_["births at home"] += 1
        self.external = {}                                # who dies in hospital from outside: the reason of the stay
        for kind in KINDS:
            patients, self.spare = K[kind]["patients"][Y], []
            for (s, b), people in sorted(cells.items()):
                r = self.rng(y, kind, s, b)
                if kind != "inpatients":                  # nobody has a visit on the day of death, so who dies on the first day of the year has none
                    people = [q for q in people if info[q][2] < L.dead.get(q, NEVER)]
                dk = K["population"][Y][str(s)][b]
                part = len(people) / dk
                want = binomial(r, len(people), min(0.995, K[kind]["people"][Y][str(s)][b] / dk))
                mine = defaultdict(set)                   # person -> groups
                if kind == "inpatients":
                    for q in people:
                        for x in fixed.get(q, ()):
                            mine[q].add(x[0])
                order = sorted(people, key=lambda q: -math.log(1 - r.random()) / W[q])
                places = []
                for g in sorted(patients[str(s)]):
                    if g in ("074", "101") or (kind == "inpatients" and g == "075"):      # only with a birth
                        continue
                    if g in PREGNANCY and (s == 1 or b not in FERTILE):
                        n_["published patients left out, impossible for sex and age"] += patients[str(s)][g][b] * part
                        continue
                    if not can_have(g, s, b, y):
                        n_["published patients left out, no code of the group fits sex and age"] += patients[str(s)][g][b] * part
                        continue
                    places += [g] * poisson(r, part * patients[str(s)][g][b])
                r.shuffle(places)
                if kind == "inpatients":
                    self.deaths(r, y, [q for q in people if L.dead.get(q, NEVER) <= end], places, mine)
                rest = self.first_in_line(r, y, kind, s, b, people, places, mine, W)
                have = sum(1 for v in mine.values() if v)
                chosen = [q for q in mine if mine[q]]
                r.shuffle(rest)
                k = 0
                for q in order:                           # one place each, by weight, until the number of people is reached
                    if have >= want or k == len(rest):
                        break
                    if not mine[q]:
                        mine[q].add(rest[k])
                        pairs[kind].append((q, rest[k], None, s, b))
                        chosen.append(q)
                        k += 1
                        have += 1
                cum, t = [], 0
                for q in chosen:
                    t += W[q]
                    cum.append(t)
                for g in rest[k:]:                        # what is left goes to people who have a place, never the same group twice
                    for _ in range(30 if chosen else 0):
                        q = chosen[min(len(chosen) - 1, bisect.bisect(cum, r.random() * t))]
                        if g not in mine[q]:
                            mine[q].add(g)
                            pairs[kind].append((q, g, None, s, b))
                            break
                    else:
                        n_["places without a patient"] += 1
            r, taken = self.rng(y, kind, "spare"), {(q, g) for q, g, *_ in pairs[kind]}
            for g, s, b in self.spare:                    # follow-up and first aid for which the cell had nobody left: the admitted person closest in age, of the same sex if there is one
                some = [x for x in pairs["inpatients"] if x[1] == g and (x[0], g) not in taken and info[x[0]][2] < L.dead.get(x[0], NEVER)]
                if some:
                    far = min((x[3] != s, abs(x[4] - b)) for x in some)
                    q, _, _, s, b = r.choice([x for x in some if (x[3] != s, abs(x[4] - b)) == far])
                    taken.add((q, g))
                    pairs[kind].append((q, g, None, s, b))
                else:
                    n_["visits for a heart attack or a broken hip without an admission, left out"] += 1
        for kind in KINDS:
            for q, g, *_ in pairs[kind]:
                if g in CHRONIC or g in FOLLOWED:
                    self.had[q].add(g)

    def deaths(self, r, y, dying, places, mine):
        """Deaths in hospital: each takes a place of the group of its cause in DODSAASG, or, if there is none, one of symptoms, observation or no illness."""
        L = self.lives
        for q in dying:
            c, day, s = L.cause.get(q), L.dead[q], L.sex[q]
            if c == FOUND_DEAD or r.random() >= self.die_here:
                continue
            g, code = (group(c) if c else None) or "086", None
            if c and _external(c):                        # a cause from outside cannot be a main diagnosis: an injury or a poisoning instead
                code = injury_of(r, c, s, L.age(q, day), day)
                g = group(code[1:])
                self.external[q] = _reason_of(c)
            elif g in PREGNANCY or g == "101" or (c and within(c, [("R95", "R99")])):
                g = "086"
            elif c and "D" + c in MAIN and in_use("D" + c, day) and fits_sex("D" + c, s):
                code = "D" + c
            if g in places:
                places.remove(g)
            elif places:
                k = [j for j, x in enumerate(places) if x in ("086", "087", "100")] or range(len(places))
                places.pop(r.choice(k))
            self.fixed[q].append([g, code, "death", day])
            mine[q].add(g)
            if g in CANCER:
                self.treated.add(q)
            self.count["deaths in hospital"] += 1

    def first_in_line(self, r, y, kind, s, b, people, places, mine, W):
        """Deals the places that belong to somebody in particular; returns the others. What is known about a place: (first day, code) of a tumour,
        "pregnant" for antenatal care, and for a diagnosis of pregnancy whether it is "before" or "after" a birth."""
        L, info, n_, pairs = self.lives, self.info[y], self.count, self.pairs[y][kind]
        pick = lambda some: r.choices(some, weights=[W[q] for q in some])[0]
        free = lambda some, g: [q for q in some if g not in mine[q]]
        begin, end = NEW_YEAR[y], NEW_YEAR[y + 1] - 1
        tumours, old, before = defaultdict(list), defaultdict(list), defaultdict(list)
        for q in people:
            for d, c in L.tumours.get(q, ()):
                if d <= info[q][3]:
                    tumours[group(c[1:])].append((q, d, c))
            if q in self.old:
                old[self.old[q]].append(q)
            for g in self.had.get(q, ()):
                before[g].append(q)
        medicine = [q for q in people if q in self.a10[y]]
        mothers = [q for q in people if q in L.births] if s == 2 and b in FERTILE else []
        pregnant = [q for q in mothers if any(x - 20 >= info[q][2] and x - 270 <= info[q][3] for x in L.births[q])]
        childbed = [q for q in mothers if any(x + 3 <= info[q][3] and x + CHILDBED > info[q][2] for x in L.births[q])]
        away = [q for q in people if not any(begin - 60 <= x <= end + 300 for x in L.births.get(q, ()))] if s == 2 and b in FERTILE else []       # women without a birth close to the year
        dying = defaultdict(list)                         # who dies of cancer this year or in the first half of the next, and had no contact for it yet; not before the tumour is found
        for q in people:
            if L.cause.get(q, "")[:1] == "C" and L.dead[q] <= end + 182 and q not in self.treated and info[q][2] < info[q][3]:
                g, found = group(L.cause[q]), [d for d, c in L.tumours.get(q, ()) if group(c[1:]) == group(L.cause[q])]
                if not found or found[0] < info[q][3]:
                    dying[g].append(q)
        beds, all_beds = defaultdict(list), []
        if kind != "inpatients":
            for q, g, _, s_, b_ in self.pairs[y]["inpatients"]:
                if (s_, b_) == (s, b):
                    beds[g].append(q)
            all_beds = sorted({q for v in beds.values() for q in v})
        rest = []
        for g in places:
            q = more = None
            if g in CANCER or g == "018":
                some = [x for x in tumours[g] if g not in mine[x[0]]]
                first = [q for q in free(dying.get(g, ()), g) if q not in self.treated]
                if first:                                 # nobody dies of cancer without a contact for it, as long as there are places
                    q = r.choice(first)
                    more = next(((d, c) for t, d, c in some if t == q and d < info[q][3]), (0, None))
                    if not more[1]:                       # its tumour is older than T_TUMOR
                        if q not in self.old:
                            self.old[q] = g
                            old[g].append(q)
                        if "D" + L.cause[q] in MAIN:
                            self.code.setdefault((q, g), "D" + L.cause[q])
                elif some:
                    since = [y - year_of(d) for _, d, _ in some]
                    q, d, c = r.choices(some, weights=[W[x[0]] * (1 if n == 0 else 0.45 if n == 1 else 0.25 if n < 5 else 0.12) for x, n in zip(some, since)])[0]
                    more = (d, c)
                elif g != "018":                          # no tumour of the group in T_TUMOR: somebody whose cancer is older than that register
                    some = free(old[g], g)
                    if not some or r.random() >= OLD_CASE_AGAIN:
                        new = [q_ for q_ in people if q_ not in self.old and q_ not in L.tumours and year_of(L.born[q_]) < 2005 and g not in mine[q_]]
                        if new:
                            some = [pick(new)]
                            self.old[some[0]] = g
                            old[g].append(some[0])
                            n_["old cases of cancer"] += 1
                    if not some:
                        n_["cancer places without anybody"] += 1
                        continue
                    q, more = r.choice(some), (0, None)
                self.treated.add(q)
            elif g in ("069", "070", "075"):              # 070 has three kinds of diagnoses: before a birth, after a birth, and pregnancies lost, which are nowhere near a birth
                more = r.choices(*PHASES[y])[0] if g == "070" else "before"
                some = free({"before": pregnant, "after": childbed}.get(more, ()), g)
                if some:
                    q = pick(some)
                elif g != "070":
                    n_["pregnancy places without anybody"] += 1
                    continue
                else:
                    more, some = None, free(away, g)
                    if some:
                        q = pick(some)
            elif g in FOLLOWED and kind != "inpatients":  # follow-up and first aid go to people admitted for it
                some = free(beds.get(g, ()), g) or (free(before.get(g, ()), g) if kind == "outpatients" else [])
                if some:
                    q = r.choice(some)
                else:
                    self.spare.append((g, s, b))
                    continue
            elif g == "100" and kind == "outpatients" and pregnant:
                some = free(pregnant, g)
                if some and r.random() < PREGNANT_CHECK:
                    q, more = pick(some), "pregnant"
            elif g == "021" and r.random() < DIABETES_MEDICINE:
                some = free(medicine, g)
                if some:
                    q = pick(some)
            if q is None and kind == "outpatients" and all_beds and r.random() < LINK_GROUP:
                some = free(beds.get(g, ()), g) or (free(all_beds, g) if r.random() < LINK_ANY else [])
                if some:
                    q = r.choice(some)
            if q is None and g in CHRONIC and r.random() < CHRONIC_AGAIN:
                some = free(before.get(g, ()), g)
                if some:
                    q = pick(some)
            if q is None:
                rest.append(g)
            else:
                mine[q].add(g)
                pairs.append((q, g, more, s, b))
        return rest

    # ----- codes
    def fits(self, q, c, start, day, visit):
        """Does a code go with what is known about the person: births, being a newborn, and for a visit the admission it needs?"""
        c = c[1:]
        if c[:3] == "P07":
            days = start - self.lives.born[q]
            return days < 365 and start >= self.preterm[q] if q in self.preterm else days <= PRETERM_DAYS and q not in self.home
        if visit and c[:3] in ADMITTED:
            return self.admitted.get((q, c[:3]), NEVER) <= start
        return self.lives.fits_births(q, c, start, day)

    def code_for(self, r, q, g, start, day, only=None, visit=False):
        """A main diagnosis for a person, for a contact that starts and ends on these days: with a lasting illness often the one the person had before. The code of diabetes follows the medicine."""
        s, age, had = self.lives.sex[q], self.lives.age(q, start), self.code.get((q, g))
        for_good, fits = g == "021" or g in CANCER, lambda c: self.fits(q, c, start, day, visit)
        if had and in_use(had, day) and fits_age(had, age) and fits(had) and (not only or had[1:4] in only) and (for_good or r.random() < KEEP_CODE):
            return had
        if g == "021" and not only:                       # insulin alone, or insulin before 20: type 1; no medicine before 20: not specified
            insulin, tablets = q in self.insulin, q in self.tablets
            only = {"E14"} if r.random() < 0.1 or (age < 20 and not insulin and not tablets) else {"E10"} if insulin and (not tablets or age < 20) else {"E11"}
        c = draw_code(r, g, s, age, year_of(day), only, fits)
        if c and (g in LASTING or for_good):
            self.code[(q, g)] = c
        return c

    def main_code(self, r, q, g, more, start, day, visit=False):
        """The main diagnosis of a contact that starts and ends on these days. more: what is known about the place."""
        if isinstance(more, tuple) and more[1]:           # the tumour's own code, or one of its category
            c = usable(more[1], day)
            if c:
                return c
            return self.code_for(r, q, g, start, day, {more[1][1:4]})
        if visit and g in FOLLOWED and (q, g) in self.admitted:
            c = self.code.get((q, g, "admitted"))         # the diagnosis of the admission
            if c and in_use(c, day) and self.fits(q, c, start, day, visit):
                return c
        return self.code_for(r, q, g, start, day, BEFORE_LABOUR if g == "075" else BENIGN if g == "018" else None, visit)

    # ----- stays
    def admit(self, y):
        """The stays that end in the year, ward by ward."""
        Y, L, info, n_ = str(y), self.lives, self.info[y], self.count
        P, T, D = (K["inpatients"][k][Y] for k in ("patients", "times", "days"))
        moved = share_moved(y)
        stays = self.stays[y] = {}
        mine = defaultdict(list)
        for q, g, more, *_ in self.pairs[y]["inpatients"]:
            mine[q].append((g, more))
        caesarean = K["caesareans"][Y] / sum(P["2"]["075"])
        sort_of = lambda x: "lost" if x[0] in ABORTION or (x[0] == "070" and x[1] is None) else x[1] or "birth" if x[0] in PREGNANCY else "newborn" if x[0] in ("085", "101") else "any"
        for q in sorted(set(mine) | set(self.fixed)):
            r = self.rng(y, "stays", q)
            s, a, lo, hi = info[q]
            b = band(a)
            cell = lambda t, g: t[str(s)].get(g, [0] * 19)[b]
            wards = []
            for g, more in mine[q]:
                wards += [[g, more, "plain", None] for _ in range(1 + again(r, cell(T, g) / cell(P, g) - 1))]
            r.shuffle(wards)
            strings = [[x] for x in sorted(self.fixed.get(q, ()), key=lambda x: (x[2] == "death", x[3]))]         # admissions strung together: one string is one stay
            for x in wards:
                some = [v for v in strings if v[0][2] != "delivery" and sort_of(v[0]) == sort_of(x)]
                if some and r.random() < moved:
                    v = r.choice([v for v in some if any(w[0] == x[0] for w in v)] or some)        # to a stay with a ward of the same group, if there is one
                    v.insert(len(v) - (v[-1][2] == "death"), x)
                else:
                    strings.append([x])
            taken = []
            strings.sort(key=lambda v: min({"birth": 0, "delivery": 0, "death": 0, "plain": 1}[x[2]] for x in v))
            for v in strings:
                how, day = next(((x[2], x[3]) for x in v if x[2] != "plain"), ("plain", None))
                if how == "plain":                        # symptoms and observation come first
                    v.sort(key=lambda x: x[0] not in ("086", "087"))
                days = []
                for x in v:
                    m = cell(D, x[0]) / cell(T, x[0]) if cell(T, x[0]) else 3
                    days.append(1 + spread(r, m - 1, LENGTH_SHAPE))
                for k in range(len(v) - 1):
                    if days[k] == 1 and r.random() < SAME_DAY_WARD:
                        days[k] = 0
                if len(v) == 1 and days[0] == 1 and how in ("plain", "delivery") and r.random() < SAME_DAY:
                    days[0] = 0
                spot = self.room(r, y, q, v, how, day, days, taken)
                if spot is None:
                    n_["admissions without room, left out"] += len(v)
                    n_["of them of a birth or a death"] += how != "plain"
                    continue
                start, days = spot
                # the code of each ward; a ward without a code that fits is left out, and its days go to its neighbour
                laid, now = [], start
                for x, d in zip(v, days):
                    c, e = None, now + d
                    if x[2] == "birth":
                        c = x[1]
                    elif x[2] == "delivery":
                        c = "DO800" if x[0] == "074" else draw_code(r, "075", 2, L.age(q, now), year_of(e), {"O82"} if r.random() < caesarean else {"O81", "O83"})
                    elif x[2] == "death" and x[1]:
                        c = x[1]
                    else:
                        c = self.main_code(r, q, x[0], x[1] if x[2] == "plain" else None, now, e)
                    if c:
                        laid.append([x, now, e, c])
                    else:
                        n_["contacts without a code that fits, left out"] += 1
                        if laid:
                            laid[-1][2] = e
                        elif x is not v[-1]:
                            continue                      # the next ward begins on the first day of this one
                    now = e
                if not laid:
                    continue
                taken.append((start, laid[-1][2]))
                self.keep_stay(r, y, q, s, b, how, laid)
            if taken:
                stays[q] = taken
                self.last[q] = max(self.last.get(q, 0), max(e for _, e in taken))

    def room(self, r, y, q, v, how, day, days, taken):
        """The first day of a stay and the days of its wards, so that it ends in the year, fits the life and overlaps no other stay; None if 60 tries find none."""
        L, begin, end = self.lives, NEW_YEAR[y], NEW_YEAR[y + 1] - 1
        s, a, lo, hi = self.info[y][q]
        dead = L.dead.get(q, NEVER)
        low = max([L.born[q], self.last.get(q, 0), NEW_YEAR[y - 1]] + [x[1][0] for x in v if isinstance(x[1], tuple)])       # x[1][0]: the day a tumour was found
        top = hi - 1 if how == "plain" and dead <= hi else hi                                      # who ends a stay on the day of death has died in hospital
        soon = r.random() < SOON
        phase = next((x[1] for x in v if x[0] in ("069", "070", "075") and x[2] == "plain"), None)
        late = any(x[0] == "075" for x in v)
        births = [x for x in L.births.get(q, ()) if begin - 60 <= x <= end + 300] if phase else []
        if phase and not births:
            return None
        for t in range(60):
            d = list(days)
            if t > 30 and how == "plain":
                d = [x >> (t - 30) for x in d]            # no room so far: shorter
            total = sum(d)
            if how == "birth":
                start = day
            elif how == "delivery":
                start = max(day - r.choice((0, 0, 0, 1)), low)
                d[0] = max(d[0], day - start)
                total = sum(d)
            elif how == "death":
                low = max([low] + [e for _, e in taken])
                if day < low:
                    return None
                start = max(day - total, low)
                if start > day - total:                   # less room than days
                    total = day - start
                    d = [0] * (len(d) - 1) + [total]
            elif births:
                x = r.choice(births)
                if phase == "after":
                    start = x + r.randrange(3, CHILDBED)
                elif total < 240:
                    start = x - r.randrange(1 + total, 22 if late and total < 20 else 250)
                else:
                    continue
            elif a == 0 and any(x[0] == "085" for x in v):
                start = L.born[q] + r.randrange(28)
            elif taken and soon and t < 20:
                start = max(e for _, e in taken) + r.randrange(1, 31)
            elif top >= lo:
                start = top - r.randrange(top - lo + 1) - total
            else:
                return None
            if start < low:
                continue
            stop = start + total
            if stop > top and how in ("birth", "delivery"):
                d = [0] * (len(d) - 1) + [top - start]
                stop = top
            if not begin <= stop <= top or any(start < e and stop > s_ or start == s_ for s_, e in taken):
                continue
            if how == "delivery" and not start <= day <= stop:
                continue
            if any(x[0] in PREGNANCY and x[2] == "plain" for x in v) and not births and (L.near_birth(q, start) or L.near_birth(q, stop)):
                continue                                  # an abortion or a miscarriage cannot be close to a birth
            return start, d
        return None

    def keep_stay(self, r, y, q, s, b, how, laid):
        """Writes a stay down as contacts of type 0, one per ward, with one reason for all its injuries."""
        T, A = K["inpatients"]["acute_of"][str(y)][str(s)], K["inpatients"]["acute"][str(y)][str(s)]
        out = []
        for k, (x, start, e, c) in enumerate(laid):
            g, all_ = x[0], T.get(x[0], [0] * 19)[b]
            acute = 1 if x[2] == "birth" or (x[2] == "death" and q in self.external) or not all_ else A.get(g, [0] * 19)[b] / all_
            out.append([start, e, c, g, "1" if r.random() < acute else "2", "F" if k < len(laid) - 1 else r.choice("111A"), "", x[2]])
        if out[-1][1] == self.lives.dead.get(q):
            out[-1][5] = "8"
        hurt = [w for w in out if "S00" <= w[2][1:4] <= "T79" and (w[0] < FROM_2014 or w[4] == "1")]
        if hurt:
            if how == "death" and q in self.external:
                why = self.external[q]
            else:
                n = {k: K["emergency"]["reasons"][str(y)][str(s)].get(k, [0] * 19)[b] for k in "234"}
                t, seen = sum(n.values()) or 1, K["emergency"]["times"][str(y)][str(s)]
                toxic = [is_poisoning(w[2]) for w in hurt]
                share = seen.get("098", [0] * 19)[b] / (sum(v[b] for g, v in seen.items() if g in INJURY) or 1)          # poisonings among the injuries of emergency visits
                p4 = min(0.9, n["4"] / t / max(share, 0.02)) if all(toxic) and self.lives.age(q, hurt[0][0]) >= 10 else 0
                u = r.random()
                why = "4" if u < p4 else "3" if not any(toxic) and u < n["3"] / t else "2"
            for w in hurt:
                w[6] = why
        for w in out:
            if not w[6] and w[0] >= FROM_2014 and w[4] == "1":
                w[6] = "1"
            if g_ := next((g for g in FOLLOWED if g == w[3]), None):
                self.code[(q, g_, "admitted")] = w[2]
            self.keep(q, "0", *w)

    def keep(self, q, kind, start, end, code, g, acute, left, why, how, visits=()):
        """Writes a contact down. The code must lie in the group it was drawn for."""
        assert group(code[1:]) == g, f"{q}, {text(start)}: {code} was drawn for group {g}"
        if end < NEW_YEAR[FIRST]:
            self.count["wards left before the first file"] += 1
            return
        if kind == "0":
            for k in {code[1:4], g} & {*ADMITTED, *FOLLOWED}:
                self.admitted[(q, k)] = min(start, self.admitted.get((q, k), NEVER))
            if code in ("DZ380", "DZ381") and left != "F":
                self.home[q] = end
        if code[1:4] == "P07":
            self.preterm[q] = min(start, self.preterm.get(q, NEVER))
        self.turn += 1
        self.contacts[year_of(end)].append([end, q, start, self.turn, kind, code, acute, left, why, how, visits])

    # ----- visits
    def visits(self, y):
        """Emergency visits and outpatient contacts of the year. Stays of the next year can have begun in this one."""
        Y, L, info, n_, B = str(y), self.lives, self.info.pop(y), self.count, NEW_YEAR[y]
        inside = lambda q, d: any(s < d < e for t in (y, y + 1) for s, e in self.stays.get(t, {}).get(q, ()))
        free = lambda q, d: d != L.dead.get(q) and not inside(q, d)

        def reach(q, g, more):
            """First and last day on which a visit with this group can be, and whether it must keep away from births; None if there is no such day."""
            s, a, lo, hi = info[q]
            if isinstance(more, tuple):
                lo = max(lo, more[0])
            if more == "after":
                some = [x for x in L.births.get(q, ()) if x + 3 <= hi and x + CHILDBED > lo]
                x = r.choice(some) if some else None
                return (max(lo, x + 3), min(hi, x + CHILDBED - 1), False) if some else None
            if more in ("before", "pregnant"):
                some = [x for x in L.births.get(q, ()) if x - 1 >= lo and x - (21 if g == "075" else 250) <= hi]
                x = r.choice(some) if some else None
                return (max(lo, x - (21 if g == "075" else 250)), min(hi, x - 1), False) if some else None
            if g in FOLLOWED and (q, g) in self.admitted:
                lo = max(lo, self.admitted[(q, g)])
            if g == "085" and a == 0:
                return lo, min(hi, lo + 28), False
            return (lo, hi, g in ABORTION or g == "070") if lo <= hi else None
        # the emergency room
        P, T = K["emergency"]["patients"][Y], K["emergency"]["times"][Y]
        seen, mine = [], defaultdict(list)
        for q, g, more, s, b in self.pairs[y]["emergency"]:
            mine[q].append((g, more, s, b))
        for q in sorted(mine):
            r = self.rng(y, "emergency", q)
            for g, more, s, b in mine[q]:
                for k in range(1 + again(r, each(T, P, s, g, b) - 1)):
                    span = reach(q, g, more)
                    first = [self.admitted[(q, g)]] if span and not k and g in FOLLOWED and self.admitted.get((q, g), 0) >= B else []       # first aid for a heart attack or a broken hip: on the day of the admission
                    d = next((d for d in first + [r.randint(*span[:2]) for _ in range(40)] if span[0] <= d <= span[1] and free(q, d) and not (span[2] and L.near_birth(q, d))), None) if span else None
                    c = self.main_code(r, q, g, more, d, d, True) if d else None
                    if c is None:
                        n_["emergency visits without a day or a code, left out"] += 1
                    else:
                        seen.append((q, s, b, d, c, g))
        for (q, s, b, d, c, g), why in zip(seen, self.reasons(y, seen)):
            self.keep(q, "3" if d < FROM_2014 else "2", d, d, c, g, "" if d < FROM_2014 else "1", "1", why, "emergency")
        # outpatients: visits, and the contacts they belong to
        P, T = K["outpatients"]["patients"][Y], K["outpatients"]["times"][Y]
        people, times = (sum(sum(v) for s in "12" for v in t[s].values()) for t in (P, T))
        new = (K["outpatients"]["contacts"][Y] - people) / (times - people)                        # the chance that a further visit opens a new contact
        mine = defaultdict(list)
        for q, g, more, s, b in self.pairs[y]["outpatients"]:
            mine[q].append((g, more, s, b))
        for q in sorted(mine):
            r = self.rng(y, "outpatients", q)
            for g, more, s, b in mine[q]:
                n = 1 + spread(r, each(T, P, s, g, b) - 1, VISIT_SHAPE)
                span, on = reach(q, g, more), set()
                for _ in range(n if span else 0):
                    for t in range(12):
                        d = r.randint(*span[:2])
                        if d not in on and (t >= 8 or date.fromordinal(d).weekday() < 5) and free(q, d) and not (span[2] and L.near_birth(q, d)):
                            on.add(d)
                            break
                if not on:
                    n_["outpatients without a day, left out"] += 1
                    continue
                on = sorted(on)
                n_["visits without a day, left out"] += n - len(on)
                parts = [[on[0]]]
                for d in on[1:]:
                    if r.random() < new:
                        parts.append([d])
                    else:
                        parts[-1].append(d)
                if more == "pregnant":
                    c = r.choice([c for k in ("Z34", "Z35", "Z36") for c in CATEGORY[k] if in_use(c, B) and in_use(c, NEW_YEAR[y + 1] - 1)])
                else:
                    c = self.main_code(r, q, g, more, on[0], on[-1], True)
                if c is None:
                    n_["contacts without a code that fits, left out"] += 1
                    continue
                for p in parts:
                    self.keep(q, "2", p[0], p[-1], c if in_use(c, p[-1]) else usable(c, p[-1]), g, "" if p[0] < FROM_2014 else "2", "1", "", "outpatient", p)
        del self.pairs[y]
        self.stays.pop(y - 1, None)

    def reasons(self, y, seen):
        """The reason of each emergency visit: accidents, violence and attempted suicide in the published numbers of the sex and age, first on injuries; the rest on symptoms
        and observation, the only other diagnoses that may have them. The others are illness, late effect (to 2013) or another reason."""
        r = self.rng(y, "reasons")
        may = lambda d, c: "injury" if is_injury(c, d) else "sign" if c[1] in "RZ" else "other"
        n = defaultdict(Counter)
        for q, s, b, d, c, _ in seen:
            n[(s, b)][may(d, c)] += 1
        out = []
        for q, s, b, d, c, _ in seen:
            table_ = {k: v[b] for k, v in K["emergency"]["reasons"][str(y)][str(s)].items()}
            all_, here, kind = sum(table_.values()) or 1, n[(s, b)], may(d, c)
            want = {k: table_.get(k, 0) / all_ * sum(here.values()) for k in "234"}
            total = sum(want.values())
            p = min(1, total / here["injury"]) if kind == "injury" else min(1, max(0, total - here["injury"]) / here["sign"]) if kind == "sign" else 0
            if r.random() < p:
                why = r.choices("234", weights=[want[k] for k in "234"])[0]
                why = "2" if why == "4" and self.lives.age(q, d) < 10 else why
            else:
                w = [table_.get("1", 0), table_.get("5", 0) if d < FROM_2014 else 0, table_.get("8", 0)]
                why = r.choices("158", weights=w)[0] if sum(w) else "1"
            out.append(why)
        return out

    # ----- the files of a year
    def write(self, y):
        """All contacts that ended in the year are there: further diagnoses, numbers, and the five files."""
        rows, L, r = self.contacts.pop(y, []), self.lives, self.rng(y, "further")
        more = {}
        for x in sorted(rows, key=lambda x: (x[2], x[0], x[3])):          # in the order they began: what is known then
            end, q, start, turn, kind, code, *_, how, _ = x
            b = ["DZ370"] if how == "delivery" else []
            for c, d in self.known.get(q, {}).items():
                if d < start and c[:4] != code[:4] and len(b) < MOST_FURTHER and r.random() < FURTHER["0" if kind == "0" else "other"]:
                    c = usable(c, end)
                    if c and c not in b and c != code:
                        b.append(c)
            more[turn] = b
            if code[:4] in KNOWN and code[:4] not in {c[:4] for c in self.known.get(q, ())}:
                self.known[q][code] = end
        rows.sort(key=lambda x: x[:4])
        adm, diag, bes, syin = [], [], [], []
        for end, q, start, turn, kind, code, acute, left, why, how, visits in rows:
            self.recnum += 1
            n, age = self.recnum, L.age(q, start)
            days = max(1, end - start) if kind == "0" else ""
            adm.append([q, n, kind, acute, left, why, code, text(start), text(end), days, L.kom(q, start), age, ""])
            diag.append([n, code, "A"])
            diag += [[n, c, "B"] for c in more[turn]]
            bes += [[n, text(d)] for d in visits]
            if kind == "0":
                syin.append([q, code, group(code[1:]), text(start), text(end), days, acute, age])
        syin, syhb = own_statistics(y, syin, L)
        for reg, t in (("LPR_ADM", adm), ("LPR_DIAG", diag), ("LPR_BES", bes), ("SYIN", syin), ("SYHB", syhb)):
            with open(os.path.join(self.G.OUT, f"{reg}{y}.csv"), "w", encoding="utf-8", newline="\n") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow(COLS[reg])
                w.writerows(t)
            self.big[f"{reg}{y}"] = len(t)


def own_statistics(y, admissions, L):
    """SYIN and SYHB by Statistics Denmark's rules: the admissions by person, and the sums per person."""
    admissions = [x for _, x in sorted(enumerate(admissions), key=lambda t: (t[1][0], t[0]))]
    by = defaultdict(list)
    for x in admissions:
        by[x[0]].append((x[2], x[5]))
    out = []
    for q in sorted(by):
        n, days, total = Counter(), Counter(), Counter()
        for g, d in by[q]:
            k = "Y" if g == "100" else "F" if g in PREGNANCY else "S"
            n[k] += 1
            days[k] += d
            total[g] += d
        most, g = max((d, g) for g, d in total.items())
        out.append([q, L.sex[q], y - year_of(L.born[q]), *(n[k] for k in "SFY"), *(days[k] for k in "SFY"), g, most])
    return admissions, out


def after(G, files, big, rnd):
    """The register, made once all lives, the prescriptions (on disk), the cancer register and the causes of death are there."""
    d = Draw(G, files, big, rnd)
    d.run()
    print("   patient register:", "; ".join(f"{k} {round(v):,}" for k, v in sorted(d.count.items())), flush=True)


def lookup():
    """diag99_icd10.csv: the ranges of codes of each group. If several ranges hold a code, the one with the longest first code counts, the most specific; of two as long, the one that begins later (DZ21 to DZ21 before DZ20 to DZ29)."""
    title = dict(K["groups"])
    return [[a if a[:2] in ("UP", "VR") else "D" + a, b if b[:2] in ("UP", "VR") else "D" + b, g, title[g]] for a, b, g in K["ranges"]]


# ---------- what must hold ----------
def checks(G, files, big):
    """What must hold inside the five files, between them, and between them and the lives; read back from disk. The run stops if one fails."""
    L = Lives(G, files)
    read = lambda name: csv.reader(open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline=""))
    assert sorted(n for n in big if n.rstrip("0123456789") in SCHEMA) == sorted(FILES) and all(os.path.exists(os.path.join(G.OUT, n + ".csv")) for n in FILES), "patient register: a file is missing or too many"
    assert all(v in _LIST[reg] for reg in SCHEMA for v in COLS[reg]), "patient register: a name that is not in Statistics Denmark's list"
    at = {v: k for k, v in enumerate(COLS["LPR_ADM"])}
    recnum, stays, _, insulin, _ = 0, defaultdict(list), *diabetes_medicine(G)
    preterm, home, admitted, asks = defaultdict(list), {}, {}, []           # contacts with P07; day a healthy newborn went home; first day of an admission with a code of ADMITTED; other contacts with one
    alive = {y: set(L.people(y)) for y in range(FIRST, LAST + 1)}
    for y in range(FIRST, LAST + 1):
        t = {reg: read(f"{reg}{y}") for reg in SCHEMA}
        for reg, r in t.items():
            assert next(r) == COLS[reg], f"{reg}{y}: columns"
        diag, visits = defaultdict(list), defaultdict(list)
        n = Counter()
        for r in t["LPR_DIAG"]:
            assert len(r) == 3 and r[2] in ("A", "B"), f"LPR_DIAG{y}: {r}"
            diag[r[0]].append((r[2], r[1]))
            n["LPR_DIAG"] += 1
        for r in t["LPR_BES"]:
            visits[r[0]].append(r[1])
            n["LPR_BES"] += 1
        people, own, before = defaultdict(set), [], ""
        for r in t["LPR_ADM"]:
            n["LPR_ADM"] += 1
            q, rec, kind, acute, left, why, code, first, final, days, kom, age, blank = r
            what = f"LPR_ADM{y}, contact {rec} ({r})"
            recnum += 1
            assert int(rec) == recnum and before <= final, f"{what}: numbers"
            before = final
            assert blank == "", f"{what}: days of treatment, which the rules ask to leave blank"
            a, b, s, c = number(first), number(final), L.sex[q], code[1:]
            assert q in alive[y], f"{what}: not in BEF, or not living in the year"
            assert L.born[q] <= a <= b <= L.dead.get(q, NEVER) and final[:4] == str(y), f"{what}: days that do not fit the life or the file"
            assert int(age) == L.age(q, a) and len(kom) == 3 and kom.isdigit(), f"{what}: age or municipality"
            # codes
            tumour = any(group(x[1:]) == group(c) and d <= b for d, x in L.tumours.get(q, ()))
            cause = b == L.dead.get(q) and L.cause.get(q) == c
            assert len(code) == 5 and in_use(code, b) and group(c), f"{what}: a code that is not in use"
            assert fits_sex(code, s) and not within(c, SAYS_DEAD) and code[1] not in "XY", f"{what}: the other sex, a code that says the person is dead, or a cause from outside"
            assert tumour or code in MAIN or within(c, OF_PREGNANCY) or c in ("Z380", "Z381"), f"{what}: never a main diagnosis"
            assert tumour or cause or group(c) == "101" or fits_age(code, int(age), L.age(q, NEW_YEAR[year_of(a)])), f"{what}: the age"
            assert tumour or cause or not within(c, NOT_DRAWN), f"{what}: a code that is never drawn"
            assert L.fits_births(q, c, a, b), f"{what}: a diagnosis that does not go with the births {[text(x) for x in L.births.get(q, ())]}"
            assert tumour or c[0] != "C" or all(group(x[1:]) != group(c) for _, x in L.tumours.get(q, ())), f"{what}: a cancer before the tumour in T_TUMOR"
            assert c[:3] != "E10" or q in insulin or cause, f"{what}: type 1 diabetes without insulin"
            if c in ("Z380", "Z381") and left != "F":
                home[q] = b
            if c[:3] == "P07" and not cause:
                preterm[q].append((a, what))
            if c[:3] in ADMITTED:
                if kind == "0":
                    admitted[(q, c[:3])] = min(a, admitted.get((q, c[:3]), NEVER))
                else:
                    asks.append((q, c[:3], a, what))
            assert left != "8" or L.cause.get(q) != FOUND_DEAD, f"{what}: found dead, and dead in hospital"
            assert left != "8" or not _external(L.cause.get(q, "R")) or c.startswith(injuries_of(L.cause[q])), f"{what}: died of {L.cause.get(q)}"
            assert kind == "0" or b != L.dead.get(q), f"{what}: a visit on the day of death"
            assert (c[:3] == "Z38") <= (a == L.born[q]), f"{what}: a newborn on another day than its birth"
            assert not within(c, OF_PREGNANCY) or L.near_birth(q, a), f"{what}: antenatal care without a birth"
            # kind, manner and reason
            old = a < FROM_2014
            assert kind in (("0", "2", "3") if old else ("0", "2")) and (left != "8" or b == L.dead.get(q)) and left in ("1", "A", "F", "8") and (kind == "0" or left == "1"), f"{what}: C_PATTYPE or C_UDM"
            assert acute in ("1", "2") if kind == "0" or not old else acute == "", f"{what}: C_INDM"
            assert days == (str(max(1, b - a)) if kind == "0" else ""), f"{what}: V_SENGDAGE"
            hurt = "S00" <= c[:3] <= "T79"
            assert why in ("", "1", "2", "3", "4", "5", "8") and (why != "5" or old), f"{what}: C_KONTAARS"
            assert why not in ("2", "3", "4") or c[0] in "RZ" and not (kind == "0" and old) or is_injury(code, a) and (kind != "0" or hurt), f"{what}: a reason that the diagnosis may not have"
            assert (why != "") == (hurt if kind == "0" and old else kind == "3" if old else acute == "1"), f"{what}: C_KONTAARS where it must be empty, or empty where it must not"
            # diagnoses and visits
            d = diag.pop(rec)
            assert [x for k, x in d if k == "A"] == [code] and len({x for _, x in d}) == len(d) and all(x in LISTED for _, x in d), f"{what}: diagnoses {d}"
            assert (("B", "DZ370") in d) == (c[:3] in ("O80", "O81", "O82", "O83", "O84")), f"{what}: DZ370"
            assert all(in_use(x, b) and fits_sex(x, s) for _, x in d), f"{what}: a further diagnosis that does not fit"
            v = visits.pop(rec, [])
            planned = kind == "2" and (old or acute == "2")
            assert bool(v) == planned and (not v or (v[0], v[-1]) == (first, final) and v == sorted(set(v))), f"{what}: visits {v}"
            people["inpatients" if kind == "0" else "outpatients" if planned else "emergency"].add(q)
            if kind == "0":
                stays[q].append((a, b, left, why, hurt, a < FROM_2014 or acute == "1"))
                own.append([q, code, group(c), first, final, int(days), acute, int(age)])
        assert not diag and not visits, f"{y}: diagnoses or visits of a contact that is not there"
        for reg, want in zip(("SYIN", "SYHB"), own_statistics(y, own, L)):
            got = list(t[reg])
            n[reg] = len(got)
            assert got == [[str(v) for v in x] for x in want], f"{reg}{y} is not what LPR_ADM{y} says"
        assert all(n[reg] == big[f"{reg}{y}"] for reg in SCHEMA), f"{y}: rows {dict(n)}"
        # the number of people against the published one
        cells = Counter((L.sex[q], band(y - year_of(L.born[q]))) for q in alive[y])
        for kind in KINDS:
            p = {(s, b): min(0.995, K[kind]["people"][str(y)][str(s)][b] / K["population"][str(y)][str(s)][b]) for s, b in cells}
            e, var = sum(cells[k] * p[k] for k in cells), sum(cells[k] * p[k] * (1 - p[k]) for k in cells)
            assert abs(len(people[kind]) - e) <= 5 * var ** 0.5 + 3, f"{y}: {len(people[kind])} {kind}, published for these people {e:.0f}"
    for q, k, a, what in asks:
        assert admitted.get((q, k), NEVER) <= a, f"{what}: no admission with {k} before it"
    for q, l in preterm.items():
        a, what = min(l)
        assert a - L.born[q] <= PRETERM_DAYS and home.get(q, NEVER) > a and max(l)[0] - L.born[q] < 365, f"{what}: a child born too early, noticed late"
    # the wards of a stay, and the last stay of those who died from outside
    for q, l in stays.items():                             # in the order of RECNUM
        stay = []
        for k, (a, b, left, why, hurt, asked) in enumerate(l):
            assert not stay or a >= l[k - 1][1], f"{q}: two stays at once"
            assert (l[k - 1][2] == "F") <= (a == l[k - 1][1]) if k else True, f"{q}: no ward after one that was left for another"
            stay = stay + [why] if k and l[k - 1][2] == "F" else [why]
            assert len({w for w in stay if w in ("2", "3", "4")}) <= 1, f"{q}: two reasons in one stay"
        a, b, left, why, *_ = l[-1]
        assert left != "F", f"{q}: the last ward was left for another"
        assert left == "8" or b != L.dead.get(q), f"{q}: died on the last day of a stay, without C_UDM 8"
        c = L.cause.get(q, "")
        if left == "8" and "X60" <= c[:3] <= "Y09":
            assert why == _reason_of(c), f"{q}: died of {c} in hospital, and the reason is {why!r}"
    print(f"   patient register: {recnum:,} contacts checked", flush=True)
