"""The register of pension wealth (PENSFORM, Pensionsformuer) for the population that generate.py simulates.

One file per year, PENSFORM2014 to PENSFORM2025: the real register starts in 2014 and has no forerunner, so there is no
file for 2008 to 2013. A row is one pension scheme of one person at one provider at the end of the year. The register is
read off lives that are already simulated (the wages and private pension income in IND, the age and the residence in BEF),
with random draws of its own, so the files of the other registers stay exactly as they were.

Names and labels come from Statistics Denmark's variable list, and checks() stops the run if a variable written here is
not in that list for every year from 2014 to the last; the two code lists and the rules for the amounts
(PENSDEPOTBLB is 0 for ATP; the three bonus amounts are given per contract and repeated on each of its records;
PF_BONUS_DST shares them out in proportion to PENSDEPOTBLB; PF_FORMUE = PENSDEPOTBLB + PF_BONUS_DST; PF_FORMUEX takes 40 per
cent off unless the tax code is 33, 44, 45, 81 or 82) from its documentation pages, as does the share of contract numbers
that are new each year; the number of people with each kind of pension at each type of company and its average value, by
age and year, from StatBank table PENFOR20. fetch_pensions.py reads all of it into pensions.json. Everything else is
marked STYLISED, as in generate.py.

Not here, although in the real register:
- GARANYDELSBLB (the yearly guaranteed benefit): no published figure says who has one or how large it is.
- PENSTYPKOD, PRAEMFRITAKOD, RETTEKOD, CPRTYPE, CPRTJEK, VERSION: no published distribution, or no documented values.
- PENSIONSALDER, MINPENSALDERANT, GENKOEBKOD: documented as poor, empty for years or set to missing in the real data.
- Names that are no longer in Statistics Denmark's list for this register: FAMILIE_ID and FAM_IMP (left in 2016), the
  contract number under its older names (KONTRAKTNR in the register's history, KTRAKNR on the documentation page, which
  says PF_KTRAKNR_DST replaced it in August 2022), SENR (added in January 2022, removed in September 2022) and FREKVENS
  (removed in 2024; the history says it was used only inside Statistics Denmark). Four papers' code names kontraktnr.
- People under 18, people who do not live in Denmark, civil servants' pensions (company type T, tax code 99), company
  type F, more than one contract at one type of company, and every tax code other than the eight used here.
- The saw-tooth is not gone above 60: there a scheme ends when the published table has fewer people in the age group,
  which happens most in the year a person enters a new five-year group. And the published numbers of people with a
  scheme that pays out are too small for everybody whom IND pays a private pension: about a quarter of them have no
  scheme at a pension fund, insurance company or bank (checks() allows up to 35 per cent in a year)."""
import json, math, os, random
from collections import Counter, defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "pensions.json")))
_LIST = {v[0]: v for v in json.load(open(os.path.join(HERE, "dst_variables.json")))["registers"]["PENSFORM"]["variables"][1:]}
lab = lambda v: _LIST[v][1]
ND = NormalDist()
FIRST = 2014                 # the first year of the real register
TAXED = ("33", "44", "45", "81", "82")   # tax codes of schemes that are taxed already (documentation page of PF_FORMUEX)

