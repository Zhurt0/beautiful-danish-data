"""Owners: who owns which home (EJER), what it is valued at (EJVK), sales (EJSA), and the real estate and co-operative homes in people's wealth (FORMEJER, FORMAND).

Two different answers to "who owns", and they do not agree. EJER, EJVK and EJSA follow the home (homes_register.py): one state for as long as a household lives there, so nobody sells a home and stays in it.
FORMEJER follows the wealth of the year: it is KOEJD in IND cut into its parts, and KOEJD goes on and off from year to year. The README has the numbers; do not join EJER or EJVK with IND to study wealth.

EJER, one row for each owner and home on 1 October. NOTHING IS DRAWN. In an owner's home:
- Owners are the grown-ups (18 or over, not a child at home) who have KOEJD above 0 in at least half of the years they live there; if none of those present has, the one with the most such years (STYLISED).
  Who has become an owner stays one until moving out or dying. A home where only children are left has no owner, and no row.
- EJERPCT: equal shares (STYLISED), 1 for one owner, in parts of 1 with two decimals.
- EJERSTART_DTO: the day the person became an owner there; nearly always the day of moving in. EJERSTART_DTO_TXT is the same day as yymmdd (the form is read from papers' code, not verified).
- Only homes that people live in. Holiday homes, let homes and land people own have no address to hold on to; and only people own here, not companies, associations or the state.

EJVK, one row for each home in EJER: the public valuation, set on 1 October of the year before. Nothing is drawn.
- The value of a home: one level for as long as it stands, times the price index of its kind (EJ67). The level is the middle, over all years and owners' households, of the value of the main home in their wealth
  against the middle household of the year. A sale does not change it. What the wealth says about one year, and the size of the house, play no part (STYLISED).
- EJDVBLB: that value over the purchase sum in per cent of the taxable value in free trade of the year (EJEN88). In Denmark valuations were frozen for years; here they move with prices.

EJSA, one row for each sale since the year after the first: every time everybody has left an owner's home. Random stream 34.
- OVERTAG_DATO: the day the next household moves in; if nobody in Datamark takes over (EJERFORH_EFTER_SALG 0, not stated), the day after the last one has left. SKOEDE_DATO is the same day (STYLISED).
- OVERDRAG_KD: 1 free trade, 2 inside a family, 4 other, by the published shares of the year and kind of property; 2 if somebody who comes is a child, parent, brother or sister of somebody who has left. STYLISED: so most
  transfers inside a family are between people who are not related. 3 (auction) does not occur: it is published together with 4.
- KOEBESUM: the value of the home; for 2 and 4 lower, by the published ratios. STYLISED: no haggling, so price over valuation is one number for each year, kind and transfer.
- A break-up in which one stays is no sale, and nobody sells without leaving.

FORMEJER, one row for each person and kind of real estate in KOEJD on 31 December: the main home, a holiday home, other property. The rows of a person add up to KOEJD to the krone.
- The main home has the number and the kind of the home the person lives in, also where the home is let and EJER knows no owner. Two partners may have different values for it.
- A holiday home: the municipality by the number of privately owned holiday homes nobody lives in (BOL101). Other property: the municipality where the person lived when it first appears (STYLISED), and its kind by the
  number of properties (EJDFOE1, 2014). Drawn once for a person, whatever year it is in; if it goes and comes back it is the same.

FORMAND, one row for each grown-up in a co-operative home on 31 December. All of them are equal holders, as on Statistics Denmark's page. The home's value: the mean of the municipality and year (EJERFOF1) times a place in the
spread of the holders' values (FORMUE11; before 2014 that of 2014), drawn once for the home. It does not look at who lives there.

One value here, and in the files because it is documented and code names it: EJERFORHKOD (10, private people), EJERFORH_FOR_SALG (10), DELSALG (0, the whole property), EJENDOMTYPE in FORMAND (46, co-operative).
Not here, although in the real registers, because there is no content: SENR, EJERNR, LEJEKOD, EJSTAT, LBEJD,
CIRNR; land values, areas and deductions in EJVK; SLUTSEDDEL_DATO, GRUNDVAERDI and 32 more in EJSA; STATUS, VERSION, CPRTYPE, CPRTJEK."""
import csv, datetime, json, math, os, random
from collections import Counter, defaultdict
from statistics import median

