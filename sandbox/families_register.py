"""Families and children: the fertility database (FTDB), the income of families (FAIK), children in day care (DAGI) and children placed in care (BUA).

FTDB2012, children and their parents. NOTHING IS DRAWN. Everybody born by 31 December 2012 who is in FTBARN, that is, everybody ever in BEF with a mother or a father. The real register was closed with that file,
so nothing later is in it: a death after 2012 is not in MDOED. Twins (ANTAL) are children of one mother born on one day or the day after, Statistics Denmark's own rule.

FAIK, one row for each family (FAMILIE_ID) living here on 31 December. NOTHING IS DRAWN. The page of each column names the column of IND that is added up over everybody in the family, children under 25 at home
included. The columns that are no sums:
- FAMHOEJSTUDDA: the education of one grown-up, by the rule on its page: first the highest main group (20 and 25 count the same), then the most months of schooling, then the latest. The code is the four-digit group
  of the older classification (AFSP1E), from our copy of the education register. 0 not known, 9999 no grown-up. Text; a number in the file of 2015 (NUMBER_IN), because the code of three papers makes a number of it in every
  other year and stacks the years.
- FAMSOCIOGRUP_13: SOCIO13 of the grown-up with the highest personal income without income from wealth; the one with PLADS 1 if both have the same (STYLISED). 999 no grown-up.
- FAMBOLIGFORM: 1 if the home is the owner's (homes_register.py; the same state is UDLEJNINGSFORHOLD in BOL) and FAMLEJEV_EGEN_BOLIG is above 0, else 2: both halves of the rule on its page.
- FAMBOLIGTYPE: the kind of house of the address. No farmhouses (1): they are in 2. Institutions are 7, as BOLIGTYPE 4 in BOL (shared households have ENHEDSANVENDELSE 160); a holiday home that somebody lives in is 6, other dwellings.
- FAMANTALFSKATTEPLIGTIGE: grown-ups of the family, 18 or over and not a child at home. STYLISED: everybody is fully taxable.
- FAMTYPE from FAMILIE_TYPE and sex. No couples of the same sex, no registered partnerships.

DAGI, children of 0 to 13 in day care on 1 October, 2008 to 2014 (the register ends there). Random stream 32.
- The chance of each kind of care: children of that age in it over children of that age, in the country in that year (StatBank PAS11 over FOLK1A), times a factor for the municipality, kind and age group (0 to 2, 3 to 5, 6 to 9,
  10 to 13) from the municipalities of 2009, 2010, 2012 and 2013 together. If the chances of a municipality add up to more than 1 they are made smaller in proportion. The home is that of 1 October, not of 31 December.
- STYLISED: one random number for each child, kept for all years, with the kinds in a fixed order (ORDER), so that a child stays where it is until its age moves it on. Brothers and sisters are drawn apart.
- STYLISED: DKOM, the municipality that runs the place, is the municipality of the home. Institutions are made up: as many in a municipality as the published number of children for each (PAS22) gives, nearly always one, so an
  institution here is "the kindergarten of the municipality". Its number stays the same over the years. Empty for family day care (201).
- Nothing but age and municipality is read: not the parents' work, pay or education, although in Denmark they matter.
- Not here: 200 private childminding, 227 and 305, full-day schools (no code), 225 school care at free schools (PAS11 does not name it; its children are in 224), children over 13.

BUA2015, children and young people placed outside their home, every spell of those in care at some time from 31 December 2007 to 31 December 2015. Random stream 33.
- How many: children in care on 31 December by sex and single year of age (BU03B, over the people of that age). New placements each year by sex and age group (ANBIVS4, which begins in 2011; its first year is used for the years before)
  give the chance that a placement ends, the same for all children of a sex and age group; what is then missing to the published number of the next age is placed anew. At 18 a placement ends or goes on as aftercare (PGF 150); nobody
  begins after 18; it ends on the 23rd birthday at the latest, and with death.
- Who: age and sex only. Never the parents, their work or anything that happens to the child. In Denmark these are strongly linked.
- PGF: by age group from the children in care (BU03B), drawn when the placement begins and kept until 18.
- STSTED: every year the published total of each kind of place (BU02B) is laid over the age groups by the pattern of place by age in 2009, 2010, 2012, 2013 and 2015. A child changes the kind of place only as often as the shares
  force it to (STYLISED: the real number of changes is not published). From 2012 the kinds 110 and 120 are 115, as in the table, from 1 January.
  800 begins in 2004 and 230 in 2006, and nobody is placed there from 2010 on, when both ended (the page of STSTED); children who were there may stay, as in the table.
- STYLISED: a placement that begins and ends in one calendar year does not occur; days are drawn at random inside the year; children in care at the end of 2007 began at an age that fits steady chances, and lived in one kind of place until then,
  or in two if the later one did not exist yet or they were too young for it; own room, boarding school and ship project (500, 600, 700) only from the 12th birthday on.
- Left out on purpose: youth sanction, imprisonment and remand in care (PGF 130, 160, 170; 1 in 100 of those in care), because no placement here is linked to a criminal case. So these children are missing
  and not given another code; and the one person of the full version with a youth sanction in KRAF (AFG_AFGTYP3 118, in 2010) is not in BUA because of it.
- BEF keeps the child at home with the parents, although it is in care.

One value each, and in the files because it is documented: MADOPT in FTDB (1, nobody is adopted) and FAMRESTINDK_13 in FAIK (0, because RESUINK_13 is).
Not here, although in the real registers. FTDB: FTDB_LBNR, FODTDK, ARBOERN, INDDTO and the sources (no content here). FAIK: FAMKONTANTHJAELP_13 (KONTHJ lacks the tax-free
part), FAMBRUTTOINDK, housing and child benefit, the green cheque, maintenance and other parts IND does not have. DAGI: PCTKOM and PCTYD (coverage of the real register; here nobody is missing). BUA: ADMKOM, FMYN_ID, UDSTED, preventive help (PGF from 200 on).
In all of them VERSION, CPRTYPE and CPRTJEK."""
import csv, datetime, json, os, random
from collections import Counter, defaultdict

