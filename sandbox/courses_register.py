"""The register of courses for adults (VEUV, Kursister ved voksen- og efteruddannelse) for the population that generate.py simulates.

The register is read off lives that are already simulated, with random draws of its own, so the files of the other registers stay exactly as they were.
Labels come from Statistics Denmark's variable list. How many people take which education in a year, by sex and four age groups, and how much of a full year
a participant studies follow StatBank VEU20; fetch_courses.py puts them into courses.json. Everything else is marked STYLISED, as in generate.py.

WHO: everybody of a sex and age group is equally likely, whatever the schooling, work, pay, benefits or health; only Danish for foreigners (codes H2510...) goes to
immigrants alone, because that is what the course is. So nothing in Datamark leads to a course and nothing follows from one, and in UDDA a course changes nothing.

STYLISED:
- the ages inside the groups: 18 to 24, 25 to 39, 40 to 59 and 60 to 79, with half the chance from 70 on;
- the next course of a person is as likely as the first one, and years do not hang together;
- which education number (UDD) under the 8-digit code of the table: 385 of the 446 codes have several, each as likely. Use the level and the field (hovedomraade), not the number.
  Two numbers are kept to the time in which they existed (EXISTS); others can be out of theirs, because Statistics Denmark's list of the numbers has no dates;
- the dates: a course begins on a weekday, lies inside one calendar year, lasts at least as many days as its extent asks for (10000 is a full year) and up to three times as long,
  and does not overlap another course of the person;
- the school: made up like IGINSTNR in UDDA, with 9 for the level;
- the last year of the table has only its first half, so 2025 has the numbers of 2024;
- at most MOST courses of Danish a year for an immigrant: nobody immigrates to Datamark, so few immigrants are left in the youngest groups in the later years, and the table's numbers cannot be met there.

Not here, although in the real register: courses before 2008; AFSLUTN, how the course ended (its codes are documented, but no published number says how often each occurs), so code
that keeps passed courses finds none; KURSKOD, KURSTXT and OMR_KODE (no list of their values that fits the educations); VERSION, CPRTYPE, CPRTJEK."""
import csv, datetime, json, math, os, random
from bisect import bisect_right
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "courses.json"), encoding="utf-8"))
_LIST = {v[0]: v for v in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]["VEUV"]["variables"]}
lab = lambda v: _LIST[v][1]
REG = "VEUV"

SCHEMA = {
    REG: ("Kursister ved voksen- og efteruddannelse",
          "Courses for adults: one row per person and course (single subjects, labour-market courses, Danish for foreigners, part-time further education). One file for all years, courses from 2008 on. "
          "The real file starts in 1975 and gets a new name with every delivery. Who takes a course does not depend on schooling, work or pay here", "VEUV2025", [
        ("PNR", lab("PNR"), "Person identifier."),
        ("UDD", lab("UDD"), "Code of the education, as in education/udd.csv. How many people take each 8-digit education follows StatBank VEU20 by year, sex and age. STYLISED: most 8-digit codes have several numbers, each as likely here: "
                           "use the level and the field, not the number. 1301, 1302, 1303 and 3319 (for the labour market) are Danish for foreigners, taken by immigrants only."),
        ("INSTNR", lab("INSTNR"), "Number of the school, six characters. STYLISED and made up like IGINSTNR in UDDA: the municipality the person lives in on 31 December of the year before, 9 for the level, and one of two schools."),
        ("KURSIST_VFRA", lab("KURSIST_VFRA"), "First day of the course. STYLISED: a weekday in the year the table counts the participant."),
        ("KURSIST_VTIL", lab("KURSIST_VTIL"), "Last day of the course. STYLISED: one to three times as many days as the extent asks for, in the same calendar year."),
        ("AKOMFANG", lab("AKOMFANG"), "Extent of the course: share of a full year of study, 10000 for a full year. A number here, because code divides it by 10000; the page writes it with five digits and says that the leading 0 must stay (05000 is half a year), so the real variable may be text: make it a number first. Here the full-time equivalents per participant of the education in that year (StatBank VEU20), so everybody on the same education in one year has the same."),
    ]),
}
TEXT, DATES = {"INSTNR"}, {"KURSIST_VFRA", "KURSIST_VTIL"}
for _v in SCHEMA[REG][3]:
    assert _v[0] in _LIST, f"{_v[0]} is not in Statistics Denmark's list for {REG}"