import homes_register as HOM
from families_register import birthday

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "owners.json"), encoding="utf-8"))
_DST = json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]
YEARS = {reg: tuple(int(_DST[reg]["variables"][k][i]) for k, i in ((0, 0), (0, -1))) for reg in ("EJER", "EJVK", "FORMEJER", "FORMAND")}      # first and last year of the real registers, by their columns
YEARS["EJSA"] = (int(_DST["EJSA"]["first"]), int(_DST["EJSA"]["last"]))
DAY = datetime.timedelta(days=1)
SELLER = 2010                                   # EJERFORH_FOR_SALG begins (its page)
PARTS = {}                                      # year -> person -> [main home, holiday home, other property]: what KOEJD is made of (generate.wealth)
PART = {"FGA1": 0, "FGA3": 1, "FGA4": 2}
KIND = {"140": "flat", "565": "cottage"}        # kind of house of an address -> kind of property in the tables of sales; all others are houses
TYPE = {"house": 2, "flat": 25, "cottage": 16}  # -> EJENDOMTYPE
USED = {"house": "01", "flat": "21", "cottage": "08"}                         # -> BENYTKOD
SALE = {"house": 11, "flat": 210, "cottage": 80}                              # -> SALG_TYPE


def _vars(reg, notes):
    return [(v, HOM.label(reg, v), *n) for v, *n in notes]


