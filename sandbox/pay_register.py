"""Pay and jobs for the population that generate.py simulates: the pay statistics LONN (2009 to 2024) and LON (to 2010, the older names), FIDA, the key from person to firm (to 2024), and DREAM's
months of work (one file). They are written out of the jobs that are already there: IDAN, the months in BFL, FIRM, BEF and IND. The files of the other registers stay exactly as they were.

**One thing is drawn: whether a job is paid by the hour or by a salary (AFLFORM), by the published share of the sector and main group of occupation.** It follows nothing else (not pay, age, sex, births or illness),
and nothing follows it but the published make-up of the pay. FIDA and DREAM draw nothing. Because wages and hours are those of IDAN, a planted effect on wages is in LON and LONN too.

Names: Statistics Denmark's list. Meanings and formulas: https://www.dst.dk/da/Statistik/dokumentation/Times/loenstatistik (one page a variable) and, for DREAM, STAR's manual, version 51
(https://www.dst.dk/ext/36881106234/0/forskning/DREAM-Manual-Version-51--pdf). Numbers: fetch_pay.py puts them into pay.json and says what each source allows.

LON and LONN. In are the jobs of IDAN in the public sector and in private firms with 10 or more full-time employees, without farms, that last more than a month and take more than 8 hours a week
(documentation of the structure of earnings, https://www.dst.dk/en/Statistik/dokumentation/documentationofstatistics/structure-of-earnings; the 8 hours are not verified).
- By Statistics Denmark's formulas: hours worked (TIMPRAE), basic pay (BASIS_PRAE), and pay an ordinary hour (_STAND) with one formula for each sector and form of pay.
- OPRANDEL is 1 for all, by the formula of its page: no job that the statistics cover is missing here.
- Published: the parts of the pay by sector, main group of occupation and form of pay; hours absent by sector, sex, main group and, for private firms, form of pay.
STYLISED, as in generate.py:
- the pay in IDAN (broad, without ATP) is all pay but pension, and pension is the published share on top of it;
- 25 days of holiday a year for everybody; overtime hours: the overtime payment is half the basic hourly pay; somebody without a full week has holidays in proportion;
- the sector: a firm is public if its legal form is a municipality, or its industry is public administration and its form is not a private one; then state (842, 8542), region (861) or municipality by industry;
- the parts of 2010 and the absence of 2013 stand for the years before them; a form of pay stays as long as somebody has the same job and occupation; no trainees and nobody with special responsibility.

DREAM is one row for everybody who from the first year on had a month of wages or, by the year, a benefit to live on. **The weeks (Y_...) are not here**: Datamark holds benefits by year, and weeks would be invented.
Code that asks for them stops, which is better than weeks that look real.

Not verified: the 8 hours; what one row of the real FIDA is; decimals of all amounts and hours and of GRAD, and whether GRAD is a number; that BFER holds the special holiday allowance (FERIE_SH's page says so for the hourly amount);
how DREAM counts the United Kingdom (its list of western countries leaves it out; Statistics Denmark's, which the manual refers to, has it).
Not here, although in the real registers: DSEJER (codes on no page), ANSFORM, HGRP, MKOM, ALPOSNR, SEKTORKODE, SENR, PRODNR, FUNKKOD, OK_NR; the weeks of DREAM and everything on
unemployment insurance, VIRKFORM, KON and CIVILSTAND (codes not in the manual, or not simulated)."""
import csv, json, os, random
from array import array
from collections import Counter, defaultdict
from datetime import date, timedelta
import experience as EXP
import more_registers as MORE

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "pay.json"), encoding="utf-8"))
_LIST = {reg: d for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("LON", "LONN", "FIDA", "DREAM")}
_LABEL = {(reg, v[0]): v[1] for reg, d in _LIST.items() for v in d["variables"]}
WEST = set(K["west"])
LON_LAST, LONN_FIRST, IDA_LAST = 2010, 2009, 2024          # the last file of LON, the first of LONN; FIDA and LONN end with IDAN here (LONN is there for 2025 in reality)

