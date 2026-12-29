"""What people pay into pensions in a year, for the people of BEF: INPI 2008 to 2025, one row for everybody with a contribution.

Read off lives that are already simulated, with random draws of its own, so the files of the other registers stay exactly as they were. An employer's contribution is a share of the wage
(LOENMV_13), so **what lowers a wage lowers it too: in the full version the planted child penalty shows in it.** A private contribution reads no wage, job, partner, birth or illness
of the year: who has one is a number fixed for life and, from 2014, a pension scheme in PENSFORM (which people get in the years after their first wages: see WAIT). Without a lifelong scheme it can be no more than what the
employer's contribution leaves of the yearly limit.

Published (fetch_contributions.py; the numbers are in contributions.json): how many people pay in through an employer and how many privately, and how much on average, by sex,
six age groups and year (StatBank PENINDB1); the yearly limits in law for instalments, lump sums and old-age savings.
STYLISED, set by hand:
- Who has an employer's contribution: people with a wage and, from 2014, a scheme in PENSFORM at a pension fund, insurance company or bank that still takes contributions; the highest wages of the cell first, loosely (WAGE_NOISE).
  Among women of 35 to 64 there are fewer such people than contributors in the published table from 2014; the others are not here.
- How much: the wage times a factor kept for life (SHARE_SPREAD), scaled to the published mean of the cell; at most MOST_OF_WAGE. Private: a size kept for life (PRIVATE_SPREAD), scaled the same way.
- **The split by kind of pension. No published number was found.** It follows the schemes the person has in PENSFORM that year (before 2014 those of 2014, or a usual set) with the
  weights in WEIGHT. Which column a scheme pays into is read off the labels: a lifelong pension 10; instalments at an insurance company 11, at a bank 12; an annuity that ends 18, taken to be the
  instalments at pension funds; lump sums at an insurance company 14, a bank 15, a pension fund 16; old-age savings 4445 and 33.
- What is above a limit goes into the lifelong pension. From 2014 nobody without such a scheme pays into one: they pay no more than the limits of the schemes they have, and the others of the cell so much more. In law the limits are on the tax deduction, not on paying in, and employers' schemes had an exception to 2015, so real files go above them.
- PRIPEN33: OLD_AGE_SAVERS of the people of 18 to SAVES_TO who have such a scheme, whether or not they pay into anything else: a part of the year's limit that stays the same for life. The employer's old-age savings get what is left
  of the limit. **Nothing published is behind the number of people or the amounts.** It is not in QPRIPEN, whose label says only schemes with a tax deduction: somebody who pays in only here has 0 in QARBPEN and QPRIPEN.
ARBPEN13 and PRIPEN13 (index-linked schemes) are 0 for everybody: such schemes could only be made from 1957 to 1971 (https://tax.dk/jv/ca/C_A_10_2_4_1.htm), and nobody here has one.
Not here: CPRTYPE, CPRTJEK and VERSION.
Not verified: that QARBPENK holds the old-age savings; that ARBPEN11 of 2010 and 2011 holds the annuities that end, as the label of PRIPEN11 says.
In 2014 the schemes of PENSFORM come in, and a part of the people who paid in before it stop and others begin; do not study that year."""
import csv, json, math, os, random
from collections import Counter, defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "contributions.json"), encoding="utf-8"))
_LIST = {v[0]: v for v in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]["INPI"]["variables"]}
FIRST, LAST = K["years"]
SCHEMES = 2014                   # the first PENSFORM
AGES = K["ages_from"]
ND = NormalDist()