NUMBER = "Property number, seven digits as text, made up; unique inside KOM only, so always use both. "
SCHEMA = {
    "EJER": ("Ejere af ejendomme", "Owners of the homes people live in on 1 October: one row per owner and home. Only people, and only homes of owners", "EJER2008 ... EJER2023", _vars("EJER", [
        ("KOM", "Municipality of the property."),
        ("EJENDOMSNUMMER", NUMBER + "The same as in EJVK, EJSA and FORMEJER; in BOL it is EJERLEJLIGHEDSNUMMER for a flat and EJENDOMSNUMMER for a house. A home that is sold keeps it. Up to 2016 the files, and so older code, called it EJDNR and the municipality KOMNR."),
        ("PNR", "The owner. In 13 to 14 of 100 rows of grown-ups this register and KOEJD in IND disagree about who owns: do not join the two to study wealth."),
        ("EJERPCT", "Share of the property: 1 is all of it, 0.5 a half. STYLISED: equal shares."),
        ("EJERSTART_DTO", "The day the person became an owner; from 2010.", (2010, None)),
        ("EJERSTART_DTO_TXT", "The same day as text, yymmdd (the form is read from papers' code, not verified)."),
        ("EJERFORHKOD", "Kind of owner: 10 private people. There is one value here, so it cannot be analysed: only people own homes here. The real register also has 20 non-profit housing, 30 companies, 40 associations and foundations, 41 private housing co-operatives, 50 and 60 municipalities, 70 counties (to 2006), 80 the state, 90 others and 0 not stated."),
    ])),
    "EJVK": ("Ejendomsvurderinger", "Public valuation of the homes in EJER: one row per property", "EJVK2008 ... EJVK2023", _vars("EJVK", [
        ("KOM", "Municipality of the property."),
        ("EJENDOMSNUMMER", NUMBER + "As in EJER."),
        ("EJDVBLB", "Value on 1 October of the year before, whole kroner. One level for each home, moved by the price index of its kind; not KOEJD in IND."),
        ("BENYTKOD", "Use, text: 01 dwelling, 21 owner-occupied flat, 08 holiday home (somebody lives in it)."),
        ("VURDAARDTO", "Year of the valuation, two digits as text (the form is read from papers' code, not verified)."),
    ])),
    "EJSA": ("Ejendomme salgsoplysninger", "Sales of homes: one row per sale since 2009, one file for all years", "EJSA2024", _vars("EJSA", [
        ("KOM_KD", "Municipality of the property: KOM elsewhere."),
        ("EJENDOMSNUMMER", NUMBER + "As in EJER."),
        ("KOEBESUM", "Purchase sum, whole kroner: the value of the home, lower between family and in other transfers."),
        ("OVERTAG_DATO", "The day the buyer takes over: moves in, or, when nobody here takes over, the day after the last inhabitant left."),
        ("SKOEDE_DATO", "Date of the deed. STYLISED: the same day."),
        ("KONT_OMREGN_DATO", "Date the sale is counted on: the date of the contract, or, as here, the deed's when it is not known."),
        ("OVERDRAG_KD", "1 free trade, 2 inside a family, 4 other. 3 (auction) does not occur. STYLISED: most sales marked 2 are between people who are not related."),
        ("SALG_TYPE", "11 one-family house, 210 owner-occupied flat, 80 holiday home (somebody lived in it)."),
        ("EJERFORH_EFTER_SALG", "Owner after the sale: 10 private people, 0 not stated, when nobody in the sandbox takes over (about 1 in 12 in the full version, 4 in 10 in the quick one, whose municipalities are small). Code that keeps only 10 drops those."),
        ("EJD_VAERDI", "Public valuation in force: EJDVBLB in EJVK of that year."),
        ("BBR_AREAL", "Area in square metres, as BOLIGAREAL in BOL. The price does not depend on it."),
        ("EJERFORH_FOR_SALG", "Kind of owner before the sale: 10 private people; empty for sales of 2009, because Statistics Denmark began the variable in 2010. There is one value here, so it cannot be analysed: only people sell. The real register also has the other codes of EJERFORHKOD in EJER, and 0, not stated, for many sales of 2013."),
        ("DELSALG", "0, the whole property is sold. There is one value here, so it cannot be analysed. The real register also has 1, a part is sold, such as land from a farm or the half of a former partner."),
    ])),
    "FORMEJER": ("Formue og gæld Formue ejer", "Real estate in people's wealth on 31 December: one row per person and property", "FORMEJER2008 ... FORMEJER2025", _vars("FORMEJER", [
        ("PNR", "The owner. The rows of a person add up to KOEJD in IND."),
        ("MARKEDSVAERDI", "The person's share of the market value, whole kroner. Two partners may have different values for one home."),
        ("EJENDOMTYPE", "2 one-family house, 25 owner-occupied flat, 16 holiday home; other property, one code for each published group (STYLISED): 5 block of flats, 7 other dwellings, 8 dwelling with business, 9 business, 11 farm, 23 land, 0 other."),
        ("KOM", "Municipality of the property."),
        ("EJENDOMSNUMMER", NUMBER + "For the main home that of the home the person lives in, as in BOL and EJER, although EJER may say that somebody else owns it."),
    ])),
    "FORMAND": ("Formue og gæld formue andel", "Shares in housing co-operatives on 31 December: one row per grown-up living in a co-operative home", "FORMAND2008 ... FORMAND2025", _vars("FORMAND", [
        ("PNR", "The holder: every grown-up in the home, not the children."),
        ("MARKEDSVAERDI", "The person's share of the home's value, whole kroner; the same for everybody in the home."),
        ("EJENDOMTYPE", "Kind of property: 46 co-operative dwelling. There is one value here, so it cannot be analysed: all rows are shares in housing co-operatives. The other codes are those of FORMEJER."),
    ])),
}
TEXT = {"EJERSTART_DTO_TXT", "BENYTKOD", "VURDAARDTO"}
DATES = {"EJERSTART_DTO", "OVERTAG_DATO", "SKOEDE_DATO", "KONT_OMREGN_DATO"}


def part(y, pnr, kind, amount):
    """While the years run: one part of a person's KOEJD."""
    if amount > 0:
        PARTS.setdefault(y, {}).setdefault(pnr, [0, 0, 0])[PART[kind]] = amount


def years(G, reg):
    return range(max(G.Y0, YEARS[reg][0]), min(G.Y1, YEARS[reg][1]) + 1)


def number(a):
    """The number a property is owned and sold under: the flat's own, if it has one."""
    return a.number if a.flat == "0" else a.flat


def kind(a):
    return KIND.get(a.use, "house")


