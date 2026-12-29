"""Firms across the border, for the firms of FIRM: FATI 2008 to 2020 and IFATS 2009 to 2021 (firms here that are owned abroad), OFATS 2009 to 2024 (what firms here own abroad).

Drawn for firms that are already there, with random numbers of its own, so the files of the other registers stay exactly as they were. **An owner abroad means nothing here:** the
draw reads a firm's section and its size (full-time employees, the mean over all its years, so that nothing happens in the year of a take-over), never its pay. Foreign-owned firms pay
more only as far as large firms do. In a build without the planted effect FIRM has other firms, so these files differ too.

Published (fetch_foreign_firms.py has the tables, the addresses and the terms; the numbers are in foreign_firms.json): the share of firms and of full-time employees in foreign hands by eight
industries and year; foreign-controlled firms by country of the owner; affiliates abroad by country, by region and industry, and their employees by industry; the industry of the parents.
**The number of parents is "about 5,000", in a text without a year.** Which firms are in OFATS rests on that one number.
STYLISED, set by hand:
- Only public and private limited companies (COMPANIES, JUR_VIRK_FORM 60 and 80) are owned abroad; a municipality has no affiliates abroad. Partnerships, funds and branches of foreign companies, which can be foreign too, are not told apart in FIRM.
- Who is owned abroad: a number fixed for life against the firm's size; how much size counts is set for each industry so that the published share of employees is met. A firm once foreign-owned stays so
  until it closes. In 2015 the published number of firms rises by two thirds, because the statistics changed.
- The owner's country: drawn by the published number of firms, whatever the industry and size, and kept.
- Who is a parent: the largest firms of a section first, loosely (BY_SIZE). A parent stays one until it closes.
- How many affiliates (AFFILIATES_BY_SIZE, AFFILIATES_SPREAD); that so many are in a country and industry where the parent has one already (REPEAT, near the published rows per affiliate); how many
  employees an affiliate has around the mean of its industry (EMPLOYEES_SPREAD). An affiliate keeps its country and industry; their number follows the published total.
- The letter of the industry inside a published group: by Eurostat's affiliates by section.
Few parents, so one firm can decide an average: **do not study the size of affiliates.**
Not here: DS_OMSDKK, DS_OMKPERSONALEDKK and DS_INVESTMATDKK (no published number), SYS_LEVERANCE_ID.
Not verified: what the real files look like; that UCI_LAND in IFATS has the codes of FATI; that DS_BRANCHEKODE is a letter in the file, as in the value set of its page, and DS_LANDEKODE two letters."""
import csv, json, math, os, random
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "foreign_firms.json"), encoding="utf-8"))
_LIST = {reg: {v[0]: v for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("FATI", "IFATS", "OFATS")}
FATI, IFATS, OFATS = (2008, 2020), (2009, 2021), (2009, 2024)

# ---------- what is set by hand (STYLISED) ----------
BY_SIZE = 1.0                    # the leaning to be a parent grows with the number of employees to this power
AFFILIATES_BY_SIZE, AFFILIATES_SPREAD = 0.4, 0.8
REPEAT = 0.2
EMPLOYEES_SPREAD = 1.5           # sd of the logarithm
COMPANIES, MUNICIPALITY = (60, 80), 250          # JUR_VIRK_FORM
MOST_PARENTS = 0.5               # of the firms of a section

GROUP = {**dict.fromkeys("BCDE", "2"), "F": "3", **dict.fromkeys("GHI", "4"), "J": "5", "K": "6", "L": "7", "M": "8", "N": "8"}      # sections of DB07 -> industries of IFATSF1; the rest X1
OUT_GROUP = {**GROUP, "O": "9", "P": "9", "Q": "9", "R": "10", "S": "10"}                                                             # -> industries of OFATS1
_REGION = {"F2": "AE AF AM AZ BD BH BN BT CN GE HK ID IL IN IQ IR JO JP KG KH KP KR KW KZ LA LB LK MM MN MO MV MY NP OM PH PK PS QA SA SG SY TH TJ TM TW UZ VN YE", "E8": "US CA GL BM",
           "E9PF1": "AG AI AN AR AW BB BO BQ BR BS BZ CL CO CR CU CW DM DO EC GD GT GY HN HT JM KN KY LC MX NI PA PE PY SR SV SX TC TT UY VC VE VG VI", "F7": "AU FJ GU MH NC NZ PG WS TF",
           "E4": "AO BF BI BJ BW CD CF CG CI CM CV DJ DZ EG ET GA GH GM GN GQ GW KE LR LS LY MA MG ML MR MU MW MZ NA NE NG RW SC SD SL SN SO SS SZ TD TG TN TZ UG ZA ZM ZW",
           "D2": "AT BE DE ES FI FR GR IE IT LU NL PT SE GB", "V1MD2": "BG CY CZ EE HR HU LT LV MT PL RO SI SK"}
REGION = {c: k for k, l in _REGION.items() for c in l.split()}                       # every other country: Europe outside the EU

lab = lambda reg, v: _LIST[reg][v][1]
SCHEMA = {
    "FATI": ("Udenlandsk ejede firmaer (inwardsfats)",
             "Firms with an owner abroad: one row per firm. One file per year. A firm of FIRM that is not in the file is in Danish hands",
             "FATI2008 ... FATI2020", [
        ("CVRNR", lab("FATI", "CVRNR"), "The firm, in FIRM of the same year. How many firms and employees an industry has here is published; which firm is STYLISED, by size."),
        ("UCI_LAND", lab("FATI", "UCI_LAND"), "Country of the ultimate owner, two letters (GB, GR ...). By the published number of firms from each country; which firm is STYLISED."),
    ]),
    "IFATS": ("Udenlandsk ejede firmaer (Inwardsfats)",
              "Firms with an owner abroad, the register that follows FATI: the same firms and countries, one row per firm. One file per year",
              "IFATS2009 ... IFATS2021", [
        ("HOVED_CVR_NR", lab("IFATS", "HOVED_CVR_NR"), "The firm: equal to CVRNR in FIRM. In the real file it is as a rule the legal unit too; in single cases several units are joined under one number."),
        ("UCI_LAND", lab("IFATS", "UCI_LAND"), "Country of the ultimate owner, as in FATI (UCI Country code). That the codes are the same is not verified."),
    ]),
    "OFATS": ("Danske datterselskaber i udlandet",
              "What firms here own abroad: one row per firm, country and industry of the affiliates. One file per year. How many firms have affiliates rests on one published number without a year (about 5,000 in Denmark)",
              "OFATS2009 ... OFATS2024", [
        ("CVRNR", lab("OFATS", "CVRNR"), "The parent, in FIRM of the same year; FIRM ends in 2022, so 2023 and 2024 have firms of FIRM2022 that still have a job in IDAN. STYLISED: which firm."),
        ("DS_LANDEKODE", lab("OFATS", "DS_LANDEKODE"), "Country of the affiliates, two letters. By the published number of affiliates; which parent is STYLISED."),
        ("DS_BRANCHEKODE", lab("OFATS", "DS_BRANCHEKODE"), "Industry of the affiliates: the section of DB07, one letter, as in the value set of the variable's page. By region as published."),
        ("DS_SELSKABER", lab("OFATS", "DS_SELSKABER"), "Affiliates of the firm in the country and industry. Their sum follows the published number."),
        ("DS_ANSATTE", lab("OFATS", "DS_ANSATTE"), "Their employees. The mean by industry is published; how they are spread is STYLISED."),
    ]),
}
TEXT = {"HOVED_CVR_NR", "UCI_LAND", "DS_LANDEKODE", "DS_BRANCHEKODE"}
DATES = set()
COLS = {reg: [v[0] for v in s[3]] for reg, s in SCHEMA.items()}
FILES = [f"FATI{y}" for y in range(FATI[0], FATI[1] + 1)] + [f"IFATS{y}" for y in range(IFATS[0], IFATS[1] + 1)] + [f"OFATS{y}" for y in range(OFATS[0], OFATS[1] + 1)]


def pick(weights, u):
    """The key at the share u of the running sum of the weights ({key: weight}, in the order of the keys)."""
    keys = sorted(weights)
    x = u * sum(weights.values())
    for k in keys:
        x -= weights[k]
        if x < 0:
            return k
    return next(k for k in reversed(keys) if weights[k] > 0)


class Firms:
    def __init__(self, G, files, big, rnd):
        self.G, self.files, self.big, self.base = G, files, big, rnd.getrandbits(64)
        self.rows = {y: {r[0]: (float(r[3]), r[13]) for r in files[f"FIRM{y}"]} for y in range(FATI[0], OFATS[1] + 1) if f"FIRM{y}" in files}      # year -> firm: full-time employees, section
        self.last = max(self.rows)
        self.form = {r[0]: r[14] for y in self.rows for r in files[f"FIRM{y}"]}          # a firm keeps its legal form
        size, section = defaultdict(list), defaultdict(Counter)
        for d in self.rows.values():
            for c, (n, s) in d.items():
                size[c].append(n)
                section[c][s] += 1
        self.mean = {c: sum(l) / len(l) for c, l in size.items()}
        self.section = {c: min(n, key=lambda s: (-n[s], s)) for c, n in section.items()}
        self.there = {y: set(d) for y, d in self.rows.items()}
        for y in range(self.last + 1, OFATS[1] + 1):             # FIRM has ended: the firms of its last year that still have a job
            self.there[y] = self.there[self.last] & {r[2] for r in files[f"IDAN{y}"]}

    def rng(self, *what):
        return random.Random(":".join(map(str, (self.base, *what))))

    def write(self, name, rows):
        with open(os.path.join(self.G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(COLS[name[:-4]])
            w.writerows(rows)
        self.big[name] = len(rows)


def owned_abroad(f):
    """{year: {firm: country}}"""
    years = range(FATI[0], IFATS[1] + 1)
    cells, luck = defaultdict(list), {}
    for c in sorted(f.mean):
        g = GROUP.get(f.section[c], "X1")
        cells[g].append(c)
        r = f.rng(c, "owner")
        luck[c] = r.expovariate(1), r.random()
    start = {}
    for g, firms in sorted(cells.items()):
        up = f.rng(g, "round").random()

        def run(power):
            """The first year of each firm in foreign hands, and the employees there are too many or too few of."""
            can = [c for c in firms if f.form[c] in COMPANIES]
            score = {c: luck[c][0] / (f.mean[c] + 0.5) ** power for c in can}
            order, first, miss = sorted(can, key=lambda c: (score[c], c)), {}, 0.0
            for y in years:
                here, all_ = [c for c in order if c in f.there[y]], [c for c in firms if c in f.there[y]]          # the published shares are of all firms
                n, m, e, k = K["foreign_owned"][str(y)][g]
                want = int(m / n * len(all_) + up) - sum(c in first for c in here)
                for c in here:
                    if want <= 0:
                        break
                    if c not in first:
                        first[c] = y
                        want -= 1
                miss += sum(f.rows[y][c][0] for c in here if c in first) - k / e * sum(f.rows[y][c][0] for c in all_)
            return first, miss
        best = min((abs(run(p / 20)[1]), p) for p in range(-10, 41))[1]
        start.update(run(best / 20)[0])
    countries = {y: {c: v.get(str(y), 0) for c, v in K["owner_countries"].items()} for y in years}
    for y in years:                                              # Eurostat has nothing for Denmark in 2018: the year before
        if not any(countries[y].values()):
            countries[y] = countries[y - 1]
    land = {c: pick(countries[y], luck[c][1]) for c, y in start.items()}
    return {y: {c: land[c] for c in sorted(f.there[y]) if start.get(c, 9999) <= y} for y in years}


def owns_abroad(f):
    """{year: {(firm, country, industry): [affiliates, employees]}}"""
    years = range(OFATS[0], OFATS[1] + 1)
    people = {y: len(f.files[f"BEF{y}12"]) / K["people"][str(y + 1)] for y in years}
    parents_dk, luck, cells = K["parents_by_section"], {}, defaultdict(list)
    for c in sorted(f.mean):
        r = f.rng(c, "parent")
        luck[c] = r.expovariate(1) / (f.mean[c] + 0.5) ** BY_SIZE, (f.mean[c] + 0.5) ** AFFILIATES_BY_SIZE * math.exp(AFFILIATES_SPREAD * r.gauss(0, 1)), r.random()
        if f.form[c] != MUNICIPALITY:
            cells[f.section[c]].append(c)
    keys, up, run = sorted(parents_dk), {}, 0.0
    for s in keys:                                               # whole firms, rounded so that the running sum over the sections stays right
        m = K["parents"] * people[years[0]] * parents_dk[s] / sum(parents_dk.values())
        up[s] = math.floor(run + m + 0.5) - math.floor(run + 0.5)
        run += m
    places = {c: v for c, v in K["affiliates_by_country"].items() if all(v.get(str(y)) for y in years)}
    weight = {c: sum(v.values()) for c, v in places.items()}
    sections, by_industry = K["affiliates_by_section"], K["affiliates_by_industry"]
    old_eu = Counter()
    for k in ("D2", "V1MD2", "V5"):
        old_eu.update(K["industries_by_region"][k])
    mix = {**K["industries_by_region"], "D2": old_eu, "V1MD2": old_eu}
    other = {k: sum(v[0] for v in by_industry[k].values()) for k in ("3", "9", "10")}
    book = {}

    def affiliate(c, k):
        """Country, industry and size of a parent's affiliate number k, for life."""
        if (c, k) not in book:
            r = f.rng(c, "affiliate", k)
            u = [r.random() for _ in range(6)]
            land = pick(weight, u[0])
            g = pick(mix[REGION.get(land, "E1MV1")], u[1])
            if g == "3910":
                g = pick(other, u[2])
            letters = {s: n for s, n in sections.items() if OUT_GROUP.get(s) == g}
            size = math.exp(EMPLOYEES_SPREAD * r.gauss(0, 1) - EMPLOYEES_SPREAD ** 2 / 2)
            if k and u[4] < REPEAT:                              # beside one it has already
                land, s = affiliate(c, int(u[5] * k))[:2]
            else:
                s = pick(letters, u[3])
            book[c, k] = land, s, size
        return book[c, k]
    parents, out = [], {}
    for y in years:
        now = []
        for s in keys:
            here = [c for c in cells[s] if c in f.there[y]]
            now += sorted(here, key=lambda c: (c not in parents, luck[c][0], c))[:min(up[s], int(MOST_PARENTS * len(here)))]
        parents = set(now)
        goal, lo, hi = K["affiliates"][str(y)] * people[y], 0.0, 1e6
        number = lambda t: {c: max(1, int(t * luck[c][1] + luck[c][2])) for c in sorted(parents)}
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if sum(number(mid).values()) < goal else (lo, mid)
        rows = {}
        for c, n in number(hi).items():
            for k in range(n):
                land, s, size = affiliate(c, k)
                n_dk, e_dk = by_industry[OUT_GROUP[s]][str(max(y, 2010))]
                row = rows.setdefault((c, land, s), [0, 0.0])
                row[0] += 1
                row[1] += size * e_dk / n_dk
        out[y] = {k: [n, round(e)] for k, (n, e) in sorted(rows.items())}
    return out


def after(G, files, big, rnd_in, rnd_out):
    """The registers, made once FIRM is there: rnd_in for FATI and IFATS, rnd_out for OFATS."""
    f = Firms(G, files, big, rnd_in)
    into = owned_abroad(f)
    for y, d in into.items():
        for reg, (a, b) in (("FATI", FATI), ("IFATS", IFATS)):
            if a <= y <= b:
                f.write(f"{reg}{y}", list(d.items()))
    f.base = rnd_out.getrandbits(64)
    out = owns_abroad(f)
    for y, d in out.items():
        f.write(f"OFATS{y}", [[*k, *v] for k, v in d.items()])
    print(f"   firms across the border: owned abroad {len(into[FATI[0]])} to {len(into[IFATS[1]])} a year; with affiliates abroad {len({k[0] for k in out[OFATS[0]]})} to {len({k[0] for k in out[OFATS[1]]})}, "
          f"rows {sum(map(len, out.values())):,}", flush=True)


def checks(G, files, big):
    """What must hold in the files, read back from disk. The run stops if one fails."""
    assert sorted(n for n in big if n.rstrip("0123456789") in SCHEMA) == sorted(FILES), "firms across the border: a file is missing or too many"
    assert all(v in _LIST[reg] for reg in SCHEMA for v in COLS[reg]), "firms across the border: a name that is not in Statistics Denmark's list"
    firm = {y: {r[0] for r in files[f"FIRM{y}"]} for y in range(FATI[0], OFATS[1] + 1) if f"FIRM{y}" in files}
    last, before = max(firm), {}
    for name in FILES:
        reg, y = name[:-4], int(name[-4:])
        with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            assert next(rd) == COLS[reg], f"{name}: columns"
            rows = list(rd)
        jobs = {r[2] for r in files[f"IDAN{y}"]} if y > last else None
        assert len(rows) == big[name] and rows, f"{name}: rows"
        assert all(r[0] in firm[min(y, last)] and (jobs is None or r[0] in jobs) for r in rows), f"{name}: a firm that is not there"
        if reg == "OFATS":
            assert len({tuple(r[:3]) for r in rows}) == len(rows), f"{name}: a row twice"
            assert all(K["affiliates_by_country"][r[1]].get(str(y)) and r[2] in OUT_GROUP and int(r[3]) >= 1 and int(r[4]) >= 0 for r in rows), f"{name}: a value"
        else:
            d = dict(rows)
            assert len(d) == len(rows) and all(c in K["owner_countries"] for c in d.values()), f"{name}: a firm twice, or a country"
            assert before.setdefault(y, d) == d, f"{name}: not the firms of FATI{y}"
            assert all(d.get(c) == land for c, land in before.get(y - 1, {}).items() if c in firm[y]), f"{name}: an owner that changes"
