"""Where the people of the sandbox live: the municipality of every household, and where it goes when it moves.

generate.py simulates the lives; this module decides the municipality (BEF.KOM). It has the draws of where people live
to itself (the generator's stream RU, SEED + 5), and every number about Denmark in it is read from a published table:

    sandbox/geography.json    FOLK1A  people by municipality and five-year age band on every 1 January, 2008 to 2026
                              FLY66   moves from municipality to municipality in eight age bands, in three periods
                              FOLK1C  people of Danish origin, immigrants and descendants by municipality on 1 January
    sandbox/calibration.json  FLY (moves between municipalities by sex and single year of age: the generator's
                              move_rate), LABY19A and LABY06 (education and income by group of municipalities)

WHAT IT DOES

1. Placing by municipality and age band (98 x 19 = 1,862 cells). need_table() counts, for the people alive in a year,
   how many of each five-year band each municipality has, and takes its published share of the band on the next
   1 January. settle() gives a household a municipality. Every municipality gets a weight
       base x tilt of its group x exp(shortage),
   where base is the municipality's published number of people OF THAT YEAR in the age band of the household's head;
   the tilt is the education and income tilt of Statistics Denmark's five groups of municipalities (edu_tilt, as since
   version 0.5); and the shortage is how far the municipality is below its published share, in the age bands of the
   members of the household (the mean over the members) plus over all ages, counted in scales (see SHORT_SD). The group
   is drawn first, by the sum of the weights of its municipalities, then the municipality inside the group.
   The starting population is placed household by household in this way; there the shortage of a cell is counted
   against the people placed so far, so that every municipality fills at the same pace.
   At the start a household is also drawn near its closest relatives who have a municipality already (kin(): the
   parents and the children of its adults, and the other parent of a child in it): the weight is multiplied by the
   nearness of 5 below, the mean over those relatives. No published table of how far relatives live from each other
   is used: the only numbers in it are the table of moves and TOGETHER_SAME. Measured at 30,000 people: of the adults
   who do not live with their mother, 18 to 21 in 100 start in her municipality and 44 to 53 in another region
   (2 to 3 and 76 to 78 when relatives are placed as strangers, as before the review of 23 December 2026).

2. Moves have a distance. When a household leaves a municipality, base is instead the published row of that
   municipality in FLY66: the moves from it to every other municipality by people in the age band of the head, in the
   period the year lies in. A row without a single move (a very small municipality in a narrow band) falls back on the
   row of all ages, and then on the published sizes. For a move one step is put in front: the REGION is drawn first,
   by the row and the tilt alone, times exp(shortage of the region as a whole) where the first scale of the region's
   shortage does not count. Then the group and the municipality inside that region as in 1. Why: the shortage of a
   single municipality is partly chance, and chance multiplying a row sends people further than the row says (measured
   at 30,000 people: 40% of these moves crossed a region border with the shortage on all 98 weights, 36% with the
   region drawn first, 36% in the rows themselves).

3. All moves are counted inside the published rate. The generator has four ways of changing municipality: leaving the
   parents' home, a couple breaking up, moving in with a partner who lives elsewhere, and the yearly draw for a whole
   household. The first three happen first and are counted here by age band (moved()). who_moves() then makes the
   yearly draw with what is left: in each of FLY66's age bands, the published rate by sex and age (FLY) applied to
   everyone alive gives the number of people expected to move, and the people who have moved already are taken off.
   A household whose municipality has too many people of its ages (or of its origin) leaves with a chance of
   LEAVE_SHARE times the share that is too many; the rest of the expected moves is shared among all households in
   proportion to the mean of the published rates of their members, each at their own age and sex, and less where the
   municipality is short of them. Children move with their household, and every member of a household that moves
   is counted in his or her own age band, the children too (until the review of 23 December 2026 both adults were
   counted in the band of the identifying person and the children not at all): who_moves() says how.

4. Origin on the map. For the members of a household who are immigrants or descendants, a municipality's weight is
   also multiplied by how much more common immigrants and descendants are there than in the country (FOLK1C of the
   year, to the power ORIGIN_PULL), and by exp(shortage) of the municipality in people of foreign origin. That
   shortage is counted against the sandbox's own number of them, spread as the published ones are: nobody immigrates,
   so the level stays the sandbox's own and only the map is steered.

5. near() is the weight the generator uses when two people move in together: a partner in a municipality that many
   people move to and from is more likely than one far away (all ages of FLY66, both directions, per person living
   there), and one in the same municipality more likely still.

STYLISED (set by hand, no table behind them; for the README):
    SHORT_SD = 0.5       the scale of a shortage: this many times the square root of the people the cell should have
                         (the standard deviation chance alone would give it) ...
    SHORT_FLOOR = 1.0    ... and at least this many people. A cell one scale short is e times as likely to be chosen.
    CLIP = 3.0           no shortage counts for more than this many scales, either way (the generator's old limit)
    REGION_FREE = 1.0    the scales of a region's shortage that do not count when a move chooses its region
    LEAVE_SHARE = 0.5    of the people a municipality has too many of, the share asked to leave in the year's draw
    ORIGIN_PULL = 1.0    the power of "how much more common immigrants and descendants are there"; 1 is proportional
    TOGETHER_SAME = 3.0  a partner in the same municipality is this many times as likely as one in the nearest other
                         municipality (FLY66 has no moves inside a municipality to say what it should be)
    MOVE_CAP = 0.9       no household's chance of moving in the yearly draw is above this
    EDU_PULL = 1.2, INC_PULL = 6.5   the education and income tilt of the groups, unchanged from version 0.5
    1e-6 (twice)         floors that keep a weight above nothing: in setup(), the nearness of two municipalities between
                         which the table has no move is a millionth of the largest nearness of the row; in need_table(), a
                         municipality without a single immigrant or descendant counts as a millionth of the country's share
    0.05 (in edu_tilt)   a group of municipalities or the country with less than 0.05 per cent of people at an education
                         level counts as 0.05 per cent, so that the ratio of the two is never a division by nothing
Also by hand, in generate.py as before: 45% of those who leave home and 25% of those who break up go to another
municipality. Choices of the model with no number: the yearly draw is per household; the destination is chosen by the
age band of the identifying person; surplus is what asks a household to leave; the region is drawn before the group;
relatives count at the start only, and all of them alike.

Not as in Denmark, for the README: children change municipality more often than the published rate for their age
(they follow the adults, although they are now counted: see moves by age in GEO_RESULTS.md); a move never knows the
school or the family it leaves, so relatives who start near each other drift apart over the years (for the job see
work_geo.keeps_job); the rows of FLY66 are sums
over six years, so the fall in the share of moves that cross a region border from 2008 to 2025 is not followed; no
moves inside a municipality, no addresses, no parishes; nobody lives on Christiansø (no municipality)."""
import json, math, os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SHORT_FLOOR, SHORT_SD, CLIP, REGION_FREE = 1.0, 0.5, 3.0, 1.0
ORIGIN_PULL, TOGETHER_SAME, MOVE_CAP, LEAVE_SHARE = 1.0, 3.0, 0.9, 0.5
EDU_PULL, INC_PULL = 1.2, 6.5
FIT_ROUNDS = 30                            # rounds of the fitting in who_moves(); a setting of the arithmetic, not of the model
NB = 19                                    # five-year age bands; 90 and over together
BAND = lambda a: min(a // 5, 18)
MOVE_FROM = (0, 18, 21, 25, 30, 40, 50, 67)   # the first age of each of FLY66's age bands as geography.json keeps them


def MB(a):
    """The band of the table of moves an age falls in."""
    b = 0
    for i, lo in enumerate(MOVE_FROM):
        if a >= lo:
            b = i
    return b


S = {}   # the state: what setup() read, and what need_table() counted for the year


def setup(g):
    """Read the published tables once. g is the generator (its municipalities, groups, tables and the stream RU)."""
    G = json.load(open(os.path.join(HERE, "geography.json"), encoding="utf-8"))
    assert [f"{lo}-{hi}" if hi else f"{lo}+" for lo, hi in zip(MOVE_FROM, [17, 20, 24, 29, 39, 49, 66, None])] == G["move_bands"], "geography.json: other age bands of moves than where.py expects"
    assert len(G["age_bands"]) == NB
    koms = [k for k in g.KOMS if k in g.GRP]           # the 98 municipalities; Christiansø belongs to no group and nobody lives there
    assert set(koms) <= set(G["codes"]), "a municipality of the generator is not in geography.json"
    at = [G["codes"].index(k) for k in koms]           # where each municipality sits in the published tables
    n = len(koms)
    reg = [g.C["kom"][k][2] for k in koms]
    S.update(reg=reg, regions=sorted(set(reg)), within={r: [i for i in range(n) if reg[i] == r] for r in set(reg)})
    S.update(g=g, G=G, koms=koms, n=n, idx={k: i for i, k in enumerate(koms)}, grp=[g.GRP[k] for k in koms],
             rows={}, near={}, moved=Counter())
    for per, m in G["moves"].items():                  # the rows of moves, municipality by municipality, and the nearness of two municipalities
        rows = [[[m[b][i][j] for j in at] for i in at] for b in range(len(MOVE_FROM))]
        every = [[sum(rows[b][i][j] for b in range(len(MOVE_FROM))) for j in range(n)] for i in range(n)]
        people = [sum(G["pop"][per[:4]][k]) for k in koms]
        near = [[(every[i][j] + every[j][i]) / people[j] if i != j else 0.0 for j in range(n)] for i in range(n)]
        for i in range(n):
            top = max(near[i])
            near[i][i] = TOGETHER_SAME * top
            near[i] = [max(x, top * 1e-6) for x in near[i]]   # nobody is impossible
        for y in range(int(per[:4]), int(per[5:]) + 1):
            S["rows"][y], S["near"][y] = (rows, every), near
    first = min(S["rows"])
    for y in range(g.Y0 - 1, first):                   # the year before the first: only the starting population, which does not move
        S["rows"][y], S["near"][y] = S["rows"][first], S["near"][first]
    assert all(y in S["rows"] for y in range(g.Y0, g.Y1 + 1)), "geography.json: a year without a table of moves"


def need_table(y, people):
    """Count the year: the people of every age band each municipality has, and its published share of the band on
    1 January of y + 1; the same for all ages together and for people of foreign origin; and nobody has moved yet.
    In the starting population nobody lives anywhere yet: there the shortage of a cell is counted against the people
    placed so far, so that every municipality fills at the same pace."""
    G, n, idx = S["G"], S["n"], S["idx"]
    pub, org = G["pop"][str(y + 1)], G["origin"][str(y + 1)]
    size = [[pub[k][b] for k in S["koms"]] for b in range(NB)]
    have = [[0] * n for _ in range(NB)]
    count, fhave, thave = [0] * NB, [0] * n, [0] * n
    start = all(p.kom is None for p in people)
    for p in people:
        if p.kom is not None:
            b, i = BAND(p.age(y)), idx[p.kom]
            count[b] += 1
            have[b][i] += 1
            thave[i] += 1
            if p.ie != 1:
                fhave[i] += 1
        elif not start:
            raise AssertionError("someone lives nowhere")
    every = [sum(size[b][i] for b in range(NB)) for i in range(n)]
    f = [org[k][1] + org[k][2] for k in S["koms"]]
    everyone = [sum(org[k]) for k in S["koms"]]
    S.update(y=y, size=size, have=have, count=count, share=[[x / sum(size[b]) for x in size[b]] for b in range(NB)],
             thave=thave, all=sum(count), tshare=[x / sum(every) for x in every], fhave=fhave, fall=sum(fhave), fshare=[x / sum(f) for x in f],
             oratio=[max((a / b) / (sum(f) / sum(everyone)), 1e-6) ** ORIGIN_PULL for a, b in zip(f, everyone)], moved=Counter())
    within = S["within"]   # the same counts for the five regions
    S.update(rtshare={r: sum(S["tshare"][i] for i in within[r]) for r in within}, rthave={r: sum(thave[i] for i in within[r]) for r in within})


def scales(want, have):
    """A shortage in units of its scale, limited both ways: the scale is SHORT_SD times the square root of what the
    cell should have, and at least SHORT_FLOOR people."""
    return max(-CLIP, min(CLIP, (want - have) / max(SHORT_FLOOR, SHORT_SD * math.sqrt(want))))


def over(want, got):
    """The share of the people a cell has who are too many; what is within one scale of what it should have does not count."""
    return max(0.0, got - want - max(SHORT_FLOOR, SHORT_SD * math.sqrt(want))) / got if got else 0.0


def edu_tilt(y, gr, p):
    """How much more common the person's final education is in the group than in the country (LABY19A), and how the
    group's incomes at ages 30 to 59 compare with the country's (LABY06): people with higher earnings potential lean towards
    the groups with higher incomes. STYLISED: the two strengths, set so that education and income differ between the
    groups about as much as in the published tables."""
    g = S["g"]
    if p.age(y) < 18:
        return 1.0
    yy = str(min(max(y, g.Y0), g.Y1))
    t, inc = g.C["education_area"][yy], g.C["income_prime"][yy]
    lv = p.level or "H90"
    return (max(t[gr].get(lv, 0), 0.05) / max(t["000"].get(lv, 0), 0.05)) ** EDU_PULL * (inc[gr] / inc["000"]) ** (INC_PULL * p.perm)


def pull(i, bands):
    """How short municipality i is: of people of the age bands of a household (the mean over its members), and of
    people of all ages. Both in scales, added up and limited."""
    share, have, count = S["share"], S["have"], S["count"]
    return max(-CLIP, min(CLIP, sum(scales(share[b][i] * count[b], have[b][i]) for b in bands) / len(bands) + scales(S["tshare"][i] * S["all"], S["thave"][i])))


def rpull(r):
    """How short region r is of people of all ages, in scales; the first REGION_FREE scales do not count, so that
    chance alone does not send people across a region border."""
    x = scales(S["rtshare"][r] * S["all"], S["rthave"][r])
    return math.copysign(max(0.0, abs(x) - REGION_FREE), x)


def opull(i):
    """How short municipality i is of immigrants and descendants, in scales."""
    return scales(S["fshare"][i] * S["fall"], S["fhave"][i])


def surplus(i, bands, foreign):
    """The share of the people of municipality i who are too many: in the age bands of a household (the mean over its
    members) and over all ages, added up; and for its members of foreign origin, the same among people of foreign origin."""
    share, have, count = S["share"], S["have"], S["count"]
    s = sum(over(share[b][i] * count[b], have[b][i]) for b in bands) / len(bands) + over(S["tshare"][i] * S["all"], S["thave"][i])
    return s + (foreign * over(S["fshare"][i] * S["fall"], S["fhave"][i]) if foreign else 0.0)


def kin(ms):
    """Where the closest relatives of the household ms live who are not in it and have a municipality already: the
    parents and the children of its adults, and the other parent of a child in it. For settle() at the start."""
    inside, idx, out = set(map(id, ms)), S["idx"], []
    for q in ms:
        for r in [q.mom, q.dad] + (q.kids if q.home is None else []):
            if r is not None and r.kom is not None and id(r) not in inside:
                out.append(idx[r.kom])
    return out


def settle(ms, head, y, origin=None, kin=None):
    """A municipality for the household ms. Without origin: a household that is placed for the first time. With
    origin: a household that leaves that municipality, and goes to another one. kin: the municipalities of relatives
    who are placed already (kin()); the household is then drawn near them, by the nearness near() uses."""
    g, n = S["g"], S["n"]
    assert S["y"] == y, "need_table() has not counted this year"
    bands = [BAND(q.age(y)) for q in ms]
    if origin is None:
        base = S["size"][BAND(head.age(y))]
    else:
        o = S["idx"][origin]
        rows, every = S["rows"][y]
        base = rows[MB(head.age(y))][o]
        if not any(base):
            base = every[o]
        if not any(base):
            base = [0 if i == o else x for i, x in enumerate(S["size"][BAND(head.age(y))])]
    foreign = sum(q.ie != 1 for q in ms) / len(ms)
    oratio, grp = S["oratio"], S["grp"]
    tilt = {gr: edu_tilt(y, gr, head) for gr in g.GROUPS}
    fixed = [base[i] * tilt[grp[i]] * (oratio[i] ** foreign if foreign else 1.0) for i in range(n)]   # what the tables say about this household
    if kin:   # near the relatives: the mean over them of how many people move between their municipality and this one, per person living here
        nr = S["near"][y]
        fixed = [x * sum(nr[k][i] for k in kin) / len(kin) for i, x in enumerate(fixed)]
    among = range(n)
    if origin is not None:   # the region first: by the published row, and by what the region as a whole is short of
        rw = [sum(fixed[i] for i in S["within"][r]) * math.exp(rpull(r)) for r in S["regions"]]
        r = g.RU.choices(S["regions"], weights=rw)[0]
        among = S["within"][r]
    w = {i: fixed[i] * math.exp(pull(i, bands) + (opull(i) * foreign if foreign else 0.0)) for i in among if fixed[i] > 0}
    gw = [sum(x for i, x in w.items() if grp[i] == gr) for gr in g.GROUPS]   # the group of municipalities, then the municipality in it
    gr = g.RU.choices(g.GROUPS, weights=gw)[0]
    inside = [i for i in w if grp[i] == gr]
    return S["koms"][g.RU.choices(inside, weights=[w[i] for i in inside])[0]]


def placed(ms, kom, y):
    """The household ms has been given its first municipality."""
    i = S["idx"][kom]
    for q in ms:
        b = BAND(q.age(y))
        S["count"][b] += 1
        S["all"] += 1
        S["have"][b][i] += 1
        S["thave"][i] += 1
        S["rthave"][S["reg"][i]] += 1
        if q.ie != 1:
            S["fhave"][i] += 1
            S["fall"] += 1


def moved(q, kom, y):
    """Person q goes from q.kom to kom in year y (called before q.kom is changed): one fewer there, one more here,
    and one of the year's moves between municipalities is used."""
    if q.kom is None or q.kom == kom or S.get("y") != y:
        return
    a = q.age(y)
    i, j, b = S["idx"][q.kom], S["idx"][kom], BAND(a)
    S["have"][b][i] -= 1
    S["have"][b][j] += 1
    S["thave"][i] -= 1
    S["thave"][j] += 1
    S["rthave"][S["reg"][i]] -= 1
    S["rthave"][S["reg"][j]] += 1
    if q.ie != 1:
        S["fhave"][i] -= 1
        S["fhave"][j] += 1
    S["moved"][MB(a)] += 1


def near(w, m, y):
    """The weight of m as a partner for w by where the two live."""
    return S["near"][y][S["idx"][w.kom]][S["idx"][m.kom]]


def who_moves(y, living):
    """The households that move to another municipality in the yearly draw, by their identifying person (a single
    person, or the woman of a couple). In each age band of the table of moves: the people expected to move at the
    published rate, less those who moved already this year (left home, broke up, moved in with a partner). That is the
    band's room, and every member of a household that moves is counted against the room of his or her own band, the
    children too. A household whose municipality has too many people of its ages or its origin leaves with a chance of
    LEAVE_SHARE times the share that is too many (less, if in one of its members' bands that alone would be more moves
    than there is room for). What is left of the room is shared among all households: a household's chance is the mean
    of the published rates of its members, each at their own age and sex (less where the municipality is short of
    their ages), times a factor for each member's age band (the geometric mean over the members). The eight factors are
    found by iterative proportional fitting, so that the expected number of movers of every band is its room where
    that is possible: a family with children moves less than a couple without because the children's rate is lower,
    and less again if the children's band has little room left."""
    g, idx = S["g"], S["idx"]
    assert S["y"] == y, "need_table() has not counted this year"
    nb = len(MOVE_FROM)
    expected = Counter()
    for p in living:
        a = p.age(y)
        expected[MB(a)] += g.move_rate(y, p.sex, a)
    heads, pushed = [], [0.0] * nb
    for p in living:
        if p.home is None and (p.partner is None or p.sex == 2):
            ms = [p] + ([p.partner] if p.partner is not None else [])
            ms += [k for q in ms[:2] for k in q.kids if k.home is q]
            i, bands = idx[p.kom], [BAND(q.age(y)) for q in ms]
            r = sum(g.move_rate(y, q.sex, q.age(y)) for q in ms) / len(ms) * math.exp(-max(0.0, pull(i, bands)))
            s = LEAVE_SHARE * surplus(i, bands, sum(q.ie != 1 for q in ms) / len(ms))
            sig = [0] * nb
            for q in ms:
                sig[MB(q.age(y))] += 1
            heads.append((p, r, s, tuple(sig)))
            if s:
                for c in range(nb):
                    pushed[c] += s * sig[c]
    room = [max(0.0, expected[c] - S["moved"][c]) for c in range(nb)]
    push = [min(1.0, room[c] / pushed[c]) if pushed[c] else 0.0 for c in range(nb)]          # never more moves than the published rate gives
    asked = Counter()                                                                        # the households of each mix of age bands: the sum of their rates
    for p, r, s, sig in heads:
        asked[sig] += r
        if s:
            f = min(push[c] for c in range(nb) if sig[c])
            for c in range(nb):
                room[c] -= s * f * sig[c]
    room = [max(0.0, x) for x in room]
    lam = [1.0] * nb
    sigs = [(sig, sum(sig), rs) for sig, rs in asked.items()]
    for _ in range(FIT_ROUNDS):
        for c in range(nb):
            got = sum(rs * sig[c] * math.prod(lam[d] ** (sig[d] / m) for d in range(nb) if sig[d]) for sig, m, rs in sigs if sig[c])
            lam[c] = lam[c] * room[c] / got if got > 0 else 0.0
    fac = {sig: math.prod(lam[d] ** (sig[d] / m) for d in range(nb) if sig[d]) for sig, m, rs in sigs}
    return [p for p, r, s, sig in heads if g.RU.random() < min(MOVE_CAP, r * fac[sig] + (s * min(push[c] for c in range(nb) if sig[c]) if s else 0.0))]