import children_register as CHI
import homes_register as HOM

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "families.json"), encoding="utf-8"))
_DST = json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]
OPEN = HOM.OPEN
CLOSED = {reg: int(_DST[reg]["last"][:4]) for reg in ("FTDB", "DAGI", "BUA")}       # the last year of the registers that have ended
FTDB, BUA = f"FTDB{CLOSED['FTDB']}", f"BUA{CLOSED['BUA']}"
TO_2012, TO_2009 = (None, 2012), (None, 2009)


def label(reg, v):
    text = next(x[1] for x in _DST[reg]["variables"] if x[0] == v)
    return text if text.lower() != "ingen label" else K["labels"][v]                # where the list says "Ingen label", the name on the variable's page


SUMS = [   # (variable, the variable of IND that is added up over the family, years)
    ("FAMLOENMV_13", "LOENMV_13"), ("FAMVIRKOVERSKUD_13", "NETOVSKUD_13"), ("FAMERHVERVSINDK_13", "ERHVERVSINDK_13"), ("FAMOFF_OVERFORSEL_13", "OFF_OVERFORSEL_13"), ("FAMDAGPENGE_KONTANT_13", "DAGPENGE_KONTANT_13"),
    ("FAMOFFPENS_EFTLON_13", "OFFPENS_EFTERLON_13"), ("FAMOVRIG_OVERFORSEL_13", "OVRIG_OVERFORSEL_13"), ("FAMPRIVAT_PENSION_13", "PRIVAT_PENSION_13"), ("FAMFORMUEINDK_BRUTTO", "FORMUEINDK_BRUTTO"),
    ("FAMINDKOMSTIALT_13", "PERINDKIALT_13"), ("FAMLEJEV_EGEN_BOLIG", "LEJEV_EGEN_BOLIG"), ("FAMRENTEUDGIFTER_13", "RENTUDGPR"), ("FAMSKATMVIALT_13", "SKATMVIALT_13"), ("FAMDISPONIBEL_13", "DISPON_13"),
    ("FAMFORMUEAKTIVER", "QAKTIVF_NY05"), ("FAMGAELDIALT", "QPASSIVN"), ("FAMFORMREST_NY05", "FORMREST_NY05"), ("FAMEJENDOMSVURDERING", "EJENDOMSVURDERING"), ("FAMEFTERLOEN", "EFTLOEN"), ("FAMSU", "STIP"),
    ("FAMARBEJDSLOESP", "ARBLHU"), ("FAMANDENPENSION", "QANDPENS"), ("FAMPENSTJENESTE", "QTJPENS"), ("FAMPENSIONATP", "QTILPENS"), ("FAMRENTEINDK_13", "QRENTIND"), ("FAMSKATPLIGTINDK", "QSPLINDK"), ("FAMARBMABIDRAG", "SLUTBID"),
    ("FAMSYG_BARSEL_13", "ADAGP + BDAGP"),
    ("FAMDISPONIBEL", "DISPON_NY", TO_2012), ("FAMLOENMV", "LOENMV", TO_2012), ("FAMOVERFOERINDK", "OVERFORSINDK", TO_2012), ("FAMFORMUEINDK", "FORMUEINDK_NY", TO_2012), ("FAMRENTEUDGIFTER", "QRENTUD2", TO_2012),
    ("FAMPENSIONIALT", "QPENSIALT", TO_2012), ("FAMINDKOMSTIALT", "PERINDKIALT", TO_2012), ("FAMERHVERVSINDK", "ERHVERVSINDK", TO_2012), ("FAMANDOVERFORSEL", "ANDOVERFORSEL", TO_2012),
    ("FAMVIRKOVERSKUD", "NETOVSKUD", TO_2009), ("FAMKONTANTHJAELP", "KONTHJ", TO_2009), ("FAMPENSOFFENTLIG", "QPENSNY", TO_2009),
]
SCALE = "0.5 + 0.5 for each person over 14 + 0.3 for each person under 15, rounded to whole kroner."
SCHEMA = {
    "FTDB": ("Fertilitetsdatabasen børn", f"Children and their parents, the closed fertility database: one row per person born by 31 December {CLOSED['FTDB']} who has a mother or a father in BEF. One file. FTBARN is the register that came after it", FTDB, [(v, label("FTDB", v), n) for v, n in [
        ("PNRB", "The child. Several papers call it PNR; Statistics Denmark's list has PNRB."),
        ("PNRM", "The mother: MOR_ID in BEF. For many adults she is in no other file, because she died before 2008."),
        ("PNRF", "The father: FAR_ID in BEF, with the same gaps; empty when no father is registered."),
        ("KQN", "Sex of the child, text: \"1\" boy, \"2\" girl."),
        ("FODTDATO", "Date of birth of the child. Do not study the time between births: one in seven of a mother's successive births in BEF of version 1.0 is 2 to 200 days after the last."),
        ("FOEDDATM", "Year of birth of the mother; empty if she is in no BEF file."),
        ("FOEDDATF", "Year of birth of the father; empty if he is in no BEF file."),
        ("FREGKO", "Where the birth was registered: FOEDREG_KODE in BEF, with its simplifications (a municipality and not a parish)."),
        ("ANTAL", "Text of two characters: 00 single birth, 21 and 22 twins (23 to 25 triplets), 99 born before 1973 or outside Denmark. No multiple births are simulated: the few pairs (born on one day or the day after) are accidents of the starting population, and none is born from 2008 on. Learn nothing about twins from them."),
        ("MDOED", f"Text of one character: 2 died in the first week, 3 in weeks 2 to 4, 4 in months 1 to 11, 6 later, 5 no death by the end of {CLOSED['FTDB']}. 1 (stillborn) does not occur. Children who died before 2008, or in the calendar year they were born in, are not here."),
        ("MADOPT", "1, not adopted. There is one value here, so it cannot be analysed: nobody is adopted. The real register also has 2, adopted, and 9, not known (0.85 in 100 children). Text of one character, as in papers' code; the list of codes writes 01."),
    ]]),
    "FAIK": ("Familieindkomster", "Income and wealth of families: one row per family living in the sandbox on 31 December, amounts in whole kroner", "FAIK200812 ... FAIK202512", [("FAMILIE_ID", label("FAIK", "FAMILIE_ID"), "The family, as in BEF.")] + [
        (v, label("FAIK", v), f"{i} in IND, added up over everybody in the family with a row there, children at home included." + (" Up to 2012 only." if y == [TO_2012] else " In 2008 and 2009 only." if y else ""), *y) for v, i, *y in SUMS] + [
        ("FAMAEKVIVADISP_13", label("FAIK", "FAMAEKVIVADISP_13"), "Disposable income by size of the family: FAMDISPONIBEL_13 divided by " + SCALE),
        ("FAMAEKVIVADISP", label("FAIK", "FAMAEKVIVADISP"), "The older one, up to 2012 only: FAMDISPONIBEL divided by " + SCALE, TO_2012),
        ("FAMSOCIOGRUP_13", label("FAIK", "FAMSOCIOGRUP_13"), "SOCIO13 in AKM of the grown-up with the highest personal income without income from wealth; 999 if there is no grown-up."),
        ("FAMANTALFSKATTEPLIGTIGE", label("FAIK", "FAMANTALFSKATTEPLIGTIGE"), "Grown-ups in the family: 0, 1 or 2. Children at home do not count, and a child under 18 living alone is a family with 0. STYLISED: everybody is fully taxable, so nobody has fewer than FAMILIE_TYPE says."),
        ("FAMHOEJSTUDDA", label("FAIK", "FAMHOEJSTUDDA"), "Group of the highest education of the grown-ups, four digits of the older classification: 1003 school, 2015 upper secondary, 35xx vocational, 40xx to 65xx higher, 70xx PhD; 0 not known, 9999 no grown-up. It is not HFAUDD. Text, but a number in the file of 2015."),
        ("FAMBOLIGFORM", label("FAIK", "FAMBOLIGFORM"), "1 the family owns its home, 2 it does not. 1 if somebody there has real estate in at least half of the years (UDLEJNINGSFORHOLD 2 in BOL) and FAMLEJEV_EGEN_BOLIG is above 0 this year. The second goes on and off in IND, so most changes are of families that did not move: not for studies of who becomes an owner."),
        ("FAMBOLIGTYPE", label("FAIK", "FAMBOLIGTYPE"), "Kind of house: 2 detached house (farmhouses, 1, are in it), 3 terraced or semi-detached, 4 flat, 5 student hostel, 6 holiday home somebody lives in, 7 institution. As ENHEDSANVENDELSE in BOL."),
        ("FAMTYPE", label("FAIK", "FAMTYPE"), "1 married couple, 3 couple with a joint child, 4 other couple, 6 single man, 7 single woman (also a boy or girl under 18 who lives without parents)."),
        ("FAMRESTINDK_13", label("FAIK", "FAMRESTINDK_13"), "Other personal income of the family: FAMINDKOMSTIALT_13 less earnings, public transfers, private pensions and gross income from wealth, as documented. 0: one value here, so it cannot be analysed, because RESUINK_13 in IND is 0 for everybody. The real one holds maintenance, child support, royalties, fees and other income in no other group."),
    ]),
    "DAGI": ("Daginstitutioner", "Children in day care: one row per child of 0 to 13 in care on 1 October. The register ends in 2014", "DAGI2008 ... DAGI2014", [(v, label("DAGI", v), n) for v, n in [
        ("PNR", "The child. Nobody has two rows; in the real files some do."),
        ("YDELSE", "Kind of care: 201 family day care, 151 nursery, 152 kindergarten, 154 mixed ages, 153 after-school home, 224 school care, 226 club, 264 playgroup. A number here; papers' code treats it as either. It follows age and municipality, never the parents' work or income. Where 224 and 225 (free schools) are apart in the real file, all are 224."),
        ("TALDER", "Age of the child on 1 October."),
        ("DKOM", "Municipality that runs the place. STYLISED: the municipality the child lives in on 1 October."),
        ("INSTNRBP", "Institution, five digits, made up; empty for family day care. Nearly always one for each kind in a municipality, so do not study differences between institutions."),
    ]]),
    "BUA": ("Børn og unge anbragte", f"Children and young people placed outside their home: one row per spell, one file up to {CLOSED['BUA']}. Drawn from age and sex only", BUA, [(v, label("BUA", v), n) for v, n in [
        ("PNR", "The child. No link to the parents, their work or income, crime or health is drawn, although in Denmark there is."),
        ("SAG_VFRA", "First day of the spell. A new row begins when the legal ground or the kind of place changes."),
        ("SAG_VTIL", f"Last day of the spell; 9999-12-31 if it goes on at the end of {CLOSED['BUA']}. Ends with death."),
        ("PGF", "Legal ground, text: 110 with consent, 120 without, 180 decision of the chairman (from 2010), 199 not stated, 150 aftercare from 18. 130, 160 and 170, which follow a criminal case, are left out, and so are those children."),
        ("STSTED", "Kind of place, text: 110 to 142 and 180 to 182 foster families, 210 to 250 residential institutions, 400 social-pedagogical community, 500 boarding school, 600 own room, 700 ship project, 800 municipal facility, 999 not stated."),
    ]]),
}
TEXT = {"PNRB", "PNRM", "PNRF", "KQN", "FREGKO", "ANTAL", "MDOED", "MADOPT", "FAMHOEJSTUDDA", "PGF", "STSTED"}
DATES = {"FODTDATO", "SAG_VFRA", "SAG_VTIL"}
NUMBER_IN = {"FAIK201512": ["FAMHOEJSTUDDA"]}            # text in the other years: 0c_Familydata.sas:856-897 (andersen2024restat), familiedata.sas:844-885 (crawley2023, faccini2026)

