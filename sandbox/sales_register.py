"""What manufacturers sell and buy, good by good: VARS (sales by quarter) and VARK (purchases by year), 2008 to 2024.

For firms that are already there: the size of a firm, its turnover, its accounts and its trade over the border are given, and only the goods are drawn, with random numbers of their own, so the files of the other
registers stay exactly as they were. A firm has one list of goods for life, but not a row for each of them every year, and **nothing here reads or leads to pay**. In a build without the planted effect FIRM has other firms, so these files differ too.

Published (fetch_sales.py has the tables, the addresses and the terms; the numbers are in sales.json): the share of own goods in turnover by industry and year, and their quarters; sales, quantity and unit of every good;
what twelve industries buy of raw materials by chapter, of packaging and of services; what all of them buy of each good. From the trade files: which industry makes a good (trade_register.py).
Documented: who reports to VARS (10 full-time employees in the year before or 100 million kroner, not bakeries and the mint; in 2008, without a file before it, the employees of the year itself) and to VARK (50 employees or 100 million); that resale is no part of the goods in VARS; that what
VARK holds is a finer division of an item in the accounts, without energy.
VARS. The goods of a firm add up to its turnover times the published share of its industry. A good that it exports it sells for at least its export (UHDI, UH_VARER), so if the exports are more than that share, they
are the sum. What it exports of goods without a row here is sold too: if the turnover has no room for both, the sum is what these exports leave of it. The quantity of what is exported is that of the trade files (weight, or the second unit), and
the rest has the firm's price of these exports times a factor for life; what is not exported, or has no second unit there, goes by the published quantity per krone. STYLISED: a firm's own goods among its exports are the largest that its industry makes, up to OWN_EXPORTS of their value over all its years, and the small rest is bought and sold again; the part sold at home (AT_HOME); which other goods it
sells, drawn by published sales among those its industry makes, and how many (GOODS, so that the rows of 2015 are those of the real file over 57); how the value is spread over them, at least LEFT_OVER of what is not exported on goods that it
never exports; a price of the firm's own (PRICE).
VARK. Goods and packaging add up to KRHE in FIRE. KRHE ends in 2016: then the firm's last share of it in XVA, and from 2022, when FIRE has ended, their last share in turnover. STYLISED: which goods, by the published purchases of
the industry, imported goods first (BY_IMPORT); how many (INPUTS, PACKAGES, SERVICES); services by the industry's published proportion to goods, at most XAO.
**VARK does not add up with the imports or the VAT returns.** The accounts, the trade and FIKS were drawn before it. Where a firm imports more input goods than KRHE holds, the rest has to be read as goods bought to be sold again, which are not in VARK.
**One row per firm, quarter and good is a simplification.** A real firm can report for several units (FAG_NR), and from 2021 probably has a row for each kind of sale: add up first.
The industry in VARS is the one the firm has in most years, as in the trade files; else a good could stop fitting it.
Not here: the lines of VARS for services, resale and other turnover (goods 0000000011 to 0000000090: no page says which is which), so the few firms of industries that make no goods (repair, services to mining) are missing;
BRANCHE_HIST_START, SAFLBNR, VARETYPE, TJENESTE_TEKST and the other columns of VARS without a published content; sums and water (types 4 and 5) of VARK. The jump in purchases in 2023, when Statistics Denmark checked the largest firms again, is not copied.
Not verified: whether the real MAENGDE is in the unit of reporting (often kilograms) or that of publication (tons), as here."""
import csv, json, math, os, random
from bisect import bisect_right
from collections import Counter, defaultdict

