#!/usr/bin/env python3
"""Datamark: a made-up population whose lives are written out as register files.

    python3 sandbox/generate.py                      Datamark 1.2: 100,000 people, one effect planted (planted.json)
    DATAMARK_N=10000 python3 sandbox/generate.py     Datamark quick: 10,000 other people, nothing planted

Nobody in these files exists. The simulation starts from the published age, sex and marital-status structure of Denmark
on 1 January 2008 and moves year by year to 2025: people die, are born, move in together, marry, divorce, move between
municipalities, finish school, earn incomes, hold jobs and are out of work. The rates come from published StatBank tables (calibration.json, made by
fetch_calibration.py). Where a household lives and where it moves to is decided in where.py, where a workplace lies and where
somebody finds a job in work_geo.py, both from the published tables in geography.json (fetch_geography.py); somebody
who moves home keeps the job with the chance the home-to-work table gives (work_geo.keeps_job). Where no table is used the parameter is marked STYLISED here and listed in README.md.

Output: sandbox/out/*.csv, data/sandbox.json (for the page and for package.py) and working files in files/sandbox
(dst-sandbox-v<version>.zip, -dashboard.csv, -answer-key.csv; none is in git). The downloads and their names are made by
package.py. In the repository the quick version goes beside the full one and not over it: sandbox/out-10k,
data/sandbox-10k.json, files/sandbox/dst-sandbox-v<version>-10k*. In a copy without .git every size goes to sandbox/out.
The files carry the dataset and variable names of Statistics Denmark's research registers.

PLANTED: one effect is built in on purpose, the child penalty of Kleven, Landais and Søgaard (2019). Each child lowers a
mother's effective earnings potential (ind() and hourly()); the size was calibrated on the answer key of the published
seed and judged on four other seeds, all at one number of people (planted_100k/). Every planted number and its source is
in planted.json, none is written here, and the run stops if an entry has no source. The effect is planted only in a build
of the size it was calibrated at. DATAMARK_PLANT=0 leaves it out there; DATAMARK_PLANT=1 plants it at another size, where
nobody has judged it. Every run prints which it did, and every label says it. With the effect the run also writes the
answer key per mother and year, and the table planted_child_penalty.csv.
STYLISED in it: that the effect enters through earnings potential, that it is a step per child and the same for every
mother, and that it never fades (the paper shows twenty years).

Run: python3 sandbox/generate.py      (standard library only; the same seed gives the same files)"""
import bisect, csv, datetime, io, json, math, os, random, re, sys, zipfile
from collections import Counter, defaultdict
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import more_registers as MORE   # the registers added in version 0.7
import cancer_register as CAN   # and the cancer register
import grades_register as GRA   # and the register of school grades
import pensions_register as PEN # and the register of pension wealth
import deaths_register as DEA   # and the causes of death
import children_register as CHI # and two copies of what BEF says: children and their parents, and origin
import experience as EXP        # and the job variables added at the end of IDAN, IDAP and RAS
import income_parts as INP      # and the parts of income added at the end of IND
import patients_register as LPR # and the patient register, 2008 to 2018
import sssy_register as SSY     # and the health insurance register: general practitioners, specialists, dentists and others
import homes_register as HOM    # and the homes: addresses, stays, moves and the housing census
import families_register as FAM # and families and children: the fertility database, family income, day care, children placed in care
import owners_register as OWN   # and the owners: who owns which home, its valuation, sales, and real estate in people's wealth
import leavers_register as LEA  # and the grades of upper secondary school, with three school numbers at the end of UDDA
import courses_register as COU  # and the courses for adults
import psychiatry_register as PSY   # and the psychiatric part of the patient register
import births_register as BIR   # and the medical birth registers
import pay_register as PAY      # and the pay statistics, the key from person to firm and DREAM's months of work
import trade_register as TRA    # and the firms' trade in goods over the border
import accounts_register as ACC # and their accounts, and purchases and sales in the VAT returns
import contributions_register as CON   # and what people pay into pensions
import cars_register as CAR     # and their cars, and what a family's cars are worth
import foreign_firms as FOR     # and the firms owned abroad, and what firms own abroad
import sales_register as SAL    # and what manufacturers sell and buy, good by good
import research_register as RES # and the survey of firms' research
import deduction_register as DED   # and the deduction for work in the home
import bank_accounts as BAN     # and people's accounts in banks, as the banks report them
import victims_register as VIC  # and the victims of reported crimes
import imprisonment_register as IMP   # and arrests, custody and prison terms
import where as WHERE           # and the municipality every household lives in (the new geography)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")   # the folder of the CSV files; while a build runs, main() points this at out.part, and out is replaced only by a finished build
C = json.load(open(os.path.join(HERE, "calibration.json")))
VERSION, N0, SEED = "1.2.0", 100_000, 20080101   # other scripts read this line by pattern
N_OWN = N0   # the size the files in the repository are built at
try:
    N0 = int(os.environ.get("DATAMARK_N") or N0)   # the size can be set from outside
except ValueError:
    sys.exit(f"DATAMARK_N must be a whole number of people, not {os.environ['DATAMARK_N']!r}")
if N0 < 1000:
    sys.exit(f"DATAMARK_N is {N0}: the sandbox needs at least 1,000 people")
N_QUICK = 10_000   # up to this size a build is the quick version, above it the full one: the two give out different personal and family numbers
IN_REPO = os.path.exists(os.path.join(ROOT, ".git"))
SIDE = "-10k" if IN_REPO and N0 == N_QUICK else ""   # in the repository the quick version is written beside the full one
if SIDE:
    OUT += SIDE
ABOUT = os.path.join(ROOT, "data", f"sandbox{SIDE}.json")
WORK = os.path.join(ROOT, "files", "sandbox", f"dst-sandbox-v{VERSION}{SIDE}")   # the start of the names of the working files
Y0, Y1 = C["years"]
# The streams keep a NEW REGISTER from changing the files that were there before. They do not keep the lives apart from
# where people live, and since the new geography they cannot: a partner is drawn from R with weights that read the two
# municipalities (WHERE.near in year()), so any change of a number in where.py changes who lives with whom, and through
# the number of draws that follow, who dies, who is born and what everyone earns. Every number of where.py is therefore
# part of the population: change one and it is another population, with another null registration.
# sandbox/loop/geo_streams.py builds twice and prints how much survives a changed number.
R = random.Random(SEED)
RX = random.Random(SEED + 2)   # everything added after version 0.1 draws from here, so the people, events and incomes of 0.1 stay the same
RJ = random.Random(SEED + 3)   # jobs and firms (version 0.3) have their own draws for the same reason
RL = random.Random(SEED + 4)   # and so do prescriptions (version 0.4)
RU = random.Random(SEED + 5)   # where people live (version 0.5): the draws of where.py and the date of a yearly move; NOT the partner (R) nor the dates of the other moves (R)
RV = random.Random(SEED + 6)   # unemployment (version 0.5)
RN = random.Random(SEED + 7)   # who is without a job at the end of November (version 0.6)
RI = random.Random(SEED + 16)  # institutions of education (version 0.8); 10 to 15 are the registers of version 0.7
RS = random.Random(SEED + 8)   # status of people who live on transfers: apart from the job draws from 0.6, so a change in unemployment no longer reshuffles jobs
RP = random.Random(SEED + 21)  # a personal or family number that is drawn again because it is taken
K = json.load(open(os.path.join(HERE, "classifications.json")))


def load_planted():
    """The effects built in on purpose (planted.json), each with the published result it comes from.

    An entry without a citation, a DOI, a page, who read it, a status or a value stops the run: nothing is planted
    without its source, and no planted number is written in this file. Returns whether they are planted in this build,
    the entries, and the reason in words. They are planted in a build of the number of people they were calibrated at
    and in no other, unless DATAMARK_PLANT says so: 0 plants nothing, 1 plants at any size."""
    doc = json.load(open(os.path.join(HERE, "planted.json"), encoding="utf-8"))
    for e in doc["effects"]:
        need = ("id", "citation", "doi", "statistic", "page", "read_by", "read_on", "status", "parameter", "value") + (("target", "sample") if e.get("status") == "calibrated" else ())
        gone = [k for k in need if e.get(k) is None or e.get(k) == ""]
        if gone or e["status"] not in ("calibrated", "form"):
            sys.exit(f"planted.json: the entry {e.get('id')!r} lacks {', '.join(gone) or 'a status of calibrated or form'}; nothing is planted without its source")
    sizes = {(e.get("calibration") or {}).get("people") for e in doc["effects"] if e["status"] == "calibrated"}
    fits, asked = sizes == {N0}, os.environ.get("DATAMARK_PLANT", "")
    if asked not in ("", "0", "1"):
        sys.exit(f"DATAMARK_PLANT must be 0 or 1, not {asked!r}")
    at = " and ".join(f"{n:,}" for n in sorted(n for n in sizes if n)) or "no recorded number of"
    if not doc.get("on"):
        on, why = False, "planted.json says off"
    elif asked:
        on, why = asked == "1", f"DATAMARK_PLANT={asked}"
    else:
        on, why = fits, f"calibrated at {at} people, and this build has {N0:,}"
    return on, {e["parameter"]: e for e in doc["effects"]}, why, fits


PLANT, PLANTED, PLANT_WHY, PLANT_FITS = load_planted()
if PLANT:   # the child penalty (Kleven, Landais and Søgaard 2019): the three numbers below are read from planted.json
    KAPPA = PLANTED["kappa"]["value"]                  # what each child takes from a mother's effective earnings potential: calibrated
    LOAD_SEX = PLANTED["load_sex"]["value"]            # who carries it: the paper's form
    LOAD_MAX = PLANTED["load_max_children"]["value"]   # the number of children counted at most: the paper's form
# What every label says: the version, the size, and whether an effect is planted. LABEL is the data label of the Stata files
# (80 characters at most); PLANT_NOTE goes into every README and the manifest. VARIANT marks the file names of a build that is
# not planted as its size normally is, so that two downloads of one name never differ in this.
SIZE = f"{N0 // 1000}k" if N0 % 1000 == 0 else str(N0)
NAME = "Datamark quick" if N0 == N_QUICK else "Datamark"
LABEL = f"{NAME} {VERSION}, {SIZE}, made-up: " + ("nothing planted" if not PLANT else "child penalty PLANTED (Kleven et al. 2019)" if PLANT_FITS else "child penalty PLANTED, not calibrated")
VARIANT = "" if PLANT == PLANT_FITS else "planted" if PLANT else "not-planted"
if PLANT:
    PLANT_NOTE = (f"One effect is planted in these files on purpose: a child penalty in earnings, after {PLANTED['kappa']['citation']}, doi:{PLANTED['kappa']['doi']}. "
                  "Finding it says something about your code and nothing about Denmark."
                  + ("" if PLANT_FITS else f" Its strength was not calibrated or judged at {N0:,} people."))
else:
    PLANT_NOTE = "Nothing is planted in these files: no paper's result has been built into them." + (" The child penalty of Datamark 1.2 (the full version) is not here." if not PLANT_FITS else "")
assert len(LABEL) <= 80, LABEL
KEY, KEYCHECK = [], Counter()   # the answer key: a row per mother and year; and how many people without a load were checked against it
ND = NormalDist()
date, days = datetime.date, datetime.timedelta
SX = {1: "M", 2: "K"}  # StatBank letters for men and women