HOUSE = {"125": 2, "130": 3, "140": 4, "150": 5, "565": 6, "160": 7}              # kind of house of an address -> FAMBOLIGTYPE
ORDER = ("154", "152", "151", "201", "264", "224", "153", "226")           # STYLISED: the kinds of care in the order one random number runs through
CARE_AGES = [(0, 2), (3, 5), (6, 9), (10, 13)]                             # the age groups of families.json: day care, places, new placements
PLACED_AGES = [(0, 5), (6, 11), (12, 14), (15, 17), (18, 22)]
NEW_AGES = {"0005": (0, 5), "0611": (6, 11), "1217": (12, 17)}
GROWN = {"500", "600", "700"}                                              # STYLISED: places for those of 12 and over
NOW = {"110": "115", "120": "115"}                                         # one code took over from two
OPENS, NO_NEW = {"800": datetime.date(2004, 1, 1), "230": datetime.date(2006, 1, 1)}, datetime.date(2010, 1, 1)          # kinds of place that came late; both ended in 2010: no new child from then on
DAY = datetime.timedelta(days=1)


def group(age, groups):
    return next(k for k, (lo, hi) in enumerate(groups) if lo <= age <= hi)


def age_on(born, day):
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def birthday(born, age):
    try:
        return born.replace(year=born.year + age)
    except ValueError:                                                     # 29 February: 1 March
        return datetime.date(born.year + age, 3, 1)