# ---------- who owns a home, day by day ----------
def grown(G, files, homes, at):
    """(home, person) -> [the first day the person counts as a grown-up there, years there as a grown-up, years with KOEJD]."""
    out, child = {}, {}
    worth = [v[0] for v in G.SCHEMA["IND"][3] if G.in_file(v, G.Y0)].index("KOEJD")
    born = {p.pnr: p.born for p in G.ALL}
    for y in range(G.Y0 - 1, G.Y1 + 1):
        has, end = {r[0]: r[worth] for r in files[f"IND{y}12"]} if y >= G.Y0 else {}, datetime.date(y, 12, 31)
        for r in files[f"BEF{y}12"]:
            h = HOM.on(at[r[0]], end)
            if homes[h].tenure != "owner":
                continue
            if r[11] > 2 or r[2] < 18:
                child[h, r[0]] = y
            elif y >= G.Y0:
                o = out.get((h, r[0]))
                if o is None:
                    since = child.get((h, r[0]))                             # a child who has become a grown-up there: from the first day of the year (BEF has no date for it)
                    o = out[h, r[0]] = [max(birthday(born[r[0]], 18), datetime.date.min if since is None else datetime.date(since + 1, 1, 1)), 0, 0]
                o[1] += 1
                o[2] += has[r[0]] > 0
    return out


def ownership(h, people):
    """The owners of a home over time: [(first day, {person: day of becoming an owner})]."""
    here = [(p.pnr, a, b, people[h.nr, p.pnr]) for p, a, b in h.stays if (h.nr, p.pnr) in people]
    out, now = [], {}
    for d in sorted({h.first} | {max(a, o[0]) for _, a, b, o in here} | {b + DAY for _, _, b, _ in here if b is not None}):
        if h.last is not None and d > h.last:
            break
        present = {q: o for q, a, b, o in here if max(a, o[0]) <= d and (b is None or b >= d)}
        now = {q: s for q, s in now.items() if q in present}
        now.update({q: d for q, o in present.items() if q not in now and 2 * o[2] >= o[1]})
        if not now and present:
            now = {max(present, key=lambda q: (present[q][2], present[q][1], q)): d}
        if not out or now != out[-1][1]:
            out.append((d, now))
    return out


def owners_on(h, day):
    """The owners of a home on a day: {person: day of becoming an owner}; None if nobody lives there."""
    if day < h.first or h.last is not None and day > h.last:
        return None
    return next((o for d, o in reversed(T["owners"][h.nr]) if d <= day), {})


T = {}                                          # for the checks: owners (home -> owners over time), sales, value


# ---------- what a home is worth ----------
def values(G, homes, addresses):
    """A function: the value of an address in a year."""
    main = {y: Counter() for y in PARTS}                                       # home -> what its people have in the main home
    end = {y: datetime.date(y, 12, 31) for y in PARTS}
    for y, of in PARTS.items():
        for q, x in of.items():
            if x[0]:
                main[y][HOM.on(T["at"][q], end[y])] += x[0]
    middle = {y: median(m.values()) for y, m in main.items()}
    level, seen = {}, defaultdict(list)
    for y, m in main.items():
        for nr, v in m.items():
            h = homes[nr]
            if h.tenure == "owner":
                seen[id(h.address)].append(math.log(v / middle[y]))
    for a in addresses:
        if a.homes[0].tenure == "owner":
            level[id(a)] = median(seen.get(id(a)) or [v for h in a.homes for v in h.values.values()] or [0.0])
    base = sum(math.log(m) for m in middle.values()) / len(middle)
    index = {k: {y: math.log(i[str(y)]) for y in middle} for k, i in K["index"].items()}
    mean = {k: sum(i.values()) / len(i) for k, i in index.items()}
    return lambda a, y: math.exp(base + level[id(a)] + index[kind(a)][y] - mean[kind(a)])


def valuation(a, y):
    return round(T["value"](a, y) / K["ratio"][kind(a)][str(y)]["1"] * 1000)        # the table has the ratio in per mille, although its name says per cent


# ---------- sales ----------
def related(new, old):
    """Is somebody who comes a child, parent, brother or sister of somebody who has left?"""
    old = {id(p): p for p in old}
    up = lambda p: {id(q) for q in (p.mom, p.dad) if q is not None}
    parents = set().union(*(up(p) for p in old.values()))
    return any(up(p) & old.keys() or id(p) in parents or up(p) & parents for p in new)


def left(a):
    """Every time everybody has left an address: [(the last day, who had lived there since the time before, the day somebody comes or None, who lives there after that)]."""
    stays = sorted((s for h in a.homes for s in h.stays), key=lambda s: (s[1], s[0].pnr))
    ends = {(id(p), d1 + DAY) for p, _, d1 in stays if d1 is not None}
    back = {d0 for p, d0, _ in stays if (id(p), d0) in ends}                   # days on which somebody's next stay at the same address begins: that person never left
    out, old, end = [], [], None
    for p, d0, d1 in stays:
        if old and end is not None and d0 > end and d0 not in back:
            out.append([end, old, d0, []])
            old = []
        old.append(p)
        end = d1 if len(old) == 1 else None if end is None or d1 is None else max(end, d1)
        if out:
            out[-1][3].append(p)
    return out + ([[end, old, None, []]] if end is not None else [])