# ---------- what is in the files ----------
# (variable, Statistics Denmark's label, what the sandbox puts there)
SCHEMA = {
    "BEF": ("Befolkningen", "Population: one row per person living in the sandbox on 31 December", "BEF200712, BEF200812 ... BEF202512", [
        ("PNR", "Personnummer", "Person identifier. Made up: it starts with 99, which no real CPR number can. The last digit is odd for men and even for women, as in CPR."),
        ("FOED_DAG", "Fødselsdato", "Date of birth."),
        ("ALDER", "Alder på referencetidspunktet", "Age on 31 December."),
        ("KOEN", "Køn", "Sex: 1 man, 2 woman."),
        ("KOM", "Kommunekode", "Municipality of residence, the codes in use since 2007."),
        ("REG", "Region", "Region: 81 Nordjylland, 82 Midtjylland, 83 Syddanmark, 84 Hovedstaden, 85 Sjælland."),
        ("BOP_VFRA", "Dato for tilflytning/indvandring", "Date the person moved to the current home. Only moves between municipalities, moving in together, moving apart and leaving home are simulated."),
        ("CIVST", "Civilstand", "Marital status: U never married, G married, F divorced, E widowed."),
        ("CIV_VFRA", "Civilstandsdato", "Date of the latest change in marital status. Empty for the never married."),
        ("FAMILIE_ID", "Familiens identificerende nummer", "Family number. A single person keeps it while single; a couple keeps it while the same two people live together; children at home share it."),
        ("FAMILIE_TYPE", "Familietype", "Up to 2014: 1 married couple, 3 couple with a joint child, 4 other couple living together, 5 single. From BEF201512: 7 married couple, 3, 4, 9 single, 10 child under 18 not living with a parent."),
        ("PLADS", "Familiestatus", "Place in the family: 1 identifying person (the woman in a couple, otherwise the oldest), 2 partner, 3 child living at home."),
        ("ANTPERSF", "Antal personer i familien", "Number of people in the family."),
        ("ANTBOERNF", "Antal børn i familien", "Number of children living at home: under 25, never married, without children or a partner of their own."),
        ("MOR_ID", "Moderens Person Id", "Mother's PNR. For many adults it points to a mother who is not in any file (she died before 2008). Empty for immigrants."),
        ("FAR_ID", "Faderens Person Id", "Father's PNR, with the same gaps; also empty when no father is registered."),
        ("AEGTE_ID", "Ægtefælle ID", "Spouse's PNR for the married. A few point to a spouse who does not live in the sandbox."),
        ("E_FAELLE_ID", "E_fælle", "PNR of the other adult in the couple, married or not."),
        ("IE_TYPE", "Indvandrere, efterkommere, personer med dansk oprindelse", "Origin: 1 Danish origin, 2 immigrant, 3 descendant."),
        ("OPR_LAND", "Oprindelsesland", "Country of origin, Statistics Denmark's country codes; 5100 is Denmark."),
        ("FM_MARK", "Forældremarkering", "For a child at home: 1 lives with both parents, 2 with the mother who has a new partner, 3 with a single mother, 4 with the father who has a new partner, 5 with a single father. 6 for everyone who does not live with a parent."),
        ("HUSTYPE", "Husstandstype", "Household type: 1 single man, 2 single woman, 3 married couple, 4 other couple, 5 child under 18 not living with a parent. Every family is its own household here."),
        ("ANTPERSH", "Antal personer i husstanden", "Number of people in the household. Equal to ANTPERSF here."),
        ("ANTBOERNH", "Antal børn i husstanden", "Number of children in the household. Equal to ANTBOERNF here."),
        ("STATSB", "Statsborgerskab", "Citizenship, country codes: Danish (5100) or the country of origin. Nobody changes citizenship."),
        ("FOEDREG_KODE", "Kode for personens fødselsregistreringssted.", "Where the birth was registered, four characters. In the real register mostly a parish (7001 to 9348), also a municipality (0101 to 0961) or, for immigrants, a country (5104 to 5902). "
                         "STYLISED: the sandbox has no parishes. Immigrants have their country of origin; everyone else has a municipality with a 0 in front: the one the family lives in at the end of the year of birth, or, for people born before 2008, the one they live in at the end of 2007. In Southern Jutland the real register has the codes of civil registrars (0501 to 0545 and 0571 before 2007, 4001 to 4007 after), which the sandbox does not imitate: 0510, 0530 and 0540 are municipalities here."),
    ]),
    "UDDA": ("Uddannelser (BUE)", "Education: one row per person with a completed education, on 30 September", "UDDA200809 ... UDDA202509", [
        ("PNR", "Personnummer", "Person identifier."),
        ("HFAUDD", "Højest fuldførte uddannelse", "Code of the highest completed education. Real codes; the level of each is in hfaudd_levels.csv."),
        ("HF_VFRA", "Tidspunkt for opnået højst fuldførte uddannelse", "Date the highest completed education was obtained."),
        ("HF_KILDE", "Kilde til uddannelsesoplysningen", "Where the information comes from: 15 the student register; 3 and 9 an education an immigrant brought along, reported or imputed."),
        ("UDD", "Uddannelseskode", "Code of the education in progress, empty if none. The sandbox uses the code the finished education will get."),
        ("IG_VFRA", "Påbegyndelsestidspunkt for igangværende uddannelse", "Date the education in progress began."),
        ("IGINSTNR", "Institutionsnummer, igangværende uddannelse", "Number of the institution of the education in progress, six characters; empty if none. STYLISED: made-up institutions, not numbers of the real institution register. "
                     "The first three characters are the municipality the student lives in when the education is first seen, the fourth is the level of the education and the last two are one of two institutions; the number stays the same until the education ends."),
        ("ALMAUDD", "Højest fuldførte almen uddannelse", "Code of the highest completed general education: school and upper secondary school (the main groups 10 and 20 of the education classification; the sandbox has none in group 35)."),
        ("ALM_VFRA", "Tidspunkt for opnået almenuddannelse", "Date that education was obtained."),
        ("ERHAUDD", "Højest fuldførte erhvervskompetencegivende uddannelse", "Code of the highest completed education that qualifies for an occupation (the main groups 30 to 80); empty if none. The real variable also looks at the kind of qualification, which the sandbox does not have."),
        ("ERH_VFRA", "Tidspunkt for opnået erhvervskompetancegivende uddannelse", "Date that education was obtained; empty if none."),
    ]),
    "IND": ("Indkomst", "Income: one row per person aged 15 or more on 31 December, amounts for the calendar year in whole kroner", "IND200812 ... IND202512", [
        ("PNR", "Personnummer", "Person identifier."),
        ("LOENMV_13", "Lønindkomst i alt", "Wages and salaries."),
        ("NETOVSKUD_13", "Nettooverskud af selvstændig virksomhed", "Net profit from self-employment; can be negative."),
        ("ERHVERVSINDK_13", "Erhvervsindkomst", "Earnings. Here LOENMV_13 + NETOVSKUD_13; fees are left out."),
        ("OFF_OVERFORSEL_13", "Offentlige overførsler", "Public transfers, including public pensions."),
        ("PRIVAT_PENSION_13", "Udbetalte private pensioner", "Private and labour-market pensions paid out."),
        ("FORMUEINDK_BRUTTO", "Renteindtægter og realiserede tab/gevinster på værdipapirer", "Gross capital income; can be negative."),
        ("PERINDKIALT_13", "Personindkomst i alt ekskl. beregnet lejeværdi af egen bolig", "Total income before tax. Here ERHVERVSINDK_13 + OFF_OVERFORSEL_13 + PRIVAT_PENSION_13 + FORMUEINDK_BRUTTO."),
        ("LEJEV_EGEN_BOLIG", "Beregnet lejeværdi af egen bolig", "Imputed rent for home owners."),
        ("RENTUDGPR", "Fradragsberettigede renteudgifter", "Interest paid."),
        ("SKATMVIALT_13", "Skat, arbejdsmarkedsbidrag og særlig pension i alt", "Taxes."),
        ("DISPON_13", "Indkomst efter skat og renteudgifter tillagt beregnet lejeværdi af egen bolig", "Disposable income. Here PERINDKIALT_13 + LEJEV_EGEN_BOLIG - RENTUDGPR - SKATMVIALT_13."),
        ("BANKAKT", "Indestående i pengeinstitut pr. 31. 12", "Bank deposits at the end of the year."),
        ("KURSAKT", "Kursværdi af danske aktier og investeringsforeningsbeviser i depot pr. 31. december", "Market value of shares and investment fund units."),
        ("OBLAKT", "Kursværdi af obligationer i depot (aktiver) pr. 31. 12", "Market value of bonds."),
        ("PANTAKT", "Kursværdi af pantebreve i depot (aktiver) pr. 31. 12.", "Market value of mortgage deeds held."),
        ("KOEJD", "Kontant værdi af ejendomme i Danmark ejet pr. 31. 12", "Value of real estate owned. It follows published market values, which are higher than the public valuation in the real variable."),
        ("EJENDOMSVURDERING", "Kontant ejendomsværdi af ejendomme i Danmark ejet pr. 31. 12", "Equal to KOEJD here."),
        ("BANKGAELD", "Gæld til pengeinstitutter mv. pr. 31. 12", "Debt to banks: mortgage loans from banks and other loans."),
        ("OBLGAELD", "Kursværdi af obligationsgæld pr. 31. 12", "Mortgage-bond debt."),
        ("PANTGAELD", "Pantebrevsgæld pr. 31. 12", "Mortgage-deed debt."),
        ("QAKTIVF_NY05", "Aktiver ultimo året, ekskl. pensionsformuer", "Assets without pensions. Here BANKAKT + KURSAKT + OBLAKT + PANTAKT + KOEJD."),
        ("QPASSIVN", "Passiver ultimo året", "Debts. Here BANKGAELD + OBLGAELD + PANTGAELD."),
        ("FORMREST_NY05", "Nettorestformue ultimo året, ekskl. pensionsformuer", "Net wealth without pensions. Here QAKTIVF_NY05 - QPASSIVN."),
        ("LOENMV", "Lønindkomst i alt", "Old name, in the files up to 2013 only. Equal to LOENMV_13 here.", (None, 2013)),
        ("NETOVSKUD", "Nettooverskud af selvstændig virksomhed inkl. visse honorarer", "Old name, up to 2013 only. Equal to NETOVSKUD_13 here.", (None, 2013)),
        ("ERHVERVSINDK", "Erhvervsindkomst, løn og nettooverskud af selvstændig virksomhed", "Old name, up to 2013 only. Equal to ERHVERVSINDK_13 here.", (None, 2013)),
        ("FORMUEINDK_NY", "Samlede formueindkomster inkl. beregnet lejeværdi af egen bolig", "Old capital income, up to 2013 only. Here FORMUEINDK_BRUTTO + LEJEV_EGEN_BOLIG.", (None, 2013)),
        ("DISPON_NY", "Indkomst efter skat og renter", "Old disposable income, up to 2013 only. Equal to DISPON_13 here.", (None, 2013)),
        ("PERSONINDK", "Personindkomst i alt uden formueindkomst, og før fradrag af arbejdsmarkedsbidrag og særlig pensionsbidrag.", "Personal income without capital income. Here ERHVERVSINDK_13 + OFF_OVERFORSEL_13 + PRIVAT_PENSION_13, the documented sum from 2014 without its residual income (RESUINK_13), which the sandbox does not have."),
        ("INDESTPI", "Indestående i pengeinstitutter mv., kursværdi af obligationer og pantebreve i depot pr. 31. december", "Bank deposits, bonds and mortgage deeds together: BANKAKT + OBLAKT + PANTAKT, as documented from 2013."),
        ("RESUINK_13", "Restindkomst inkl. børnebidrag", "Residual income: PERINDKIALT_13 less earnings, public transfers, private pensions and gross capital income, as documented. Always 0 here, because the sandbox's total has no other income."),
        ("BRUTTO", "Skattepligtig bruttoindkomst før fradrag", "Old gross income, up to 2013 only. Equal to PERINDKIALT_13 here. The real variable leaves out share income and tax-free income: adding AKTIEINDK to it counts share income twice here.", (None, 2013)),
        ("PERINDKIALT", "Personindkomst i alt ekskl. beregnet lejeværdi af egen bolig og før fradrag af renteudgifter", "Old total income, up to 2013 only. Equal to PERINDKIALT_13 here; in the real register the two differ by business interest, the green cheque and repaid benefits.", (None, 2013)),
        ("ERHVERVSINDK_GL", "Erhvervsindkomst, løn og nettooverskud af selvstændig virksomhed", "Old earnings, up to 2013 only: LOENMV + NETOVSKUD_GL, as documented. Equal to ERHVERVSINDK_13 here.", (None, 2013)),
        ("NETOVSKUD_GL", "Nettooverskud af selvstændig virksomhed før kapitalindtægter og udgifter", "Old profit from self-employment, up to 2013 only. Equal to NETOVSKUD_13 here: the sandbox has no capital income or interest in a business.", (None, 2013)),
        ("OVERFORSINDK", "Samlede overførselsindkomster", "Old transfers, up to 2013 only: public transfers and private pensions together. Here OFF_OVERFORSEL_13 + PRIVAT_PENSION_13, the documented sum without the items the sandbox lacks.", (None, 2013)),
        ("QRENTUD2", "Samlede fradragsberettigede renteudgifter inkl. virksomhedsrenter", "Old interest paid, with interest in a business, up to 2013 only. Equal to RENTUDGPR here.", (None, 2013)),
        ("DAGPENGE_KONTANT_13", "Dagpenge og kontanthjælp mv. ialt", "Unemployment benefits, cash benefits, sickness and leave benefits. One of the three parts of OFF_OVERFORSEL_13. STYLISED: a person's public transfers are all of one part: public pensions for people whose status in AKM is 321, 322 or 323 and for others aged 65 or more, other transfers for people in education (310), and this part for everyone else."),
        ("OFFPENS_EFTERLON_13", "førtids- og folkepenion, varmehjælp, efterløn og fleksydelse.", "Public pensions and early retirement pay; a part of OFF_OVERFORSEL_13. STYLISED, see DAGPENGE_KONTANT_13."),
        ("OVRIG_OVERFORSEL_13", "Andre overførsler. SU, boligstøtte, grøn check og børnetilskud.", "Other transfers, among them student grants; a part of OFF_OVERFORSEL_13. STYLISED, see DAGPENGE_KONTANT_13: only people in education have it here, although child and housing benefits belong to it."),
        ("QEFTLON", "Efterløn, overgangsydelse og(fra2008 flexydelse)", "Early retirement pay. STYLISED: OFFPENS_EFTERLON_13 for people whose status in AKM is 323, otherwise 0."),
        ("STIP", "Stipendier fra Statens Uddannelsesstøtte - SU", "Student grants. STYLISED: equal to OVRIG_OVERFORSEL_13."),
        ("QPENSIALT", "Alle pensionsindkomster", "Old pensions of every kind, up to 2013 only. Here OFFPENS_EFTERLON_13 + PRIVAT_PENSION_13, as documented.", (None, 2013)),
        ("ANDOVERFORSEL", "Andre overførsler", "Old other transfers, up to 2013 only. Equal to OVRIG_OVERFORSEL_13 here (the real one is without the green cheque from 2010).", (None, 2013)),
    ]),
    "IDAN": ("IDA ansættelser", "Jobs: one row per job a person held in the year", "IDAN2008 ... IDAN2024", [
        ("PNR", "Personnummer", "Person identifier."),
        ("ARBNR", "Arbejdsgivernummer for virksomheden", "Number of the workplace."),
        ("CVRNR", "CVR-nummer", "Number of the firm. A firm can have several workplaces."),
        ("LBNR", "Arbejdsstedets løbenummer", "Serial number of the workplace; it stays with the workplace over the years."),
        ("TYPE_2008", "Type for jobbet", "Kind of job: H main job in November, B second job in November, E job that did not cover November, S self-employed."),
        ("ARB_HOVED_BRA_DB07", "Arbejdsstedets branche", "Industry of the workplace, six-digit DB07 code."),
        ("DISCO_KODE", "Disco kode for lønmodtagere", "Occupation, four-digit DISCO-08 code."),
        ("SMALT_LOEN_BELOEB", "Smalt lønbeløb", "Wages in the job in the year. A person's jobs add up to LOENMV_13 in IND."),
        ("LOENTIMER", "Løntimer i jobbet", "Paid hours in the job."),
        ("SMAL_TIMELOEN", "Timeløn (smalt lønbeløb)", "Hourly wage: SMALT_LOEN_BELOEB divided by LOENTIMER."),
        ("ANSDAGE_2008", "Antal dage i jobbet", "Days in the job in the year."),
        ("BREDT_LOEN_BELOEB", "Bredt lønbeløb", "Wages with fringe benefits and ATP contributions on top of the narrow amount. The job's months in BFL (AJO_BREDT_LOENBELOEB) add up to it. STYLISED: each month's narrow amount plus 0 to 4%, rounded to whole kroner."),
        ("BRED_TIMELOEN", "Timeløn (bredt lønbeløb)", "Hourly wage: BREDT_LOEN_BELOEB divided by LOENTIMER, as documented; the broad wage itself is STYLISED."),
        ("KOM", "Kommunekode", "Municipality the person lives in (not the workplace's: that is KOM in IDAS). Here the person's municipality at the end of the year, or the last one for someone who died."),
    ]),
    "IDAS": ("IDA arbejdssteder", "Workplaces: one row per workplace with employees in November", "IDAS2008 ... IDAS2023", [
        ("LBNR", "Arbejdsstedets løbenummer", "Serial number of the workplace."),
        ("ARBNR", "Arbejdsstedsnummer", "Number of the workplace."),
        ("CVRNR", "CVR-nummer", "Number of the firm."),
        ("KOM", "Arbejdsstedets kommunekode", "Municipality of the workplace."),
        ("ARB_HOVED_BRA_DB07", "Arbejdsstedets branche", "Industry of the workplace, six-digit DB07 code."),
        ("ANTNOV", "Antal ansatte pr. november", "Employees with their main job here in November."),
        ("SMALT_LOEN_BELOEB", "Smalt lønbeløb", "Wages paid at the workplace in the year."),
        ("FILIAL", "Antal arbejdssteder i firmaet (max. 9)", "Number of workplaces in the firm, at most 9."),
        ("ENDNEDL", "Endelig nedlæggelse af arbejdssted", "Whether the workplace is closed for good in the following year: 0 no, 1 yes. The real variable follows the identity of the workplace into the next year; the sandbox puts 1 when the workplace has no employees in November of any later year, up to 2025."),
    ]),
    "IDAP": ("IDA persondata", "People in IDA: one row per person living in the sandbox on 31 December", "IDAP2008 ... IDAP2024", [
        ("PNR", "Personnummer", "Person identifier."),
        ("ARLEDGR_BRUTTO", "Årsledighedsgrad (bruttoledighed)", "Share of the year the person was unemployed, in thousandths: 1000 is the whole year, 0 not at all. Gross: time in activation counts as unemployment."),
        ("ARLEDGR_NETTO", "Årsledighedsgrad (nettoledighed)", "The same without the time in activation, so never more than ARLEDGR_BRUTTO."),
        ("KON", "Køn", "Sex: 1 man, 2 woman. KOEN in BEF."),
        ("ALDERNOV", "Alder beregnet ultimo november", "Age in whole years at the end of November; here on the last working day of November. Empty for a child born after that day."),
        ("SAMLET_SMALT_LOEN_BELOEB", "Samlet smal løn i året", "The person's wages in the year. Here the sum of SMALT_LOEN_BELOEB over the person's jobs in IDAN; the documentation gives only the label."),
        ("PSOC_STATUS_KODE", "Socioøkonomisk status i det primære job", "Status in the main job at the end of November: SOC_STATUS_KODE of the person's main row in RAS (PRIMAER_STATUS_KODE 1). Empty for children born in December, who are not in RAS."),
        ("SSOC_STATUS_KODE", "Socioøkonomisk status i det sekundære job", "Main and further status together: 110 employee, also self-employed; 130 self-employed, also employee; 139 employee in two jobs; 900 no further status. Worked out from the person's rows in RAS (131 to 136 with a row 111; 110 with a row 137; 131 to 136 with a row 137); 120 (assisting spouse) does not occur. STYLISED: 110 goes before 139 for the few with both. Empty for children born in December."),
    ]),
    "AKM": ("Arbejdsklassifikationsmodulet", "Labour-market status: one row per person living in the sandbox on 31 December", "AKM200812 ... AKM202512", [
        ("PNR", "Personnummer", "Person identifier."),
        ("SOCIO13", "Socioøkonomisk klassifikation version 2013", "Main status in the year: 114 self-employed; 131 to 135 employee by skill level, 139 level unknown; 210 unemployed for more than half the year (ARLEDGR_NETTO above 500); 220 sickness or leave; 310 in education; 321 disability pension; 322 old-age pension; 323 early retirement; 330 cash benefits; 410 other; 420 child under 15. Worked out from the person's incomes, age and occupation."),
        ("DISCO08_ALLE_INDK_13", "Fagkode for væsentligste beskæftigelse i året- fra 2010 (AKM)", "Occupation of the main job, four-digit DISCO-08 code. In the files from 2010, as in the real register; before that the real register has DISCO_ALLE_INDK_13 with the codes of the older classification, which the sandbox does not have.", (2010, None)),
        ("NACE_DB07_13", "Branche for væsentligste beskæftigelse", "Industry of the main job, six-digit DB07 code."),
        ("BESKST13", "Kode for personens væsentligste indkomst-kilde (INDKOMST/AKM)", "Main source of income in the year, two characters: 01 self-employed, 04 employee, 07 pensioner, 08 other, 09 early retirement, 10 unemployed for at least half the year (ARLEDGR_NETTO 500 or more), 11 recipient of sickness, leave or other benefits, 12 cash benefits. "
                     "The real variable also has 02, 03, 05, 06 and 99. STYLISED: 10 goes by the unemployment, the rest is read off SOCIO13 (114 is 01; 131 to 139 are 04; 321 and 322 are 07; 323 is 09; 220 is 11; 330 is 12); people in education, others and children under 15 get 08."),
        ("DISCO08_LOEN_INDK", "Fagkode for væsentligste lønmodtagerbeskæftigelse i året. (AKM)", "Occupation of the main job as an employee, four-digit DISCO-08 code, from 2010. Here the occupation of the main job in IDAN, whatever the main status of the year is, so a pensioner or a self-employed person with a job has one too; DISCO08_ALLE_INDK_13 is empty for them.", (2010, None)),
    ]),
    "LMDB": ("Lægemiddeldatabasen", "Prescriptions: one row per prescription redeemed at a pharmacy", "LMDB200812 ... LMDB202512", [
        ("PNR", "CPR-nummer", "Person identifier. Statistics Denmark's list calls it PNR12; the papers' code reads it as pnr."),
        ("EKSD", "Ekspeditionsdato", "Date the prescription was redeemed."),
        ("ATC", "ATC-kode detaljeret (s)", "The drug: seven-character ATC code from the WHO index."),
        ("ATC1", "ATC-niveau 1 (s)", "First character of ATC, the main group."),
        ("ATC2", "ATC-niveau 2 (s)", "First three characters of ATC."),
        ("ATC3", "ATC-niveau 3 (s)", "First four characters of ATC."),
        ("ATC4", "ATC-niveau 4 (s)", "First five characters of ATC."),
        ("APK", "Antal pakninger", "Number of packages."),
        ("KOM", "Kommunekode", "Municipality of residence."),
    ]),
    "DOD": ("Døde i Danmark", "Deaths: one row per person who died, 2008 to 2025", "DOD2025", [
        ("PNR", "Personnummer", "Person identifier."),
        ("DODDATO", "Dato for dødsfald", "Date of death."),
    ]),
}
# How each variable is stored. Replication code treats these as text (compares them with quoted values, takes substrings,
# or has to destring them) or as dates (applies date functions); everything else is a number. sandbox/conformance.py
# collects that evidence and the run stops if a type here disagrees with it, unless the variable is listed as MIXED.
SCHEMA.update(MORE.SCHEMA)
SCHEMA.update(CAN.SCHEMA)
SCHEMA.update(GRA.SCHEMA)
SCHEMA.update(PEN.SCHEMA)
SCHEMA.update(DEA.SCHEMA)
SCHEMA.update(CHI.SCHEMA)
SCHEMA.update(LPR.SCHEMA)
SCHEMA.update(SSY.SCHEMA)
SCHEMA.update(HOM.SCHEMA)
SCHEMA.update(FAM.SCHEMA)
SCHEMA.update(OWN.SCHEMA)
SCHEMA.update(LEA.SCHEMA)
SCHEMA.update(COU.SCHEMA)
SCHEMA.update(PSY.SCHEMA)
SCHEMA.update(BIR.SCHEMA)
PAY.extend(SCHEMA, Y0, Y1)
SCHEMA.update(TRA.SCHEMA)
SCHEMA.update(ACC.SCHEMA)
SCHEMA.update(CON.SCHEMA)
SCHEMA.update(CAR.SCHEMA)
SCHEMA.update(FOR.SCHEMA)
SCHEMA.update(VIC.SCHEMA)
SCHEMA.update(IMP.SCHEMA)
SCHEMA.update(SAL.SCHEMA)
SCHEMA.update(RES.SCHEMA)
SCHEMA.update(DED.SCHEMA)
SCHEMA.update(BAN.SCHEMA)
EXP.extend(SCHEMA)   # version 1.1: new variables go at the end of a register, so the columns before them stay as they were
INP.extend(SCHEMA)
HOM.extend(SCHEMA)
LEA.extend(SCHEMA)
TEXT = MORE.TEXT | CAN.TEXT | GRA.TEXT | PEN.TEXT | DEA.TEXT | CHI.TEXT | INP.TEXT | LPR.TEXT | SSY.TEXT | HOM.TEXT | FAM.TEXT | OWN.TEXT | LEA.TEXT | COU.TEXT | PSY.TEXT | BIR.TEXT | PAY.TEXT | TRA.TEXT | ACC.TEXT | CAR.TEXT | FOR.TEXT | VIC.TEXT | IMP.TEXT | SAL.TEXT | RES.TEXT | DED.TEXT | BAN.TEXT | {"PNR", "DISCO08_LOEN_INDK", "FOEDREG_KODE", "IGINSTNR", "BESKST13", "MOR_ID", "FAR_ID", "AEGTE_ID", "E_FAELLE_ID", "CIVST", "ARBNR", "CVRNR", "LBNR", "TYPE_2008", "DISCO_KODE", "DISCO08_ALLE_INDK_13",
        "ATC", "ATC1", "ATC2", "ATC3", "ATC4"}
DATES = MORE.DATES | CAN.DATES | GRA.DATES | PEN.DATES | DEA.DATES | LPR.DATES | SSY.DATES | HOM.DATES | FAM.DATES | OWN.DATES | LEA.DATES | COU.DATES | PSY.DATES | BIR.DATES | PAY.DATES | CAR.DATES | VIC.DATES | IMP.DATES | SAL.DATES | RES.DATES | DED.DATES | BAN.DATES | {"FOED_DAG", "ALM_VFRA", "ERH_VFRA", "BOP_VFRA", "CIV_VFRA", "HF_VFRA", "IG_VFRA", "DODDATO", "EKSD"}
MIXED = {"KOM": "number here; about as many papers treat it as text", "FAMILIE_ID": "number here; some papers destring it",
         "UDD": "number here; one paper compares it with text", "LBNR": "text here; one paper compares it with a number",
         "E_FAELLE_ID": "text here; one paper compares it with a number", "AEGTE_ID": "text here, as the papers that destring it imply"}
KINDS = LEA.KINDS   # (register, variable) -> how it is stored there, where a name is stored in another way elsewhere
kind = lambda v, reg="": KINDS.get((reg, v)) or ("text" if v in TEXT else "date" if v in DATES else "datetime" if v in BAN.DATETIMES else "number")


def in_file(v, y):
    """Is this variable in the file for year y? Old income names stop after 2013, as in the real register."""
    return len(v) < 4 or ((v[3][0] is None or y >= v[3][0]) and (v[3][1] is None or y <= v[3][1]))


# wealth variable -> wealth types in StatBank table FORMUE11 (summed)
WEALTH = {"BANKAKT": ["FGB1"], "KURSAKT": ["FGB3", "FGB4"], "OBLAKT": ["FGB2"], "PANTAKT": ["FGB5"], "KOEJD": ["FGA1", "FGA3", "FGA4"],
          "BANKGAELD": ["FGD2", "FGE"], "OBLGAELD": ["FGD1"], "PANTGAELD": ["FGD3"]}
# STYLISED: years an education takes, used for the start date of an education in progress
DUR = {"H10": 1, "H20": 3, "H30": 3, "H40": 2, "H50": 4, "H60": 3, "H70": 2, "H80": 3}
# income variable -> income type in StatBank table INDKP201
INC = {"LOENMV_13": "115", "NETOVSKUD_13": "120", "OFF_OVERFORSEL_13": "130", "PRIVAT_PENSION_13": "205", "FORMUEINDK_BRUTTO": "225",
       "LEJEV_EGEN_BOLIG": "245", "RENTUDGPR": "250"}

# Real education codes (HFAUDD) by level; titles as in Statistics Denmark's code list. The mix within a level is STYLISED.
EDU = {
    "H10": [("1009", "9. klasse"), ("1010", "10. klasse")],
    "H20": [("1199", "Stx"), ("1539", "Hf"), ("5090", "Hhx, 3-årig"), ("5080", "Htx, 3-årig")],
    "H30": [("4283", "Tømrer"), ("4278", "Murer"), ("3248", "Elektriker 1"), ("4424", "Kok"), ("4488", "Frisør"),
            ("5152", "Social- og sundhedsassistent"), ("5147", "Social- og sundhedshjælper"), ("4978", "Kontor, administration")],
    "H40": [("4014", "Datamatiker"), ("5143", "Markedsføringsøkonom"), ("5121", "Finansøkonom"), ("4036", "Laborant"), ("4060", "Byggetekniker")],
    "H50": [("5166", "Sygeplejerske, prof.bach."), ("5444", "Pædagog, prof.bach."), ("5440", "Folkeskolelærer, prof.bach."), ("5127", "Socialrådgiver, prof.bach.")],
    "H60": [("3304", "Erhvervsøkonomi, bach."), ("3379", "Jura, bach."), ("7062", "Økonomi, bach."), ("7172", "Medicin, bach."),
            ("3080", "Statskundskab, bach."), ("7153", "Psykologi, bach."), ("3342", "Datalogi, bach.")],
    "H70": [("5703", "Erhvervsøkonomi, cand.merc."), ("7085", "Jura, cand.jur."), ("7065", "Økonomi, cand.oecon."), ("7170", "Medicin, cand.med."),
            ("7101", "Statskundskab, cand.scient.pol."), ("7155", "Psykologi, cand.psych."), ("6033", "Datalogi, cand.scient.")],
    "H80": [("5705", "Erhvervsøkonomi, ph.d."), ("7070", "Økonomi, ph.d."), ("7180", "Sundhedsvidenskab, ph.d."), ("8000", "Naturvidenskab, ph.d."), ("5399", "Teknisk videnskab, ph.d.")],
}
LEVELS = list(EDU)
LEVEL_NAME = {"H10": "Primary school", "H20": "Upper secondary", "H30": "Vocational", "H40": "Short higher education",
              "H50": "Professional bachelor", "H60": "Bachelor", "H70": "Master", "H80": "PhD"}