# ---------- what is set by hand (STYLISED) ----------
WAGE_NOISE = 0.6                 # sd of the number fixed for life that is added to the rank of the wage (as a normal score)
SHARE_SPREAD, MOST_OF_WAGE = 0.35, 0.4
PRIVATE_SPREAD = 0.9
WEIGHT = {"employer": (6, 3, 1), "private": (2, 5, 3)}       # lifelong, instalments, lump sum or old-age savings, for each scheme the person has
WAIT = 4                         # years a scheme has been there before its owner may begin to pay into it privately; the schemes of the first PENSFORM count at once
KIND_SPREAD = 0.4                # sd of the logarithm of a person's own weights
OLD_AGE_SAVERS, LEAST_SAVED = 0.25, 0.2                      # PRIPEN33: this part of those with a scheme, between this part of the limit and the whole of it
SAVES_TO = 66                    # the last age of somebody's own old-age savings
NEAR = 62                        # from this age the higher limit for old-age savings holds: 5 years before a pension age of 67; in law the pension age, and from 2023 seven years, count
USUAL = {"employer": [("K", "01"), ("L", "02"), ("K", "44")], "private": [("L", "01"), ("L", "02"), ("P", "07"), ("P", "33")]}     # schemes of somebody without any in 2014, before 2014: all of the first, one of the second
PAYS_OUT = {"01", "02", "07"}    # the schemes one can pay into with a tax deduction in every year

LIMIT = {k: {int(y): v for y, v in d.items()} for k, d in K["limits"].items()}
lab = lambda v: _LIST[v][1]
_part = lambda what: f"STYLISED: {what}; no published split was found."
SCHEMA = {
    "INPI": ("Pensionsindbetalinger",
             "Contributions to pensions: one row per person with a contribution in the year, amounts summed over the year. One file per year. Every amount is filled, 0 where there is none, so the parts can be added up",
             "INPI2008 ... INPI2025", [
        ("PNR", lab("PNR"), "Person identifier. Everybody here is in BEF of the same year. From 2013 some have old-age savings of their own (PRIPEN33) and nothing else."),
        ("QARBPEN", lab("QARBPEN"), "All contributions through an employer, after labour-market contribution: QARBPENL + QARBPENK. How many people have one, and the mean, follow PENINDB1 by sex, age group and year; who and how much of the wage is STYLISED. "
                                    "It is a share of the wage, so the planted child penalty of the full version shows in it."),
        ("QPRIPEN", lab("QPRIPEN"), "All private contributions with a tax deduction: QPRIPENL + QPRIPENK. PRIPEN33 is not in it. The number of people falls by 45 per cent in 2013, as published. It follows no wage and no event of the year. For all private saving add PRIPEN33 from 2013 on."),
        ("QARBPENL", lab("QARBPENL"), "ARBPEN10, the instalments (ARBPEN11 to 2009, then ARBPEN11_2012 and ARBPEN18) and ARBPEN12 added up."),
        ("QARBPENK", lab("QARBPENK"), "ARBPEN14 + ARBPEN15 + ARBPEN16 and, from 2013, ARBPEN4445. Not verified: that the old-age savings are in it."),
        ("QPRIPENL", lab("QPRIPENL"), "PRIPEN10, the instalments (PRIPEN11 to 2009, then PRIPEN11_2012 and PRIPEN18) and PRIPEN12 added up."),
        ("QPRIPENK", lab("QPRIPENK"), "PRIPEN14 + PRIPEN15: 0 from 2013, when lump-sum pensions lost their tax deduction."),
        ("ARBPEN10", lab("ARBPEN10"), _part("for people with a lifelong pension (CPSSKATKOD 01), and what is above their limit for the other kinds. From 2014 nobody without such a scheme in PENSFORM has one")),
        ("ARBPEN12", lab("ARBPEN12"), _part("for people with instalments at a bank (07)")),
        ("ARBPEN14", lab("ARBPEN14"), _part("for people with a lump-sum scheme at an insurance company, to 2012; then 0")),
        ("ARBPEN15", lab("ARBPEN15"), _part("for people with a lump-sum scheme at a bank, to 2012; then 0")),
        ("ARBPEN16", lab("ARBPEN16"), _part("for people with a lump-sum scheme at a pension fund, to 2012; then 0")),
        ("PRIPEN10", lab("PRIPEN10"), _part("as ARBPEN10")),
        ("PRIPEN12", lab("PRIPEN12"), _part("as ARBPEN12")),
        ("PRIPEN14", lab("PRIPEN14"), _part("as ARBPEN14, to 2012; then 0")),
        ("PRIPEN15", lab("PRIPEN15"), _part("as ARBPEN15, to 2012; then 0")),
        ("ARBPEN11", lab("ARBPEN11"), _part("instalments at an insurance company and annuities that end. In 2010 and 2011 it repeats ARBPEN11_2012 + ARBPEN18: do not add all three"), (1995, 2011)),
        ("PRIPEN11", lab("PRIPEN11"), _part("instalments at an insurance company and, as its label says, annuities that end. In 2010 and 2011 it repeats PRIPEN11_2012 + PRIPEN18"), (1995, 2011)),
        ("ARBPEN11_2012", lab("ARBPEN11_2012"), _part("for people with instalments at an insurance company (02)"), (2010, 2025)),
        ("ARBPEN18", lab("ARBPEN18"), _part("annuities that end, taken to be the instalments (02) at pension funds"), (2010, 2025)),
        ("PRIPEN11_2012", lab("PRIPEN11_2012"), _part("as ARBPEN11_2012"), (2010, 2025)),
        ("PRIPEN18", lab("PRIPEN18"), _part("as ARBPEN18"), (2010, 2025)),
        ("ARBPEN4445", lab("ARBPEN4445"), _part("old-age savings, for people with a lump-sum scheme that is taxed already (33, 44); with PRIPEN33 at most the limit of the year"), (2013, 2025)),
        ("PRIPEN33", lab("PRIPEN33"), "STYLISED: old-age savings of the person's own, the same part of the year's limit in every year. It follows no wage and no other contribution. Neither the number of people nor the amount has a published number behind it. Not in QPRIPEN.", (2013, 2025)),
        ("ARBPEN13", lab("ARBPEN13"), "Contributions through an employer to index-linked schemes: 0. There is one value here, so it cannot be analysed: nobody here has such a scheme. By law they could only be made from 1957 to 1971, by people of 18 to 56, so real amounts belong to people born before 1954."),
        ("PRIPEN13", lab("PRIPEN13"), "Contributions of the person's own to index-linked schemes: 0. There is one value here, so it cannot be analysed: nobody here has such a scheme. By law they could only be made from 1957 to 1971, by people of 18 to 56, so real amounts belong to people born before 1954."),
    ]),
}
TEXT, DATES = set(), set()


