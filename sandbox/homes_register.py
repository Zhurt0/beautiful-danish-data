"""The homes of Datamark: ADRESSE_ID in BEF, the registers BEFADR, BEFBOP and FLYT, the housing census BOL, and a table of homes that is in no download.

generate.py writes down who lives in which home from which day on (new, lives, now, joins, alone below); that draws nothing and changes nothing. After the last
year after() decides whose homes they are and gives them numbers, rooms and a year of construction, with random stream 31.

- A HOME here is one household's stay in one dwelling: from the day the first of them moves in until nobody is left. An ADDRESS is the dwelling. A household that moves
  gets another address; whoever joins it takes its address; whoever stays keeps it. An owner's home that is left goes to a family that buys: the address, the property
  number and everything about the dwelling stay the same. A home that is let gets no second tenant: the next household has another address.
- BEFBOP: one row for each person and stay. A stay ends on the day before the next one begins (Statistics Denmark's rule: BOP_VTIL is the date minus one day), or on the day of death;
  a home somebody still lives in has 9999-12-31 (STYLISED: from code that keeps years from 2020 on, the real value is not verified). History starts with the home of
  31 December of the year before the first year: nobody has an earlier one.
- BEFADR: one row for each address, with the first and the last day anybody of Datamark lived there (STYLISED: the real dates are those of the address itself).
- FLYT: one row for each move of a person. A move across the municipal border or inside it; nobody moves abroad.
- Whose home it is (one state for the whole stay, never drawn): an owner's if some grown-up there (18 or over, not a child at home) has real estate in IND (KOEJD) in at least half of the
  years; otherwise let. KOEJD goes on and off from year to year, so IND and the state disagree for some; the README has the number.
  **The state looks at years that come later too.** A family without real estate that moves into an owner's home gets it later far more often than others do: do not study wealth around a purchase.
- Who buys: a family that moves into an owner's home in the same municipality within a year after the last one has left, the one whose level of KOEJD is nearest. Not somebody who lived there.
  STYLISED. An owner's home nobody takes is sold to somebody outside Datamark.
- Co-operative homes: people with one, in all, follow FORMUE11 (from 2014) and the rows of FORMAND (before); shared out over the municipalities as the families of EJERFOF1.
  Every year homes that households have just moved into are taken where most are missing, first those where nobody ever has KOEJD; in the first year all homes that are let. STYLISED.
- The kind of house (ENHEDSANVENDELSE) is drawn once for an address, by municipality, tenure and the household on the day it moves in (on the last day of the year before the first,
  for homes that are older), from BOL104; for student hostels and institutions also by the age of the oldest (BOL201). Nothing that happens later changes it.
- Rooms and size by kind of house and number of people that day (BOL103); the year of construction by kind of house, tenure and owner (BOL101), never after the day somebody moved in.
  STYLISED: every value inside a published class is equally likely; the open classes end by hand (AREA, OLDEST, ROOMS_MOST).
- BOL has the homes people live in, and beside them homes and holiday homes nobody is registered in, by the published numbers for each municipality, kind and owner.
  The published tables begin on 1 January 2010 and are used for the census of 2008.
- Property number: of an owner's home the number most of its loans have in REAL (EJDNR), if there is one, else a new one with as many digits; unique inside a municipality, as in life, not in
  the country. A flat that is owned has two: its own in EJERLEJLIGHEDSNUMMER, and the building's in EJENDOMSNUMMER. Datamark has no blocks: every home is a building of its own.

STYLISED codes: 50 (the municipality) stands for all public owners and 90 for all others, because the tables have one group each; 120 for detached houses, because farmhouses (110) are in the same group.
Left out: 0.7 per cent of homes with other uses; tenure not stated; TOILETFORHOLD, BADEFORHOLD, KOEKKENFORHOLD, HUSLEJE and building materials (no numbers); OPGIKOM (it would show neighbours, and
there are none); BOP_RFRA, BOP_AJOUR, ADR_RFRA, CPRTYPE, CPRTJEK (no documented content).

What the lives of version 1.0 bring with them: a person can have a day of moving in BEF while staying in the same home; then BEFBOP has two stays there that follow each other, and FLYT no move. About one couple in eight is founded at the home of somebody's parents. BEF has them as a family of their own without a move, so two families
share the address (SHARED). A child whose parent dies and who goes to the other parent inside the municipality has no new date in BEF (KEPT): BEFBOP and FLYT have the day, BOP_VFRA in BEF is the old one."""
import bisect, datetime, json, math, os, random
from collections import Counter, defaultdict
from statistics import median

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "homes.json"), encoding="utf-8"))
_DST = json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]
OPEN = "9999-12-31"
WINDOW = 365                       # STYLISED: days between the last day of the seller and the first of the buyer
CODE = {"125": 120, "130": 130, "140": 140, "150": 150, "160": 160, "565": 510}      # use in the published tables -> ENHEDSANVENDELSE
OWNER = {"10": 10, "20": 20, "30": 30, "41": 41, "SK": 50, "UOP2": 90}               # owner in the published tables -> EJERFORHOLD
AREA = {"-50": (20, 49), "50-74": (50, 74), "75-99": (75, 99), "100-124": (100, 124), "125-149": (125, 149), "150-174": (150, 174), "175+": (175, 250)}
ROOMS_MOST, OLDEST = 8, 1850       # STYLISED: six rooms or more are six to eight; before 1900 is 1850 to 1899


