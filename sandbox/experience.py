"""Experience, ATP contributions, year of hiring and full time: the job variables of version 1.1, at the end of IDAN, IDAP and RAS.

    IDAN  ANSAAR, ATP_BELOEB
    IDAP  ERHVER, ERHVER79, ATPXX, LEDIGHED_BRUTTO, LEDIGHED_NETTO, SAMLET_BREDT_LOEN_BELOEB
    RAS   BREDT_LOENBELOEB, HELTID_32_KODE

Everything is read off lives that are already simulated and off the monthly file BFL as it was written, with random draws of
its own (streams 23 and 24), so every older column stays exactly as it was. Names and labels come from Statistics Denmark's
lists of variables, meanings from its documentation; the published tables and all addresses are in experience.json (fetch_experience.py).

FOLLOWS EXACTLY from what is simulated, nothing is drawn:
- ATP_BELOEB: the statutory contribution by the job's paid hours in each month of BFL, one third of the full B rate of 97.20
  kroner from 39 hours, two thirds from 78, all of it from 117; added up over the months, then rounded. From the month of
  the 16th birthday. ATPXX is the sum over the person's jobs. Before 2008 neither exists.
- ERHVER from 2008 on: last year's value plus min(1000, 1000 x ATPXX / 1166.40), for people whose PSOC_STATUS_KODE is 131 to 200
  (employee or unemployed) and who are 17 to 66 (ALDERNOV); nobody else gains. It never falls: nobody leaves and returns.
- ANSAAR from 2009 on: the year is kept while LBNR is that of the person's main job (TYPE_2008 = H) of last November; otherwise it is the year of the file.
- LEDIGHED_BRUTTO and LEDIGHED_NETTO: 52 x ARLEDGR / 1000. SAMLET_BREDT_LOEN_BELOEB and BREDT_LOENBELOEB: from IDAN.
- HELTID_32_KODE: 1 if the paid hours in November of all jobs held on 30 November are at least 138.67 (32 x 52 / 12). Empty for people who hold no
  employee job that day (all their rows have SOC_STATUS_KODE 138): the documentation is about the hours of an employee at the reference time.

STYLISED, that is, chosen by hand and in no table:
- ERHVER at the end of 2007: WHO has much and who little. In each year from 1980 to 2007 the published share of people of the
  person's sex and age was employed or unemployed (RAS1Z, RAS3; end of November), and the year's gain follows the published deciles of ATPXX of
  that year. A lasting score decides who (SCORE: the rank of p.perm within sex and birth cohort of COHORT years, and an own draw;
  LAST: how much of the score goes into work, and into the size of the gain; SLOW: how long good or bad luck lasts). The order of
  the sums then gets the published distribution of ERHVER of 2007, on straight lines between the deciles and up to 1,000 a year.
- ERHVER79: the same score and the same steps for 1964 to 1979 give the order of people; nothing is published for those years,
  so the shares are those of 1980 and the gains those of 1980. The values are the published deciles of 2008. The real register has
  some impossible values of 16 years; here nobody has more than the years since 1964, since the year of turning 16, and since arrival.
- The year an immigrant arrived: the published distribution of years since immigration in 2008 (RAS206, ages 16 to 66, both sexes and all
  countries together), never before the year of birth; "25 years and over" is spread evenly over OLDEST. It is used here only and is in no file.
- ANSAAR in the file for 2008: drawn from the published hiring years of 2008 without 2008 itself, because every main job of 2008
  lasts the whole year here; at 15 or older (people who turn 15 in 2008 and have a job that began before the year get 2007); not before arrival;
  and with at most 1 + PART_TIME x (years of experience at the end of 2007) years of tenure. PART_TIME leaves room for part time.
- The step from ATPXX to a year's gain in ERHVER is a straight line. Statistics Denmark does not publish the exact conversion.
- The broad wage is that of version 1.0, the narrow one plus 0 to 4 per cent drawn without looking at ATP. Statistics Denmark defines it as the narrow wage plus ATP and
  fringe benefits, so broad minus narrow should never be below ATP_BELOEB; here it is in 6 to 8 per cent of the employee jobs.
- Weeks of unemployment and paid hours come from two draws of version 1.0, and some people have more of the two together than a year holds.
- Not imitated: 750 as the most a year gives people insured part time; the pension age of the year instead of 66; 0 in ANSAAR for unknown workplaces.
"""
import csv, json, math, os, random
from collections import Counter, defaultdict
from datetime import timedelta
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "experience.json"), encoding="utf-8"))
_LIST = {reg: {v[0]: v[1] for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("IDAN", "IDAP", "RAS")}

SCORE = (0.6, 0.8)          # STYLISED: weight of the rank of p.perm and of the own draw in the lasting score (their squares add up to 1)
COHORT = 5                  # STYLISED: years in a birth cohort, within which people are ranked
LAST = (0.8, 0.5)           # STYLISED: weight of the lasting score in whether somebody works in a year, and in how much the year gives
SLOW = 0.8                  # STYLISED: how much of a year's luck is left the year after
OLDEST = (25, 45)           # STYLISED: the years that "25 years and over" stands for
PART_TIME = 2.5             # STYLISED: years of tenure that go with a full year of experience
FULL_YEAR = 12 * K["atp"]["full_rate_a_month"]          # 1,166.40 kroner
STEPS = [100 * h for h in K["atp"]["hours_a_month"]]    # 39, 78 and 117 hours, in hundredths of an hour
FULL_TIME = 13867           # 32 hours a week, 138.67 a month, in hundredths of an hour
EMPLOYEE = range(131, 139)  # SOC_STATUS_KODE of the rows of RAS that are employee jobs
ND = NormalDist()
Phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
MADE = {}                   # what no file holds: the year of arrival and ERHVER at the end of 2007 (for checks()), and each person's ATP of a year in thirds of a month's rate (for ATPSAML in IND)

ADDED = {
    "IDAN": [
        ("ANSAAR", "Year the person was hired at the workplace, for the main job in November (TYPE_2008 = H); empty on the other rows. The real variable is also filled for employers (TYPE_2008 = A), whom the sandbox does not have; its self-employed (S) are people without employees. 1980 stands for 1980 or earlier. Tenure is the year of the file minus ANSAAR. From 2009 it is kept while LBNR is that of last November's main job, and is otherwise the year of the file. "
                   "STYLISED before: the years in the file for 2008 are drawn from the published distribution, and nobody is hired in 2008. Statistics Denmark's list gives no years for the variable; that it exists after 2011 is not verified."),
        ("ATP_BELOEB", "ATP contributions from the job in the year at the B rate, whole kroner: 32.40, 64.80 or 97.20 for a month with at least 39, 78 or 117 paid hours in BFL, from the month of the 16th birthday. At most 1,166. 0 for the self-employed. A person's jobs add up to ATPXX in IDAP."),
    ],
    "IDAP": [
        ("ERHVER", "Work experience since 1980 in thousandths of a full-time year: 5500 is five and a half years. From 2008 it follows the person's own jobs: ATPXX / 1166.40 of a year, at most 1,000, while employee or unemployed at the end of November (PSOC_STATUS_KODE 131 to 200) and aged 17 to 66. "
                   "STYLISED before: the level at the end of 2007 has the published distribution, but who has much and who little is laid out. It never falls, because nobody here leaves and returns; 0 for people who never worked."),
        ("ERHVER79", "Whole years of work experience from 1964 to 1979, 0 to 16; for people born in 1921 to 1971, empty for everybody else; the same in every file. Total experience is ERHVER / 1000 + ERHVER79, but set the empty values to 0 first: otherwise the sum is missing for everybody born after 1971. People born in 1964 to 1971 have 0. STYLISED: the published distribution of 2008, given in the order of the score behind ERHVER."),
        ("ATPXX", "ATP contributions for all the person's jobs in the year at the B rate, whole kroner: the sum of ATP_BELOEB in IDAN; 0 for people without. A full year of full contributions is 1,166 here; two full jobs give more. Contributions on benefits are not in it."),
        ("LEDIGHED_BRUTTO", "Weeks of gross unemployment in the year, two decimals: 52 x ARLEDGR_BRUTTO / 1000. The link between the two is how papers' code reads them; Statistics Denmark's page does not state it, nor the number of decimals. STYLISED as ARLEDGR_BRUTTO is: it was drawn apart from the paid hours, so some people have many weeks here and a full year's hours, ATP and experience as well."),
        ("LEDIGHED_NETTO", "Weeks of unemployment without the time in activation, two decimals: 52 x ARLEDGR_NETTO / 1000."),
        ("SAMLET_BREDT_LOEN_BELOEB", "The person's broad wages in the year: the sum of BREDT_LOEN_BELOEB over the person's jobs in IDAN. In the real register that is the narrow wage with ATP and fringe benefits. STYLISED here: the narrow wage plus 0 to 4 per cent, drawn without ATP, so the difference can be smaller than ATPXX. Do not take the one from the other."),
    ],
    "RAS": [
        ("BREDT_LOENBELOEB", "Broad wages in the job in the year, whole kroner, equal to BREDT_LOEN_BELOEB in IDAN (here LOENBELOEB is one word). STYLISED: the narrow wage plus 0 to 4 per cent, drawn without ATP. Empty for people without a job."),
        ("HELTID_32_KODE", "On the rows of employee jobs (SOC_STATUS_KODE 131 to 138) of people who hold such a job on 30 November, the same on all of these rows: 1 full time, 0 part time. Empty for people whose only jobs ended before (138); what the real file has there is not verified. 1 if the paid hours in November in BFL of all jobs held on 30 November are at least 138.67, which is 32 a week. "
                           "The monthly limit is a conversion of ours. About half are full time here, against about 71 per cent published: paid hours are too low in the sandbox (see LOENTIMER)."),
    ]}


def extend(schema):
    """Put the new variables at the end of their registers in SCHEMA."""
    for reg, new in ADDED.items():
        schema[reg][3].extend((v, _LIST[reg][v], text) for v, text in new)


# ---------- the monthly file, read back from disk ----------
def part(hundredths):
    """Thirds of the full ATP rate for a month's paid hours."""
    return sum(hundredths >= h for h in STEPS)


def payroll(G, y, born):
    """BFL of the year -> {(person, workplace): [(month, pay, hours in hundredths, ATP in thirds)]} and {person: hours in November in jobs held on the 30th}."""
    jobs, november = defaultdict(list), Counter()
    old = K["atp"]["from_age"] * 12
    with open(os.path.join(G.OUT, f"BFL{y}12.csv"), encoding="utf-8") as fh:
        head = next(fh).rstrip("\n").split(",")
        a, w, e, p, h = (head.index(v) for v in ("PNR", "AJO_ARBNR_SENR", "AJO_JOB_SLUT_DATO", "AJO_SMALT_LOENBELOEB", "AJO_LOENTIMER"))
        for l in fh:
            c = l.rstrip("\n").split(",")
            m, hrs, b = int(c[e][5:7]), round(float(c[h]) * 100), born[c[a]]
            jobs[(c[a], c[w])].append((m, int(c[p]), hrs, part(hrs) if (y - b.year) * 12 + m - b.month >= old else 0))
            if c[e][5:] == "11-30":
                november[c[a]] += hrs
    return jobs, november


def separate(months, jobs):
    """A person with two jobs at one workplace has two rows a month there: which month belongs to which job, so that the pay
    and the hours of each job in IDAN come out. Returns the ATP of each job in thirds."""
    by = defaultdict(list)
    for m in months:
        by[m[0]].append(m)
    by = [by[m] for m in sorted(by)]

    def go(i, left):
        if i == len(by):
            return [0] * len(jobs) if not any(p or h for p, h in left) else None
        for who in _places(len(jobs), len(by[i])):
            new = list(left)
            for j, (_, p, h, _) in zip(who, by[i]):
                new[j] = (new[j][0] - p, new[j][1] - h)
            if all(p >= 0 and h >= 0 for p, h in new):
                rest = go(i + 1, new)
                if rest is not None:
                    for j, m in zip(who, by[i]):
                        rest[j] += m[3]
                    return rest
        return None
    out = go(0, [(r[7], r[8] * 100) for r in jobs])
    assert out is not None, f"the months of {jobs[0][0]} at workplace {jobs[0][1]} cannot be shared out over the jobs in IDAN"
    return out


def _places(n, k):
    if k == 0:
        yield ()
        return
    for rest in _places(n, k - 1):
        for j in range(n):
            if j not in rest:
                yield rest + (j,)


# ---------- the years before 2008 ----------
def between(points, u):
    """The value at place u (0 to 1) on straight lines between evenly spaced points."""
    x = u * (len(points) - 1)
    i = min(int(x), len(points) - 2)
    return points[i] + (points[i + 1] - points[i]) * (x - i)


def active(y, sex, a):
    """Published share of a sex and age that is employee or unemployed in November."""
    t = K["share"][str(max(y, 1980))]["M" if sex == 1 else "K"]
    return t.get(str(a), 0) if y >= 1996 else t["16-19" if a < 20 else "60-66" if a >= 60 else f"{a // 5 * 5}-{a // 5 * 5 + 4}"]


GAIN = {y: [0] + d + [d[-1]] for y, d in ((int(y), d) for y, d in K["atpxx"].items())}     # deciles of ATPXX, from 0 to the highest decile


def gain(y, u):
    return 1000 * min(1.0, between(GAIN[max(y, 1980)], u) / K["atpxx_full"].get(str(max(y, 1980)), FULL_YEAR))


def arrival(G, base):
    """The year each immigrant of the starting population came to Denmark, by the person's place in G.ALL. A function and draws of
    its own, so that BEF.FOERSTE_INDVANDRING could be given the same year later."""
    stay = sorted((float(k.split("-")[0]), n) for k, n in K["stay_2008"].items())
    upto = [a for a, _ in stay[1:]] + [OLDEST[1]]
    out = {}
    for i, p in enumerate(G.ALL):
        if p.ie == 2 and p.born.year < G.Y0:
            own = random.Random(f"{base}:arrival:{i}")
            j = own.choices(range(len(stay)), weights=[n for _, n in stay])[0]
            out[i] = max(p.born.year, G.Y0 - 1 - int(stay[j][0] + (upto[j] - stay[j][0]) * own.random()))
    return out


def before(G, base, came):
    """The years 1964 to 2007 for everybody in the starting population: the sums that give the order of people, for ERHVER and for ERHVER79."""
    people = [(i, p) for i, p in enumerate(G.ALL) if p.born.year < G.Y0]
    cell = defaultdict(list)
    for i, p in people:
        cell[(p.sex, p.born.year // COHORT)].append((p.perm, i))
    place = {}
    for L in cell.values():
        for k, (_, i) in enumerate(sorted(L)):
            place[i] = ND.inv_cdf((k + 0.5) / len(L))
    work, size = LAST
    sums = {}
    for i, p in people:
        own = random.Random(f"{base}:{i}")
        z = SCORE[0] * place[i] + SCORE[1] * own.gauss(0, 1)
        luck, late, early = own.gauss(0, 1), 0.0, 0.0
        for y in range(max(1964, p.born.year + 16, came.get(i, 0)), min(G.Y0 - 1, p.born.year + 66) + 1):
            luck = SLOW * luck + math.sqrt(1 - SLOW ** 2) * own.gauss(0, 1)
            a, u = y - p.born.year, own.gauss(0, 1)
            if y >= 1980 and a < 17 or Phi(work * z + math.sqrt(1 - work ** 2) * luck) <= 1 - active(y, p.sex, a):
                continue
            g = gain(y, Phi(size * z + math.sqrt(1 - size ** 2) * u))
            if y >= 1980:
                late += g
            else:
                early += g
        sums[i] = (late, early, z)
    return sums


def lay_out(order, points, most, share):
    """Give the published distribution to people in order. order: those who can have any, the lowest first; share: of how many
    people altogether how many are above zero. Nobody gets more than most[i]."""
    n = min(len(order), share)
    return {i: max(1, min(most[i], int(between(points, (k + 0.5) / n) + 0.5))) for k, i in enumerate(order[len(order) - n:])}


def start(G, files, rnd):
    """ERHVER at the end of 2007 and ERHVER79, by the person's place in G.ALL."""
    last = G.Y0 - 1
    base = rnd.getrandbits(64)     # each person's draws come from a stream of their own, keyed by the place in G.ALL
    came = arrival(G, base)
    sums = before(G, base, came)
    born = {i: G.ALL[i].born.year for i in sums}
    most = {i: 1000 * max(0, min(last, born[i] + 66) - max(1980, born[i] + 17, came.get(i, 0)) + 1) for i in sums}
    able = sorted((i for i in sums if most[i]), key=lambda i: (sums[i][0], sums[i][2], i))
    e = K["erhver_2007"]
    old = lay_out(able, [0] + e["deciles"] + [1000 * (last - 1979)], most, round(len(sums) * e["people"] / K["population"][str(last)]))
    e = K["erhver79_2008"]
    here = {r[0] for r in files[f"IDAP{G.Y0}"]}
    alive = [i for i in sums if G.ALL[i].pnr in here]
    most = {i: min(16, max(0, 1980 - max(1964, born[i] + 16, came.get(i, 0)))) for i in alive if 1921 <= born[i] <= 1971}
    able = sorted((i for i in most if most[i]), key=lambda i: (sums[i][1], sums[i][2], i))
    first = lay_out(able, [1] + e["deciles"] + [16], most, round(len(here) * e["people"] / K["population"][str(G.Y0)]))
    return came, {i: old.get(i, 0) for i in sums}, {i: first.get(i, 0) for i in most}


def hired(G, base, i, y, came, years):
    """The year of hiring for a main job of the first file."""
    b = G.ALL[i].born.year
    low = max(1980, b + 15, came, math.ceil(y - 1 - PART_TIME * years))
    ks = range(min(low, y - 1), y)
    return random.Random(f"{base}:{i}").choices(ks, weights=[K["hired_2008"][str(k)] for k in ks])[0]


# ---------- the files ----------
def after(G, files, rnd, rnd_hired):
    """Add the new columns at the end of the rows of IDAN, IDAP and RAS."""
    at = {p.pnr: i for i, p in enumerate(G.ALL)}
    born = {p.pnr: p.born for p in G.ALL}
    came, level, first = start(G, files, rnd)
    MADE.update(came=came, level=dict(level), thirds={})
    base = rnd_hired.getrandbits(64)
    main = {}                                   # person -> (workplace, year of hiring) of last November's main job
    for y in range(G.Y0, G.Y1 + 1):
        if f"IDAN{y}" not in files:
            continue
        idan = files[f"IDAN{y}"]
        months, november = payroll(G, y, born)
        same = defaultdict(list)
        for r in idan:
            if r[4] != "S":
                same[(r[0], r[1])].append(r)
        thirds = {}
        for k, rs in same.items():
            for r, n in zip(rs, [sum(m[3] for m in months[k])] if len(rs) == 1 else separate(months[k], rs)):
                thirds[id(r)] = n
        atp3, atp, broad, now = Counter(), Counter(), Counter(), {}
        for r in idan:
            q, year = r[0], ""
            if r[4] == "H":
                if y == G.Y0:
                    i = at[q]
                    year = hired(G, base, i, y, came.get(i, 0), level[i] / 1000 + first.get(i, 0))
                else:
                    year = main[q][1] if q in main and main[q][0] == r[3] else y
                now[q] = (r[3], year)
            atp3[q] += thirds.get(id(r), 0)
            pay = round(thirds.get(id(r), 0) * K["atp"]["full_rate_a_month"] / 3)
            atp[q] += pay
            broad[q] += r[11]
            r += [year, pay]
        main = now
        MADE["thirds"][y] = atp3
        for r in files[f"IDAP{y}"]:
            q, i = r[0], at[r[0]]
            if r[6] != "" and 131 <= r[6] <= 200 and r[4] != "" and 17 <= r[4] <= 66:
                level[i] = level.get(i, 0) + min(1000, round(1000 * atp[q] / FULL_YEAR))
            weeks = [round(52 * v / 1000, 2) if v else 0 for v in r[1:3]]
            r += [level.get(i, 0), first.get(i, "") if 1921 <= born[q].year <= 1971 else "", atp[q], *weeks, broad[q]]
        jobs = defaultdict(list)                # the broad wage of the same job in IDAN; in what the two files share, no two jobs of a person are alike
        for r in idan:
            jobs[(r[0], r[1], r[7], r[8], {"S": 0, "E": 3}.get(r[4], 1))].append(r[11])
        for r in files[f"RAS{y}11"]:
            wage = ""
            if r[9] != "":
                wage = jobs[(r[0], r[9], r[14], r[15], 0 if r[2] in (110, 111) else 3 if r[2] == 138 else 1)].pop(0)
            r += [wage, int(november[r[0]] >= FULL_TIME) if r[2] in EMPLOYEE and r[0] in november else ""]


def checks(G, files):
    """What must hold in the files; the run stops if one fails."""
    at, born = {p.pnr: i for i, p in enumerate(G.ALL)}, {p.pnr: p.born for p in G.ALL}
    came, level, last, main = MADE["came"], MADE["level"], dict(MADE["level"]), {}      # last: ERHVER of the year before; main: the main job of last November
    old = {r[0]: r[9] for r in files[f"IDAP{G.Y0}"]}                                    # ERHVER79 in the first file
    link = Counter()
    for reg, new in ADDED.items():
        assert [v[0] for v in G.SCHEMA[reg][3]][-len(new):] == [v for v, _ in new], f"{reg}: the new variables are not the last"
    for y in range(G.Y0, G.Y1 + 1):
        if f"IDAN{y}" not in files:
            continue
        idan, idap, ras = files[f"IDAN{y}"], files[f"IDAP{y}"], files[f"RAS{y}11"]
        for name, rows in ((f"IDAN{y}", idan), (f"IDAP{y}", idap), (f"RAS{y}11", ras)):
            assert all(len(r) == len(G.SCHEMA[name[:4] if name[0] == "I" else "RAS"][3]) for r in rows), f"{name}: a row with the wrong number of columns"
        months, november = payroll(G, y, born)
        # ATP: the months in BFL, by the rates; the sum over the jobs
        jobs, atp, broad = defaultdict(list), Counter(), Counter()
        for r in idan:
            jobs[(r[0], r[1])].append(r)
            atp[r[0]] += r[15]
            broad[r[0]] += r[11]
            assert r[4] != "S" or r[15] == 0, f"IDAN{y}: ATP for a self-employed"
            assert 0 <= r[15] <= round(FULL_YEAR), f"IDAN{y}: a job with more ATP than a full year"
            turns = born[r[0]].year + 16
            assert y > turns or y == turns and r[15] <= round((13 - born[r[0]].month) * FULL_YEAR / 12) or r[15] == 0, f"IDAN{y}: ATP before the age of 16"
        for k, rs in jobs.items():
            want = sum(m[3] for m in months.get(k, ())) * FULL_YEAR / 36
            assert abs(sum(r[15] for r in rs) - want) <= 0.5 * len(rs) + 1e-6, f"IDAN{y}: ATP_BELOEB is not that of the months in BFL"
        # the year of hiring
        now = {}
        for r in idan:
            assert (r[14] != "") == (r[4] == "H"), f"IDAN{y}: ANSAAR is not filled on the main jobs of November and on them only"
            if r[4] != "H":
                continue
            q, a, b, i = r[0], r[14], born[r[0]].year, at[r[0]]
            assert q not in now, f"IDAN{y}: two main jobs"
            now[q] = (r[3], a)
            assert 1980 <= a <= y and a >= came.get(i, 0) and (a >= b + 15 or a == G.Y0 - 1 and b == G.Y0 - 15), f"IDAN{y}: ANSAAR {a} after the file, before arrival or before the age of 15"
            if y == G.Y0:
                assert a < y, f"IDAN{y}: somebody is hired in {y}"
                assert y - a <= 1 + PART_TIME * (level[i] / 1000 + (old[q] or 0)) + 1e-9, f"IDAN{y}: more tenure than the experience allows"
            else:
                same = q in main and main[q][0] == r[3]
                assert a == (main[q][1] if same else y), f"IDAN{y}: ANSAAR does not change exactly when LBNR does"
        main = now
        # experience, unemployment in weeks, broad wages
        for r in idap:
            q, i = r[0], at[r[0]]
            e, e79, x, gross, net, wage = r[8:14]
            assert x == atp[q], f"IDAP{y}: ATPXX is not the sum of ATP_BELOEB"
            gains = r[6] != "" and 131 <= r[6] <= 200 and r[4] != "" and 17 <= r[4] <= 66
            step = e - last.get(i, 0)
            assert 0 <= step <= 1000 and step == (min(1000, round(1000 * x / 1166.40)) if gains else 0), f"IDAP{y}: ERHVER does not grow by the rule"
            last[i] = e
            b = born[q].year
            assert e <= 1000 * max(0, y - max(1980, b + 17, came.get(i, 0)) + 1), f"IDAP{y}: more than 1,000 a year since 1980, the age of 17 or arrival"
            assert (e79 != "") == (1921 <= b <= 1971), f"IDAP{y}: ERHVER79 is not empty exactly outside the birth years 1921 to 1971"
            assert e79 == "" or isinstance(e79, int) and 0 <= e79 <= 16 and e79 <= max(0, 1980 - max(b + 16, came.get(i, 0))), f"IDAP{y}: ERHVER79 is not a whole number from 0 to 16, or more than the years there were"
            assert old.setdefault(q, e79) == e79, f"IDAP{y}: ERHVER79 changes"
            assert 0 <= net <= gross <= 52 and abs(gross / 52 * 1000 - r[1]) < 0.1 and abs(net / 52 * 1000 - r[2]) < 0.1, f"IDAP{y}: the weeks of unemployment are not those of ARLEDGR"
            assert wage == broad[q] and wage >= r[5] and (wage == 0) == (r[5] == 0), f"IDAP{y}: the broad wage is not the sum over the jobs, or below the narrow one"
            if y == G.Y0 and e79 != "" and b <= 1963:
                link[(b, "n")] += 1
                for k, v in (("x", e), ("y", e79), ("xy", e * e79)):
                    link[(b, k)] += v
        # RAS: the same broad wage, one answer on full time for a person
        mine, full = Counter(), {}
        held = {r[0] for r in ras if 131 <= r[2] <= 137}                                # those with an employee job on 30 November
        for r in ras:
            assert (r[16] == "") == (r[14] == ""), f"RAS{y}11: a broad wage without a narrow one, or the other way round"
            if r[9] != "":
                mine[(r[0], r[9], r[14], r[16])] += 1
            assert (r[17] in (0, 1) and r[17] == (november[r[0]] >= FULL_TIME)) if 131 <= r[2] <= 138 and r[0] in held else r[17] == "", f"RAS{y}11: HELTID_32_KODE is not that of the hours in BFL, or on a row that is no employee job, or for somebody without one on 30 November"
            assert r[17] == "" or full.setdefault(r[0], r[17]) == r[17], f"RAS{y}11: two answers on full time for a person"
        assert mine == Counter((r[0], r[1], r[7], r[11]) for r in idan), f"RAS{y}11: the broad wages are not those of the jobs in IDAN"
    # within a birth cohort those with more experience before 1980 have more after it
    cov = sum(link[(b, "xy")] - link[(b, "x")] * link[(b, "y")] / link[(b, "n")] for b, k in link if k == "n")
    assert cov > 0, "IDAP: ERHVER79 and ERHVER are not positively related within birth cohorts"