# ---------- FTDB ----------
def fertility(G, files):
    last = f"{CLOSED['FTDB']}-12-31"
    born, reg, abroad = {}, {}, set()
    for rows in CHI.population(G, files):
        for r in rows:
            if r[0] not in born:
                born[r[0]], reg[r[0]] = r[1], r[25]
                if r[18] == 2:
                    abroad.add(r[0])
    died = {q: d for q, d in files[f"DOD{G.Y1}"] if d <= last}
    kids = [r for r in files[CHI.CHILDREN] if r[1] <= last]
    turn, by_mother = {}, defaultdict(list)
    for q, d, _, mor, _ in kids:
        if mor and d >= "1973" and q not in abroad:
            by_mother[mor].append((datetime.date.fromisoformat(d), q))
    for L in by_mother.values():
        births = []
        for d, q in sorted(L):
            if births and d - births[-1][-1][0] <= DAY:
                births[-1].append((d, q))
            else:
                births.append([(d, q)])
        for b in births:
            if len(b) > 1:
                first = {2: 21, 3: 23, 4: 26}[len(b)]
                turn.update((q, str(first + i)) for i, q in enumerate(sorted(q for _, q in b)))

    def fate(q, d):
        if q not in died:
            return "5"
        n = (datetime.date.fromisoformat(died[q]) - datetime.date.fromisoformat(d)).days
        return "2" if n < 7 else "3" if n < 28 else "4" if died[q] < birthday(datetime.date.fromisoformat(d), 1).isoformat() else "6"
    year = lambda q: int(born[q][:4]) if q in born else ""
    files[FTDB] = [[q, mor, far, str(sex), d, year(mor), year(far), reg[q], "99" if d < "1973" or q in abroad else turn.get(q, "00"), fate(q, d), "1"] for q, d, sex, mor, far in kids]


# ---------- FAIK ----------
def columns(G, reg, y):
    return [v[0] for v in G.SCHEMA[reg][3] if G.in_file(v, y)]


def incomes(G, files, y):
    """The rows of one year."""
    at = {c: i for i, c in enumerate(columns(G, "IND", y))}
    sums = [[at[c] for c in s[1].split(" + ")] for s in SUMS if len(s) < 3 or y <= s[2][1]]
    disp, lejev = [s[0] for s in SUMS].index("FAMDISPONIBEL_13"), [s[0] for s in SUMS].index("FAMLEJEV_EGEN_BOLIG")
    own = [at[c] for c in ("ERHVERVSINDK_13", "OFF_OVERFORSEL_13", "PRIVAT_PENSION_13", "RESUINK_13")]
    ind, status, school = {r[0]: r for r in files[f"IND{y}12"]}, {r[0]: r[1] for r in files[f"AKM{y}12"]}, {r[0]: (r[1], r[2]) for r in files[f"UDDA{y}09"]}
    homes, stays, end = HOM.T["homes"], HOM.T["at"], datetime.date(y, 12, 31)
    family = defaultdict(list)
    for r in files[f"BEF{y}12"]:
        family[r[9]].append(r)

    def level(q):
        """Main group, months, day: the order in which Statistics Denmark picks the highest education."""
        code, day = school[q]
        m, months = K["education"][str(code)]
        return {"25": "20"}.get(m[:2], m[:2]), months, day, m
    out = []
    for f in sorted(family):
        ms = family[f]
        one = next(r for r in ms if r[11] == 1)
        adults = [r for r in ms if r[11] <= 2 and r[2] >= 18]
        rows = [ind[r[0]] for r in ms if r[0] in ind]
        s = [sum(x[c] for x in rows for c in cs) for cs in sums]
        weight = 0.5 + 0.5 * sum(r[2] > 14 for r in ms) + 0.3 * sum(r[2] < 15 for r in ms)
        eq = round(s[disp] / weight)
        top = max(adults, key=lambda r: (sum(ind[r[0]][c] for c in own), r[11] == 1), default=None)
        best = max((level(r[0]) for r in adults if r[0] in school), default=None)
        home = homes[HOM.on(stays[one[0]], end)]
        out.append([f, *s, eq, *([eq] if y <= TO_2012[1] else []), status[top[0]] if top else 999, len(adults), best[3] if best else "0" if adults else "9999",
                    1 if home.tenure == "owner" and s[lejev] > 0 else 2, HOUSE[home.address.use], {1: 1, 7: 1, 3: 3, 4: 4}.get(one[10], 5 + one[3]), 0])
    return out