def sales(G, addresses, u):
    """[(day, address, the day somebody takes over or None, OVERDRAG_KD)], in the order of the file."""
    out = []
    first, last = G.Y0 + 1, min(G.Y1, YEARS["EJSA"][1])
    for a in addresses:
        if a.homes[0].tenure != "owner":
            continue
        for end, old, come, new in left(a):
            day = come or end + DAY
            r = u((*a.key, end), "transfer").random()                          # one draw for every home that is left, also outside the years of the file
            if first <= day.year <= last:
                way = HOM.pick(K["sales"][kind(a)][str(day.year)], r)
                out.append((day, a, come, "2" if related(new, old) else way))
    return sorted(out, key=lambda s: (s[1].kom, number(s[1]), s[0]))


# ---------- the parts of KOEJD ----------
def others(G, files, addresses, u):
    """(person, part) -> (KOM, number, EJENDOMTYPE) of the holiday home and the other property: drawn once for a person."""
    taken = defaultdict(set)
    for a in addresses:
        taken[a.kom] |= {a.number, a.flat}
    for name, rows in files.items():
        if name.startswith("BOL"):
            for r in rows:
                taken[r[0]] |= {r[2], r[3]}
    loan = [v[0] for v in G.SCHEMA["REAL"][3]].index("EJDNR")
    loans = {r[loan] for name, rows in files.items() if name.startswith("REAL") for r in rows}
    kom = {str(k): k for k in taken}
    cottages = {k: n for k, of in HOM.K["empty"].items() if k in kom and (n := of.get("565", {}).get("10"))}
    out = {}
    for y in sorted(PARTS):
        end = datetime.date(y, 12, 31)
        for q in sorted(PARTS[y]):
            for i in (1, 2):
                if PARTS[y][q][i] and (q, i) not in out:
                    r = u((q,), "property", i)
                    where, t = (kom[HOM.pick(cottages, r.random())], TYPE["cottage"]) if i == 1 else (T["homes"][HOM.on(T["at"][q], end)].kom, int(HOM.pick(K["other"], r.random())))
                    while (n := f"{r.randrange(10 ** 6, 10 ** 7)}") in taken[where] or n in loans:
                        pass
                    taken[where].add(n)
                    out[q, i] = where, n, t
    return out


