"""The yearly survey of research and innovation in firms: FUI2008 and FUI_FORSK2009 to 2024, for the firms of FIRM.

One row per firm asked, with a weight (CW07 in 2008, CW after it) that counts it up to all firms of the frame. Drawn for firms that are already there, with random numbers of its own, so the files of the other
registers stay exactly as they were. **Research means nothing here:** who does it follows a firm's size (the mean of its full-time employees over all its years) and industry, never the pay per person, and no job, wage, turnover or
export reads it. In a build without the planted effect FIRM has other firms, so these files differ too.

**A handful of firms carry the money**, as in Denmark: use the files to write code, not for averages.

Published (fetch_research.py has the tables, the addresses and the terms; the numbers are in research.json), all by four sizes of firm and year, over 57 (the people of Denmark for each person here):
money for research by kind of cost, purchases by supplier, people and full-time years. And the share of firms with research of their own, with a department for it and with purchases (2009 to 2014), about 22,000 firms in the frame, the rows of the real files.
Documented: every firm with 100 full-time employees or a turnover above 1 billion kroner is asked, others by size and industry; the frame leaves out some industries and the smallest firms; amounts are in thousands of kroner;
-9999 marks a question that was not asked, as the suppliers were not in Denmark and abroad apart in 2015 to 2018.
STYLISED, set by hand:
- the industries of the frame (FRAME) and its least size (LEAST, half of it in the four divisions of MORE_RESEARCH): so that about 22,000 over 57 firms are in it. Statistics Denmark does not publish them;
- who does research: a leaning for life against the size of the firm (BY_SIZE) and its industry (LEANS_MORE). A firm goes on until it leaves the frame or the published share falls. So for the department and for purchases;
- who is asked among the smaller firms: at random every year inside cells of size, research and purchases, more often with size and research (ASKED). The weight is the firms of the cell over those asked. Statistics Denmark
  calibrates its weights on the number of firms, their employees and turnover instead;
- how the amounts of a size are spread over its firms: wages by the firm's pay, at most half of it (MOST_WAGES), the other costs and the full-time years by the wages (so that a year costs much the same in the firms of a size), the people by the years, purchases by turnover, at most a quarter of it (MOST_BOUGHT).
  What does not fit is not there.
Not here: the other 100 columns on innovation and finance; U_TOTAL in 2008, when the real file does not have it; FUI_OMSAETNING, whose unit no page states.
Not verified: that a firm without research has 0 and not a blank; whether full-time years have a decimal; that FUI_FORSK keeps the mark -9999, which the page of the main table describes."""
import csv, json, math, os, random
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "research.json"), encoding="utf-8"))
_LIST = {reg: {v[0]: v for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("FUI", "FUI_FORSK")}
FIRST, LAST = R["years"]
NEW = 2009                       # FUI_FORSK from this year, FUI before
UNSPLIT = range(2015, 2019)      # the years in which suppliers in Denmark and abroad were not asked for apart
NOT_ASKED = -9999

# ---------- what is set by hand (STYLISED) ----------
FRAME = {*range(5, 40), *range(41, 44), 46, *range(49, 54), *range(58, 67), *range(69, 76)}      # divisions of DB07
MORE_RESEARCH = {21, 26, 62, 72}                             # medicine, electronics, software, research
LEAST = 6                        # full-time employees
BY_SIZE, LEANS_MORE = 0.6, 3
BUYS_TOO = 4                     # a firm with research of its own buys it this many times as often
ASKED = (1, 1.5, 3)              # how often, by size: below 10 full-time employees, 10 to 49, 50 to 99; twice that for firms that do or buy research
MOST_WAGES, MOST_BOUGHT = 0.5, 0.25
WAGE_SPREAD, COST_SPREAD, YEAR_SPREAD, PEOPLE_SPREAD, SUPPLIER_SPREAD = 0.8, 0.6, 0.15, 0.3, 1.5          # sd of the logarithm
HAS = {"30": 1, "40": 1, "60": 0.3, "70": 0.6}               # the share of the firms with research that have the cost
ALWAYS, ONE_BILLION, WEIGHT_ONE = 100, 1_000_000_000, 500

SIZES = ("3010", "3020", "3030", "3040")
size_class = lambda fte: SIZES[(fte >= 10) + (fte >= 50) + (fte >= 250)]
COSTS = {"U_LON": "30", "U_OEVDRIFT": "40", "U_ANLAEG": "60", "U_APP": "70"}
SUPPLIERS = "K_DK_ER_KONC K_DK_ER_ANDRE K_DK_HL K_DK_GTS K_DK_OFF_FORSKINST K_DK_ANDRE K_U_ER_KONC K_U_ER_ANDRE K_U_OFF".split()
CONSULTANTS = ["K_DK_KONS_VIRK", "K_U_ER_KONS_VIRK"]
SHORT = ["K_EGEN_KONC", "K_HL", "K_ANDRE_ER_KONS", "K_ANDRE"]

_who = "The firm, in FIRM of the same year{}. In the industries of the frame, which Statistics Denmark does not publish and which are set by hand here, all with 100 full-time employees or a turnover above 1 billion kroner; half of the firms of that size are in other industries (trade, hotels, services to firms, public service) and never asked. STYLISED: which of the others."
_weight = "How many firms of the frame the firm stands for: 1 for the firms that are always asked. Multiply by it before adding up. Real weights are calibrated on employees and turnover too."
_cost = "Thousands of kroner. Weighted, it adds up to the published number of the firm's size class over 57 (FORSK01). STYLISED: which firm; wages are at most half of the firm's pay."
_people = "Weighted, by size class, the published number over 57. STYLISED: which firm. "
_bought = "Research bought, thousands of kroner. Weighted, by size class, the published number over 57 (FORSK02)."
_gone = " -9999 in 2015 to 2018, when it was not asked: take it out before you add up."
_short = "Research bought, thousands of kroner: {}. Which suppliers are meant is read off the name. The published total of the size class, shared out by the shares of 2014 and 2019."
_KONC = {"K_DK_ER_KONC": "firms of the same group in Denmark", "K_DK_ER_ANDRE": "other firms in Denmark", "K_DK_HL": "universities in Denmark", "K_DK_GTS": "approved technological institutes", "K_DK_OFF_FORSKINST": "other public institutions in Denmark",
         "K_DK_ANDRE": "others in Denmark", "K_U_ER_KONC": "firms of the same group abroad", "K_U_ER_ANDRE": "other firms abroad", "K_U_OFF": "public institutions abroad", "K_DK_KONS_VIRK": "consultants in Denmark", "K_U_ER_KONS_VIRK": "consultants abroad"}


def _vars(reg):
    new = reg == "FUI_FORSK"
    lab = lambda v: _LIST[reg][v][1]
    v = [("CVRNR", lab("CVRNR"), _who.format("; FIRM ends in 2022, so 2023 and 2024 have firms of FIRM2022 that still have a job in IDAN" if new else "")), ("CW" if new else "CW07", lab("CW" if new else "CW07"), _weight),
         ("FOU_AFD", lab("FOU_AFD"), "1 the firm has a department for research, 0 it has none. Text. 11 per cent of the frame.")]
    v += [(k, lab(k), _cost) for k in COSTS]
    v += [("U_TOTAL", lab("U_TOTAL"), "The four costs added up, thousands of kroner; 0 without research.")] if new else []
    v += [("P_TOTAL", lab("P_TOTAL"), _people + "People who do research, at most the firm's employees."), ("P_FORSK", lab("P_FORSK"), _people + "Researchers."),
          ("A_TOTAL", lab("A_TOTAL"), _people + "Full-time years of research, with one decimal; whether the real file has decimals is not verified."), ("A_FORSK", lab("A_FORSK"), _people + "Full-time years of researchers.")]
    v += [("P_ANDET_TEK", lab("P_ANDET_TEK"), "P_TOTAL less P_FORSK: technicians and others."), ("A_ANDET_TEK", lab("A_ANDET_TEK"), "A_TOTAL less A_FORSK.")] if new else []
    v += [(k, lab(k), _KONC[k].capitalize() + ". " + _bought + (_gone if new and k != "K_DK_GTS" else "")) for k in SUPPLIERS + (CONSULTANTS if new else [])]
    if not new:
        return v + [("K_TOTAL", lab("K_TOTAL"), "All research bought: the nine suppliers added up.")]
    return v + [("FUI_ANSATTE", lab("FUI_ANSATTE"), "GF_ANSATTE of FIRM."), ("FUI_HOVED_BRA07", lab("FUI_HOVED_BRA07"), "Industry, six digits of DB07: GF_BRANCHE of FIRM. Text."),
                *((k, lab(k), _short.format(w), (UNSPLIT[0], UNSPLIT[-1])) for k, w in zip(SHORT, ("firms of the same group, here and abroad", "universities", "other firms and consultants"))),
                ("K_ANDRE", lab("K_ANDRE"), _short.format("public institutions and others") + " -9999 from 2019, when Statistics Denmark's list still has the name.", (UNSPLIT[0], LAST))]


SCHEMA = {
    "FUI": ("Virksomheders forskning udvikling innovation tom. 2008", "Research and development in firms, the survey to 2008: one row per firm asked, with a weight. A handful of firms carry the money", "FUI2008", _vars("FUI")),
    "FUI_FORSK": ("Virksomheders forskning udvikling innovation", "Research and development in firms, the yearly survey from 2009: one row per firm asked, with a weight. One file per year. A handful of firms carry the money",
                  "FUI_FORSK2009 ... FUI_FORSK2024", _vars("FUI_FORSK")),
}
TEXT = {"FOU_AFD", "FUI_HOVED_BRA07"}
DATES = set()
name_of = lambda y: f"FUI{y}" if y < NEW else f"FUI_FORSK{y}"
FILES = [name_of(y) for y in range(FIRST, LAST + 1)]
columns = lambda y: [v[0] for v in SCHEMA["FUI" if y < NEW else "FUI_FORSK"][3] if len(v) < 4 or v[3][0] <= y <= v[3][1]]


class Firm:
    __slots__ = ("cvr", "employees", "fte", "pay", "turnover", "branche", "division")

    def __init__(self, r):       # a row of FIRM
        self.cvr, self.employees, self.fte, self.pay, self.turnover, self.branche = r[0], r[1], float(r[3]), r[4], r[5], f"{r[11]:06d}"
        self.division = r[11] // 10000


def firms_of(files):
    """{year: {number: firm}}; after the last FIRM the firms of its last year that still have a job."""
    out = {y: {r[0]: Firm(r) for r in files[f"FIRM{y}"]} for y in range(FIRST, LAST + 1) if f"FIRM{y}" in files}
    last = max(out)
    for y in range(last + 1, LAST + 1):
        jobs = {r[2] for r in files[f"IDAN{y}"]}
        out[y] = {c: f for c, f in out[last].items() if c in jobs}
    return out


def frame_of(firms):
    return {c: f for c, f in firms.items() if f.division in FRAME and f.fte >= (LEAST / 2 if f.division in MORE_RESEARCH else LEAST)}


def level(goal, weight, amounts):
    """The amounts at the level t at which the firms' weighted sum comes nearest to the goal from below; amounts(t) grows with t."""
    lo, hi = -40.0, 40.0
    for _ in range(70):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sum(w * a for w, a in zip(weight, amounts(math.exp(mid)))) < goal else (lo, mid)
    return amounts(math.exp(lo))


def _part(years, x):
    """x of the full-time years of a firm, at least 0.1, so that the years of researchers and of others fit into as many people as all years do."""
    x = max(0.1, min(years, round(x, 1)))
    return x if math.ceil(x) + math.ceil(round(years - x, 1)) <= math.ceil(years) else years if years <= 1 else max(1, int(x))


def seats(n, cells):
    """How many of each cell are asked, at least one of each: {cell: (firms in it, how often)} -> {cell: number}. n in all, if the cells allow it."""
    out = {k: 1 for k in cells}
    while sum(out.values()) < n:
        free = [k for k in cells if out[k] < cells[k][0]]
        if not free:
            break
        out[max(free, key=lambda k: (cells[k][0] * cells[k][1] / (out[k] + 0.5), k))] += 1      # the cell that is furthest behind its share (Sainte-Lague)
    return out


class Survey:
    def __init__(self, G, files, big, rnd):
        self.G, self.big, self.base = G, big, rnd.getrandbits(64)
        self.firms = firms_of(files)
        self.scale = {y: R["people"][str(y + 1)] / len(files[f"BEF{y}12"]) for y in self.firms}
        size, dense = defaultdict(list), Counter()
        for d in self.firms.values():
            for c, f in d.items():
                size[c].append(f.fte)
                dense[c] += 1 if f.division in MORE_RESEARCH else -1
        self.life = {}
        for c, l in size.items():
            r = self.rng(c, "leaning")
            pull = (sum(l) / len(l) + 0.5) ** BY_SIZE * (LEANS_MORE if dense[c] > 0 else 1)
            self.life[c] = tuple(r.expovariate(1) / pull for _ in range(3)), [r.gauss(0, 1) for _ in range(6)], [r.random() for _ in range(4)], [r.gauss(0, 1) for _ in range(len(SUPPLIERS + CONSULTANTS))]

    def rng(self, *what):
        return random.Random(":".join(map(str, (self.base, *what))))

    def choose(self):
        """does, department, buys: {year: the firms of the frame}. Those of the year before first, then the leaning."""
        self.does, self.department, self.buys = {}, {}, {}
        does, department, buys = set(), set(), set()
        for y, firms in sorted(self.firms.items()):
            frame = frame_of(firms)
            most = lambda key, among, before, lean: set(sorted(among, key=lambda c: (c not in before, lean(c), c))[:max(1, round(R[key][str(y)] * len(frame)))])
            does = self.does[y] = most("own_research", frame, does, lambda c: self.life[c][0][0])
            department = self.department[y] = most("department", does, department, lambda c: self.life[c][0][1])
            buys = self.buys[y] = most("bought", frame, buys, lambda c: self.life[c][0][2] / (BUYS_TOO if c in does else 1))

    def asked(self, y):
        """{firm: weight}"""
        frame, cells, out = frame_of(self.firms[y]), defaultdict(list), {}
        for c, f in frame.items():
            if f.fte >= ALWAYS or f.turnover > ONE_BILLION:
                out[c] = 1
            else:
                cells[(f.fte >= 10) + (f.fte >= 50), c in self.does[y], c in self.buys[y]].append(c)
        n = seats(round(R["rows"][str(y)] / self.scale[y]) - len(out), {k: (len(l), ASKED[k[0]] * (2 if k[1] or k[2] else 1)) for k, l in cells.items()})
        for k, l in cells.items():
            for c in sorted(l, key=lambda c: (self.rng(c, y, "asked").random(), c))[:n[k]]:
                out[c] = len(l) / n[k]
        return out

    def rows(self, y):
        firms, weight = self.firms[y], self.asked(y)
        d = {c: Counter() for c in weight}
        for s in SIZES:
            here = sorted(c for c in weight if size_class(firms[c].fte) == s)
            self.own(y, s, [c for c in here if c in self.does[y]], weight, d)
            self.purchases(y, s, [c for c in here if c in self.buys[y]], weight, d)
        lots = [k for k in columns(y) if k.startswith("K_") and k != "K_TOTAL"]
        for c, x in d.items():
            f = firms[c]
            x["U_TOTAL"] = sum(x[k] for k in COSTS)
            x["K_TOTAL"] = sum(x[k] for k in lots)
            x["P_ANDET_TEK"] = x["P_TOTAL"] - x["P_FORSK"]
            x["A_TOTAL"] = round(x["A_FORSK"] + x["A_ANDET_TEK"], 1)
            for k in lots:
                if (k in SUPPLIERS + CONSULTANTS and k != "K_DK_GTS") if y in UNSPLIT else k == "K_ANDRE":
                    x[k] = NOT_ASKED
            x["CVRNR"], x["FUI_ANSATTE"], x["FUI_HOVED_BRA07"], x["FOU_AFD"] = c, f.employees, f.branche, int(c in self.department[y])
            x["CW" if y >= NEW else "CW07"] = round(weight[c], 4)
        return [[d[c][k] for k in columns(y)] for c in sorted(d)]

    def own(self, y, s, who, weight, d):
        """Costs, people and full-time years of the firms of a size that do research."""
        if not who:
            return
        firms, w = self.firms[y], [weight[c] for c in who]
        goal = lambda n: n / self.scale[y]
        z = {c: [self.life[c][1][k] + 0.5 * g for k, g in enumerate(self.rng(c, y, "amounts").gauss(0, 1) for _ in range(6))] for c in who}
        pull = [firms[c].pay * math.exp(WAGE_SPREAD * z[c][0]) for c in who]
        most = [max(1, int(MOST_WAGES * firms[c].pay / 1000)) for c in who]
        wages = level(goal(1000 * R["cost"][s]["30"][str(y)]), w, lambda t: [max(1, min(m, round(t * p))) for m, p in zip(most, pull)])
        for c, v in zip(who, wages):
            d[c]["U_LON"] = v
        for j, (k, code) in enumerate(list(COSTS.items())[1:]):
            has = [self.life[c][2][j] < HAS[code] for c in who]
            part = [v * math.exp(COST_SPREAD * z[c][j + 1]) * (h or not any(has)) for c, v, h in zip(who, wages, has)]
            each = goal(1000 * R["cost"][s][code][str(y)]) / sum(a * b for a, b in zip(w, part))
            for c, p in zip(who, part):
                d[c][k] = round(p * each)
        n = {k: goal(R["persons"][s][k][str(y)]) for k in ("P_TOTAL", "P_FORSK", "A_TOTAL", "A_FORSK")}
        noise = lambda j, sd=PEOPLE_SPREAD: [math.exp(sd * z[c][j]) for c in who]
        # full-time years first, by the wages, so that a year costs much the same in every firm; then the people, enough for the years of researchers and for those of others
        years = level(n["A_TOTAL"], w, lambda t: [max(0.1, min(firms[c].employees, round(t * v * e, 1))) for c, v, e in zip(who, wages, noise(4, YEAR_SPREAD))])
        of_researchers = level(n["A_FORSK"], w, lambda t: [_part(a, t * a * e) for a, e in zip(years, noise(5))])
        people = level(n["P_TOTAL"], w, lambda t: [max(math.ceil(a), min(firms[c].employees, round(t * a * e))) for c, a, e in zip(who, years, noise(4))])
        researchers = level(n["P_FORSK"], w, lambda t: [max(math.ceil(b), min(p - math.ceil(round(a - b, 1)), round(t * p * e))) for a, b, p, e in zip(years, of_researchers, people, noise(5))])
        for c, p, r, a, b in zip(who, people, researchers, years, of_researchers):
            d[c].update(P_TOTAL=p, P_FORSK=r, A_FORSK=b, A_ANDET_TEK=round(a - b, 1))

    def purchases(self, y, s, who, weight, d):
        """What the firms of a size buy, by supplier: each firm's sum by its turnover, each supplier's sum as published."""
        if not who:
            return
        firms, w = self.firms[y], [weight[c] for c in who]
        lots = [k for k in R["suppliers"][s] if R["suppliers"][s][k].get(str(y))]
        column = [1000 * R["suppliers"][s][k][str(y)] / self.scale[y] for k in lots]
        pull = [firms[c].turnover * math.exp(self.rng(c, y, "bought").gauss(0, 0.5) + 0.8 * self.life[c][1][5]) for c in who]
        most = [MOST_BOUGHT * firms[c].turnover / 1000 for c in who]
        total = level(sum(column), w, lambda t: [min(m, t * p) for m, p in zip(most, pull)])
        fits = sum(a * b for a, b in zip(w, total)) / sum(column)
        table = [[math.exp(SUPPLIER_SPREAD * z) for z in self.life[c][3][:len(lots)]] for c in who]
        for _ in range(200):         # so that rows and columns both add up
            for i, row in enumerate(table):
                f = total[i] / sum(row)
                table[i] = [v * f for v in row]
            for j in range(len(lots)):
                f = fits * column[j] / sum(a * row[j] for a, row in zip(w, table))
                for row in table:
                    row[j] *= f
        for c, row in zip(who, table):
            for k, v in zip(lots, row):
                d[c][k] = round(v)


def after(G, files, big, rnd):
    """The register, made once FIRM is there."""
    s = Survey(G, files, big, rnd)
    s.choose()
    n = 0
    for y in s.firms:
        rows, name = s.rows(y), name_of(y)
        with open(os.path.join(G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(columns(y))
            w.writerows(rows)
        big[name] = len(rows)
        n += len(rows)
    print(f"   the survey of research: {n:,} rows in {len(s.firms)} years; {len(s.does[FIRST])} to {len(s.does[LAST])} firms of the frame do research", flush=True)


def checks(G, files, big):
    """What must hold in the files, read back from disk. The run stops if one fails."""
    assert sorted(n for n in big if n.rstrip("0123456789") in SCHEMA) == sorted(FILES), "research: a file is missing or too many"
    assert all(v[0] in _LIST[reg] for reg in SCHEMA for v in SCHEMA[reg][3]), "research: a name that is not in Statistics Denmark's list"
    firms = firms_of(files)
    for y in range(FIRST, LAST + 1):
        name, frame = name_of(y), frame_of(firms[y])
        with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.DictReader(fh)
            assert rd.fieldnames == columns(y), f"{name}: columns"
            rows = {r["CVRNR"]: r for r in rd}
        assert len(rows) == big[name] and set(rows) <= set(frame), f"{name}: rows, or a firm that is not in the frame"
        assert {c for c, f in frame.items() if f.fte >= ALWAYS or f.turnover > ONE_BILLION} <= set(rows), f"{name}: a firm that is always asked"
        w = {c: float(r["CW" if y >= NEW else "CW07"]) for c, r in rows.items()}
        assert min(w.values()) >= 1 and all(w[c] == 1 for c in rows if frame[c].fte > WEIGHT_ONE) and abs(sum(w.values()) - len(frame)) < 0.01 * len(rows), f"{name}: weights"
        for c, r in rows.items():
            own = sum(int(r[k]) for k in COSTS)
            assert (own > 0) == (int(r["P_TOTAL"]) > 0) == (float(r["A_TOTAL"]) > 0) and (r["FOU_AFD"] == "0" or own), f"{name}: {c}: research without people, or people without"
            assert int(r.get("U_TOTAL", own)) == own and float(r["A_FORSK"]) <= int(r["P_FORSK"]) <= int(r["P_TOTAL"]) <= max(1, frame[c].employees) and float(r["A_TOTAL"]) <= int(r["P_TOTAL"]), f"{name}: {c}: people"
            assert int(r["U_LON"]) <= max(1, MOST_WAGES * frame[c].pay / 1000), f"{name}: {c}: wages above half of the pay"