# ---------- what is set by hand (STYLISED) ----------
SMALLEST = 10                   # full-time employees of a private firm (documented)
LONGER_THAN, MORE_THAN = 31, 8  # days of a job (documented: more than a month), hours a week (not verified)
HOLIDAY = 25                    # days a year
SUPPLEMENT = 0.5                # the overtime payment is this share of the basic hourly pay
FULL_WEEK, FULL_DAY = 37, 7.4
FULL_YEAR, FULL_MONTH = 1924, 160.33
PRIVATE_FORMS = {10, 30, 60, 80, 130}          # JUR_VIRK_FORM: sole proprietorship, partnership, A/S, ApS, co-operative
MUNICIPALITY = 250
BEDE_DAY_LAST = 2023            # the fourth Friday after Easter was a public holiday until this year (law no. 214 of 6 March 2023)

SHARES = ("OVERTID", "FRAV", "GENE", "PERSGODE", "PENSION", "UREGELM")
BENEFITS = ("KONTHJ", "ADAGP", "BDAGP", "STIP", "EFTLOEN", "OFFPENS_EFTERLON_13", "ARBLHUMV")

_ID = [("PNR", "Person identifier."), ("ARBNR", "Number of the workplace, as in IDAN."), ("CVRNR", "Number of the firm, as in IDAN and FIRM.")]
_HEAD = _ID + [
    ("TAAR", "Year of the file."),
    ("REF_FRADATO", "First day of the job in the year: the first day of its months in BFL."),
    ("REF_TILDATO", "Last day of the job in the year: the last day of its months in BFL."),
    ("ALDER_LON", "Age: in the middle of the year (1 July) in the private sector, in the middle of the job in the public one, as documented."),
    ("FUNK", "Occupation, six-digit DISCO-08, as VMO_DISCO_KODE in BFL. The real files have an older classification (DISCOLOEN 2004) before 2010; here DISCO-08 in every year."),
    ("SEKTOR", "Text: 1 private, 2 state, 3 municipality (and region to 2012), 4 region (from 2013). One for each firm and year. STYLISED: by legal form and industry of the firm. The public sector is much too small here and no firm is a region, so do not study sectors."),
    ("BRAARB", "Industry of the workplace, text of six digits (DB07), as in BFL."),
    ("KOMARB", "Municipality of the workplace, text of three digits, as in BFL."),
    ("BRAFIR", "Industry of the firm, text of six digits: GF_BRANCHE in FIRM. After 2022, when FIRM ends, that of 2022; empty for firms that are new since."),
    ("KOMFIR", "Municipality of the firm, text of three digits: JUR_BEL_KOM_KODE in FIRM, with the same gap."),
    ("BESKARB", "Employees of the workplace: main jobs at the end of November (ANTNOV in IDAS)."),
    ("BESKFIR", "Employees of the firm: main jobs at the end of November (GF_ANSATTE in FIRM)."),
    ("AFLFORM", "Text: 0 salary, 1 paid by the hour. Drawn by the published share of the sector and main group of occupation; it stays as long as the job and the occupation. It follows nothing else, not even age, although two in three of the young are paid by the hour in Denmark."),
    ("JOBST", "Text: 3 for managers (occupations that begin with 1), else 9. Empty for municipalities before 2010, as documented. 1 (trainees) and 5 (special responsibility) do not occur."),
    ("OFFNTGRP", "Text, by Statistics Denmark's formula from FUNK, JOBST and age: 1 ordinary employees, 2 managers, 6 young people (13 to 17), 9 others (armed forces). Empty for municipalities before 2009."),
    ("TIMBET", "Paid hours: LOENTIMER of the job in IDAN."),
    ("TIMNORM", "Ordinary hours: TIMBET less TIMOVER."),
    ("TIMOVER", "Overtime hours. STYLISED: as many as the overtime payment buys at half the basic hourly pay."),
    ("TIMSH", "Hours of public holidays: 7.4 for every public holiday on a weekday inside the job, times the share of a full week."),
    ("TIMFRA", "Paid hours absent: the published share for the sector, sex and main group of occupation, the same for everybody in the group. Without leave after a birth, which the real variable has. It is flat: it follows no illness and no birth."),
    ("TIMPRAE", "Hours worked: TIMNORM + TIMOVER - TIMFRA - TIMSH - holidays, as documented. Holidays: 25 days a year for everybody (STYLISED)."),
    ("TIMUGE", "Ordinary hours a week: TIMNORM over the weeks of the job."),
]
_WEIGHT = ("OPRANDEL", "1. There is one value here, so it cannot be analysed: every job the statistics cover is in the file, so each stands for itself, and it is 1 for the public sector in the real files too. For private firms Statistics Denmark works it out by industry and size as jobs in the business register over jobs in the statistics (1.11, say). Its own weight is OPRANDEL x TIMPRAE: use it in your code.")
_PART = "The published share of FORTJ_PRAE for the sector, main group of occupation and form of pay. "
_PR = [
    ("BESKBROK", "Share of a full-time year: TIMNORM divided by 1,924."),
    ("FORTJ_PRAE", "Earnings an hour worked, pension included: (BREDT_LOEN_BELOEB - ATP_BELOEB of the job in IDAN) / (1 - share of pension) / TIMPRAE."),
    ("PENSION_PRAE", _PART + "Pension with ATP."),
    ("FRAV_PRAE", _PART + "Pay while absent."),
    ("GENE_PRAE", _PART + "Payment for inconvenient hours, without overtime."),
    ("OVERTID_PRAE", _PART + "Overtime payment."),
    ("PERSGODE_PRAE", _PART + "Benefits in kind."),
    ("UREGELM_PRAE", _PART + "Irregular payments such as bonuses."),
    ("FERIE_PRAE", _PART + "Pay during holidays; a part of BASIS_PRAE."),
    ("SFG_PRAE", "Special holiday allowance; a part of BASIS_PRAE. The published share, for salaries only, else empty, as the page says. For people paid by the hour Statistics Denmark works out a made-up one to compare pay: it is in FORTJ_STAND here (the share for salaries), and in no column."),
    ("BASIS_PRAE", "Basic earnings an hour worked: FORTJ_PRAE less OVERTID_PRAE, FRAV_PRAE, GENE_PRAE, PERSGODE_PRAE, PENSION_PRAE and UREGELM_PRAE, as documented."),
    ("FORTJ_STAND", "Earnings an ordinary hour, by Statistics Denmark's formula for the sector and the form of pay: without payment for overtime and absence."),
    ("BASIS_STAND", "Basic earnings an ordinary hour: over TIMBET - TIMFRA - TIMOVER."),
    ("GENE_STAND", "Payment for inconvenient hours over TIMBET."),
    ("PENSION_STAND", "Pension over TIMBET (private) or TIMBET - TIMOVER (public)."),
    ("PERSGODE_STAND", "Benefits in kind over TIMBET - TIMOVER."),
    ("UREGELM_STAND", "Irregular payments over TIMBET - TIMOVER."),
    ("SFG_STAND", "Special holiday allowance over TIMBET - TIMOVER; for salaries only, else empty."),
    ("MAANED_STAND", "Earnings an ordinary month: 160.33 times FORTJ_STAND."),
    _WEIGHT,
]
_YEAR = "Kroner a year: {} times TIMPRAE."
_OLD = [
    ("GW", "Earnings an hour worked: FORTJ_PRAE in LONN."), ("W_ABS", "Pay while absent an hour worked: FRAV_PRAE in LONN."), ("PENSION", "Pension an hour worked: PENSION_PRAE in LONN."),
    ("PERSGODE", "Benefits in kind an hour worked: PERSGODE_PRAE in LONN."), ("GENE", "Payment for inconvenient hours and overtime an hour worked: GENE_PRAE + OVERTID_PRAE in LONN."),
    ("SFTJ", _YEAR.format("GW") + " Earnings with pension."), ("BFRA", _YEAR.format("W_ABS")), ("PENS", _YEAR.format("PENSION")), ("PGOD", _YEAR.format("PERSGODE")), ("GTIL", _YEAR.format("GENE")),
    ("BFER", "Kroner a year: pay during holidays with the special holiday allowance, FERIE_PRAE + SFG_PRAE in LONN times TIMPRAE; by the hour FERIE_PRAE alone. That the allowance belongs here is read off the page of FERIE_SH."),
    ("UREGLM", "Kroner a year: irregular payments, UREGELM_PRAE in LONN times TIMPRAE. They are inside SMFTJ."),
    ("SMFTJ", "Kroner a year: SFTJ less GTIL, BFRA, BFER, PGOD and PENS, as papers' code builds it for the years of LONN. No page describes it."),
    ("TIMFERIE", "Hours of holidays: 25 days a year, times the share of a full week (STYLISED)."),
    _WEIGHT,
]
_MONTH = {
    "BRANCHE": "Industry (DB07, text of six digits) of the job with the most pay in {}; empty without a job.",
    "ARBSTED": "Municipality (text of three digits) of that workplace in {}; empty without a job.",
    "GRAD": "Share of full-time work in {}: hours over 160.33, at most 1 for a job, added up over the jobs; empty without a job.",
}