def check_incomes(G, files, y, rows):
    """What must hold in the rows of one year; the run stops if one fails. FAIK is written year by year and not kept, so it is looked at before it is written."""
    name, head = f"FAIK{y}12", columns(G, "FAIK", y)
    k, i = {c: n for n, c in enumerate(head)}, {c: n for n, c in enumerate(columns(G, "IND", y))}
    bef, size, grown = files[f"BEF{y}12"], Counter(), Counter()
    for r in bef:
        size[r[9]] += 1
        grown[r[9]] += r[11] <= 2 and r[2] >= 18
    assert all(len(r) == len(head) for r in rows) and [r[0] for r in rows] == sorted(size), f"{name}: not one row for each family of BEF"
    for s in SUMS:
        if s[0] in k:
            assert sum(r[k[s[0]]] for r in rows) == sum(x[i[c]] for x in files[f"IND{y}12"] for c in s[1].split(" + ")), f"{name}: {s[0]} does not add up to IND"
    g = lambda r, *cs: sum(r[k[c]] for c in cs)
    for r in rows:
        assert g(r, "FAMERHVERVSINDK_13") == g(r, "FAMLOENMV_13", "FAMVIRKOVERSKUD_13") and g(r, "FAMOFF_OVERFORSEL_13") == g(r, "FAMDAGPENGE_KONTANT_13", "FAMOFFPENS_EFTLON_13", "FAMOVRIG_OVERFORSEL_13") \
            and g(r, "FAMPRIVAT_PENSION_13") == g(r, "FAMANDENPENSION", "FAMPENSTJENESTE", "FAMPENSIONATP") and g(r, "FAMFORMREST_NY05") == g(r, "FAMFORMUEAKTIVER") - g(r, "FAMGAELDIALT") \
            and g(r, "FAMINDKOMSTIALT_13") == g(r, "FAMERHVERVSINDK_13", "FAMOFF_OVERFORSEL_13", "FAMPRIVAT_PENSION_13", "FAMFORMUEINDK_BRUTTO", "FAMRESTINDK_13") \
            and g(r, "FAMDISPONIBEL_13") == g(r, "FAMINDKOMSTIALT_13", "FAMLEJEV_EGEN_BOLIG") - g(r, "FAMRENTEUDGIFTER_13", "FAMSKATMVIALT_13") and g(r, "FAMSYG_BARSEL_13") <= g(r, "FAMDAGPENGE_KONTANT_13"), f"{name}: the sums on the pages do not hold for {r[0]}"
        n = r[k["FAMANTALFSKATTEPLIGTIGE"]]
        assert n == grown[r[0]] and (n == 0) == (r[k["FAMHOEJSTUDDA"]] == "9999") == (r[k["FAMSOCIOGRUP_13"]] == 999) and (n < 2 or r[k["FAMTYPE"]] in (1, 3, 4)), f"{name}: grown-ups, education, status and kind of family disagree for {r[0]}"
        assert r[k["FAMBOLIGFORM"]] == 2 or r[k["FAMLEJEV_EGEN_BOLIG"]] > 0, f"{name}: an owner without an imputed rent"
        assert abs(r[k["FAMAEKVIVADISP_13"]]) <= abs(r[k["FAMDISPONIBEL_13"]]) and (size[r[0]] > 1 or r[k["FAMAEKVIVADISP_13"]] == r[k["FAMDISPONIBEL_13"]] or n == 0), f"{name}: the weights of the family are wrong"
    codes = {v[0] for v in K["education"].values()} | {"0", "9999"}
    assert {r[k["FAMHOEJSTUDDA"]] for r in rows} <= codes and {r[k["FAMBOLIGTYPE"]] for r in rows} <= set(HOUSE.values()) and {r[k["FAMTYPE"]] for r in rows} <= {1, 3, 4, 6, 7}, f"{name}: a code that does not exist"
    if f"BOL{y}12" in files:                                               # the census says the same of the home
        key = {(r[3], r[4]): r[0] for r in files[f"BEFADR{G.Y1 + 1}09"]}
        bol = {key[r[0], r[1]]: r for r in files[f"BOL{y}12"] if (r[0], r[1]) in key}
        house, form = {110: 1, 120: 2, 130: 3, 140: 4, 150: 5, 510: 6, 160: 7}, {r[0]: r for r in rows}
        for r in bef:
            if r[11] == 1:
                b, x = bol[r[26]], form[r[9]]
                assert house[b[6]] == x[k["FAMBOLIGTYPE"]] and (x[k["FAMBOLIGFORM"]] == 1) == (b[4] == 2 and x[k["FAMLEJEV_EGEN_BOLIG"]] > 0), f"{name}: the home of {r[9]} is another one in BOL"


# ---------- DAGI ----------
def chances(y, kom, age):
    """The kinds of care with their chances for a child of this age, in the order of ORDER."""
    of, g, out = K["care"][str(y)], group(age, CARE_AGES), []
    for c in ORDER:
        have, want = K["municipality"][kom][c][g]
        out.append(of.get(c, [0] * 14)[age] / K["children"][str(y)][age] * (have / want if want else 0))
    return [p / max(1, sum(out)) for p in out]


