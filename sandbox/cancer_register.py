"""The Danish Cancer Register (Cancerregisteret, table t_tumor) for the population that generate.py simulates.

The register is read off lives that are already simulated, with random draws of its own, so the files of the other
registers stay exactly as they were: nobody dies, moves or is born because of a tumour here.

Variable names, types, the years each variable exists, code values and the ICD-10 codes in use come from the Danish
Health Data Authority's documentation of the register (dokumentation-af-cancerregisteret.xlsx). The number of tumours,
by group of cancers and by primary site, follows the authority's yearly reports "Nye kræfttilfælde i Danmark" (2016 and
2024). Both are read into cancer.json by
fetch_cancer.py. Everything else is marked STYLISED, as in generate.py.

Not here, although in the real table: basal cell skin cancer, carcinoma in situ of breast and cervix, cervical dysplasia
and the other tumours that the reports do not count as new cases of cancer; and the variables whose stored values the
documentation does not give (C_SEX, C_REGION, D_STATDATO, C_UDBRED_KLASSIFIKATION, the diagnosis groups) or that cannot
be filled in without inventing medicine (C_MORFO3, C_LATERAL, C_AA).
"""
import json, os
from collections import Counter, defaultdict
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "cancer.json")))   # documentation and published counts (fetch_cancer.py)
_VAR = {v[0]: v for v in K["variables"]}


def lab(v):
    """The documentation's own description of a variable (column Indhold of the sheet Variable)."""
    return _VAR[v][3]