def label(reg, v):
    return _LABEL[reg, v]


def dream_schema(first, last):
    return [("PNR", label("DREAM", "PNR"), "Person identifier."),
            ("FOEDDT", label("DREAM", "FOEDDT"), "The first day of the month of birth, as the manual says; the birthday is FOED_DAG in BEF."),
            ("STATSBORGERSKAB", label("DREAM", "STATSBORGERSKAB"), "Citizenship, text: 1 Danish, 2 a western country, 3 another. From STATSB in BEF."),
            ("HERKOMST", label("DREAM", "HERKOMST"), "Origin, text: 1 Danish, 2 immigrant and 3 descendant from a western country, 4 immigrant and 5 descendant from another. From IE_TYPE and OPR_LAND in BEF."),
            *((f"NYKOM{y}", label("DREAM", f"NYKOM{y}"), f"Municipality at the end of {y}, as KOM in BEF; for somebody who died that year, the one of the December before.") for y in range(first, last + 1)),
            *((f"{v}_{y}_{m:02d}", label("DREAM", f"{v}_{y}_{m:02d}"), text.format(f"{y}-{m:02d}")) for v, text in _MONTH.items() for y in range(first, last + 1) for m in range(1, 13))]


def schema(first, last):
    """The four registers for a population that is simulated from `first` to `last`."""
    t = lambda reg: _LIST[reg]["title"]
    v = lambda reg, cols: [(c, label(reg, c), text) for c, text in cols]
    old = [c for c in _HEAD if c[0] != "FUNK"] + [c for c in _HEAD if c[0] == "FUNK"]
    return {
        "LON": (t("LON"), "The pay statistics under their older names, closed in 2010: one row per job in the public sector or in a private firm with 10 or more full-time employees, without farms, that lasts more than a month. "
                "The jobs and numbers of 2009 and 2010 are those of LONN", f"LON{first} ... LON{LON_LAST}", v("LON", old + _OLD)),
        "LONN": (t("LONN"), "The pay statistics (structure of earnings) with the concepts of 2009: one row per job in the public sector or in a private firm with 10 or more full-time employees, without farms, that lasts more than a month and takes more than 8 hours a week. "
                 "Pay and hours are those of the job in IDAN; how the pay is made up follows published shares", f"LONN{max(first, LONN_FIRST)} ... LONN{min(last, IDA_LAST)}", v("LONN", _HEAD + _PR)),
        "FIDA": (t("FIDA"), "The key from person to workplace and firm: one row per row of IDAN, with dates", f"FIDA{first} ... FIDA{min(last, IDA_LAST)}", v("FIDA", _ID + [
            ("FRA_DATO", "First day of the job in the year, from its months in BFL; 1 January for the self-employed."), ("TIL_DATO", "Last day of the job in the year; 31 December for the self-employed.")])),
        "DREAM": (t("DREAM"), f"The labour market authority's file, without its weeks: one row per person who worked or had a benefit to live on since {first}, with the industry, the municipality and the degree of work of every month. "
                  "The weekly benefits (Y_...) are not here", f"DREAM{last}12", dream_schema(first, last)),
    }