SCHEMA = {
    "PENSFORM": ("Pensionsformuer",
                 "Pension wealth: one row per pension scheme of a person at a provider on 31 December; a person may have several rows. One file per year from 2014, the first year of the real register. "
                 "Rows that share PF_KTRAKNR_DST are one contract; within a year's file PNR, PF_KTRAKNR_DST and CPSSKATKOD together identify a row here, and across files the year is needed too. "
                 "The order of the columns is the sandbox's own, not Statistics Denmark's: refer to variables by name",
                 "PENSFORM2014 ... PENSFORM2025", [
        ("PNR", lab("PNR"), "Person identifier. Everybody here is in BEF of the same year; of the real register's people one in eight (2014) to one in six (2025) is not in the population, so do not expect a full match there."),
        ("INDKAAR", lab("INDKAAR"), "The year the report is for, meaning the end of that year. Here the same in every row of a file (not verified for the real files)."),
        ("PF_KTRAKNR_DST", lab("PF_KTRAKNR_DST"), "Contract number, unique across providers, as text. It replaced the older contract number in 2022 (KTRAKNR on the documentation page; the register's history and four papers' code say KONTRAKTNR); the old names are not in the file. "
                           "Not verified: that KTRAKNR and KONTRAKTNR are the same variable. Made up: 99 and ten digits. STYLISED: a person has one contract at each type of company, and its number stays the same from year to year, "
                           "except that every year so many contracts at pension funds, insurance companies and banks get a new number that 6 per cent of all numbers are new against the year before (9 per cent in 2025), which are the documented shares; "
                           "which contracts those are is drawn at random, and their rows and amounts carry on. Not verified: the type and the form of the real numbers."),
        ("SSKTYPKOD", lab("SSKTYPKOD"), "Type of company, one letter. The value set: A ATP; D Lønmodtagernes Dyrtidsfond; F Firmapensionskasse; K Pensions- og firmapensionskasser inkl. tværgående; L Livsforsikringsselskab; P Pengeinstitut/Dyrtidsfond; "
                      "T Kunstig kode for tjenestemandspensioner (2014 only). Here only A, D, K, L and P, for the published table's ATP, LD, pension funds, insurance companies and banks, matched by name. "
                      "Not verified: whether LD's rows are D or P in the real files, and whether the published pension funds are K, F or both. The three papers whose code tests this variable, written for older data, test A, F, L, P and T and never K or D: "
                      "run here, such code leaves out K and D (about 18 per cent of the wealth after tax) and finds no F or T."),
        ("CPSSKATKOD", lab("CPSSKATKOD"), "Tax code of the scheme, two characters as text. 33, 44, 45, 81 and 82 are taxed already. Here 01 (pension paid for life), 02 and 07 (paid in instalments: insurance, bank), 03 and 08 (lump sum, not yet taxed: insurance, bank), "
                       "44 and 33 (lump sum, taxed: pension fund or insurance company, bank) and 82 (LD, taxed). 45 and 81 never occur here, so a test for them selects nothing. STYLISED: which code a kind of pension has; the published table has four kinds, the value set 26 codes, and no page links them. "
                       "Not verified: 01 for ATP and 08 for money in LD that is not yet taxed."),
        ("PENSDEPOTBLB", lab("PENSDEPOTBLB"), "The amount saved in the scheme in whole kroner, without bonuses and provisions. 0 for ATP, as documented."),
        ("ANDAKKRGUBLB", lab("ANDAKKRGUBLB"), "Share of accumulated value adjustment, whole kroner. Given per contract and repeated on every row of the contract: count it once per PF_KTRAKNR_DST and year, not once per row. "
                         "STYLISED: half of the contracts at pension funds and insurance companies have bonuses, none at banks or LD; a contract's bonuses are a fixed share of its value, worked out from the published 29.3 per cent of all pension wealth in 2020 "
                         "and used for every year (the files come out at about 29 per cent in 2020 and 22 per cent in 2025); half of a contract's bonuses are here. "
                         "Not verified: that contracts at pension funds (K) have bonus amounts; three papers' code, written for older data, has none for the types F, P and T."),
        ("ANDKOLBONUSBLB", lab("ANDKOLBONUSBLB"), "Share of collective bonus, whole kroner, per contract and repeated on every row like ANDAKKRGUBLB. STYLISED: four tenths of a contract's bonuses. Not verified: the whole value of ATP is put here, because PENSDEPOTBLB is 0 for ATP and the documentation does not say which amount holds it."),
        ("ANDSAEBONUSBLB", lab("ANDSAEBONUSBLB"), "Share of special bonus, whole kroner, per contract and repeated on every row like ANDAKKRGUBLB. STYLISED: one tenth of a contract's bonuses."),
        ("PF_BONUS_DST", lab("PF_BONUS_DST"), "The three bonus amounts of the contract shared out over its rows in proportion to PENSDEPOTBLB, as documented. Unlike the three, it can be summed over rows."),
        ("PF_FORMUE", lab("PF_FORMUE"), "Pension wealth of the scheme before tax: PENSDEPOTBLB + PF_BONUS_DST, as documented. For each kind of pension and type of company the average follows the published table for the year and the five-year age group, and so does the number of people who have it, except where keeping a scheme comes first. "
                      "STYLISED: a scheme is kept from year to year: nobody under 60 loses one, nobody loses ATP, everybody who has earned wages has ATP, and nobody enters LD after 2014; from the age of 60 a scheme ends when the table has fewer people. "
                      "Who gets a scheme and how much follow the wages the person has earned so far and their private pension income; people who are being paid a private pension come first for the schemes that pay out. No row is above ten times the average of its cell. "
                      "Not verified: whether people who never earned wages have ATP; about half of them do here."),
        ("PF_FORMUEX", lab("PF_FORMUEX"), "Pension wealth of the scheme after tax: PF_FORMUE if CPSSKATKOD is 33, 44, 45, 81 or 82, otherwise 60 per cent of it, as documented. Rounded to whole kroner here."),
    ]),
}
TEXT = {"PNR", "PF_KTRAKNR_DST", "SSKTYPKOD", "CPSSKATKOD"}
DATES = set()
COLS = [v[0] for v in SCHEMA["PENSFORM"][3]]
for _v in SCHEMA["PENSFORM"][3]:
    assert _v[0] in _LIST, f"{_v[0]} is not in Statistics Denmark's list for PENSFORM"