def day_care(G, files, rnd):
    base = rnd.getrandbits(64)
    homes, stays = HOM.T["homes"], HOM.T["at"]
    years = [y for y in range(G.Y0, min(G.Y1, CLOSED["DAGI"]) + 1) if str(y) in K["care"]]
    known, made, turn = {}, defaultdict(list), {}
    for p in sorted(G.ALL, key=lambda p: p.pnr):
        if years and years[0] - 14 <= p.born.year <= years[-1]:
            r = random.Random(f"{base}:{p.pnr}")                           # a stream for each child, so that one child's draws do not depend on another's
            u, turn[p.pnr] = r.random(), r.random()
            for y in years:
                day = datetime.date(y, 10, 1)
                age = age_on(p.born, day)
                if p.born <= day and age <= 13 and (p.died is None or p.died >= day):
                    kom = str(homes[HOM.on(stays[p.pnr], day)].kom)
                    if (y, kom, age) not in known:
                        known[y, kom, age] = chances(y, kom, age)
                    x = u
                    for c, chance in zip(ORDER, known[y, kom, age]):
                        x -= chance
                        if x < 0:
                            made[y].append([p.pnr, c, age, kom])
                            break
    count = Counter((c, kom) for y in years for _, c, _, kom in made[y] if c != "201")
    many = {k: max(1, round(n / len(years) / K["size"][k[0]])) for k, n in count.items()}
    numbers = iter(rnd.sample(range(10000, 99000), sum(many.values())))    # not 99901 to 99909, which stand for staff without an institution
    number = {k: [next(numbers) for _ in range(many[k])] for k in sorted(many)}
    type_of = {str(r[4]): r[4] for r in files[f"BEF{G.Y0}12"]}             # KOM as BEF has it
    for y in years:
        files[f"DAGI{y}"] = [[q, int(c), age, type_of[kom], number[c, kom][int(turn[q] * many[c, kom])] if c != "201" else ""] for q, c, age, kom in made[y]]


# ---------- BUA ----------
def spread(y):
    """The kinds of place for each age group in a year: the totals by place and by age are published, the pattern between them is that of other years."""
    rows = [sum(sum(s[a] for s in g.values()) for g in K["ground"][str(y)].values() for a in range(lo, hi + 1)) for lo, hi in PLACED_AGES]
    cols = K["place"][str(y)]
    m = {c: [0 if c in GROWN and hi < 12 else n for n, (_, hi) in zip(K["place_by_age"][c], PLACED_AGES)] for c in cols}
    for _ in range(50):
        for c in m:
            t = sum(m[c])
            m[c] = [x * cols[c] / t for x in m[c]] if t else m[c]
        t = [sum(m[c][g] for c in m) for g in range(len(rows))]
        m = {c: [x * n / s for x, n, s in zip(m[c], rows, t)] for c in m}
    return [{c: m[c][g] / rows[g] for c in m} for g in range(len(rows))]


def open_to(place, born, day):
    """Can a child be placed in this kind of place on the day?"""
    return (place not in OPENS or OPENS[place] <= day < NO_NEW) and (place not in GROWN or day >= birthday(born, 12))