import trade_register as TRA

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "sales.json"), encoding="utf-8"))
INDUSTRY = {c: t for c, t, _ in json.load(open(os.path.join(HERE, "classifications.json"), encoding="utf-8"))["db07"]}
_LIST = {reg: {v[0]: v for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("VARS", "VARK")}
FIRST, LAST = S["years"]
YEARS = range(FIRST, LAST + 1)

# ---------- documented ----------
MAKERS = range(5, 34)            # divisions of DB07: mining and manufacturing
NOT_IN_VARS = {107120, 321100}   # bakeries and the mint
SELLERS = 10, 100_000_000        # full-time employees of the year before at least, or a turnover above
BUYERS = 50, 100_000_000         # employees at least, or a turnover of

# ---------- what is set by hand (STYLISED) ----------
OWN_EXPORTS = 0.75
AT_HOME = 0.3                    # a firm exports between this share of its sales of a good and all of them
LEFT_OVER = 0.1                  # of what a firm does not export at least this share is of goods that it never exports
GOODS, GOODS_SPREAD = 1.4, 0.6   # goods sold at home only: the median, and the sd of the logarithm
VALUE_SPREAD, YEAR_SPREAD, QUARTER_SPREAD, PRICE = 1.0, 0.25, 0.15, 0.3     # sd of the logarithm
INPUTS, PACKAGES, SERVICES, INPUTS_SPREAD = 8, 2, 9, 0.4
BY_IMPORT = 0.5                  # imported goods are at most this share of a firm's list, and
IMPORTED = 0.9                   # at most this share of what it buys
PACKAGE_SPREAD, SERVICE_SPREAD = 0.5, 0.3

lab = lambda reg, v: _LIST[reg][v][1]
SCHEMA = {
    "VARS": ("Industriens salg af varer (diskretioneret)",
             "Manufacturers' sales of their own goods: one row per firm, quarter and good. One file per year. Values are in thousands of kroner, in UH_VARER in kroner. Add up by firm first: a real firm can have several units",
             "VARS2008 ... VARS2024", [
        ("CVRNR", lab("VARS", "CVRNR"), "The firm, in FIRM of the same year, in mining or manufacturing with 10 full-time employees in FIRM of the year before (2008: of the year itself) or a turnover above 100 million kroner. FIRM ends in 2022, so 2023 and 2024 have firms of FIRM2022 that still have a job in IDAN."),
        ("FAG_NR", lab("VARS", "FAG_NR"), "Number of the unit that reports, one for each firm (STYLISED). Text."),
        ("PERIODE", lab("VARS", "PERIODE"), "First day of the quarter."),
        ("VARENR", lab("VARS", "VARENR"), "Good, ten digits: the first eight are VARE of UH_VARER, the last two are 00. Text. STYLISED: which goods, among those the firm's industry makes."),
        ("VAERDI", lab("VARS", "VAERDI"), "Sales in thousands of kroner. A firm's goods add up to its turnover (GF_OMS) times the published share of own goods in its industry, or less if its exports of goods without a row here need the room; a good is sold for at least what is exported of it."),
        ("MAENGDE", lab("VARS", "MAENGDE"), "Quantity in the unit of MGD_TEKST. What is exported is in the quantity of UH_VARER (VGT for tons and kg, else MGD), the rest at the firm's price of these exports times a factor of its own. Otherwise by the published quantity per krone of the good (VARER1). Empty for a good without a unit or without either quantity."),
        ("MGD_TEKST", lab("VARS", "MGD_TEKST"), "Unit of the good in the year, from Statistics Denmark's list (tons, stk ...), - without one."),
        ("FAG_HOVED_BRA_DB07", lab("VARS", "FAG_HOVED_BRA_DB07"), "Industry, six digits of DB07: the one the firm has in most years of FIRM. Text."),
        ("VARETEKST", lab("VARS", "VARETEKST"), "Name of the good, as in StatBank's table VARER1: the same in every year."),
        ("BRANCHE_TEKST_LANG", lab("VARS", "BRANCHE_TEKST_LANG"), "Name of the industry."),
    ]),
    "VARK": ("Industriens køb af varer (diskretioneret)",
             "What manufacturers buy to produce: one row per firm, year and good or service. One file per year. Values in thousands of kroner",
             "VARK2008 ... VARK2024", [
        ("AAR", lab("VARK", "AAR"), "Year. Text."),
        ("CVRNR", lab("VARK", "CVRNR"), "The firm, in FIRM of the same year, in mining or manufacturing with 50 employees or 100 million kroner; 2023 and 2024 as in VARS."),
        ("VARENR", lab("VARK", "VARENR"), "Good or service, six digits, as in StatBank's RAAV, RAAV2 and RAAV3. Text. The first four digits of a good are a heading of the nomenclature, except 000100, goods not distributed (Ikke fordelte varer), a line of StatBank's table: no heading 0001 exists. STYLISED: which."),
        ("VAERDI", lab("VARK", "VAERDI"), "Thousands of kroner. Goods and packaging add up to KRHE in FIRE to 2016, then to the firm's last share of it in XVA, from 2022 in turnover. Neither the imports of UH_VARER nor KOB_IALT of FIKS was drawn to fit: imports of a good can be more than is bought of it here."),
        ("VARETYPE", lab("VARK", "VARETYPE"), "1 raw materials and parts, 2 packaging, 3 services. Text."),
        ("VARETEKST", lab("VARK", "VARETEKST"), "Name of the good or service."),
        ("BRANCHE", lab("VARK", "BRANCHE"), "Industry, six digits of DB07: GF_BRANCHE of FIRM. Text."),
    ]),
}
TEXT = {"FAG_NR", "VARENR", "MGD_TEKST", "FAG_HOVED_BRA_DB07", "VARETEKST", "BRANCHE_TEKST_LANG", "AAR", "VARETYPE", "BRANCHE"}
DATES = {"PERIODE"}
COLS = {reg: [v[0] for v in s[3]] for reg, s in SCHEMA.items()}
FILES = [f"{reg}{y}" for reg in SCHEMA for y in YEARS]
QUARTERS = ("01-01", "04-01", "07-01", "10-01")
GROUP = {b: g for g, l in S["groups"].items() for b in l}                      # four digits of DB07 -> industry of OMS6
BUYER = {d: b for b, l in S["buyers"].items() for d in l}                      # division -> industry of RAAV1
split = TRA.split
in_list = lambda good, y: S["goods"][good]["unit"][y - FIRST] is not None


def level_of(good, industry):
    """How closely a good fits an industry (four digits): 4 its class makes it, 3 its group, 2 its division, 0 none of them."""
    made = TRA.T["made_by"].get(good[:4], ())
    return next((n for n in (4, 3, 2) if any(i[:n] == industry[:n] for i in made)), 0)


def in_trade(unit):
    """Where UHDI and UH_VARER have the quantity of a good in this unit: (column, how many of theirs make one)."""
    weight = {"kg": 1, "tons": 1000, "1000 t": 10 ** 6}
    return ("VGT", weight[unit]) if unit in weight else ("MGD", 10 ** 6 if unit.startswith("mill ") else 1000 if unit.startswith(("1000 ", "T ", "t ", "tons ")) else 1)


def quantity(x, unit):
    """As text, rounded up, so that no good is sold in a smaller quantity than it is exported."""
    if unit in ("stk", "par") or x >= 1000:   # pieces and pairs are whole
        return str(max(1, math.ceil(x - 1e-6)))
    return f"{max(1, math.ceil(1000 * x - 1e-6)) / 1000:.3f}".rstrip("0").rstrip(".")


class Makers:
    def __init__(self, G, files, big, rnd, trade):
        self.G, self.big, self.base, self.trade = G, big, rnd.getrandbits(64), trade
        self.firm = {y: {r[0]: r for r in files[f"FIRM{y}"]} for y in YEARS if f"FIRM{y}" in files}
        last = max(self.firm)
        for y in range(last + 1, LAST + 1):
            self.firm[y] = {c: r for c, r in self.firm[last].items() if y in trade.firms[c].years}
        self.industry = {c: f.branche for c, f in trade.firms.items()}
        self.staff = lambda c, y: float(self.firm[k][c][3]) if c in self.firm[k := min(max(y - 1, FIRST), last)] else 0
        self.sellers = {y: [c for c, r in sorted(d.items()) if self.industry[c] // 10000 in MAKERS and self.industry[c] not in NOT_IN_VARS and (self.staff(c, y) >= SELLERS[0] or r[5] > SELLERS[1])] for y, d in self.firm.items()}
        self.buyers = {y: [c for c, r in sorted(d.items()) if r[11] // 10000 in MAKERS and (r[1] >= BUYERS[0] or r[5] >= BUYERS[1])] for y, d in self.firm.items()}
        self.exports, self.sent, self.imports = {}, {}, {}
        for y in YEARS:
            self.exports[y], self.sent[y], self.imports[y] = self.over_the_border(y)
        self.count = Counter()

    def rng(self, *what):
        return random.Random(":".join(map(str, (self.base, *what))))

    def read(self, name):
        with open(os.path.join(self.G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            yield from csv.DictReader(fh)

    def over_the_border(self, y):
        """exports {firm: {good of VARS: kroner by quarter}}, the same in the unit of the good, imports {firm: {good of VARK: kroner}}"""
        sellers, buyers = set(self.sellers[y]), set(self.buyers[y])
        (out, sent), into = (defaultdict(lambda: defaultdict(lambda: [0.0] * 4)) for _ in range(2)), defaultdict(Counter)
        for r in self.read(TRA.name_of(y)):
            c, g, kr = r["CVRNR"], r["VARE"], int(r["VRD"])
            if r["IE"] == "2" and c in sellers:
                g += "00"
                column, by = in_trade(S["units"][S["goods"][g]["unit"][y - FIRST]]) if g in S["goods"] and in_list(g, y) else ("MGD", 1)
                amount = int(r[column] or 0) / by
                if y < TRA.MONTHLY:                              # the file of the year has no months
                    for k, s in enumerate(self.quarters(c, y)):
                        out[c][g][k] += kr * s
                        sent[c][g][k] += amount * s
                else:
                    out[c][g][(int(r["PERIODE_NUMMER"]) - 1) // 3] += kr
                    sent[c][g][(int(r["PERIODE_NUMMER"]) - 1) // 3] += amount
            elif r["IE"] == "1" and c in buyers and g in S["key"]:
                into[c][S["key"][g]] += kr
        return out, sent, into

    four = lambda self, c: f"{self.industry[c]:06d}"[:4]
    quarters = lambda self, c, y: S["quarters"][GROUP[self.four(c)]][y - FIRST]

    # ---------- sales ----------
    def goods(self):
        """For life: own[firm] = the goods it makes and exports; home[firm] = goods its industry makes and the firm never exports, in the order it takes them up."""
        tied = defaultdict(list)
        self.own, self.home = {}, {}
        years = defaultdict(list)
        for y in YEARS:
            for c in self.sellers[y]:
                years[c].append(y)
        for c, ys in sorted(years.items()):
            four = self.four(c)
            if four not in tied:
                tied[four] = [(level_of(g, four), g) for g in S["goods"]]
            value = Counter()
            for y in ys:
                for g, q in self.exports[y][c].items():
                    if g in S["goods"] and in_list(g, y) and level_of(g, four):
                        value[g] += sum(q)
            total, run, self.own[c] = sum(value.values()), 0.0, []
            for g in sorted(value, key=lambda g: (-value[g], g)):
                if run >= OWN_EXPORTS * total:
                    break
                run += value[g]
                self.own[c].append(g)
            # the closest goods to the industry of which some are sold in every year of the firm; if there are none, all of its division
            for near in (4, 3, 2):
                l = [g for n, g in tied[four] if n >= near]
                if all(any(in_list(g, y) and S["goods"][g]["value"][y - FIRST] for g in l) for y in ys):
                    break
            r = self.rng(c, "goods")
            self.home[c] = sorted((g for g in l if g not in value), key=lambda g: (r.expovariate(1) / (1 + sum(v or 0 for v in S["goods"][g]["value"])), g))
        self.years = years

    def sales(self, y):
        rows, i = [], y - FIRST
        for c in self.sellers[y]:
            four, r = self.four(c), self.rng(c, "sales")
            turnover = self.firm[y][c][5]
            many = max(1, round(GOODS * math.exp(GOODS_SPREAD * r.gauss(0, 1))))
            life = lambda g, what: self.rng(c, g, what)
            away = {g: self.exports[y][c][g] for g in self.own[c] if g in self.exports[y][c] and in_list(g, y)}
            abroad = {g: sum(q) for g, q in away.items()}
            other = sum(map(sum, self.exports[y][c].values())) - sum(abroad.values())        # exports that have no row here
            left = min(S["own_share"][GROUP[four]][i] * turnover, turnover - other) - sum(abroad.values())
            sold = Counter()                                     # what is sold at home, kroner
            if left > 0:
                sold.update({g: v * (1 / life(g, "at home").uniform(AT_HOME, 1) - 1) for g, v in abroad.items()})
                extra = sum(sold.values())
                here = [g for g in self.home[c] if in_list(g, y)]
                here = sorted(here, key=lambda g: not S["goods"][g]["value"][i])[:many]          # those that somebody sells that year first; the order of the firm's list stays
                most = left if not here else (1 - LEFT_OVER) * left
                if extra > most or extra and not here:
                    sold = Counter({g: v * most / extra for g, v in sold.items()})
                    extra = most
                if here:
                    weight = [math.exp(VALUE_SPREAD * life(g, "value").gauss(0, 1) + YEAR_SPREAD * self.rng(c, g, y).gauss(0, 1)) for g in here]
                    for g, w in zip(here, weight):
                        sold[g] += (left - extra) * w / sum(weight)
            for g in sorted(set(abroad) | set(sold)):
                x = S["goods"][g]
                home, thousands = sold[g], math.ceil(round((abroad.get(g, 0) + sold[g]) / 1000, 6))
                noise = self.rng(c, g, y, "quarters")
                share = [s * math.exp(QUARTER_SPREAD * noise.gauss(0, 1)) for s in self.quarters(c, y)]
                part = [a + home * s / sum(share) for a, s in zip(away.get(g, [0] * 4), share)]
                if not sum(part):
                    continue
                price = math.exp(PRICE * life(g, "price").gauss(0, 1) - PRICE ** 2 / 2)
                per, unit = x["per"] and x["per"][i], S["units"][x["unit"][i]]
                sent, value = self.sent[y][c][g] if g in abroad and unit != "-" else [0] * 4, split(thousands, part)
                if sum(sent):                                    # what is exported in its own quantity, the rest at the firm's price of these exports
                    amount = [n + home * s / sum(share) * sum(sent) / abroad[g] * price for n, s in zip(sent, share)]
                    amount[value.index(max(value))] += sum(n for n, v in zip(amount, value) if not v)       # a quarter whose value rounds to 0 has no row
                else:
                    amount = [v * (per or 0) * price for v in value]
                for q, v, n in zip(QUARTERS, value, amount):
                    if v:
                        rows.append([c, self.unit[c], f"{y}-{q}", g, v, quantity(n, unit) if n else "", unit, f"{self.industry[c]:06d}", x["text"], INDUSTRY[f"{self.industry[c]:06d}"]])
        return sorted(rows, key=lambda r: (r[0], r[2], r[3]))

    # ---------- purchases ----------
    def used(self):
        """goods[year][firm] = thousands of kroner of goods and packaging, services[year][firm] = the most it can have bought of services."""
        share, of_turnover, other = {}, {}, {}
        self.amount, self.most = defaultdict(dict), defaultdict(dict)
        for y in YEARS:
            now = {}
            if y in self.firm and os.path.exists(os.path.join(self.G.OUT, f"FIRE{y}.csv")):
                now = {r.get("HOVED_CVR_NR") or r["CVRNR"]: r for r in self.read(f"FIRE{y}")}
            for c, a in now.items():
                if "KRHE" in a and int(a["XVA"]) > 0 and c in self.firm[y]:
                    share[c] = int(a["KRHE"]) / int(a["XVA"])
            middle = sorted(share[c] for c in self.buyers[y] if c in share)
            middle = middle[len(middle) // 2] if middle else 0
            for c in self.buyers[y]:
                a, turnover = now.get(c), self.firm[y][c][5] / 1000
                if a:
                    goods, most = int(a["KRHE"]) if "KRHE" in a else share.get(c, middle) * int(a["XVA"]), int(a["XAO"])
                    if turnover > 0:
                        of_turnover[c], other[c] = goods / turnover, most / turnover
                elif c in of_turnover:
                    goods, most = of_turnover[c] * turnover, other[c] * turnover
                else:
                    continue
                self.amount[y][c], self.most[y][c] = max(0, round(goods)), max(0, int(most))

    def lists(self):
        """For life: what each firm buys. The goods it imports most of, then goods by the published purchases of its industry; packaging; services."""
        codes, of_chapter = S["inputs"], defaultdict(dict)
        for g, x in codes.items():
            if x["type"] == "1":
                of_chapter[g[:2]][g] = sum(x["value"])
        self.basket = {}
        for c in sorted({c for d in self.amount.values() for c in d}):
            r, b = self.rng(c, "purchases"), BUYER[self.industry[c] // 10000] if self.industry[c] // 10000 in BUYER else None
            size = math.exp(INPUTS_SPREAD * r.gauss(0, 1))
            many = [max(1, round(n * size)) for n in (INPUTS, PACKAGES, SERVICES)]
            if b is None:                                        # a manufacturer in some years only: the industry of its first year as one
                b = next(BUYER[self.firm[y][c][11] // 10000] for y in YEARS if c in self.amount.get(y, ()))
            value = Counter()
            for y in YEARS:
                for g, kr in self.imports[y][c].items():
                    if codes[g]["type"] == "1":
                        value[g] += kr
            mine = sorted(value, key=lambda g: (-value[g], g))[:int(BY_IMPORT * many[0])]
            chapters = {k: sum(v) for k, v in S["raw"][b].items() if k in of_chapter}
            for _ in range(20 * many[0]):
                if len(mine) >= many[0]:
                    break
                g = _pick(of_chapter[_pick(chapters, r.random())], r.random())
                if g not in mine:
                    mine.append(g)
            order = lambda table: sorted(table, key=lambda g: (r.expovariate(1) / sum(table[g]), g))
            self.basket[c] = b, mine, order(S["packaging"][b])[:many[1]], order(S["services"][b])[:many[2]], r.gauss(0, 1), r.gauss(0, 1)

    def purchases(self, y):
        rows, i = [], y - FIRST
        for c, goods in sorted(self.amount[y].items()):
            b, mine, packs, services, z_pack, z_service = self.basket[c]
            total = {k: sum(v[i] for v in S[k][b].values()) for k in ("raw", "packaging", "services")}
            there = lambda l: [g for g in l if S["inputs"][g]["value"][i]]
            mine, packs, services = there(mine), there(packs), there(services)
            pack = 0 if not packs else goods if not mine else min(goods // 2, round(goods * total["packaging"] / (total["raw"] + total["packaging"]) * math.exp(PACKAGE_SPREAD * z_pack)))
            service = min(self.most[y][c], round(goods * total["services"] / (total["raw"] + total["packaging"]) * math.exp(SERVICE_SPREAD * z_service)))
            assert mine or packs or not goods, f"VARK{y}: {c} buys nothing that is bought that year"
            weight = lambda g: math.exp(VALUE_SPREAD * self.rng(c, g, "weight").gauss(0, 1) + YEAR_SPREAD * self.rng(c, g, y, "weight").gauss(0, 1))
            into = {g: self.imports[y][c][g] / 1000 for g in mine}
            scale = min(1.0, IMPORTED * (goods - pack) / sum(into.values())) if sum(into.values()) else 0
            rest, w = goods - pack - scale * sum(into.values()), {g: weight(g) for g in mine}
            for type_, l, n, parts in (("1", mine, goods - pack, [scale * into[g] + rest * w[g] / sum(w.values()) for g in mine]), ("2", packs, pack, [weight(g) for g in packs]),
                                       ("3", services, service, [weight(g) * sum(S["services"][b][g]) ** 0.5 for g in services])):
                if n and l:
                    rows += [[y, c, g, v, type_, S["inputs"][g]["text"], f"{self.firm[y][c][11]:06d}"] for g, v in zip(l, split(n, parts)) if v]
        return sorted(rows, key=lambda r: (r[1], r[4], r[2]))

    def run(self):
        self.goods()
        numbers = self.rng("units").sample(range(10 ** 7), len(self.years))
        self.unit = {c: f"99{n:07d}" for c, n in zip(sorted(self.years), numbers)}
        self.used()
        self.lists()
        for reg, make in (("VARS", self.sales), ("VARK", self.purchases)):
            for y in YEARS:
                rows, name = make(y), f"{reg}{y}"
                with open(os.path.join(self.G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
                    w = csv.writer(fh, lineterminator="\n")
                    w.writerow(COLS[reg])
                    w.writerows(rows)
                self.big[name] = len(rows)
                self.count[reg] += len(rows)


def _pick(table, u):
    """The key at the share u of the running sum of {key: weight}."""
    keys, sums, run = sorted(table), [], 0.0
    for k in keys:
        run += table[k]
        sums.append(run)
    return keys[min(len(keys) - 1, bisect_right(sums, u * run))]


def after(G, files, big, rnd, trade):
    """The registers, made once the trade and the accounts are on disk. trade: what trade_register.after gives back; its firms and their industries are used."""
    m = Makers(G, files, big, rnd, trade)
    m.run()
    print("   manufacturers' goods, rows:", "; ".join(f"{k} {v:,}" for k, v in sorted(m.count.items())), flush=True)


def checks(G, files, big):
    """What must hold in the files, read back from disk. The run stops if one fails."""
    assert sorted(n for n in big if n.rstrip("0123456789") in SCHEMA) == sorted(FILES), "manufacturers' goods: a file is missing or too many"
    assert all(v in _LIST[reg] for reg in SCHEMA for v in COLS[reg]), "manufacturers' goods: a name that is not in Statistics Denmark's list"
    firm = {y: {r[0]: r for r in files[f"FIRM{y}"]} for y in YEARS if f"FIRM{y}" in files}
    for reg, y in ((reg, y) for reg in SCHEMA for y in YEARS):
        name, known, sums, seen, n = f"{reg}{y}", firm[min(y, max(firm))], Counter(), set(), 0
        before = firm[min(max(y - 1, FIRST), max(firm))]
        with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.DictReader(fh)
            assert rd.fieldnames == COLS[reg], f"{name}: columns"
            for r in rd:
                n += 1
                c, g, v = r["CVRNR"], r["VARENR"], int(r["VAERDI"])
                key = (c, g, r.get("PERIODE"))
                assert c in known and v > 0 and key not in seen, f"{name}: {key}: twice, without a value or not in FIRM"
                seen.add(key)
                sums[c] += v
                if reg == "VARS":
                    assert in_list(g, y) and level_of(g, r["FAG_HOVED_BRA_DB07"][:4]) and r["PERIODE"][:4] == str(y) and (c in before and float(before[c][3]) >= SELLERS[0] or known[c][5] > SELLERS[1]), f"{name}: {key}: a good or a firm that does not belong there"
                else:
                    assert S["inputs"][g]["value"][y - FIRST] and r["VARETYPE"] == S["inputs"][g]["type"] and (known[c][1] >= BUYERS[0] or known[c][5] >= BUYERS[1]), f"{name}: {key}: a good or a firm that does not belong there"
        assert n == big[name], f"{name}: rows"
        assert reg == "VARK" or all(v <= known[c][5] / 1000 + n for c, v in sums.items()), f"{name}: more than the turnover"
