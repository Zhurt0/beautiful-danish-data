"""Arrests, custody and prison terms (KRIN) for the population that generate.py simulates: one row per arrest, stay in custody or sentence begun, one file a year.

**DO NOT STUDY WORK, PAY OR HEALTH AROUND A STAY IN PRISON WITH THIS.** The lives were simulated without prison: more than half of the people with a sentence of more than nine months have a normal wage the year after. KRAF of version 1.0 has the
same contradiction; this register shows it day by day. It is here so that code can be written on its shape, and it will be right only with lives in which prison takes people out of work.
The draw reads no pay and no work, and hides nothing (check_no_effect_crime.py).

The sentences are KRAF's and the charges KRSI's; nothing in them changes. Published (StatBank STRAF70, fetch_victims_prison.py): how many arrests there are for each kind of offence, and how many go on to custody, from 2015 on;
for the years before, those of 2015. Whether somebody is a man or a woman is not looked at, because check_crime.py tests with it.

Rules:
- A sentence begins on or after its decision. Of type 115 (served on remand before the decision) there is a row for the custody and none for a sentence; youth sanctions (118) are not served in prison and have none.
  That custody ends with the decision and begins as many days before it as the sentence has. If the charge, a night in a hospital or an offence of the person's own lies in between, it begins after that and **is shorter than the sentence it stands for**
  (one in five): KRAF of version 1.0 has such sentences decided too soon after the charge. The arrest is then not on the day of the charge either.
- Time served: the whole sentence, or two thirds of it but at least two months (criminal code, section 38); the unsuspended part of a partly suspended sentence (types 112 and 113) always whole (section 38, 3); days in custody count (section 86).
  Refused and earlier parole are left out.
- Two sentences that both wait are served together: the youngest has IND_FGSLKOD 5 and the days, the others 0, as the page of the variable says.
- The day of release stands on the last row of a course; 1599-12-31 stands on an arrest that goes on to custody, on custody that goes straight on to the sentence (IND_LOESLKOD 5; the page of IND_LOESLDTO), and on whatever had not ended when the file was drawn. That the files are drawn early in the next year follows from the page of
  IND_FGSLDTO; that it is on 31 January is STYLISED (as for KRAN). So a long sentence has no day of release anywhere, and its length has to be taken from KRAF (AFG_UBSTRFLG).
- While somebody is inside there is no night in a hospital or a psychiatric ward, no birth, no offence of their own, and they are nobody's victim: the start is laid so. This reads the days of those stays, and it means that hospital stays are a little fewer in those years.

STYLISED, as in generate.py: whose charge leads to an arrest (at random; to custody HELD times as often if an unsuspended sentence follows); arrest on the day of the charge; the length of custody (HELD_DAYS); the wait for a place (WAIT, at most
LATEST days); which jail or prison. A jail is one of the region the person lives in on that day, whether or not it was open that year; prisons are dealt at random.
Who is sentenced is KRAF's, and KRAF of version 1.0 looks at neither sex nor age enough: far too many sentences are of people of 15 to 17 and of women (the README has the numbers). They are all put in an ordinary prison.
IND_UBSTRFKO and IND_UBSTRFLG (0, in the real file too since 2007), IND_OVERFKOD (-, no transfers here) and IND_INRMARK (1) hold one value each.
Left out: arrests that go straight on to prison (about one every three years here), people who serve a fine,
IND_AFGIVKOD, IND_GER9, parole details, place of birth and citizenship.
Not verified: whether IND_AFGOEDTO and IND_AFGTYPKO are filled for arrests and custody (here only for sentences); IND_LOESLKOD for sentences (empty here: no code of the list means plain parole)."""
import json, os, random, re
from collections import Counter, defaultdict
from datetime import date, timedelta
import homes_register as HOM
from psychiatry_register import rows_of

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "imprisonment.json"), encoding="utf-8"))
_DST = json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]["KRIN"]["variables"]
OPEN = "1599-12-31"
DAY = timedelta(days=1)