def label(reg, v):
    return next(x[1] for x in _DST[reg]["variables"] if x[0] == v)


def _vars(reg, notes):
    none = {"GL_ADRESSE_ID": "Tidligere bopælsadresse_id", "GL_REG": "Fraflytningsregion", "KOM": "Kommunekode"}           # where the list says "Ingen label", the words are ours
    return [(v, label(reg, v) if label(reg, v).lower() != "ingen label" else none[v] + " (no label in Statistics Denmark's list)", n) for v, n in notes]


ADDRESS = "The home on 31 December: nine digits as text, made up. The same number for everybody who lives there; an owner's home that is sold keeps it. Look the home up in BEFADR; the stays with their dates are in BEFBOP. The length in the real file is not verified."
SCHEMA = {
    "BEFADR": ("Adresseregister", "Addresses: one row per address, one file for all years", "BEFADR202609", _vars("BEFADR", [
        ("ADRESSE_ID", "Address, as in BEF and BEFBOP."),
        ("ADR_VFRA", "First day anybody in the sandbox lived there. STYLISED: the real date is that of the address itself."),
        ("ADR_VTIL", "Last day anybody lived there; 9999-12-31 while somebody does. STYLISED; the real open value is not verified."),
        ("KOM", "Municipality of the address."),
        ("BOPIKOM", "The address inside the municipality: six digits as text, made up, one for each ADRESSE_ID. It repeats in other municipalities, so always use it with KOM. It is the key to BOL. No road or neighbour can be read out of it."),
    ])),
    "BEFBOP": ("Bopælsændringer", "Stays: one row per person and home lived in, one file for all years", "BEFBOP202512", _vars("BEFBOP", [
        ("PNR", "Person identifier. One row for each stay."),
        ("ADRESSE_ID", "Address, as in BEF and BEFADR."),
        ("BOP_VFRA", "First day of the stay. The first stay is the home of 31 December 2007 with the day of moving in; there is no earlier one."),
        ("BOP_VTIL", "Last day of the stay, itself included: the day before the next one begins, or the day of death. Who lives here on a day d has BOP_VFRA <= d and BOP_VTIL >= d. 9999-12-31 while the person lives there (the real open value is not verified)."),
    ])),
    "FLYT": ("Flytninger i Danmark", "Moves inside Denmark: one row per person and move", "FLYT2008 ... FLYT2025", _vars("FLYT", [
        ("PNR", "Person identifier. Children who move with a parent have a row too."),
        ("HAEND_DATO", "Day of the move: the first day at the new address, BOP_VFRA in BEFBOP."),
        ("KOM", "Municipality moved to."), ("GL_KOM", "Municipality moved from; the same as KOM for a move inside it. Those are far too few here: about a sixth of Denmark's."),
        ("REG", "Region moved to."), ("GL_REG", "Region moved from."),
        ("ADRESSE_ID", "Address moved to."), ("GL_ADRESSE_ID", "Address moved from."),
        ("ALDER_HAEND", "Age in whole years on the day of the move."),
    ])),
    "BOL": ("Boligtællingen", "The housing census: one row per dwelling on 31 December, with or without people", "BOL200812", _vars("BOL", [
        ("KOM", "Municipality."),
        ("BOPIKOM", "The address inside the municipality, as in BEFADR. BEF has only ADRESSE_ID: go from BEF to BEFADR (ADRESSE_ID) to BOL (KOM and BOPIKOM). Dwellings nobody lives in are not in BEFADR."),
        ("EJENDOMSNUMMER", "Property number, seven digits as text, unique inside KOM only. For an owned flat the number of the building; the flat has its own in EJERLEJLIGHEDSNUMMER."),
        ("EJERLEJLIGHEDSNUMMER", "Property number of a flat that is owned on its own; \"0\" for all other dwellings. For an owned flat this is the number a loan in REAL has (EJDNR), if the two agree."),
        ("UDLEJNINGSFORHOLD", "1 let, 2 used by the owner, 3 not used; empty for holiday homes nobody is registered in. 2 if somebody there has real estate in IND in at least half of the years they live there."),
        ("EJERFORHOLD", "Owner: 10 private people, 20 non-profit housing association, 30 company, 41 private co-operative, 50 municipality (STYLISED: stands for all public owners), 90 other."),
        ("ENHEDSANVENDELSE", "Use: 120 detached house (farmhouses, 110, are in it), 130 terraced or semi-detached, 140 flat, 150 student hostel, 160 institution, 510 holiday home."),
        ("BOLIGTYPE", "1 dwelling with its own kitchen, 4 shared household (use 160), 5 holiday home (use 510)."),
        ("ANTAL_VAERELSER", "Rooms, a number. STYLISED above five: six or more are six to eight. Statistics Denmark's value set ends with 5- (five or more) and has 0 (no kitchen) and UOPL (not stated); how the real file stores them is not verified."),
        ("BOLIGAREAL", "Living area in square metres. STYLISED inside the published classes; at most 250."),
        ("SAMLET_AREAL", "Total area. Equal to BOLIGAREAL here."),
        ("OPFOERELSESAAR", "Year of construction, never later than the year somebody moved in. STYLISED inside the published periods."),
    ])),
}
TEXT = {"ADRESSE_ID", "GL_ADRESSE_ID", "BOPIKOM", "EJENDOMSNUMMER", "EJERLEJLIGHEDSNUMMER"}
DATES = {"ADR_VFRA", "ADR_VTIL", "BOP_VTIL", "HAEND_DATO"}