def placements(G, files, rnd):
    base, last = rnd.getrandbits(64), min(G.Y1, CLOSED["BUA"])
    years = [y for y in range(G.Y0, last + 1) if str(y) in K["ground"]]
    pop = lambda y, s, a: sum(G.C["pop"][str(y + 1)][s][c][a] for c in "UGEF")            # on 31 December
    part = {(y, s): [sum(g[s][a] for g in K["ground"][str(y)].values()) / pop(y, s, a) for a in range(23)] for y in [years[0] - 1] + years for s in ("1", "2")}
    leave, begin = {}, {}                                                  # chances for a child who turns a in year y
    for y in years:
        new = K["new"][max(min(K["new"]), str(y))]
        for s in ("1", "2"):
            was, now = [0] + part[y - 1, s], part[y, s]
            for g, (lo, hi) in NEW_AGES.items():
                n = [pop(y, s, a) for a in range(lo, hi + 1)]
                before, after_ = sum(was[a] * k for a, k in zip(range(lo, hi + 1), n)), sum(now[a] * k for a, k in zip(range(lo, hi + 1), n))
                ends = min(1, max(0, 1 - (after_ - new[g][s]) / before))
                for a in range(lo, hi + 1):
                    leave[y, s, a] = max(ends, 1 - now[a] / was[a]) if was[a] else ends
                    begin[y, s, a] = max(0, now[a] - (1 - leave[y, s, a]) * was[a]) / (1 - was[a])
            for a in range(18, 23):
                leave[y, s, a] = max(0, 1 - now[a] / was[a])
    y0 = years[0]
    began = {}                                                             # for those in care before the first year: how likely each age at the start is, if the chances of the first year had always held
    for s in ("1", "2"):
        for a in range(18):
            w, still = {}, 1.0
            for b in range(a, -1, -1):
                w[b] = begin[y0, s, b] * still
                still *= 1 - leave[y0, s, b]
            began[s, a] = w if sum(w.values()) > 0 else {a: 1}
    places = {y: spread(y) for y in [y0 - 1] + years}
    grounds = {y: [{c: sum(sum(s[lo:hi + 1]) for s in g.values()) for c, g in K["ground"][str(y)].items() if c != "150"} for lo, hi in PLACED_AGES[:-1]] for y in places}
    out = []
    for p in sorted(G.ALL, key=lambda p: p.pnr):
        if not y0 - 1 - 22 <= p.born.year <= last:
            continue
        s, spells, now = str(p.sex), [], None                              # now: first day, ground, place

        def change(day, ground, place):
            """From this day on another ground or place."""
            nonlocal now
            if (ground, place) != (now[1], now[2]):
                if day > now[0]:
                    spells.append((now[0], day - DAY, now[1], now[2]))
                now = (max(day, now[0]), ground, place)
        some_day = lambda y, u: datetime.date(y, 1, 1) + int(u * (datetime.date(y + 1, 1, 1) - datetime.date(y, 1, 1)).days) * DAY
        r = random.Random(f"{base}:{p.pnr}")                               # one stream for each child, with the same number of draws a year
        d = [r.random() for _ in range(5)]
        a = y0 - 1 - p.born.year
        if a >= 0 and d[0] < part[y0 - 1, s][a]:
            b = HOM.pick(began[s, min(a, 17)], d[1])
            place = HOM.pick(places[y0 - 1][group(a, PLACED_AGES)], d[4])
            start = min(max(some_day(p.born.year + b, d[2]), p.born), birthday(p.born, 18) - DAY)
            ground = HOM.pick(grounds[y0 - 1][group(min(a, 17), PLACED_AGES)], d[3])
            now = (start, ground, place)
            if not open_to(place, p.born, start):                          # another kind of place first
                more = random.Random(f"{base}:{p.pnr}:before")
                first = {c: x for c, x in places[y0 - 1][group(start.year - p.born.year, PLACED_AGES)].items() if open_to(c, p.born, start) and c not in GROWN}
                now = (start, ground, HOM.pick(first, more.random()))
                least = max(start + DAY, OPENS.get(place, start), birthday(p.born, 12) if place in GROWN else start)
                last_ = max(least, datetime.date(y0 - 1, 12, 31) if a < 18 else birthday(p.born, 18) - DAY)
                then = least + int(more.random() * ((last_ - least).days + 1)) * DAY
                grown = a >= 18 and then >= birthday(p.born, 18)
                if grown:
                    change(birthday(p.born, 18), "150", now[2])
                change(then, "150" if grown else ground, place)
            if a >= 18:
                change(birthday(p.born, 18), "150", place)
        for y in years:
            a, d = y - p.born.year, [r.random() for _ in range(5)]
            if a < 0 or p.died is not None and p.died.year < y:
                continue
            if now is not None and now[2] not in places[y][group(min(a, 22), PLACED_AGES)] and now[2] in NOW:
                change(datetime.date(y, 1, 1), now[1], NOW[now[2]])
            if now is None:
                if a <= 17 and d[0] < begin[y, s, a]:
                    first = datetime.date(y, 1, 1) if p.born.year < y else p.born
                    start = first + int(d[1] * (datetime.date(y, 12, 31) - first).days + d[1]) * DAY
                    g = group(a, PLACED_AGES)
                    now = (start, HOM.pick(grounds[y][g], d[2]), HOM.pick({c: x for c, x in places[y][g].items() if open_to(c, p.born, start)}, d[3]))
            elif a == 23 or d[0] < leave[y, s, a]:
                stop = birthday(p.born, a) - DAY if a in (18, 23) else some_day(y, d[1])
                if stop >= now[0]:
                    spells.append((now[0], stop, now[1], now[2]))
                now = None
            else:
                was, will = Counter(), places[y][group(a, PLACED_AGES)]
                for c, x in places[y - 1][group(a - 1, PLACED_AGES)].items():
                    was[c if c in will else NOW.get(c, c)] += x
                place, then = now[2], birthday(p.born, 18) if a == 18 else max(some_day(y, d[1]), datetime.date(y, 1, 2))
                if d[2] >= min(1, will.get(place, 0) / was[place]):        # as few changes as the shares allow
                    others = {c: x - was[c] for c, x in will.items() if x > was[c] and open_to(c, p.born, datetime.date(y, 12, 31))}
                    place = HOM.pick(others, d[3]) if others else place
                    if place in GROWN:
                        then = max(then, birthday(p.born, 12))
                if a == 18 and not open_to(place, p.born, then):           # a new row begins at 18: not in a kind of place that has ended
                    place = HOM.pick({c: x for c, x in will.items() if open_to(c, p.born, then)}, d[4])
                change(then, "150" if a >= 18 else now[1], place)
        if now is not None:
            spells.append((now[0], None, now[1], now[2]))
        for start, stop, ground, place in spells:
            if p.died is not None and p.died <= datetime.date(last, 12, 31):
                if start > p.died:
                    continue
                stop = p.died if stop is None else min(stop, p.died)
            out.append([p.pnr, start.isoformat(), OPEN if stop is None else stop.isoformat(), ground, place])
    files[BUA] = out


