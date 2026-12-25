"""The cause-of-death register (DODSAASG, Dødsårsagsregister) for the population that generate.py simulates.

One file, DODSAASG2022: a row is one death of 2008 to 2022, and a person has at most one. The real register covers 2002 to
2022 and is closed; Statistics Denmark lists the one dataset DODSAASG2022. Deaths of 2023 to 2025 are in DOD and have no
row here (the real ones are in another register, DODSAARSAGER). The register is read off lives that are already
simulated (DOD, BEF and the cancer register T_TUMOR) with random draws of its own, so the files of the other registers
stay exactly as they were. It never reads wages, income or jobs, so it is the same with and without the planted effect.

Names come from Statistics Denmark's variable list; form, values and meaning from the Danish Health Data Authority's
documentation of the register (K["documentation"]). How many die of what, by year, sex and age, is StatBank table DODA1; which B
group inside an A group, StatBank table DODB1 by period and sex, with the ages of Eurostat's table hlth_cd_aro; which code inside a
B group, the authority's published counts where there are any, and otherwise a rule set by hand. fetch_deaths.py puts it all in
deaths.json, says what each source allows, and has the rules. STYLISED, as in generate.py:
- The code inside a group where nothing is published: every rule in rest() and inner() of fetch_deaths.py. So the A and
  the B group follow published numbers; most of the finer codes do not and must not be studied.
- The people found dead are those whose drawn cause is R989, and only they; D_DODSDATO is empty for them, as documented.
- DODA1's open age band 85+ is split in three, starting from Eurostat's pattern (fetch_deaths.py).
- Codes inside a group use shares pooled over five years.
- Who has which cause: at random within a year, sex and age band, except cancer, Covid-19 and childbirth.
- Cancer goes first to people with a malignant tumour in T_TUMOR (cancer_deaths()). The cause has the tumour's primary site;
  the code inside the site is drawn from deaths.json, so it need not be the tumour's own (from_tumour()). Two
  exceptions: someone with other skin cancer (C44) only counts as having no tumour once the others are used up, and
  someone with a secondary cancer (C77 to C79) dies of one of unknown origin (C80), because a secondary cancer is not an underlying cause.
- Covid-19 only from 1 March 2020; a childbirth cause only within 365 days of a birth; nobody dies of a condition of the
  first weeks of life at age 0, because the infants who die here are older than that.
- No link to prescriptions, education, income or region.
Not verified: that the file is cumulative (inferred from its number of rows); how C_LISTEA and C_LISTEB are stored; the
groups and the manner of Covid-19 deaths; the fourth character 9 of the categories in K["nine_not_verified"]; that
Statistics Denmark's copy has the types of the authority's table; which codes were in force in each year (the list is that of today).

Not here, although in the real register:
- C_SEX: two official texts give different letters for women. Sex is KOEN in BEF.
- C_LISTE49, C_LISTE14: no official ICD-10 ranges of these groups were found.
- C_DODSSTED, C_PRAECIS_DODSSTED (place of death): no published counts for 2008 to 2014 were found.
- C_DOD_1A to C_DOD_28 (the causes on the certificate): no published joint distribution; it would be invented medicine.
- C_OBDUKTION, C_FINDESTED, C_PRAECIS_FINDESTED, D_FINDEDATO, C_HAENDELSESSTED, C_DODKOM, C_DODREGION, AAR, CPRTJEK, CPRTYPE:
  no published counts by cause or age, or no documented values.
- C_OPERATION, C_LAEGEFUNKTION, C_BOPKOMF07, C_BOPAMTF07: end or are empty in the years covered here."""
import json, os, random, re
from collections import Counter, defaultdict
from datetime import date
from cancer_register import K as _CANCER, within

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "deaths.json"), encoding="utf-8"))
_LIST = {v[0]: v for v in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]["DODSAASG"]["variables"]}
lab = lambda v: _LIST[v][1]      # Statistics Denmark's own label; for most names here its list prints the name itself
FIRST, LAST = K["years"]
FILE = f"DODSAASG{LAST}"