def extend(schema):
    """The new column of BEF goes last."""
    schema["BEF"][3].append(("ADRESSE_ID", label("BEF", "ADRESSE_ID"), ADDRESS))


# ---------- while the years run: who lives where ----------
KOM_OF = []                        # home -> its municipality
SHARED, KEPT = set(), set()        # homes where two families may live; (person, home) whose day in BEF is not the day of moving there


def new(kom):
    """A home nobody has lived in yet."""
    KOM_OF.append(kom)
    return len(KOM_OF) - 1


def now(p):
    return p.stays[-1][0]


def lives(p, home, day):
    """From this day on the person lives in this home. The events of a year are not simulated in the order of their dates, so a stay that would begin on or after this day never took place.
    Who dies in the year has a date before the others' moves are drawn: a child moves along until then and not after."""
    if p.died is not None and p.died < day:
        return
    while p.stays and p.stays[-1][1] >= day:
        p.stays.pop()
    p.stays.append((home, day))


def joins(k, parent, day):
    """A child goes to the other parent when one has died."""
    if now(k) != now(parent):
        lives(k, now(parent), day)
        if k.bop != day:
            KEPT.add((k.pnr, now(k)))


def share(p):
    """From here on there may be two families in this home."""
    SHARED.add(now(p))


# ---------- when all years are simulated ----------
class Home:
    __slots__ = ("nr", "kom", "stays", "first", "last", "key", "years", "owned", "values", "level", "tenure", "adults", "seller", "address")


class Address:
    __slots__ = ("kom", "key", "homes", "adr", "bopikom", "number", "flat", "owner", "use", "rooms", "area", "built")


T = {}                             # the table of homes, for the registers of owners that come later: homes, addresses, at (person -> [(home, first day, last day)])


def pick(weights, u):
    """The key a number u between 0 and 1 falls on, in the order of the keys."""
    total, acc = sum(weights.values()), 0.0
    for k in sorted(weights):
        acc += weights[k]
        if u * total < acc:
            return k
    return max(k for k in weights if weights[k] > 0)


def add_up(tables):
    out = Counter()
    for t in tables:
        out.update(t)
    return out


def collect(G):
    """Every home with its people, and the stays of every person with their last day (None while they last)."""
    homes, at, day = {}, {}, datetime.timedelta(days=1)
    for p in G.ALL:
        s = at[p.pnr] = [(h, a, b[1] - day) for (h, a), b in zip(p.stays, p.stays[1:])] + [(*p.stays[-1], p.died)]
        for h, a, b in s:
            homes.setdefault(h, []).append((p, a, b))
    out = {}
    for h, s in homes.items():
        o = out[h] = Home()
        o.nr, o.kom, o.stays, o.first = h, KOM_OF[h], s, min(a for _, a, _ in s)
        o.last = None if any(b is None for _, _, b in s) else max(b for _, _, b in s)
        o.key = (o.first, min(p.pnr for p, a, _ in s if a == o.first))       # nobody moves into two homes on one day, so no two homes have the same
        o.years = o.owned = 0
        o.values, o.level, o.tenure, o.adults, o.seller, o.address = {}, 0.0, "let", {}, None, None
    return out, at


def age_on(born, day):
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def on(stays, day):
    """The home of a person on a day."""
    k = bisect.bisect_right([a for _, a, _ in stays], day) - 1
    return stays[k][0]