# ---------- the files ----------
def after(G, files, big, rnd):
    """Write EJER, EJVK, FORMEJER and FORMAND year by year (they are not kept in memory; check_year looks at the rows first) and make EJSA."""
    base = rnd.getrandbits(64)
    u = lambda key, *what: random.Random(":".join(map(str, (base, *key, *what))))
    homes, at, addresses = HOM.T["homes"], HOM.T["at"], HOM.T["addresses"]
    T.update(homes=homes, at=at)
    people = grown(G, files, homes, at)
    T["owners"] = {h.nr: ownership(h, people) for h in homes.values() if h.tenure == "owner"}
    T["value"] = values(G, homes, addresses)
    T["sales"] = sales(G, addresses, u)
    iso = datetime.date.isoformat
    rows = []
    for day, a, come, way in T["sales"]:
        y, k = day.year, kind(a)
        times = K["ratio"][k][str(y)]
        rows.append([a.kom, number(a), round(T["value"](a, y) * times[way] / times["1"]), iso(day), iso(day), iso(day), int(way), SALE[k], 10 if come else 0, valuation(a, y), a.area, 10 if y >= SELLER else "", 0])
    files[f"EJSA{min(G.Y1, YEARS['EJSA'][1])}"] = rows
    where = others(G, files, addresses, u)
    shape = {y: G.qfun(c) for y, c in K["coop_shape"].items()}
    place = {id(a): u(a.key, "co-operative value").random() for a in addresses if a.homes[0].tenure == "co-operative"}

    def write(name, rows):
        head = [v[0] for v in G.SCHEMA[G.name_of(name)[0]][3] if G.in_file(v, G.name_of(name)[1])]
        assert all(len(r) == len(head) for r in rows), f"{name}: a row with too many or too few columns"
        with open(os.path.join(G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(head)
            w.writerows(rows)
        big[name] = len(rows)
    owned = [a for a in addresses if a.homes[0].tenure == "owner"]
    lone = T["no owner"] = defaultdict(set)                                    # year -> homes of owners without a grown-up on 1 October
    T["seen"] = {}
    for y in range(G.Y0, G.Y1 + 1):
        made, end = {}, datetime.date(y, 12, 31)
        if y in years(G, "EJER"):
            day = datetime.date(y, 10, 1)
            made["EJER"], made["EJVK"] = [], []
            for a in owned:
                now = next((o for h in a.homes if (o := owners_on(h, day)) is not None), None)
                if now == {}:
                    lone[y].add((a.kom, number(a)))
                if now:
                    n, share = len(now), round(1 / len(now), 2)
                    for i, q in enumerate(sorted(now)):
                        s = now[q]
                        part_ = 1 if n == 1 else round(1 - share * (n - 1), 2) if i == 0 else share
                        made["EJER"].append([a.kom, number(a), q, part_, *([iso(s)] if y >= 2010 else []), s.strftime("%y%m%d"), 10])
                    made["EJVK"].append([a.kom, number(a), valuation(a, y), USED[kind(a)], f"{(y - 1) % 100:02d}"])
        if y in years(G, "FORMEJER"):
            made["FORMEJER"] = []
            for q, x in PARTS[y].items():
                a = homes[HOM.on(at[q], end)].address
                for i, v in enumerate(x):
                    if v:
                        k, n, t = where[q, i] if i else (a.kom, number(a), TYPE[kind(a)])
                        made["FORMEJER"].append([q, v, t, k, n])
        if y in years(G, "FORMAND"):
            made["FORMAND"], live = [], defaultdict(list)
            for r in files[f"BEF{y}12"]:
                if r[11] <= 2 and r[2] >= 18:
                    a = homes[HOM.on(at[r[0]], end)].address
                    if id(a) in place:
                        live[id(a)].append((r[0], a))
            of = str(min(max(y, int(min(shape))), int(max(shape))))
            for i, who in live.items():
                mean = K["coop_mean"][str(y)]
                v = round(mean.get(str(who[0][1].kom), mean["000"]) * shape[of](place[i]) / K["coop_shape"][of]["mean_with"] / len(who))
                made["FORMAND"] += [[q, v, 46] for q, _ in who]
        for reg in made:
            made[reg].sort()
        check_year(G, files, y, made)
        for reg, rows in made.items():
            write(f"{reg}{y}", rows)
        T["seen"][y] = {(r[0], r[1]): r[2] for r in made.get("EJVK", ())}, made.get("EJER", [])


# ---------- what must hold ----------
def check_year(G, files, y, made):
    """What must hold in the rows of one year; the run stops if one fails. They are written and not kept, so they are looked at before that."""
    end, day = f"{y}-12-31", f"{y}-10-01"
    if "by" not in T:
        T["by"], T["came"] = defaultdict(list), {}                            # person -> stays; and the day the person came to an address, which is earlier than a stay that follows another one there
        for q, a, d0, d1 in files[f"BEFBOP{G.Y1}12"]:
            before = T["by"][q][-1] if T["by"][q] else None
            T["came"][q, d0] = T["came"][q, before[1]] if before and before[0] == a else d0
            T["by"][q].append((a, d0, d1))
        T["adr"] = {r[0]: r for r in files[f"BEFADR{G.Y1 + 1}09"]}
        T["born"] = {r[0]: r[1] for x in range(G.Y0 - 1, G.Y1 + 1) for r in files[f"BEF{x}12"]}
        T["of"] = {(a.kom, number(a)): a for a in HOM.T["addresses"]}
        T["co-operative"] = {a.adr for a in HOM.T["addresses"] if a.homes[0].tenure == "co-operative"}
        assert len(T["of"]) == len(HOM.T["addresses"]), "a property number twice in a municipality"
    live = lambda q, d: next((s for s in T["by"][q] if s[1] <= d <= s[2]), None)
    if "FORMEJER" in made:
        worth = [v[0] for v in G.SCHEMA["IND"][3] if G.in_file(v, y)].index("KOEJD")
        total, seen = Counter(), set()
        for q, v, t, k, n in made["FORMEJER"]:
            total[q] += v
            assert v > 0 and (t in TYPE.values() or str(t) in K["other"]) and (q, k, n) not in seen, f"FORMEJER{y}: a property twice, or without value or kind, for {q}"
            seen.add((q, k, n))
            a = T["of"].get((k, n))
            assert a is None or live(q, end)[0] == a.adr and t == TYPE[kind(a)], f"FORMEJER{y}: {q} has a home somebody else lives in, or of another kind"
        assert dict(total) == {r[0]: r[worth] for r in files[f"IND{y}12"] if r[worth]}, f"FORMEJER{y}: does not add up to KOEJD"
    if "FORMAND" in made:
        of, value = {}, defaultdict(set)
        for q, v, _ in made["FORMAND"]:
            assert q not in of and v > 0, f"FORMAND{y}: {q} twice, or without value"
            of[q] = live(q, end)[0]
            value[of[q]].add(v)
        assert all(len(v) == 1 for v in value.values()), f"FORMAND{y}: two holders of one home with different values"
        everybody = {r[0]: r[26] for r in files[f"BEF{y}12"] if r[11] <= 2 and r[2] >= 18 and r[26] in T["co-operative"]}
        assert of == everybody, f"FORMAND{y}: a grown-up of a co-operative home is missing, or a child is there"
        if f"BOL{y}12" in files:
            coop = {(r[0], r[1]) for r in files[f"BOL{y}12"] if r[5] == 41 and r[4] == 1}
            grown_ups = {r[26] for r in files[f"BEF{y}12"] if r[11] <= 2 and r[2] >= 18}
            assert {(T["adr"][a][3], T["adr"][a][4]) for a in value} == {k for k in coop if k in {(T["adr"][a][3], T["adr"][a][4]) for a in grown_ups}}, f"FORMAND{y}: not the co-operative homes of BOL"
    if "EJER" in made:
        share, seen = defaultdict(float), set()
        for k, n, q, s, *start, _ in made["EJER"]:
            share[k, n] += s
            assert (k, n, q) not in seen, f"EJER{y}: {q} twice for one home"
            seen.add((k, n, q))
            a, d0, _ = live(q, day) or (None, None, None)
            assert a is not None and T["of"].get((k, n)) is not None and a == T["of"][k, n].adr, f"EJER{y}: {q} owns a home and lives elsewhere on 1 October"
            b = T["born"][q]
            assert int(day[:4]) - int(b[:4]) - (day[5:] < b[5:]) >= 18, f"EJER{y}: {q} is a child"
            d = start[0] if len(start) == 2 else ("19" if start[-1][:2] > f"{y % 100:02d}" else "20") + "-".join((start[-1][:2], start[-1][2:4], start[-1][4:]))
            assert T["came"][q, d0] <= d <= day and d[2:4] + d[5:7] + d[8:] == start[-1], f"EJER{y}: {q} owns before moving in or after 1 October, or the two dates differ"
        assert all(abs(s - 1) < 1e-9 for s in share.values()), f"EJER{y}: shares that do not add up to 1"
        lived = {s[0] for of in T["by"].values() for s in of if s[1] <= day <= s[2]}
        owned = {k for k, a in T["of"].items() if a.homes[0].tenure == "owner" and a.adr in lived}
        assert owned - set(share) == T["no owner"][y], f"EJER{y}: a home of owners is missing"
        assert [(k, n) for k, n, *_ in made["EJVK"]] == sorted(share), f"EJVK{y}: not the homes of EJER"
        for k, n, v, use, when in made["EJVK"]:
            assert v > 0 and use == USED[kind(T["of"][k, n])] and int(when) == (y - 1) % 100, f"EJVK{y}: a value, a use or a year that cannot be"


def checks(G, files, big):
    """What must hold between the files; the run stops if it does not."""
    for reg in SCHEMA:
        ys = [G.name_of(n)[1] for n in [*files, *big] if G.name_of(n)[0] == reg]
        listed = {x[0]: x[2:4] for x in _DST[reg]["variables"]}
        for v, *_, spec in [(*x[:3], x[3] if len(x) > 3 else None) for x in G.SCHEMA[reg][3]]:
            first, last = listed[v]
            f = max(min(ys), (spec or (None,))[0] or 0)
            assert not first or (int(first) <= f or reg == "EJSA") and max(ys) <= int(last), f"{reg}: {v} is not in Statistics Denmark's list for these years"
    # the census says "owner" exactly for the homes that have one that day
    lone = 0
    for name in [f for f in files if f.startswith("BOL")]:
        y = int(name[3:7])
        end = datetime.date(y, 12, 31)
        said = {(r[0], r[3] if r[3] != "0" else r[2]) for r in files[name] if r[4] == 2}
        mine = {(a.kom, number(a)): now for a in HOM.T["addresses"] if a.homes[0].tenure == "owner" for h in a.homes if (now := owners_on(h, end)) is not None}
        assert said == set(mine), f"{name}: not the homes that have an owner"
        lone += sum(not o for o in mine.values())
    # sales
    name = next(f for f in files if f.startswith("EJSA"))
    rows, stays = files[name], defaultdict(list)
    for q, a, d0, d1 in files[f"BEFBOP{G.Y1}12"]:
        if T["came"][q, d0] == d0:
            stays[a].append((d0, d1, q))
        else:                                                                  # the next stay at the same address, without a day between: one stay
            stays[a][-1] = (stays[a][-1][0], d1, q)
    by = defaultdict(list)
    first, last = G.Y0 + 1, int(name[4:])
    for r in rows:
        by[r[0], r[1]].append(r)
        k = kind(T["of"][r[0], r[1]])
        assert r[3] == r[4] == r[5] and first <= int(r[3][:4]) <= last and r[6] in (1, 2, 4) and r[7] == SALE[k] and r[8] in (0, 10) and r[2] > 0 and r[9] > 0, f"{name}: a date, a code or a sum that cannot be"
        assert T["seen"].get(int(r[3][:4]), ({},))[0].get((r[0], r[1]), r[9]) == r[9], f"{name}: another valuation than in EJVK"
        ratio = K["ratio"][k][r[3][:4]]
        assert abs(r[2] / r[9] * 1000 / ratio[str(r[6])] - 1) < 0.01, f"{name}: a price that does not follow the valuation"
    owners = {}                                                                # (property, year) -> owners on 1 October
    for y, (_, ejer) in T["seen"].items():
        for k, n, q, *_ in ejer:
            if (k, n) in by:
                owners.setdefault((k, n), {}).setdefault(y, set()).add(q)
    ends = Counter()
    for a in HOM.T["addresses"]:
        s, key = sorted(stays[a.adr]), (a.kom, number(a))
        turn = [d for d, _, _ in s if d > s[0][0] and max(x[1] for x in s if x[0] < d) < d]          # days on which somebody moves in and everybody of before has left
        left = max(x[1] for x in s)
        over = sorted(set(turn)) + ([(datetime.date.fromisoformat(left) + DAY).isoformat()] if left != HOM.OPEN else [])
        want = [d for d in over if first <= int(d[:4]) <= last] if a.homes[0].tenure == "owner" else []
        assert [r[3] for r in sorted(by.get(key, []), key=lambda r: r[3])] == want, f"{name}: a home changes hands without a sale, or is sold while somebody stays"
        for y, who in owners.get(key, {}).items():                             # whoever owns it on 1 October has come since the last sale and before the next one
            since, until = max((d for d in over if d <= f"{y}-10-01"), default=""), min((d for d in over if d > f"{y}-10-01"), default=HOM.OPEN)
            assert who <= {q for d0, _, q in s if since <= d0 < until}, f"{name}: an owner of before the sale is one after it, or the other way round"
        for r in by.get(key, []):
            ends[r[8]] += 1
            assert (r[8] == 10) == (r[3] in turn), f"{name}: somebody takes over and the owner is not stated, or the other way round"
    print(f"   owners: EJER {sum(n for f, n in big.items() if f.startswith('EJER')):,} rows, {sum(map(len, T['no owner'].values())):,} homes and years without a grown-up (no row), {lone:,} of them in BOL; EJSA {len(rows):,} sales, "
          f"{ends[0]:,} to nobody here; FORMEJER {sum(n for f, n in big.items() if f.startswith('FORMEJER')):,} rows, FORMAND {sum(n for f, n in big.items() if f.startswith('FORMAND')):,}")