COLS = [v[0] for v in SCHEMA[REG][3]]
GROUPS = [(18, 24), (25, 39), (40, 59), (60, 79)]
LATE, HALF = 70, 0.5            # STYLISED: from this age on, this chance against those of 60 to 69
MOST = 1.0                      # STYLISED: courses of Danish a year for an immigrant, on average, at most
LONGEST = 3.0                   # STYLISED: a course lasts up to this many times as long as its extent asks for
EXISTS = {1511: (datetime.date(2017, 1, 1), None), 3319: (None, datetime.date(2017, 6, 30))}      # SOF, by law 1716 of 27 December 2016; labour-market Danish, closed on 1 July 2017
# (https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/voksen--og-efteruddannelse/sammenlignelighed)
DANISH = "H2510"                # Danish for foreigners in the 8-digit codes


def group(age):
    return next((k for k, (a, b) in enumerate(GROUPS) if a <= age <= b), None)


def table(G, y):
    """The chances of a year: (sex, age group, Danish or not) -> participants for each person in Denmark, and the educations with their cumulated weights."""
    t = str(min(y, max(map(int, K["total"]))))
    out = {}
    for s in (1, 2):
        for k, (a, b) in enumerate(GROUPS):
            people = sum(G.pop(int(t), s, x) * (HALF if x >= LATE else 1) for x in range(a, b + 1))
            for danish in (True, False):
                codes, cum, total = [], [], 0
                for c, d in sorted(K["codes"].items()):
                    n = d["people"].get(t, [0] * 8)[4 * (s - 1) + k]
                    if n and c.startswith(DANISH) == danish:
                        total += n
                        codes.append(c)
                        cum.append(total)
                out[s, k, danish] = (total / people, codes, cum)
    return t, out


def exists(udd, first, last):
    """Was there an education with this number from the first to the last day?"""
    a, b = EXISTS.get(udd, (None, None))
    return (a is None or a <= first) and (b is None or last <= b)


def poisson(rnd, mean):
    n, p, stop = 0, rnd.random(), math.exp(-mean)
    while p > stop:
        n, p = n + 1, p * rnd.random()
    return n