# STYLISED: typical age at completion and the steps taken on the way to each level
STEP_AGE = {"H10": 16, "H20": 19, "H30": 21, "H40": 22, "H50": 24, "H60": 23, "H70": 25, "H80": 29}
STEPS = {"H10": ["H10"], "H20": ["H10", "H20"], "H30": ["H10", "H30"], "H40": ["H10", "H20", "H40"], "H50": ["H10", "H20", "H50"],
         "H60": ["H10", "H20", "H60"], "H70": ["H10", "H20", "H60", "H70"], "H80": ["H10", "H20", "H60", "H70", "H80"]}
# STYLISED behaviour without a published table behind it
HOME_AT = {18: 0.85, 19: 0.68, 20: 0.50, 21: 0.36, 22: 0.25, 23: 0.16, 24: 0.10}  # share living with parents on 1 January 2008
LEAVE = {18: 0.22, 19: 0.32, 20: 0.36, 21: 0.38, 22: 0.40, 23: 0.42, 24: 0.45}     # yearly chance of leaving the parents' home


def together(a):   # yearly chance that a single woman moves in with a partner
    return 0.05 if a < 20 else 0.15 if a < 25 else 0.17 if a < 30 else 0.13 if a < 35 else 0.09 if a < 40 else 0.055 if a < 50 else 0.03 if a < 60 else 0.012 if a < 70 else 0.003


def apart(a):      # yearly chance that an unmarried couple moves apart
    return 0.12 if a < 25 else 0.09 if a < 30 else 0.06 if a < 40 else 0.035 if a < 50 else 0.02


COHAB_W = lambda a: 0.15 if a < 20 else 1.0 if a < 25 else 1.6 if a < 30 else 1.2 if a < 35 else 0.8 if a < 40 else 0.5 if a < 50 else 0.3 if a < 60 else 0.15 if a < 70 else 0.05
RHO_EDU, BIRTH_PARTNERED, BIRTH_SINGLE = 0.4, 1.6, 0.4   # parent-child link in schooling; births tilt towards women in couples
PARITY = lambda n: (1.0, 2.2, 0.5, 0.2)[n] if n < 4 else 0.05   # a second child is common, a fourth is rare


# ---------- small helpers ----------
def rdate(y):
    return date(y, 1, 1) + days(R.randrange((date(y + 1, 1, 1) - date(y, 1, 1)).days))


def wchoice(items, weights):
    return R.choices(items, weights=weights, k=1)[0]


def alloc(weights, n):
    """Share n out in proportion to the weights (largest remainders), so the starting population matches the table."""
    tot = sum(weights)
    raw = [w * n / tot for w in weights]
    out = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: raw[i] - out[i], reverse=True)[:n - sum(out)]:
        out[i] += 1
    return out


def g5(a):      # age groups of the income table
    return "80-00" if a >= 80 else f"{a // 5 * 5}-{a // 5 * 5 + 4}"


def g10(a):     # age groups of the marriage and divorce tables
    return "U20" if a < 20 else "70OV" if a >= 70 else f"{a // 10 * 10}{a // 10 * 10 + 9}"


# The quick version (N_QUICK people or fewer) and the full one are different people, so they share no number and a merge of
# the two matches nobody. After the 99 a PNR has seven digits: they start with 0 in the quick version and with 1 to 9 in the
# full one. A family number has nine digits, the first never 0 (a program that reads it as a number would lose a digit):
# it starts with 1 in the quick version and with 2 to 9 in the full one.
PNR_RANGE, FAM_RANGE = ((0, 10 ** 6), (10 ** 8, 2 * 10 ** 8)) if N0 <= N_QUICK else ((10 ** 6, 10 ** 7), (2 * 10 ** 8, 10 ** 9))
_drawn, _ids = set(), set()   # the draws so far, and the numbers given out


def squeeze(u, of, span):
    """A draw u from range(of) as a number in the span: the same draws from R as before, in the same order of size."""
    return span[0] + u * (span[1] - span[0]) // of


def new_pnr(sex):
    while True:
        u, last = R.randrange(10 ** 7), R.choice("13579" if sex == 1 else "02468")
        if (u, last) not in _drawn:
            break
    _drawn.add((u, last))
    s = f"99{squeeze(u, 10 ** 7, PNR_RANGE):07d}{last}"
    while s in _ids:
        s = f"99{RP.randrange(*PNR_RANGE):07d}{last}"
    _ids.add(s)
    return s


def new_fam():
    while True:
        u = R.randrange(10 ** 8, 10 ** 9)
        if u not in _drawn:
            break
    _drawn.add(u)
    s = str(squeeze(u - 10 ** 8, 9 * 10 ** 8, FAM_RANGE))
    while s in _ids:
        s = str(RP.randrange(*FAM_RANGE))
    _ids.add(s)
    return s


class P:
    __slots__ = ("pnr", "sex", "born", "died", "mor", "far", "mom", "dad", "kids", "kom", "bop", "civ", "civd", "partner", "spouse", "aegte",
                 "home", "fam", "ie", "land", "ez", "level", "path", "perm", "emp", "tr", "se", "own", "cap", "pens", "n", "w", "stb", "hfk", "debt", "inc", "job", "occ", "freg", "inst", "occl", "nonemp", "selfw", "med", "drug", "led", "ledn", "bfl", "w0", "ld", "jobhome", "stays")

    def __init__(s, sex, born):
        s.pnr, s.sex, s.born, s.died = new_pnr(sex), sex, born, None
        s.mor = s.far = s.aegte = ""
        s.mom = s.dad = s.partner = s.spouse = s.home = None
        s.kids, s.kom, s.bop, s.civ, s.civd, s.fam = [], None, None, "U", None, None
        s.ie, s.land, s.level, s.path = 1, "5100", None, []
        s.ez = R.gauss(0, 1)
        s.perm = 0.55 * s.ez + 0.835 * R.gauss(0, 1)
        s.emp, s.tr, s.se, s.own, s.cap, s.pens = (R.gauss(0, 1) for _ in range(6))
        s.w = 0.5   # had wages last year: 1 yes, 0 no, 0.5 not known yet
        s.w0, s.ld = 0.5, 0   # planted effect: the same without her own load (the answer key), and this year's load (her children, counted to a maximum)
        s.stb = s.hfk = s.debt = None   # citizenship, source of education and a taste for borrowing, drawn when first needed
        s.stays = []       # the homes the person has lived in, each with its first day (homes_register.py)
        s.jobhome = None   # the municipality the person lived in when the job was taken, or last kept after a move home
        s.inc = s.job = s.occ = s.occl = s.nonemp = s.selfw = None   # this year's incomes, workplace, occupation, status without work
        s.freg, s.inst = None, {}   # where the birth was registered (FOEDREG_KODE); the institution of each education in progress
        s.med = s.drug = None   # how prone the person is to each type of medicine, and the usual drug of each type
        s.bfl = None            # the person's share of pension and benefits on top of wages, and six-digit occupations (BFL)
        s.led, s.ledn = (0, 0), False   # this year's unemployment (gross, net) in thousandths of the year, and whether unemployed last year

    def age(s, y):   # age on 31 December of year y
        return y - s.born.year


# ---------- rates from the published tables ----------
def pop(y, sex, a):
    """People of a sex and age on 1 January, averaged over the start and the end of the year."""
    f = lambda yy: sum(C["pop"][str(yy)][str(sex)][c][min(a, 125)] for c in "UGEF")
    return (f(y) + f(y + 1)) / 2


def death_rate(y, sex, a):
    l = C["survivors"][f"{y - 1}:{y}"][SX[sex]]
    if a >= 99:
        return min(0.6, 1.08 * (1 - l[99] / l[98]))   # the table ends at 99
    return 1 - l[a + 1] / l[a]


def birth_rate(y, a):
    b = C["births"][str(y)]
    return (b["D"].get(str(a), 0) + b["P"].get(str(a), 0)) / max(pop(y, 2, a), 1)


def move_rate(y, sex, a):
    a = min(a, 98)
    return C["moves"][str(y)][SX[sex]][a] / max(pop(y, sex, a), 1)


KOMS = sorted(C["kom"])
MAGES = list(range(15, 50))

# ---------- where people live ----------
# The municipality that is written (p.kom) has draws of its own (RU) and is decided in where.py: a household is placed,
# and moves, by the published number of people of each five-year age band in each of the 98 municipalities (FOLK1A),
# the published moves from municipality to municipality (FLY66) and the published spread of immigrants and descendants
# (FOLK1C); Statistics Denmark's five groups of municipalities stay in front for the tilt by education and income.
GRP = K["komgrp"]["kom"]                       # municipality -> group: 1 capital, 2 metropolitan, 3 provincial, 4 commuter, 5 rural
GROUPS = sorted(set(GRP.values()))
BAND = WHERE.BAND                              # five-year age bands; 90 and over together
HIGHER = ("H40", "H50", "H60", "H70", "H80")
DASH = defaultdict(lambda: defaultdict(Counter))   # year -> area -> counts for the dashboard on the page
INSIDE = {k: ("000", GRP[k], f"0{C['kom'][k][2]}") for k in GRP}   # a municipality counts in the country, its group and its region
REGIONS = ["084", "085", "083", "082", "081"]   # Hovedstaden, Sjælland, Syddanmark, Midtjylland, Nordjylland
WHERE.setup(sys.modules[__name__])


def household(p):
    """The person, a partner, and the children living with either of them."""
    heads = [q for q in (p, p.partner) if q is not None]
    return heads + [k for q in heads for k in q.kids if k.home is q]
MAGE_W = [C["births"]["2008"]["D"].get(str(a), 0) + C["births"]["2008"]["P"].get(str(a), 0) for a in MAGES]
IMM_SHARE = {}
for _s in ("1", "2"):
    for _g, _o in C["origin"][_s].items():
        IMM_SHARE[(_s, _g)] = _o.get("4", 0) / max(sum(_o.values()), 1)


def edu_shares(p):
    """Final education of a cohort: read from the table when the cohort is in its late thirties, or as late as the table allows."""
    b = p.born.year
    y = min(Y1, max(Y0, b + 37))
    a = min(max(y - b, 30), 69)
    d = C["education"][str(y)][SX[p.sex]][f"{a // 5 * 5}-{a // 5 * 5 + 4}"]
    lv = {k: d.get(k, 0) for k in LEVELS}
    lv["H20"] += d.get("H35", 0)
    unknown = d.get("H90", 0) / max(sum(lv.values()) + d.get("H90", 0), 1)
    return lv, unknown


