"""The deduction for work in the home (servicefradrag, "BoligJobordningen") from the final tax assessment: INDSLUT 2011 to 2025.

INDSLUT has a row per taxpayer and holds the deductions that make up LIGNFRDP in IND. Here it has one of them, SRVICFRDBLB: cleaning, gardening, child care and, in most years, craftsmen in one's own home.
The files are read off IND and BEF with random numbers of their own, so the files of the other registers stay exactly as they were.

Published or fixed by law (fetch_deduction.py has the sources; the numbers are in deduction.json): the sum of the deductions of a year (per taxpayer, times the rows here) and the ceiling of a person and year.
STYLISED, set by hand:
- the mean of those who have it, 60 per cent of the ceiling (MEAN); in 2021, when the ceiling jumped to 50,000 kroner, 60 per cent of the ceiling of 2020. Sum and mean give the number of people;
- who: a leaning for life (LEANING), and people who own their home OWNERS times as often. An owner is somebody with a rental value of an own home (LEJEV_EGEN_BOLIG) in at least half of their years in IND from the
  first file on: fixed for life, so nothing happens in the year of a purchase;
- how the sum is shared among them (SPREAD).
Statistics Denmark says that SRVICFRDBLB is a part of LIGNFRDP, so nobody has more than LIGNFRDP less FRADRAGBES, and only people of 18 or more with room for a mean deduction there can have one.
**That room comes from earnings alone here** (income_parts.py), so a third of the people, over half of them 65 or older, can never have the deduction, and few users are pensioners. The law asks for no earnings. Do not study who uses it.
A deduction leads to nothing: no job, pay, benefit, illness, birth or death reads it (check_no_effect_deduction.py)."""
import csv, json, math, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "deduction.json"), encoding="utf-8"))
_LIST = {v[0]: v for v in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]["INDSLUT"]["variables"]}
FIRST, LAST = D["years"]

# ---------- what is set by hand (STYLISED) ----------
MEAN = 0.6                       # of the ceiling, among those who have a deduction
OWNERS = 3
LEANING, SPREAD = 1.0, 0.8       # sd of the logarithm of a person's leaning, and of the amount before the ceiling
ADULT = 18

SCHEMA = {
    "INDSLUT": ("Servicebidragsregister - indeholdende ligningsmæssige fradrag mm. fra Slutligningen",
                "Deductions from the final tax assessment: one row for everybody in IND of the year, also without the deduction. One file per year. Of the real columns only the deduction for work in the home is here",
                "INDSLUT2011 ... INDSLUT2025", [
        ("PNR", _LIST["PNR"][1], "Person identifier: the people of IND of the same year, in the same order."),
        ("SRVICFRDBLB", _LIST["SRVICFRDBLB"][1], "Deduction for work in the home, whole kroner, 0 for most. The sum of a year is published and the ceiling is the law's: 15,000 kroner in 2011 to 2015, 18,000 in 2016 to 2018, 18,300, 18,700, "
                                                 "50,000 (2021), 19,300, 6,600 (2023), 11,900 and 26,100. Never more than LIGNFRDP less FRADRAGBES. STYLISED: who, and how much. Few pensioners have it here."),
    ]),
}
TEXT, DATES = set(), set()
COLS = [v[0] for v in SCHEMA["INDSLUT"][3]]
FILES = [f"INDSLUT{y}" for y in range(FIRST, LAST + 1)]


def mean_of(y):
    return MEAN * D["ceiling"][str(2020 if y == 2021 else y)]


def goal_of(y, rows):
    """What the deductions of the year add up to here, in kroner."""
    return D["amount"][str(y)] * 1e6 / (D["taxpayers"][str(y)] * 1e3) * rows


def share_out(goal, weights, tops):
    """goal shared in proportion to the weights, nobody above their top, in whole kroner of at least 1."""
    lo, hi = 0.0, goal / min(weights)
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sum(min(t, mid * w) for w, t in zip(weights, tops)) < goal else (lo, mid)
    return [max(1, round(min(t, hi * w))) for w, t in zip(weights, tops)]


def _ind(G, files, y):
    """(person, room for the deduction, owns the home) of everybody in IND, in its order."""
    at = {v[0]: k for k, v in enumerate(v for v in G.SCHEMA["IND"][3] if G.in_file(v, y))}
    p, a, b, own = (at[v] for v in ("PNR", "LIGNFRDP", "FRADRAGBES", "LEJEV_EGEN_BOLIG"))
    return [(r[p], r[a] - r[b], r[own] > 0) for r in files[f"IND{y}12"]]


def after(G, files, big, rnd):
    """The register, made once IND has its last columns."""
    base = rnd.getrandbits(64)
    ind, owned = {}, {}
    for y in range(FIRST, LAST + 1):
        ind[y] = _ind(G, files, y)
        for q, _, own in ind[y]:
            n = owned.setdefault(q, [0, 0])
            n[0] += own
            n[1] += 1
    leaning = {q: math.exp(LEANING * random.Random(f"{base}:{q}").gauss(0, 1)) * (OWNERS if 2 * own >= n else 1) for q, (own, n) in owned.items()}
    total = 0
    for y in range(FIRST, LAST + 1):
        age = {r[0]: r[2] for r in files[f"BEF{y}12"]}
        goal, mean, top = goal_of(y, len(ind[y])), mean_of(y), D["ceiling"][str(y)]
        chance = []
        for q, room, _ in ind[y]:
            r = random.Random(f"{base}:{q}:{y}")
            turn, size = r.expovariate(1) / leaning[q], math.exp(SPREAD * r.gauss(0, 1))
            if room >= mean and age[q] >= ADULT:
                chance.append((turn, q, size, min(room, top)))
        users = sorted(chance)[:round(goal / mean)]
        assert len(users) == round(goal / mean), f"INDSLUT{y}: too few people have room for the deduction"
        amount = dict(zip((u[1] for u in users), share_out(goal, [u[2] for u in users], [u[3] for u in users])))
        total += len(amount)
        name = f"INDSLUT{y}"
        with open(os.path.join(G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(COLS)
            w.writerows([q, amount.get(q, 0)] for q, _, _ in ind[y])
        big[name] = len(ind[y])
    print(f"   deductions for work in the home: {total / len(FILES):,.0f} people a year of {sum(map(len, ind.values())) / len(FILES):,.0f}", flush=True)


def checks(G, files, big):
    """What must hold in the files, read back from disk. The run stops if one fails."""
    assert sorted(n for n in big if n.startswith("INDSLUT")) == FILES and all(v in _LIST for v in COLS), "INDSLUT: files or names"
    for y in range(FIRST, LAST + 1):
        name, ind, top = f"INDSLUT{y}", _ind(G, files, y), D["ceiling"][str(y)]
        with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            assert next(rd) == COLS, f"{name}: columns"
            rows = [(q, int(kr)) for q, kr in rd]
        assert len(rows) == big[name] and [q for q, _ in rows] == [q for q, _, _ in ind], f"{name}: not the people of IND"
        assert all(0 <= kr <= min(top, max(0, room)) for (_, kr), (_, room, _) in zip(rows, ind)), f"{name}: above the ceiling, or more than there is room for in LIGNFRDP"
        young = {r[0] for r in files[f"BEF{y}12"] if r[2] < ADULT}
        assert not any(kr and q in young for q, kr in rows), f"{name}: somebody under {ADULT}"
        assert abs(sum(kr for _, kr in rows) - goal_of(y, len(rows))) <= top, f"{name}: the sum of the year"