# ---------- what is set by hand (STYLISED) ----------
HELD = 20                          # a charge that ends in an unsuspended sentence, against others
HELD_DAYS = (3.6, 0.8)             # logarithm of the days in custody: middle 37 days
WAIT, LATEST = 90, 1000            # mean and longest days from the decision to the first day in prison
FULL = 0.9                         # a year with fewer charges than this share of the middle year lacks charges (their decisions fall after the last year), so it gets fewer arrests

SERVED_BEFORE, YOUTH, PARTLY = 115, 118, (112, 113)
LINES = {o for v in K["arrests"].values() for o in v}

lab = lambda v: next(x[1] for x in _DST if x[0] == v)
SCHEMA = {
    "KRIN": ("Kriminalstatistik indsættelser",
             "Crime statistics, arrests, custody and prison: one row per arrest, stay in custody or sentence begun in the year. DO NOT study work, pay or health around a stay in prison: people here go on working and earning while they are inside",
             "KRIN200812 ... KRIN202512", [
        ("PNR", lab("PNR"), "Person identifier. Several rows per person and case."),
        ("JOURNR", lab("JOURNR"), "Case number: of the charge in KRSI for arrests and custody, of the decision in KRAF for sentences (the same number)."),
        ("IND_FGSLKOD", lab("IND_FGSLKOD"), "Text: 1 arrested, 3 in custody, 5 serving a sentence, 0 a sentence served together with a younger one (its row, the 5 of the same day, has the days). The real files also have 2, an arrest upheld."),
        ("IND_FGSLDTO", lab("IND_FGSLDTO"), "First day: of the arrest, of custody, or of the sentence. An arrest is on the day of the charge (SIG_SIGTDTO), but later for sentences served before the decision (AFG_AFGTYP3 115 in KRAF): join arrests to charges by JOURNR, not by the date. STYLISED: three months after the decision on average, at once for those in custody."),
        ("IND_LOESLDTO", lab("IND_LOESLDTO"), "Day of release. It stands only on the last row of a course: 1599-12-31 on an arrest that goes on to custody, on custody that goes straight on to the sentence, on code 0, and on everything that had not ended on 31 January after the year of the file. The days of a long sentence are in KRAF (AFG_UBSTRFLG)."),
        ("IND_GER7", lab("IND_GER7"), "The offence, as SIG_GER7 in KRSI or AFG_GER7 in KRAF; from 2020 the first four digits followed by 000."),
        ("IND_LOESLKOD", lab("IND_LOESLKOD"), "Text, how an arrest or custody ended: 2 released by the police within 24 hours, 4 released after custody, 5 straight on to the sentence. Empty for sentences and for an arrest that goes on to custody."),
        ("IND_FGSLSTED", lab("IND_FGSLSTED"), "Place, text, codes of the real list: a jail in the person's region for arrests and custody, a prison for sentences. STYLISED which one, and whether it was open is not checked. The codes changed in August 2009: 90xx and xxA1 before, Fxxx and Axxx after."),
        ("IND_AFGOEDTO", lab("IND_AFGOEDTO"), "Date of the decision, AFG_AFGOEDTO in KRAF. Empty for arrests and custody (not verified)."),
        ("IND_AFGTYPKO", lab("IND_AFGTYPKO"), "The police's code for the kind of decision, AFG_AFGTYPKO in KRAF. Empty for arrests and custody (not verified)."),
        ("IND_FGSLALD", lab("IND_FGSLALD"), "Age on the first day."),
        ("IND_KOEN", lab("IND_KOEN"), "Sex: 1 man, 2 woman."),
        ("IND_UBSTRFKO", lab("IND_UBSTRFKO"), "0. There is one value here, so it cannot be analysed; in the real files too it is 0 since 2007. Before, it told the kind of unsuspended sentence (2 prison, 3 custody without a fixed end, 6 life). The kind is AFG_AFGTYP3 in KRAF. Text."),
        ("IND_UBSTRFLG", lab("IND_UBSTRFLG"), "0. There is one value here, so it cannot be analysed; in the real files too it is 0 since 2007. Before, it was the length of the sentence in days (9999 life). The length is AFG_UBSTRFLG in KRAF."),
        ("IND_OVERFKOD", lab("IND_OVERFKOD"), "-, the first or only stay with this IND_FGSLKOD. There is one value here, so it cannot be analysed: nobody is moved. The real register also has X, a transfer from another prison or jail: there, count persons and cases, not rows. Text."),
        ("IND_INRMARK", lab("IND_INRMARK"), "Kind of person number: 1 correct. There is one value here, so it cannot be analysed. The real register also has 0 not stated, 2 unknown or missing, as for many foreigners, 3 a foreigner whose day of birth is not known, 5 a person who is not identified."),
    ])}