# type of company in PENFOR20 -> SSKTYPKOD. Matched by name; not verified: the value set also names the Dyrtidsfond under P and firm pension funds under F.
LETTER = {"16": "K", "17": "L", "10": "P", "11": "A", "14": "D"}
# kind of pension in PENFOR20 (5 for life, 6 instalments, 24 lump sum not yet taxed, 23 lump sum taxed) -> type of company -> CPSSKATKOD.
# STYLISED: read off the labels of the value set; codes 10 to 15 and 18 repeat labels of 01 to 09 and the page does not say how they differ (16 and 17 have labels of their own).
CODE = {"5": {"16": "01", "17": "01", "10": "01", "11": "01"}, "6": {"16": "02", "17": "02", "10": "07"},
        "24": {"16": "03", "17": "03", "10": "08", "14": "08"}, "23": {"16": "44", "17": "44", "10": "33", "14": "82"}}
COMBOS = [(k, c) for k in CODE for c in CODE[k]]
AGES = ["18-24"] + [f"{a}-{a + 4}" for a in range(25, 90, 5)] + ["9000"]
group = lambda a: AGES[0] if a < 25 else AGES[-1] if a >= 90 else f"{a // 5 * 5}-{a // 5 * 5 + 4}"
RATE = 0.12      # STYLISED: the part of wages that counts as paid into pensions
LIFE = 90        # STYLISED: a private pension that is being paid is taken to run to this age, and for at least five more years
ATP_OLD = 0.7    # STYLISED: share of the years from 18 to 66 before 2008 that count for ATP when the person was never seen at those ages
LINK = {"16": 0.7, "17": 0.7, "10": 0.4, "11": 0.7, "14": 0.4}     # STYLISED: how closely having a scheme at a type of company follows the person's history
SPREAD = {"16": 0.3, "17": 0.3, "10": 1.0, "11": 0.3, "14": 0.5}   # STYLISED: spread of the amount around what the history gives (standard deviation of its logarithm)
POWER = {"16": 0.7, "17": 0.7, "10": 0.5, "11": 1, "14": 0}       # STYLISED: the amount follows the history raised to this power: less than in proportion, and not at all in LD; set with SPREAD so that the median and the quartiles of a person's total come close to the published ones
FLOOR = 10_000   # STYLISED: kroner added to everybody's history before the amounts are shared out, so that nobody's scheme is next to nothing
SAME = {"16": 0.95, "17": 0.5, "10": 0.3, "11": 0.0, "14": 0.5}   # STYLISED: share of the chance of having a scheme that a person's schemes at one type of company have in common; set so that the number of people with any scheme there comes close to the published one
BONUS = 0.5      # STYLISED: share of the contracts at pension funds and insurance companies that have bonuses
PAYS = [("5", "17"), ("5", "16"), ("6", "17"), ("6", "10"), ("6", "16"), ("5", "10")]   # the schemes that pay out a pension (for life or in instalments, not ATP), in the order in which people being paid a private pension are placed
MOVES = ("16", "17", "10")   # STYLISED: the types of company at which a contract can get a new number and a new scheme starts small
OLD = AGES.index("60-64")    # STYLISED: from this age group on, somebody who is being paid a private pension and has no scheme that pays out takes the place of somebody who is not being paid
MIDDLE = [21] + [a + 2 for a in range(25, 90, 5)] + [92]   # the middle of each age group; STYLISED for 90 and over
RAMP = 5         # STYLISED: a scheme taken up after the first file by somebody who is not being paid a pension counts a fifth in its first year and in full from its fifth
CLIP = 2         # STYLISED: the draw for the size of a scheme is cut off at this many standard deviations
HIGH, LOW, SMALL = 10, 0.05, 1000   # STYLISED: no row is above HIGH times or below LOW times the published average of its cell, and none below SMALL kroner unless that average is
PARTS = (0.5, 0.4)   # STYLISED: the part of a contract's bonuses in ANDAKKRGUBLB and in ANDKOLBONUSBLB; the rest is ANDSAEBONUSBLB