def tenure(G, files, homes, at):
    """An owner's home, or let: the same for as long as the home lasts. Also how many grown-ups live there at the end of every year."""
    worth = [v[0] for v in G.SCHEMA["IND"][3] if G.in_file(v, G.Y0)].index("KOEJD")
    assert all([v[0] for v in G.SCHEMA["IND"][3] if G.in_file(v, y)].index("KOEJD") == worth for y in range(G.Y0, G.Y1 + 1))
    for y in range(G.Y0, G.Y1 + 1):
        has = {r[0]: r[worth] for r in files[f"IND{y}12"]}
        value, end = defaultdict(int), datetime.date(y, 12, 31)
        for r in files[f"BEF{y}12"]:
            if r[11] <= 2 and r[2] >= 18:
                h = homes[on(at[r[0]], end)]
                h.adults[y] = h.adults.get(y, 0) + 1
                value[h.nr] += has[r[0]]
        middle = median(v for v in value.values() if v > 0)
        for nr, v in value.items():
            h = homes[nr]
            h.years += 1
            if v > 0:
                h.owned += 1
                h.values[y] = math.log(v / middle)
    for h in homes.values():
        if h.years and 2 * h.owned >= h.years:
            h.tenure, h.level = "owner", median(h.values.values())


def takeovers(G, homes):
    """Which household follows which in an owner's home, day by day."""
    left, come = defaultdict(list), defaultdict(list)
    for h in homes.values():
        if h.tenure == "owner":
            if h.last is not None:
                left[h.kom].append(h)
            if h.first >= datetime.date(G.Y0, 1, 1) and any(a == h.first and age_on(p.born, a) >= 18 for p, a, _ in h.stays):          # nobody under 18 buys a home
                come[h.kom].append(h)
    for kom, buyers in come.items():
        sellers = sorted(left[kom], key=lambda h: (h.last, h.key))
        lasts, taken = [h.last for h in sellers], set()
        for b in sorted(buyers, key=lambda h: h.key):
            who = {id(p) for p, _, _ in b.stays}
            free = [h for h in sellers[bisect.bisect_left(lasts, b.first - datetime.timedelta(days=WINDOW)): bisect.bisect_left(lasts, b.first)]
                    if h.nr not in taken and not any(id(p) in who for p, _, _ in h.stays)]
            if free:
                b.seller = min(free, key=lambda h: (abs(h.level - b.level), h.key))
                taken.add(b.seller.nr)


def co_operatives(G, files, homes, u):
    """Which of the homes that are let belong to a co-operative; the same for as long as the home lasts."""
    lets = [h for h in homes.values() if h.tenure == "let" and h.adults]
    people = G.WHERE.S["G"]["pop"]
    for y in range(G.Y0, G.Y1 + 1):
        rows = files[f"BEF{y}12"]
        have, grown = Counter(r[4] for r in rows), sum(r[2] >= 18 for r in rows)
        t = K["coop_people"].get(str(y))
        share_ = t["with"] / t["all"] if t else K["coop_rows"][str(y)] / sum(sum(G.C["pop"][str(y + 1)][s][c][18:]) for s in ("1", "2") for c in "UGEF")
        w = {k: K["coop_families"][str(y)][k] / sum(people[str(y + 1)][k]) * n for k, n in have.items()}
        want = share_ * grown
        short = {k: want * x / sum(w.values()) for k, x in w.items()}
        ready = defaultdict(list)
        for h in lets:
            if y in h.adults:
                if h.tenure == "co-operative":
                    short[h.kom] -= h.adults[y]
                    want -= h.adults[y]
                elif y == min(h.adults):
                    ready[h.kom].append(h)
        for hs in ready.values():
            hs.sort(key=lambda h: (h.owned > 0, u(h.key, "co-operative").random()), reverse=True)     # taken from the end
        while True:
            k = max((k for k in ready if ready[k]), key=lambda k: (short[k], k), default=None)
            if k is None or short[k] <= 0 or want < ready[k][-1].adults[y] / 2:
                break
            h = ready[k].pop()
            h.tenure = "co-operative"
            short[k] -= h.adults[y]
            want -= h.adults[y]


def household(h, day):
    """The kind of household (as in BOL104), the number of people and the age of the oldest on a day."""
    here = [p for p, a, b in h.stays if a <= day and (b is None or b >= day)]
    age = lambda p: age_on(p.born, day)
    ids = {id(p) for p in here}
    young = [p for p in here if age(p) < 25 and any(q is not None and id(q) in ids for q in (p.mom, p.dad))]
    heads = [p for p in here if p not in young]
    oldest = max(map(age, here))
    kind = "B" if oldest < 18 else "M" if len(heads) > 2 else ("P" if len(heads) == 2 else "S") + ("1" if young else "0")
    return kind, len(here), oldest


