"""Trade in goods over the border by firm, for the firms of FIRM: UHDI 2008 and 2009, UH_VARER 2010 to 2024.

UHDI has a row per firm, direction, good and country in the year; UH_VARER, which replaced it (Statistics Denmark closed UHDI on 7 April 2025), the same by month.
Everything is drawn for firms that are already there, with random numbers of its own, so the files of the other registers stay exactly as they
were. **Trade means nothing for pay here:** the draw reads a firm's industry, its full-time employees and its turnover, never a wage, and
nobody's job or pay reads the trade. Goods, countries and values follow the national totals, so a change in world demand moves a firm's exports only through
those, and never its wages. In a build without the planted effect FIRM has other firms, so these files differ too; no difference comes from a wage.

Published (fetch_trade.py has the tables, the addresses and the terms; the numbers are in trade.json):
- how many firms import and export, and for how much on average, by industry and size: the published number over 57, the people of Denmark for each person here.
  2010 to 2018 counts legal units, 2019 to 2022 enterprises; 2008 and 2009 have the shares of 2010, and 2023 and 2024 those of 2022, moved with the total of the year;
- how many countries a trader trades with (the mean of 2010 to 2022, because the published numbers jump between years);
- what kinds of goods an industry trades (2023 to 2025, for all years), which goods and countries there are inside a kind, and the kilograms and second units per krone. A fifth of the kinds are secret; fetch_trade.py says what stands for them (never 0);
- which goods an industry makes: Commission Regulation (EU) 2015/1711 (trade.json, made_by; coal, oil and gas by hand);
- 26 lines for a trader in a year and 4.1 months for a line: the rows of the real files of 2009.
STYLISED, set by hand:
- Who trades. A leaning that stays for life, stronger for firms with a larger turnover. The size of a firm is its mean over all years, so a firm does not start
  to trade because it has just grown. Exporters are taken among importers first. A trader goes on until it closes or the published number of its cell falls.
- How a cell's value is shared: by turnover, times a factor that stays with the firm (SPREAD). Exports are at most MOST_EXPORT of a firm's turnover and imports MOST_IMPORT, most firms' own
  ceiling is lower (CEILING); what does not fit is not there, so exports are too small (check_trade.py prints how much).
- Which goods: the first by the industry's kinds, the others mostly from the same chapter of the nomenclature (SAME_CHAPTER). **What a manufacturer exports is with the chance OWN_GOODS a good that its industry makes**: its class (four digits)
  if that makes any of the kind or chapter, else its group, else its division; the rest is bought and sold again. A firm keeps its goods and
  countries; a code that is abolished gives way to the next on the firm's list.
- How a firm's value is spread over goods, countries and months, and a price of the firm's own for each good (PRICE).
Not here, although in the real files: 13 per cent of the trade in 2015 belongs to firms of no known size and is left out; the real files give trade
without a firm to STATISTIKKODE O (estimates, SE number 12852150) and I (buyers without a VAT number, 09999981). STATISTIKKODE is here with one value,
A. ENHEDSKODETEKST, LANDETEKST and VARETEKST (no list of their contents) and the ten other variables of UH_VARER without a published distribution are left out too.
Not verified: whether the unit code of goods without a second unit is written 0 or 00; the form of UHV_LAND and PERIODE_NUMMER; whether imports from outside
the EU keep ten-digit codes in VARE (here always eight). Real files have two to eleven times as many rows as these for the same trade, because a line there is
a line of a declaration, and how lines are merged changed in 2011, 2015 and 2018."""
import csv, json, math, os, random
from bisect import bisect_right
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(HERE, "trade.json"), encoding="utf-8"))
_LIST = {reg: {v[0]: v for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("UHDI", "UH_VARER")}
FIRST, LAST = T["years"]
MONTHLY = 2010                    # UH_VARER from this year, UHDI before

# ---------- what is set by hand (STYLISED) ----------
SPREAD = 1.0                      # sd of the logarithm of a firm's own factor on its value
MOST_EXPORT, MOST_IMPORT = 0.95, 0.9
CEILING = 0.5                     # a firm's own ceiling lies evenly between this part of those and the whole, fixed for life
BY_SIZE = 1.0                     # the leaning to trade grows with turnover to this power
RANK_NOISE = 0.8                  # how loosely the number of countries follows the value traded (sd, against the logarithm of the value)
MANY = (12, 60)                   # firms with 20 countries or more: 20 plus an exponential with this mean, at most this many
LINES_SPREAD = 0.6                # sd of the logarithm of a firm's lines per country
SAME_CHAPTER = 0.7
OWN_GOODS = 0.85                  # near 1 less the published share of goods bought and sold again in manufacturers' turnover (13 per cent in 2015, StatBank OMS6)
GOOD_SPREAD, PAIR_SPREAD, YEAR_SPREAD, MONTH_SPREAD = 1.2, 0.7, 0.35, 0.4      # sd of the logarithm of the weights of goods, of countries of a good, of a year, of a month
COUNTRY_POWER = 0.7               # a country's weight inside a firm's good: its published share to this power
PRICE = 0.3                       # sd of the logarithm of a firm's own kilograms per krone of a good
LEAST_LINE, LEAST_MONTH = 2000, 500      # kroner: a firm has no more lines than its value has of these, a line no more months
# firms by division of DB07 -> the industries of TEC02DK, which are those of DB25. Trade in and repair of vehicles (45) is spread over wholesale and retail there, and gets retail
def goods_industry(division):
    d = int(division)
    return (f"C{d}" if 10 <= d <= 33 else "AB" if d < 10 else "DE" if d < 41 else "F" if d < 45 else "G46" if d == 46 else "G47" if d < 48 else "H" if d < 54 else "J" if 58 <= d <= 60
            else "K" if 61 <= d <= 63 else "L" if 64 <= d <= 66 else "N" if 69 <= d <= 75 else "O" if 77 <= d <= 82 else "I_M_P-V")


SECTIONS = list(T["traders"]["2010"]["1"])
SIZES = (10, 50, 250)             # full-time employees: 0-9, 10-49, 50-249, 250 and more, as in DKTEC1
# members of the European Union since 2008, for the VAT returns: Croatia joined on 1 July 2013; the United Kingdom was in the single market to the end of 2020 (Northern Ireland, XI, still is for goods)
EU27 = set("AT BE BG CY CZ DE EE ES FI FR GR HU IE IT LT LU LV MT NL PL PT RO SE SI SK XI".split())
in_eu = lambda land, y, m: land in EU27 or (land == "GB" and y <= 2020) or (land == "HR" and (y, m) >= (2013, 7))


def lab(reg, v):
    t = _LIST[reg][v][1]
    return t if not t.lower().startswith("ingen label") else "Ingen label"


_SAME = {
    "CVRNR": "Number of the firm, as in FIRM. Text.",
    "SENR": "SE number (the number for VAT). STYLISED: equal to CVRNR, one for each firm. Real firms can have several.",
    "IE": "1 import, 2 export. Text.",
    "VARE": "Good: code of the Combined Nomenclature with eight digits, valid and traded in that year. Text; the first six digits are the code of the Harmonized System.",
    "VRD": "Value in whole kroner. A firm's imports or exports add up to its share of the published value for its industry and size. STYLISED: which firm, and how much of it is which good, country and month.",
    "VGT": "Net weight in whole kilograms, at least 1: VRD by the published kilograms per krone of the good, year and country (KN8Y), times a factor of the firm's own (STYLISED).",
    "MGD": "Quantity in the good's second unit (pieces, litres ...), at least 1, by the published units per krone. Empty for goods without a second unit.",
    "STATISTIKKODE": "A, ordinary statistics: the firm's own report. There is one value here, so it cannot be analysed. The real register also has O, estimates for trade that is missing, put on a number of Statistics Denmark, and I, firms that are not registered for VAT. Text.",
    "ENHEDSKODE": "0 for goods without a second unit, as documented. Empty for the others: Statistics Denmark has not published the codes of the units. Text; whether it is written 0 or 00 is not verified.",
}
_v = lambda reg, *names: [(n, lab(reg, n), _SAME[n]) for n in names]
SCHEMA = {
    "UHDI": ("Udenrigshandel med varer, årlig",
             "Foreign trade in goods: one row per firm, direction, good and country in the year. One file per year; from 2010 the register is UH_VARER. Older code also reads uhdi2010 and on: tools/uhdi_from_uh_varer.do writes them",
             "UHDI2008, UHDI2009", _v("UHDI", "CVRNR", "SENR", "IE", "VARE", "VRD", "VGT", "MGD", "ENHEDSKODE") + [("LAND", lab("UHDI", "LAND"), "Country of origin or destination, two letters (DE, SE, GB ...). Text.")] + _v("UHDI", "STATISTIKKODE")),
    "UH_VARER": ("Udenrigshandel med varer",
                 "Foreign trade in goods: one row per firm, direction, good, country and month. One file per year. Firms are in FIRM of the year; FIRM ends in 2022, so 2023 and 2024 have firms of FIRM2022 that still have a job in IDAN",
                 "UH_VARER2010 ... UH_VARER2024", _v("UH_VARER", "CVRNR", "SENR", "IE", "VARE", "VRD", "VGT", "MGD", "ENHEDSKODE") + [
                     ("UHV_LAND", lab("UH_VARER", "UHV_LAND"), "Country of origin or destination, two letters. Text. LAND in UHDI."),
                     ("PERIODE_NUMMER", lab("UH_VARER", "PERIODE_NUMMER"), "Month, 1 to 12. That it is the number of the month is not verified.")] + _v("UH_VARER", "STATISTIKKODE")),
}
TEXT = {"SENR", "IE", "VARE", "ENHEDSKODE", "LAND", "UHV_LAND", "STATISTIKKODE"}
COLS = {reg: [v[0] for v in s[3]] for reg, s in SCHEMA.items()}
FILES = [f"UHDI{y}" for y in range(FIRST, MONTHLY)] + [f"UH_VARER{y}" for y in range(MONTHLY, LAST + 1)]
name_of = lambda y: f"UHDI{y}" if y < MONTHLY else f"UH_VARER{y}"


def published(y, d):
    """{(section, size class): (number of traders, millions of kroner of one)} for the year: 2010 before it and 2022 after it, the value moved with the total of all trade."""
    t = str(min(max(y, 2010), 2022))
    move = T["total"][str(y)][d] / T["total"][t][d] if t != str(y) else 1
    return {(s, z): (n, v * move) for s, row in T["traders"][t][d].items() for z, (n, v) in enumerate(row)}


def section(branche):
    """The industries of DKTEC1: letters of DB07, trade by division, everything else OTH."""
    d = int(branche) // 10000
    s = "A" if 1 <= d <= 3 else "B" if 6 <= d <= 9 else "C" if 10 <= d <= 33 else "D" if d == 35 else "E" if 36 <= d <= 39 else "F" if 41 <= d <= 43 else str(d) if 45 <= d <= 47 else "H" if 49 <= d <= 53 else \
        "J" if 58 <= d <= 63 else "K" if 64 <= d <= 66 else "L" if d == 68 else "M" if 69 <= d <= 75 else "N" if 77 <= d <= 82 else "OTH"
    assert s in SECTIONS
    return s


partner_group = lambda s: "B-E" if s in "BCDE" else "G" if s in ("45", "46", "47") else "OTH"
size_class = lambda fte: sum(fte >= z for z in SIZES)


def split(total, weights):
    """Whole numbers in proportion to the weights that add up to the total (largest remainders)."""
    s = sum(weights)
    raw = [total * w / s for w in weights]
    out = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: (out[i] - raw[i], i))[:total - sum(out)]:
        out[i] += 1
    return out