# ---------- what is in the file ----------
# register -> (title, what a row is, file names, [(variable, the documentation's description, in the sandbox)])
SCHEMA = {
    "T_TUMOR": ("Cancerregisteret",
                "The cancer register of the Danish Health Data Authority (not a register of Statistics Denmark; the labels are from the authority's documentation). Tumours: one row per tumour diagnosed from 2008 to 2025; a person can have more than one. One file for all years. "
                "The real table is t_tumor, with no year in its name; the sandbox's file names need a year, so the file is T_TUMOR2025, like DOD2025. "
                "Only the ICD-10 codes of the cancers that the Health Data Authority's yearly report counts as new cases; the report also uses the kind of tissue, which the sandbox does not have. The real table also holds basal cell skin cancer, "
                "carcinoma in situ of breast and cervix, cervical dysplasia and other tumours that are not cancer",
                "T_TUMOR2025", [
        ("K_CPRNR", lab("K_CPRNR"), "Person identifier: PNR in the other registers."),
        ("K_TUMORNR", lab("K_TUMORNR"), "Number of the tumour. Made up: a running number over the whole table, in order of the date of diagnosis. The documentation does not say whether the real number starts again for each person."),
        ("D_DIAGNOSEDATO", lab("D_DIAGNOSEDATO"), "Date of diagnosis. STYLISED: every day of the year is equally likely. The documentation gives the type as a number; here it is a date like the other dates in the sandbox."),
        ("C_ICD10", lab("C_ICD10"), "The diagnosis: ICD-10 code with a D in front, five characters (DC509 is breast cancer, not specified). Always a code the documentation lists as in use on the day of diagnosis. "
                                    "How many tumours there are in each of the yearly report's groups of cancers follows the published numbers, and so does the primary site within the group (tongue, kidney, bladder ...); STYLISED: within a site every code is equally likely."),
        ("C_TNM_T", lab("C_TNM_T"), "Size or extent of the tumour, for the diagnoses the documentation says are staged with TNM; empty for the others (most brain tumours, lymphoma, leukaemia and more). "
                                    "AZCD13 to AZCD16 are T1 to T4 and AZCD19 is not known (Tx). AZCD10 (T0, no primary tumour found) is used for DC77 to DC80, AZCD11 (Ta) and AZCD12 (Tis) for the tumours that have not grown into the tissue, as the code list says. "
                                    "The texts of the codes changed on 1 July 2018 (T1 became cT1); the codes did not. The finer codes (T1a ...) and the codes for the stage found by the pathologist (AZCE.., from 1 July 2018) are not used. STYLISED shares."),
        ("C_TNM_N", lab("C_TNM_N"), "Regional lymph nodes: AZCD30 none (N0), AZCD31 to AZCD33 N1 to N3, AZCD39 not known (Nx). Empty when C_TNM_T is. STYLISED shares."),
        ("C_TNM_M", lab("C_TNM_M"), "Distant metastasis: AZCD40 none (M0), AZCD41 present (M1), AZCD49 not known (Mx). Empty when C_TNM_T is. STYLISED shares; M1 is more likely for someone who dies within two years."),
        ("C_MAKROGRUNDLAG", lab("C_MAKROGRUNDLAG"), "How the tumour was found: AZCK0 operation, AZCK1 endoscopy, AZCK2 imaging, AZCK4 clinical examination, AZCKX not relevant for this report. These are the codes in use from 2004; AZCK3 (autopsy), 8 (death certificate only) and 9 (pathology only) are not used here. STYLISED shares."),
        ("C_MIKROGRUNDLAG", lab("C_MIKROGRUNDLAG"), "What was examined under the microscope: AZCL0 histology or cytology from the primary tumour, AZCL1 from a metastasis, AZCL2 not known from which, AZCL3 other clinical or microscopic examination, AZCL9 none, AZCLX not relevant for this report. The codes in use from 2004. STYLISED shares."),
        ("D_FDSDATO", lab("D_FDSDATO"), "Date of birth: FOED_DAG in BEF."),
        ("V_DIAGNOSEALDER", lab("V_DIAGNOSEALDER"), "Age in whole years on the day of diagnosis."),
        ("C_KOMMUNE", lab("C_KOMMUNE"), "Municipality, text of three digits: KOM in BEF on 31 December of the year of diagnosis, or of the year before for someone who died or moved later in that year. The documentation does not say which day the real variable refers to, nor how many digits it has."),
        ("C_STATUS", lab("C_STATUS"), "90 the person has died by the end of 2025 (and is in DOD); empty: alive. The codes 80 (emigrated) and 70 (disappeared) do not occur: nobody emigrates from the sandbox."),
        ("V_DIAGAAR", lab("V_DIAGAAR"), "Year of diagnosis, text."),
        ("V_DIAGMD", lab("V_DIAGMD"), "Month of diagnosis, text of two digits (01 to 12). The documentation says text, and not whether January is 1 or 01."),
    ]),
}
TEXT = {"K_CPRNR", "C_ICD10", "C_TNM_T", "C_TNM_N", "C_TNM_M", "C_MAKROGRUNDLAG", "C_MIKROGRUNDLAG", "C_KOMMUNE", "C_STATUS", "V_DIAGAAR", "V_DIAGMD"}
DATES = {"D_DIAGNOSEDATO", "D_FDSDATO"}
COLS = [v[0] for v in SCHEMA["T_TUMOR"][3]]
FILE = "T_TUMOR2025"
for _v in COLS:   # every variable exists in the years the sandbox covers, by the documentation's column 'årsinterval'
    _a, _, _b = _VAR[_v][1].partition("-")
    assert int(_a) <= 2008 and (not _b or int(_b) >= 2025) and not _VAR[_v][5], f"{_v} is not in the real table for 2008-2025"

# ---------- the reports' groups of cancers and their ICD-10 codes ----------
BANDS = [(0, 14), (15, 29), (30, 44), (45, 59), (60, 74), (75, 125)]            # the age bands of the 2024 report
assert K["bands"] == [f"{lo}-{hi}" if hi < 125 else f"{lo}+" for lo, hi in BANDS]
SEX = {1: "M", 2: "K"}
ICD = {c: (a, b) for c, _, a, b in K["icd10"]}                                 # five-character code -> first and last day in use


def within(code, spans):
    """Is the code inside one of the ranges? Ranges are written as in the report, without the D in front: C50, C00-C14, C570-C574."""
    for s in spans:
        lo, _, hi = s.partition("-")
        if lo <= code[1:1 + len(lo)] <= (hi or lo):
            return True
    return False


# The reports' primary sites (K["sites"], in the order of their table): each ICD-10 code belongs to one site, and a site
# to one group. The sites carry the published new cases by sex and year.
SITE_OF = {}                                      # five-character code -> the number of its site
for _c in sorted(ICD):
    _k = [k for k, site in enumerate(K["sites"]) if within(_c, site["icd10"])]
    assert len(_k) <= 1, (_c, _k)
    if _k:
        SITE_OF[_c] = _k[0]


