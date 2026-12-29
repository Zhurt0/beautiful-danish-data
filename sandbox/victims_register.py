"""The victims of reported crimes (KROF) for the population that generate.py simulates: one row per victim and case, one file a year.

A victim is put on a reported case that KRAN already has: the case number, the offence, the day and the municipality are KRAN's, and nothing in KRAN, KRSI or KRAF changes.
**Being a victim changes nobody's pay, work, health or life here, and nothing of the kind makes one** (check_no_effect_crime.py): the draw reads sex, age, and who lives in the municipality of the case on its day.

Published (StatBank STRAF5, fetch_victims_prison.py): how many victims each kind of offence has in every year, scaled to the people here; the nine-digit offence, by its victims in the year; and how much more often each sex and
age is a victim, for each kind of offence and period of six years. Who the victims of 2008, 2013, 2018, 2023 and 2025 were is not read, because check_crime.py tests with it.

STYLISED, as in generate.py, is everything else:
- Which case: first the nine-digit offence, by the published victims of the year, then a report of that offence. To 2019 a report has a seven-digit code, and only reports with the code of the same words are used; from 2020 any report of the kind.
  They are dealt out in a random order, and start again from the first when there are more victims than reports. KRAN of version 1.0 gives every seven-digit code of a kind the same chance, so to 2019 the common offences have too few reports:
  up to PER_CASE victims share one. **Do not count victims per case.** What an offence has no reports for goes to the other offences of the kind, but none gets more than TIMES its published number, or rare offences would become common ones; the rest of the victims are left out.
- An offence is used only while it is in force: its first day in Statistics Denmark's list is not after the year, its last day not before the day of the offence.
- Who: at random by the rates, among everybody who lived in the municipality on the day, with the age the offence names ("child under 12"). Never the person charged in the case. Victims are not poorer than others, not victims again more often
  than chance, and do not know who did it: **violence by a partner cannot be studied here**.
Left out: offences whose victim dies (homicide, killing on request, help to suicide, violence with death), because these people live on here (deaths by violence are in DODSAASG, on other days and in other cases); careless conduct at a birth, because no table says whether the child or the mother is the victim;
victims without a known person, 3 to 6 per cent (so OFR_INRMARK is 1, a correct number, for all); OFR_KATEGORI, the injured or who reported it (no share is published); OFR_GERKOD, the police's own code; BOPIKOM, whose meaning in this
file is not verified.
Not verified: whether OFR_KOMKOD is the place of the offence or the home of the victim; the page can be read both ways, and here they are the same."""
import json, os, random
from collections import Counter, defaultdict
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "victims.json"), encoding="utf-8"))
_DST = json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]["KROF"]["variables"]
PER_CASE, TIMES = 8, 5             # at most so many victims in a case; at most so many times the published victims of a nine-digit offence
TRIES = 3000                       # draws before everybody in the municipality is looked at one by one
GROUPS = [(0, 4), (5, 9), (10, 14), (15, 19), (20, 24), (25, 29), (30, 39), (40, 49), (50, 59), (60, 69), (70, 79), (80, 125)]
GROUP = [next(f"{lo}-{hi}" if hi < 125 else "80-" for lo, hi in GROUPS if lo <= a <= hi) for a in range(126)]
OPEN = "9999-12-31"
WOMEN = ("kvindelig",)             # an offence that only a woman can be the victim of

lab = lambda v: next(x[1] for x in _DST if x[0] == v)
SCHEMA = {
    "KROF": ("Ofre for straffelovsforbrydelser",
             "Crime statistics, victims: one row per victim and reported case in KRAN. Victims are drawn by sex, age and municipality and know nothing of the person charged, so violence by a partner cannot be studied here", "KROF200812 ... KROF202512", [
        ("PNR", lab("PNR"), "The victim. A person can be a victim several times in a year."),
        ("JOURNR", lab("JOURNR"), "Case number: the report in KRAN of the same year; the charge in KRSI has it too. Several victims can share a case, before 2020 far too many (up to 8): do not count victims per case."),
        ("OFR_GER7", lab("OFR_GER7"), "The offence, ANM_GER7 of the case; from 2020 the first four digits followed by 000. Offences whose victim dies are not here."),
        ("OFR_GERFRADT", lab("OFR_GERFRADT"), "First date of the offence, ANM_STARTDTO of the case. It can lie in the year before."),
        ("OFR_KOMKOD", lab("OFR_KOMKOD"), "Municipality: ANM_KOMKOD of the case, and here always the one the victim lived in on that day. Which of the two the real variable is, is not verified."),
        ("OFR_GER9", lab("OFR_GER9"), "The offence in nine digits. By the published number of victims of the year, and only while the code is in force. To 2019 its text is that of OFR_GER7. The first four digits are those of OFR_GER7."),
        ("OFR_ALDER", lab("OFR_ALDER"), "Age on the day of the offence."),
        ("OFR_KON", lab("OFR_KON"), "Sex: 1 man, 2 woman."),
        ("OFR_INRMARK", lab("OFR_INRMARK"), "Kind of person number: 1 correct. There is one value here, so it cannot be analysed: victims without a known person (3 to 6 in 100) are not here. The real register also has 0 not stated, 2 unknown or missing, as for many foreigners, 3 a foreigner whose day of birth is not known, 5 a person who is not identified, 7 and 8 firms, 9 others."),
    ])}