SCHEMA = {
    "DODSAASG": ("Dødsårsagsregister",
                 "Causes of death: one row per death from 2008 to 2022, one per person. One file for all years, as Statistics Denmark lists it; the real one starts in 2002 and ends in 2022, when another register (DODSAARSAGER) takes over, "
                 "so the deaths of 2023 to 2025 are in DOD and not here. A few deaths of 2008 to 2022 in DOD have no row either (about 6 in 1,000, the published share of deaths whose cause is not stated): keep them as a missing cause when you merge. "
                 "The order of the columns is the sandbox's own, not Statistics Denmark's: refer to variables by name",
                 "DODSAASG2022", [
        ("PNR", lab("PNR"), "Person identifier. Everybody here is in DOD, and in BEF until the December before the death."),
        ("D_DODSDATO", lab("D_DODSDATO"), "Date of death: DODDATO in DOD. Empty for someone who was found dead, as documented; here those are the people whose cause is R989 (found dead, cause unknown), and only they (STYLISED). Take the year from D_STATDATO."),
        ("D_STATDATO", lab("D_STATDATO"), "Date of death, or the date the person was found when the date of death is not known: the date the documentation says is normally used for counts over time. Never empty; here always DODDATO in DOD."),
        ("V_ALDER", lab("V_ALDER"), "Age in completed years on the day in D_STATDATO."),
        ("C_BOPKOM", lab("C_BOPKOM"), "Municipality of residence, text of three digits: KOM in BEF on 31 December of the year before the death."),
        ("C_REGION", lab("C_REGION"), "Region of residence, text of four digits: 1081 Nordjylland, 1082 Midtjylland, 1083 Syddanmark, 1084 Hovedstaden, 1085 Sjælland. The documentation gives the length; the list of codes is that of the register that follows (DODSAARSAGER), so not verified for this one."),
        ("C_DODTILGRUNDL_ACME", lab("C_DODTILGRUNDL_ACME"), "The underlying cause of death, the one that statistics use: an ICD-10 code of one capital letter and three digits, with no dot and no D in front (C349, I219). R990 is a Danish code: the death certificate was not received. "
                                "A category without a finer code ends in 9 (C619, I649), as documented; accidents and other external causes have a 9 by the same rule, not verified. How many die of each of the 24 groups of the A list follows StatBank table DODA1 by year, sex and age, and the B group "
                                "StatBank table DODB1 by sex. The code inside a B group follows published counts only for the frequent ones; the others are shared out by rule (STYLISED), so do not study them. Who has which cause is drawn at random within year, sex and age, but a cancer death goes first to people with a tumour of that site in T_TUMOR, whose code can be another one of the site (STYLISED)."),
        ("C_DODSMAADE", lab("C_DODSMAADE"), "Manner of death, text: 5 natural, 0 accident, 2 suicide, 1 violence, 4 not stated. It follows from the cause by the documented key. Empty for causes from Y40 on, which the key does not have; 5 for Covid-19, which is younger than the key (not verified). "
                        "The codes are not those of the register before 2002, where 1 is natural death."),
        ("C_LISTEA", lab("C_LISTEA"), "Group of the underlying cause, the 24 groups of the A list as the code sheet prints them: A-01 to A-24, and A-23x for Covid-19 (documented for the register that follows). A-02 is cancer, A-08 heart disease, A-10 respiratory disease. "
                     "Not verified: how the real file stores them; the documentation gives a length of 2, which cannot hold them. Build your groups from C_DODTILGRUNDL_ACME."),
        ("C_LISTEB", lab("C_LISTEB"), "The same in the 108 groups of the B list: B-001 to B-108, and B-107x for Covid-19. B-016 is lung cancer, B-057 ischaemic heart disease. Not verified: how the real file stores them. Build your groups from C_DODTILGRUNDL_ACME."),
    ]),
}
TEXT = {"C_BOPKOM", "C_REGION", "C_DODTILGRUNDL_ACME", "C_DODSMAADE", "C_LISTEA", "C_LISTEB"}
DATES = {"D_DODSDATO", "D_STATDATO"}
COLS = [v[0] for v in SCHEMA["DODSAASG"][3]]
CAUSES = K["causes"]                         # A01 ... A24, A23X and UOPL (no row in the register), in alphabetical order
CANCER, COVID, BIRTH, PERINATAL, NO_PAPER, NO_ROW = "A02", "A23X", "A15", "A16", "A24", "UOPL"
COVID_FROM = "2020-03-01"                    # STYLISED: no table by month and cause was found
FOUND_DEAD = "R989"                          # "Causa ignota, fundet død" in the documentation of c_dodtilgrundl_acme
SINCE_BIRTH = 365                            # days; STYLISED
assert set(CAUSES) >= {CANCER, COVID, BIRTH, PERINATAL, NO_PAPER, NO_ROW} and CAUSES == sorted(CAUSES)