def dwellings(G, homes, u):
    """The addresses, each with its homes in the order of time, and what a dwelling is like: drawn once, for the first household."""
    after_ = {h.seller.nr: h for h in homes.values() if h.seller is not None}
    out = []
    for h in sorted(homes.values(), key=lambda h: h.key):
        if h.seller is None:
            a = Address()
            a.kom, a.key, a.homes = h.kom, h.key, [h]
            while a.homes[-1].nr in after_:
                a.homes.append(after_[a.homes[-1].nr])
            for x in a.homes:
                x.address = a
            out.append(a)
    start = datetime.date(G.Y0 - 1, 12, 31)
    who = [household(a.homes[0], max(a.homes[0].first, start)) for a in out]
    everywhere = {(t, k): add_up(c.get(t, {}).get(k, {}) for c in K["use"].values()) for t in ("EJ", "LEJ") for k in ("S0", "S1", "P0", "P1", "B", "M")}
    owners = {k: add_up(c.get(k, {}) for c in K["owner"].values()) for k in CODE}

    def uses(a, kind):
        """The weight of every kind of house for an address, by municipality, tenure and household; for homes that are let without the co-operatives' part."""
        t, own = a.homes[0].tenure, K["owner"][a.kom]
        if t == "co-operative":
            return {k: o["41"] for k, o in own.items() if o.get("41")} or {k: o["41"] for k, o in owners.items() if o.get("41")}
        side = "EJ" if t == "owner" else "LEJ"
        w = K["use"][a.kom].get(side, {}).get(kind) or everywhere[side, kind] or everywhere[side, "S0"]
        if t == "let":
            w = {k: n * (1 - own.get(k, {}).get("41", 0) / max(sum(own.get(k, {}).values()), 1)) for k, n in w.items()}
        return w if sum(w.values()) > 0 else dict(everywhere[side, kind])
    # student hostels are for the young and institutions mostly for the old: BOL104 has no age, so its weight is changed by the age of the oldest
    bands = sorted(map(int, K["age"]["other"]))
    every = {b: sum(K["age"][k].get(str(b), 0) for k in K["age"]) for b in bands}
    lean = {}
    for code, g in (("150", "hostel"), ("160", "institution")):
        t = K["age"][g]
        lean[code] = {b: t.get(str(b), 0) / every[b] / (sum(t.values()) / sum(every.values())) for b in bands}
    band = lambda age: bands[bisect.bisect_right(bands, age) - 1]
    W = [uses(a, w[0]) for a, w in zip(out, who)]
    let = [k for k, a in enumerate(out) if a.homes[0].tenure == "let"]
    first = [k for k in let if min(out[k].homes[0].adults, default=None) == G.Y0]          # the homes of the first year: among them the kind keeps its published share
    chance = lambda k, code, c: c * lean[code][band(who[k][2])] * W[k].get(code, 0) / max(sum(W[k].values()) - W[k].get(code, 0) + c * lean[code][band(who[k][2])] * W[k].get(code, 0), 1e-9)
    for code in lean:
        c, want = 1.0, sum(W[k].get(code, 0) / sum(W[k].values()) for k in first)
        for _ in range(40):
            c *= want / max(sum(chance(k, code, c) for k in first), 1e-9)
        for k in let:
            if W[k].get(code):
                W[k][code] *= c * lean[code][band(who[k][2])]
    for a, (kind, size, oldest), w in zip(out, who, W):
        r = u(a.key, "dwelling")
        draws = [r.random() for _ in range(7)]                              # the same number of draws for every address
        t = a.homes[0].tenure
        a.use = pick(w, draws[0])
        o = {k: n for k, n in (K["owner"][a.kom].get(a.use) or owners[a.use]).items() if k != "41"} or {k: n for k, n in owners[a.use].items() if k != "41"}
        a.owner = "10" if t == "owner" else "41" if t == "co-operative" else pick(o, draws[1])
        inside(a, size, "EJ" if t == "owner" else a.owner, "lived in", a.homes[0].first.year, draws[2:])
    return out


def inside(a, size, owner, lived, latest, draws):
    """Rooms, size and year of construction."""
    table = K["rooms"][a.use]
    s = min(size, 7)
    while str(s) not in table:                                              # no such number of people in this kind of house
        s -= 1
    rooms, area = pick(table[str(s)], draws[0]).split("|")
    a.rooms = int(rooms) if rooms != "6" else 6 + int(draws[1] * (ROOMS_MOST - 5))
    lo, hi = AREA[area]
    a.area = lo + int(draws[2] * (hi - lo + 1))
    of = K["built"][lived][a.use]
    span = lambda p: (OLDEST, 1899) if p == "-1899" else tuple(map(int, p.split("-"))) if "-" in p else (int(p), int(p))
    t = {p: n for p, n in (of.get(owner) or add_up(of.values())).items() if span(p)[0] <= latest} or {"-1899": 1}
    lo, hi = span(pick(t, draws[3]))
    a.built = lo + int(draws[4] * (min(hi, latest) - lo + 1))