def set_education(p):
    """Level from the person's schooling rank, then the dated steps on the way there."""
    lv, unknown = edu_shares(p)
    if p.ie == 2:   # 'not stated' in the table is given to immigrants only (STYLISED)
        g = min(p.age(Y0 - 1) // 5 * 5, 95)
        if R.random() < min(0.8, unknown / max(IMM_SHARE.get((str(p.sex), f"{g}-{g + 4}"), 0.05), 0.02)):
            p.level, p.path = None, []
            return
    u, acc, tot = ND.cdf(p.ez), 0.0, sum(lv.values())
    for k in LEVELS:
        acc += lv[k] / tot
        if u <= acc:
            break
    p.level = k
    field, gap, d, path = R.randrange(7), R.choice([0, 0, 0, 1, 1, 2]), None, []
    for s in STEPS[k]:
        a = STEP_AGE[s] + (gap if s != "H10" else 0) + (R.choice([0, 0, 1]) if s in ("H30", "H40", "H50", "H70", "H80") else 0)
        nd = date(p.born.year + a, 6, R.randint(15, 30))
        d = nd if d is None or nd > d else date(d.year + 1, 6, R.randint(15, 30))
        code = EDU[s][field][0] if s in ("H60", "H70") else R.choice(EDU[s])[0]
        if code == "1010":   # grade 10 comes a year after grade 9: the first step is always grade 9, which the grades register (UDFK) reads
            path.append((d, "1009", s))
            d = d.replace(year=d.year + 1)
        path.append((d, code, s))
    p.path = path


def hfaudd(p, on):
    best = None
    for step in p.path:
        if step[0] <= on:
            best = step
    return best


# ---------- the population on 1 January 2008 ----------
ALL, LOG = [], defaultdict(Counter)
GHOSTS = defaultdict(list)   # mothers who died before 2008, by birth year: [mother id, father id, father, children]


def couple(w, m, married, d=None):
    w.partner, m.partner = m, w
    w.fam = m.fam = new_fam()
    w.home = m.home = None
    if married:
        marry(w, m, d)


def marry(w, m, d):
    w.spouse, m.spouse, w.aegte, m.aegte = m, w, m.pnr, w.pnr
    w.civ = m.civ = "G"
    w.civd = m.civd = d


def move(p, kom, d, y, home=None):
    """Move a person and the children living with them, to a home nobody has lived in or to the home given."""
    home = HOM.new(kom) if home is None else home
    for q in [p] + [k for k in p.kids if k.home is p]:
        WHERE.moved(q, kom, y)   # the shortages of the two municipalities, and the year's count of moves
        q.kom, q.bop = kom, max(d, q.born)   # a child born later in the year than the household's move has lived there since birth
        HOM.lives(q, home, q.bop)


def init():
    p8 = C["pop"]["2008"]
    cells = [(int(s), a, c, p8[s][c][a]) for s in ("1", "2") for c in "UGEF" for a in range(126) if p8[s][c][a]]
    for (sex, a, civ, _), k in zip(cells, alloc([x[3] for x in cells], N0)):
        for _ in range(k):
            p = P(sex, rdate(Y0 - 1 - a))
            p.civ = civ
            ALL.append(p)
    R.shuffle(ALL)
    A = lambda p: p.age(Y0 - 1)
    for p in ALL:   # origin
        g = "100OV" if A(p) >= 100 else f"{A(p) // 5 * 5}-{A(p) // 5 * 5 + 4}"
        o = C["origin"][str(p.sex)][g]
        p.ie = {"5": 1, "4": 2, "3": 3}[wchoice(["5", "4", "3"], [o.get(k, 0) for k in ("5", "4", "3")])]
        if p.ie != 1:
            lst = C["origin_country"]["4" if p.ie == 2 else "3"]
            p.land = wchoice([x[0] for x in lst], [x[2] for x in lst])
    # who lives with their parents
    athome = [p for p in ALL if A(p) < 18 or (p.civ == "U" and A(p) in HOME_AT and R.random() < HOME_AT[A(p)])]
    home = set(map(id, athome))
    adults = [p for p in ALL if id(p) not in home]
    # married couples: pair husbands and wives by age; the few left over have a spouse outside the sandbox
    men = sorted((p for p in adults if p.sex == 1 and p.civ == "G"), key=lambda p: A(p) + R.gauss(0, 3))
    women = sorted((p for p in adults if p.sex == 2 and p.civ == "G"), key=lambda p: A(p) + 2.3 + R.gauss(0, 3))
    for w, m in zip(women, men):
        if abs(A(m) - A(w)) < 25:
            d = rdate(max(min(w.born.year, m.born.year) + 22, Y0 - 1 - R.randrange(0, max(1, min(A(w), A(m)) - 20))))
            couple(w, m, True, min(d, date(Y0 - 1, 12, 31)))
    for p in adults:
        if p.civ in "GFE":
            if p.civd is None:
                p.civd = rdate(R.randint(min(p.born.year + 22, Y0 - 1), Y0 - 1))
            if p.civ == "G" and p.spouse is None:
                p.aegte = new_pnr(3 - p.sex)
    # couples living together unmarried: as many as the family table implies
    fam = C["families"]["2008"]
    n_c = round(N0 * (fam.get("SL", 0) + fam.get("SB", 0)) / sum(sum(p8[s][c]) for s in p8 for c in p8[s]))
    singles_m = defaultdict(list)
    for p in adults:
        if p.sex == 1 and p.partner is None and p.civ != "G" and A(p) >= 18:
            singles_m[A(p)].append(p)
    cand = [p for p in adults if p.sex == 2 and p.partner is None and p.civ != "G" and A(p) >= 18]
    order = sorted(cand, key=lambda p: R.random() ** (1 / COHAB_W(A(p))), reverse=True)   # weighted draw without replacement
    made = 0
    for w in order:
        if made >= n_c:
            break
        ages = [a for a in range(A(w) - 4, A(w) + 10) if singles_m.get(a)]
        if ages:
            a = wchoice(ages, [math.exp(-abs(a - A(w) - 2) / 3) for a in ages])
            couple(w, singles_m[a].pop(R.randrange(len(singles_m[a]))), False)
            made += 1
    for p in adults:
        if p.fam is None:
            p.fam = new_fam()
    for p in adults:   # where they live, and since when
        if p.bop is None:
            d = date(Y0 - 1, 12, 31) - days(int(min(R.expovariate(1 / 7), max(A(p) - 17, 0.2)) * 365))
            for q in (p, p.partner):
                if q is not None:
                    q.bop = max(d, q.born)
    # children at home get a mother and a father
    women_by_age = defaultdict(list)
    men_by_age = defaultdict(list)
    for p in adults:
        (women_by_age if p.sex == 2 else men_by_age)[A(p)].append(p)
    for c in sorted(athome, key=A, reverse=True):
        mother = None
        for _ in range(40):
            cs = women_by_age.get(A(c) + wchoice(MAGES, MAGE_W), [])
            if cs:
                mother = wchoice(cs, [PARITY(len(w.kids)) * (2.5 if w.partner else 1) for w in cs])
                break
        if mother is None:
            mother = R.choice([w for a in range(A(c) + 16, A(c) + 49) for w in women_by_age.get(a, [])])
        father, pt = None, mother.partner
        if pt is not None and A(pt) >= A(c) + 16 and R.random() < 0.85:
            father = pt
        elif R.random() < 0.8:
            ms = [m for a in range(A(mother) - 3, A(mother) + 9) for m in men_by_age.get(a, []) if m is not pt and a >= A(c) + 16]
            father = R.choice(ms) if ms else None
        child_of(c, mother, father)
        c.home, c.bop, c.fam = mother, max(mother.bop, c.born), None
        if mother.ie == 1 or (father is not None and father.ie == 1):
            c.ie, c.land = 1, "5100"
        else:
            c.ie, c.land = (2 if c.ie == 2 else 3), mother.land
    # adults get parents too: a living person of the right age, or a mother and father who died before 2008
    lf, lm = C["survivors"]["2007:2008"]["K"], C["survivors"]["2007:2008"]["M"]
    for p in sorted(adults, key=A):
        if p.ie == 2:
            continue
        m_at = wchoice(MAGES, MAGE_W)
        mother = father = None
        if A(p) + m_at <= 99 and R.random() < lf[A(p) + m_at] / lf[m_at]:
            cs = [w for a in (A(p) + m_at, A(p) + m_at + 1, A(p) + m_at - 1) for w in women_by_age.get(a, []) if len(w.kids) < 5]
            if cs:
                mother = wchoice(cs, [PARITY(len(w.kids)) for w in cs])
        if mother is not None:
            sp = mother.spouse
            if sp is not None and A(sp) >= A(p) + 16 and R.random() < 0.75:
                father = sp
        f_at = max(16, round(m_at + R.gauss(2.5, 3.5)))
        if mother is None:
            pool = [g for b in (p.born.year - m_at - 1, p.born.year - m_at, p.born.year - m_at + 1) for g in GHOSTS[b] if g[3] < 4]
            if pool and R.random() < 0.5:   # a sibling of someone already placed
                g = R.choice(pool)
            else:
                g = [new_pnr(2), None, None, 0]
                GHOSTS[p.born.year - m_at].append(g)
                if A(p) + f_at <= 99 and R.random() < lm[A(p) + f_at] / lm[f_at]:
                    cs = [m for a in (A(p) + f_at, A(p) + f_at + 1, A(p) + f_at - 1) for m in men_by_age.get(a, [])]
                    g[2] = R.choice(cs) if cs else None
                g[1] = g[2].pnr if g[2] is not None else new_pnr(1)
            g[3] += 1
            if g[2] is not None and A(g[2]) < A(p) + 14:   # the first sibling's father is too young for this one (14 in whole years is at least 13 by birth date): a half-sibling, whose father is not in the population
                p.mor, p.far, p.dad = g[0], new_pnr(1), None
            else:
                p.mor, p.far, p.dad = g[0], g[1], g[2]
                if g[2] is not None:
                    g[2].kids.append(p)
        else:
            if father is None and A(p) + f_at <= 99 and R.random() < lm[A(p) + f_at] / lm[f_at]:
                cs = [m for a in (A(p) + f_at, A(p) + f_at + 1, A(p) + f_at - 1) for m in men_by_age.get(a, []) if m is not mother.partner]
                father = R.choice(cs) if cs else None
            child_of(p, mother, father)
            if father is None:
                p.far = new_pnr(1)
    for p in ALL:
        inherit(p)
        set_education(p)
    # where everyone lives on 1 January 2008: household by household, filling each municipality to its published size by age
    WHERE.need_table(Y0 - 1, ALL)
    for p in ALL:
        if p.home is None and p.kom is None:
            ms = household(p)
            k = WHERE.settle(ms, next((q for q in ms[:2] if q.sex == 2), p), Y0 - 1, kin=WHERE.kin(ms))
            WHERE.placed(ms, k, Y0 - 1)
            home = HOM.new(k)
            for q in ms:
                q.kom = k
                HOM.lives(q, home, q.bop)


def child_of(c, mother, father):
    c.mom, c.mor = mother, mother.pnr
    mother.kids.append(c)
    if father is not None:
        c.dad, c.far = father, father.pnr
        father.kids.append(c)


def inherit(c):
    """Schooling rank and earnings potential run in families (STYLISED strength)."""
    ps = [q for q in (c.mom, c.dad) if q is not None]
    if ps:
        c.ez = RHO_EDU * sum(q.ez for q in ps) / len(ps) + math.sqrt(1 - RHO_EDU ** 2) * R.gauss(0, 1)
        c.perm = 0.45 * c.ez + 0.25 * sum(q.perm for q in ps) / len(ps) + 0.8 * R.gauss(0, 1)


# ---------- one year of events ----------
def single_again(p):
    p.partner = None
    p.fam = new_fam()


def die(p, d, y):
    p.died = d
    q = p.partner
    if q is not None:
        if p.spouse is q:
            q.civ, q.civd, q.spouse, q.aegte = "E", d, None, ""
        single_again(q)
    for k in p.kids:
        if k.home is p:
            other = k.dad if k.mom is p else k.mom
            if other is not None and other.died is None:
                k.home = other
                if k.kom != other.kom:
                    k.kom, k.bop = other.kom, d
                HOM.joins(k, other, d)
            else:
                k.home, k.fam = None, new_fam()   # no parent left; under 18 this is a child not living with a parent
                HOM.share(k)
    LOG[y]["deaths"] += 1
    for area in INSIDE[p.kom]:
        DASH[y][area]["deaths"] += 1


def leave_home(p, d, y, far=None):
    p.home, p.fam = None, new_fam()
    if far if far is not None else R.random() < 0.45:   # STYLISED: nearly half leave for another municipality
        move(p, WHERE.settle([p], p, y, origin=p.kom), d, y)
    else:
        HOM.lives(p, HOM.new(p.kom), d)
    p.bop = d
    LOG[y]["left_home"] += 1


def year(y, living):
    # deaths
    for p in living:
        if R.random() < death_rate(y, p.sex, p.age(y)):
            die(p, rdate(y), y)
    living = [p for p in living if p.died is None]
    # births
    by_age = defaultdict(list)
    for p in living:
        if p.sex == 2 and 15 <= p.age(y) <= 49:
            by_age[p.age(y)].append(p)
    boys = sum(C["births"][str(y)]["D"].values()) / (sum(C["births"][str(y)]["D"].values()) + sum(C["births"][str(y)]["P"].values()))
    men = defaultdict(list)
    for p in living:
        if p.sex == 1 and p.partner is None and p.home is None and p.age(y) >= 17:
            men[p.age(y)].append(p)
    born = []
    for a, ws in by_age.items():
        tilt = {id(w): (BIRTH_PARTNERED if w.partner is not None else BIRTH_SINGLE) * PARITY(len(w.kids)) for w in ws}
        mix = sum(tilt.values()) / len(ws)   # the tilts leave the published rate for the age unchanged
        for w in ws:
            if R.random() < birth_rate(y, a) * tilt[id(w)] / mix:
                d = rdate(y)
                c = P(1 if R.random() < boys else 2, d)
                father = w.partner
                if father is None and R.random() < 0.85:
                    ms = [m for aa in range(a - 3, a + 9) for m in men.get(aa, [])]
                    father = R.choice(ms) if ms else None
                child_of(c, w, father)
                if w.home is not None:
                    leave_home(w, d, y, far=False)
                c.home, c.kom, c.bop = w, w.kom, d
                HOM.lives(c, HOM.now(w), d)
                for area in INSIDE[w.kom]:
                    DASH[y][area]["births"] += 1
                if w.ie == 1 or (father is not None and father.ie == 1):
                    c.ie, c.land = 1, "5100"
                else:
                    c.ie, c.land = 3, w.land
                inherit(c)
                set_education(c)
                born.append(c)
                LOG[y]["births"] += 1
    ALL.extend(born)
    living += born
    WHERE.need_table(y, living)
    # couples: divorce and moving apart
    for w in living:
        m = w.partner
        if w.sex != 2 or m is None:
            continue
        married = w.spouse is m
        if married:
            pr = (C["divorce"][str(y)]["2"][g10(w.age(y))] + C["divorce"][str(y)]["1"][g10(m.age(y))]) / 2000
        else:
            pr = apart(w.age(y)) * (0.6 if any(k.dad is m for k in w.kids) else 1)
        if R.random() < pr:
            d = rdate(y)
            if married:
                for q in (w, m):
                    q.civ, q.civd, q.spouse, q.aegte = "F", d, None, ""
                LOG[y]["divorces"] += 1
            else:
                LOG[y]["moved_apart"] += 1
            kids = [k for k in dict.fromkeys(w.kids + m.kids) if k.home in (w, m)]
            single_again(w)
            single_again(m)
            mover = m if R.random() < 0.7 else w
            for k in kids:   # a child stays with its own parent; with both parents in the couple, mostly with the mother
                k.home = (w if R.random() < 0.85 else m) if (k.mom is w and k.dad is m) else (w if k.mom is w else m)
            far = R.random() < 0.25   # STYLISED: one in four moves to another municipality
            move(mover, WHERE.settle([mover] + [k for k in mover.kids if k.home is mover], mover, y, origin=mover.kom) if far else mover.kom, d, y)
    # weddings: couples living together marry at the published rate for unmarried women of the same age
    unm, coh = Counter(), Counter()
    for p in living:
        if p.sex == 2 and p.civ != "G" and p.age(y) >= 18:
            unm[g10(p.age(y))] += 1
            coh[g10(p.age(y))] += p.partner is not None
    for w in living:
        m = w.partner
        if w.sex == 2 and m is not None and w.spouse is None and m.spouse is None and w.civ != "G" and m.civ != "G":
            g = g10(w.age(y))
            if R.random() < min(0.6, C["marry"][str(y)]["2"][g] / 1000 * unm[g] / max(coh[g], 1)):
                marry(w, m, rdate(y))
                LOG[y]["weddings"] += 1
                for area in INSIDE[w.kom]:
                    DASH[y][area]["marriages"] += 1
    # moving in together
    free = defaultdict(list)
    for p in living:
        if p.sex == 1 and p.partner is None and p.civ != "G" and p.age(y) >= 18:
            free[p.age(y)].append(p)
    for w in living:
        a = w.age(y)
        if w.sex == 2 and w.partner is None and w.civ != "G" and a >= 18 and R.random() < together(a):
            cs = [m for aa in range(a - 6, a + 13) for m in free.get(aa, []) if m is not w.dad and m.mom is not w and (m.mom is None or m.mom is not w.mom)]
            if not cs:
                continue
            m = wchoice(cs, [math.exp(-abs(m.age(y) - a - 2) / 3) * WHERE.near(w, m, y) for m in cs])
            free[m.age(y)].remove(m)
            d = rdate(y)
            stay, mover = (w, m) if R.random() < 0.5 else (m, w)
            kids = [k for q in (w, m) for k in q.kids if k.home is q]
            w.partner, m.partner = m, w
            w.fam = m.fam = new_fam()
            if stay.home is not None:   # they begin in the home of somebody's parents
                HOM.share(stay)
            for q in (w, m):
                if q.home is not None:
                    q.home = None
                    LOG[y]["left_home"] += 1
            stay.bop = d if stay.bop is None else stay.bop
            move(mover, stay.kom, d, y, HOM.now(stay))
            LOG[y]["moved_in_together"] += 1
    # leaving the parents' home
    for p in living:
        if p.home is not None:
            a = p.age(y)
            if a >= 25 or (a in LEAVE and R.random() < LEAVE[a]):
                leave_home(p, rdate(y), y)
    # moves between municipalities: one draw per family, at the rate for the identifying person's age and sex, less the
    # moves of the year that have been made already (leaving home, breaking up, moving in together): see where.py
    for p in WHERE.who_moves(y, living):
        d = date(y, 1, 1) + days(RU.randrange((date(y + 1, 1, 1) - date(y, 1, 1)).days))   # from the stream of where people live
        k = WHERE.settle(household(p), p, y, origin=p.kom)
        home = HOM.new(k)
        for q in (p, p.partner):
            if q is not None:
                move(q, k, d, y, home)
                LOG[y]["moves"] += 1 + sum(1 for c in q.kids if c.home is q)
    return living


# ---------- writing the registers ----------
def statsb(p):
    if p.stb is None:   # Danish origin: Danish; others: Danish with the published share for their origin and age, else the country of origin
        p.stb = "5100"
        if p.ie != 1:
            c = C["citizenship"]["4" if p.ie == 2 else "3"][str(min(max(p.age(Y0 - 1), 0) // 10 * 10, 80))]
            if RX.random() >= c["DANSK"] / max(c["DANSK"] + c["UDLAND"], 1):
                p.stb = p.land
    return p.stb


def fm_mark(p):
    h = p.home
    if h is None:
        return 6
    o = h.partner
    if h is p.mom:
        return 1 if (o is not None and o is p.dad) else 2 if o is not None else 3
    return 1 if (o is not None and o is p.mom) else 4 if o is not None else 5


def bef(y, living):
    fams = defaultdict(list)
    for p in living:
        if p.home is not None:
            assert p.home.died is None and p.age(y) < 25 and p.civ == "U" and not p.kids and p.partner is None, "child at home breaks the rules"
            p.kom = p.home.kom
        fams[p.home.fam if p.home is not None else p.fam].append(p)
    new_codes = y >= 2015   # the family types were recoded from the file for 31 December 2015
    rows = []
    for fid, ms in fams.items():
        heads = [p for p in ms if p.home is None]
        assert 1 <= len(heads) <= 2, "a family has one or two adults"
        kids = len(ms) - len(heads)
        if len(heads) == 2:
            w = next(p for p in heads if p.sex == 2)
            m = w.partner
            ftype = (7 if new_codes else 1) if w.spouse is m else 3 if any(k.dad is m for k in w.kids) else 4
            ident, hus = w, 3 if w.spouse is m else 4
        else:
            ident = heads[0]
            ftype = (10 if ident.age(y) < 18 else 9) if new_codes else 5
            hus = 5 if ident.age(y) < 18 else ident.sex
        for p in ms:
            if p.freg is None:
                p.freg = p.land if p.ie == 2 else f"{int(p.kom):04d}"
            plads = 3 if p.home is not None else 1 if p is ident else 2
            rows.append([p.pnr, p.born.isoformat(), p.age(y), p.sex, p.kom, C["kom"][p.kom][2], p.bop.isoformat(), p.civ,
                         p.civd.isoformat() if p.civd and p.civ != "U" else "", fid, ftype, plads, len(ms), kids, p.mor, p.far, p.aegte,
                         p.partner.pnr if p.partner is not None else "", p.ie, p.land, fm_mark(p), hus, len(ms), kids, statsb(p), p.freg])
    rows.sort(key=lambda r: r[0])
    return rows


def udda(y, everyone):
    ref = date(y, 9, 30)
    rows = []
    for p in everyone:
        if p.born <= ref and (p.died is None or p.died > ref):
            h = hfaudd(p, ref)
            if h is not None:
                kilde = 15
                if p.ie == 2 and h[0].year < Y0:   # STYLISED: an education an immigrant had before 2008 counts as brought along
                    if p.hfk is None:   # 3 reported, 9 imputed: the codes for information collected up to 2006
                        p.hfk = 3 if RX.random() < 0.6 else 9
                    kilde = p.hfk
                udd = start = inst = ""
                nxt = next((st for st in p.path if st[0] > ref), None)
                if nxt is not None:
                    b = max(date(nxt[0].year - DUR[nxt[2]], 9, 1), date(h[0].year, 9, 1))
                    if b <= ref:
                        udd, start = nxt[1], b.isoformat()
                        if nxt[0] not in p.inst:
                            p.inst[nxt[0]] = f"{int(p.kom):03d}{nxt[2][1]}{RI.randrange(1, 3):02d}"
                        inst = p.inst[nxt[0]]
                alm = next((st for st in reversed(p.path) if st[0] <= ref and st[2] in ("H10", "H20")), None)
                erh = next((st for st in reversed(p.path) if st[0] <= ref and st[2] not in ("H10", "H20")), None)
                rows.append([p.pnr, h[1], h[0].isoformat(), kilde, udd, start, inst, alm[1] if alm else "", alm[0].isoformat() if alm else "",
                             erh[1] if erh else "", erh[0].isoformat() if erh else ""])
    rows.sort(key=lambda r: r[0])
    return rows


def qfun(c, signed=False):
    """Quantile function of an income among those who have it, built to pass through the published quartiles and median
    and to give the published mean. Between the quartiles it is a straight line; the bottom and top quarters are power curves."""
    q1, m, q3, mean = (c.get(k) for k in ("q1_with", "median_with", "q3_with", "mean_with"))
    if None in (q1, m, q3, mean):
        return None
    if not q1 <= m <= q3:
        return lambda u: mean
    clamp = lambda x, lo, hi: max(lo, min(hi, x))
    low = q1 - 2 * max(m - q1, abs(q1) / 2, 1) if signed else 0.0           # the smallest value
    cb = clamp((m - q1) / (q1 - low), 0.25, 4) if q1 > low else 1.0
    below = low + (q1 - low) / (cb + 1)                                      # mean of the bottom quarter
    top = (mean - 0.25 * (below + (q1 + m) / 2 + (m + q3) / 2)) / 0.25       # mean the top quarter must have
    if top <= q3:                                                            # the mean is lower than the quartiles allow: keep the quartiles
        top = q3 + 0.05 * max(q3 - m, 1)
    ct = clamp(2 * (top - q3) / max(q3 - m, 1e-9), 0.3, 6)

    def q(u):
        if u < 0.25:
            return low + (q1 - low) * (u / 0.25) ** cb
        if u < 0.5:
            return q1 + (m - q1) * (u - 0.25) / 0.25
        if u < 0.75:
            return m + (q3 - m) * (u - 0.5) / 0.25
        return q3 + (top - q3) * (ct + 1) * ((u - 0.75) / 0.25) ** ct
    return q


def wealth(y, living, owner, borrower):
    """Assets and debts on 31 December for people aged 18 or more, by the published distributions for sex and age group.
    The table starts in 2014; earlier years use 2014 scaled by average disposable income (STYLISED)."""
    yy = str(max(y, 2014))
    scale = 1.0
    if y < 2014:
        avg = lambda t: sum(c["100"]["mean_all"] * c["100"]["people_all"] for s in "MK" for c in C["income"][str(t)][s].values() if c.get("100", {}).get("mean_all") is not None) / \
            sum(c["100"]["people_all"] for s in "MK" for c in C["income"][str(t)][s].values() if c.get("100", {}).get("mean_all") is not None)
        scale = avg(y) / avg(2014)
    grp = lambda a: "1824" if a < 25 else "9099" if a >= 90 else f"{a // 5 * 5}{a // 5 * 5 + 4}"
    pt = lambda p: 0.6 if p.partner is not None else 0
    cells = defaultdict(list)
    for p in living:
        if p.age(y) >= 18:
            if p.debt is None:
                p.debt = RX.gauss(0, 1)
            p.debt = 0.9 * p.debt + 0.436 * RX.gauss(0, 1)
            cells[(p.sex, grp(p.age(y)))].append((p, [RX.gauss(0, 1) for _ in range(6)]))
    # who holds each kind of wealth, and who holds more: home owners are the people with imputed rent and interest (STYLISED)
    has = {"FGB1": lambda p, n: 0.5 * p.cap + 0.3 * p.perm + n[0], "FGB2": lambda p, n: p.cap + 0.3 * p.perm + 0.5 * n[1], "FGB3": lambda p, n: p.cap + 0.4 * p.perm + 0.3 * n[1],
           "FGB4": lambda p, n: 0.8 * p.cap + 0.4 * p.perm + 0.5 * n[2], "FGB5": lambda p, n: p.cap + n[3],
           "FGA1": lambda p, n: p.own + 0.4 * p.perm + pt(p) + 10 * (p.pnr in owner),      # people with imputed rent own their home
           "FGA3": lambda p, n: 0.6 * p.own + 0.6 * p.cap + n[4], "FGA4": lambda p, n: 0.5 * p.own + 0.7 * p.cap + 0.3 * p.se + n[5],
           "FGD1": lambda p, n: p.own + 0.3 * n[0] + pt(p) + 3 * (p.pnr in borrower) + 5 * (p.pnr in owner), "FGD2": lambda p, n: p.own + n[1], "FGD3": lambda p, n: 0.5 * p.own + n[2], "FGE": lambda p, n: p.debt - 0.2 * p.perm}
    amt = {"FGB1": lambda p, n: 0.6 * p.cap + 0.4 * p.perm + 0.3 * n[1], "FGB2": lambda p, n: p.cap + 0.3 * n[2], "FGB3": lambda p, n: p.cap + 0.3 * p.perm + 0.3 * n[3],
           "FGB4": lambda p, n: p.cap + 0.3 * p.perm + 0.3 * n[4], "FGB5": lambda p, n: p.cap + n[5], "FGA1": lambda p, n: 0.6 * p.own + 0.5 * p.perm + 0.3 * n[0],
           "FGA3": lambda p, n: 0.5 * p.own + 0.5 * p.cap + 0.5 * n[1], "FGA4": lambda p, n: 0.5 * p.cap + 0.5 * p.se + 0.5 * n[2],
           "FGD1": lambda p, n: 0.5 * p.own + 0.4 * p.perm + 0.4 * n[3], "FGD2": lambda p, n: 0.5 * p.own + n[4], "FGD3": lambda p, n: n[5], "FGE": lambda p, n: p.debt + 0.3 * p.perm + 0.3 * n[0]}
    out = {}
    for (sex, g), L in cells.items():
        cal = C["wealth"][yy][SX[sex]][g]
        v = {p.pnr: dict.fromkeys(WEALTH, 0) for p, _ in L}
        for var, types in WEALTH.items():
            for t in types:
                c = cal.get(t) or {}
                if not c.get("people_all") or not c.get("people_with"):
                    continue
                q = qfun(c)
                k = min(len(L), round(c["people_with"] / c["people_all"] * len(L)))
                if q is None or k == 0:
                    continue
                chosen = sorted(sorted(L, key=lambda pn: has[t](*pn), reverse=True)[:k], key=lambda pn: amt[t](*pn))
                for r, (p, _) in enumerate(chosen):
                    amount = round(scale * q((r + 0.5) / k))
                    v[p.pnr][var] += amount
                    if var == "KOEJD":
                        OWN.part(y, p.pnr, t, amount)                 # its parts, for FORMEJER
        out.update(v)
    return out


def ind(y, living):
    for p in living:   # each person's luck moves slowly from year to year (STYLISED)
        p.emp = 0.85 * p.emp + 0.527 * R.gauss(0, 1)
        p.tr = 0.8 * p.tr + 0.6 * R.gauss(0, 1)
        p.se = 0.93 * p.se + 0.37 * R.gauss(0, 1)
        p.own = 0.97 * p.own + 0.243 * R.gauss(0, 1)
        stud = 1 if p.path and p.path[-1][2] != "H10" and p.path[-1][0].year > y and p.age(y) >= 16 else 0   # still on the way to a final education after school; a year in grade 10 does not count
        baby = [k.born.year for k in p.kids if k.born.year in (y, y - 1)]            # a child born this year or last
        leave = (1.0 if y in baby else 0.5 if baby else 0) if p.sex == 2 else (0.3 if y in baby else 0)
        teen = 0.35 * (p.age(y) - 17) if p.age(y) < 20 else 0                        # a 15-year-old earns less than a 19-year-old
        p.n = [R.gauss(0, 1) for _ in range(7)] + [stud, leave, teen]
        if PLANT:
            p.ld = min(sum(1 for k in p.kids if k.born.year <= y), LOAD_MAX) if p.sex == LOAD_SEX else 0
    pt = lambda p: 0.6 if p.partner is not None else 0
    # who has each income, and who has more of it: students earn little and get grants, a birth means leave (STYLISED)
    has = {"LOENMV_13": lambda p: 0.6 * p.perm + 0.8 * p.emp - 0.3 * p.n[7] + p.n[9] + 1.4 * (p.w - 0.5), "NETOVSKUD_13": lambda p: p.se,
           "OFF_OVERFORSEL_13": lambda p: -(0.5 * p.perm + p.emp) + 0.4 * p.n[1] + 2.5 * p.n[7] * (p.age(y) >= 18) + 2.5 * p.n[8],
           "PRIVAT_PENSION_13": lambda p: 0.5 * p.perm + 0.9 * p.pens,
           "FORMUEINDK_BRUTTO": lambda p: p.cap + 0.3 * p.perm, "LEJEV_EGEN_BOLIG": lambda p: p.own + 0.4 * p.perm + pt(p),
           "RENTUDGPR": lambda p: p.own + 0.3 * p.n[5] + pt(p)}
    amt = {"LOENMV_13": lambda p: 0.85 * p.perm + 0.3 * p.tr + 0.2 * p.emp - 1.6 * p.n[7] - 0.9 * p.n[8] + p.n[9], "NETOVSKUD_13": lambda p: 0.6 * p.perm + 0.8 * p.n[0],
           "OFF_OVERFORSEL_13": lambda p: (0.3 * p.n[2] if p.n[7] else -(0.6 * p.perm + 0.8 * p.emp) + 0.5 * p.n[2]) + 0.8 * p.n[8],
           "PRIVAT_PENSION_13": lambda p: 0.7 * p.perm + 0.7 * p.pens,
           "FORMUEINDK_BRUTTO": lambda p: p.cap + 0.3 * p.perm + 0.3 * p.n[3], "LEJEV_EGEN_BOLIG": lambda p: 0.6 * p.own + 0.5 * p.perm + 0.4 * p.n[4],
           "RENTUDGPR": lambda p: 0.5 * p.own + 0.4 * p.perm + 0.5 * p.n[6]}
    if PLANT:
        # PLANTED (planted.json): a mother's effective earnings potential is lower by KAPPA for each child. It stands in for
        # p.perm in the two wage scores here and in hourly(), nowhere else; p.perm itself is never changed. hw and aw are the two
        # scores above as functions of the potential (e) and of last year's work (w), so that the answer key can ask what a
        # person's wages would be without her own load. STYLISED: a step per child that never fades and is the same for every mother.
        hw = lambda p, e, w: 0.6 * e + 0.8 * p.emp - 0.3 * p.n[7] + p.n[9] + 1.4 * (w - 0.5)
        aw = lambda p, e: 0.85 * e + 0.3 * p.tr + 0.2 * p.emp - 1.6 * p.n[7] - 0.9 * p.n[8] + p.n[9]
        has["LOENMV_13"] = lambda p: hw(p, p.perm - KAPPA * p.ld, p.w)
        amt["LOENMV_13"] = lambda p: aw(p, p.perm - KAPPA * p.ld)
    cells = defaultdict(list)
    for p in living:
        if p.age(y) >= 15:
            cells[(p.sex, g5(p.age(y)))].append(p)
    rows, done = [], []
    cols = [v[0] for v in SCHEMA["IND"][3][1:] if in_file(v, y) and v[0] not in PARTS and v[0] not in INP.NEW]   # INP.after adds those at the end
    for (sex, g), L in cells.items():
        cal = C["income"][str(y)][SX[sex]][g]
        v = {p.pnr: dict.fromkeys(INC, 0) for p in L}
        for var, t in INC.items():
            c = cal.get(t) or {}
            if not c.get("people_all") or not c.get("people_with"):
                continue
            q = qfun(c, signed=var in ("NETOVSKUD_13", "FORMUEINDK_BRUTTO"))
            k = min(len(L), round(c["people_with"] / c["people_all"] * len(L)))
            if q is None or k == 0:
                continue
            chosen = sorted(sorted(L, key=has[var], reverse=True)[:k], key=amt[var])
            for r, p in enumerate(chosen):
                v[p.pnr][var] = round(q((r + 0.5) / k))
            if PLANT and var == "LOENMV_13":
                # The answer key: the wages each person would have with her own load removed and everyone else as they are.
                # Her place among the others in the two sorted lists, then the same published quantile. For a person without
                # a load this is the wage already dealt, which checks() verifies for every one of them.
                hs = {p.pnr: has[var](p) for p in L}
                am = {p.pnr: amt[var](p) for p in chosen}
                hsort, asort, last = sorted(hs.values()), sorted(am.values()), min(chosen, key=lambda p: hs[p.pnr])
                for p in L:
                    h0 = hw(p, p.perm, p.w0)
                    if len(L) - bisect.bisect_right(hsort, h0) - (hs[p.pnr] > h0) >= k:   # k others would still come before her
                        continue
                    a0, out = aw(p, p.perm), am.get(p.pnr, am[last.pnr])                # she takes her own place, or that of the last person chosen
                    v[p.pnr]["key"] = round(q((bisect.bisect_left(asort, a0) - (out < a0) + 0.5) / k))
        tot = {}
        for p in L:
            x = v[p.pnr]
            x["ERHVERVSINDK_13"] = x["LOENMV_13"] + x["NETOVSKUD_13"]
            tot[p.pnr] = x["PERINDKIALT_13"] = x["ERHVERVSINDK_13"] + x["OFF_OVERFORSEL_13"] + x["PRIVAT_PENSION_13"] + x["FORMUEINDK_BRUTTO"]
        # taxes: a flat rate above an allowance (STYLISED shape), set so that the average matches the published average tax
        allow = 0.15 * sorted(tot.values())[len(tot) // 2]
        base = sum(max(0, t - allow) for t in tot.values()) / len(L)
        rate = min(0.7, ((cal.get("255") or {}).get("mean_all") or 0) / base) if base > 0 else 0
        for p in L:
            x = v[p.pnr]
            x["SKATMVIALT_13"] = round(rate * max(0, tot[p.pnr] - allow))
            x["DISPON_13"] = x["PERINDKIALT_13"] + x["LEJEV_EGEN_BOLIG"] - x["RENTUDGPR"] - x["SKATMVIALT_13"]
            p.w = 1 if x["LOENMV_13"] > 0 else 0   # people who worked last year mostly work this year
            if PLANT:
                key = x.pop("key", 0)
                p.w0 = 1 if key > 0 else 0
                if p.ld:
                    KEY.append([p.pnr, y, p.ld, min(k.born.year for k in p.kids), x["LOENMV_13"], key, x["NETOVSKUD_13"]])
                else:
                    KEYCHECK["men" if p.sex == 1 else "women without a load"] += 1
                    KEYCHECK["differ"] += key != x["LOENMV_13"] or p.w0 != p.w
            done.append((p.pnr, x))
            p.inc = x
    held = wealth(y, living, {k for k, x in done if x["LEJEV_EGEN_BOLIG"] > 0}, {k for k, x in done if x["RENTUDGPR"] > 0})
    for pnr, x in done:
        if True:
            x.update(held.get(pnr) or dict.fromkeys(WEALTH, 0))
            x["EJENDOMSVURDERING"] = x["KOEJD"]
            x["QAKTIVF_NY05"] = x["BANKAKT"] + x["KURSAKT"] + x["OBLAKT"] + x["PANTAKT"] + x["KOEJD"]
            x["QPASSIVN"] = x["BANKGAELD"] + x["OBLGAELD"] + x["PANTGAELD"]
            x["FORMREST_NY05"] = x["QAKTIVF_NY05"] - x["QPASSIVN"]
            x.update(LOENMV=x["LOENMV_13"], NETOVSKUD=x["NETOVSKUD_13"], ERHVERVSINDK=x["ERHVERVSINDK_13"],
                     FORMUEINDK_NY=x["FORMUEINDK_BRUTTO"] + x["LEJEV_EGEN_BOLIG"], DISPON_NY=x["DISPON_13"],
                     PERSONINDK=x["ERHVERVSINDK_13"] + x["OFF_OVERFORSEL_13"] + x["PRIVAT_PENSION_13"], INDESTPI=x["BANKAKT"] + x["OBLAKT"] + x["PANTAKT"], RESUINK_13=0,
                     BRUTTO=x["PERINDKIALT_13"], PERINDKIALT=x["PERINDKIALT_13"], ERHVERVSINDK_GL=x["ERHVERVSINDK_13"], NETOVSKUD_GL=x["NETOVSKUD_13"],
                     OVERFORSINDK=x["OFF_OVERFORSEL_13"] + x["PRIVAT_PENSION_13"], QRENTUD2=x["RENTUDGPR"])
            rows.append([pnr] + [x[n] for n in cols])
    rows.sort(key=lambda r: r[0])
    return rows


# ---------- unemployment ----------
UAGE = lambda a: "16-24" if a < 25 else "6099" if a >= 60 else f"{a // 5 * 5}-{a // 5 * 5 + 4}"   # age groups of the unemployment tables


def in_education(p, y):
    """A student with low wages: status 310 in AKM."""
    return bool(p.n[7]) and p.inc["LOENMV_13"] < 0.6 * (C["income"][str(y)][SX[p.sex]][g5(p.age(y))].get("115", {}).get("median_with") or 1e12)


def unemployment(y, living):
    """The share of the year each person was unemployed, gross and net, laid over the incomes already drawn.

    How many people are unemployed for a tenth, two tenths ... of the year is the published number by sex and age (AUL02),
    scaled by the sandbox's people of that sex and age against Denmark's. STYLISED: who they are
    - people with public transfers and less than a full year's wages, more often those unemployed the year before, and
    more often in the groups of municipalities and the regions that are behind their published number (AUL01, RAS400) - and who among
    them spends part of the time in activation; the size of that part is the published one."""
    U = C["unemployment"]
    full = sorted(p.inc["LOENMV_13"] for p in living if p.inc is not None and 30 <= p.age(y) <= 59 and p.inc["LOENMV_13"] > 0)
    typical = full[len(full) // 2]   # a typical full year's wages
    cells = defaultdict(list)
    for p in living:
        p.ledn, p.led = p.led[0] > 0, (0, 0)
        if p.inc is not None and 16 <= p.age(y) <= 66:
            cells[(SX[p.sex], UAGE(p.age(y)))].append(p)
    # how much full-time unemployment each group of municipalities and each region should end up with: the published number per person aged 16 to 64
    n1664 = Counter(a for p in living if 16 <= p.age(y) <= 64 for a in INSIDE[p.kom][1:])
    ar = C["areas"][str(y)]
    quota = {k: ar[k]["unemployment"][0] / ar[k]["employment"][1] * n1664[k] for k in GROUPS + REGIONS}
    got = Counter()
    for (s, g), ps in sorted(cells.items()):
        t = U["bands"][str(y)][s][g]
        done = sum(got[k] for k in GROUPS) / sum(quota[k] for k in GROUPS)
        lean = {k: min(4.0, max(0.25, (quota[k] - got[k]) / (quota[k] * (1 - done)))) ** 2 if done < 0.97 else 1.0 for k in quota}   # areas behind their number come first
        lo, hi = (60, 66) if g == "6099" else (int(g[:2]), int(g[3:]))
        scale = len(ps) / sum(pop(y, 1 if s == "M" else 2, a) for a in range(lo, hi + 1))   # the sandbox's people of that sex and age over Denmark's
        room = {}   # the largest share of the year the person's incomes leave room for
        for p in ps:
            x = p.inc
            if in_education(p, y) or p.nonemp in (321, 323) or x["NETOVSKUD_13"] > max(x["LOENMV_13"], x["OFF_OVERFORSEL_13"] + x["PRIVAT_PENSION_13"], 0):
                continue
            r = min(1.0, x["OFF_OVERFORSEL_13"] / (0.4 * typical), 1.5 - x["LOENMV_13"] / typical)
            if r > 0:
                room[p] = r
        order = {p: RV.random() ** (1 / ((3.0 if p.ledn else 1.0) * lean[GRP[p.kom]] * lean[INSIDE[p.kom][2]])) for p in room}
        left = sorted(room, key=order.get, reverse=True)
        act = min(1.0, U["activation"][str(y)][s][g] / 0.55)   # chance of time in activation; such a person spends 20 to 90% of the time there
        for b in range(9, -1, -1):   # from those unemployed nearly all year down to a few weeks
            lo, n = b / 10, t["people"][b] * scale
            n = int(n) + (RV.random() < n - int(n))
            if n == 0 or not left:
                continue
            mean = min(max((t["fulltime"][b] / t["people"][b] - lo) * 10, 0.05), 0.95)   # published average within the tenth
            fit = [p for p in left if room[p] >= lo][:n]
            if len(fit) < n:   # too few with that much room: then those with the most
                took = set(map(id, fit))
                fit += sorted((p for p in left if id(p) not in took), key=room.get, reverse=True)[:n - len(fit)]
            for p in fit:
                gross = max(1, min(1000, round(1000 * (lo + RV.random() ** ((1 - mean) / mean) / 10))))
                net = round(gross * (1 - RV.uniform(0.2, 0.9))) if RV.random() < act else gross
                p.led = (gross, net)
                for a in INSIDE[p.kom][1:]:
                    got[a] += gross / 1000
            took = set(map(id, fit))
            left = [p for p in left if id(p) not in took]


# ---------- jobs and firms ----------
import work_geo as WG   # where people work: the municipality of a workplace, and the workplace of a job seeker (published home-to-work table)
SIZES = {"1": (1, 1), "2-4": (2, 4), "5-9": (5, 9), "10-19": (10, 19), "20-49": (20, 49), "50-99": (50, 99), "130": (100, None)}
DB07 = defaultdict(list)
for _c, _t, _s in K["db07"]:
    DB07[_s].append(_c)
# STYLISED: the kind of work (first digit of the occupation code) people with each education level do
MAJOR = {"H10": {9: .30, 5: .25, 8: .15, 4: .10, 7: .10, 3: .05, 6: .03, 1: .02}, "H20": {5: .30, 4: .25, 9: .15, 3: .15, 2: .05, 8: .05, 1: .05},
         "H30": {7: .30, 5: .22, 4: .15, 8: .12, 3: .10, 9: .05, 6: .03, 1: .03}, "H40": {3: .55, 4: .15, 2: .15, 1: .08, 5: .07},
         "H50": {2: .65, 3: .22, 1: .08, 4: .05}, "H60": {2: .50, 3: .25, 4: .12, 1: .08, 5: .05}, "H70": {2: .75, 1: .13, 3: .10, 4: .02},
         "H80": {2: .88, 1: .10, 3: .02}, None: {9: .40, 5: .25, 8: .15, 7: .10, 4: .10}}
SEP = lambda a: 0.32 if a < 25 else 0.22 if a < 35 else 0.14 if a < 50 else 0.10      # STYLISED: yearly chance of changing workplace
CLOSE = lambda t: 0.08 if t < 5 else 0.04 if t < 20 else 0.01                         # STYLISED: yearly chance that a workplace closes
SOCIO_EMP = {"1": 131, "2": 132, "3": 133, "4": 134, "5": 134, "6": 134, "7": 134, "8": 134, "9": 135}
# STYLISED: status of people under 60 whose main income is transfers, by age (unemployed, 210, comes from ARLEDGR_NETTO instead)
NONEMP = {"young": {330: .30, 220: .15, 321: .05, 410: .25}, "prime": {330: .20, 220: .15, 321: .30, 410: .10}}
WPS = []      # workplaces that are open
BESKST = {114: "01", 210: "10", 220: "11", 321: "07", 322: "07", 323: "09", 330: "12", 310: "08", 410: "08", 420: "08"}   # SOCIO13 -> BESKST13; employees are 04
PARTS = ("DAGPENGE_KONTANT_13", "OFFPENS_EFTERLON_13", "OVRIG_OVERFORSEL_13", "QEFTLON", "STIP", "QPENSIALT", "ANDOVERFORSEL")   # of OFF_OVERFORSEL_13: added to IND once the year's status is known
BROAD = {}    # id of a job's row in IDAN -> the job's broad wage in the year, as the months in BFL add up to
START = {}    # id of a job's row in IDAN -> the day of the year the job starts on (0 is 1 January); for the monthly file, BFL
WPKOM = {}    # serial number of a workplace -> its municipality
_nos = set()


def new_no(digits=8):
    while True:
        s_ = str(RJ.randrange(10 ** (digits - 1), 10 ** digits))
        if s_ not in _nos:
            _nos.add(s_)
            return s_


class Wp:
    __slots__ = ("lbnr", "arbnr", "cvr", "kom", "db07", "sec", "target", "staff", "pay")

    def __init__(s, target, sec, kom, cvr=None):
        s.lbnr, s.arbnr, s.cvr = new_no(9), new_no(10), cvr or new_no(8)
        s.kom = kom
        s.sec, s.db07 = sec, RJ.choice(DB07[sec])
        s.target, s.staff, s.pay = target, 0, 0


def size_class(t):
    return next(c for c, (lo, hi) in SIZES.items() if t >= lo and (hi is None or t <= hi))


def open_workplaces(jobs_needed, y):
    """Open workplaces until there is room for everyone. Jobs are shared between small and large workplaces, between
    industries and between municipalities, as in the published tables: each new workplace goes to the industry that is
    furthest below its share, and to the municipality that is furthest below its share of the year's jobs and still
    lacks as many jobs as the workplace has (work_geo.workplace_kom, which also says what happens when none does).
    The workplaces of 100 or more are spread by themselves: each municipality gets its share of the jobs at large
    workplaces, so that one large workplace does not take all the jobs of a municipality.
    A workplace of 100 or more has no fixed cap: it is as large as the published average size asks for."""
    sz, sec_n = C["workplace_size"], C["industry"][str(y)]
    secs = [k for k in sec_n if k in DB07]
    tot_s, tot_j = sum(sec_n[k] for k in secs), sum(v["ANSATTE"] for v in sz.values())
    big = sz["130"]["ANSATTE"] / sz["130"]["ARBSTED"]
    room, by_sec, by_kom, big_kom = Counter(), Counter(), Counter(), Counter()
    for w in WPS:
        room[size_class(w.target)] += w.target
        by_sec[w.sec] += w.target
        by_kom[w.kom] += w.target
        if w.target >= 100:
            big_kom[w.kom] += w.target
    more = 1.0   # what the smaller classes get on top when large workplaces could not be opened
    for c in sorted(SIZES, key=lambda c: -SIZES[c][0]):   # the largest first, so they spread over the large industries
        lo, hi = SIZES[c]
        quota = jobs_needed * sz[c]["ANSATTE"] / tot_j * (more if hi else 1.0)
        while room[c] < quota - (lo if hi else big) / 2:   # STYLISED: a large workplace is opened when half an average one is missing
            t = RJ.randint(lo, hi) if hi else int(100 + RJ.expovariate(1 / (big - 100)))   # no fixed cap on a large workplace, and it is not cut to what the year still lacks
            kom, t = WG.workplace_kom(t, t if hi else big / 2, jobs_needed, by_kom, y, RJ, None if hi else (big_kom, quota))   # a large one may be cut to the jobs of its size class that its municipality lacks, not below half an average one
            if kom is None:   # a workplace of 100 or more that no municipality can hold (a small sandbox): its jobs go to the smaller classes, in proportion
                more = 1 + max(0.0, quota - room[c]) / (jobs_needed - quota)
                break
            t = t if hi else max(100, t)
            if not hi:
                big_kom[kom] += t
            total = sum(by_sec.values()) + t
            sec = max(secs, key=lambda k: sec_n[k] / tot_s * total - by_sec[k] + RJ.random())
            cvr = None
            if t >= 10 and RJ.random() < 0.25:   # STYLISED: a quarter of the larger workplaces belong to a firm that already has one
                same = [w for w in WPS if w.target >= 10]
                cvr = RJ.choice(same).cvr if same else None
            WPS.append(Wp(t, sec, kom, cvr))
            room[c] += t
            by_sec[sec] += t
            by_kom[kom] += t


def occupation(p, y):
    """A four-digit occupation: the kind of work follows the education level, the code within it the published numbers of employees."""
    h = hfaudd(p, date(y, 12, 31))
    lvl = h[2] if h else None
    if p.occ is None or lvl != p.occl:
        yy = str(min(max(y, 2013), Y1))
        table = C["occupation"][yy][SX[p.sex]]
        while True:
            m = RJ.choices(list(MAJOR[lvl]), weights=list(MAJOR[lvl].values()))[0]
            if m != 1 or p.age(y) >= 28:   # nobody manages before 28
                break
        codes = [c for c in table if c[0] == str(m) and table[c].get("n")]
        p.occ, p.occl = RJ.choices(codes, weights=[table[c]["n"] for c in codes])[0], lvl
    return p.occ


def hourly(p, y):
    yy = str(min(max(y, 2013), Y1))
    t = C["occupation"][yy][SX[p.sex]]
    v = t.get(p.occ, {}).get("hourly")
    if v is None:
        same = [t[c]["hourly"] for c in t if c[0] == p.occ[0] and t[c].get("hourly")]
        v = sum(same) / len(same)
    if y < 2013:   # the table starts in 2013: earlier years follow average wages (STYLISED)
        avg = lambda q: sum(c["115"]["mean_with"] * c["115"]["people_with"] for s_ in "MK" for c in C["income"][str(q)][s_].values() if c.get("115", {}).get("mean_with")) / \
            sum(c["115"]["people_with"] for s_ in "MK" for c in C["income"][str(q)][s_].values() if c.get("115", {}).get("mean_with"))
        v *= avg(y) / avg(2013)
    if PLANT:   # PLANTED (planted.json): pay per hour follows the effective potential, as the two wage scores in ind() do
        return 0.66 * v * math.exp(0.2 * (p.perm - KAPPA * p.ld) + 0.1 * RJ.gauss(0, 1))
    return 0.66 * v * math.exp(0.2 * p.perm + 0.1 * RJ.gauss(0, 1))   # STYLISED: pay per paid hour is about two thirds of earnings per hour worked


RAGE = lambda a: "16-19" if a < 20 else f"{a // 5 * 5}-{a // 5 * 5 + 4}"   # age groups of the employment table


def november(y, living, idan):
    """People with wages who have no job at the end of November.

    Everyone with wages was given a workplace above, which is more people in work at the end of November than Denmark has:
    some worked only part of the year. As many of them lose November as it takes to bring employment at ages 16 to 64 down
    to the published share for their sex and age (RAS201). Their jobs become jobs that did not cover November, with the
    days cut to fit. STYLISED: who they are - first those unemployed for more of the year and those who earned less than
    a year's pay, and more of them where employment is further above the published share of the group of municipalities
    and of the region."""
    rows = defaultdict(list)
    for r in idan:
        rows[r[0]].append(r)
    full = sorted(p.inc["LOENMV_13"] for p in living if p.inc is not None and 30 <= p.age(y) <= 59 and p.inc["LOENMV_13"] > 0)
    typical = full[len(full) // 2]
    cells, pop, need, cands = defaultdict(list), Counter(), Counter(), Counter()
    for p in living:
        if 16 <= p.age(y) <= 64:
            cell, rs = (SX[p.sex], RAGE(p.age(y))), rows.get(p.pnr, [])
            pop[cell] += 1
            works = bool(rs)
            for a in INSIDE[p.kom][1:]:
                pop[a] += 1
                need[a] += works
            if works:
                need[cell] += 1
                if not any(r[4] == "S" for r in rs):   # the self-employed keep their firm
                    cells[cell].append(p)
                    for a in INSIDE[p.kom][1:]:
                        cands[a] += 1
    t, ar = C["employment"][str(y)], C["areas"][str(y)]
    for a in list(GROUPS) + REGIONS:   # people in work above the published share of the area
        need[a] -= ar[a]["employment"][0] / ar[a]["employment"][1] * pop[a]
    off = set()
    for cell, ps in sorted(cells.items()):
        n = round(need[cell] - t[cell[0]][cell[1]][0] / t[cell[0]][cell[1]][1] * pop[cell])
        press = {a: need[a] / max(cands[a], 1) for a in list(GROUPS) + REGIONS}
        score = {p.pnr: 0.5 * p.led[0] / 1000 + 0.5 * (1 - min(1.0, p.inc["LOENMV_13"] / typical)) + 3.0 * sum(press[a] for a in INSIDE[p.kom][1:]) + 0.1 * RN.random() for p in ps}
        gone = sorted(ps, key=lambda p: score[p.pnr], reverse=True)[:max(n, 0)]
        for p in ps:
            for a in INSIDE[p.kom][1:]:
                cands[a] -= 1
        for p in gone:
            off.add(p.pnr)
            for a in INSIDE[p.kom][1:]:
                need[a] -= 1
            rs = rows[p.pnr]
            main = next(r for r in rs if r[4] == "H")
            before = sum(r[10] for r in rs if r[4] == "E")
            main[10] = max(7, min(round(365 * main[8] / 1924), 325 - before))   # the job ends before the end of November
            for r in rs:
                if r[4] == "B":
                    r[10] = min(334, before + main[10])
                r[8] = max(1, min(r[8], round(1924 * r[10] / 365 * 1.05)))
                r[9], r[4] = round(r[7] / r[8], 2), "E"
    return off


def jobs(y, living):
    """Give everyone with wages a workplace and an occupation, and write the job, workplace and status files for the year.

    Somebody who looks for a job draws the municipality of work from the published home-to-work table of the year, from
    the row of the municipality they live in, among the municipalities with a free place, and then a workplace there by
    its free places (work_geo.choose_workplace). Somebody who has moved home to another municipality keeps the job with
    the chance the table gives (work_geo.keeps_job: the share of the new home's residents who work in that municipality
    over the share of the old home's), and otherwise looks for a job from the row of the new home. A place is free for
    others from the start of the year if its holder leaves before the end of November; no workplace has more main jobs
    at the end of November than it has places (checked below)."""
    START.clear()
    for w in list(WPS):   # some workplaces close
        if y > Y0 and RJ.random() < CLOSE(w.target):
            WPS.remove(w)
    alive = set(map(id, WPS))
    workers = [p for p in living if p.inc is not None and p.age(y) >= 15 and p.inc["LOENMV_13"] > 0]
    for p in living:
        if p.job is not None and (id(p.job) not in alive or p.inc is None or p.inc["LOENMV_13"] <= 0):
            p.job = None if (p.inc is None or p.inc["LOENMV_13"] <= 0) else p.job   # a closed workplace is handled below as a move
    open_workplaces(round(len(workers) * 1.02), y)   # STYLISED: 2 places in 100 more than people with wages, so that somebody who looks finds a free one
    for w in WPS:
        w.staff, w.pay = 0, 0
    for p in workers:
        if p.job is not None and id(p.job) in alive:
            p.job.staff += 1
    places = WG.Places(WPS)   # the open workplaces by municipality, with their free places
    going, when, other = set(), {}, {}   # who looks for a job this year, the day they change, and the row of somebody who moved home
    for p in workers:
        here = p.job is not None and id(p.job) in alive
        look = not here or RJ.random() < SEP(p.age(y))
        if here and not look and p.jobhome is not None and p.jobhome != p.kom:   # moved home since the job was taken or last kept
            if WG.keeps_job(p.jobhome, p.kom, p.job.kom, y, RJ):
                LOG[y]["kept_job_after_move"] += 1
            else:
                look, other[id(p)] = True, WG.residual(p.jobhome, p.kom, y)
                LOG[y]["new_job_after_move"] += 1
        if look:
            going.add(id(p))
            if here:   # their places are free before anybody chooses; not the place of somebody who leaves after the end of November
                when[id(p)] = RJ.randint(15, 350)
                if when[id(p)] <= 334:
                    places.leave(p.job)
        p.jobhome = p.kom
    idan, moved = [], 0
    for p in workers:
        occupation(p, y)
        old = p.job
        stay = id(p) not in going
        spells = []
        if not stay:
            new = WG.choose_workplace(places, p.kom, old, y, RJ, other.get(id(p)))
            if new is None:   # every place in the country is taken (a small sandbox in its first year): one place is added
                LOG[y]["no_place_left"] += 1
                if id(p) in when:   # they stay where they are
                    stay = True
                    if when[id(p)] <= 334:
                        WG.add_place(places, old)
                        places.take(old)
                else:
                    new = WG.any_workplace(places, p.kom, old, y, RJ)
                    WG.add_place(places, new)
        if stay:
            spells.append((old, "H", 365))
        else:
            places.take(new)
            p.job = new
            if old is not None:   # a change of workplace during the year: the job held on 30 November is the main one
                d = when[id(p)] if id(p) in when else RJ.randint(15, 330)   # a workplace that closed was gone before November
                spells += [(old, "E", d), (new, "H", 365 - d)] if d <= 334 else [(old, "H", d), (new, "E", 365 - d)]
                moved += 1
            else:
                first = p.w != 1 and p.age(y) < 30
                spells.append((new, "H", RJ.randint(60, 365) if first else 365))
        wage = p.inc["LOENMV_13"]
        second = round(wage * RJ.uniform(0.05, 0.2)) if RJ.random() < 0.07 and wage > 20000 else 0   # STYLISED: seven in a hundred have a second job
        begin, at = {}, 0   # spells are in order of time here: the first starts on 1 January, a single short one ends on 31 December
        for _, kind_, d_ in spells:
            begin[kind_] = at if len(spells) > 1 else 365 - d_
            at += d_
        spells.sort(key=lambda sp: sp[1] == "H")   # the main job takes what is left, so it never ends up without pay
        days, rest, paid = sum(d for *_, d in spells), wage - second, []
        for i, (w, kind, d) in enumerate(spells):   # wages follow the days in each job and add up to the year's wages exactly
            amount = rest if i == len(spells) - 1 else max(0, min(round((wage - second) * d / days), rest - 1))
            rest -= amount
            paid.append((w, kind, d, amount))
        if second:
            paid.append((RJ.choice(WPS), "B", 365, second))
        spells = paid
        for w, kind, d, amount in spells:
            if amount <= 0:
                continue
            hours = max(1, round(min(1924 * d / 365 * 1.05, amount / hourly(p, y))))
            w.pay += amount
            idan.append([p.pnr, w.arbnr, w.cvr, w.lbnr, kind, int(w.db07), p.occ, amount, hours, round(amount / hours, 2), d])
            START[id(idan[-1])] = begin.get(kind, 0)
            WPKOM[w.lbnr] = w.kom
    LOG[y]["places_added"] = places.added   # a resident drew the home municipality and it was full, or no place was left anywhere
    for p in living:   # the self-employed: a firm of their own
        if p.inc is not None and p.inc["NETOVSKUD_13"] > max(p.inc["LOENMV_13"], 0):
            if p.selfw is None:
                sec_n = C["industry"][str(y)]
                secs = [k for k in sec_n if k in DB07]
                p.selfw = (new_no(10), new_no(8), new_no(9), RJ.choice(DB07[RJ.choices(secs, weights=[sec_n[k] for k in secs])[0]]))
            idan.append([p.pnr, p.selfw[0], p.selfw[1], p.selfw[2], "S", int(p.selfw[3]), "", 0, 0, "", 365])
    november(y, living, idan)
    idan.sort(key=lambda r: (r[0], r[4] != "H", r[3]))
    best_job = {}   # the job with the most pay, for the occupation and industry of the year
    for r in idan:
        if r[4] != "S" and (r[0] not in best_job or (r[4] == "H") > (best_job[r[0]][4] == "H") or (r[4] != "H" and best_job[r[0]][4] != "H" and r[7] > best_job[r[0]][7])):
            best_job[r[0]] = r
    in_work = {r[0] for r in idan if r[4] in ("H", "S")}   # a job at the end of November, or a firm of their own
    firm_n = Counter(w.cvr for w in WPS if w.staff > 0)
    nov = Counter(r[3] for r in idan if r[4] == "H")
    over = [(w.lbnr, nov[w.lbnr], w.target) for w in WPS if nov[w.lbnr] > w.target]
    assert not over, f"{y}: {len(over)} workplaces have more main jobs at the end of November than places, the first {over[0]}"
    idas = sorted([w.lbnr, w.arbnr, w.cvr, w.kom, int(w.db07), nov[w.lbnr], w.pay, min(9, firm_n[w.cvr])] for w in WPS if nov[w.lbnr] > 0)
    akm = []
    for p in living:
        a, x = p.age(y), p.inc
        job = best_job.get(p.pnr)
        occ = ind_ = ""
        if a < 15 or x is None:
            socio = 420 if a < 15 else 410
        else:
            wage, self_, other = x["LOENMV_13"], x["NETOVSKUD_13"], x["OFF_OVERFORSEL_13"] + x["PRIVAT_PENSION_13"]
            if in_education(p, y):
                socio = 310
            elif self_ > max(wage, other, 0):
                socio, ind_ = 114, int(p.selfw[3]) if p.selfw else ""
            elif p.led[1] > 500:   # net unemployed for more than half the year
                socio = 210
            elif wage > 0 and wage >= other:
                socio = SOCIO_EMP.get(p.occ[0], 139) if p.occ else 139
            elif wage + self_ + other <= 0:
                socio = 410
            elif a >= 65:
                socio = 322
            elif a >= 60:
                if p.nonemp not in (321, 323):
                    p.nonemp = 323 if RS.random() < 0.55 else 321
                socio = p.nonemp
            else:
                if any(k.born.year == y for k in p.kids) and p.sex == 2:
                    socio = 220
                else:
                    if p.nonemp is None or p.nonemp in (322, 323) or RS.random() < 0.3:
                        t = NONEMP["young" if a < 30 else "prime"]
                        p.nonemp = RS.choices(list(t), weights=list(t.values()))[0]
                    socio = p.nonemp
            if job is not None and socio in (131, 132, 133, 134, 135, 139, 310):
                occ, ind_ = job[6], job[5]
        akm.append([p.pnr, socio, occ, ind_, "10" if p.led[1] >= 500 and a >= 15 and x is not None else BESKST.get(socio, "04"), job[6] if job is not None else ""])
        for area in INSIDE[p.kom]:
            if 16 <= a <= 66:   # the labour force: people in work at the end of November and the full-time unemployed
                DASH[y][area]["fulltime"] += p.led[0]
                DASH[y][area]["lf"] += (p.pnr in in_work) + p.led[0] / 1000
            if 16 <= a <= 64:
                DASH[y][area]["working"] += p.pnr in in_work
                DASH[y][area]["n1664"] += 1
    akm.sort(key=lambda r: r[0])
    LOG[y]["job_changes"] += moved
    LOG[y]["workplaces"] = len(idas)
    return idan, idas, akm


# ---------- prescriptions ----------
ATC = defaultdict(list)   # type of medicine (first three characters) -> seven-character codes
for _c, _n in K.get("atc", []):
    ATC[_c[:3]].append(_c)
MED = [t for t in C.get("medicine_types", {}) if ATC.get(t)]
MAGE = lambda a: "0117" if a < 18 else "18-29" if a < 30 else "30-59" if a < 60 else "60-"


def poisson(mean):
    lim, k, prod = math.exp(-mean), 0, RL.random()
    while prod > lim:
        k += 1
        prod *= RL.random()
    return k


def lmdb(y, living, path):
    """Prescriptions redeemed in the year. For each type of medicine the share of people who redeem one, and how many,
    follow the published table by age (and by sex for adults). The table starts in 2020; earlier years use 2020 (STYLISED).
    The file is written to `path` at once; the number of rows is returned."""
    yy = str(min(max(y, min(map(int, C["medicine"]))), max(map(int, C["medicine"]))))
    cal, sexes = C["medicine"][yy], C["medicine_sex"]
    dk = Counter()   # Denmark's population by age group and sex in the table's year
    for s_ in (1, 2):
        for a in range(126):
            dk[(MAGE(a), s_)] += pop(int(yy), s_, a)
    rate = {}        # (age group, sex, type) -> share with a prescription, prescriptions per user
    for g in ("0117", "18-29", "30-59", "60-"):
        n_g = dk[(g, 1)] + dk[(g, 2)]
        for t in MED:
            c = cal[g].get(t) or {}
            if not c.get("people") or not c.get("n"):
                continue
            for s_ in (1, 2):
                tilt = 1.0
                if g in sexes and sexes[g].get(t) and sum(sexes[g][t].values()):
                    tilt = (sexes[g][t][SX[s_]] / sum(sexes[g][t].values())) / (dk[(g, s_)] / n_g)
                rate[(g, s_, t)] = (min(0.98, c["people"] / n_g * tilt), max(1.0, c["n"] / c["people"]))
    lines, last = [], date(y, 12, 31)
    for p in living:
        if p.med is None:
            p.med, p.drug = [RL.random() for _ in MED], {}
        g, first = MAGE(p.age(y)), max(p.born, date(y, 1, 1))
        span = (last - first).days + 1
        for k, t in enumerate(MED):
            r = rate.get((g, p.sex, t))
            if r is None:
                continue
            u = p.med[k] if RL.random() < 0.8 else RL.random()   # STYLISED: four in five keep their place from year to year
            if u >= r[0]:
                continue
            if t not in p.drug:
                p.drug[t] = RL.choice(ATC[t])
            for _ in range(1 + poisson(r[1] - 1)):
                code = p.drug[t] if RL.random() < 0.85 else RL.choice(ATC[t])   # STYLISED: mostly the same drug again
                d = first + days(RL.randrange(span))
                apk = 1 if RL.random() < 0.85 else RL.choice((2, 2, 2, 3))
                lines.append((p.pnr, d.isoformat(), code, apk, p.kom))
    lines.sort()
    LOG[y]["prescriptions"] = len(lines)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(",".join(v[0] for v in SCHEMA["LMDB"][3]) + "\n")
        fh.writelines(f"{a},{b},{c},{c[0]},{c[:3]},{c[:4]},{c[:5]},{k},{m}\n" for a, b, c, k, m in lines)
    return len(lines)


# ---------- run, check, write ----------
def older(parent, child, years=13):
    """Whether the parent was born at least this many years before the child, by the two dates of birth (FOED_DAG)."""
    a, b = str(parent), str(child)
    return (int(a[:4]) + years, a[4:]) <= (int(b[:4]), b[4:])


def checks(files):
    """Things that must hold in any register extract; the run stops if one fails."""
    seen_dead = {r[0]: r[1] for r in files["DOD2025"]}
    sex = {}
    for name, rows in files.items():
        assert name.startswith(("IDAN", "T_TUMOR", "UDFK", "PENSFORM") + MORE.MANY_ROWS) or len({r[0] for r in rows}) == len(rows), f"{name}: a person or workplace appears twice"
        if name.startswith("BEF"):
            y = int(name[3:7])
            ids = {r[0]: r for r in rows}
            for r in rows:
                sex[r[0]] = r[3]
                assert r[0] not in seen_dead or seen_dead[r[0]] > f"{y}-12-31", f"{name}: a dead person is listed"
                for other, col in ((r[17], 17), (r[16], 16)):
                    if other in ids:
                        assert ids[other][col] == r[0], f"{name}: partner links do not match"
                if r[14] in ids:
                    assert ids[r[14]][3] == 2 and older(ids[r[14]][1], r[1]), f"{name}: implausible mother"
                if r[15] in ids:
                    assert ids[r[15]][3] == 1 and older(ids[r[15]][1], r[1]), f"{name}: implausible father"
            size = Counter(r[9] for r in rows)
            assert all(size[r[9]] == r[12] for r in rows), f"{name}: family size does not match"
        if name.startswith("IND"):
            b = {r[0]: r for r in files["BEF" + name[3:]]}
            for r in rows:
                assert r[0] in b and b[r[0]][2] >= 15, f"{name}: income for someone not in BEF or under 15"
                assert r[3] == r[1] + r[2] and r[7] == r[3] + r[4] + r[5] + r[6] and r[11] == r[7] + r[8] - r[9] - r[10], f"{name}: sums do not add up"
                assert r[21] == r[12] + r[13] + r[14] + r[15] + r[16] and r[22] == r[18] + r[19] + r[20] and r[23] == r[21] - r[22], f"{name}: wealth does not add up"
    freg = {}
    for name, rows in files.items():
        if name.startswith("IDAP"):
            y = name[4:]
            assert [r[0] for r in rows] == [r[0] for r in files[f"BEF{y}12"]], f"{name}: not the same people as BEF"
            assert all(0 <= r[2] <= r[1] <= 1000 for r in rows), f"{name}: unemployment outside 0 to 1000, or net above gross"
            b = {r[0]: r for r in files[f"BEF{y}12"]}
            assert all(r[3] == b[r[0]][3] and (r[4] == "" and b[r[0]][2] == 0 or 0 <= b[r[0]][2] - r[4] <= 1) for r in rows), f"{name}: sex or age disagrees with BEF"
            if f"IND{y}12" in files:
                wages = {r[0]: r[1] for r in files[f"IND{y}12"]}
                assert all(r[5] == wages.get(r[0], 0) for r in rows), f"{name}: the year's wages are not LOENMV_13 in IND"
            half = {r[0] for r in rows if r[2] > 500}
            assert all(r[0] in half for r in files[f"AKM{y}12"] if r[1] == 210), f"{name}: status 210 without more than half a year of unemployment"
        if name.startswith("BEF"):
            assert all(r[4] in GRP for r in rows), f"{name}: a municipality without a group"
            for r in rows:
                assert len(r[25]) == 4 and freg.setdefault(r[0], r[25]) == r[25] and (r[25] == r[19]) == (r[18] == 2), f"{name}: FOEDREG_KODE changes, or is not a country for an immigrant and a municipality for others"
        if name.startswith("UDDA"):
            assert all((r[4] == "") == (r[6] == "") and len(r[6]) in (0, 6) for r in rows), f"{name}: an institution without an education in progress, or the other way round"
        if name.startswith("IND"):
            k = {v: i for i, v in enumerate(x[0] for x in SCHEMA["IND"][3] if in_file(x, int(name[3:7])))}
            a, b_, c = k["DAGPENGE_KONTANT_13"], k["OFFPENS_EFTERLON_13"], k["OVRIG_OVERFORSEL_13"]
            assert all(len(r) == len(k) and r[4] == r[a] + r[b_] + r[c] and r[k["QEFTLON"]] <= r[b_] and r[k["STIP"]] == r[c] for r in rows), f"{name}: the parts of the public transfers do not add up"
        if name.startswith("AKM"):
            assert all((r[4] == "10" or r[1] != 210) and len(r[4]) == 2 for r in rows), f"{name}: BESKST13 disagrees with SOCIO13"
        if name.startswith("IDAN"):
            y = name[4:]
            wages = defaultdict(int)
            for r in rows:
                wages[r[0]] += r[7]
            inc = {r[0]: r[1] for r in files[f"IND{y}12"]}
            assert all(wages[k] == inc[k] for k in wages if wages[k] or inc.get(k, 0) > 0), f"{name}: jobs do not add up to the year's wages"
            mains = Counter(r[0] for r in rows if r[4] == "H")
            assert all(v == 1 for v in mains.values()) and all(k in wages for k, v in inc.items() if v > 0), f"{name}: more than one main job, or wages without a job"
            assert all(r[7] <= r[11] <= r[7] * 1.04 + 12 for r in rows), f"{name}: broad wage below the narrow one, or far above it"
            assert all(r[10] <= 334 for r in rows if r[4] == "E" and r[0] not in mains), f"{name}: a job without November that lasts past November"
            if f"IDAS{y}" in files:
                nov = Counter(r[3] for r in rows if r[4] == "H")
                assert {r[0]: r[5] for r in files[f"IDAS{y}"]} == dict(nov), f"{name}: workplace file does not match the jobs"
    return True


BIG = {}   # the files with too many rows to keep (BFL, LMDB, the patient register, SSSY, FAIK, the owners, UDGK, VEUV, psychiatry, the birth registers, the pay statistics, FIDA, DREAM, the firms' trade, accounts and VAT returns, contributions, cars, firms across the border, manufacturers' goods, research, the deduction for work in the home, people's bank accounts): name -> number of rows; each is in OUT from the moment it is made


def name_of(name):
    """BEF200812 -> ("BEF", 2008), T_TUMOR2025 -> ("T_TUMOR", 2025): the register and the year of a file."""
    m = re.fullmatch(r"([A-Z_]+)(\d{4})(\d{2})?", name)
    return m.group(1), int(m.group(2))


def main():
    global OUT
    print(f"{NAME} {VERSION}, {N0:,} people, seed {SEED}: " + ("the child penalty is PLANTED" if PLANT else "NOTHING is planted") + f" ({PLANT_WHY})", flush=True)
    if IN_REPO and N0 not in (N_OWN, N_QUICK) and os.environ.get("DATAMARK_OUT_OK") != "1":
        sys.exit(f"DATAMARK_N={N0}, and this is the repository: its sandbox/out and data/sandbox.json are the {N_OWN:,} people of version {VERSION} "
                 "and would be replaced under the same names. Build another size in a copy (sandbox/loop/seeds.py <scratch> <seed>), or set DATAMARK_OUT_OK=1.")
    if IN_REPO and VARIANT and os.environ.get("DATAMARK_OUT_OK") != "1":
        sys.exit(f"DATAMARK_PLANT={os.environ['DATAMARK_PLANT']} makes files that are not those of the release, and this is the repository. Build them in a copy, or set DATAMARK_OUT_OK=1.")
    # A build is written beside the last one and takes its place only when it is whole: every file goes to out.part and
    # <zip>.part, and the last lines of main() move them. A run that fails a check or is interrupted leaves the last
    # finished build (out, the zip, data/sandbox.json) as it was, and out.part to be emptied by the next run.
    final, OUT = OUT, OUT + ".part"
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):                                     # emptied first: the largest files are written while the years run
        if not f.startswith("."):    # on an exFAT drive macOS keeps a ._ file beside each file and removes it with the file
            os.remove(os.path.join(OUT, f))
    init()
    living = list(ALL)
    files = {f"BEF{Y0 - 1}12": bef(Y0 - 1, living)}
    open_in = {}                                                  # year -> the workplaces with employees in November
    for y in range(Y0, Y1 + 1):
        living = year(y, living)
        files[f"UDDA{y}09"] = udda(y, ALL)
        files[f"BEF{y}12"] = bef(y, living)
        files[f"IND{y}12"] = ind(y, living)
        unemployment(y, living)
        idan, idas, akm = jobs(y, living)
        status, age = {r[0]: r[1] for r in akm}, {p.pnr: p.age(y) for p in living}
        for r in files[f"IND{y}12"]:                              # the parts of the public transfers (r[4]), by the year's status
            s = status[r[0]]
            pens = s in (321, 322, 323) or (s != 310 and age[r[0]] >= 65)
            r += [0 if pens or s == 310 else r[4], r[4] if pens else 0, r[4] if s == 310 else 0, r[4] if s == 323 else 0, r[4] if s == 310 else 0]
            if y <= 2013:                                         # the old names: all pensions (r[5] is private pensions), other transfers
                r += [(r[4] if pens else 0) + r[5], r[4] if s == 310 else 0]
        if y <= 2024:   # the real registers end here for now
            files[f"IDAN{y}"] = idan
            paid = Counter()
            for r in idan:
                paid[r[0]] += r[7]
            nov = datetime.date(y, 11, 30)
            nov -= datetime.timedelta(days=max(0, nov.weekday() - 4))       # the last working day of November
            files[f"IDAP{y}"] = sorted([p.pnr, p.led[0], p.led[1], p.sex, "" if p.born > nov else nov.year - p.born.year - ((nov.month, nov.day) < (p.born.month, p.born.day)), paid[p.pnr]] for p in living)
        open_in[y] = {r[0] for r in idas}
        if y <= 2023:
            files[f"IDAS{y}"] = idas
        files[f"AKM{y}12"] = akm
        MORE.year(sys.modules[__name__], y, living, idan, idas, akm, files, BIG)
        home = {p.pnr: p.kom for p in ALL}
        if f"RAS{y}11" in files and f"IDAP{y}" in files:           # status in the main and in a further job, read off RAS
            main, more = {}, defaultdict(set)
            for r in files[f"RAS{y}11"]:
                if r[1] == 1:
                    main[r[0]] = r[2]
                elif r[1] == 0:
                    more[r[0]].add(r[2])
            for r in files[f"IDAP{y}"]:
                m, o = main.get(r[0], ""), more.get(r[0], ())
                r += [m, "" if m == "" else 110 if 131 <= m <= 136 and 111 in o else 139 if 131 <= m <= 136 and 137 in o else 130 if m == 110 and 137 in o else 900]
        for r in idan:                                            # the broad wage, once the monthly file has set it; and where the person lives
            broad = BROAD.get(id(r), r[7])
            r += [broad, round(broad / r[8], 2) if r[8] else "", home[r[0]]]
        if MED:
            BIG[f"LMDB{y}12"] = lmdb(y, living, os.path.join(OUT, f"LMDB{y}12.csv"))   # too many rows to keep: written now
        LOG[y]["population"] = len(living)
    for y in range(Y0, Y1 + 1):                                   # ENDNEDL: no employees in November of any later year
        if f"IDAS{y}" in files:
            later = set().union(*(open_in[t] for t in range(y + 1, Y1 + 1)))
            files[f"IDAS{y}"] = [r + [0 if r[0] in later else 1] for r in files[f"IDAS{y}"]]
    files[f"DOD{Y1}"] = sorted([p.pnr, p.died.isoformat()] for p in ALL if p.died is not None)
    MORE.after(sys.modules[__name__], files, BIG)
    CAN.after(sys.modules[__name__], files, MORE.rng(sys.modules[__name__], "cancer", 15))
    GRA.after(sys.modules[__name__], files, MORE.rng(sys.modules[__name__], "grades", 18))
    PEN.after(sys.modules[__name__], files, MORE.rng(sys.modules[__name__], "pensions", 19))
    DEA.after(sys.modules[__name__], files, MORE.rng(sys.modules[__name__], "causes", 22))   # after CAN.after: it reads T_TUMOR; 20 and 21 are the numbers drawn again
    CHI.after(sys.modules[__name__], files)                       # nothing is drawn: FTBARN and IEPE are read off BEF
    EXP.after(sys.modules[__name__], files, MORE.rng(sys.modules[__name__], "experience", 23), MORE.rng(sys.modules[__name__], "hiring", 24))   # new columns only; it reads the monthly file BFL from disk
    INP.after(sys.modules[__name__], files, MORE.rng(sys.modules[__name__], "income", 25), MORE.rng(sys.modules[__name__], "benefits", 26))   # after EXP.after and PEN.after: it reads ATPXX and PENSFORM
    LPR.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "patients", 29))   # after DEA.after: it reads DODSAASG, and LMDB from disk; 28 is reserved
    BIR.after(sys.modules[__name__], files, BIG, SEED + 42)       # after LPR.after and CHI.after
    SSY.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "services", 30))   # after BIR.after: it reads BEF, DOD, the days of pregnancy in MFR, and the diabetes medicine in LMDB from disk
    LEA.after(sys.modules[__name__], files, BIG, SEED + 27, SEED + 35)   # after GRA.after: it reads UDFK
    COU.after(sys.modules[__name__], files, BIG, SEED + 36)
    PSY.after(sys.modules[__name__], files, BIG, SEED + 41)       # after LPR.after: it reads LPR_ADM and LMDB from disk
    PAY.after(sys.modules[__name__], files, BIG, SEED + 43)       # after EXP.after and INP.after: it reads ATP_BELOEB, the kinds of benefits, FIRM, and BFL from disk
    trade = TRA.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "trade", 37))         # it reads FIRM, the firms of IDAN2023 and IDAN2024, and no pay
    ACC.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "accounts", 38), trade)       # it reads FIRM and the trade
    CON.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "contributions", 39))         # it reads PENSFORM and the wage in IND, of which a contribution is a share
    CAR.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "cars", 40))                  # it reads BEF only
    FOR.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "owned abroad", 46), MORE.rng(sys.modules[__name__], "affiliates abroad", 47))   # it reads FIRM and no pay
    RES.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "research", 48))              # it reads FIRM; pay only as the limit of a firm's wages for research
    SAL.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "sales", 49), trade)          # after TRA.after and ACC.after: it reads the trade and the accounts from disk
    DED.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "deduction", 51))             # after INP.after: it reads LIGNFRDP
    BAN.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "bank accounts", 50))         # after INP.after: it splits the debt, deposits and interest of IND, and reads who owns a home and who is a couple
    checks(files)
    if PLANT:   # the answer key must be the wage already dealt for every man and every woman without a load
        assert KEYCHECK["men"] and KEYCHECK["women without a load"] and not KEYCHECK["differ"], f"answer key: {dict(KEYCHECK)}"
    MORE.checks(sys.modules[__name__], files, BIG)
    CAN.checks(sys.modules[__name__], files, files[f"T_TUMOR{Y1}"])
    GRA.checks(sys.modules[__name__], files)
    PEN.checks(sys.modules[__name__], files)
    DEA.checks(sys.modules[__name__], files)
    CHI.checks(sys.modules[__name__], files)
    EXP.checks(sys.modules[__name__], files)
    INP.checks(sys.modules[__name__], files)
    LPR.checks(sys.modules[__name__], files, BIG)
    SSY.checks(sys.modules[__name__], files, BIG)
    LEA.checks(sys.modules[__name__], files, BIG)
    COU.checks(sys.modules[__name__], files, BIG)
    PSY.checks(sys.modules[__name__], files, BIG)
    BIR.checks(sys.modules[__name__], files, BIG)
    PAY.checks(sys.modules[__name__], files, BIG)
    TRA.checks(sys.modules[__name__], files, BIG)
    ACC.checks(sys.modules[__name__], files, BIG, trade)
    CON.checks(sys.modules[__name__], files, BIG)
    CAR.checks(sys.modules[__name__], files, BIG)
    FOR.checks(sys.modules[__name__], files, BIG)
    RES.checks(sys.modules[__name__], files, BIG)
    SAL.checks(sys.modules[__name__], files, BIG)
    DED.checks(sys.modules[__name__], files, BIG)
    BAN.checks(sys.modules[__name__], files, BIG)
    HOM.after(sys.modules[__name__], files, MORE.rng(sys.modules[__name__], "homes", 31))   # it reads IND and REAL and adds a column to BEF; 30 is the health insurance register's
    HOM.checks(sys.modules[__name__], files)
    FAM.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "day care", 32), MORE.rng(sys.modules[__name__], "placements", 33))   # after HOM.after: it reads the table of homes
    FAM.checks(sys.modules[__name__], files, BIG)
    OWN.after(sys.modules[__name__], files, BIG, MORE.rng(sys.modules[__name__], "owners", 34))   # after HOM.after: it writes out whose homes they are
    OWN.checks(sys.modules[__name__], files, BIG)
    VIC.after(sys.modules[__name__], files, HOM.T, SEED + 44)      # after HOM.after: a victim lived in the municipality of the case on its day
    VIC.checks(sys.modules[__name__], files, HOM.T)
    IMP.after(sys.modules[__name__], files, HOM.T, SEED + 45)             # after VIC.after, LPR.after and PSY.after: nobody is in prison and in a hospital, or a victim, on one day
    IMP.checks(sys.modules[__name__], files, HOM.T)
    for name in files:                                            # the occupation codes of 2010 are not in the files before
        if name.startswith("AKM") and int(name[3:7]) < 2010:
            files[name] = [[r[0], r[1], r[3], r[4]] for r in files[name]]
    conf = conformance(files)
    header = lambda name: [v[0] for v in SCHEMA[name_of(name)[0]][3] if in_file(v, name_of(name)[1])]
    written = [name + ".csv" for name in BIG]                     # every file is written as it is made; none is kept as text

    def table(name, head, rows):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(head)
            w.writerows(rows)
        written.append(name)

    for name, rows in files.items():
        table(name + ".csv", header(name), rows)
    table("variables.csv", ["register", "variable", "stored_as", "label_dst", "in_the_sandbox", "last_year"],
          ([reg, v[0], kind(v[0], reg), v[1], v[2], v[3][1] if len(v) > 3 else ""] for reg, (_, _, _, vs) in SCHEMA.items() for v in vs))
    table("hfaudd_levels.csv", ["HFAUDD", "title", "level", "level_name"], ([c, t, lv, LEVEL_NAME[lv]] for lv, codes in EDU.items() for c, t in codes))
    # KOMGRP: Statistics Denmark's groups of municipalities, 1 capital ... 5 rural
    table("kom.csv", ["KOM", "name", "REG", "KOMGRP", "group"], ([k, C["kom"][k][0], C["kom"][k][2], GRP.get(k, ""), C["groups"].get(GRP.get(k), "")] for k in KOMS))
    table("diag99_icd10.csv", ["first_code", "last_code", "DIAG99", "name_dst"], LPR.lookup())   # the key from diagnosis codes to the groups of SYIN and SYHB
    about = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    title, rest = about.split("\n", 1)                              # the text is one for both sizes; the lines under its title say which files these are
    about = f"{title}\n\n**The files beside this text: {NAME} {VERSION}, {N0:,} made-up people. {PLANT_NOTE}**\n{rest}"
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(about)
    written.append("README.md")
    truth = planted_truth() if PLANT else None
    if PLANT:   # documentation, not a register: what the planted effect is in this population, by years since the first child
        table("planted_child_penalty.csv", ["years_since_first_child", "mothers", "mean_wages", "mean_wages_without_her_load", "earnings_penalty", "with_wages", "with_wages_without_her_load", "participation_penalty"],
              ([r["t"], r["mothers"], r["mean_wages"], r["mean_key"], r["penalty"], r["with_wages"], r["with_key"], r["participation"]] for r in truth["by_event_time"]))
    zpath = WORK + ".zip"
    os.makedirs(os.path.dirname(zpath), exist_ok=True)
    with zipfile.ZipFile(zpath + ".part", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(written):   # read back one file at a time; fixed dates so that the same run gives the same zip
            z.writestr(zipfile.ZipInfo(f"dst-sandbox-v{VERSION}/{name}", date_time=(2026, 1, 1, 0, 0, 0)), open(os.path.join(OUT, name), "rb").read(), zipfile.ZIP_DEFLATED, 9)
    key = WORK + "-answer-key.csv"
    if PLANT:   # the answer key per mother and year: beside the downloads, never inside the register files
        with open(key + ".part", "w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["PNR", "YEAR", "CHILDREN", "FIRST_BIRTH", "LOENMV_13", "LOENMV_13_WITHOUT_HER_LOAD"])
            w.writerows(r[:6] for r in sorted(KEY))
    homes = WORK + "-homes.csv"   # whose homes they are and who takes over: for check_homes.py; no download has it
    HOM.write(homes + ".part")
    done = ABOUT
    summary(files, living, zpath + ".part", conf, truth, done + ".part")
    # The build is whole: it takes the place of the last one. sandbox.json goes first and comes back last, so that
    # between the two no file says the build is finished (export_stata.py and package.py stop without it).
    if os.path.exists(done):
        os.remove(done)
    if os.path.isdir(final):
        for f in sorted(os.listdir(final), key=lambda f: f.startswith(".")):   # on an exFAT drive a ._ file goes with its file, so the others first and no complaint about one already gone
            try:
                os.remove(os.path.join(final, f))
            except FileNotFoundError:
                pass
        os.rmdir(final)
    os.rename(OUT, final)
    OUT = final
    os.replace(zpath + ".part", zpath)
    if PLANT:
        os.replace(key + ".part", key)
    elif os.path.exists(key):   # the key of an earlier build with the effect on does not describe these files
        os.remove(key)
    os.replace(homes + ".part", homes)
    os.replace(done + ".part", done)


def planted_truth():
    """What the planted effect is in this population, read off the answer key (exact for the seed; no regression).

    The calibrated number: among the mothers of the sample named in planted.json (first births in the years given, seen the
    given number of years later), the sum of (wages without her own load - wages) over the sum of wages without her own load."""
    e = PLANTED["kappa"]
    t10, (b0, b1) = e["sample"]["event_time"], e["sample"]["first_births"]
    pen = lambda rows: round(sum(r[5] - r[4] for r in rows) / sum(r[5] for r in rows), 4) if sum(r[5] for r in rows) else None
    part = lambda rows: round(1 - sum(r[4] > 0 for r in rows) / sum(r[5] > 0 for r in rows), 4) if sum(r[5] > 0 for r in rows) else None
    sample = [r for r in KEY if b0 <= r[3] <= b1]
    by_t = []
    for t in range(0, t10 + 1):
        rows = [r for r in sample if r[1] - r[3] == t]
        by_t.append({"t": t, "mothers": len(rows), "mean_wages": round(sum(r[4] for r in rows) / len(rows)), "mean_key": round(sum(r[5] for r in rows) / len(rows)), "penalty": pen(rows),
                     "with_wages": sum(r[4] > 0 for r in rows), "with_key": sum(r[5] > 0 for r in rows), "participation": part(rows)})
    at = [r for r in sample if r[1] - r[3] == t10]
    kids = [{"children": n, "mothers": len(rows), "penalty": pen(rows)} for n in sorted({r[2] for r in at}) for rows in [[r for r in at if r[2] == n]]]
    return {"id": e["id"], "parameter": "kappa", "value": KAPPA, "target": e["target"], "reached": pen(at), "event_time": t10, "first_births": [b0, b1], "mothers": len(at),
            "participation": part(at), "mean_children": round(sum(r[2] for r in at) / len(at), 2), "by_event_time": by_t, "by_children": kids,
            "key_file": os.path.basename(WORK) + "-answer-key.csv", "key_rows": len(KEY), "checked": dict(KEYCHECK)}


def conformance(files):
    """Compare how the sandbox stores each variable with how replication code treats it (sandbox/conformance.json).
    A plain disagreement stops the run. Returns the numbers shown on the page."""
    path = os.path.join(HERE, "conformance.json")
    if not os.path.exists(path):
        return None
    E = json.load(open(path))
    have = {v[0]: reg for reg, d in SCHEMA.items() for v in d[3]}
    seen = defaultdict(set)   # values the sandbox produces, for variables with few values
    for name, rows in files.items():
        reg, y = name_of(name)
        cols = [v[0] for v in SCHEMA[reg][3] if in_file(v, y)]
        for k, c in enumerate(cols):
            if len(seen[c]) <= 40:
                seen[c].update(str(r[k]) for r in rows[:4000])
    agree, mixed, never, checked = 0, [], {}, 0
    for v, e in E["variables"].items():
        if v not in have:
            continue
        votes = {"text": e["text"] + e["destring"], "number": e["number"] + e["tostring"], "date": e["date"]}
        if not sum(votes.values()):
            continue
        checked += 1
        top = max(votes, key=votes.get)
        clear = votes[top] >= 2 and votes[top] >= 3 * max(x for k, x in votes.items() if k != top)
        if kind(v) == top or (kind(v) == "date" and votes["date"]):
            agree += 1
        elif v in MIXED or not clear:
            mixed.append(v)
        else:
            raise SystemExit(f"{v}: stored as {kind(v)} but replication code treats it as {top} {votes}")
        if len(seen[v]) <= 40 and kind(v) != "date":
            tested = [x for x in (e["text_values"] if kind(v) == "text" else e["number_values"]) if x.strip(" .") and not x.startswith("&")]
            miss = [x for x in tested if x not in seen[v] and (kind(v) == "text" or (x.lstrip("-").isdigit() and v not in ("ALDER", "ANTBOERNH", "ANTBOERNF", "ANTPERSF", "ANTPERSH")))]
            if v == "CIVST":
                miss = [x for x in miss if x in "UGFEPOLD9"]   # only values that are in the official code list
            if miss and v in ("CIVST", "KOEN", "IE_TYPE", "FAMILIE_TYPE", "PLADS", "HUSTYPE", "TYPE_2008", "SOCIO13", "HF_KILDE", "FM_MARK"):
                never[v] = miss[:8]
    return {"packages": E["packages"], "checked": checked, "agree": agree, "mixed": sorted(mixed), "never": never, "lower_case": E["stata_case"]}


def dashboard(files):
    """Yearly rates for the page: the sandbox, counted from its files, next to Denmark, from the published tables (added up
    from municipalities by fetch_calibration.py). One set for the country, one for each of the five groups of
    municipalities and one for each of the five regions."""
    years, areas = list(range(Y0, Y1 + 1)), ["000"] + GROUPS + REGIONS
    level = {c: lv for lv, codes in EDU.items() for c, _ in codes}
    r1 = lambda v: None if v is None else round(v, 1)
    # (id, title, unit, tables behind Denmark's line, what the published ratio is multiplied by)
    charts = [("unemployment", "Unemployment", "% of the labour force", ["AUL01", "RAS400"], 100),
              ("employment", "Employment", "% of people aged 16 to 64", ["RAS201"], 100),
              ("income", "Disposable income", "thousand kr., aged 15+", ["INDKP101"], 1),
              ("births", "Births", "per 1,000 people", ["BEV107"], 1000), ("deaths", "Deaths", "per 1,000 people", ["BEV107"], 1000),
              ("marriages", "Marriages", "per 1,000 people", ["VIE325", "BEV107"], 1000),
              ("old", "Aged 65 or more", "% of everyone, end of year", ["FOLK1A"], 100),
              ("education", "Higher education", "% of people aged 15 to 69", ["HFUDD11"], 100)]
    out = {k: {"title": t, "unit": u, "tables": tb, "sandbox": {a: [] for a in areas}, "denmark": {a: [] for a in areas}} for k, t, u, tb, _ in charts}
    for y in years:
        b0, b1 = files[f"BEF{y - 1}12"], files[f"BEF{y}12"]
        where = {r[0]: INSIDE[r[4]] for r in b1}
        age = {r[0]: r[2] for r in b1}
        n0, n1, old, n1569, inc, inc_n, high = (Counter() for _ in range(7))
        for r in b0:
            for a in INSIDE[r[4]]:
                n0[a] += 1
        for r in b1:
            for a in INSIDE[r[4]]:
                n1[a] += 1
                old[a] += r[2] >= 65
                n1569[a] += 15 <= r[2] <= 69
        for r in files[f"IND{y}12"]:
            for a in where[r[0]]:
                inc[a] += r[11]
                inc_n[a] += 1
        for r in files[f"UDDA{y}09"]:
            if r[0] in age and 15 <= age[r[0]] <= 69 and level[r[1]] in HIGHER:
                for a in where[r[0]]:
                    high[a] += 1
        for a in areas:
            d, mid = DASH[y][a], (n0[a] + n1[a]) / 2
            sb = {"unemployment": 100 * d["fulltime"] / 1000 / d["lf"] if f"IDAP{y}" in files else None,   # only for years with an IDAP file
                  "employment": 100 * d["working"] / d["n1664"] if f"IDAN{y}" in files else None,           # and with an IDAN file
                  "births": 1000 * d["births"] / mid, "deaths": 1000 * d["deaths"] / mid, "marriages": 1000 * d["marriages"] / mid,
                  "old": 100 * old[a] / n1[a], "income": inc[a] / inc_n[a] / 1000, "education": 100 * high[a] / n1569[a]}
            dk = C["areas"][str(y)][a]
            for k, _, _, _, f in charts:
                out[k]["sandbox"][a].append(r1(sb[k]))
                out[k]["denmark"][a].append(r1(f * dk[k][0] / dk[k][1]))
    info = []
    for a in areas:
        ks = sorted((k for k in GRP if a in INSIDE[k]), key=lambda k: -C["kom"][k][1])
        info.append({"id": a, "name": C["groups"][a] if a in C["groups"] else "Region " + C["regions"][a], "kind": "country" if a == "000" else "group" if a in GROUPS else "region",
                     "municipalities": len(ks), "largest": [C["kom"][k][0] for k in ks[:3]], "people": sum(1 for r in files[f"BEF{Y1}12"] if a in INSIDE[r[4]])})
    buf = io.StringIO()   # the same numbers as a file, for anyone who wants them as a table
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["measure", "unit", "area", "year", "sandbox", "denmark"])
    for k, t, u, _, _ in charts:
        for i in info:
            w.writerows([t, u, i["name"], y, "" if s is None else s, d] for y, s, d in zip(years, out[k]["sandbox"][i["id"]], out[k]["denmark"][i["id"]]))
    open(WORK + "-dashboard.csv", "w").write(buf.getvalue())
    return {"years": years, "areas": info, "charts": [{"id": k, **out[k]} for k, *_ in charts]}


def firm_side(files):
    """Three comparisons for the page's charts of jobs, workplaces and firms, the sandbox counted from its files next to
    Denmark from the published tables: main jobs in November by industry (LBESK20), jobs by size of workplace (ERHV3A,
    its years pooled) and turnover per full-time employee by industry (GF3). Industries are Statistics Denmark's ten groups."""
    groups = [str(k) for k in range(1, 11)]
    grp = lambda sec: MORE.GROUP10.get(sec)
    yj = max(int(n[4:]) for n in files if n.startswith("IDAN"))
    sb, dk = Counter(), Counter()
    for r in files[f"IDAN{yj}"]:
        if r[4] == "H":
            sb[grp(MORE.section(r[5]))] += 1
    for sec, n in C["industry"][str(yj)].items():
        dk[grp(sec)] += n
    pct = lambda c, k: round(100 * c[k] / sum(v for g, v in c.items() if g in groups), 1)
    industry = {"year": yj, "rows": [{"id": g, "sandbox": pct(sb, g), "denmark": pct(dk, g)} for g in groups]}
    yw = max(int(n[4:]) for n in files if n.startswith("IDAS"))
    jobs = Counter()
    for r in files[f"IDAS{yw}"]:
        jobs[size_class(r[5])] += r[5]
    z = C["workplace_size"]
    size = {"year": yw, "rows": [{"id": c, "sandbox": round(100 * jobs[c] / sum(jobs.values()), 1),
                                  "denmark": round(100 * z[c]["ANSATTE"] / sum(v["ANSATTE"] for v in z.values()), 1)} for c in SIZES]}
    yf = min(max(int(n[4:]) for n in files if n.startswith("FIRM")), max(map(int, MORE.M["gf3"])))
    oms, fte, d_oms, d_fte = Counter(), Counter(), Counter(), Counter()
    for r in files[f"FIRM{yf}"]:
        if float(r[3]) > 0:
            oms[grp(r[13])] += r[5]
            fte[grp(r[13])] += float(r[3])
    for sec, d in MORE.M["gf3"][str(yf)].items():
        t = d.get("TOT", {})
        if grp(sec) and t.get("OMS") and t.get("AFU"):
            d_oms[grp(sec)] += t["OMS"]
            d_fte[grp(sec)] += t["AFU"]
    turnover = {"year": yf, "rows": [{"id": g, "sandbox": round(oms[g] / fte[g] / 1e6, 2), "denmark": round(d_oms[g] / d_fte[g], 2)}
                                     for g in groups if fte[g] > 0 and d_fte[g] > 0]}
    return {"industry": industry, "size": size, "turnover": turnover}


def summary(files, living, zpath, conf=None, truth=None, about=None):
    """Numbers for the page, and the comparison with the published tables printed to the screen."""
    S = {"name": NAME, "version": VERSION, "size": SIZE, "label": LABEL, "is_planted": PLANT, "plant_note": PLANT_NOTE, "variant": VARIANT,
         "working_files": {"dashboard": os.path.basename(WORK) + "-dashboard.csv", "answer_key": os.path.basename(WORK) + "-answer-key.csv" if PLANT else None},
         "seed": SEED, "start": N0, "years": [Y0, Y1], "people_ever": len(ALL), "zip_mb": round(os.path.getsize(zpath) / 1e6, 1),
         "rows": {k: sum(len(v) for n, v in files.items() if name_of(n)[0] == k) + sum(n_ for n, n_ in BIG.items() if name_of(n)[0] == k) for k in SCHEMA},
         "n_files": len(files) + len(BIG),
         "tables": {**C["tables"], **MORE.M["tables"]}, "retrieved": C["retrieved"], "conformance": conf, "types": {v[0]: kind(v[0]) for d in SCHEMA.values() for v in d[3]}, "number_in": FAM.NUMBER_IN, "types_in": {f"{r}.{v}": k for (r, v), k in KINDS.items()},
         "by_year": [{"year": y, **{k: LOG[y][k] for k in ("population", "births", "deaths", "weddings", "divorces", "moved_in_together", "moved_apart", "left_home", "moves", "job_changes", "workplaces", "prescriptions")}}
                     for y in range(Y0, Y1 + 1)],
         "schema": {reg: {"title": t, "what": w, "files": f, "vars": [list(v[:3]) for v in vs]} for reg, (t, w, f, vs) in SCHEMA.items()}}
    # sandbox against Denmark
    fit = []
    dk = lambda y, f: sum(C["pop"][str(y)][s][c][a] for s in ("1", "2") for c in "UGEF" for a in range(126) if f(int(s), a, c)) / \
        sum(C["pop"][str(y)][s][c][a] for s in ("1", "2") for c in "UGEF" for a in range(126))
    for y in (Y0 - 1, Y1):
        rows = files[f"BEF{y}12"]
        sb = lambda f: sum(1 for r in rows if f(r[3], r[2], r[7])) / len(rows)
        for label, f in (("under 18", lambda s, a, c: a < 18), ("aged 65 or more", lambda s, a, c: a >= 65), ("married", lambda s, a, c: c == "G")):
            fit.append({"what": f"Share {label}", "when": f"1 January {y + 1}", "sandbox": round(100 * sb(f), 1), "denmark": round(100 * dk(y + 1, f), 1), "unit": "%"})
    for y in (Y0, Y1):
        rows = files[f"IND{y}12"]
        ages = {r[0]: (r[3], r[2]) for r in files[f"BEF{y}12"]}
        for t, col, label in (("115", 1, "Average wages, everyone aged 15 or more"), ("100", 11, "Average disposable income, everyone aged 15 or more")):
            num = den = 0
            for s in ("M", "K"):
                for g, c in C["income"][str(y)][s].items():
                    if c.get(t, {}).get("mean_all") is not None:
                        num += c[t]["mean_all"] * c[t]["people_all"]
                        den += c[t]["people_all"]
            fit.append({"what": label, "when": str(y), "sandbox": round(sum(r[col] for r in rows) / len(rows) / 1000), "denmark": round(num / den / 1000), "unit": "thousand kr."})
    rows = files[f"IND{Y1}12"]
    adult = {r[0] for r in files[f"BEF{Y1}12"] if r[2] >= 18}
    cols = [v[0] for v in SCHEMA["IND"][3] if in_file(v, Y1)]
    for var, label in (("BANKAKT", "Average bank deposits, everyone aged 18 or more"), ("OBLGAELD", "Average mortgage-bond debt, everyone aged 18 or more")):
        num = den = 0
        for s in ("M", "K"):
            for g, c in C["wealth"][str(Y1)][s].items():
                for t in WEALTH[var]:
                    if c.get(t, {}).get("mean_all") is not None:
                        num += c[t]["mean_all"] * c[t]["people_all"]
                den += c[WEALTH[var][0]]["people_all"]
        k = cols.index(var)
        vals = [r[k] for r in rows if r[0] in adult]
        fit.append({"what": label, "when": str(Y1), "sandbox": round(sum(vals) / len(vals) / 1000), "denmark": round(num / den / 1000), "unit": "thousand kr."})
    yw = max(int(n[4:]) for n in files if n.startswith("IDAS"))
    sizes = [r[5] for r in files[f"IDAS{yw}"]]
    z = C["workplace_size"]
    fit.append({"what": "Jobs per workplace", "when": str(yw), "sandbox": round(sum(sizes) / len(sizes), 1),
                "denmark": round(sum(v["ANSATTE"] for v in z.values()) / sum(v["ARBSTED"] for v in z.values()), 1), "unit": ""})
    fit.append({"what": "Share of jobs at workplaces with 100 or more jobs", "when": str(yw), "sandbox": round(100 * sum(x for x in sizes if x >= 100) / sum(sizes), 1),
                "denmark": round(100 * z["130"]["ANSATTE"] / sum(v["ANSATTE"] for v in z.values()), 1), "unit": "%"})
    if BIG:
        ym = str(max(map(int, C["medicine"])))
        dk_n = sum(c["n"] for g in C["medicine"][ym].values() for t, c in g.items() if t in MED and c.get("n"))
        dk_p = sum(sum(C["pop"][ym][s][c_]) for s in ("1", "2") for c_ in "UGEF")
        fit.append({"what": "Prescriptions per person", "when": ym, "sandbox": round(BIG[f"LMDB{ym}12"] / len(files[f"BEF{ym}12"]), 1), "denmark": round(dk_n / dk_p, 1), "unit": ""})
    S["fit"] = fit
    S["dashboard"] = dashboard(files)
    S["firms"] = firm_side(files)
    # for the picture at the top of the page: one character per person in order of birth. born: 0 before the first year,
    # then 1, 2 ... for each year; gone: 0 still alive at the end, else the year of death counted the same way (base 36)
    code = "0123456789abcdefghijklmnopqrstuvwxyz"
    order = sorted(ALL, key=lambda p: (p.born, p.pnr))
    S["lights"] = {"born": "".join(code[max(0, p.born.year - Y0 + 1)] for p in order), "gone": "".join(code[p.died.year - Y0 + 1] if p.died else "0" for p in order)}
    # a few lives to follow on the page
    bef_by = {n: {r[0]: r for r in rows} for n, rows in files.items() if n.startswith("BEF")}
    ind_by = {n: {r[0]: r for r in rows} for n, rows in files.items() if n.startswith("IND")}
    udd_by = {n: {r[0]: r for r in rows} for n, rows in files.items() if n.startswith("UDDA")}

    def life(p, why):
        rows = []
        for y in range(Y0 - 1, Y1 + 1):
            b = bef_by[f"BEF{y}12"].get(p.pnr)
            if b is None:
                continue
            i = ind_by.get(f"IND{y}12", {}).get(p.pnr)
            u = udd_by.get(f"UDDA{y}09", {}).get(p.pnr)
            rows.append({"year": y, "ALDER": b[2], "KOM": b[4], "kom_name": C["kom"][b[4]][0], "CIVST": b[7], "FAMILIE_TYPE": b[10], "PLADS": b[11], "ANTPERSF": b[12],
                         "ANTBOERNF": b[13], "HFAUDD": u[1] if u else "", "LOENMV_13": i[1] if i else None, "OFF_OVERFORSEL_13": i[4] if i else None,
                         "DISPON_13": i[11] if i else None})
        titles = {c: t for codes in EDU.values() for c, t in codes}
        return {"why": why, "PNR": p.pnr, "KOEN": p.sex, "FOED_DAG": p.born.isoformat(), "DODDATO": p.died.isoformat() if p.died else "", "IE_TYPE": p.ie,
                "n_children": len(p.kids), "rows": rows, "edu": [[d.isoformat(), c, titles[c]] for d, c, _ in p.path if d.year <= Y1]}
    pick = []
    cands = [
        ("Born in the first year, followed to age 17", lambda p: p.born.year == Y0 and p.died is None),
        ("Finishes a master's degree, marries and has children", lambda p: p.sex == 2 and p.level == "H70" and Y0 + 2 <= p.path[-1][0].year <= Y0 + 6 and p.civ == "G" and
         sum(1 for k in p.kids if k.born.year >= Y0) >= 2 and p.died is None),
        ("Has a vocational education, marries and divorces", lambda p: p.sex == 1 and p.level == "H30" and p.civ == "F" and p.civd.year > Y0 + 3 and 30 <= p.age(Y0) <= 45 and p.died is None),
        ("Retires during the period", lambda p: 55 <= p.age(Y0) <= 58 and p.died is None and p.civ == "G"),
        ("Widowed, then dies", lambda p: p.sex == 2 and p.civ == "E" and p.civd.year >= Y0 + 2 and p.died is not None and p.died.year >= Y0 + 8),
        ("Descendant of immigrants who grows up and leaves home", lambda p: p.ie == 3 and 8 <= p.age(Y0) <= 12 and p.died is None and p.home is None),
    ]
    for why, f in cands:
        c = [p for p in ALL if f(p)]
        if c:
            pick.append(life(sorted(c, key=lambda p: p.pnr)[0], why))
    S["lives"] = pick
    # population by age and sex at the start and the end, with Denmark for comparison (shares in %)
    pyr = {}
    for y in (Y0 - 1, Y1):
        rows = files[f"BEF{y}12"]
        sbc = Counter((r[3], min(r[2] // 5, 19)) for r in rows)
        dkc = Counter()
        for s in ("1", "2"):
            for c in "UGEF":
                for a in range(126):
                    dkc[(int(s), min(a // 5, 19))] += C["pop"][str(y + 1)][s][c][a]
        tot_d = sum(dkc.values())
        pyr[str(y + 1)] = {"sandbox": {str(s): [round(100 * sbc[(s, g)] / len(rows), 2) for g in range(20)] for s in (1, 2)},
                           "denmark": {str(s): [round(100 * dkc[(s, g)] / tot_d, 2) for g in range(20)] for s in (1, 2)}}
    S["pyramid"] = pyr
    if PLANT:
        S["planted"] = {"effects": list(PLANTED.values()), "truth": truth}
    with open(about or ABOUT, "w", encoding="utf-8") as fh:
        json.dump(S, fh, ensure_ascii=False, indent=1)
    print(f"people ever: {len(ALL):,} | living at the end: {len(living):,} | files: {len(files)} | zip: {S['zip_mb']} MB | rows: {S['rows']}")
    jm = {k: sum(LOG[y][k] for y in LOG) for k in ("kept_job_after_move", "new_job_after_move", "places_added", "no_place_left")}
    print(f"   jobs and moves home, all years: {jm['kept_job_after_move']:,} people kept the job after a move to another municipality, {jm['new_job_after_move']:,} looked for a new one; "
          f"{jm['places_added']:,} places added to a full workplace, of them {jm['no_place_left']:,} because no place was left in the country")
    for r in S["by_year"][::4] + [S["by_year"][-1]]:
        print("  ", r)
    for f in fit:
        print(f"   {f['what']:<52} {f['when']:<16} sandbox {f['sandbox']:>7} | Denmark {f['denmark']:>7} {f['unit']}")
    print("   lives picked:", [l["why"] for l in pick])
    print("   against replication code:", conf)
    if PLANT:
        print(f"   planted: kappa {KAPPA} | earnings penalty on the answer key at year {truth['event_time']}: {truth['reached']} (target {truth['target']}, {truth['mothers']} mothers) | participation {truth['participation']} | by children {truth['by_children']}")
    else:
        print(f"   planted: nothing ({PLANT_WHY})")


if __name__ == "__main__":
    main()