def group_of(code, sex):
    """The report's group for a diagnosis. Each sex has its own table: breast cancer is a group for women only (the
    report's own heading says so), so a man's breast cancer is counted under 'other', as in the report's totals.
    'other' is every site the reports count that is in no group, for the sexes the site is counted for."""
    for g in K["new_cases"][SEX[sex]]:
        if g != "other" and within(code, K["groups"][g]):
            return g
    return "other" if code in SITE_OF and SEX[sex] in K["sites"][SITE_OF[code]] else None


# A site's table says which sex it is counted for. One code lies in a site of both sexes and is a woman's by its own text.
ONE_SEX = {"DC796": 2}
assert all("æggestok" in t for c, t, _, _ in K["icd10"] if c in ONE_SEX)
CODES = {s: defaultdict(list) for s in (1, 2)}    # sex -> group -> its five-character codes
SITES = {s: defaultdict(dict) for s in (1, 2)}    # sex -> group -> site -> its codes
for _c in sorted(ICD):
    for _s in (1, 2):
        _g = group_of(_c, _s)
        if _g and ONE_SEX.get(_c, _s) == _s:
            CODES[_s][_g].append(_c)
            SITES[_s][_g].setdefault(SITE_OF[_c], []).append(_c)
assert all(set(CODES[s]) == set(K["new_cases"][SEX[s]]) for s in (1, 2))
assert all(len({g for g in SITES[s] if k in SITES[s][g]}) == 1 for s in (1, 2) for k in set(SITE_OF.values()) if SEX[s] in K["sites"][k]), "a site in two groups, or in none"
LAST = max(int(t) for t in K["new_cases_total"]["M"])


def site_shares(s, g, y, d):
    """The sites of a group that have a code in use on day d, with the published new cases of that sex and year as
    weights (the last year with a report for later years). (site, codes in use, weight)."""
    out = []
    for k, codes in SITES[s][g].items():
        now = [c for c in codes if ICD[c][0] <= d <= ICD[c][1]]
        if now:
            out.append((k, now, K["sites"][k][SEX[s]][str(min(y, LAST))]))
    return out

# ---------- stage and basis of diagnosis: the codes ----------
def span(p):
    """A range as the documentation writes it (DC00*-39*, DC77*-DC80*, DD301-309, DD05*) -> its first and last prefix."""
    lo, _, hi = p.replace("*", "").partition("-")
    hi = hi or lo
    return lo, hi if hi.startswith("D") else lo[:len(lo) - len(hi)] + hi


def covers(p, code):
    lo, hi = span(p)
    return lo <= code[:len(lo)] <= hi


def staged(code, d):
    """Does the documentation say this diagnosis is staged with TNM on day d ('Diagnosekoder, der skal stadium-specificeres med TNM')?"""
    return any(covers(p, code) and a <= d <= b for p, _, a, b in K["codes"]["TNM_DIAGNOSES"])


def in_use(var, code, d):
    """Is the code in the variable's code list on day d? The last day of a line counts; 2500-01-01 means no end."""
    return any(c == code and a <= d <= b for c, _, a, b in K["codes"][var])


# The T codes that the code list ties to certain diagnoses ('Anvendes ved diagnoserne ...'): T0, Ta and Tis.
T_FOR = {}
for _c, _t, _a, _b in K["codes"]["C_TNM_T"]:
    if "Anvendes ved diagnoserne" in _t:
        T_FOR[_c] = [w.strip(" ,") for w in _t.split("Anvendes ved diagnoserne")[1].replace(" og ", ", ").split(",")]