def columns(y):
    return [v[0] for v in SCHEMA["INPI"][3] if len(v) < 4 or v[3][0] <= y <= v[3][1]]


def share_out(goal, weights, tops):
    """goal shared in proportion to the weights, nobody above their top; as much of it as fits. Whole kroner of at least 1."""
    if sum(tops) <= goal:
        return [max(1, int(t)) for t in tops]
    lo, hi = 0.0, goal / max(1e-9, min(weights))
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sum(min(t, mid * w) for w, t in zip(weights, tops)) < goal else (lo, mid)
    return [max(1, round(min(t, hi * w))) for w, t in zip(weights, tops)]


def column(company, code, y, private):
    """Scheme in PENSFORM -> (0 lifelong, 1 instalments, 2 lump sum or old-age savings; the end of the column's name), or None if it takes no contribution that year."""
    if code == "01":
        return 0, "10"
    if code in ("02", "07"):
        return 1, "12" if company == "P" else "18" if company == "K" else "11"
    if y >= 2013:
        return (2, "4445") if code in ("33", "44") and not private else None
    return 2, "15" if company == "P" else "16" if company == "K" and not private else "14"


def split(total, schemes, own, y, private):
    """{end of the column's name: kroner}"""
    parts = {}
    for company, code in sorted(schemes):
        c = column(company, code, y, private)
        if c:
            parts[c[1]] = max(parts.get(c[1], 0), WEIGHT["private" if private else "employer"][c[0]] * math.exp(KIND_SPREAD * own[c[0]]))
    if not parts:                # 2013: only a scheme that no longer takes contributions with a deduction
        parts["10"] = 1
    s = sum(parts.values())
    out = {k: int(total * w / s) for k, w in parts.items()}
    first = max(parts, key=lambda k: (parts[k], k))
    out[first] += total - sum(out.values())
    return out