TEXT, DATES = {"IND_FGSLKOD", "IND_LOESLKOD", "IND_FGSLSTED", "IND_UBSTRFKO", "IND_OVERFKOD"}, {"IND_FGSLDTO", "IND_LOESLDTO", "IND_AFGOEDTO"}


def served(days, kind):
    """How much of a sentence is served."""
    return days if kind in PARTLY else max(min(days, 60), -(-2 * days // 3))


def group(d7):
    """The line of STRAF70 an offence is in; 3810 stands for its two lines on acts under it."""
    four = str(d7)[:4]
    if four == "3810":
        return four
    pairs = [o for o in LINES if len(o) == 8 and four in (o[:4], o[4:])]
    return next((o for o in (four, *pairs, four[:3] + "AVA", "111AVA" if four[:2] == "11" else "", four[:2] + "AVA", four[:1] + "AVA") if o in LINES), None)


def wanted(y, line, how):
    """Published arrests of a year; before the first year of the table those of the first."""
    t = K["arrests"][str(max(y, min(map(int, K["arrests"]))))]
    return sum(t.get(o, {}).get(how, 0) for o in (("38102", "38105") if line == "3810" else (line,)))


class Inside:
    """Who cannot be locked up when: nights in hospital, births, days as a victim, own offences; and who already is."""

    def __init__(self, G, files):
        self.shut, self.died = defaultdict(list), {p.pnr: p.died for p in G.ALL}
        day = date.fromisoformat
        for name in sorted(os.listdir(G.OUT)):
            if re.fullmatch(r"(LPR_ADM|PSYK_ADM)\d{4}\.csv", name):
                for q, kind, a, b in rows_of(G, name[:-4], "PNR", "C_PATTYPE", "D_INDDTO", "D_UDDTO"):
                    if kind == "0":
                        self.shut[q].append((day(a), day(b)))
        for p in G.ALL:
            if p.mor:
                self.shut[p.mor].append((p.born, p.born))
        self.own = defaultdict(set)                            # days of own offences
        for name, rows in files.items():
            if name.startswith("KROF"):
                for r in rows:
                    self.shut[r[0]].append((day(r[3]), day(r[3])))
            if name.startswith("KRSI"):
                for r in rows:
                    self.own[r[0]].add(day(r[3]))

    def clash(self, q, a, b, own=None):
        """The last day of something that is in the way between two days, or None. own: from this day on, and before the last, no offence of the person's own either."""
        ends = [e for s, e in self.shut.get(q, ()) if s <= b and a <= e]
        if own:
            ends += [d for d in self.own.get(q, ()) if own <= d < b]
        return max(ends, default=None)

    def add(self, q, a, b):
        self.shut[q].append((a, b))


def after(G, files, homes, seed):
    """homes: the table of homes_register.py. Needs KROF, and LPR_ADM and PSYK_ADM on disk. Every person, and every year and kind of offence, has a random stream of its own."""
    day, inside, count = date.fromisoformat, Inside(G, files), Counter()
    person = {p.pnr: p for p in G.ALL}
    first, last = date(G.Y0, 1, 1), date(G.Y1, 12, 31)
    region = lambda q, d: str(G.C["kom"][homes["homes"][HOM.on(homes["at"][q], d)].kom][2])       # of the home on that day: it chooses the jail
    decision, charge = {}, {}
    for y in range(G.Y0, G.Y1 + 1):
        for r in files[f"KRAF{y}12"]:
            decision[r[1]] = (r[0], day(r[2]), r[3], int(r[4]), r[7], r[5])
        for r in files[f"KRSI{y}12"]:
            charge[r[1]] = (r[0], day(r[2]), r[5])
    rows = defaultdict(list)
    code = lambda d7, y: int(str(d7)[:4] + "000") if y >= 2020 else d7

    def place(q, a, kind):
        w = "new" if a.isoformat() >= K["new_places_from"] else "old"
        r = random.Random(f"{seed}:place:{q}:{a}")
        return r.choice(K["jails"][w][region(q, a)] if kind in "13" else K["prisons"][w])

    def write(q, j, kind, a, b, how, d7, given=("", "")):
        """One row. b: the last day, None if it is not known. The day of release stands only if the course ends there."""
        if a < first or a > last:
            count["began outside the years"] += 1
            return
        known = b is not None and b <= date(a.year + 1, 1, 31)
        p = person[q]
        rows[a.year].append([q, j, kind, a.isoformat(), b.isoformat() if known and how != "5" else OPEN, code(d7, a.year), how if known else "", place(q, a, kind), *given,
                             a.year - p.born.year - ((a.month, a.day) < (p.born.month, p.born.day)), p.sex, "0", 0, "-", 1])

    def hold(q, j, d7, arrest, custody, end, how):
        """An arrest that goes on to custody."""
        write(q, j, "1", arrest, None, "", d7)
        write(q, j, "3", custody, end, how, d7)
        inside.add(q, arrest, end)
        kept[j] = (end - custody).days

    def serve(q, batch, a, b):
        """Sentences served together; the last of them is the youngest."""
        b = b if alive(q, b) else inside.died[q]               # some die in prison
        for x in batch:
            _, on, d7, _, _, police = decision[x]
            write(q, x, "5" if x == batch[-1] else "0", a, b if x == batch[-1] else None, "", d7, (on.isoformat(), police))
            done.add(x)
        inside.add(q, a, b)

    kept, done = {}, set()                                     # case -> days in custody; cases whose sentence has its row
    alive = lambda q, d: inside.died[q] is None or d < inside.died[q]
    # 1. sentences served before the decision
    for j, (q, given, d7, kind, days, _) in sorted(decision.items()):
        if kind == SERVED_BEFORE and days:
            a = given - timedelta(days=days)
            if j in charge:
                a = max(a, charge[j][1])
            while a < given and (e := inside.clash(q, a, given, own=a + DAY)) is not None:
                a = e + DAY
            if a < given and alive(q, given):
                if a < first:
                    write(q, j, "3", a, given, "4", d7)        # its rows are in a file before the first
                    inside.add(q, a, given)
                else:
                    hold(q, j, d7, a, a, given, "4")
                kept[j] = (given - a).days
                count["sentences served before the decision"] += 1
                count["of them, custody shorter than the sentence"] += kept[j] < days
            else:
                count["served before the decision, no room"] += 1
    # 2. custody: only main charges, because the decision on a further one is that of another case
    charges = defaultdict(list)
    for j, (q, d, d7) in sorted(charge.items()):
        if j not in kept:
            charges[d.year, group(d7)].append(j)
    size = Counter(y for (y, _), v in charges.items() for _ in v)
    middle = sorted(size.values())[len(size) // 2]
    want = {}
    for (y, line), L in sorted(charges.items(), key=lambda x: (x[0][0], str(x[0][1]))):
        if line is None:
            continue
        rnd = random.Random(f"{seed}:arrests:{y}:{line}")
        scale = len(files[f"BEF{y}12"]) / sum(G.pop(y, s, a) for s in (1, 2) for a in range(126)) * min(1.0, size[y] / (FULL * middle))
        n = {how: wanted(y, line, how) * scale for how in ("custody", "released")}
        want[y, line] = n = {how: int(x) + (rnd.random() < x - int(x)) for how, x in n.items()}
        n["custody"] -= sum(1 for j in kept if j in charge and charge[j][1].year == y and group(charge[j][2]) == line)
        order = sorted((j for j in L if j in decision), key=lambda j: rnd.random() ** (1 / (HELD if decision[j][4] and decision[j][3] != YOUTH else 1)), reverse=True)
        for j in order:
            if n["custody"] <= 0:
                break
            q, d, d7 = charge[j]
            r = random.Random(f"{seed}:custody:{j}")
            start = d + DAY * (r.random() < 0.5)
            long = max(2, round(r.lognormvariate(*HELD_DAYS)))
            _, given, _, kind, days, _ = decision[j]
            stay = served(days, kind) if days and kind != YOUTH else 0             # what there is to serve in all
            how, end = "4", min(given, start + timedelta(days=long))
            if stay and (end - start).days > stay - 7:         # not longer than what is to be served
                end = start + timedelta(days=max(1, stay // 2))
            if end <= start or end > given or not alive(q, end + DAY) or inside.clash(q, d, end, own=start + DAY) is not None:
                continue
            out = end + timedelta(days=max(1, stay - (end - start).days))
            if stay and end == given and inside.clash(q, end + DAY, out, own=end + DAY) is None:
                how = "5"
            hold(q, j, d7, d, start, end, how)
            if how == "5":
                serve(q, [j], end, out)
            n["custody"] -= 1
        count["custody not placed"] += max(0, n["custody"])
    # 3. sentences, for each person in the order of the decisions; those that wait at the same time are served together
    todo = defaultdict(list)
    for j, (q, given, d7, kind, days, police) in decision.items():
        if days and kind not in (SERVED_BEFORE, YOUTH) and j not in done:
            todo[q].append((given, j))
    for q, L in sorted(todo.items()):
        L.sort()
        while L:
            given, j = L.pop(0)
            r = random.Random(f"{seed}:sentence:{j}")
            wait = min(1 + int(r.expovariate(1 / WAIT)), 365)
            batch = [j]

            def fit(batch, a, latest):
                """The first day from a on on which the batch can begin, and its last."""
                stay = sum(max(1, served(decision[x][4], decision[x][3]) - kept.get(x, 0)) for x in batch)
                while a <= latest:
                    e = inside.clash(q, a, a + timedelta(days=stay), own=a)
                    if e is None:
                        return a, a + timedelta(days=stay)
                    a = e + DAY
                return None
            got = fit(batch, given + timedelta(days=wait), given + timedelta(days=LATEST)) or fit(batch, given + DAY, given + timedelta(days=LATEST))
            while got and L and L[0][0] <= got[0]:             # another decision while this one waits
                more = fit(batch + [L[0][1]], got[0], given + timedelta(days=LATEST))
                if more is None:
                    break
                batch.append(L.pop(0)[1])
                got = more
            if got is None:
                count["sentence that finds no room"] += 1
                continue
            a, b = got
            if not alive(q, a) or a > last:
                count["sentence not begun: dead, or after the last year"] += len(batch)
                continue
            serve(q, batch, a, b)
    # 4. arrests that end within a day: charges of people who are not inside that day
    for (y, line), L in sorted(charges.items(), key=lambda x: (x[0][0], str(x[0][1]))):
        if line is None:
            continue
        rnd, n = random.Random(f"{seed}:released:{y}:{line}"), want[y, line]["released"]
        L = [j for j in L if j not in kept]
        rnd.shuffle(L)
        for j in L:
            if n <= 0:
                break
            q, d, d7 = charge[j]
            e = d + DAY * (rnd.random() < 0.5)
            if alive(q, e) and inside.clash(q, d, e) is None:
                write(q, j, "1", d, e, "2", d7)
                inside.add(q, d, e)
                n -= 1
        count["arrests not placed"] += n
    for y in range(G.Y0, G.Y1 + 1):
        files[f"KRIN{y}12"] = sorted(rows[y], key=lambda r: (r[0], r[3], {"1": 0, "3": 1, "0": 2, "5": 3}[r[2]], r[1]))
    kinds = Counter(r[2] for v in rows.values() for r in v)
    print(f"   arrests, custody and prison: {sum(kinds.values()):,} rows {dict(sorted(kinds.items()))}; {dict(count)}", flush=True)


def checks(G, files, homes):
    """homes: the table of homes_register.py. What must hold in the finished rows; the run stops if one fails."""
    listed = {x[0] for x in _DST if len(x) == 4}
    assert all(v[0] in listed for v in SCHEMA["KRIN"][3]), "KRIN: a name that is not in Statistics Denmark's list"
    day, inside = date.fromisoformat, Inside(G, files)
    person, decision, charge, stays, begun = {p.pnr: p for p in G.ALL}, {}, {}, defaultdict(list), set()
    for y in range(G.Y0, G.Y1 + 1):
        for r in files[f"KRAF{y}12"]:
            decision[r[1]] = r
        for r in files[f"KRSI{y}12"]:
            charge[r[1]] = r
    where = {x: g for w in K["jails"].values() for g, l in w.items() for x in l}
    for y in range(G.Y0, G.Y1 + 1):
        for q, j, kind, a, b, d7, how, jail, on, police, age, sex, *_ in files[f"KRIN{y}12"]:
            what, p, s, e = f"KRIN{y}12, {q}, {kind} from {a}", person[q], day(a), None if b == OPEN else day(b)
            assert s.year == y and age >= 15 and sex == p.sex and (p.died is None or s < p.died and (e is None or e <= p.died)) and (e is None or e >= s), f"{what}: not in the year, under 15 or dead"
            if kind in "05":
                r = decision[j]
                assert r[0] == q and r[7] > 0 and int(r[4]) not in (SERVED_BEFORE, YOUTH) and r[2] <= a and (on, police) == (r[2], r[5]) and j not in begun, f"{what}: no unsuspended sentence before it, or twice"
                begun.add(j)
            else:
                r = charge.get(j) or decision[j]
                assert r[0] == q and (j not in charge or r[2] <= a), f"{what}: not after the person's own charge"
                assert where[jail] == str(G.C["kom"][homes["homes"][HOM.on(homes["at"][q], s)].kom][2]), f"{what}: a jail of another region than the home"
            assert how != "5" or e is None, f"{what}: a day of release, although the person goes straight on to the sentence"
            assert kind not in "35" or e is None or not any(s < d < e for d in inside.own.get(q, ())), f"{what}: an offence of the person's own while inside"
            assert str(d7)[:4] == str(r[5] if j in charge and kind in "13" else decision[j][3])[:4], f"{what}: another offence"
            if kind != "0":
                stays[q].append((s, e, kind, j))
            assert inside.clash(q, s, e or s) is None, f"{what}: in a hospital, giving birth or somebody's victim at the same time"
    for q, L in stays.items():
        L.sort(key=lambda x: (x[0], x[2]))
        for x, z in zip(L, L[1:]):
            assert (x[1] or x[0]) <= z[0] and (x[2] != "5" or x[1] is None or x[1] < z[0]), f"KRIN, {q}: in two places at once, {x} and {z}"
    print(f"   arrests, custody and prison: {sum(map(len, stays.values())):,} rows checked", flush=True)
