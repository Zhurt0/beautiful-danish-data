"""The passenger cars of private people: DMRB 2008 to 2025 (the cars and their owners on 31 December) and FORMBIL 2008 to 2018 (what a family's cars are worth).

Drawn for the people of BEF with random numbers of its own, so the files of the other registers stay exactly as they were. **A car means nothing here and follows nothing:** the draw reads sex, age and
the municipality a person has in the first file, never a wage, a job, a partner, a birth, an illness or a move. So couples have too few cars and single people too many, and
parents do not buy one.

Published (fetch_cars.py has the tables, the addresses and the terms; the numbers are in cars.json): how many people of a sex and age have a car (2014 to 2019; the years before and after move with
the share of families that have a private car) and the quartiles of its value (2014 to 2018, before that 2014); private cars per owner; how many new and used cars households buy in a year (used ones from
2011, before that the same per car); the age of cars for private use; the fuel by age of the car (from the end of 2010; older years take it for the same year of registration).
STYLISED, set by hand:
- Who has a car: a number fixed for life and the municipality (BY_MUNICIPALITY). An owner stays one while the published number of the age group has room.
- A second car: people with a number fixed for life below the share that makes the number of cars right. Nobody has three.
- Which cars are sold: first those of an age of which there are more than published, by chance among them; then any. A used car is one that somebody else sold this year, if there is one
  of the age wanted; the others come from outside with a new number.
- The day of a purchase, the day of the first registration in its year, the age of cars of more than 24 years (OLD_CARS), how long the cars of 2008 had been owned.
- The value: a person's place between the published quartiles is fixed for life, so the value of a car falls with the age of its owner's group, not as a car ages. It does not follow the car.
Not here, although in the real register: cars of firms, leased cars, vans, trailers, motorcycles (the real files have 4 to 5 million rows; passenger cars in households are about half of them), and some 130 other columns, among them E_GYLDIGTIL (how a purchase without an end is written is not documented) and STANDARDPRISDKK (only for
registrations from June 2012, and no published price was found). KOERETOEJART (1, passenger car) and EJERSEKTOR (CPR, a private person) hold one value each. **In the real files, first keep KOERETOEJART 1 and EJERSEKTOR CPR.**
Not verified: that FORMBIL has one row per family; the type and the form of the real KOERETOEJ_ID; whether DRIVKRAFTTYPE is text."""
import csv, datetime, json, math, os, random
from collections import Counter, defaultdict
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "cars.json"), encoding="utf-8"))
_LIST = {reg: {v[0]: v for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("DMRB", "FORMBIL")}
FIRST, LAST = K["years"]
VALUES = 2018                    # the last FORMBIL
KNOWN = min(map(int, K["owners"])), max(map(int, K["owners"]))
AGES = K["ages_from"]
ND = NormalDist()
date, days = datetime.date, datetime.timedelta

# ---------- what is set by hand (STYLISED) ----------
BY_MUNICIPALITY = 0.9            # the municipality's share of families with a car, as a normal score, times this, against a number of a person's own with sd 1
OLD_CARS = 6                     # years above 24, on average (at most 30)
MOST = 0.98                      # of an age group
WIDEST = 2.5                     # a person's place among the values: a normal score, cut off here
LEAST_VALUE = 1500               # kroner, the lowest quartile in the table
FUEL = ("1", "2", "4", "10")     # petrol, diesel, electricity, plug-in hybrid on petrol: BIL21 has one group for the plug-in hybrids, so 11 (on diesel) does not occur

lab = lambda reg, v: _LIST[reg][v][1]
SCHEMA = {
    "DMRB": ("Motorkøretøjer bestand",
             "Passenger cars owned by private people on 31 December, one row per car. One file per year. The real file has the vehicles of firms, vans, trailers and motorcycles too: there, keep KOERETOEJART 1 and EJERSEKTOR CPR first, which changes nothing here",
             "DMRB2008 ... DMRB2025", [
        ("KOERETOEJ_ID", lab("DMRB", "KOERETOEJ_ID"), "Number of the car, kept for life, also with a new owner. Made up: 99 and ten digits, as text. Not verified: the type and the form of the real numbers."),
        ("EJER_PNR", lab("DMRB", "EJER_PNR"), "The owner, in BEF of the same year and 18 or older. How many people of a sex and age have a car is published; who is STYLISED: no partner, child, wage or job plays a part."),
        ("E_GYLDIGFRA", "Tidspunktet, hvor ejerforholdet blev etableret", "The day this owner bought the car. Equal to FOERSTEREGISTRERINGDATO for a car bought new, as in published code (crawley2023 reads it so). STYLISED: the day."),
        ("FOERSTEREGISTRERINGDATO", lab("DMRB", "FOERSTEREGISTRERINGDATO"), "First registration. The age of the cars follows the published table; the day in the year is STYLISED."),
        ("DRIVKRAFTTYPE", lab("DMRB", "DRIVKRAFTTYPE"), "1 petrol, 2 diesel, 4 electricity, 10 plug-in hybrid on petrol, by the age of the car and year as published. 11 (plug-in hybrid on diesel) is not here, because the table has one group for both. Text."),
        ("KOERETOEJART", lab("DMRB", "KOERETOEJART"), "Kind of vehicle: 1 passenger car. There is one value here, so it cannot be analysed, but keep it in your code. The real register also has 2 large passenger car, 3 van, 4 lorry, 5 trailer, 7 motorcycle, 8 tractor, 10 caravan, 16 and 17 mopeds and other kinds (0 to 17, 91 to 96)."),
        ("EJERSEKTOR", lab("DMRB", "EJERSEKTOR"), "Sector of the owner: CPR, a private household. There is one value here, so it cannot be analysed, but keep it in your code. The real register also has CVR, a business. Text."),
    ]),
    "FORMBIL": ("Formue og gæld Formue biler",
                "What the cars of a family are worth: one row per family with a car in DMRB. One file per year, 2008 to 2018, the last year of the real register",
                "FORMBIL2008 ... FORMBIL2018", [
        ("FAMILIE_ID", lab("FORMBIL", "FAMILIE_ID"), "The family, as in BEF of the same year. That the real file has one row per family is not verified."),
        ("VEJLEDENDE_SALGSPRIS", lab("FORMBIL", "VEJLEDENDE_SALGSPRIS"), "Whole kroner, summed over the owners in the family. For each owner the published quartiles by sex and age; a person's place between them is fixed for life (STYLISED). Before 2014 the values of 2014. It does not follow the car's age in DMRB, so a car does not lose value from year to year."),
    ]),
}
TEXT = {"KOERETOEJ_ID", "EJER_PNR", "DRIVKRAFTTYPE", "EJERSEKTOR"}
DATES = {"E_GYLDIGFRA", "FOERSTEREGISTRERINGDATO"}
COLS = {reg: [v[0] for v in s[3]] for reg, s in SCHEMA.items()}


class Car:
    __slots__ = ("no", "reg", "fuel", "since")

    def __init__(self, no, reg, fuel, since):
        self.no, self.reg, self.fuel, self.since = no, reg, fuel, since


def pick(weights, u):
    """The place at the share u of the running sum of the weights."""
    x, last = u * sum(weights), 0
    for i, w in enumerate(weights):
        if w > 0:
            last = i
            if x < w:
                return i
            x -= w
    return last


class Cars:
    def __init__(self, G, files, big, rnd):
        self.G, self.files, self.big, self.base = G, files, big, rnd.getrandbits(64)
        self.place, self.born, self.used_numbers, self.count = {}, {}, set(), Counter()
        for y in range(G.Y0 - 1, G.Y1 + 1):
            for r in files[f"BEF{y}12"]:
                if r[0] not in self.place:
                    self.place[r[0]], self.born[r[0]] = f"{int(r[4]):03d}", date.fromisoformat(r[1])
        score = {k: ND.inv_cdf(min(0.98, max(0.02, v))) for k, v in K["municipality"].items()}
        mean = sum(score.values()) / len(score)
        self.lean, self.second, self.worth = {}, {}, {}
        for q in sorted(self.place):
            r = self.rng(q)
            self.lean[q] = r.gauss(0, 1) + BY_MUNICIPALITY * (score.get(self.place[q], mean) - mean)
            self.second[q], self.worth[q] = r.random(), max(-WIDEST, min(WIDEST, r.gauss(0, 1)))
        r = self.rng("round")
        self.extra = {(s, a): r.random() for s in "12" for a in range(len(AGES))}
        self.having = {}                            # person -> their cars
        fam = K["families"]
        own = {y: sum(c[1] for s in K["owners"][str(y)].values() for c in s) for y in range(KNOWN[0], KNOWN[1] + 1)}
        both = [y for y in K["in_households"] if int(y) <= KNOWN[1]]
        level = sum(K["in_households"][y] / fam[y][2] for y in both) / len(both)       # BIL82 counts a few more cars than are in households
        self.move, self.cars, self.per_owner = {}, {}, {}
        for y in range(FIRST, LAST + 1):
            z = min(max(y, KNOWN[0]), KNOWN[1])
            self.move[y] = fam[str(y)][1] / fam[str(y)][0] / (fam[str(z)][1] / fam[str(z)][0])
            self.cars[y] = K["in_households"].get(str(y)) or level * fam[str(y)][2]
            self.per_owner[y] = self.cars[y] / (own[z] * self.move[y] * self.adults(y) / self.adults(z))
        first = min(map(int, K["used"]))
        for y in range(FIRST, first):               # the table of used cars starts later
            K["used"][str(y)] = K["used"][str(first)] / self.cars[first] * self.cars[y]

    def adults(self, y):
        pop = self.G.C["pop"][str(y + 1)]
        return sum(sum(v[18:]) for s in pop.values() for v in s.values())

    def rng(self, *what):
        return random.Random(":".join(map(str, (self.base, *what))))

    def number(self, r):
        while True:
            n = f"99{r.randrange(10 ** 10):010d}"
            if n not in self.used_numbers:
                self.used_numbers.add(n)
                return n

    def owners(self, y):
        """The people with a car: the published share of each sex and age group; those with one last year first, then the leaning."""
        z = str(min(max(y, KNOWN[0]), KNOWN[1]))
        cells = defaultdict(list)
        for r in self.files[f"BEF{y}12"]:
            if r[2] >= 18:
                cells[str(r[3]), sum(r[2] >= a for a in AGES[1:])].append(r[0])
        out = {}
        for (s, a), who in sorted(cells.items()):
            people, have = K["owners"][z][s][a][:2]
            n = int(min(MOST, have / people * self.move[y]) * len(who) + self.extra[s, a])
            for q in sorted(who, key=lambda q: (q not in self.having, -self.lean[q], q))[:n]:
                out[q] = 1 + (self.second[q] < self.per_owner[y] - 1)
        return out

    def day(self, r, a, b):
        return a + days(r.randrange((b - a).days + 1))

    def grown(self, q):
        """The 18th birthday."""
        b = self.born[q]
        return date(b.year + 18, 3, 1) if (b.month, b.day) == (2, 29) else date(b.year + 18, b.month, b.day)

    def fuel(self, r, y, year):
        t = max(y, min(map(int, K["fuel"])))
        return FUEL[pick(K["fuel"][str(t)][min(24, t - year)], r.random())]

    def year(self, y):
        r, want = self.rng("year", y), self.owners(y)
        people = len(self.files[f"BEF{y}12"])
        scale = people / sum(sum(v) for s in self.G.C["pop"][str(y + 1)].values() for v in s.values())
        end = date(y, 12, 31)
        # cars nobody keeps: of people who are gone, no longer have one, or no longer have two
        sold = []
        kept = []                                   # (person, car)
        for q in sorted(self.having):
            keep = want.get(q, 0)
            kept += [(q, c) for c in self.having[q][:keep]]
            sold += [(q, c) for c in self.having[q][keep:]]
        total = sum(want.values())
        new = min(total, round(K["new"][str(y)] * scale))
        # how many cars of each age there should be: the new ones, and the published ages for the rest
        ages = [0] + K["age"][str(y)][1:]
        goal = [new] + [(total - new) * v / sum(ages) for v in ages[1:]]
        old = lambda c: min(24, y - c.reg.year)
        if y > FIRST:
            buy = round((K["new"][str(y)] + K["used"][str(y)]) * scale)
            change = max(0, buy - (total - len(kept)))
            by_age = defaultdict(list)
            for i, (q, c) in enumerate(kept):
                by_age[old(c)].append(i)
            too_many = []
            for a, l in sorted(by_age.items()):
                r.shuffle(l)
                too_many += l[:max(0, len(l) - round(goal[a]))]
            r.shuffle(too_many)
            out = set(too_many[:change])
            if len(out) < change:
                rest = [i for i in range(len(kept)) if i not in out]
                out.update(r.sample(rest, min(len(rest), change - len(out))))
            sold += [kept[i] for i in sorted(out)]
            kept = [x for i, x in enumerate(kept) if i not in out]
        having = defaultdict(list)
        for q, c in kept:
            having[q].append(c)
        # the buyers, in a random order; the first of them buy new cars, the others the ages that are missing
        buyers = [q for q in sorted(want) for _ in range(want[q] - len(having.get(q, ())))]
        r.shuffle(buyers)
        there = Counter(old(c) for _, c in kept)
        lacks = [0] + [max(0.0, goal[a] - there[a]) for a in range(1, 25)]
        market = defaultdict(list)
        for q, c in sold:
            market[old(c)].append((q, c))
        for l in market.values():
            r.shuffle(l)
        hold = min(0.9, K["used"][str(y)] / (self.cars[y] - K["new"][str(y)]))      # the share of the cars that are not new that were bought in the year
        for k, q in enumerate(buyers):
            grown = max(self.grown(q), date(y - 60, 1, 1))
            if k < new:
                d = self.day(r, max(grown, date(y, 1, 1)), end)
                having[q].append(Car(self.number(r), d, self.fuel(r, y, y), d))
                self.count["new"] += 1
                continue
            a = pick(lacks if sum(lacks) > 0.5 else goal[:1] and [0] + goal[1:], r.random())
            lacks[a] = max(0.0, lacks[a] - 1)
            i = next((i for i, (p, _) in enumerate(market[a]) if p != q), None) if y > FIRST else None
            if i is not None:                       # from somebody else here
                _, c = market[a].pop(i)
                self.count["from somebody here"] += 1
                having[q].append(Car(c.no, c.reg, c.fuel, self.day(r, max(grown, c.reg, date(y, 1, 1)), end)))
                continue
            c = y - a - (min(30, int(r.expovariate(1 / OLD_CARS))) if a == 24 else 0)
            reg, since = self.day(r, date(c, 1, 1), date(c, 12, 31)), None
            if y == FIRST:                          # how long it has been owned: a year at a time, back to when it was new
                back = y
                while back > c and r.random() > hold:
                    back -= 1
                since = reg if back == c else self.day(r, date(back, 1, 1), date(back, 12, 31))
                if since < grown:
                    since = self.day(r, max(grown, reg), end)
            else:
                since = self.day(r, max(grown, date(y, 1, 1)), end)
            having[q].append(Car(self.number(r), reg, self.fuel(r, y, c), since))
        self.having = dict(having)
        self.count["owners"] += len(want)
        self.count["cars"] += total
        return having

    def write(self, name, rows):
        reg = name[:-4]
        with open(os.path.join(self.G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(COLS[reg])
            w.writerows(rows)
        self.big[name] = len(rows)

    def run(self):
        for y in range(FIRST, LAST + 1):
            having = self.year(y)
            self.write(f"DMRB{y}", sorted([c.no, q, c.since.isoformat(), c.reg.isoformat(), c.fuel, 1, "CPR"] for q, l in having.items() for c in l))
            if y <= VALUES:
                z, value = str(max(y, KNOWN[0])), Counter()
                for r in self.files[f"BEF{y}12"]:
                    if r[0] in having:
                        _, _, low, middle, high = K["owners"][z][str(r[3])][sum(r[2] >= a for a in AGES[1:])]
                        u = self.worth[r[0]]
                        step = math.log(middle / low) if u < 0 else math.log(high / middle)
                        value[r[9]] += max(LEAST_VALUE, round(middle * math.exp(u / ND.inv_cdf(0.75) * step)))
                self.write(f"FORMBIL{y}", [[f, v] for f, v in sorted(value.items())])


def after(G, files, big, rnd):
    """The register, made once BEF is there."""
    t = Cars(G, files, big, rnd)
    t.run()
    print("   cars:", "; ".join(f"{k} {v:,}" for k, v in sorted(t.count.items())), flush=True)


def checks(G, files, big):
    """What must hold in the files, read back from disk. The run stops if one fails."""
    want = [f"DMRB{y}" for y in range(FIRST, LAST + 1)] + [f"FORMBIL{y}" for y in range(FIRST, VALUES + 1)]
    assert sorted(n for n in big if n.startswith(("DMRB", "FORMBIL"))) == want, "cars: a file is missing or too many"
    assert all(v in _LIST[reg] for reg in SCHEMA for v in COLS[reg]), "cars: a name that is not in Statistics Denmark's list"
    seen, before = {}, {}
    for y in range(FIRST, LAST + 1):
        name, end = f"DMRB{y}", f"{y}-12-31"
        bef = {r[0]: r for r in files[f"BEF{y}12"]}
        now, families = {}, set()
        with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            assert next(rd) == COLS["DMRB"], f"{name}: columns"
            for no, q, since, reg, fuel, *_ in rd:
                assert no not in now, f"{name}: {no}: twice"
                assert q in bef and bef[q][2] >= 18, f"{name}: {no}: an owner who is not in BEF, or under 18"
                assert reg <= since <= end, f"{name}: {no}: dates"
                born = bef[q][1]
                assert (int(since[:4]) - int(born[:4]), since[5:]) >= (18, born[5:]), f"{name}: {no}: bought before the owner was 18"
                assert seen.setdefault(no, (reg, fuel)) == (reg, fuel) and fuel in FUEL, f"{name}: {no}: another first registration or fuel than before"
                if y > FIRST:
                    assert before[no] == (q, since) if no in before and before[no][0] == q else since[:4] == str(y), f"{name}: {no}: day of purchase"
                now[no] = q, since
                families.add(str(bef[q][9]))
        assert len(now) == big[name] and now, f"{name}: rows"
        before = now
        if y <= VALUES:
            with open(os.path.join(G.OUT, f"FORMBIL{y}.csv"), encoding="utf-8", newline="") as fh:
                rd = csv.reader(fh)
                assert next(rd) == COLS["FORMBIL"], f"FORMBIL{y}: columns"
                rows = [(f, int(v)) for f, v in rd]
            assert {f for f, _ in rows} == families and len(rows) == len(families) == big[f"FORMBIL{y}"] and min(v for _, v in rows) >= LEAST_VALUE, f"FORMBIL{y}: not the families with a car"