def numbers(G, files, addresses, empty, at, r):
    """ADRESSE_ID, BOPIKOM and the property numbers."""
    given = set(G._ids)                                                     # the numbers of people and families: an address never has the same
    for a in addresses:
        while True:
            a.adr = str(r.randrange(*G.FAM_RANGE))
            if a.adr not in given:
                break
        given.add(a.adr)
    by_kom = defaultdict(list)
    for a in addresses + empty:
        by_kom[a.kom].append(a)
    for kom in sorted(by_kom):
        L = by_kom[kom]
        for a, n in zip(L, r.sample(range(1, 3 * len(L) + 1000), len(L))):
            a.bopikom, a.number, a.flat = f"{n:06d}", None, "0"
    # an owner's home has the number most of its loans have; a number that two homes could have goes to the one with more of them
    loans, loan_numbers = Counter(), set()
    col = [v[0] for v in G.SCHEMA["REAL"][3]].index("EJDNR")
    homes = T["homes"]
    for name, rows in files.items():
        if name.startswith("REAL"):
            end = datetime.date(int(name[4:8]), 12, 31)
            for x in rows:
                loan_numbers.add(x[col])
                h = homes[on(at[x[0]], end)]
                if h.tenure == "owner":
                    loans[id(h.address), x[col]] += 1
    of = {id(a): a for a in addresses}
    used = set()
    for (i, n), c in sorted(loans.items(), key=lambda x: (-x[1], of[x[0][0]].key, x[0][1])):
        if of[i].number is None and n not in used:
            of[i].number = n
            used.add(n)

    def another(taken):
        while True:
            n = f"{r.randrange(10 ** 6, 10 ** 7)}"
            if n not in taken and n not in loan_numbers:
                taken.add(n)
                return n
    for kom in sorted(by_kom):
        taken = {a.number for a in by_kom[kom] if a.number}
        for a in by_kom[kom]:
            if a.number is None:
                a.number = another(taken)
            if a.homes and a.homes[0].tenure == "owner" and a.use == "140":
                a.flat, a.number = a.number, another(taken)


def nobody(G, homes, y, u):
    """The dwellings and holiday homes nobody is registered in, by the published number for every home lived in."""
    lived = Counter(h.kom for h in homes.values() if y in h.adults)
    out, acc, r = [], u((), "empty", y).random(), u((), "empty dwellings", y)
    for kom in sorted(K["empty"]):
        for use in sorted(K["empty"][kom]):
            for owner in sorted(K["empty"][kom][use]):
                before = acc
                acc += K["empty"][kom][use][owner] / K["occupied"][kom] * lived[kom]
                for _ in range(math.floor(acc) - math.floor(before)):
                    a = Address()
                    a.kom, a.use, a.owner, a.homes, a.key = kom, use, owner, [], None
                    inside(a, 0, owner, "empty", y, [r.random() for _ in range(5)])
                    out.append(a)
    return out


def after(G, files, rnd):
    """Append ADRESSE_ID to BEF and make BEFADR, BEFBOP, FLYT and BOL."""
    base = rnd.getrandbits(64)
    u = lambda key, *what: random.Random(":".join(map(str, (base, *key, *what))))    # a stream for each home and purpose, so that one home's draws do not depend on another's
    homes, at = collect(G)
    T.update(homes=homes, at=at)
    tenure(G, files, homes, at)
    takeovers(G, homes)
    co_operatives(G, files, homes, u)
    addresses = dwellings(G, homes, u)
    census = [y for y in range(G.Y0, G.Y1 + 1) if y <= K["last_census"]]
    empty = {y: nobody(G, homes, y, u) for y in census}
    numbers(G, files, addresses, [a for y in census for a in empty[y]], at, rnd)
    T.update(addresses=addresses)
    iso = lambda d: OPEN if d is None else d.isoformat()
    for y in range(G.Y0 - 1, G.Y1 + 1):
        end = datetime.date(y, 12, 31)
        for r in files[f"BEF{y}12"]:
            r.append(homes[on(at[r[0]], end)].address.adr)
    files[f"BEFADR{G.Y1 + 1}09"] = sorted([a.adr, iso(a.homes[0].first), iso(a.homes[-1].last), a.kom, a.bopikom] for a in addresses)
    files[f"BEFBOP{G.Y1}12"] = [[q, homes[h].address.adr, iso(a), iso(b)] for q in sorted(at) for h, a, b in at[q]]
    region = lambda k: G.C["kom"][k][2]
    moves = {y: [] for y in range(G.Y0, G.Y1 + 1)}
    for p in sorted(G.ALL, key=lambda p: p.pnr):
        for (h0, _, _), (h, d, _) in zip(at[p.pnr], at[p.pnr][1:]):
            if h != h0:
                k0, k = homes[h0].kom, homes[h].kom
                moves[d.year].append([p.pnr, iso(d), k, k0, region(k), region(k0), homes[h].address.adr, homes[h0].address.adr,
                                      d.year - p.born.year - ((d.month, d.day) < (p.born.month, p.born.day))])
    for y, rows in moves.items():
        files[f"FLYT{y}"] = rows
    for y in census:
        lived = {r[-1] for r in files[f"BEF{y}12"]}
        rows = []
        for a in addresses + empty[y]:
            if a.homes and a.adr not in lived:
                continue
            code = CODE[a.use]
            let = 2 if a.homes and a.homes[0].tenure == "owner" else 1 if a.homes else "" if code == 510 else 3
            rows.append([a.kom, a.bopikom, a.number, a.flat, let, OWNER[a.owner], code, {160: 4, 510: 5}.get(code, 1), a.rooms, a.area, a.area, a.built])
        files[f"BOL{y}12"] = sorted(rows)