TEXT, DATES = set(), {"OFR_GERFRADT"}


def age_on(born, day):
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def rates(G, kind, y, _seen={}):
    """How often each sex and age group is a victim of this kind of offence, against each other: victims over people, in the period of the year; where the kind has none in it, in all."""
    p = str((y - K["first"]) // K["period"])
    if (kind, p) not in _seen:
        who, used = K["who"].get(kind, {}), K["years_used"]
        t = who.get(p)
        if t is None:
            t = Counter()
            for v in who.values():
                t.update(v)
        else:
            used = [x for x in used if str((x - K["first"]) // K["period"]) == p]
        people = Counter()
        for x in used:
            for s in (1, 2):
                for a in range(126):
                    people[s, GROUP[a]] += G.pop(x, s, a)
        _seen[kind, p] = {k: t.get(f"{k[0]}:{k[1]}", 0) / n for k, n in people.items()}
    return _seen[kind, p]


def in_force(code, day, y):
    """Is a nine-digit offence, committed on the day and in the file of the year, one of the list?"""
    first, last = K["codes"][code]["valid"]
    return first <= f"{y}-12-31" and (last or OPEN) >= day.isoformat()


def pick(weights, u):
    """The key a number u between 0 and 1 falls on, in the order of the keys."""
    total, acc = sum(weights.values()), 0.0
    for k in sorted(weights):
        acc += weights[k]
        if u * total < acc:
            return k
    return max(k for k in weights if weights[k] > 0)


def after(G, files, homes, seed):
    """homes: the table of homes_register.py. Every year and kind of offence has a random stream of its own."""
    person = {p.pnr: p for p in G.ALL}
    lives = defaultdict(list)                                  # municipality -> (person, first day, last day)
    for q in sorted(homes["at"]):
        for h, a, b in homes["at"][q]:
            lives[str(homes["homes"][h].kom)].append((person[q], a, b))
    accused = defaultdict(set)
    for name, rows in files.items():
        if name[:4] in ("KRSI", "KRAF"):
            for r in rows:
                accused[r[1]].add(r[0])
    lost = Counter()
    for y in range(G.Y0, G.Y1 + 1):
        scale = len(files[f"BEF{y}12"]) / sum(G.pop(y, s, a) for s in (1, 2) for a in range(126))
        cases = defaultdict(list)
        for r in files[f"KRAN{y}12"]:
            if str(r[1]).endswith("000") or str(r[1]) in K["seven_to_nine"]:
                cases[str(r[1])[:4]].append(r)
        out = []
        for kind, n in sorted(K["number"].get(str(y), {}).items()):
            rnd = random.Random(f"{seed}:{y}:{kind}")
            n *= scale
            n = int(n) + (rnd.random() < n - int(n))
            L = cases[kind][:]
            if not L:
                lost["no case"] += n
                continue
            rnd.shuffle(L)
            of_kind = {c: v["by_year"][str(y)] for c, v in K["codes"].items() if c[:4] == kind and v["by_year"].get(str(y))}
            of_code, turn = defaultdict(list), Counter()       # the reports of each nine-digit offence; how many victims they have been given
            for r in L:
                d7, day = str(r[1]), date.fromisoformat(r[5])
                w = {c: of_kind[c] for c in K["seven_to_nine"].get(d7, of_kind if d7.endswith("000") else ()) if c in of_kind and in_force(c, day, y)}
                if w:
                    of_code[pick(w, rnd.random())].append(r)
            all_ = sum(of_kind.values())
            most_of = {c: min(PER_CASE * len(l), int(TIMES * n * of_kind[c] / all_ + rnd.random())) for c, l in sorted(of_code.items())}
            rate, there = rates(G, kind, y), defaultdict(set)
            most = max(rate.values())
            for k in range(n):
                free = {c: of_kind[c] for c, m in most_of.items() if turn[c] < m}
                if not free:
                    lost["too few cases of the common offences"] += n - k
                    break
                c = pick(free, rnd.random())
                r = of_code[c][turn[c] % len(of_code[c])]
                turn[c] += 1
                j, kom, day = r[0], str(r[2]), date.fromisoformat(r[5])
                (lo, hi), text = K["codes"][c]["ages"], K["codes"][c]["text"].lower()

                def weight(s):
                    p, a, b = s
                    if a > day or b is not None and b < day or p.born > day or p.died is not None and p.died <= day or p.pnr in there[j] or p.pnr in accused[j]:
                        return 0
                    x = age_on(p.born, day)
                    return rate[p.sex, GROUP[min(x, 125)]] if lo <= x <= hi and (p.sex == 2 or not any(w in text for w in WOMEN)) else 0
                near = lives[kom]
                found = next((s for s in (near[rnd.randrange(len(near))] for _ in range(TRIES)) if rnd.random() * most < weight(s)), None)
                if found is None:                              # few people can be: look at all of them
                    w = [weight(s) for s in near]
                    if not sum(w):
                        lost["nobody of that age"] += 1
                        continue
                    found = rnd.choices(near, weights=w)[0]
                p = found[0]
                there[j].add(p.pnr)
                out.append([p.pnr, j, r[1], r[5], r[2], int(c), age_on(p.born, day), p.sex, 1])
        files[f"KROF{y}12"] = sorted(out)
    total = sum(len(files[f"KROF{y}12"]) for y in range(G.Y0, G.Y1 + 1))
    print(f"   victims: {total:,} rows; not placed: {dict(lost)}", flush=True)
    assert lost["no case"] + lost["nobody of that age"] <= 5 + 0.03 * total and lost["too few cases of the common offences"] <= 5 + 0.1 * total, f"KROF: too many victims without a case or a person: {dict(lost)}"


def checks(G, files, homes):
    """What must hold in the finished rows; the run stops if one fails."""
    listed = {x[0] for x in _DST if len(x) == 4}
    assert all(v[0] in listed for v in SCHEMA["KROF"][3]), "KROF: a name that is not in Statistics Denmark's list"
    person, accused = {p.pnr: p for p in G.ALL}, defaultdict(set)
    for name, rows in files.items():
        if name[:4] in ("KRSI", "KRAF"):
            for r in rows:
                accused[r[1]].add(r[0])
    seen, shared = set(), Counter()
    for y in range(G.Y0, G.Y1 + 1):
        case = {r[0]: r for r in files[f"KRAN{y}12"]}
        for q, j, d7, day, kom, d9, age, sex, _ in files[f"KROF{y}12"]:
            what, d, p, c = f"KROF{y}12, {q} in {j}", date.fromisoformat(day), person[q], K["codes"][str(d9)]
            assert (d7, day, kom) == (case[j][1], case[j][5], case[j][2]), f"{what}: not the case of KRAN"
            assert (q, j) not in seen and q not in accused[j], f"{what}: twice in the case, or charged in it"
            assert p.born <= d and (p.died is None or d < p.died) and (age, sex) == (age_on(p.born, d), p.sex), f"{what}: not alive, or another age or sex"
            assert any(a <= d and (b is None or d <= b) and homes["homes"][h].kom == kom for h, a, b in homes["at"][q]), f"{what}: did not live there"
            assert c["ages"][0] <= age <= c["ages"][1] and str(d9)[:4] == str(d7)[:4] and (str(d7).endswith("000") or str(d9) in K["seven_to_nine"][str(d7)]), f"{what}: the nine digits do not fit"
            assert in_force(str(d9), d, y) and c["by_year"].get(str(y)), f"{what}: a nine-digit offence that is not in force, or has no victim in Denmark that year"
            seen.add((q, j))
            shared[j] += 1
    assert max(shared.values(), default=0) <= PER_CASE, "KROF: too many victims in one case"
    print(f"   victims: {len(seen):,} rows checked", flush=True)