# ---------- the registers ----------
def after(G, files, big, care, placed):
    """Everything, after the homes are there. FAIK is written year by year into the folder of the build, because all its years together are too much to keep."""
    fertility(G, files)
    day_care(G, files, care)
    placements(G, files, placed)
    for y in range(G.Y0, G.Y1 + 1):
        rows = incomes(G, files, y)
        check_incomes(G, files, y, rows)
        with open(os.path.join(G.OUT, f"FAIK{y}12.csv"), "w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(columns(G, "FAIK", y))
            w.writerows(rows)
        big[f"FAIK{y}12"] = len(rows)


def checks(G, files, big):
    """What must hold in the finished rows; the run stops if one fails."""
    for reg in SCHEMA:
        listed = {x[0]: x[2:4] for x in _DST[reg]["variables"] if len(x) == 4 and not x[0].isdigit()}     # our copy of the list has no years for the first variable of a register
        ys = [G.name_of(n)[1] for n in [*files, *big] if G.name_of(n)[0] == reg]
        for v in SCHEMA[reg][3]:
            first, last = listed[v[0]]
            assert not first or all(int(first[:4]) <= y <= int(last[:4]) for y in ys if G.in_file(v, y)), f"{reg}: {v[0]} has other years in Statistics Denmark's list"
    born, died = {p.pnr: p.born for p in G.ALL}, {p.pnr: p.died for p in G.ALL if p.died is not None}
    # FTDB says what FTBARN, BEF and DOD say
    kids, last = {r[0]: r for r in files[CHI.CHILDREN]}, f"{CLOSED['FTDB']}-12-31"
    rows = files[FTDB]
    assert [r[0] for r in rows] == sorted(q for q, r in kids.items() if r[1] <= last), f"{FTDB}: not one row for each child of FTBARN born by {last}"
    dead, ever = {q: d for q, d in files[f"DOD{G.Y1}"] if d <= last}, {}
    for t in CHI.population(G, files):
        for r in t:
            ever[r[0]] = r
    pairs = Counter()
    for q, mor, far, sex, d, ym, yf, reg, turn, fate, _ in rows:
        assert [q, d, int(sex), mor, far] == kids[q] and reg == ever[q][25], f"{FTDB}: {q} is not as in FTBARN and BEF"
        assert all((x == "") == (z not in ever) and (x == "" or x == int(ever[z][1][:4]) <= int(d[:4]) - 12) for x, z in ((ym, mor), (yf, far))), f"{FTDB}: a parent of {q} has another year of birth in BEF"
        assert (fate == "5") == (q not in dead) and (turn == "99") == (d < "1973" or ever[q][18] == 2), f"{FTDB}: {q} is dead in one register and not in the other, or ANTAL is wrong"
        n = (datetime.date.fromisoformat(dead[q]) - born[q]).days if q in dead else 0
        assert fate != "2" or n < 7, f"{FTDB}: MDOED is wrong for {q}"
        assert fate not in "34" or 7 <= n < 366, f"{FTDB}: MDOED is wrong for {q}"
        assert fate != "6" or n >= 365, f"{FTDB}: MDOED is wrong for {q}"
        if turn not in ("00", "99"):
            pairs[mor] += 1
    assert 1 not in pairs.values(), f"{FTDB}: a twin alone"
    # DAGI
    stays, where = defaultdict(list), {r[0]: r[3] for r in files[f"BEFADR{G.Y1 + 1}09"]}
    for q, a, d0, d1 in files[f"BEFBOP{G.Y1}12"]:
        stays[q].append((d0, d1, where[a]))
    place, before, care = {}, {}, Counter()
    for name in sorted(n for n in files if G.name_of(n)[0] == "DAGI"):
        y, seen = G.name_of(name)[1], set()
        day = datetime.date(y, 10, 1)
        now = {}
        for q, c, age, kom, inst in files[name]:
            assert q not in seen and born[q] <= day and age == age_on(born[q], day) <= 13 and died.get(q, day) >= day, f"{name}: {q} twice, not born, dead, or of another age"
            seen.add(q)
            assert next(k for d0, d1, k in stays[q] if d0 <= day.isoformat() <= d1) == kom, f"{name}: {q} does not live there on 1 October"
            assert str(c) in ORDER and (inst == "") == (c == 201) and (inst == "" or 10000 <= inst <= 99999 and place.setdefault(inst, (c, kom)) == (c, kom)), f"{name}: a code that does not exist, or an institution of two kinds or places"
            assert before.get(q, (0, 0, 0))[:2] != (c, kom) or before[q][2] == inst, f"{name}: {q} changes the institution for no reason"
            now[q] = (c, kom, inst)
            care[c] += 1
        before = now
    # BUA
    spells, end = defaultdict(list), f"{min(G.Y1, CLOSED['BUA'])}-12-31"
    for r in files[BUA]:
        spells[r[0]].append(r)
    assert files[BUA] == [r for q in sorted(spells) for r in sorted(spells[q])], f"{BUA}: order"
    for q, L in spells.items():
        for r in L:
            adult = r[3] == "150"
            assert born[q].isoformat() <= r[1] <= r[2] and r[1] <= end and (r[2] == OPEN or r[2] <= end), f"{BUA}: {q} is placed before being born, or for a time that is not one"
            assert q not in died or r[2] <= max(died[q].isoformat(), OPEN if died[q].isoformat() > end else ""), f"{BUA}: {q} is in care after death"
            stop = datetime.date.fromisoformat(min(r[2], end))
            assert (age_on(born[q], datetime.date.fromisoformat(r[1])) >= 18) == adult and age_on(born[q], stop) < (23 if adult else 18), f"{BUA}: the ground does not fit the age of {q}"
            assert r[4] in K["place_by_age"] and r[3] in ("110", "120", "150", "180", "199") and (r[3] != "180" or r[1] >= "2010"), f"{BUA}: a code that does not exist"
            start = datetime.date.fromisoformat(r[1])
            assert r[4] not in GROWN or start >= birthday(born[q], 12), f"{BUA}: a small child in a place for the grown"
            assert r[4] not in OPENS or OPENS[r[4]] <= start < NO_NEW, f"{BUA}: {q} comes to a kind of place that does not exist"
            assert r[4] not in NOW or r[2] < "2012", f"{BUA}: {q} has an old kind of place in 2012"
        assert all(a[2] < b[1] and (b[1] > (datetime.date.fromisoformat(a[2]) + DAY).isoformat() or a[3:] != b[3:]) for a, b in zip(L, L[1:])), f"{BUA}: spells of {q} overlap, or two rows for one"
    stock = Counter(y for y in range(G.Y0, int(end[:4]) + 1) for r in files[BUA] if r[1] <= f"{y}-12-31" <= r[2])
    print(f"   families: {FTDB} {len(rows):,} children, {sum(pairs.values())} of them twins; FAIK {sum(n for f, n in big.items() if f.startswith('FAIK')):,} rows; DAGI {sum(care.values()):,} rows, {len(place):,} institutions; "
          f"{BUA} {len(files[BUA]):,} spells of {len(spells):,} children, in care at the end of the year {min(stock.values(), default=0)} to {max(stock.values(), default=0)}")