def bonus_share():
    """Bonuses as a share of the value of a contract that has them, at pension funds and insurance companies.
    Published: bonuses were 29.3 per cent of all pension wealth in 2020. ATP's value is all bonus (its PENSDEPOTBLB is 0);
    the rest is spread over the contracts with bonuses. STYLISED: the share of 2020 holds for every year."""
    t = K["penfor20"][str(K["bonus"]["year"])]["TOT18"]["31"]
    rest = K["bonus"]["per_cent_of_all"] / 100 * t["8"]["SUMOPS"] - t["11"]["SUMOPS"]
    return rest / (t["16"]["SUMOPS"] + t["17"]["SUMOPS"]) / BONUS


def cell(y, g, k, c):
    """People with this kind of pension at this type of company as a share of all residents of the age group, and its average in kroner."""
    x = K["penfor20"][str(y)][g].get(k, {}).get(c, {})
    n, s = x.get("ANTOPS") or 0, x.get("SUMOPS") or 0
    return (n / K["penfor11"][str(y)][g]["MOK"]["31"]["30"]["ANT"], 1000 * s / n) if n and s else (0, 0)


def history(G, files):
    """Each person's wages and private pension income by year, from IND, and the year of birth."""
    wage, priv = defaultdict(dict), defaultdict(dict)
    for y in range(G.Y0, G.Y1 + 1):
        cols = [v[0] for v in G.SCHEMA["IND"][3] if G.in_file(v, y)]
        i, j = cols.index("LOENMV_13"), cols.index("PRIVAT_PENSION_13")
        for r in files[f"IND{y}12"]:
            wage[r[0]][y], priv[r[0]][y] = r[i], r[j]
    return wage, priv, {p.pnr: p.born.year for p in G.ALL}


def saved(G, wage, priv, born, pnr, y):
    """What a person's life up to the end of year y says about their pension wealth, in three values; nothing later counts.
    The first is for schemes with money in them: RATE times all wages earned so far, plus, once a private pension is paid,
    its yearly average so far times the years to LIFE. The second is for ATP: the years with wages. The third says whether
    a private pension has been paid.
    STYLISED: before 2008 a person is taken to have earned, in each year from the age of 25, the average of the wages the
    sandbox has given them so far at ages 25 to 59, and to have worked the same share of the years from 18 as they have so far at ages 18 to 64."""
    b, w = born[pnr], {t: v for t, v in wage.get(pnr, {}).items() if t <= y}
    age0 = G.Y0 - 1 - b
    seen = [v for t, v in w.items() if 25 <= t - b <= 59]
    earned = (sum(seen) / len(seen) if seen else 0) * max(0, min(age0, 59) - 24) + sum(w.values())
    paid = [v for t, v in priv.get(pnr, {}).items() if v > 0 and t <= y]
    work = [v > 0 for t, v in w.items() if 18 <= t - b <= 64]
    years = (sum(work) / len(work) if work else ATP_OLD) * max(0, min(age0, 66) - 17) + sum(v > 0 for v in w.values())
    return RATE * earned + (sum(paid) / len(paid) * max(5, LIFE - (y - b)) if paid else 0), years, bool(paid)


def level(y, k, c, a):
    """The published average of a scheme for a person aged a: that of the age group at the middle of the group, and in
    between on the straight line to the neighbouring group's. STYLISED; it only shares out the group's total, which stays as published."""
    i = AGES.index(group(a))
    m = cell(y, AGES[i], k, c)[1]
    j = i - 1 if a < MIDDLE[i] else i + 1 if a > MIDDLE[i] else i
    o = cell(y, AGES[j], k, c)[1] if 0 <= j < len(AGES) else 0
    return m + (o - m) * (a - MIDDLE[i]) / (MIDDLE[j] - MIDDLE[i]) if o and m and j != i else m


