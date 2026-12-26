"""Two small registers that copy what the population register (BEF) already says: FTBARN, children and their parents, and IEPE, origin.

Each is one file, FTBARN2025 and IEPE2025: Statistics Denmark's list shows one dataset of each register, that of 2025. A row is a
person, and a person has one row. Nothing is drawn, so there is no random stream, and no published number is used; the files
of the other registers stay exactly as they were. Both are the same with and without the planted effect, because BEF is.

- FTBARN: everyone who is in at least one BEF file with a mother or a father (MOR_ID or FAR_ID). MOR1 is MOR_ID, FAR1 is FAR_ID,
  FOED_DAG and KOEN are those of BEF.
- IEPE: everyone who is in at least one BEF file, with IE_TYPE and OPR_LAND of BEF. Both never change for a person here, as
  checks() makes sure, so one row holds for every year.

Names and labels are Statistics Denmark's (dst_variables.json). What a variable means is on its page, under
https://www.dst.dk/da/Statistik/dokumentation/Times/ : fertilitetsdatabasen/mor1, /far1, /foed-dag and /koen;
cpr-oplysninger/ie-type and /opr-land. The types follow papers' code: MOR1 and FAR1 are text that humlum2026 makes numbers of
(4_kids_cohab.sas:47, 63), KOEN is the number 2 for a woman (altindag2024, 04_MFR_gender.do:45), IE_TYPE is compared with the numbers
1, 2 and 3 (daysal2022, 00 NICU.sas:1594).

STYLISED, or other than in the real registers:
- Who has a row in FTBARN. The old database (ended 2012) asked for a link to a mother or a father
  (.../Times/fertilitetsdatabasen--afsluttet-); that this one does too is not verified. Here everybody of Danish origin has a mother, however old; the
  page of the old database calls the links complete for those born from 1960 on. Immigrants have no parents in BEF, with a few
  exceptions, and so no row; the real register takes in immigrant and adopted children.
- MOR1 and FAR1 are the first mother and father registered. Nobody is adopted here and no parent changes, so they are the present ones too.
- Only people alive at the end of 2007 or born later are here. A parent's children who died before that are missing, so a number of
  children counted from this file is too low for older parents. Many parents are in no other file, because they died before 2008.
- Who has a row in IEPE: everyone ever in BEF. Whether the real file of one year has them all is not verified.

Flaws of BEF in version 1.0 that show here (nothing is changed, because BEF is not):
- No date of birth was drawn with the mother's other children in mind: people of the starting population were given a mother by age in years, and from 2008 on births are drawn year
  by year. One in eight pairs of consecutive siblings (7,455 of 59,938 in the full version) is born 2 to 200 days apart, which is impossible, and one in six at most 270 days.
  In 382 of the 7,455 the younger was born in 2008 or later. Do not study the time between births.
- Adults of the starting population were given parents without looking at origin. 416 of the 1,061 descendants (IE_TYPE 3) with a parent have one of Danish origin, which the definition on
  Statistics Denmark's page rules out if that parent is a Danish citizen born in Denmark; and 53 people of Danish origin have two parents who are immigrants or descendants. Nobody born from 2008 on is among the 416.

Not here, although in the real registers. FTBARN: FLERFOLD (no multiple births are simulated; the few siblings born before 2008 who share a birthday do so by chance), LEVENDE_ELLER_DOEDFOEDT (no stillbirths), MOR2, FAR2,
MOR_KOEN, FAR_KOEN, MOR_FOED_ADOP and FAR_FOED_ADOP (no adoptions, no couples of the same sex), INDDAG (nobody immigrates), MDOED,
VAEGT_BARN and LAENGDE_BARN (no birth records), the sources (B_KILDE, M_KILDE, F_KILDE, MFR_OPLYSNING), FOEDTE_POPULATION, FOEDREG_DK, MOR_VFRA and
FAR_VFRA: they would be empty, hold one value or be invented. FOEDAAR, FOEDREG_KODE and the parents' ages follow from BEF; no
paper that was read asks for them here. IEPE: GENERATION, which needs the parents of immigrants. In both CPRTYPE and CPRTJEK."""
import json, os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
_LIST = {r: {v[0]: v[1] for v in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"][r]["variables"]} for r in ("FTBARN", "IEPE")}
CHILDREN, ORIGIN = "FTBARN2025", "IEPE2025"

SCHEMA = {
    "FTBARN": ("Fertilitet - børn",
               "Children and their parents: one row per person who has a mother or a father in BEF. One file for all years, with everyone ever in BEF, whatever their age; the real register starts in 1973. "
               "Children who died before 2008 are missing, and so are immigrants, who have no parents in BEF (with a few exceptions)",
               CHILDREN, [
        ("PNR", _LIST["FTBARN"]["PNR"], "Person identifier of the child."),
        ("FOED_DAG", _LIST["FTBARN"]["FOED_DAG"], "The child's date of birth, as in BEF. Do not study the time between births: many siblings born before 2008, and some born after, are only 2 to 200 days apart."),
        ("KOEN", _LIST["FTBARN"]["KOEN"], "The child's sex: 1 man, 2 woman, as in BEF."),
        ("MOR1", _LIST["FTBARN"]["MOR1"], "PNR of the first mother registered: MOR_ID in BEF. Nobody is adopted here, so it is the present mother too. For many adults it points to a mother who is in no other file (she died before 2008)."),
        ("FAR1", _LIST["FTBARN"]["FAR1"], "PNR of the first father registered: FAR_ID in BEF, with the same gaps; empty when no father is registered."),
    ]),
    "IEPE": ("Indvandrere og Efterkommere",
             "Origin: one row per person ever in BEF. One file; origin never changes for a person in the sandbox, so it holds for every year",
             ORIGIN, [
        ("PNR", _LIST["IEPE"]["PNR"], "Person identifier."),
        ("IE_TYPE", _LIST["IEPE"]["IE_TYPE"], "Origin: 1 Danish origin, 2 immigrant, 3 descendant. As in BEF. For people born before 2008 it can contradict their parents' origin (FTBARN), so do not derive the one from the other."),
        ("OPR_LAND", _LIST["IEPE"]["OPR_LAND"], "Country of origin, Statistics Denmark's country codes; 5100 is Denmark. As in BEF."),
    ]),
}
TEXT = {"MOR1", "FAR1"}   # the other variables have the types they have in BEF
FROM = {CHILDREN: ("PNR", "FOED_DAG", "KOEN", "MOR_ID", "FAR_ID"), ORIGIN: ("PNR", "IE_TYPE", "OPR_LAND")}   # the variables of BEF, in the order of the columns


def places(G, names):
    cols = [v[0] for v in G.SCHEMA["BEF"][3]]
    return [cols.index(v) for v in names]


def population(G, files):
    """The BEF files, the first year first."""
    return [files[f"BEF{y}12"] for y in range(G.Y0 - 1, G.Y1 + 1)]


def after(G, files):
    """Both files, read off the first BEF file each person is in."""
    first = {}
    for rows in population(G, files):
        for r in rows:
            first.setdefault(r[0], r)
    everyone = [first[q] for q in sorted(first)]
    child, origin = places(G, FROM[CHILDREN]), places(G, FROM[ORIGIN])
    mor, far = places(G, ("MOR_ID", "FAR_ID"))
    files[CHILDREN] = [[r[k] for k in child] for r in everyone if r[mor] or r[far]]
    files[ORIGIN] = [[r[k] for k in origin] for r in everyone]


def checks(G, files):
    """What must hold in the two files and between them and every BEF file; the run stops if one fails."""
    for name, reg in ((CHILDREN, "FTBARN"), (ORIGIN, "IEPE")):
        assert [n for n in files if G.name_of(n)[0] == reg] == [name], f"{reg}: not one file"
        cols = [v[0] for v in SCHEMA[reg][3]]
        assert all(v in _LIST[reg] for v in cols), f"{name}: a name that is not in Statistics Denmark's list"
        rows = files[name]
        assert all(len(r) == len(cols) for r in rows) and [r[0] for r in rows] == sorted({r[0] for r in rows}), f"{name}: columns, order, or a person twice"
    kids, origin = {r[0]: r for r in files[CHILDREN]}, {r[0]: r for r in files[ORIGIN]}
    child, orig, (mor, far, born, sex) = places(G, FROM[CHILDREN]), places(G, FROM[ORIGIN]), places(G, ("MOR_ID", "FAR_ID", "FOED_DAG", "KOEN"))
    links, births, sexes = set(), set(), {}   # counted from BEF alone
    for y, rows in zip(range(G.Y0 - 1, G.Y1 + 1), population(G, files)):
        for r in rows:                       # equal to BEF in every year, not only in the first
            assert origin.get(r[0]) == [r[k] for k in orig], f"{ORIGIN}: {r[0]} is not as in BEF{y}12"
            assert kids.get(r[0]) == ([r[k] for k in child] if r[mor] or r[far] else None), f"{CHILDREN}: {r[0]} is not as in BEF{y}12"
            sexes[r[0]] = r[sex]
            links |= {(r[0], r[k], s) for k, s in ((mor, 2), (far, 1)) if r[k]}
            if int(r[born][:4]) >= G.Y0:
                births.add(r[0])
    assert set(origin) == set(sexes) and set(kids) <= set(sexes), "FTBARN or IEPE: somebody who is in no BEF file"
    for k, s in ((3, 2), (4, 1)):            # children per mother and per father, counted from both sides; and the sex of the parents who are here
        assert Counter(r[k] for r in files[CHILDREN] if r[k]) == Counter(p for _, p, t in links if t == s), f"{CHILDREN}: children per parent are not those of BEF"
        assert all(sexes.get(r[k], s) == s and r[k] != r[0] for r in files[CHILDREN] if r[k]), f"{CHILDREN}: a parent of the wrong sex, or somebody's own parent"
    assert births == {r[0] for r in files[CHILDREN] if int(r[1][:4]) >= G.Y0 and r[3]}, f"{CHILDREN}: a birth from {G.Y0} on without a row or without a mother"
    assert all(r[1] in (1, 2, 3) and (r[1] == 1) == (int(r[2]) == 5100) for r in files[ORIGIN]), f"{ORIGIN}: a type that is not 1, 2 or 3, or Danish origin from another country"
    print(f"   {CHILDREN}: {len(kids):,} rows, {len(births):,} of them born from {G.Y0} on; {ORIGIN}: {len(origin):,} rows")