assert sorted(T_FOR) == ["AZCD10", "AZCD11", "AZCD12"] and T_FOR["AZCD10"] == ["DC77*-DC80*"], T_FOR
T, N, M = ["AZCD13", "AZCD14", "AZCD15", "AZCD16", "AZCD19"], ["AZCD30", "AZCD31", "AZCD32", "AZCD33", "AZCD39"], ["AZCD40", "AZCD41", "AZCD49"]
MAKRO, MIKRO = ["AZCK0", "AZCK1", "AZCK2", "AZCK4", "AZCKX"], ["AZCL0", "AZCL1", "AZCL2", "AZCL3", "AZCL9", "AZCLX"]
_text = lambda var, code: next(t for c, t, a, b in K["codes"][var] if c == code and b == "2500-01-01")
assert [_text("C_TNM_T", c)[:4] for c in T] == ["cT1:", "cT2:", "cT3:", "cT4:", "cTx:"] and [_text("C_TNM_N", c)[:4] for c in N] == ["cN0:", "cN1:", "cN2:", "cN3:", "cNx:"]
assert [_text("C_TNM_M", c)[:4] for c in M] == ["cM0:", "cM1:", "cMx:"]
# STYLISED shares, in the order of the lists above. No published table is used.
T_SHARE = {False: [40, 30, 17, 5, 8], True: [5, 20, 35, 30, 10]}          # without and with distant metastasis
N_SHARE = {False: [65, 17, 8, 2, 8], True: [20, 35, 25, 10, 10]}
M_SHARE = {False: [80, 8, 12], True: [25, 60, 15]}                         # the person lives two years or more; dies within two years
MAKRO_SHARE = [40, 25, 25, 7, 3]
MIKRO_SHARE = {False: [82, 3, 2, 5, 6, 2], True: [55, 28, 4, 5, 6, 2]}    # without and with distant metastasis
SOON, SICK = 5, 6    # STYLISED: someone who dies within SOON years of the diagnosis is SICK times as likely to be the one diagnosed


# ---------- how many ----------
def expected(G, files):
    """Expected tumours in the sandbox: (year, sex, group, age band) -> number.

    Follows published numbers: Denmark's new cases by sex, group and year (2008 to 2014 from the 2016 report, 2015 to
    2024 from the 2024 report) and by age band for 2024. A cell is Denmark's cases per person of that sex and band in
    2024, times the sandbox's people of that sex and band in the year (the mean of 31 December before and of the year,
    as G.pop is for Denmark), times a factor for the group, sex and year that makes the same rates give the published
    number of cases when they are applied to Denmark's population of that year.
    STYLISED: the age pattern of 2024 is used for every year; a group that struck younger people in 2008 than in 2024
    does not do so here. 2025 has the rates of 2024: no report covers it. The reports print '1-4' for small counts;
    2.5 stands in for it. Two breaks in the published numbers are left as they are: the 2016 report counts fewer cases
    than the 2024 report does for the two years they share (2.2 per cent fewer for 2015, 4.4 for 2016; cases are added
    to a year afterwards), so 2008 to 2014 lie a little low; and from 2020 'other skin cancer' includes keratoacanthoma,
    about 800 cases a year, as the 2024 report notes."""
    dk = {(y, s, b): sum(G.pop(y, s, a) for a in range(lo, hi + 1)) for y in range(G.Y0, G.Y1 + 1) for s in (1, 2) for b, (lo, hi) in enumerate(BANDS)}
    here = Counter()
    for y in range(G.Y0 - 1, G.Y1 + 1):
        for r in files[f"BEF{y}12"]:
            b = next(k for k, (lo, hi) in enumerate(BANDS) if lo <= r[2] <= hi)
            for yy in (y, y + 1):
                here[(yy, r[3], b)] += 0.5
    last = max(int(t) for t in K["new_cases_total"]["M"])
    out = {}
    for s in (1, 2):
        for g in sorted(K["new_cases"][SEX[s]]):
            rate = [K["new_cases_by_age_2024"][SEX[s]][g][b] / dk[(last, s, b)] for b in range(len(BANDS))]
            for y in range(G.Y0, G.Y1 + 1):
                t = min(y, last)
                factor = K["new_cases"][SEX[s]][g][str(t)] / sum(rate[b] * dk[(t, s, b)] for b in range(len(BANDS)))
                for b in range(len(BANDS)):
                    out[(y, s, g, b)] = rate[b] * factor * here[(y, s, b)]
    return out


# ---------- the register ----------
TRIES = 300    # trials before one_of() goes through everyone; changes the time it takes, not the chances