def after(G, files, big, seed):
    """Make the file. Each year and person has a stream of its own, so a change in one person's life moves nobody else's courses."""
    first, last = G.Y0, G.Y1
    dead = {r[0]: r[1] for r in files[f"DOD{last}"]}
    count, rows = Counter(), []
    for y in range(first, last + 1):
        t, chance = table(G, y)
        before = files[f"BEF{y - 1}12"]
        born = lambda r: int(r[1][:4])
        weight = lambda age: HALF if age >= LATE else 1.0
        # Danish goes to immigrants alone: the participants of a group, for Datamark's people of that sex and age, are shared by its immigrants
        everyone, immigrants = Counter(), Counter()
        for r in before:
            k = group(y - born(r))
            if k is not None:
                everyone[r[3], k] += weight(y - born(r))
                immigrants[r[3], k] += weight(y - born(r)) * (r[18] == 2)
        for r in before:
            pnr, sex, age = r[0], r[3], y - born(r)
            k, rnd = group(age), random.Random(f"{seed}-{y}-{pnr}")
            u = [rnd.random() for _ in range(2)]                                         # drawn for everybody
            if k is None:
                continue
            w, wanted = weight(age), []
            for danish in (True, False):
                mean, codes, cum = chance[sex, k, danish]
                if danish:
                    mean = min(MOST, mean * everyone[sex, k] / immigrants[sex, k]) if r[18] == 2 else 0.0
                if codes and mean:
                    for _ in range(poisson(rnd, mean * w)):
                        wanted.append(codes[bisect_right(cum, rnd.randrange(cum[-1]))])
            new_year, days_in, taken = datetime.date(y, 1, 1), 365 + (y % 4 == 0), []
            alive = min(days_in, (datetime.date.fromisoformat(dead[pnr]) - new_year).days) if pnr in dead else days_in       # days of the year before the day of death
            school = f"{int(r[4]):03d}9{1 + int(2 * u[0]):02d}"
            for c in wanted:
                d = K["codes"][c]
                extent = d["extent"].get(t) or round(sum(d["extent"].values()) / len(d["extent"]))
                least = max(1, math.ceil(extent * 365 / 10000))
                ends = [EXISTS.get(x, (None, None))[1] for x in d["udd"]]
                until = max(days_in if b is None else max(0, min(days_in, (b - new_year).days + 1)) for b in ends)          # the days of the year on which one of the numbers exists
                for _ in range(20):                                                      # a free place in the year; without one the course is not taken
                    length = min(days_in, math.ceil(least * (1 + (LONGEST - 1) * rnd.random())))
                    if length > until:
                        continue
                    a = rnd.randrange(until - length + 1)
                    day = new_year + datetime.timedelta(days=a)
                    if day.weekday() >= 5:
                        a -= day.weekday() - 4
                    if a < 0 or any(a <= q and p <= a + length - 1 for p, q in taken):
                        continue
                    if a + length > alive:                                               # the person dies before it ends
                        break
                    taken.append((a, a + length - 1))
                    first_, last_ = (new_year + datetime.timedelta(days=x) for x in (a, a + length - 1))
                    rows.append((pnr, first_, last_, rnd.choice([x for x in d["udd"] if exists(x, first_, last_)]), school, extent))
                    break
                else:
                    count["no place in the year"] += 1
    rows.sort(key=lambda r: (r[0], r[1]))
    name = f"{REG}{last}"
    with open(os.path.join(G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(COLS)
        w.writerows([p, u, s, a.isoformat(), b.isoformat(), x] for p, a, b, u, s, x in rows)
    big[name] = len(rows)
    print(f"   {name}: {len(rows):,} courses of {len({r[0] for r in rows}):,} people; {count['no place in the year']} without a free place in the year")


def checks(G, files, big):
    """What must hold in the finished file; the run stops if something does not."""
    name = f"{REG}{G.Y1}"
    dead = {r[0]: r[1] for r in files[f"DOD{G.Y1}"]}
    lives = {r[0]: (int(r[1][:4]), r[18]) for y in range(G.Y0 - 1, G.Y1 + 1) for r in files[f"BEF{y}12"]}
    danish = {u for c, d in K["codes"].items() if c.startswith(DANISH) for u in d["udd"]}
    known = {u for d in K["codes"].values() for u in d["udd"]}
    assert not danish & {u for c, d in K["codes"].items() if not c.startswith(DANISH) for u in d["udd"]}, f"{name}: an education number that is Danish for foreigners and something else"
    n, got, last = 0, Counter(), {}
    with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh)
        assert next(rd) == COLS
        for p, u, s, a, b, x in rd:
            n += 1
            y = int(a[:4])
            assert a <= b and b[:4] == a[:4] and G.Y0 <= y <= G.Y1, f"{name}: dates the wrong way round, or outside the year"
            assert p not in dead or b < dead[p], f"{name}: a course after the death"
            assert group(y - lives[p][0]) is not None and int(u) in known and len(s) == 6 and 0 < int(x) <= 10000, f"{name}: age, education, school or extent"
            assert exists(int(u), datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)), f"{name}: education {u} outside the years in which it existed"
            assert int(u) not in danish or lives[p][1] == 2, f"{name}: Danish for foreigners for somebody who is not an immigrant"
            assert last.get(p, "") < a, f"{name}: two courses of a person on one day"
            last[p] = b
            got[y, int(u) in danish] += 1
    assert n == big[name], f"{name}: {n} rows, {big[name]} were written"
    for y in range(G.Y0, G.Y1 + 1):       # as many courses as Denmark's numbers give for people of these ages; Danish is left out, because it may be capped
        _, chance = table(G, y)
        want = sum(chance[r[3], k, False][0] * (HALF if y - int(r[1][:4]) >= LATE else 1) for r in files[f"BEF{y - 1}12"] for k in [group(y - int(r[1][:4]))] if k is not None)
        assert abs(got[y, False] - want) <= 6 * want ** 0.5 + 0.02 * want, f"{name}: {got[y, False]} courses in {y}, the table gives {want:.0f}"