# ---------- the groups of the A and the B list, and the manner of death ----------
def _within(code, pairs):
    return any(lo <= code[:len(lo)] and code[:len(hi)] <= hi for lo, hi in pairs)


_GROUPS = {}


def groups(code):
    """The A group and the B group of a four-character code (Tabel 21 of the authority's report for 2019)."""
    if code not in _GROUPS:
        if code == "R990":
            _GROUPS[code] = ("A-24", "B-108")
        else:
            hit = [g[0] for g in K["groups"] if g[0] not in ("A-24", "B-108") and _within(code, g[4])]
            assert len(hit) == 2 and hit[0][0] == "A" and hit[1][0] == "B", f"{code} is not in one A and one B group: {hit}"
            _GROUPS[code] = tuple(hit)
    return _GROUPS[code]


def cause_of(code):
    """DODA1's cause (A01 ... A23X) for a code."""
    return groups(code)[0].replace("-", "").upper()


def manner(code):
    """C_DODSMAADE by the documented key. Covid-19 (U07) is not in it: natural, not verified. From Y40 on it has no line."""
    c = code[:3]
    return "5" if c <= "R99" or c == "U07" else "0" if "V01" <= c <= "X59" else "2" if "X60" <= c <= "X84" else "1" if "X85" <= c <= "Y09" else "4" if "Y10" <= c <= "Y36" else ""


ONLY_WOMEN = [("A34", "A34"), ("C51", "C58"), ("D06", "D06"), ("D070", "D073"), ("D25", "D28"), ("D39", "D39"), ("E28", "E28"), ("F53", "F53"), ("M800", "M801"), ("M810", "M811"), ("N70", "N98"), ("O00", "O99"), ("Q50", "Q52"), ("R87", "R87")]
ONLY_MEN = [("B260", "B260"), ("C60", "C63"), ("D074", "D076"), ("D176", "D176"), ("D29", "D29"), ("D40", "D40"), ("E29", "E29"), ("E895", "E895"), ("I861", "I861"), ("N40", "N51"), ("Q53", "Q55"), ("R86", "R86")]
IN_USE = {c[1:]: (a, b) for c, _, a, b in _CANCER["icd10"]}      # the cancer codes: first and last day in use, from the authority's cancer register


def possible(code, sex, age, day):
    """Can someone of this sex and age die of it on this day? Organs of the other sex; sudden infant death (R95) only under 5; the ages that the
    authority checks by hand, for causes whose ages are not published (fetch_deaths.py, AGES_CHECKED); cancer codes only while they are in use."""
    a, b = IN_USE.get(code, ("", "9"))
    return (not _within(code, ONLY_MEN if sex == 2 else ONLY_WOMEN) and (age < 5 or code[:3] != "R95") and a <= day <= b
            and all(x <= age <= y for lo, hi, x, y in K["ages_checked"] if _within(code, [(lo, hi)])))


# ---------- the published numbers ----------
period = lambda y: (y - FIRST) // 5          # 2008-2012, 2013-2017, 2018-2022: the years over which codes are pooled