def shares(total, w, low, high):
    """Share total out in proportion to w, with nobody above high or below low; what that frees or costs is shared by the others."""
    fixed = {}
    while True:
        rest, tot = total - sum(fixed.values()), sum(v for q, v in w.items() if q not in fixed)
        if tot <= 0 and len(fixed) < len(w):   # every weight left is zero: a scheme kept into an age group whose published average is zero, so there is nothing to share and each gets the same nothing
            assert rest == 0 and not fixed, f"pension shares: the weights are all zero with {rest} kroner to share"
            return {q: 0 for q in w}
        out = {q: rest * v / tot for q, v in w.items() if q not in fixed}
        over = [q for q, a in out.items() if a > high]
        under = [q for q, a in out.items() if a < low]
        if not over and not under or len(fixed) + len(over or under) >= len(w):
            return {**fixed, **out}
        fixed.update({q: high for q in over} if over else {q: low for q in under})


def after(G, files, rnd):
    """Make the files. Having a scheme is a state of the person: whoever had it last year keeps it, and the number of
    people the published table gives for the kind, company type, five-year age group and year is met by adding people,
    or, when the table has fewer, by ending the schemes with the lowest score. STYLISED: who is added (the highest
    score, which is partly the rank of the history so far (LINK) and partly a draw the person keeps for life; first of
    all people who are being paid a private pension that year and have no scheme that pays out); the amount is the
    published average of the cell, shared out by the history (POWER) times a factor the person keeps (SPREAD), the place
    of the person's age between the age groups (level) and, for a scheme taken up after the first file, the years it has
    been held (RAMP), with no row above HIGH or below LOW times the cell's average. Schemes at pension funds and
    insurance companies need wages or a private pension in the history. Nobody enters LD after the first file."""
    wage, priv, born = history(G, files)
    people = sorted(G.ALL, key=lambda q: q.pnr)
    base = rnd.getrandbits(64)   # each person's draws come from a stream of their own, so that more people or more years change nobody else
    luck = {}     # person -> the draws they keep: per type of company, per scheme (having it, its size), and whether the contract has bonuses
    for p in people:
        own = random.Random(f"{base}:{p.pnr}")
        firm = {c: own.gauss(0, 1) for c in LETTER}
        luck[p.pnr] = ({kc: math.sqrt(SAME[kc[1]]) * firm[kc[1]] + math.sqrt(1 - SAME[kc[1]]) * own.gauss(0, 1) for kc in COMBOS},
                       {kc: max(-CLIP, min(CLIP, own.gauss(0, 1))) for kc in COMBOS}, {c: own.random() < BONUS for c in ("16", "17")})
    extra = {(g, kc): rnd.random() for g in AGES for kc in COMBOS}   # rounds the number of people with a scheme in an age group, the same way every year
    share = bonus_share()
    first = max(FIRST, G.Y0)
    holds = {kc: {} for kc in COMBOS}     # scheme -> person -> the year it was taken up (None: held in the first file)
    number, used, last = {}, set(), set()
    for y in range(first, G.Y1 + 1):
        age = {r[0]: r[2] for r in files[f"BEF{y}12"] if r[2] >= 18}
        groups = defaultdict(list)
        for q in sorted(age):
            groups[group(age[q])].append(q)
        hist = {q: saved(G, wage, priv, born, q, y) for q in age}
        paying = {q for q in age if priv.get(q, {}).get(y, 0) > 0}
        for kc in COMBOS:               # a scheme ends with the person's last year in the population
            holds[kc] = {q: t for q, t in holds[kc].items() if q in age}
        ld = {q for kc in COMBOS if kc[1] == "14" for q in holds[kc]}
        covered = {q for kc in PAYS for q in holds[kc]}
        held = defaultdict(dict)    # (person, type of company) -> tax code -> PF_FORMUE
        for kc in PAYS + [x for x in COMBOS if x not in PAYS]:
            k, c = kc
            i = 1 if c == "11" else 0
            for gi, g in enumerate(AGES):
                L, mine = groups[g], holds[kc]
                part, mean = cell(y, g, k, c)
                able = sorted((q for q in L if q in mine or (hist[q][0] > 0 or c not in ("16", "17")) and (c != "14" or y == first or q in ld)), key=lambda q: (hist[q][i], q))
                n = min(len(able), int(part * len(L) + extra[(g, kc)]))
                keep = sum(q in mine or c == "11" and hist[q][1] > 0 for q in able) if c == "11" else sum(q in mine for q in able) if gi < OLD else 0
                n = max(n, keep)        # STYLISED: nobody under 60 loses a scheme, nobody loses ATP, and everybody with a year of wages has ATP, also where the table has fewer people
                score = {q: LINK[c] * ND.inv_cdf((j + 0.5) / len(able)) + math.sqrt(1 - LINK[c] ** 2) * luck[q][0][kc] for j, q in enumerate(able)}
                def tier(q):
                    if q in mine:
                        return 3 if q in paying and kc in PAYS else 1
                    if kc in PAYS and q in paying and q not in covered:
                        return 2 if gi >= OLD else 0.5
                    return 0.5 if c == "11" and hist[q][1] > 0 else 0
                chosen = sorted(able, key=lambda q: (-tier(q), -score[q], q))[:n]
                for q in set(L) & set(mine) - set(chosen):
                    del mine[q]
                    if kc in PAYS and not any(q in holds[x] for x in PAYS):
                        covered.discard(q)
                for q in chosen:
                    mine.setdefault(q, None if y == first else y)
                if kc in PAYS:
                    covered.update(chosen)
                if not chosen:
                    continue
                grown = lambda q: 1 if c not in MOVES or mine[q] is None or hist[q][2] else min(1, (y - mine[q] + 1) / RAMP)
                w = {q: (hist[q][i] + (1 if i else FLOOR)) ** POWER[c] * math.exp(SPREAD[c] * luck[q][1][kc]) * level(y, k, c, age[q]) * grown(q) for q in chosen}
                for q, v in shares(mean * n, w, max(LOW * mean, min(mean, SMALL)), HIGH * mean).items():
                    held[(q, c)][CODE[k][c]] = max(1, round(v))
        now = set(held)
        fresh = set()
        for qc in sorted(now):
            if qc not in number:            # a number is kept for life, also by a contract that is taken up again
                fresh.add(qc)
        if y > first:                       # the documented share of numbers that are new against the year before
            new = K["new_contracts"]["per_cent_that_year" if y == K["new_contracts"]["year"] else "usual_per_cent"] / 100
            stay = sorted(qc for qc in now & last if qc[1] in MOVES)
            fresh.update(rnd.sample(stay, max(0, min(len(stay), round(new * len(now)) - len(now - last)))))
        for qc in sorted(fresh):
            nr = None
            while nr is None or nr in used:
                nr = f"99{rnd.randrange(10 ** 10):010d}"
            used.add(nr)
            number[qc] = nr
        rows = []
        for (q, c), recs in sorted(held.items()):
            s = 1.0 if c == "11" else share if c in ("16", "17") and luck[q][2][c] else 0.0
            codes = sorted(recs)
            depot = [recs[t] - round(s * recs[t]) for t in codes]
            b = sum(recs.values()) - sum(depot)
            three = [0, b, 0] if c == "11" else [round(PARTS[0] * b), round(PARTS[1] * b), 0]
            three[2] = b - three[0] - three[1]
            for t, d, part in zip(codes, depot, spread(b, depot)):
                f = d + part
                rows.append([q, y, number[(q, c)], LETTER[c], t, d, three[0], three[1], three[2], part, f, f if t in TAXED else (6 * f + 5) // 10])
        last = now
        files[f"PENSFORM{y}"] = sorted(rows, key=lambda r: (r[0], r[2], r[4]))


def spread(b, depot):
    """Share b whole kroner over the records of a contract in proportion to their PENSDEPOTBLB (equally when all are 0)."""
    w = depot if sum(depot) else [1] * len(depot)
    out = [b * x // sum(w) for x in w]
    for j in sorted(range(len(w)), key=lambda j: (-(b * w[j] % sum(w)), j))[:b - sum(out)]:
        out[j] += 1
    return out


def figures(G, files, y):
    """Totals of a year's file next to the published ones (residents aged 18 and over): used by the check and for the report."""
    rows = files[f"PENSFORM{y}"]
    adults = sum(r[2] >= 18 for r in files[f"BEF{y}12"])
    per = Counter()
    for r in rows:
        per[r[0]] += r[10]
    p = K["penfor11"][str(y)]["TOT18"]["MOK"]["31"]["30"]
    t = K["penfor20"][str(y)]["TOT18"]["31"]["8"]
    v = sorted(list(per.values()) + [0] * (adults - len(per)))
    q = lambda f: v[int(f * (len(v) - 1))]
    return {"adults": adults, "rows": len(rows), "people": len(per), "share": len(per) / adults, "share_dk": t["ANTOPS"] / p["ANT"],
            "mean": sum(v) / adults, "mean_dk": p["GNS"], "q1": q(.25), "q1_dk": p["Q1"], "median": q(.5), "median_dk": p["MED"], "q3": q(.75), "q3_dk": p["Q3"]}


def checks(G, files):
    """What must hold in the files; the run stops if one fails."""
    names = sorted(n for n in files if n.startswith("PENSFORM"))
    first = max(FIRST, G.Y0)
    assert names == [f"PENSFORM{y}" for y in range(first, G.Y1 + 1)], "PENSFORM: a file before 2014, or a year without a file"
    for v in COLS:      # the years of Statistics Denmark's list: every variable written is in the first and in the last file
        assert _LIST[v][2] and int(_LIST[v][2]) <= first and int(_LIST[v][3]) >= G.Y1, f"PENSFORM: {v} is not in Statistics Denmark's list for every year from {first} to {G.Y1}"
    ok = {v: {c[0]: (int(c[2][6:]), int(c[3][6:])) for c in K["codes"][v]} for v in ("CPSSKATKOD", "SSKTYPKOD")}
    allowed = {(LETTER[c], CODE[k][c]) for k, c in COMBOS}
    wage, priv, born = history(G, files)
    owner, before, unpaid, young = {}, None, [], [0, 0]
    for name in names:
        y, rows = int(name[8:]), files[name]
        age = {r[0]: r[2] for r in files[f"BEF{y}12"]}
        assert all(len(r) == len(COLS) for r in rows), f"{name}: a row with the wrong number of columns"
        assert rows == sorted(rows, key=lambda r: (r[0], r[2], r[4])), f"{name}: not sorted"
        assert len({(r[0], r[2], r[4]) for r in rows}) == len(rows), f"{name}: a person has the same scheme twice"
        assert all(r[0] in age and age[r[0]] >= 18 for r in rows), f"{name}: a person who is not in BEF{y}12, or under 18"
        assert all(r[1] == y for r in rows), f"{name}: INDKAAR is not the year of the file"
        for v, i in (("SSKTYPKOD", 3), ("CPSSKATKOD", 4)):
            odd = {r[i] for r in rows if r[i] not in ok[v] or not ok[v][r[i]][0] <= y <= ok[v][r[i]][1]}
            assert not odd, f"{name}: {v} has values that are not in Statistics Denmark's value set for the year: {odd}"
        assert all((r[3], r[4]) in allowed for r in rows), f"{name}: a tax code that does not go with the type of company"
        contract, cells = defaultdict(list), defaultdict(list)
        for r in rows:
            assert owner.setdefault(r[2], (r[0], r[3])) == (r[0], r[3]) and len(r[2]) == 12 and r[2][:2] == "99" and r[2].isdigit(), f"{name}: a contract number with two owners or two types of company, or not 99 and ten digits"
            contract[r[2]].append(r)
            cells[(group(age[r[0]]), r[3], r[4])].append(r[10])
            assert all(isinstance(x, int) and x >= 0 for x in r[5:]) and r[10] > 0, f"{name}: an amount that is negative, zero in all or not in whole kroner"
            assert r[10] == r[5] + r[9], f"{name}: PF_FORMUE is not PENSDEPOTBLB + PF_BONUS_DST"
            assert r[11] == (r[10] if r[4] in TAXED else (6 * r[10] + 5) // 10), f"{name}: PF_FORMUEX is not PF_FORMUE less 40 per cent for the schemes not yet taxed"
            assert (r[5] == 0) == (r[3] == "A"), f"{name}: PENSDEPOTBLB must be 0 for ATP and for nothing else"
            assert r[3] in "KLA" or r[6] + r[7] + r[8] == 0, f"{name}: bonuses at a bank or in LD"
            assert r[3] not in "KL" or any(v > 0 for t, v in wage.get(r[0], {}).items() if t <= y) or any(v > 0 for t, v in priv.get(r[0], {}).items() if t <= y), f"{name}: a scheme at a pension fund or insurance company for someone without wages or a private pension up to {y}"
        assert len({(r[0], r[3]) for r in rows}) == len(contract), f"{name}: two contracts of a person at one type of company"
        for rs in contract.values():
            b, d = rs[0][6] + rs[0][7] + rs[0][8], sum(r[5] for r in rs)
            assert all(r[6:9] == rs[0][6:9] for r in rs), f"{name}: the bonus amounts differ between the rows of a contract"
            assert sum(r[9] for r in rs) == b, f"{name}: PF_BONUS_DST does not add up to the bonuses of the contract"
            assert all(abs(r[9] * d - b * r[5]) <= d for r in rs), f"{name}: PF_BONUS_DST is not in proportion to PENSDEPOTBLB"
        for (g, c, t), v in cells.items():      # no single row far above its cell
            assert max(v) <= HIGH * sum(v) / len(v) * 1.02 + 1, f"{name}: a row of {max(v):,} kroner, more than {HIGH} times the average of its cell ({g}, {c}, {t})"
        # over time: what a person holds is kept
        here = {(r[0], r[3]): r[2] for r in rows}
        if before is not None:
            gone = [k for k in before if k not in here and k[0] in age and (age[k[0]] < 60 or k[1] == "A")]
            assert not gone, f"{name}: {len(gone)} people under 60 lost a contract, or somebody lost ATP"
            assert all(here[k] == before[k] for k in here if k in before and k[1] in "AD"), f"{name}: an ATP or LD contract changed its number"
            assert all(k in before for k in here if k[1] == "D"), f"{name}: somebody entered LD after the first file"
            size = Counter()
            for r in rows:
                size[(r[0], r[3])] += r[10]
            for k in here:          # a contract taken up before 30 starts below the wages earned so far
                if k not in before and k[1] in "KLP" and age[k[0]] < 30:
                    young[0] += 1
                    young[1] += size[k] > sum(v for t, v in wage.get(k[0], {}).items() if t <= y)
            new, want = len(set(here.values()) - set(before.values())) / len(here), K["new_contracts"]["per_cent_that_year" if y == K["new_contracts"]["year"] else "usual_per_cent"] / 100
            assert abs(new - want) < 0.005, f"{name}: {new:.3f} of the contract numbers are new against the year before, documented {want:.2f}"
        before = here
        if y == K["bonus"]["year"]:
            b = sum(r[9] for r in rows) / sum(r[10] for r in rows)
            assert abs(b - K["bonus"]["per_cent_of_all"] / 100) < 0.015, f"{name}: bonuses are {b:.3f} of pension wealth, published {K['bonus']['per_cent_of_all']} per cent"
        # the life behind it: with ATP if they have earned wages; a private pension is paid from a scheme where the table has room
        atp, pays = {r[0] for r in rows if r[3] == "A"}, {r[0] for r in rows if r[3] in "KLP"}
        assert all(q in atp for q, a in age.items() if a >= 18 and any(v > 0 for t, v in wage.get(q, {}).items() if t <= y)), f"{name}: somebody who has earned wages has no ATP"
        paid = [q for q, a in age.items() if a >= 18 and priv.get(q, {}).get(y, 0) > 0]
        unpaid.append(sum(q not in pays for q in paid) / max(1, len(paid)))
        assert unpaid[-1] < 0.35, f"{name}: {unpaid[-1]:.2f} of the people who are paid a private pension have no scheme at a pension fund, insurance company or bank"
        # in mid-career, those who have earned more hold more at pension funds and insurance companies
        mine = Counter()
        for r in rows:
            if r[3] in "KL":
                mine[r[0]] += r[10]
        mid = sorted((sum(v for t, v in wage.get(q, {}).items() if t <= y), q) for q, a in age.items() if 35 <= a <= 59)
        low, high = [mine[q] for _, q in mid[:len(mid) // 2]], [mine[q] for _, q in mid[len(mid) // 2:]]
        assert sum(high) / len(high) > 1.5 * sum(low) / len(low), f"{name}: pension wealth does not follow the wages earned"
        f = figures(G, files, y)     # a wide tolerance: the cells of a small population are small
        assert 0.8 < f["mean"] / f["mean_dk"] < 1.25, f"{name}: pension wealth per adult is {f['mean']:,.0f} kroner, the published average is {f['mean_dk']:,.0f}"
        assert abs(f["share"] - f["share_dk"]) < 0.05, f"{name}: {f['share']:.3f} of adults have pension wealth, published {f['share_dk']:.3f}"
    assert young[1] <= 0.05 * young[0], f"PENSFORM: {young[1]} of {young[0]} contracts taken up before the age of 30 start above the wages earned so far"