def one_of(pool, weight, rnd):
    """Someone from the pool, with a chance in proportion to weight(person), a number from 0 (cannot be drawn) to SICK;
    None if nobody can be drawn. Anyone is proposed with the same chance and accepted with the chance weight / SICK, so
    who is accepted follows the weights. After TRIES refusals (a pool where few or none can be drawn) the weights of the
    whole pool are worked out and one draw is made from them."""
    for _ in range(TRIES if pool else 0):
        p = pool[rnd.randrange(len(pool))]
        w = weight(p)
        if w and rnd.random() * SICK < w:
            return p
    wts = [weight(p) for p in pool]
    return rnd.choices(pool, weights=wts)[0] if any(wts) else None


def tumours(G, files, rnd):
    """One row per tumour diagnosed from G.Y0 to G.Y1, made after all lives are simulated.

    How many tumours of each of the report's groups there are, by year, sex and age band, follows the published numbers
    (see expected()); each expectation becomes a whole number by chance (2.3 is 2, and 3 with a chance of 0.3).
    STYLISED: who they are. The day of diagnosis is any day of the year; the person is drawn among the people of that
    sex who are in that age band and alive on that day (in BEF at the end of the year, or dead later in the year), and
    someone who dies within five years of that day is six times as likely to be drawn as someone who does not. That
    makes the cancer register and the death register hang together without changing who dies. Deaths after 2025 are not
    known, so the pull weakens for diagnoses from 2021 on. The person is found by trial (see one_of()), which draws with
    the same chances as a walk through everyone would, at a cost that does not grow with the number of people. A person can have a second tumour, but not two in the same
    group. The primary site within the group (kidney or bladder among the urinary cancers) follows the published new cases
    by site, sex and year; the reports count a secondary cancer (C77 to C79) only when no primary tumour is reported,
    which is not looked at here, so a person can have a primary tumour and a secondary one. STYLISED as well: the code within the site (every code in use on the day is equally likely), the stage
    (worse for those who die within two years) and the basis of the diagnosis."""
    Y0, Y1 = G.Y0, G.Y1
    born, sex, death = {}, {}, {r[0]: r[1] for r in files["DOD2025"]}
    there = {y: {r[0]: r[4] for r in files[f"BEF{y}12"]} for y in range(Y0 - 1, Y1 + 1)}   # person -> municipality on 31 December
    moved = {y: {r[0]: r[6] for r in files[f"BEF{y}12"]} for y in range(Y0 - 1, Y1 + 1)}   # person -> the day they moved to that home
    for y in range(Y0 - 1, Y1 + 1):
        for r in files[f"BEF{y}12"]:
            born[r[0]], sex[r[0]] = r[1], r[3]
    everyone = sorted(born)
    birth = {p: int(b[:4]) for p, b in born.items()}
    later = lambda d, n: f"{int(d[:4]) + n}{d[4:]}"   # the same day n years on, as text that sorts like a date
    want = expected(G, files)
    had = set()                                       # (person, group)
    found = []
    for y in range(Y0, Y1 + 1):
        days = (date(y + 1, 1, 1) - date(y, 1, 1)).days
        by_year = defaultdict(list)                   # (sex, year of birth) -> people alive on some day of the year, in order
        for p in everyone:
            if p in there[y] or (p in there[y - 1] and death.get(p, "")[:4] == str(y)):
                by_year[(sex[p], birth[p])].append(p)
        pools = {(s, b): [p for by in range(y - hi - 1, y - lo + 1) for p in by_year.get((s, by), ())] for s in (1, 2) for b, (lo, hi) in enumerate(BANDS)}
        for s in (1, 2):
            for g in sorted(CODES[s]):
                for b, (lo, hi) in enumerate(BANDS):
                    m = want[(y, s, g, b)]
                    for _ in range(int(m) + (rnd.random() < m - int(m))):
                        d = (date(y, 1, 1) + timedelta(days=rnd.randrange(days))).isoformat()
                        soon_dead = later(d, SOON)

                        def weight(p):                # 0 for someone who is not in the age band and alive on the day, or has a tumour of the group
                            dead = death.get(p)
                            if born[p] > d or not lo <= y - birth[p] - (d[5:] < born[p][5:]) <= hi or (p, g) in had or (dead is not None and dead < d):
                                return 0
                            return SICK if dead is not None and dead < soon_dead else 1

                        p = one_of(pools[(s, b)], weight, rnd)
                        if p is None:
                            continue
                        had.add((p, g))
                        dead = death.get(p)
                        shares = site_shares(s, g, y, d)
                        if not any(w for _, _, w in shares):                     # no case of the group published for the year: any site
                            shares = [(k, now, 1) for k, now, _ in shares]
                        code = rnd.choice(rnd.choices(shares, weights=[w for _, _, w in shares])[0][1])
                        tnm = ["", "", ""]
                        spread = False
                        if staged(code, d):
                            fixed = next((t for t in sorted(T_FOR) if any(covers(q, code) for q in T_FOR[t])), None)
                            if fixed in ("AZCD11", "AZCD12"):        # not invasive: STYLISED, no spread
                                tnm = [fixed, N[0], M[0]]
                            else:
                                soon = dead is not None and dead < later(d, 2)
                                mm = rnd.choices(M, weights=[0, 80, 20] if fixed else M_SHARE[soon])[0]   # no primary tumour found: STYLISED, mostly spread
                                spread = mm == M[1]
                                tnm = [fixed or rnd.choices(T, weights=T_SHARE[spread])[0], rnd.choices(N, weights=N_SHARE[spread])[0], mm]
                        makro = rnd.choices(MAKRO, weights=MAKRO_SHARE)[0]
                        wm = list(MIKRO_SHARE[spread])
                        if tnm[0] == "AZCD10":
                            wm[0] = 0                        # no sample from a primary tumour that was not found
                        if not spread and tnm[1] in ("", N[0]):
                            wm[1] = 0                        # no sample from a metastasis when the tumour has not spread
                        mikro = rnd.choices(MIKRO, weights=wm)[0]
                        kom = there[y][p] if p in there[y] else there[y - 1][p]
                        if p in there[y] and p in there[y - 1] and moved[y][p] > d:
                            kom = there[y - 1][p]            # the person moved later in the year: the home on the day of diagnosis
                        found.append([p, 0, d, code] + tnm + [makro, mikro, born[p], y - int(born[p][:4]) - (d[5:] < born[p][5:]), f"{int(kom):03d}",
                                                              "90" if dead is not None else "", str(y), d[5:7]])
    for k, r in enumerate(sorted(found, key=lambda r: (r[2], r[0], r[3]))):
        r[1] = k + 1
    return sorted(found, key=lambda r: (r[0], r[2], r[1]))