def band(age):
    """The place of an age in K["bands"]: 0, 1-4, 5-9 ... 90-94, 95 and over."""
    return 0 if age == 0 else 1 if age < 5 else min(20, age // 5 + 1)


assert [band(a) for a in (0, 1, 4, 5, 84, 85, 94, 95, 110)] == [0, 1, 1, 2, 17, 18, 19, 20, 20] and len(K["bands"]) == 21


def weights(y, s, b):
    """DODA1's deaths by cause (in the order of CAUSES) for a year, sex and age band. A cell where nobody died in Denmark
    has the numbers of its five years, and failing that of all years. A16, conditions of the first weeks of life, is
    left out at age 0: nobody here dies that young."""
    for years in ([y], [t for t in range(FIRST, LAST + 1) if period(t) == period(y)], range(FIRST, LAST + 1)):
        w = [sum(K["deaths"][str(t)][str(s)][b][k] for t in years) for k in range(len(CAUSES))]
        if b == 0:
            w[CAUSES.index(PERINATAL)] = 0
        if sum(w):
            return w
    raise AssertionError(f"no published deaths for sex {s} in the age band {K['bands'][b]}")


_PARTS = [{int(x): defaultdict(list) for x in "12"} for _ in range(3)]          # period, sex -> cause -> the parts of its B groups with their deaths by band
_A = {g[0]: g[1].replace("-", "").upper() for g in K["groups"]}
for _p, _d in enumerate(K["parts"]):
    for _s in "12":
        for _q in sorted(_d[_s]):
            _PARTS[_p][int(_s)][_A[_q] if _q in _A else _A[_q[:-1]]].append((_q, _d[_s][_q]))
_CODES = {}


def codes(p, s, b, cause):
    """code -> deaths, for a period, sex, age band and one of DODA1's causes: the deaths of each part of its B groups times the code's share of the part."""
    k = (p, s, b, cause)
    if k not in _CODES:
        _CODES[k] = {c: n[b] * v for q, n in _PARTS[p][s][cause] if n[b] > 0 for c, v in K["shares"][p][str(s)][q].items()}
    return _CODES[k]


def pick(own, table):
    """One key of a table of weights, drawn in the order of the keys."""
    keys = sorted(table)
    return own.choices(keys, weights=[table[k] for k in keys])[0]


def drawn_from(own, cause, places, fits):
    """A code of the cause that fits, from the first of the places (lists of period, sex, band) that has one; None if none has."""
    for some in places:
        table = Counter()
        for q in some:
            for c, n in codes(*q, cause).items():
                if fits(c):
                    table[c] += n
        if table:
            return pick(own, table)
    return None


def code_for(own, cause, p, s, b, age, day):
    """A code inside a group: by period, sex and age band; if no published number leads to one, over all ages, and then over both sexes and all
    years. Never one that the person's sex or age rules out."""
    c = drawn_from(own, cause, ([(p, s, b)], [(p, s, k) for k in range(21)], [(q, x, k) for q in range(3) for x in (1, 2) for k in range(21)]), lambda c: possible(c, s, age, day))
    assert c, f"no code for the group {cause}"
    return c


# ---------- cancer ----------
def site(code):
    """The site of a cancer: its B group, with other skin cancer (C44) and secondary or unknown cancer (C77 to C80) apart from B-034."""
    return "C44" if code[:3] == "C44" else "C77-C80" if "C77" <= code[:3] <= "C80" else groups(code)[1]


SITES = defaultdict(Counter)                 # (period, sex, band) -> site -> deaths
for _p in range(3):
    for _s in (1, 2):
        for _b in range(21):
            for _c, _n in sorted(codes(_p, _s, _b, CANCER).items()):
                if not _within(_c, ONLY_MEN if _s == 2 else ONLY_WOMEN):
                    SITES[(_p, _s, _b)][site(_c)] += _n


_PRIMARY = {}


def primary(code):
    """The primary site of a cancer: the site() it lies in and, inside that, its line in the table of 73 sites of the
    authority's report on new cancers, by which T_TUMOR is made (lung with windpipe, ovary with tube). Codes that lie in
    no line, and secondary and unknown cancer, have site() only."""
    if code not in _PRIMARY:
        z = site(code)
        _PRIMARY[code] = (z, None if z == "C77-C80" else next((k for k, t in enumerate(_CANCER["sites"]) if within("D" + code, t["icd10"])), None))
    return _PRIMARY[code]


def from_tumour(own, tumour, p, s, b, age, day):
    """The underlying cause for someone who dies of a tumour in T_TUMOR: a code of the same primary site, drawn from deaths.json for the
    period, sex and age band. T_TUMOR draws every code of a site with equal chance, so its own code cannot be kept: far too many
    would die of cancer of the windpipe, of which the authority counts at most 5 deaths a year (2002 to 2014). If the band has no death of the site in the
    period, all three periods count; if it has none in any, the band's deaths from the other codes of site(); then all ages."""
    close, wide = (lambda c: primary(c) == primary(tumour) and possible(c, s, age, day)), (lambda c: site(c) == site(tumour) and possible(c, s, age, day))
    here, every = [(p, s, b)], [(q, s, b) for q in range(3)]
    for fits, places in ((close, [here, every]), (wide, [here, every]), (close, [[(q, s, k) for q in range(3) for k in range(21)]])):
        c = drawn_from(own, CANCER, places, fits)
        if c:
            return c
    return tumour


LINKS = ("same code", "same category", "same primary site", "same group of sites", "another cancer only", "no tumour")


def nearest(code, tumours):
    """How close the cause of a cancer death is to the nearest of the person's malignant tumours, from LINKS."""
    ways = (lambda t: t == code, lambda t: t[:3] == code[:3], lambda t: primary(t) == primary(code), lambda t: site(t) == site(code), lambda t: True)
    return next((name for name, f in zip(LINKS, ways) if any(map(f, tumours))), LINKS[-1])


def cancer_deaths(cells, want, tumours, stream):
    """Who dies of cancer, and of which. STYLISED: the rates, the order of the passes and the exception.

    want: how many cancer deaths each cell (year, sex, age band) has; it is not changed here. Returns person -> (tumour
    code, None) or (None, site), and does this in three passes:
    1. The deaths by site in deaths.json give how many cancer deaths of a site a period needs; over the people who die in the
       period with such a tumour that is the site's rate (at most 1). Everybody with a malignant tumour dies of it with
       the chance of its rate; of several tumours the one with the highest rate counts, the latest if they are equal, and
       other skin cancer only if there is nothing else. Where the cell has fewer cancer deaths, chance decides.
    2. Cancer deaths left over go to the cell's other people with a tumour, more easily the higher the rate; not to
       people with other skin cancer only.
    3. Cancer deaths still left go to people without such a tumour in T_TUMOR. The site is drawn from those of deaths.json
       for the period, sex and age, weighted by the part of the period's need that the first two passes left open.
    So a cancer death without a tumour occurs only in a cell where everybody with a malignant tumour other than C44 has
    died of cancer; checks() stops the run if that is not so."""
    need, have = Counter(), Counter()
    for (y, s, b), people in sorted(cells.items()):
        p, t = period(y), sum(SITES[(period(y), s, b)].values())
        assert t or not want[(y, s, b)], f"no published cancer death for sex {s} in the age band {K['bands'][b]}"
        for z, n in SITES[(p, s, b)].items():
            need[(p, s, z)] += want[(y, s, b)] * n / t
        for q in people:
            for z in {site(c) for _, c in tumours.get(q, ())}:
                have[(p, s, z)] += 1
    rate = {k: min(1.0, need[k] / have[k]) for k in have}
    out, met, left = {}, Counter(), {}
    for cell, people in sorted(cells.items()):
        y, s, b = cell
        own, p = stream[cell], period(y)
        first, second = [], []
        for q in people:
            if q in tumours:
                r, c = max(((site(c) != "C44", rate[(p, s, site(c))], d, c) for d, c in tumours[q]))[1::2]
                if own.random() < r:
                    first.append((own.random(), q, c))
                elif site(c) != "C44":
                    second.append((-own.expovariate(1) / r if r else float("-inf"), own.random(), q, c))   # the largest first: chances in proportion to the rate
        chosen = [(q, c) for _, q, c in sorted(first)[:want[cell]]]
        chosen += [(q, c) for *_, q, c in sorted(second, reverse=True)[:want[cell] - len(chosen)]]
        for q, c in chosen:
            out[q] = (c, None)
            met[(p, s, site(c))] += 1
        left[cell] = want[cell] - len(chosen)
    for cell, people in sorted(cells.items()):
        y, s, b = cell
        if left[cell]:
            own, p = stream[cell], period(y)
            free = [q for q in people if q not in out]
            share = SITES[(p, s, b)]
            w = {z: n * max(0.0, 1 - met[(p, s, z)] / need[(p, s, z)]) if need[(p, s, z)] else 0.0 for z, n in share.items()}
            w = w if any(w.values()) else dict(share)
            for q in sorted(own.sample(free, left[cell])):
                out[q] = (None, pick(own, w))
    return out


# ---------- the register ----------
def the_dead(G, files):
    """Everyone who died from FIRST to LAST: person -> (date of death, sex, age on the day, municipality, region), the last
    two from BEF of the December before; the tumours each had on that day (date, code without the D; malignant only); and the women who
    had a child in the SINCE_BIRTH days before."""
    death = {r[0]: r[1] for r in files[f"DOD{G.Y1}"] if FIRST <= int(r[1][:4]) <= LAST}
    who = {}
    births = set()
    for y in range(FIRST - 1, LAST + 1):
        for r in files[f"BEF{y}12"]:
            d = death.get(r[0])
            if d and int(d[:4]) == y + 1:
                who[r[0]] = (d, r[3], y + 1 - int(r[1][:4]) - (d[5:] < r[1][5:]), f"{int(r[4]):03d}", f"10{r[5]}")
            m = r[14]                        # MOR_ID
            if m in death and 0 <= (date.fromisoformat(death[m]) - date.fromisoformat(r[1])).days <= SINCE_BIRTH:
                births.add(m)
    assert set(who) == set(death), "someone who died is not in BEF of the December before"
    tumours = defaultdict(list)
    for r in files[f"T_TUMOR{G.Y1}"]:
        if r[0] in death and r[2] <= death[r[0]] and r[3][1] == "C":
            tumours[r[0]].append((r[2], r[3][1:]))
    return who, {q: sorted(t) for q, t in tumours.items()}, births


def after(G, files, rnd):
    """The register, made once all lives and the cancer register are there.

    A cell is a year of death, a sex and an age band. For its deaths as many causes are drawn, independent of each other,
    with DODA1's shares of the cell; what follows only decides who gets which. UOPL (cause not stated) is a death without
    a row. Everything of a cell comes from a random stream of its own, and so does the code of a person."""
    who, tumours, births = the_dead(G, files)
    base = rnd.getrandbits(64)
    cells = defaultdict(list)
    for q in sorted(who):
        d, s, age, _, _ = who[q]
        cells[(int(d[:4]), s, band(age))].append(q)
    stream = {(y, s, b): random.Random(f"{base}:cell:{y}:{s}:{b}") for y, s, b in cells}
    drawn = {cell: Counter(stream[cell].choices(CAUSES, weights=weights(*cell), k=len(cells[cell]))) for cell in sorted(cells)}
    cancer = cancer_deaths(cells, {cell: drawn[cell][CANCER] for cell in cells}, tumours, stream)
    cause = {q: CANCER for q in cancer}
    for cell in sorted(cells):
        own, labels = stream[cell], drawn[cell]
        del labels[CANCER]
        free = [q for q in cells[cell] if q not in cause]
        own.shuffle(free)
        nobody = {CANCER}                    # groups that are not drawn again
        while True:                          # Covid-19 and childbirth: only people whom it can have been
            c = next((c for c in (COVID, BIRTH) if labels[c]), None)
            if c is None:
                break
            labels[c] -= 1
            q = next((q for q in free if (who[q][0] >= COVID_FROM if c == COVID else q in births)), None)
            if q is not None:
                cause[q] = c
                free.remove(q)
                continue
            nobody.add(c)                    # nobody left: another cause of the cell instead
            w = [0 if k in nobody else n for k, n in zip(CAUSES, weights(*cell))]
            labels[own.choices(CAUSES, weights=w)[0] if any(w) else NO_PAPER] += 1
        rest = [c for c in sorted(labels) for _ in range(labels[c])]
        assert len(rest) == len(free), f"{cell}: {len(rest)} causes for {len(free)} deaths"
        cause.update(zip(free, rest))
    rows = []
    for q in sorted(who):
        d, s, age, kom, reg = who[q]
        if cause[q] == NO_ROW:
            continue
        own, p, b = random.Random(f"{base}:{q}"), period(int(d[:4])), band(age)
        if cause[q] == NO_PAPER:
            code = "R990"
        elif q in cancer:
            tumour, z = cancer[q]
            code = from_tumour(own, tumour, p, s, b, age, d) if tumour else pick(own, {c: n for c, n in codes(p, s, b, CANCER).items() if site(c) == z and possible(c, s, age, d)})
        else:
            code = code_for(own, cause[q], p, s, b, age, d)
        rows.append([q, "" if code == FOUND_DEAD else d, d, age, kom, reg, code, manner(code), *groups(code)])
    files[FILE] = rows


def checks(G, files):
    """What must hold inside the file, between it and DOD, BEF and T_TUMOR, and against DODA1; the run stops if one fails."""
    rows, c = files[FILE], {v: k for k, v in enumerate(COLS)}
    who, tumours, births = the_dead(G, files)
    n_of = lambda cs, f: sum(1 for x in cs if f(x))
    # the file
    assert [n for n in files if n.startswith("DODSAASG")] == [FILE], "DODSAASG: not one file"
    assert all(v in _LIST for v in COLS), f"{FILE}: a name that is not in Statistics Denmark's list"
    assert all(len(r) == len(COLS) for r in rows) and [r[0] for r in rows] == sorted({r[0] for r in rows}), f"{FILE}: columns, order, or a person twice"
    a_values, b_values = {g[0] for g in K["groups"] if g[0][0] == "A"}, {g[0] for g in K["groups"] if g[0][0] == "B"}
    parent = {g[0]: g[1] for g in K["groups"]}
    known = {x for d in K["shares"] for t in d.values() for v in t.values() for x in v} | {"R990"}
    born = {r[0]: r[1] for y in range(FIRST - 1, LAST) for r in files[f"BEF{y}12"] if r[0] in who}
    home = {y: {r[0]: (r[4], r[5]) for r in files[f"BEF{y}12"] if r[0] in who} for y in range(FIRST - 1, LAST)}
    dod = {r[0]: r[1] for r in files[f"DOD{G.Y1}"]}
    for r in rows:
        q, d, code = r[0], r[c["D_STATDATO"]], r[c["C_DODTILGRUNDL_ACME"]]
        assert dod.get(q) == d and FIRST <= int(d[:4]) <= LAST, f"{FILE}: {q} did not die on {d}"
        assert r[c["D_DODSDATO"]] == ("" if code == FOUND_DEAD else d), f"{FILE}: the date of death of {q}, whose cause is {code}"
        b, a = date.fromisoformat(born[q]), date.fromisoformat(d)
        assert r[c["V_ALDER"]] == a.year - b.year - ((a.month, a.day) < (b.month, b.day)) >= 0, f"{FILE}: the age of {q}"
        kom, reg = home[a.year - 1][q]
        assert r[c["C_BOPKOM"]] == str(kom).zfill(3) and len(r[c["C_BOPKOM"]]) == 3 and r[c["C_REGION"]] == str(1000 + int(reg)) and 1081 <= 1000 + int(reg) <= 1085, f"{FILE}: the home of {q}"
        assert re.fullmatch(r"[A-Z]\d{3}", code) and (code in known or code in {t for _, t in tumours.get(q, ())}), f"{FILE}: {code} is not in the list of codes"
        ga, gb = groups(code)
        assert (r[c["C_LISTEA"]], r[c["C_LISTEB"]]) == (ga, gb) and ga in a_values and gb in b_values and parent[gb] == ga, f"{FILE}: the groups of {code}"
        assert r[c["C_DODSMAADE"]] == manner(code) in ("5", "0", "2", "1", "4", ""), f"{FILE}: the manner of {code}"
        s, age = who[q][1], who[q][2]
        assert possible(code, s, age, d) and not (code[0] == "O" and q not in births) and not (code[0] == "P" and age == 0) and not (code[:3] == "U07" and d < COVID_FROM), f"{FILE}: {code} for {q}, sex {s}, age {age}, {d}"
    # every death has a row, or is one of the few without
    cells = defaultdict(list)
    for q in who:
        cells[(int(who[q][0][:4]), who[q][1], band(who[q][2]))].append(q)
    exp, var = Counter(), Counter()          # (sex, cause) -> deaths expected from the shares of the cells, and the variance of a draw
    for (y, s, b), people in cells.items():
        w = weights(y, s, b)
        for k, n in zip(CAUSES, w):
            share = n / sum(w)
            exp[(s, k)] += len(people) * share
            var[(s, k)] += len(people) * share * (1 - share)
    got = Counter((who[r[0]][1], cause_of(r[c["C_DODTILGRUNDL_ACME"]])) for r in rows)
    for s in (1, 2):
        got[(s, NO_ROW)] = n_of(who.values(), lambda x: x[1] == s) - n_of(rows, lambda r: who[r[0]][1] == s)
    for k in CAUSES:                         # not by cell or by year: a hard test on small numbers would stop sound populations
        for sexes in [(1, 2)] + ([(1,), (2,)] if k in (CANCER, "A08", "A10", "A19") else []):
            e, v, g = (sum(t[(s, k)] for s in sexes) for t in (exp, var, got))
            assert abs(g - e) <= 5 * v ** 0.5 + 3, f"{FILE}: {g} deaths of {k} for sex {sexes} where about {e:.0f} are expected"
    # a cancer death has its tumour, or everybody in the cell with a malignant tumour other than C44 died of cancer
    code = {r[0]: r[c["C_DODTILGRUNDL_ACME"]] for r in rows}
    of_cancer = {q for q, x in code.items() if x[0] == "C"}
    link, total = Counter(), Counter()       # (period, how close the nearest tumour is) -> cancer deaths
    for (y, s, b), people in cells.items():
        spared = [q for q in people if q not in of_cancer and any(t[:3] != "C44" for _, t in tumours.get(q, ()))]
        for q in people:
            if q in of_cancer:
                how = nearest(code[q], [t for _, t in tumours.get(q, ())])
                total[period(y)] += 1
                link[(period(y), how)] += 1
                assert how in LINKS[:4] or not spared, f"{FILE}: {q} died of {code[q]} without its tumour while {spared[0]} had one"
    print(f"   {FILE}: {len(rows):,} rows; {len(who) - len(rows)} deaths without a row; {n_of(rows, lambda r: not r[c['D_DODSDATO']])} found dead, D_DODSDATO empty")
    print("   cancer deaths by the nearest tumour in T_TUMOR: " + "; ".join(f"{FIRST + 5 * p}-{FIRST + 5 * p + 4} " + ", ".join(f"{h} {link[(p, h)]}" for h in LINKS) + f", of {total[p]}" for p in range(3)))
