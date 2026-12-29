"""The medical birth registers (Det medicinske fødselsregister) for the population that generate.py simulates: MFR, one file a year for births of 2008 to 2018, and MFR_NYFOEDTE, one file for births from 2019.

One row per live-born child. The children, their parents and their birthdays are those of FTBARN and BEF; the diagnosis of the delivery, caesareans and bed days are read off LPR_ADM. Drawn, with random draws of their own, are
days of pregnancy, weight, length, Apgar score, births at home, and the mother's smoking and BMI. The files of the other registers stay exactly as they were, and are the same with and without the planted effect.
**Weight, days, length and Apgar score follow nothing about the parents: not smoking, BMI, age, income or education, and nothing later in life follows them.** Two births of one mother have nothing in common but her smoking and BMI:
not weight, not weeks, not a caesarean after a caesarean. Days in hospital are those of LPR_ADM, which hardly knows of children born early: some of those born before 28 weeks go home after two days. Smoking and BMI follow no age, income or education
either. Many studies are about exactly these links; here there is nothing to find.

Names: Statistics Denmark's list. Meanings: the documentation of the Danish Health Data Authority, 1997 to 2018 (https://sundhedsdatastyrelsen.dk/Media/638650989745673989/Dokumentation_Foedselsregisteret_1997_2018.xlsx)
and from 2019 (https://sundhedsdatastyrelsen.dk/Media/638650989728109987/Dokumentation_Foedselsregisteret_2019_og_frem.xlsx). Numbers: fetch_births.py puts them into births.json and says what each source allows.

Published: weight and length of live-born single children by year and sex (to 2018; 2018 stands for the later years); births before 28, 32 and 37 and from 42 weeks (2015 to 2025, used for all years) and week by week from
37 to 41 (1997 to 2004); Apgar score in four classes (2006 to 2015); smokers in 2015 and 2025, and on average 2008 to 2015; BMI in five classes (2008 to 2015); births at home 2012 to 2017, and about 1 in 100 before.
STYLISED, as in generate.py:
- Days inside a class are equally likely. What LPR_ADM says comes first: born early (DP073) means under 37 weeks; a contact for the pregnancy means that it was at least ROOM days old then; overdue (DO48) at least 41 weeks; false labour
  before 37 weeks (DO470) or after (DO471) that the contact begins before day 259, or on it or later.
- A pregnancy begins at least ROOM days after the mother's last birth. Where the time between two births in BEF leaves no room for 37 weeks (4 in 100, mostly a flaw of BEF), the days are left empty.
- Weights are dealt out in the order of the days of pregnancy plus chance (NOISE), so the published distribution is met and light children are mostly early ones; low weight in LPR_ADM (DP071) gets under 2,500 g. Lengths in the
  order of weight plus chance (NOISE_LENGTH). Inside a class every gram and centimetre is equally likely.
- A low Apgar score goes to children born before 32 weeks ten times as often, at 32 to 36 weeks three times (LOW_SCORE); single scores inside a class by hand (SCORES).
- Smoking is a trait of the mother: she keeps her class unless the level, which falls from year to year in straight lines, falls below her. The split of 1 to 20 cigarettes is by hand (A_DAY).
- BMI is a trait of the mother: one value, moved by less than 1 from her first birth here to a later one.
- Births at home are those whose child is reported as born outside a hospital in LPR_ADM (DZ381); patients_register.py chooses them among the births without a delivery there. The other births without one (6 in 100) are a gap of LPR_ADM here, and have no diagnosis.
Not verified: that KOEN_BARN is M and K before 2019 (one paper's code says so), one decimal of BMI_MODER, the rule behind the bed days, the form of the municipality.

Datamark has no twins and no stillbirths. From 2019 the variables on them hold one value each, as the documentation has it.
Not here, although in the real registers: to 2018 LEVENDE_ELLER_DOEDFOEDT, FLERFOLDSFOEDSEL_BEREGNET, BARNSNUMMER_FLERFOLDSFOEDSEL and FLERFOLDSGRAVIDITET, and from 2019 ANTALDOEDFOEDTEIFOEDSLEN, because how a live or a single birth is written there is not documented; the mother's height and weight;
head, belly and placenta; visits to midwife and doctor; markers whose list of diagnoses is not documented; induction, pain relief, bleeding and tears; hospital and hour; from 2019 also smoking, whose codes changed that year,
and everything that needs hospital contacts of 2019 and later, which Datamark does not have."""
import csv, json, math, os, random
from collections import Counter, defaultdict
from patients_register import number, text
from psychiatry_register import People, rows_of

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "births.json"), encoding="utf-8"))
_LIST = {reg: {v[0]: v for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("MFR", "MFR_NYFOEDTE")}
FIRST, LAST = K["years"]

# ---------- what is set by hand (STYLISED) ----------
ROOM = 30                       # days between a birth and the next pregnancy, and before the first contact for a pregnancy
NOISE = ((259, 16), (224, 8), (0, 4))          # days, from this length of pregnancy on: how loosely weight follows weeks
NOISE_LENGTH = 230              # grams: how loosely length follows weight
LOW_SCORE = ((0, 10), (224, 3), (259, 1))      # from this length of pregnancy on: how often a score under 7, against children born at term
SCORES = {"1 to 3": (1, 2, 3), "4 to 6": (4, 5, 5, 6, 6, 6), "7 to 9": (7, 8, 8, 9, 9, 9, 9, 9, 9), "10": (10,)}
A_DAY = (("20", 0.40), ("21", 0.35), ("22", 0.25))          # up to 5, 6 to 10, 11 to 20 cigarettes
STOPPED = (("10", 0.85), ("11", 0.15))         # in the first three months, later
SHORTEST, LONGEST = K["weeks"][0][0], K["weeks"][-1][1]
AT_TERM = 259

lab = lambda reg, v: _LIST[reg][v][1]
_NO_LINK = "It follows nothing about the parents, and nothing follows it. "
SCHEMA = {
    "MFR": ("Levendefødte fra det medicinske fødselsregister",
            "The medical birth register, 1997 to 2018 at Statistics Denmark: one row per live-born child of the year. The register changed in 2019; later births are in MFR_NYFOEDTE. Children, parents and days are those of FTBARN; delivery and caesarean are read off LPR_ADM. "
            "Weight, days of pregnancy, length and Apgar score follow nothing about the parents and lead to nothing. The names in the real files mix upper and lower case. There are no twins and no stillbirths",
            f"MFR{FIRST} ... MFR{LAST}", [
        ("CPR_BARN", lab("MFR", "CPR_BARN"), "The child: PNR in BEF."),
        ("CPR_MODER", lab("MFR", "CPR_MODER"), "The mother: PNR in BEF."),
        ("CPR_FADER", lab("MFR", "CPR_FADER"), "The father: PNR in BEF; empty if BEF names none."),
        ("FOEDSELSDATO", lab("MFR", "FOEDSELSDATO"), "Birthday of the child."),
        ("FOEDSELSAAR", lab("MFR", "FOEDSELSAAR"), "Year of birth."),
        ("KOEN_BARN", lab("MFR", "KOEN_BARN"), "Sex of the child, text: M boy, K girl. Documented for the register from 2019; for this one it is what one paper's code reads."),
        ("ALDER_MODER", lab("MFR", "ALDER_MODER"), "The mother's age in completed years on the day of birth."),
        ("ALDER_FADER", lab("MFR", "ALDER_FADER"), "The father's age in completed years on the day of birth; empty without a father."),
        ("BOPAELSKOMMUNE_MODER", lab("MFR", "BOPAELSKOMMUNE_MODER"), "The mother's municipality on the day of birth, text of three digits, worked out as C_KOM in LPR_ADM. The form is not verified."),
        ("PARITET", lab("MFR", "PARITET"), "Text: 1 the mother's first birth, 2 the second and so on. Here the number of birthdays of her children in FTBARN up to this one; the real one also counts stillbirths. Fourth and later children are too few, because families in Datamark stop too often at three."),
        ("VAEGT_BARN", lab("MFR", "VAEGT_BARN"), "Weight at birth in grams; empty if not stated. The published distribution of the year and sex. " + _NO_LINK + "Light children are mostly those born early (STYLISED)."),
        ("LAENGDE_BARN", lab("MFR", "LAENGDE_BARN"), "Length at birth in centimetres; empty if not stated. The published distribution of the year and sex, in the order of weight plus chance (STYLISED)."),
        ("GESTATIONSALDER_DAGE", lab("MFR", "GESTATIONSALDER_DAGE"), "Length of the pregnancy in days: 280 is 40 weeks. " + _NO_LINK + "Empty for 4 in 100, where the mother's births in BEF lie too close together for a pregnancy of 37 weeks."),
        ("APGARSCORE_EFTER5MINUTTER", lab("MFR", "APGARSCORE_EFTER5MINUTTER"), "Apgar score 5 minutes after the birth, text: 1 to 10, 99 not stated. " + _NO_LINK + "Low scores go more often to children born early (STYLISED). 0 is possible in the real file, and does not occur here."),
        ("RYGERSTATUS_MODER", lab("MFR", "RYGERSTATUS_MODER"), "The mother's smoking, text of two digits (the code DUT without its letters): 00 no, 10 stopped in the first three months, 11 stopped later, 20 up to 5 cigarettes a day, 21 6 to 10, 22 11 to 20, 23 more, 99 not stated. "
                                                            "29, smokes an unknown amount, does not occur here. The level by year is published; who smokes is chance and stays with the mother (STYLISED). No effect on the child."),
        ("BMI_MODER", lab("MFR", "BMI_MODER"), "The mother's BMI before the pregnancy, one decimal (not verified for this register); empty if not stated. Published in five classes, 2008 to 2015; inside a class STYLISED. No effect on the child."),
        ("FOEDSELSDIAGNOSE_MODER", lab("MFR", "FOEDSELSDIAGNOSE_MODER"), "The diagnosis of the delivery: C_ADIAG of the mother's contact in LPR_ADM (DO80 to DO83). Empty for births without one: births at home, and 6 in 100 that are missing in Datamark's LPR_ADM."),
        ("MARKOER_KEJSERSNIT", lab("MFR", "MARKOER_KEJSERSNIT"), "Text: 1 caesarean, exactly when the diagnosis of the delivery is DO82; else empty. An earlier caesarean of the mother plays no part."),
        ("MARKOER_HJEMMEFOEDSEL_BEREGNET", lab("MFR", "MARKOER_HJEMMEFOEDSEL_BEREGNET"), "Text: 1 born at home; else empty. The number a year is published to 2017 (2018 as 2017); the child's contact in LPR_ADM has DZ381 (born outside a hospital) and the mother has none for the delivery; which births is STYLISED."),
        ("SENGEDAGE_BEREGNET_BARN", lab("MFR", "SENGEDAGE_BEREGNET_BARN"), "Bed days of the child's stay in LPR_ADM that begins on the day of birth, all wards; empty without one. It hardly depends on the weeks of pregnancy: not for studies of neonatal care. The real rule is not verified."),
        ("SENGEDAGE_BEREGNET_MODER", lab("MFR", "SENGEDAGE_BEREGNET_MODER"), "Bed days of the mother's delivery in LPR_ADM; empty without one. The real rule is not verified."),
        ("DOEDSDATO_BARN", lab("MFR", "DOEDSDATO_BARN"), "Day of death if the child died in its first year: DODDATO in DOD. Almost always empty: at 100,000 people one child of 2008 to 2018 dies that early, and at 10,000 none, where Denmark has about 3 in 1,000."),
        ("ALDERVEDDOED_DAGE_BARN", lab("MFR", "ALDERVEDDOED_DAGE_BARN"), "Age at that death in days, 0 to 364; empty as DOEDSDATO_BARN."),
    ]),
    "MFR_NYFOEDTE": ("Fødselsregisteret",
                     "The medical birth register from 2019: one row per live-born child, all years in one file. Its variables have other names and other codes for what is not stated than MFR. Weight and length are those of 2018 (STYLISED). "
                     "What needs hospital contacts is not here, because Datamark's patient register ends in 2018. There are no twins and no stillbirths, so the variables on them hold one value each", "MFR_NYFOEDTE2025", [
        ("PNR_BARN", lab("MFR_NYFOEDTE", "PNR_BARN"), "The child: PNR in BEF."),
        ("PNR_MOR", lab("MFR_NYFOEDTE", "PNR_MOR"), "The mother: PNR in BEF."),
        ("PNR_FAR", lab("MFR_NYFOEDTE", "PNR_FAR"), "The father: PNR in BEF; empty if BEF names none."),
        ("FOEDSELSDATO_BARN", lab("MFR_NYFOEDTE", "FOEDSELSDATO_BARN"), "Birthday of the child."),
        ("FOEDSELSDATO_MOR", lab("MFR_NYFOEDTE", "FOEDSELSDATO_MOR"), "Birthday of the mother."),
        ("FOEDSELSDATO_FAR", lab("MFR_NYFOEDTE", "FOEDSELSDATO_FAR"), "Birthday of the father; empty without one."),
        ("FOEDSELSAAR", lab("MFR_NYFOEDTE", "FOEDSELSAAR"), "Year of birth of the child."),
        ("KOEN_BARN", lab("MFR_NYFOEDTE", "KOEN_BARN"), "Sex of the child, text: M boy, K girl."),
        ("ALDER_MOR", lab("MFR_NYFOEDTE", "ALDER_MOR"), "The mother's age on the day of birth."),
        ("ALDER_FAR", lab("MFR_NYFOEDTE", "ALDER_FAR"), "The father's age on the day of birth; empty without a father."),
        ("BOPAELSKOMMUNE_MOR", lab("MFR_NYFOEDTE", "BOPAELSKOMMUNE_MOR"), "The mother's municipality on the day of birth, text of three digits."),
        ("BOPAELSREGION_MOR", lab("MFR_NYFOEDTE", "BOPAELSREGION_MOR"), "The mother's region on the day of birth, text: 1000 more than REG in BEF, so 1081 is North Jutland. The documentation gives 1081 as its example."),
        ("PARITET", lab("MFR_NYFOEDTE", "PARITET"), "Text: number of the mother's completed pregnancies, this one included, as in MFR. The real file has -1 if not stated; here it always is."),
        ("GESTATIONSALDER", lab("MFR_NYFOEDTE", "GESTATIONSALDER"), "Length of the pregnancy in days (283 is 40 weeks and 3 days). " + _NO_LINK + "Empty for a few, as in MFR."),
        ("GESTATIONSALDERUGER", lab("MFR_NYFOEDTE", "GESTATIONSALDERUGER"), "The same in full weeks."),
        ("VAEGT_BARN", lab("MFR_NYFOEDTE", "VAEGT_BARN"), "Weight at birth in grams; -1 not stated. The published distribution of 2018 for all years (STYLISED). " + _NO_LINK),
        ("LAENGDE_BARN", lab("MFR_NYFOEDTE", "LAENGDE_BARN"), "Length at birth in centimetres; -1 not stated. The published distribution of 2018 for all years (STYLISED)."),
        ("APGARSCORE", lab("MFR_NYFOEDTE", "APGARSCORE"), "Apgar score 5 minutes after the birth, 1 to 10; -1 not stated. The numbers of 2006 to 2015. In Denmark scores under 7 have become more frequent since."),
        ("BMI_MOR", lab("MFR_NYFOEDTE", "BMI_MOR"), "The mother's BMI before the pregnancy, one decimal; -1.0 not stated. The classes of 2008 to 2015 (STYLISED). No effect on the child."),
        ("FOEDSEL", lab("MFR_NYFOEDTE", "FOEDSEL"), "1, the first child of the birth. There is one value here, so it cannot be analysed: there are no twins. In the real register the other children of a birth have 0: keep 1 to count births instead of children."),
        ("LEVENDEFOEDTDOEDFOEDT", lab("MFR_NYFOEDTE", "LEVENDEFOEDTDOEDFOEDT"), "1, born alive. There is one value here, so it cannot be analysed: there are no stillbirths. The real register also has 2, stillborn."),
        ("ANTALBOERNIFOEDSLEN", lab("MFR_NYFOEDTE", "ANTALBOERNIFOEDSLEN"), "Children in the birth: 1. There is one value here, so it cannot be analysed: there are no twins. The real register also has 2, 3 and so on."),
        ("ANTALLEVENDEFOEDTEIFOEDSLEN", lab("MFR_NYFOEDTE", "ANTALLEVENDEFOEDTEIFOEDSLEN"), "Children born alive in the birth: 1. There is one value here, so it cannot be analysed: there are no twins. The real register also has 2, 3 and so on."),
        ("BARNSNUMMERIFOEDSLEN", lab("MFR_NYFOEDTE", "BARNSNUMMERIFOEDSLEN"), "Number of the child in the birth: 1. There is one value here, so it cannot be analysed: there are no twins. The real register also has 2, 3 and so on."),
        ("DOEDFOERSTEAAR_BARN", lab("MFR_NYFOEDTE", "DOEDFOERSTEAAR_BARN"), "Days from birth to death, 0 to 364, empty for a child that lives through its first year: DODDATO in DOD. There is one value here, so it cannot be analysed: no child born from 2019 on dies that early, where Denmark has about 3 in 1,000."),
    ]),
}
TEXT = {"CPR_BARN", "CPR_MODER", "CPR_FADER", "KOEN_BARN", "BOPAELSKOMMUNE_MODER", "PARITET", "APGARSCORE_EFTER5MINUTTER", "RYGERSTATUS_MODER", "FOEDSELSDIAGNOSE_MODER", "MARKOER_KEJSERSNIT", "MARKOER_HJEMMEFOEDSEL_BEREGNET",
        "PNR_BARN", "PNR_MOR", "PNR_FAR", "BOPAELSKOMMUNE_MOR", "BOPAELSREGION_MOR"}
DATES = {"FOEDSELSDATO", "DOEDSDATO_BARN", "FOEDSELSDATO_BARN", "FOEDSELSDATO_MOR", "FOEDSELSDATO_FAR"}
COLS = {reg: [v[0] for v in d[3]] for reg, d in SCHEMA.items()}


def step(table, d):
    """The value of the last line of a table by days of pregnancy that begins at or before d."""
    return max((x, v) for x, v in table if x <= d)[1]


def inside(dim, c):
    """The lowest and highest number of a class of StatBank's tables; the open classes are closed by hand."""
    if c in ("0000-0999", "6000", "-35", "60"):
        return {"0000-0999": (500, 999), "6000": (6000, 6300), "-35": (28, 34), "60": (60, 61)}[c]
    a, _, b = c.partition("-")
    return int(a), int(b or a)


def deal(r, shares, n):
    """n numbers: how many of each class, so that every class gets its share up to one (systematic sampling)."""
    total, u, out, at = sum(shares.values()), r.random(), [], 0.0
    taken = 0
    for c, s in shares.items():
        at += s / total * n
        k = math.floor(at + u) - taken
        out += [c] * k
        taken += k
    return (out + [list(shares)[-1]] * n)[:n]


def begins(c):
    """The day of the pregnancy on which a contact with this diagnosis can begin at the earliest."""
    return 287 if c[:4] == "DO48" else AT_TERM if c == "DO471" else ROOM


def smokers(y):
    """The share of mothers who smoke: straight lines through 2015 and 2025, and back from 2015 so that 2008 to 2015 has its published mean."""
    a, b = K["smokers"]["2015"], K["smokers"]["2025"]
    mean = (K["smoking"]["1 to 20 a day"] + K["smoking"]["over 20 a day"]) / sum(K["smoking"].values())
    return a + (y - 2015) * (b - a) / 10 if y >= 2015 else a + (2015 - y) * (mean - a) / 3.5


class Draw:
    """Every child, every mother, and every year and sex has a random stream of its own."""

    def __init__(self, G, files, seed):
        self.G, self.P, self.seed, self.count = G, People(G, files), seed, Counter()
        self.children = sorted((number(str(r[1])), r[0], int(r[2]), r[3], r[4]) for r in files[f"FTBARN{G.Y1}"] if int(str(r[1])[:4]) >= FIRST)          # birthday, child, sex, mother, father
        self.born = dict(self.P.born)
        self.born.update((q, d) for d, q, *_ in self.children)
        self.hospital()

    def rng(self, *what):
        return random.Random(":".join(map(str, (self.seed, *what))))

    def hospital(self):
        """What LPR_ADM says: deliveries, contacts for a pregnancy, stays of newborns, children born early or light, or outside a hospital."""
        self.delivery, self.contacts, self.child_days, self.early, self.outside = {}, defaultdict(list), {}, defaultdict(set), set()
        birthday = {q: d for d, q, *_ in self.children}
        mothers, open_ = {m for *_, m, _ in self.children}, {}
        for y in range(FIRST, LAST + 1):
            owner = {}
            for q, n, kind, c, left, a, b, days in rows_of(self.G, f"LPR_ADM{y}", "PNR", "RECNUM", "C_PATTYPE", "C_ADIAG", "C_UDM", "D_INDDTO", "D_UDDTO", "V_SENGDAGE"):
                if q in birthday:
                    owner[n] = q
                    if c[:4] == "DP07":
                        self.early[q].add(c)
                    if c == "DZ381":
                        self.outside.add(q)
                    if kind == "0" and (number(a) == birthday[q] and q not in self.child_days or open_.get(q) == a):      # the stay of the birth, ward by ward
                        self.child_days[q] = self.child_days.get(q, 0) + int(days)
                        open_[q] = b if left == "F" else None
                if q in mothers and c[:2] == "DO":
                    a, b = number(a), number(b)
                    if "DO80" <= c[:4] <= "DO83":
                        for d in self.P.births[q]:
                            if a <= d <= b:
                                assert (q, d) not in self.delivery, f"{q}: two deliveries for one birth"
                                self.delivery[q, d] = (c, int(days))
                    elif "DO10" <= c[:4] <= "DO48":
                        self.contacts[q].append((a, c))
            for n, c in rows_of(self.G, f"LPR_DIAG{y}", "RECNUM", "C_DIAG"):
                if c[:4] == "DP07" and n in owner:
                    self.early[owner[n]].add(c)

    # ----- the child
    def days(self, d, q, m, fewer):
        """Days of pregnancy, or None if the mother's births lie too close together."""
        r = self.rng("child", q)
        last = max((x for x in self.P.births[m] if x < d), default=None)
        most = LONGEST if last is None else min(LONGEST, d - last - ROOM)
        if most < AT_TERM:
            self.count["births too soon after the mother's last one for 37 weeks"] += 1
            return None
        least = SHORTEST
        for a, c in self.contacts.get(m, ()):
            if 0 < d - a <= 260:
                least = max(least, d - a + begins(c))
                if c == "DO470":
                    most = min(most, d - a + AT_TERM - 1)
        early = "DP073" in self.early.get(q, ())
        if early:
            most = min(most, AT_TERM - 1)
        if least > most:
            self.count["births where LPR_ADM and the time between births disagree"] += 1
            return None
        for _ in range(400):
            u = r.random()
            for a, b, w in K["weeks"]:
                w *= fewer if b < AT_TERM and not early else 1
                if u < w:
                    break
                u -= w
            else:
                week = r.choices([w for w, _ in K["term"]], weights=[n for _, n in K["term"]])[0]
                a, b = 7 * week, 7 * week + 6
            g = r.randint(a, b)
            if least <= g <= most:
                return g
        self.count["days taken from what is left"] += 1
        return r.randint(max(least, min(most, 196)), most)

    def measures(self, y, s, kids, days):
        """child -> weight and length: the published distribution of the year and sex, dealt out in order."""
        r, t = self.rng("measures", y, s), str(min(y, LAST))
        n, out = len(kids), {}
        share = K["weight"][t][str(s)]
        got = deal(r, share, n)
        weights = sorted(r.randint(*inside("FODVAGT", c)) for c in got if c != "UOPLYST")
        blank = set(r.sample(kids, n - len(weights)))
        noise = {q: self.rng("size", q) for q in kids}
        rank = {q: (days[q] or 280) + noise[q].gauss(0, step([(a, v) for a, v in NOISE], days[q] or 280)) for q in kids}
        have = sorted((q for q in kids if q not in blank), key=lambda q: (rank[q], q))
        light = [q for q in have if "DP071" in self.early.get(q, ())]
        low = sum(w < 2500 for w in weights)
        if len(light) > low:                                # more children with low weight in LPR_ADM than the year's share has: the heaviest give way
            few = {c: v for c, v in share.items() if c != "UOPLYST" and inside("FODVAGT", c)[1] < 2500}
            weights = sorted(weights[:len(weights) - (len(light) - low)] + [r.randint(*inside("FODVAGT", r.choices(list(few), weights=list(few.values()))[0])) for _ in range(len(light) - low)])
            self.count["weights changed because LPR_ADM says low weight"] += len(light) - low
            low = len(light)
        places = sorted(r.sample(range(low), len(light)))
        for q, k in zip(light, places):
            out[q] = weights[k]
        gone = set(places)
        for q, w in zip([q for q in have if q not in out], [w for k, w in enumerate(weights) if k not in gone]):
            out[q] = w
        lengths = sorted(r.randint(*inside("FODLANG", c)) for c in deal(r, K["length"][t][str(s)], n) if c != "UOPLYST")
        blank = set(r.sample(kids, n - len(lengths)))
        order = sorted((q for q in kids if q not in blank), key=lambda q: (out.get(q, 3500) + noise[q].gauss(0, NOISE_LENGTH), q))
        long_ = dict(zip(order, lengths))
        return {q: (out.get(q), long_.get(q)) for q in kids}

    def score(self, q, g):
        """Apgar score, or None if it is not stated."""
        r, a = self.rng("score", q), K["apgar"]
        if r.random() < K["no_score"][0] / K["no_score"][1]:
            return None
        total = sum(a.values())
        early = sum(w for lo, hi, w in K["weeks"] if hi < 224), sum(w for lo, hi, w in K["weeks"] if 224 <= lo and hi < AT_TERM)
        times = [v for _, v in LOW_SCORE]
        mean = early[0] * times[0] + early[1] * times[1] + (1 - sum(early)) * times[2]
        more = step(LOW_SCORE, g or 280) / mean
        low = {k: a[k] / total * more for k in ("1 to 3", "4 to 6")}
        rest = (1 - sum(low.values())) / (a["7 to 9"] + a["10"])
        return r.choice(SCORES[r.choices(list(a), weights=[low["1 to 3"], low["4 to 6"], a["7 to 9"] * rest, a["10"] * rest])[0]])

    # ----- the mother
    def smokes(self, y, q, m):
        r = self.rng("smoking", m)
        u, kind, often = r.random(), r.random(), r.random()
        if self.rng("smoking not stated", q).random() < K["smoking"]["not stated"] / sum(K["smoking"].values()):
            return "99"
        s = smokers(y)
        if u < s:
            heavy = K["smoking"]["over 20 a day"] / (K["smoking"]["over 20 a day"] + K["smoking"]["1 to 20 a day"])
            return "23" if kind < heavy else A_DAY[0][0] if often < A_DAY[0][1] else A_DAY[1][0] if often < A_DAY[0][1] + A_DAY[1][1] else A_DAY[2][0]
        if u < s + K["smoking"]["stopped"] / sum(K["smoking"].values()):
            return STOPPED[0][0] if often < STOPPED[0][1] else STOPPED[1][0]
        return "00"

    def bmi(self, q, m, first):
        """One value for a mother, moved by less than 1 at a later birth; None if it is not stated."""
        r = self.rng("bmi", m)
        t = {k: v for k, v in K["bmi"].items() if k != "not stated"}
        kind, v, w = r.choices(list(t), weights=list(t.values()))[0], r.random(), r.random()
        x = {"under 18.5": 18.4 - 2.4 * v * w, "18.5 to 24.9": 18.5 + 3.2 * (v + w), "25 to 29.9": 25 + 4.9 * min(v, w) * 1.3, "30 to 34.9": 30 + 4.9 * min(v, w) * 1.3, "35 and more": 35 + min(18.0, -3.5 * math.log(1 - v))}[kind]
        x = min(x, {"25 to 29.9": 29.9, "30 to 34.9": 34.9}.get(kind, x))
        r = self.rng("bmi", m, q)
        if not first:
            x += r.uniform(-0.95, 0.95)
        return None if r.random() < K["bmi"]["not stated"] / sum(K["bmi"].values()) else f"{x:.1f}"

    def run(self, files, big):
        P, region = self.P, {k: v[2] for k, v in self.G.C["kom"].items()}
        cells, met, order = defaultdict(list), set(), Counter()
        for d, q, s, m, f in self.children:
            cells[int(text(d)[:4]), s].append(q)
        of = {q: (d, m) for d, q, s, m, f in self.children}
        days, size = {}, {}
        for (y, s), kids in sorted(cells.items()):
            low = sum(b[2] for b in K["weeks"] if b[1] < AT_TERM)
            known = sum("DP073" in self.early.get(q, ()) for q in kids)          # they take their places among those born early
            fewer = max(0.0, low * len(kids) - known) / (low * max(1, len(kids) - known))
            for q in kids:
                days[q] = self.days(*[of[q][0], q, of[q][1]], fewer)
            size.update(self.measures(y, s, kids, days))
        rows = defaultdict(list)
        for d, q, s, m, f in self.children:
            y, day = int(text(d)[:4]), text(d)
            older = {x for x in P.births[m] if x <= d}
            g, (w, l), a, b = days[q], size[q], self.score(q, days[q]), self.bmi(q, m, m not in met)
            met.add(m)
            age = lambda p: int(day[:4]) - int(text(self.born[p])[:4]) - (day[5:] < text(self.born[p])[5:])
            kom, blank = P.kom(m, d), lambda v, code: code if v is None else v
            gone = P.dead.get(q)
            lived = gone - d if gone is not None and gone - d <= 364 else None
            if y <= LAST:
                c, bed = self.delivery.get((m, d), ("", ""))
                rows[f"MFR{y}"].append([q, m, f, day, y, "MK"[s - 1], age(m), age(f) if f else "", kom, str(len(older)), blank(w, ""), blank(l, ""), blank(g, ""), blank(a, 99), self.smokes(y, q, m), blank(b, ""),
                                        c, "1" if c[:4] == "DO82" else "", "1" if q in self.outside else "", self.child_days.get(q, ""), bed, text(gone) if lived is not None else "", blank(lived, "")])
            else:
                rows[f"MFR_NYFOEDTE{self.G.Y1}"].append([q, m, f, day, text(self.born[m]), text(self.born[f]) if f else "", y, "MK"[s - 1], age(m), age(f) if f else "", kom, str(1000 + int(region[str(int(kom))])), str(len(older)),
                                                         blank(g, ""), g // 7 if g else "", blank(w, -1), blank(l, -1), blank(a, -1), blank(b, "-1.0"), 1, 1, 1, 1, 1, blank(lived, "")])
        for name, t in sorted(rows.items()):
            with open(os.path.join(self.G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
                o = csv.writer(fh, lineterminator="\n")
                o.writerow(COLS[name.rstrip("0123456789")])
                o.writerows(sorted(t, key=lambda r: r[0]))
            big[name] = len(t)


def after(G, files, big, seed):
    """The registers, made once LPR_ADM is on disk."""
    d = Draw(G, files, seed)
    d.run(files, big)
    print("   births:", f"{sum(v for k, v in big.items() if k.startswith('MFR')):,} rows;", "; ".join(f"{k} {v:,}" for k, v in sorted(d.count.items())), flush=True)
    return d


# ---------- what must hold ----------
def checks(G, files, big):
    """What must hold in the finished files, and between them, FTBARN, DOD and LPR_ADM; read back from disk. The run stops if something does not."""
    d = Draw(G, files, 0)                                   # read only: the births, and what LPR_ADM says of them
    P, seen, last = d.P, set(), {}
    child = {q: (day, "MK"[s - 1], m, f) for day, q, s, m, f in d.children}
    assert all(v in _LIST[reg] for reg in SCHEMA for v in COLS[reg]), "births: a name that is not in Statistics Denmark's list"
    names = [f"MFR{y}" for y in range(FIRST, LAST + 1)] + [f"MFR_NYFOEDTE{G.Y1}"]
    assert sorted(n for n in big if n.rstrip("0123456789") in SCHEMA) == sorted(names), "births: a file is missing or too many"
    size = defaultdict(list)
    for name in names:
        reg = name.rstrip("0123456789")
        new = reg == "MFR_NYFOEDTE"
        with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) == big[name] and list(rows[0]) == COLS[reg], f"{name}: rows or columns"
        for r in sorted(rows, key=lambda r: r["FOEDSELSDATO_BARN" if new else "FOEDSELSDATO"]):
            q, m, f, day, g, a = [r[k] for k in (("PNR_BARN", "PNR_MOR", "PNR_FAR", "FOEDSELSDATO_BARN", "GESTATIONSALDER", "APGARSCORE") if new else ("CPR_BARN", "CPR_MODER", "CPR_FADER", "FOEDSELSDATO", "GESTATIONSALDER_DAGE", "APGARSCORE_EFTER5MINUTTER"))]
            what, day = f"{name}, child {q}", number(day)
            assert q not in seen and (day, r["KOEN_BARN"], m, f) == child[q], f"{what}: not the child of FTBARN, or twice"
            seen.add(q)
            assert P.sex.get(m, 2) == 2 and P.sex.get(f, 1) == 1 and int(r["ALDER_MOR" if new else "ALDER_MODER"]) >= 13, f"{what}: the parents"
            assert int(r["FOEDSELSAAR"]) == int(text(day)[:4]) and (new or name.endswith(r["FOEDSELSAAR"])), f"{what}: the year"
            older = [x for x in P.births[m] if x < day]
            assert int(r["PARITET"]) == len(older) + 1, f"{what}: PARITET"
            g = int(g) if g else None
            assert g is None or SHORTEST <= g <= min(LONGEST, day - max(older, default=0) - ROOM), f"{what}: {g} days of pregnancy"
            w, l = (int(r[k]) if r[k] not in ("", "-1") else None for k in ("VAEGT_BARN", "LAENGDE_BARN"))
            size[int(r["FOEDSELSAAR"]), r["KOEN_BARN"]].append((w, l, "DP071" in d.early.get(q, ())))
            assert (w is None or 500 <= w <= 6300) and (l is None or 28 <= l <= 61) and int(a) in (*range(1, 11), -1 if new else 99), f"{what}: weight, length or Apgar score"
            b = r["BMI_MOR" if new else "BMI_MODER"]
            if b not in ("", "-1.0"):
                assert 15 <= float(b) <= 55 and abs(float(b) - last.get(m, float(b))) < 2.05, f"{what}: the mother's BMI"
                last[m] = float(b)
            if new:
                assert r["GESTATIONSALDERUGER"] == ("" if g is None else str(g // 7)), f"{what}: weeks"
                assert not any(day - x <= 1 for x in older), f"{what}: a twin, but BARNSNUMMERIFOEDSLEN and its kin say 1"
                continue
            c, bed = d.delivery.get((m, day), ("", ""))
            assert (r["FOEDSELSDIAGNOSE_MODER"], r["SENGEDAGE_BEREGNET_MODER"], r["MARKOER_KEJSERSNIT"]) == (c, str(bed), "1" if c[:4] == "DO82" else ""), f"{what}: the delivery"
            assert (r["MARKOER_HJEMMEFOEDSEL_BEREGNET"] == "1") == (q in d.outside) and (q not in d.outside or c == ""), f"{what}: born at home and in hospital"
            assert r["RYGERSTATUS_MODER"] in ("00", "10", "11", "20", "21", "22", "23", "99"), f"{what}: smoking"
            early = d.early.get(q, ())
            assert "DP073" not in early or g is None or g < AT_TERM, f"{what}: born early in LPR_ADM, not here"
            assert "DP071" not in early or w is None or w < 2500, f"{what}: light in LPR_ADM, not here"
            assert g is None or not any(0 < day - x <= 260 and (g - (day - x) < begins(k) or k == "DO470" and g - (day - x) >= AT_TERM) for x, k in d.contacts.get(m, ())), f"{what}: a contact for the pregnancy at another time than its diagnosis says"
            gone = P.dead.get(q, 10 ** 7)
            assert (r["DOEDSDATO_BARN"], r["ALDERVEDDOED_DAGE_BARN"]) == ((text(gone), str(gone - day)) if gone - day <= 364 else ("", "")), f"{what}: the death"
    assert len(seen) == len(child), f"births: {len(child) - len(seen)} children are missing"
    for (y, s), v in size.items():                          # every published class, within one child, but for those that LPR_ADM calls light
        moved = sum(x for *_, x in v)
        for table, k, dim in (("weight", 0, "FODVAGT"), ("length", 1, "FODLANG")):
            share = K[table][str(min(y, LAST))]["1" if s == "M" else "2"]
            for c, n in share.items():
                low, high = (None, None) if c == "UOPLYST" else inside(dim, c)
                got = sum(x[k] is None if low is None else x[k] is not None and low <= x[k] <= high for x in v)
                assert abs(got - n / sum(share.values()) * len(v)) <= 1.001 + (moved if k == 0 else 0), f"{y}, {s}: {got} children in class {c} of {table}, published {n / sum(share.values()) * len(v):.1f}"
    print(f"   births: {len(seen):,} children checked", flush=True)