def limited(parts, kinds, room):
    """Cut the parts of these kinds down to the room there is; the rest goes into the lifelong pension. Returns the room left."""
    have = sum(parts.get(k, 0) for k in kinds)
    if have > room:
        over = have - room
        for k in kinds:
            cut = min(over, parts.get(k, 0))
            if cut:
                parts[k] -= cut
                over -= cut
        parts["10"] = parts.get("10", 0) + have - room
        have = room
    return room - have


INSTALMENTS, SAVINGS = ("11", "12", "18"), ("4445",)


def fitted(parts, rooms, lifelong):
    """Cut instalments and old-age savings down to their rooms ({kinds: kroner}); what is over goes into the lifelong pension, or, without one, to the kind that has room. Returns the rooms left."""
    over, left_ = 0, {}
    for kinds, room in rooms.items():
        have = sum(parts.get(k, 0) for k in kinds)
        cut = max(0, have - room)
        over, left_[kinds] = over + cut, room - have + cut
        for k in kinds:
            x = min(cut, parts.get(k, 0))
            if x:
                parts[k] -= x
                cut -= x
    if over and lifelong:
        parts["10"] = parts.get("10", 0) + over
    elif over:
        for kinds in rooms:
            k = max((k for k in kinds if k in parts), key=lambda k: (parts[k], k), default=None)
            x = min(over, left_[kinds]) if k else 0
            if x:
                parts[k] += x
                over -= x
                left_[kinds] -= x
        assert over == 0, "a contribution that no scheme of the person can take"
    return left_


def schemes_of(files, y):
    """{person: {(type of company, tax code)}} at pension funds, insurance companies and banks."""
    out = defaultdict(set)
    for r in files[f"PENSFORM{y}"]:
        if r[3] in "KLP":
            out[r[0]].add((r[3], r[4]))
    return out