class Firm:
    __slots__ = ("cvr", "oms", "branche", "section", "size", "mean", "years")

    def __init__(self, cvr, rows):                         # rows: {year: row of FIRM}
        self.cvr, self.oms = cvr, {y: r[5] for y, r in rows.items()}
        seen = Counter(r[11] for r in rows.values())
        self.branche = min(seen, key=lambda b: (-seen[b], b))        # the industry it has been in for most years
        self.section, self.size = section(self.branche), size_class(sum(float(r[3]) for r in rows.values()) / len(rows))
        self.mean, self.years = max(1, sum(self.oms.values()) / len(rows)), set(rows)


class Trade:
    """All years: who trades, how much, and the lines; monthly[year][firm][(direction, month)] = [kroner with the EU, kroner with other countries] is kept for the VAT returns."""

    def __init__(self, G, files, big, rnd):
        self.G, self.big, self.base = G, big, rnd.getrandbits(64)
        firm = {y: {r[0]: r for r in files[f"FIRM{y}"]} for y in range(FIRST, LAST + 1) if f"FIRM{y}" in files}
        self.last_firm = max(firm)
        by = defaultdict(dict)
        for y, d in firm.items():
            for c, r in d.items():
                by[c][y] = r
        self.firms = {c: Firm(c, by[c]) for c in sorted(by)}
        for y in range(self.last_firm + 1, LAST + 1):        # FIRM has ended: the firms of its last year that still have a job, with their last turnover
            alive = {r[2] for r in files[f"IDAN{y}"]}
            for c, f in self.firms.items():
                if self.last_firm in f.years and c in alive:
                    f.years.add(y)
                    f.oms[y] = f.oms[self.last_firm]
        people = {y: len(files[f"BEF{y}12"]) for y in range(FIRST, LAST + 1)}
        self.scale = {y: T["people"][str(y + 1)] / people[y] for y in people}
        self.monthly, self.count = {}, Counter()
        self.goods = {d: _Goods(T["goods"][d]) for d in "12"}

    def rng(self, *what):
        return random.Random(":".join(map(str, (self.base, *what))))

    # ---------- who ----------
    def choose(self):
        """traders[direction][year] = the firms, by cell of industry and size."""
        cell = defaultdict(list)
        for c, f in self.firms.items():
            cell[f.section, f.size].append(c)
        self.cell = cell
        lean = {d: {c: self.rng(c, d, "lean").expovariate(1) / f.mean ** BY_SIZE for c, f in self.firms.items()} for d in "12"}
        self.traders = {"1": {}, "2": {}}
        for d in "12":
            want = {y: {k: n / self.scale[y] for k, (n, _) in published(y, d).items()} for y in range(FIRST, LAST + 1)}
            # whole firms: the cells in order, rounded so that their running sum stays right, by the mean of the years; a cell then rounds in the same way every year
            keys, up, run = [(s, z) for z in range(len(SIZES) + 1) for s in SECTIONS], {}, 0.0
            for k in keys:
                m = sum(w[k] for w in want.values()) / len(want)
                whole = math.floor(run + m + 0.5) - math.floor(run + 0.5)
                run += m
                up[k] = min(0.999, max(0.0, whole - m + 0.5))
            before = {k: [] for k in keys}
            for y in range(FIRST, LAST + 1):
                here = self.traders[d][y] = {}
                for k in keys:
                    n = math.floor(want[y][k] + up[k])
                    there = [c for c in cell[k] if y in self.firms[c].years]
                    old = {c for c in before[k] if y in self.firms[c].years}
                    imports = self.traders["1"][y].get(k, ()) if d == "2" else ()
                    # those who traded last year first; then, for exports, importers; then the leaning
                    here[k] = sorted(there, key=lambda c: (c not in old, d == "2" and c not in imports, lean[d][c], c))[:n]
                    before[k] = here[k]

    # ---------- how much ----------
    def amounts(self):
        """value[direction][year][firm] = whole kroner. In a cell the years together reach the published value, as far as the turnover of its traders allows."""
        total = {y: sum(f.oms[y] for f in self.firms.values() if y in f.years) / sum(y in f.years for f in self.firms.values()) for y in range(FIRST, LAST + 1)}
        base = sum(total.values()) / len(total)
        self.value, self.wanted = {"1": defaultdict(dict), "2": defaultdict(dict)}, Counter()
        for d in "12":
            most = MOST_EXPORT if d == "2" else MOST_IMPORT
            pub = {y: published(y, d) for y in range(FIRST, LAST + 1)}
            own = {}
            for c in self.firms:
                r = self.rng(c, d, "value")
                own[c] = math.exp(SPREAD * r.gauss(0, 1)), most * (CEILING + (1 - CEILING) * r.random())
            for k in self.cell:
                x = [(y, c, pub[y][k][1] * 1e6, own[c][0] * self.firms[c].oms[y] * base / total[y], own[c][1] * self.firms[c].oms[y]) for y in range(FIRST, LAST + 1) for c in self.traders[d][y].get(k, ())]
                if not x:
                    continue
                goal, scale = sum(v for _, _, v, _, _ in x), sum(v for _, _, v, _, _ in x) / len(x)
                self.wanted[d] += goal
                got = lambda t: sum(min(top, math.exp(t) * v / scale * w) for _, _, v, w, top in x)
                lo, hi = -60.0, 60.0
                if got(hi) > goal:
                    for _ in range(80):
                        mid = (lo + hi) / 2
                        lo, hi = (mid, hi) if got(mid) < goal else (lo, mid)
                for y, c, v, w, top in x:
                    n = int(min(top, math.exp(hi) * v / scale * w))
                    if n >= LEAST_MONTH:
                        self.value[d][y][c] = n

    # ---------- how many countries and lines ----------
    def breadth(self):
        """Fixed for life: a firm's number of countries (its rank by value among all that ever trade, in its group of industries) and its lines per country."""
        self.partners, self.lines = {"1": {}, "2": {}}, {"1": {}, "2": {}}
        low = [int(p.rstrip("OV").split("-")[0]) for p in T["partner_classes"]]
        for d in "12":
            ever = defaultdict(list)
            for y, vals in self.value[d].items():
                for c, v in vals.items():
                    ever[c].append(v)
            groups = defaultdict(list)
            for c in sorted(ever):
                groups[partner_group(self.firms[c].section)].append((math.log(sum(ever[c]) / len(ever[c])) + RANK_NOISE * self.rng(c, d, "partners").gauss(0, 1), c))
            for g, l in groups.items():
                run, edge = 0.0, []
                for p in T["partners"][d][g]:
                    run += p
                    edge.append(run)
                every, past = sum(len(ever[c]) for _, c in l), 0
                for _, c in sorted(l):                       # by firm and year, so that the traders of a year have the published numbers
                    q = (past + len(ever[c]) / 2) / every
                    past += len(ever[c])
                    k = next((j for j, e in enumerate(edge) if q <= e), len(edge) - 1)
                    r = self.rng(c, d, "breadth")
                    u, e = r.random(), r.expovariate(1)
                    self.partners[d][c] = min(MANY[1], low[k] + int(MANY[0] * e)) if k == len(low) - 1 else low[k] + int(u * (low[k + 1] - low[k]))
                    self.lines[d][c] = r.gauss(0, 1)
        # lines per country, so that a trader has the published number of lines on average in the mix of traders of 2010
        w = Counter()
        for d in "12":
            for (s, z), (n, _) in published(2010, d).items():
                for j, p in enumerate(T["partners"][d][partner_group(s)]):
                    last = j == len(low) - 1
                    w[low[j] if last else (low[j] + low[j + 1] - 1) / 2, last] += n * p
        traders = sum(w.values())
        goal = T["rows_2009"]["UHDI2009"] / T["traders_2010"]
        noise = [math.exp(LINES_SPREAD * z / 10 - LINES_SPREAD ** 2 / 2) for z in range(-30, 31)]
        dens = [math.exp(-(z / 10) ** 2 / 2) for z in range(-30, 31)]
        mean = lambda m: sum(n * (k + MANY[0] * last) for (k, last), n in w.items()) / traders * sum(max(1, m * e) * p for e, p in zip(noise, dens)) / sum(dens)
        lo, hi = 0.1, 100.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if mean(mid) < goal else (lo, mid)
        self.per_country = hi
        self.month_share = (T["rows_2009"]["UHDM2009"] / T["rows_2009"]["UHDI2009"] - 1) / 11      # months of a line: 1 plus binomial of 11 with this chance on average

    def assortment(self, c, d):
        """The firm's possible lines, fixed for life: [(weight, good, country, mask of years, own price)], the heaviest first, and its countries in the order it takes them up."""
        r, B, f = self.rng(c, d, "goods"), self.goods[d], self.firms[c]
        n = self.partners[d][c]
        lines = n * self.per_country * math.exp(LINES_SPREAD * self.lines[d][c] - LINES_SPREAD ** 2 / 2)
        many = min(150, 4 + int(2 * lines / n ** 0.5))
        kinds = T["kinds"][d][goods_industry(f"{f.branche // 10000:02d}")]
        mine, chapters = [], []
        makes = f"{f.branche:06d}"[:4] if d == "2" and 5 <= f.branche // 10000 <= 33 else None
        q = self.rng(c, d, "own goods")                      # numbers of its own: the goods of all other firms are drawn as before
        for i in range(3 * many):
            if len(mine) == many:
                break
            u, v, w, own, other = r.random(), r.random(), r.random(), q.random() < OWN_GOODS, q.random()
            near = chapters[int(v * len(chapters))] if chapters and u < SAME_CHAPTER else None
            g = None
            if makes and own:                                # from the chapter if the industry makes goods of it that the firm does not have yet, else from a kind
                kind = _pick(list(kinds), list(kinds.values()), other if near else v)
                g = near and B.made(near, makes, mine, w) or B.made(kind, makes, mine, w)
                if g is None and any((part, makes[:2]) in B.own for part in (near, kind)):
                    continue                                 # it has all of them: fewer goods, not other ones
            if g is None:
                g = (B.chapter[near] if near else B.kind[_pick(list(kinds), list(kinds.values()), v)]).pick(w)
            if g not in mine:
                mine.append(g)
                chapters.append(g[:2])
        pull, pairs = Counter(), []
        for g in mine:
            weight, price = math.exp(GOOD_SPREAD * r.gauss(0, 1)), math.exp(PRICE * r.gauss(0, 1) - PRICE ** 2 / 2)
            for land, share, mask, _ in B.d[g]["countries"]:
                pairs.append((weight * (share / 1000) ** COUNTRY_POWER * math.exp(PAIR_SPREAD * r.gauss(0, 1)), g, land, mask & B.d[g]["years"], price))
                pull[land] += weight * share
        r = self.rng(c, d, "countries")
        order = sorted(pull, key=lambda land: (r.expovariate(1) / pull[land], land))
        return sorted(pairs, key=lambda p: (-p[0], p[1], p[2])), order, max(1, round(lines))

    def lines_of(self, c, d, y, value, book):
        """[(good, country, month, kroner, kilograms, second unit or None)] of a firm in a year."""
        pairs, order, most = book
        bit = 1 << (y - FIRST)
        there = [p for p in pairs if p[3] & bit]
        if not there:
            return []
        lands = {p[2] for p in there}
        markets = [l for l in order if l in lands][:self.partners[d][c]]
        n = max(1, min(max(most, len(markets)), value // LEAST_LINE))
        markets = set(markets[:n])
        first, rest = {}, []
        for p in there:                                      # the heaviest line of each country, then the heaviest of all
            if p[2] in markets:
                if p[2] in first:
                    rest.append(p)
                else:
                    first[p[2]] = p
        chosen = [*first.values(), *rest[:n - len(first)]]
        r = self.rng(c, d, y)
        drawn = [(p[0] * math.exp(YEAR_SPREAD * r.gauss(0, 1)), p) for p in chosen]
        drawn.sort(key=lambda x: (-x[0], x[1][1], x[1][2]))
        out = []
        for i, ((w, (_, g, land, _, price)), kr) in enumerate(zip(drawn, split(value, [w for w, _ in drawn]))):
            chance = min(1.0, 2 * self.month_share * (len(drawn) - i - 0.5) / len(drawn))
            k = 1 + sum(r.random() < chance for _ in range(11))
            months = sorted(r.sample(range(1, 13), 12)[:max(1, min(k, kr // LEAST_MONTH))])
            weights = [math.exp(MONTH_SPREAD * r.gauss(0, 1)) for _ in range(12)][:len(months)]
            if kr <= 0:
                continue
            x, at = self.goods[d].d[g], y - FIRST
            by_country = next(q[3] for q in x["countries"] if q[0] == land)
            kg, unit = x["kg"][at] * by_country * price, x["unit"][at] * by_country * price
            for m, v in zip(months, split(kr, weights)):
                if v > 0:
                    out.append((g, land, m, v, max(1, round(v * kg / 1000)), max(1, round(v * unit / 1000)) if x["unit"][at] else None))
        return out

    # ---------- the files ----------
    def run(self):
        self.choose()
        self.amounts()
        self.breadth()
        books = {}
        for y in range(FIRST, LAST + 1):
            rows, sums = [], defaultdict(dict)
            self.monthly[y] = sums
            for c in sorted(set(self.value["1"][y]) | set(self.value["2"][y])):
                for d in "12":
                    v = self.value[d][y].get(c, 0)
                    if not v:
                        continue
                    if (c, d) not in books:
                        books[c, d] = self.assortment(c, d)
                    lines = self.lines_of(c, d, y, v, books[c, d])
                    for g, land, m, kr, kg, unit in lines:
                        cell = sums[c].setdefault((d, m), [0, 0])
                        cell[not in_eu(land, y, m)] += kr
                    if y < MONTHLY:
                        year = {}
                        for g, land, m, kr, kg, unit in lines:
                            t = year.setdefault((g, land), [0, 0, None])
                            t[0] += kr
                            t[1] += kg
                            t[2] = None if unit is None else (t[2] or 0) + unit
                        rows += [[c, c, d, g, kr, kg, "" if u is None else u, "0" if u is None else "", land, "A"] for (g, land), (kr, kg, u) in sorted(year.items())]
                    else:
                        rows += [[c, c, d, g, kr, kg, "" if u is None else u, "0" if u is None else "", land, m, "A"] for g, land, m, kr, kg, u in sorted(lines, key=lambda l: l[:3])]
                    self.count[f"{'imports' if d == '1' else 'exports'}, billion kr."] += sum(l[3] for l in lines) / 1e9
            name = name_of(y)
            with open(os.path.join(self.G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow(COLS[name[:-4]])
                w.writerows(rows)
            self.big[name] = len(rows)
            self.count["rows"] += len(rows)


def _pick(keys, weights, u):
    """The key at the share u of the running sum of the weights."""
    x, run = u * sum(weights), 0.0
    for k, w in zip(keys, weights):
        run += w
        if x < run:
            return k
    return next(k for k, w in zip(reversed(keys), reversed(weights)) if w > 0)


class _Pool:
    def __init__(self, items):                              # [(good, value over all years)]
        self.goods, self.sums, run = [], [], 0.0
        for g, v in items:
            run += v
            self.goods.append(g)
            self.sums.append(run)

    def pick(self, u):
        return self.goods[min(len(self.goods) - 1, bisect_right(self.sums, u * self.sums[-1]))]


class _Goods:
    """The goods of one direction, to draw from by kind and by chapter of the nomenclature."""

    def __init__(self, d):
        self.d, self.own, kind, chapter = d, defaultdict(list), defaultdict(list), defaultdict(list)
        for g in sorted(d):
            v = sum(d[g]["value"])
            kind[d[g]["kind"]].append((g, v))
            chapter[g[:2]].append((g, v))
            for industry in {i[:n] for i in T["made_by"].get(g[:4], ()) for n in (4, 3, 2)}:
                self.own[d[g]["kind"], industry].append((g, v))
                self.own[g[:2], industry].append((g, v))
        self.kind, self.chapter = {k: _Pool(l) for k, l in kind.items()}, {k: _Pool(l) for k, l in chapter.items()}

    def made(self, part, industry, have, u):
        """A good of a kind or chapter that the industry makes and that is not in have: of its class, else of its group, else of its division; None if there is none."""
        for n in (4, 3, 2):
            left = [(g, v) for g, v in self.own.get((part, industry[:n]), ()) if g not in have]
            if left:
                return _Pool(left).pick(u)
        return None


def after(G, files, big, rnd):
    """The register, made once all firms are there. Returns the trade by firm and month, which the VAT returns read."""
    t = Trade(G, files, big, rnd)
    t.run()
    print("   trade in goods:", "; ".join(f"{k} {round(v):,}" for k, v in sorted(t.count.items())), f"; wanted {t.wanted['1'] / 1e9:,.0f} and {t.wanted['2'] / 1e9:,.0f}", flush=True)
    return t


# ---------- what must hold ----------
def checks(G, files, big):
    """What must hold in the files, read back from disk. The run stops if one fails."""
    firm = {y: {r[0]: r for r in files[f"FIRM{y}"]} for y in range(FIRST, LAST + 1) if f"FIRM{y}" in files}
    assert sorted(n for n in big if n.rstrip("0123456789") in SCHEMA) == sorted(FILES), "trade in goods: a file is missing or too many"
    assert all(v in _LIST[reg] for reg in SCHEMA for v in COLS[reg]), "trade in goods: a name that is not in Statistics Denmark's list"
    for y in range(FIRST, LAST + 1):
        name, bit = name_of(y), 1 << (y - FIRST)
        with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            assert next(rd) == COLS[name[:-4]], f"{name}: columns"
            known, jobs = firm[min(y, max(firm))], None if y in firm else {r[2] for r in files[f"IDAN{y}"]}
            sums, seen, n = Counter(), set(), 0
            for r in rd:
                n += 1
                c, se, d, g, kr, kg, unit, code, land, *m, _ = r
                key = (c, d, g, land, *m)
                good = T["goods"][d].get(g)
                assert c in known and se == c and (jobs is None or c in jobs), f"{name}: {r}: a firm that is not there"
                assert key not in seen, f"{name}: {r}: twice"
                seen.add(key)
                assert good and good["years"] & bit and any(q[0] == land and q[2] & bit for q in good["countries"]), f"{name}: {r}: not traded that year"
                assert int(kr) > 0 and int(kg) > 0 and (unit == "") == (code == "0") == (not good["unit"][y - FIRST]) and (unit == "" or int(unit) > 0), f"{name}: {r}: amounts"
                assert (not m) == (y < MONTHLY) and (not m or 1 <= int(m[0]) <= 12), f"{name}: {r}: month"
                sums[c, d] += int(kr)
            assert n == big[name] and n > 0, f"{name}: rows"
            assert all(v <= (MOST_EXPORT if d == "2" else MOST_IMPORT) * known[c][5] for (c, d), v in sums.items()), f"{name}: a firm trades more than its turnover allows"