def after(G, files, rnd):
    """Called once all years are simulated, like more_registers.after()."""
    files[FILE] = tumours(G, files, rnd)


def checks(G, files, rows):
    """What must hold inside the file and between it and BEF and DOD; the run stops if one fails."""
    c = {v: k for k, v in enumerate(COLS)}
    death = {r[0]: r[1] for r in files["DOD2025"]}
    person, there = {}, {}
    for y in range(G.Y0 - 1, G.Y1 + 1):
        there[y] = {r[0]: r[4] for r in files[f"BEF{y}12"]}
        for r in files[f"BEF{y}12"]:
            person[r[0]] = (r[1], r[3])
    assert all(len(r) == len(COLS) for r in rows), f"{FILE}: a row with the wrong number of columns"
    assert rows == sorted(rows, key=lambda r: (r[0], r[2], r[1])), f"{FILE}: not sorted"
    assert sorted(r[c["K_TUMORNR"]] for r in rows) == list(range(1, len(rows) + 1)), f"{FILE}: tumour numbers are not 1 to the number of rows"
    groups = Counter()
    for r in rows:
        p, d, code = r[c["K_CPRNR"]], r[c["D_DIAGNOSEDATO"]], r[c["C_ICD10"]]
        y = int(d[:4])
        assert p.startswith("99") and p in person, f"{FILE}: {p} is not a person in BEF"
        b, s = person[p]
        assert G.Y0 <= y <= G.Y1 and date.fromisoformat(d) and r[c["V_DIAGAAR"]] == d[:4] and r[c["V_DIAGMD"]] == d[5:7], f"{FILE}: date, year and month of diagnosis disagree"
        assert r[c["D_FDSDATO"]] == b <= d, f"{FILE}: date of birth is not the one in BEF, or after the diagnosis"
        assert r[c["V_DIAGNOSEALDER"]] == y - int(b[:4]) - (d[5:] < b[5:]) >= 0, f"{FILE}: age at diagnosis is wrong"
        dead = death.get(p)
        assert p in there[y] or (dead is not None and dead[:4] == d[:4] and dead >= d and p in there[y - 1]), f"{FILE}: {p} was not alive in the sandbox on the day of diagnosis"
        assert r[c["C_STATUS"]] == ("90" if dead is not None else ""), f"{FILE}: C_STATUS disagrees with DOD"
        assert r[c["C_KOMMUNE"]] in {f"{int(t[p]):03d}" for t in (there[y], there[y - 1]) if p in t}, f"{FILE}: municipality is not one the person lived in that year"
        assert not (r[c["C_TNM_T"]] == "AZCD10" and r[c["C_MIKROGRUNDLAG"]] == MIKRO[0]), f"{FILE}: a sample from a primary tumour that was not found"
        if r[c["C_MIKROGRUNDLAG"]] == MIKRO[1]:
            assert r[c["C_TNM_M"]] == M[1] or r[c["C_TNM_N"]] not in ("", N[0]), f"{FILE}: a sample from a metastasis of a tumour that has not spread"
        assert code in ICD and ICD[code][0] <= d <= ICD[code][1], f"{FILE}: {code} is not a code in use on {d}"
        g = group_of(code, s)
        assert g in CODES[s] and code in CODES[s][g], f"{FILE}: {code} for a person of sex {s}"
        groups[(p, g)] += 1
        t, n, m = r[c["C_TNM_T"]], r[c["C_TNM_N"]], r[c["C_TNM_M"]]
        if staged(code, d):
            assert in_use("C_TNM_T", t, d) and in_use("C_TNM_N", n, d) and in_use("C_TNM_M", m, d), f"{FILE}: a TNM code that is not in use on {d}"
            fixed = [k for k in T_FOR if any(covers(q, code) for q in T_FOR[k])]
            assert [t] == fixed if fixed else t in T, f"{FILE}: {t} does not go with {code}"
        else:
            assert t == n == m == "", f"{FILE}: TNM for {code}, which is not staged with TNM"
        assert r[c["C_MAKROGRUNDLAG"]] in MAKRO and in_use("C_MAKROGRUNDLAG", r[c["C_MAKROGRUNDLAG"]], d), f"{FILE}: C_MAKROGRUNDLAG is not a code in use"
        assert r[c["C_MIKROGRUNDLAG"]] in MIKRO and in_use("C_MIKROGRUNDLAG", r[c["C_MIKROGRUNDLAG"]], d), f"{FILE}: C_MIKROGRUNDLAG is not a code in use"
    assert all(n == 1 for n in groups.values()), f"{FILE}: a person with two tumours in the same group"
    # the sites inside a group: in three groups with several sites the shares lie near the published ones (all years together)
    got = Counter()
    for r in rows:
        s = person[r[c["K_CPRNR"]]][1]
        got[(s, group_of(r[c["C_ICD10"]], s), SITE_OF[r[c["C_ICD10"]]])] += 1
    for s in (1, 2):
        for g in ("urinary", "head_neck", "other"):
            n = sum(v for (ss, gg, _), v in got.items() if (ss, gg) == (s, g))
            tot = sum(sum(K["sites"][k][SEX[s]][str(min(y, LAST))] for y in range(G.Y0, G.Y1 + 1)) for k in SITES[s][g])
            for k in SITES[s][g]:
                share = sum(K["sites"][k][SEX[s]][str(min(y, LAST))] for y in range(G.Y0, G.Y1 + 1)) / tot
                assert abs(got[(s, g, k)] - n * share) <= 5 * (n * share * (1 - share)) ** 0.5 + 3, f"{FILE}: {K['sites'][k]['name']} has {got[(s, g, k)]} tumours of {n} in its group where about {n * share:.0f} are expected"
    want = sum(expected(G, files).values())
    assert abs(len(rows) - want) <= 5 * want ** 0.5, f"{FILE}: {len(rows)} tumours where about {want:.0f} are expected"