def after(G, files, big, rnd):
    """The register, made once PENSFORM and IND are there."""
    base = rnd.getrandbits(64)
    draws, count = {}, Counter()

    def own(q):          # everything a person keeps for life
        if q not in draws:
            r = random.Random(f"{base}:{q}")
            draws[q] = [r.gauss(0, 1) for _ in range(7)] + [r.random() for _ in range(3)]
        return draws[q]
    extra = {(who, s, a): rnd.random() for who in ("employer", "private") for s in "12" for a in range(len(AGES))}       # rounds the number of a cell the same way every year
    payable, savable = {}, {}         # year -> people with a scheme one can pay into privately; with one for old-age savings
    for y in range(FIRST, LAST + 1):
        cols = [v[0] for v in G.SCHEMA["IND"][3] if G.in_file(v, y)]
        i = cols.index("LOENMV_13")
        wage = {r[0]: r[i] for r in files[f"IND{y}12"]}
        schemes = schemes_of(files, max(y, SCHEMES))
        if y >= SCHEMES:
            payable[y] = {q for q, l in schemes.items() if any(c in PAYS_OUT for _, c in l)}
            savable[y] = {q for q, l in schemes.items() if any(c in ("33", "44") for _, c in l)}
        cells, age = defaultdict(list), {}
        for r in files[f"BEF{y}12"]:
            age[r[0]] = r[2]
            cells[str(r[3]), sum(r[2] >= a for a in AGES) - 1].append(r[0])
        pop = G.C["pop"][str(y + 1)]
        paid, parts, left_ = {"employer": {}, "private": {}}, {"employer": {}, "private": {}}, {}
        most_saved = lambda q: LIMIT["old_age_savings"][y][age[q] >= NEAR]
        saved = {}                                           # PRIPEN33, before anything else is known of the year
        if y not in LIMIT["lump_sum"]:
            now, then = (savable.get(x) or {q for q, l in schemes.items() if any(c in ("33", "44") for _, c in l)} for x in (y, max(SCHEMES, y - WAIT)))
            saved = {q: int(most_saved(q) * (LEAST_SAVED + (1 - LEAST_SAVED) * own(q)[9])) for q in now & then if 18 <= age.get(q, 0) <= SAVES_TO and own(q)[8] < OLD_AGE_SAVERS}
        lifelong = lambda q: y < SCHEMES or any(c == "01" for _, c in schemes[q])

        def rooms(q):                                        # from 2014: what the person can pay into instalments and old-age savings through an employer
            codes = {c for _, c in schemes[q]}
            return {INSTALMENTS: LIMIT["instalments"][y] if codes & {"02", "07"} else 0, SAVINGS: most_saved(q) - saved.get(q, 0) if codes & {"33", "44"} else 0}
        for (s, a), who in sorted(cells.items()):
            who.sort()
            top = AGES[a + 1] if a + 1 < len(AGES) else 126
            part = len(who) / sum(sum(v[AGES[a]:top]) for v in pop[s].values())
            open_ = [q for q in who if age[q] >= 18 and (y < SCHEMES or q in schemes)]
            # through an employer
            n, mean = K["paying"]["employer"][str(y)][s][a]
            can = sorted((q for q in open_ if wage.get(q, 0) > 0 and (lifelong(q) or sum(rooms(q).values()) > 0)), key=lambda q: (wage[q], q))
            score = {q: ND.inv_cdf((k + 0.5) / len(can)) + WAGE_NOISE * own(q)[0] for k, q in enumerate(can)}
            want = int(n * part + extra["employer", s, a])
            count["employer, no place"] += max(0, want - len(can))
            chosen = sorted(can, key=lambda q: (-score[q], q))[:want]
            if chosen:
                tops = [MOST_OF_WAGE * wage[q] if lifelong(q) else min(MOST_OF_WAGE * wage[q], sum(rooms(q).values())) for q in chosen]
                paid["employer"].update(zip(chosen, share_out(mean * len(chosen), [wage[q] * math.exp(SHARE_SPREAD * own(q)[1]) for q in chosen], tops)))
            if y >= SCHEMES:
                for q in chosen:
                    parts["employer"][q] = split(paid["employer"][q], schemes[q], own(q)[4:7], y, False)
                    left_[q] = fitted(parts["employer"][q], rooms(q), lifelong(q))[INSTALMENTS]
            # privately: a scheme follows the first wages, so a new one waits (WAIT), or people would seem to begin when their pay rises
            open_ = [q for q in open_ if y < SCHEMES or q in payable[y] and q in payable[max(SCHEMES, y - WAIT)]]
            room = lambda q: left_.get(q, LIMIT["instalments"][y])          # what the employer's contribution leaves of the limit for instalments
            open_ = [q for q in open_ if lifelong(q) or room(q) > 0]
            n, mean = K["paying"]["private"][str(y)][s][a]
            want = int(n * part + extra["private", s, a])
            count["private, no place"] += max(0, want - len(open_))
            chosen = sorted(open_, key=lambda q: (-own(q)[2], q))[:want]
            if chosen:
                paid["private"].update(zip(chosen, share_out(mean * len(chosen), [math.exp(PRIVATE_SPREAD * own(q)[3]) for q in chosen], [mean * len(chosen) if lifelong(q) else min(room(q), mean * len(chosen)) for q in chosen])))
        rows, head = [], columns(y)
        for q in sorted(set(paid["employer"]) | set(paid["private"]) | set(saved)):
            d = own(q)
            total, has = {p: paid[p].get(q, 0) for p in paid}, schemes.get(q)
            v = dict.fromkeys(head, 0)
            v["PNR"] = q
            if q in saved:
                v["PRIPEN33"] = saved[q]
            if y >= SCHEMES:
                part = {"employer": parts["employer"].get(q, {}), "private": split(total["private"], has, d[4:7], y, True) if total["private"] else {}}
                fitted(part["private"], {INSTALMENTS: left_.get(q, LIMIT["instalments"][y])}, lifelong(q))
            else:
                part = {p: split(total[p], has or (USUAL[p] if p == "employer" else [USUAL[p][int(d[7] * len(USUAL[p]))]]), d[4:7], y, p == "private") if total[p] else {} for p in paid}
                if y in LIMIT["instalments"]:
                    limited(part["private"], INSTALMENTS, limited(part["employer"], INSTALMENTS, LIMIT["instalments"][y]))
                if y in LIMIT["lump_sum"]:
                    limited(part["private"], ("14", "15"), limited(part["employer"], ("14", "15", "16"), LIMIT["lump_sum"][y]))
                else:
                    limited(part["employer"], SAVINGS, most_saved(q) - saved.get(q, 0))
            for p, x in (("employer", "ARB"), ("private", "PRI")):
                for k, kr in part[p].items():
                    v[f"{x}PEN{k}" + "_2012" * (k == "11" and y >= 2010)] = kr
                if y <= 2011:                                # the annuities that end had no column of their own before 2010
                    v[f"{x}PEN11"] = part[p].get("11", 0) + part[p].get("18", 0)
                v[f"Q{x}PENL"] = sum(part[p].get(k, 0) for k in ("10", "11", "12", "18"))
                v[f"Q{x}PENK"] = sum(part[p].get(k, 0) for k in ("14", "15", "16", "4445"))
                v[f"Q{x}PEN"] = v[f"Q{x}PENL"] + v[f"Q{x}PENK"]
                assert v[f"Q{x}PEN"] == total[p]
            rows.append([v[c] for c in head])
            count["rows"] += 1
        with open(os.path.join(G.OUT, f"INPI{y}.csv"), "w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(head)
            w.writerows(rows)
        big[f"INPI{y}"] = len(rows)
    print("   contributions to pensions:", "; ".join(f"{k} {v:,}" for k, v in sorted(count.items())), flush=True)


def checks(G, files, big):
    """What must hold in the files, read back from disk. The run stops if one fails."""
    assert sorted(n for n in big if n.startswith("INPI")) == [f"INPI{y}" for y in range(FIRST, LAST + 1)], "INPI: a file is missing or too many"
    for y in range(FIRST, LAST + 1):
        name, head = f"INPI{y}", columns(y)
        assert all(c in _LIST and (not _LIST[c][2] or int(_LIST[c][2]) <= y <= int(_LIST[c][3])) for c in head), f"{name}: a name that is not in Statistics Denmark's list for the year"
        here, holds = {r[0] for r in files[f"BEF{y}12"]}, schemes_of(files, y) if y >= SCHEMES else None
        cols = [v[0] for v in G.SCHEMA["IND"][3] if G.in_file(v, y)]
        i = cols.index("LOENMV_13")
        wage = {r[0]: r[i] for r in files[f"IND{y}12"]}
        with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            assert next(rd) == head, f"{name}: columns"
            last, n = "", 0
            for r in rd:
                n += 1
                q, v = r[0], dict(zip(head[1:], map(int, r[1:])))
                assert q > last and q in here, f"{name}: {q}: twice, or not in BEF"
                last = q
                assert min(v.values()) >= 0 and v["QARBPEN"] + v["QPRIPEN"] + v.get("PRIPEN33", 0) > 0, f"{name}: {q}: amounts"
                assert v["QARBPEN"] == 0 or wage.get(q, 0) >= v["QARBPEN"], f"{name}: {q}: an employer's contribution without a wage"
                assert holds is None or q in holds, f"{name}: {q}: a contribution without a scheme"
                assert holds is None or v["ARBPEN10"] + v["PRIPEN10"] == 0 or any(c == "01" for _, c in holds[q]), f"{name}: {q}: a contribution to a lifelong pension, and no such scheme"
                for x in ("ARB", "PRI"):
                    parts = sum(k for c, k in v.items() if c.startswith(x) and c != "PRIPEN33" and not (c.endswith("PEN11") and y >= 2010))
                    assert parts == v[f"Q{x}PEN"] == v[f"Q{x}PENL"] + v[f"Q{x}PENK"], f"{name}: {q}: the parts do not add up"
            assert n == big[name] and n > 0, f"{name}: rows"