TEXT = {"FUNK", "SEKTOR", "BRAARB", "KOMARB", "BRAFIR", "KOMFIR", "AFLFORM", "JOBST", "OFFNTGRP", "STATSBORGERSKAB", "HERKOMST"}
DATES = {"REF_FRADATO", "REF_TILDATO", "FRA_DATO", "TIL_DATO", "FOEDDT"}


def extend(SCHEMA, first, last):
    """Add the four registers to generate.py's list; the months of DREAM are text but for the degree of work."""
    new = schema(first, last)
    SCHEMA.update(new)
    TEXT.update(v[0] for v in new["DREAM"][3] if v[0].startswith(("BRANCHE_", "ARBSTED_")))


def easter(y):
    """Easter Sunday (the anonymous Gregorian computus)."""
    a, (b, c) = y % 19, divmod(y, 100)
    (d, e), (i, k) = divmod(b, 4), divmod(c, 4)
    h = (19 * a + b - d - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    l = (32 + 2 * e + 2 * i - h - k) % 7
    month, d0 = divmod(h + l - 7 * ((a + 11 * h + 22 * l) // 451) + 114, 31)
    return date(y, month, d0 + 1)


def public_holidays(y):
    """The public holidays of a year that fall on a weekday."""
    e = easter(y)
    days = [date(y, 1, 1), e - timedelta(3), e - timedelta(2), e + timedelta(1), e + timedelta(39), e + timedelta(50), date(y, 12, 25), date(y, 12, 26)] + ([e + timedelta(26)] if y <= BEDE_DAY_LAST else [])
    return sorted(d for d in days if d.weekday() < 5)


def of_year(table, y):
    """The published table of a year, or of the nearest year that has one."""
    have = sorted(map(int, K[table]))
    return K[table][str(min(max(y, have[0]), have[-1]))]


def age(born, on):
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


class Months:
    """The months of BFL: each job's dates, occupation and municipality, and what DREAM shows of every person and month."""

    def __init__(self, G):
        self.G, self.first, self.n = G, G.Y0, 12 * (G.Y1 - G.Y0 + 1)
        self.industry, self.name = {}, [""]          # six-digit industry -> its number from 1 on
        self.who = {}          # person -> (industry, municipality, degree of work in ten-thousandths), an entry a month

    def read(self, y):
        """BFL of a year -> (person, workplace) -> its lines: (month, pay, hours in hundredths, first day, last day, occupation, municipality, industry)."""
        jobs, person, own = defaultdict(list), None, []
        with open(os.path.join(self.G.OUT, f"BFL{y}12.csv"), encoding="utf-8") as fh:
            rd = csv.reader(fh)
            at = {c: i for i, c in enumerate(next(rd))}
            q, w, k, b, a, z, p, h, o = (at[c] for c in ("PNR", "AJO_ARBNR_SENR", "AJO_ARB_KOMKODE", "AJO_BRANCHE07", "AJO_JOB_START_DATO", "AJO_JOB_SLUT_DATO", "AJO_SMALT_LOENBELOEB", "AJO_LOENTIMER", "VMO_DISCO_KODE"))
            for r in rd:
                line = (int(r[a][5:7]), int(r[p]), round(float(r[h]) * 100), r[a], r[z], r[o], int(r[k]), r[b].zfill(6))
                jobs[r[q], r[w]].append(line)
                if r[q] != person:
                    self.keep(person, y, own)
                    person, own = r[q], []
                own.append(line)
            self.keep(person, y, own)
        return jobs

    def keep(self, person, y, lines):
        by = defaultdict(list)
        for l in lines:
            if l[1] > 0:          # DREAM shows work that labour market contributions are paid of
                by[l[0]].append(l)
        if not by:
            return
        if person not in self.who:
            self.who[person] = tuple(array("H", bytes(2 * self.n)) for _ in range(3))
        ind, kom, grad = self.who[person]
        for m, ls in by.items():
            top = max(ls, key=lambda l: l[1])          # the first of equals (STYLISED)
            if top[7] not in self.industry:
                self.industry[top[7]] = len(self.name)
                self.name.append(top[7])
            i = 12 * (y - self.first) + m - 1
            ind[i], kom[i] = self.industry[top[7]], top[6]
            grad[i] = round(10000 * sum(min(1.0, l[2] / 100 / FULL_MONTH) for l in ls))


def spans(jobs, idan):
    """(first day, last day, occupation, municipality, industry) of every employee job, by the place of its row in IDAN."""
    same, out = defaultdict(list), {}
    for i, r in enumerate(idan):
        if r[4] != "S":
            same[r[0], r[1]].append(i)
    for k, at in same.items():
        lines = jobs[k]
        if len(at) == 1:
            own = [lines]
        else:          # two jobs at one workplace: experience.py finds which lines give the pay and the hours of which job; a line is marked by a power of two
            marks = EXP.separate([(l[0], l[1], l[2], 1 << n) for n, l in enumerate(lines)], [idan[i] for i in at])
            own = [[l for n, l in enumerate(lines) if m >> n & 1] for m in marks]
        for i, ls in zip(at, own):
            out[i] = (date.fromisoformat(min(l[3] for l in ls)), date.fromisoformat(max(l[4] for l in ls)), ls[0][5], ls[0][6], ls[0][7])
    return out


class Firms:
    """The firms of a year as the pay statistics see them: the last file of FIRM up to the year, and size from IDAN where that file is older."""

    def __init__(self, G, files, y, idan):
        fy = max(int(n[4:]) for n in files if n.startswith("FIRM") and int(n[4:]) <= y)
        at = {v[0]: i for i, v in enumerate(v for v in G.SCHEMA["FIRM"][3] if G.in_file(v, fy))}
        self.y, self.at, self.firm = y, at, {r[at["CVRNR"]]: r for r in files[f"FIRM{fy}"]}
        self.staff, self.place, hours = Counter(), Counter(), Counter()
        for r in idan:
            if r[4] == "H":
                self.staff[r[2]] += 1
                self.place[r[1]] += 1
            if r[4] != "S":
                hours[r[2], r[0]] += r[8]
        full = Counter()
        for (cvr, _), h in hours.items():
            full[cvr] += min(h, FULL_YEAR)          # a person counts as at most one full-time employee, as in FIRM
        self.size = lambda cvr: float(self.firm[cvr][at["GF_AARSV"]]) if fy == y else round(full[cvr] / FULL_YEAR, 2)

    def get(self, cvr, v):
        return self.firm[cvr][self.at[v]] if cvr in self.firm else None

    def sector(self, cvr):
        form, section = self.get(cvr, "JUR_VIRK_FORM"), self.get(cvr, "GF_GR019_DB07")
        if form is None or not (form == MUNICIPALITY or section == "O" and form not in PRIVATE_FORMS):
            return "1"
        code = f"{self.get(cvr, 'GF_BRANCHE'):06d}"
        if code.startswith(("842", "8542")):
            return "2"
        return "4" if code.startswith("861") and self.y >= 2013 else "3"          # one code for municipalities and regions until 2012

    def covered(self, cvr, industry):
        """Is a private firm in the pay statistics? The industry of the workplace stands in for a firm that is not in FIRM."""
        return self.size(cvr) >= SMALLEST and (self.get(cvr, "GF_GR019_DB07") or MORE.section(industry)) != "A"


def job_row(y, r, span, firms, hols, tables, person, hourly):
    """One job of IDAN as a row of LONN and the few numbers LON needs besides; None if the job is not in the pay statistics."""
    a, z, funk, kom, industry = span
    days = (z - a).days + 1
    sector = firms.sector(r[2])
    if days <= LONGER_THAN or r[8] / (days / 7) <= MORE_THAN or sector == "1" and not firms.covered(r[2], industry):
        return None
    born, sex = person
    form, group = "1" if hourly else "0", funk[0]
    parts, absent = tables[0][sector][group][form], tables[1][sector][form][str(sex)][group]
    # ---------- hours. Holidays and public holidays are shares of the ordinary hours, overtime a share of the hours worked, so that all of them add up to the paid hours
    year_days = (date(y + 1, 1, 1) - date(y, 1, 1)).days
    free = HOLIDAY * days / year_days
    off = sum(a <= d <= z for d in hols)
    basis = 1 - sum(parts[p] for p in SHARES)
    k = parts["OVERTID"] / (SUPPLEMENT * basis)
    lost = absent + (off + free) / (5 * days / 7)          # share of the ordinary hours
    paid = r[8]
    over = round(k * paid * (1 - lost) / (1 - lost * k), 2)
    norm = round(paid - over, 2)
    week = norm / (days / 7)
    sick, closed, holiday = round(absent * norm, 2), round(off * FULL_DAY * week / FULL_WEEK, 2), round(free * FULL_DAY * week / FULL_WEEK, 2)
    worked = round(paid - sick - closed - holiday, 2)
    # ---------- pay
    total = (r[11] - r[15]) / (1 - parts["PENSION"])
    pay = round(total / worked, 2)
    p = {v: round(parts[v] * pay, 2) for v in SHARES + ("FERIE", "SFG")}
    p["BASIS"] = round(pay - sum(p[v] for v in SHARES), 2)
    private = sector == "1"
    ordinary, plain = worked / norm, worked / (paid - sick - over)          # from an hour worked to an hour of TIMBET - TIMOVER, and of TIMBET - TIMFRA - TIMOVER
    every = worked / paid
    stand = {"BASIS": p["BASIS"] * plain, "GENE": p["GENE"] * every, "PENSION": p["PENSION"] * (every if private else ordinary), "PERSGODE": p["PERSGODE"] * ordinary, "UREGELM": p["UREGELM"] * ordinary}
    fortj = round((p["BASIS"] - p["SFG"]) * plain + stand["GENE"] + stand["PENSION"] + stand["PERSGODE"] + stand["UREGELM"] + p["SFG"] * (every if hourly else ordinary), 2)
    # ---------- who
    old = age(born, date(y, 7, 1) if private else a + timedelta((days - 1) // 2))
    boss, ordinary_work = group == "1", group in "23456789"
    jobst = "" if sector == "3" and y < 2010 else "3" if boss else "9"
    offnt = "" if sector == "3" and y < 2009 else "2" if boss and old >= 18 else "1" if ordinary_work and old >= 18 else "6" if ordinary_work and 13 <= old <= 17 else "9"
    f = firms.get(r[2], "GF_BRANCHE")
    n = lambda x, d=2: f"{x:.{d}f}"
    head = [r[0], r[1], r[2], y, a.isoformat(), z.isoformat(), old, funk, sector, industry, f"{kom:03d}", "" if f is None else f"{f:06d}", "" if f is None else f"{int(firms.get(r[2], 'JUR_BEL_KOM_KODE')):03d}",
            firms.place[r[1]], firms.staff[r[2]], form, jobst, offnt, n(paid), n(norm), n(over), n(closed), n(sick), n(worked), n(week)]
    new = head + [n(norm / FULL_YEAR, 4), n(pay), *("" if v == "SFG" and hourly else n(p[v]) for v in ("PENSION", "FRAV", "GENE", "OVERTID", "PERSGODE", "UREGELM", "FERIE", "SFG", "BASIS")), n(fortj),
                  *(n(stand[v]) for v in ("BASIS", "GENE", "PENSION", "PERSGODE", "UREGELM")), "" if hourly else n(p["SFG"] * ordinary), n(FULL_MONTH * fortj), 1]
    gene = round(p["GENE"] + p["OVERTID"], 2)
    a_year = lambda x: round(x * worked)
    sums = [a_year(x) for x in (pay, p["FRAV"], p["PENSION"], p["PERSGODE"], gene)]          # SFTJ BFRA PENS PGOD GTIL
    bfer = a_year(p["FERIE"] + (0 if hourly else p["SFG"]))
    f_at = [c[0] for c in _HEAD].index("FUNK")
    lon = head[:f_at] + head[f_at + 1:] + [funk, n(pay), n(p["FRAV"]), n(p["PENSION"]), n(p["PERSGODE"]), n(gene), *sums, bfer, a_year(p["UREGELM"]), sums[0] - sum(sums[1:]) - bfer, n(holiday), 1]
    return new, lon


def write(G, big, name, rows):
    reg, y = G.name_of(name)
    head = [v[0] for v in G.SCHEMA[reg][3] if G.in_file(v, y)]
    n = 0
    with open(os.path.join(G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(head)
        for r in rows:
            assert len(r) == len(head), f"{name}: a row with the wrong number of columns"
            w.writerow(r)
            n += 1
    big[name] = n


def after(G, files, big, seed):
    """Write LON, LONN and FIDA year by year, then DREAM."""
    person = {p.pnr: (p.born, p.sex) for p in G.ALL}
    months, form = Months(G), {}          # form: (person, workplace) of the year before -> (occupation, paid by the hour)
    for y in range(G.Y0, G.Y1 + 1):
        jobs = months.read(y)
        if f"IDAN{y}" not in files:
            continue
        idan = files[f"IDAN{y}"]
        span, firms, hols = spans(jobs, idan), Firms(G, files, y, idan), public_holidays(y)
        shares, tables, now, out = of_year("hourly", y), (of_year("parts", y), of_year("absence", y)), {}, []
        for i, r in enumerate(idan):
            if r[4] == "S":
                continue
            key = (r[0], r[1])
            u = random.Random(f"{seed}:{y}:{r[0]}:{r[1]}:{r[4]}").random()          # drawn for every job, needed or not
            was = form.get(key)
            hourly = was[1] if was and was[0] == r[6] else u < shares[firms.sector(r[2])][r[6][0]]
            now.setdefault(key, (r[6], hourly))
            row = job_row(y, r, span[i], firms, hols, tables, person[r[0]], hourly)
            if row:
                out.append(row)
        form = now
        out.sort(key=lambda x: (x[0][0], x[0][1], x[0][4], x[0][18]))
        if y >= LONN_FIRST:
            write(G, big, f"LONN{y}", (new for new, _ in out))
        if y <= LON_LAST:
            write(G, big, f"LON{y}", (old for _, old in out))
        whole = (date(y, 1, 1), date(y, 12, 31))
        write(G, big, f"FIDA{y}", sorted([r[0], r[1], r[2], *(d.isoformat() for d in span.get(i, whole)[:2])] for i, r in enumerate(idan)))
    dream(G, files, big, months)


def dream(G, files, big, months):
    """One row for everybody with a month of wages or, by the year, a benefit to live on."""
    years, last = range(G.Y0, G.Y1 + 1), {}
    here = set(months.who)
    for y in years:
        cols = [v[0] for v in G.SCHEMA["IND"][3] if G.in_file(v, y)]
        at = [cols.index(v) for v in BENEFITS if v in cols]
        here.update(r[0] for r in files[f"IND{y}12"] if any(r[i] != "" and r[i] > 0 for i in at))
        here.update(r[0] for r in files.get(f"IDAP{y}", ()) if r[1] > 0)          # ARLEDGR_BRUTTO; IDAP ends before the last year
    cols = [v[0] for v in G.SCHEMA["BEF"][3]]
    kom, born, ie, land, own = (cols.index(v) for v in ("KOM", "FOED_DAG", "IE_TYPE", "OPR_LAND", "STATSB"))
    homes = defaultdict(dict)
    for y in range(G.Y0 - 1, G.Y1 + 1):
        for r in files[f"BEF{y}12"]:
            if r[0] in here:
                homes[r[0]][y] = r[kom]
                last[r[0]] = (str(r[born]), int(r[ie]), str(r[land]), str(r[own]))
    for q, d in files[f"DOD{G.Y1}"]:
        y = int(str(d)[:4])
        if q in homes and y - 1 in homes[q]:
            homes[q].setdefault(y, homes[q][y - 1])          # the year of a death: the last municipality
    none = ("",) * months.n

    def rows():
        for q in sorted(here):
            day, kind, country, state = last[q]
            origin = 1 if kind == 1 else kind + (0 if country in WEST else 2)
            row = [q, day[:7] + "-01", 1 if state == "5100" else 2 if state in WEST else 3, origin, *(homes[q].get(y, "") for y in years)]
            if q in months.who:
                ind, place, grad = months.who[q]
                row += [months.name[i] for i in ind]
                row += [f"{k:03d}" if i else "" for i, k in zip(ind, place)]
                row += [f"{g / 10000:.4f}" if i else "" for i, g in zip(ind, grad)]
            else:
                row += none * 3
            yield row
    write(G, big, f"DREAM{G.Y1}12", rows())


def checks(G, files, big):
    """What must hold in the finished files; the run stops if one fails. check_pay_registers.py works everything out again."""
    def read(name):
        with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            yield from csv.DictReader(fh)
    for y in range(G.Y0, min(G.Y1, IDA_LAST) + 1):
        idan = files[f"IDAN{y}"]
        assert big[f"FIDA{y}"] == len(idan), f"FIDA{y} has not the rows of IDAN"
        for r in read(f"FIDA{y}"):
            assert f"{y}-01-01" <= r["FRA_DATO"] <= r["TIL_DATO"] <= f"{y}-12-31", f"FIDA{y}: dates out of order"
        pay, sector = defaultdict(list), {}
        for r in idan:
            pay[r[0], r[1]].append((r[8], r[11] - r[15]))
        name = f"LONN{y}" if y >= LONN_FIRST else f"LON{y}"
        fortj, pens = ("FORTJ_PRAE", "PENSION_PRAE") if y >= LONN_FIRST else ("GW", "PENSION")
        for r in read(name):
            w = float(r["TIMPRAE"])
            got = (float(r[fortj]) - float(r[pens])) * w
            assert 0 < w < float(r["TIMBET"]) and any(h == float(r["TIMBET"]) and abs(got - v) <= 0.0101 * w + 1 for h, v in pay[r["PNR"], r["ARBNR"]]), f"{name}: the pay of {r['PNR']} is not that of the job in IDAN"
            assert sector.setdefault(r["CVRNR"], r["SEKTOR"]) == r["SEKTOR"], f"{name}: a firm with two sectors"
        if LONN_FIRST <= y <= LON_LAST:
            assert big[f"LON{y}"] == big[f"LONN{y}"] and all((a["PNR"], a["ARBNR"], a["GW"], a["TIMPRAE"], a["AFLFORM"]) == (b["PNR"], b["ARBNR"], b["FORTJ_PRAE"], b["TIMPRAE"], b["AFLFORM"]) for a, b in zip(read(f"LON{y}"), read(f"LONN{y}"))), f"LON{y} is not LONN{y}"
    assert big[f"DREAM{G.Y1}12"] <= len(G.ALL)