def write(path):
    """The table of homes: a working file, not a download. A row is one household's stay in one dwelling."""
    iso = lambda d: "" if d is None else d.isoformat()
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("ADRESSE_ID,KOM,TENURE,FIRST_DAY,LAST_DAY,HOUSEHOLD,TAKEN_OVER_BY_NEXT,ENHEDSANVENDELSE,EJERFORHOLD,ROOMS,AREA,BUILT,EJENDOMSNUMMER,EJERLEJLIGHEDSNUMMER,LEVEL\n")
        for a in sorted(T["addresses"], key=lambda a: a.adr):
            for i, h in enumerate(a.homes):
                fh.write(",".join(map(str, (a.adr, a.kom, h.tenure, iso(h.first), iso(h.last), i + 1, int(i + 1 < len(a.homes)), CODE[a.use], OWNER[a.owner], a.rooms, a.area, a.built, a.number, a.flat, f"{h.level:.3f}"))) + "\n")


# ---------- what must hold ----------
def checks(G, files):
    """What must hold in the files; the run stops if one fails. Read from the finished rows, not from the table of homes, wherever the rows are enough."""
    for reg, years in (("BEFADR", (G.Y1 + 1,)), ("BEFBOP", (G.Y1,)), ("FLYT", (G.Y0, G.Y1)), ("BOL", (min(G.Y1, K["last_census"]),))):
        listed = {x[0]: x[2:4] for x in _DST[reg]["variables"]}               # our copy of the list has no years for the first variable of a register (ADRESSE_ID)
        for v, *_ in G.SCHEMA[reg][3]:
            first, last = listed[v]
            assert not first or all(int(first[:4]) <= y <= int(last[:4]) for y in years), f"{reg}: {v} has other years in Statistics Denmark's list"
    adr = {r[0]: r for r in files[f"BEFADR{G.Y1 + 1}09"]}
    stays, bop = defaultdict(list), files[f"BEFBOP{G.Y1}12"]
    day = lambda s: datetime.date.fromisoformat(s)
    assert len(adr) == len(files[f"BEFADR{G.Y1 + 1}09"]) and len({(r[3], r[4]) for r in adr.values()}) == len(adr), "BEFADR: an address twice, or a BOPIKOM twice in a municipality"
    assert not set(adr) & G._ids, "BEFADR: an address has the number of a person or a family"
    born, died = {p.pnr: p.born.isoformat() for p in G.ALL}, {p.pnr: p.died.isoformat() for p in G.ALL if p.died is not None}
    span = {}
    for q, a, d0, d1 in bop:
        stays[q].append((a, d0, d1))
        lo, hi = span.get(a, (d0, d1))
        span[a] = (min(lo, d0), max(hi, d1))
        assert born[q] <= d0 <= d1, f"BEFBOP: {q} lives somewhere before being born, or a stay ends before it begins"
    assert set(stays) == set(born) and span == {a: (r[1], r[2]) for a, r in adr.items()}, "BEFBOP: somebody lives nowhere, or the days of an address are not those of its people"
    for q, s in stays.items():
        assert all((day(b[1]) - day(a[2])).days == 1 for a, b in zip(s, s[1:])), f"BEFBOP: {q} has a gap or lives in two homes"
        assert s[-1][2] == died.get(q, OPEN), f"BEFBOP: the last stay of {q} does not end with death, or ends without it"
        assert s[0][1] == born[q] or s[0][1] <= f"{G.Y0 - 1}-12-31", f"BEFBOP: {q} appears without having been born"
    # BEF says the same home, day and municipality, every year
    late, shared, homes = 0, set(), T["homes"]
    known = {homes[h].address.adr for h in SHARED if h in homes}
    old = {(q, homes[h].address.adr) for q, h in KEPT if h in homes}
    for y in range(G.Y0 - 1, G.Y1 + 1):
        end, family, live = f"{y}-12-31", {}, defaultdict(set)
        for r in files[f"BEF{y}12"]:
            a, d0, d1 = next(s for s in reversed(stays[r[0]]) if s[1] <= end)
            assert r[26] == a and d1 >= end and adr[a][3] == r[4], f"BEF{y}12: {r[0]} lives elsewhere in BEFBOP or BEFADR"
            if r[6] != d0:
                assert (r[0], a) in old and r[6] < d0, f"BEF{y}12: BOP_VFRA of {r[0]} is not the day in BEFBOP"
                late += 1
            assert family.setdefault(r[9], a) == a, f"BEF{y}12: family {r[9]} has two addresses"
            live[a].add(r[9])
        two = {a for a, f in live.items() if len(f) > 1}
        assert two <= known, f"BEF{y}12: two families at an address where no couple was founded with parents and no child was left alone"
        shared |= two
    # moves
    n = Counter()
    for y in range(G.Y0, G.Y1 + 1):
        for q, d, k, k0, g, g0, a, a0, age in files[f"FLYT{y}"]:
            i = next(i for i, s in enumerate(stays[q]) if s[1] == d)
            assert i and stays[q][i][0] == a != a0 == stays[q][i - 1][0] and adr[a][3] == k and adr[a0][3] == k0 and d[:4] == str(y) and 0 <= age <= 125, f"FLYT{y}: a move that BEFBOP does not have"
            n[k == k0] += 1
    assert sum(n.values()) == sum(sum(a[0] != b[0] for a, b in zip(s, s[1:])) for s in stays.values()), "FLYT: a move is missing"
    # whose homes
    sold = 0
    for h in homes.values():
        assert h.tenure == "owner" or h.seller is None and h.address.homes == [h], "a home that is let has a second household"
        if h.seller is not None:
            gap = (h.first - h.seller.last).days
            assert h.seller.tenure == "owner" and h.seller.kom == h.kom and 1 <= gap <= WINDOW and not {p.pnr for p, _, _ in h.stays} & {p.pnr for p, _, _ in h.seller.stays}, "a home is taken over by the wrong household or at the wrong time"
            sold += 1
    # the census
    uses, key = set(CODE.values()), {(r[3], r[4]): a for a, r in adr.items()}
    for name in [f for f in files if f.startswith("BOL")]:
        y, rows, seen = int(name[3:7]), files[name], {}
        for r in rows:
            assert (r[0], r[1]) not in seen, f"{name}: a dwelling twice"
            seen[r[0], r[1]] = r
            assert r[6] in uses and r[5] in OWNER.values() and (r[7] == 5) == (r[6] == 510) and (r[7] == 4) == (r[6] == 160), f"{name}: a code that does not exist, or a type that does not fit the use"
            assert r[4] != 2 or r[5] == 10, f"{name}: an owner's home that belongs to somebody else"
            assert (r[3] == "0") == (not (r[4] == 2 and r[6] == 140)), f"{name}: a flat that is owned without a number of its own, or another dwelling with one"
            assert 1 <= r[8] <= ROOMS_MOST and 20 <= r[9] == r[10] <= 250 and OLDEST <= r[11] <= y, f"{name}: rooms, size or year of construction out of bounds"
        for k in {r[0] for r in rows}:
            of = [x for r in rows if r[0] == k for x in (r[2], r[3]) if x != "0"]
            assert len(of) == len(set(of)), f"{name}: a property number twice in municipality {k}"
        lived = {r[26] for r in files[f"BEF{y}12"]}
        assert {key[k] for k in seen if k in key} == lived, f"{name}: a home somebody lives in is missing, or one is there that nobody lives in"
        for k, r in seen.items():
            assert (r[4] in (1, 2)) == (k in key), f"{name}: a dwelling nobody lives in is marked as let or used by its owner, or the other way round"
        moved_in = {a: min(d0 for q in who for x, d0, _ in stays[q] if x == a) for a, who in by_address(files[f"BEF{y}12"]).items()}
        assert all(seen[adr[a][3], adr[a][4]][11] <= int(d[:4]) for a, d in moved_in.items()), f"{name}: a house younger than its inhabitants' stay"
    owners = sum(h.tenure == "owner" and h.last is not None for h in homes.values())
    print(f"   homes: {len(adr):,} addresses, {len(bop):,} stays, {sum(n.values()):,} moves ({n[True]:,} inside a municipality); {len(shared):,} addresses with two families in some year; "
          f"{late:,} rows of BEF with an older day than BEFBOP; {owners:,} owner homes left, {sold:,} taken over")


def by_address(rows):
    out = defaultdict(list)
    for r in rows:
        out[r[26]].append(r[0])
    return out
