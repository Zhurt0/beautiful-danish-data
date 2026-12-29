"""People's bank accounts as banks and other lenders report them to the tax agency: RAW_URTE_PERS (loans) and RAW_IRTE_PERS (deposits), 2008 to 2025. Older code calls them URTE or URTEPERS, and IRTE or IRTEPERS.

A row is a person, an account and an entry. **The accounts only split what IND has**: per person and year the balances of loans add up to BANKGAELD and those of deposits to BANKAKT; interest on loans adds up to
RUDGBANK x BANKGAELD / (BANKGAELD + PANTGAELD) plus RENTUDIO, interest on deposits to QRENTIND x BANKAKT / INDESTPI, or to all of QRENTIND where INDESTPI is 0.
**So do not study interest rates with them.** IND holds debt and interest that were drawn apart: interest over balance is noise. RENTUDIO, here all interest of people without debt on 31 December, is "other interest" in the real
IND, not interest to banks.

Published (fetch_bank_accounts.py has the sources; the numbers are in bank_accounts.json): sizes of the banks (five largest and Herfindahl index of the ECB), the share of loans for house purchase in the debt and the rate of each
kind of loan with its deciles (Danmarks Nationalbank through StatBank), the share of people behind on loans (Eurostat), rows per inhabitant in 2008 (Statistics Denmark, times 0.6).
STYLISED, set by hand:
- which accounts: everybody has one for deposits, from 18 one for loans, used or not, and a quarter a second bank; EXTRA more accounts for deposits, each open or shut with a yearly chance FLIP to change; everybody who
  owns their home has a loan of type 53. Bank debt and deposits jump in IND from year to year. **The accounts do not open and close with the money**: a jump is a balance that goes to 0 or comes from it;
- the loan of type 53 opens and closes with LEJEV_EGEN_BOLIG of IND, above 0 or not, and **that is mostly no home bought or sold**: the column goes on and off while people stay at their address in BEF and are owners in
  EJER or not;
- a new main bank for CHANGE of the people a year: the accounts there close, with the balance 0 on 31 December, and others open at the new bank;
- a couple that lives together and owns its home has a joint account for deposits (JOINT_SAVE) and one for loans (JOINT_LOAN), opened some years after both became true. When one of the two ends (they part, one dies, or the
  column above goes to 0 for both), both accounts end: a last row with the balance 0 for those still in IND. Both halves have one number and code 4. **That each row has half the amount is a guess**: the real file may have the whole balance on both rows. Halves are needed for the sums with IND;
- interest of people without debt is on a loan from a company that is no bank, repaid in the year: balance 0, no branch, and a new number each year;
- the smallest SENT banks have their data sent by one centre: OP_SE_NR is the centre and IBERT_SE_NR the bank;
- arrears: Eurostat's share, lasting three years on average (STAY), on the largest loan of one's own that had a balance or interest in an earlier year. Tied to nothing but having such a loan;
- corrections (WRONG): three rows, the entry, the same with minus and the right one, so that sums stay right. Only faccini2026's program describes the row with minus;
- years left: they fall by one a year. When the last is over, the account closes with the balance 0 and the person has a new loan of the same kind at the same bank, with another number. OVERDRAFT of the loans that are
  not for a home have no end (99), because everybody has such an account, used or not;
- the spread of the rate from person to person, days and times of the entries, share savings accounts (8) from 2019, with the amount 0.
Banks, companies, branches and numbers are made up; none is in FIRM. The file sizes of the real years 2013 to 2019, up to three times those of 2008, are not copied.
No register reads these, and no draw here reads pay, work, benefits, illness, births or deaths (check_no_effect_accounts.py)."""
import csv, datetime, json, math, os, random
from bisect import bisect
from itertools import accumulate, groupby
from operator import itemgetter

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "bank_accounts.json"), encoding="utf-8"))
FIRST, LAST = D["years"]
ADULT, SECOND, CHANGE, FLIP, STAY, WRONG = 18, 0.25, 0.04, 0.1, 2 / 3, 0.02        # STYLISED, all of them
EXTRA = (0.16, 0.36, 0.32, 0.16)                      # shares of people with 0, 1, 2, 3 more accounts for deposits; half of these are open at a time
JOINT_SAVE, JOINT_LOAN, WAIT = 0.6, 0.15, 0.3         # shares of the couples; chance a year that the account is opened
SHARES_FROM, SHARES = 2019, 0.08                      # share savings accounts: the first year, and the chance a year for an adult who has shares and no such account
SENT, COMPANIES = 15, 20
TERM = {"53": (20, 30), "56": (5, 10)}                # years of a new loan; one of the first file has from 1 to the most of them left
OVERDRAFT = 0.9                                       # of the loans of type 56
_PDF = "Statistics Denmark, list of variables from the tax agency, https://www.dst.dk/ext/8385618936934/0/forskning/Variabelliste-Udviklings-og-Forenklingsstyrelsen-(pdf)--pdf"


def _columns(loan):
    owner, amount = ("EJERSTATUS_KOD", "REST_GAELD_BLB") if loan else ("EJERSTATU_KOD", "ISTAA_BLB")
    year = "Income year. The name is INDK_AAR to 2019 and _INDK_AAR from 2020, as in the real files."
    v = [("PNR", "Personnummer", "Person identifier: people of IND of the same year."), ("INDK_AAR", "Indkomstår", year, (None, 2019)), ("_INDK_AAR", "Indkomstår", year, (2020, None)),
         ("OP_SE_NR", "Overførers CVR-/SE-nummer", "Who sent the data: the bank or lender, or a centre that sends for small banks (then IBERT_SE_NR is the bank). Made up; none is in FIRM."),
         ("IBERT_SE_NR", "Indberetningspligtiges CVR-/SE-nummer", "Who had to report, only when somebody else sent the data: the 15 smallest banks. Which ones is set by hand."),
         ("BANKRGIST_NR", "Banks registreringsnummer", "Branch of the bank, a made-up number of eight digits; blank when the lender is no bank. The form of the real number is not verified; one project has missing as 08386677."),
         ("KTO_NR", "Kontonummer", "Account number, the same every year; both rows of a joint account have it. Made up."),
         ("KTOTYPE_KOD", "Kontotypekode" if loan else "Kontotype", "53 loan with a home as security: the people who own their home, up to the published share of loans for house purchase; 56 other loans. 54, 55, 57, 59 and 64 are documented and do not occur."
          if loan else "13 ordinary deposits; from 2019 also 8, share savings account, with the amount 0. To 2018 the column has one value. The other documented codes do not occur."),
         (amount, "Kontoens saldo pr. 31. december", ("Balance on 31 December, whole kroner, 0 for a closed or unused account. Adds up to BANKGAELD in IND." if loan else "Balance on 31 December, whole kroner, 0 for a closed account. Adds up to BANKAKT in IND.")
          + " An account that is closed has a last row with 0, unless its owner is no longer in IND."
          + " A joint account has half on each row; that is a guess about the real file. Corrections have amounts with minus: add up the rows of an account."),
         ("RNT_BLB", "Samlede rentebeløb", ("Interest of the year, whole kroner. Adds up to RUDGBANK times BANKGAELD over BANKGAELD + PANTGAELD, plus RENTUDIO." if loan else
          "Interest of the year, whole kroner. In 2021 and 2022 more than a third of the accounts with interest have it below 0, the others above. Adds up to QRENTIND times BANKAKT over INDESTPI, or to QRENTIND where INDESTPI is 0.") + " Do not divide it by the balance: IND holds the two drawn apart."),
         (owner, "Ejerstatuskode", "0 one owner, 4 a couple's joint account. The real files also have 1, 2, 5 and U. " + ("The name is EJERSTATU_KOD in RAW_IRTE_PERS." if loan else "The name is EJERSTATUS_KOD in RAW_URTE_PERS.")),
         ("RETTE_KOD", "Rettelseskode", "0 an ordinary entry, 1 a change of an entry sent before: 2 per cent of the accounts have the entry, the same with minus and the right one. 0 is seen in code only. How many is set by hand."),
         ("REGISTMP", "Tidsstempel", "Day and time of the entry: January after the year, corrections from February to November. The form of the real column is not verified.")]
    if loan:
        v += [("REST_MARK_KOD", "Restancemarkering", "2 arrears, unpaid interest of earlier years; 0 none (seen in code only). Only on a loan that had a balance or interest in an earlier year (in the first file: on any). The share of people is Eurostat's of people behind on loans, another concept. Tied to nothing: do not study arrears."),
              ("RNT_FOD_PCT", "Rentefod på lånet", "Rate of the loan: the published mean of the kind of loan and year (before 2013 worked out), spread between the published deciles. Does not agree with interest over balance."),
              ("KURS_VAERDI_BLB", "Restgældens kursværdi", "Equal to the balance. Set by hand."),
              ("REST_LB_AAR_ANT", "Restløbetid", "Years left, one less every year: up to 30 for type 53, up to 10 for type 56, 99 for an overdraft (seen in code only; nine of ten loans of type 56), 0 when closed or repaid. After the last year a new account follows. Set by hand.")]
    return v


SCHEMA = {reg: (title, what + ": one row per person, account and entry, as reported to the tax agency. One file per year, named by its December. The accounts only split IND: do not study interest rates, arrears or changes of bank",
                f"{reg}200812 ... {reg}202512", _columns(loan)) for reg, title, what, loan in
          (("RAW_URTE_PERS", "Udlånsrenter_personer_UFST", "Loans of persons", True), ("RAW_IRTE_PERS", "Indlånsrenter_personer_UFST", "Deposits of persons", False))}
TEXT = {"OP_SE_NR", "IBERT_SE_NR", "BANKRGIST_NR", "KTO_NR", "KTOTYPE_KOD", "EJERSTATUS_KOD", "EJERSTATU_KOD", "REST_MARK_KOD"}
DATES, DATETIMES = set(), {"REGISTMP"}
FILES = [f"{reg}{y}12" for reg in SCHEMA for y in range(FIRST, LAST + 1)]
_UP = list(accumulate(D["banks"]))
_NUMBER = lambda head, k: f"{head}{(k * 387_420_489 + 1_234_567) % 10 ** 6:06d}"      # different k, different number
BANK = [_NUMBER(97, k) for k in range(len(D["banks"]))]
CENTRE, COMPANY = _NUMBER(97, 999), [_NUMBER(98, k) for k in range(COMPANIES)]


class Account:
    """One account. place: the bank it is at (its number in the list), or None for a company that is no bank."""
    __slots__ = ("nr", "op", "ib", "branch", "kind", "code", "since", "left", "z", "weight", "place", "used")
    made = 0

    def __init__(self, r, kind, place, since, code="0", old=False):
        a, b, c = r.random(), r.random(), r.random()
        Account.made += 1
        self.nr = f"99{(Account.made * 387_420_489 + 7_654_321) % 10 ** 8:08d}"
        self.kind, self.code, self.place, self.used = kind, code, place, False    # used: it had a balance or interest in an earlier year
        self.since = since - old                               # the accounts of the first file were there before
        self.z = max(-2.0, min(2.0, r.gauss(0, 1)))
        self.weight = math.exp(r.gauss(0, 1))
        if place is None:
            self.op, self.ib, self.branch, self.left = COMPANY[int(a * COMPANIES)], "", "", 0
        else:
            small = place >= len(BANK) - SENT
            self.op, self.ib = (CENTRE, BANK[place]) if small else (BANK[place], "")
            self.branch = f"99{place + 1:02d}{1 + int(a * max(1, round(300 * D['banks'][place]))):04d}"
            least, most = TERM.get(kind, (1, 1))
            self.left = 99 if kind == "56" and b < OVERDRAFT else 2 + int(c * most) if old else least + int(c * (most - least + 1))       # in the year of since

    def years_left(self, y):
        return self.left if self.left in (0, 99) else max(0, self.left - (y - self.since))

    def over(self, y):
        """The last year of the loan was the one before y."""
        return self.kind != "13" and self.left not in (0, 99) and y - self.since >= self.left

    def rate(self, y):
        lo, hi = D["deciles"][str(y)]
        s = math.log(hi / lo) / 2.5631                         # between the 10th and the 90th hundredth of a normal distribution
        return D["rate"][self.kind][str(y)] * math.exp(s * self.z - s * s / 2)


class Customer:
    """What a person has from year to year."""
    __slots__ = ("main", "second", "save", "extra", "line", "home", "shares", "behind")


def _bank(r, *without):
    while True:
        k = min(bisect(_UP, r.random() * _UP[-1]), len(_UP) - 1)
        if k not in without:
            return k


def _enter(r, y):
    """A person in their first year in IND."""
    p, old = Customer(), y == FIRST
    p.main = _bank(r)
    p.second = _bank(r, p.main) if r.random() < SECOND else None
    p.save = Account(r, "13", p.main, y, old=old)
    p.extra = []
    for _ in range(bisect(list(accumulate(EXTRA)), r.random() * 0.999999)):
        there, on = r.random() < 0.5 and p.second is not None, r.random() < 0.5
        p.extra.append([there, Account(r, "13", p.second if there else p.main, y, old=old) if on else None])
    p.line = p.home = p.shares = p.behind = None
    return p


def _year(p, r, y, adult, own, holder):
    """One year of a person's accounts. Returns the accounts closed in the year: (closed, the one that follows it or None, part of the year before)."""
    closed, old = [], y == FIRST
    moves, to, part = r.random() < CHANGE, _bank(r, p.main, p.second), r.random()
    if p.save.since < y:                                       # nobody changes in their first year
        if moves:
            p.main = to
            new = Account(r, "13", to, y)
            closed.append((p.save, new, part))
            p.save = new
            if p.line and p.line.place != p.second:
                new = Account(r, "56", to, y)
                closed.append((p.line, new, part))
                p.line = new
        for e in p.extra:
            there, a = e
            flips = r.random() < FLIP
            if a and flips:
                closed.append((a, None, 0))
                e[1] = None
            elif a and moves and not there:
                e[1] = Account(r, "13", to, y)
                closed.append((a, e[1], part))
            elif not a and flips:
                e[1] = Account(r, "13", p.second if there else p.main, y)
    if adult and not p.line:
        p.line = Account(r, "56", p.second if p.second is not None and r.random() < 0.5 else p.main, y, old=old)
    if adult and own and not p.home:
        p.home = Account(r, "53", p.main, y, old=old)
    elif p.home and not own:
        closed.append((p.home, None, 0))
        p.home = None
    for what in ("line", "home"):
        a = getattr(p, what)
        if a and a.over(y):
            new = Account(r, a.kind, a.place, y)
            closed.append((a, new, part))
            setattr(p, what, new)
    if y >= SHARES_FROM and r.random() < SHARES and adult and holder and not p.shares:
        p.shares = Account(r, "8", p.main, y)
    return closed


def _split(total, weights):
    """total in whole kroner, in proportion to the weights; what rounding leaves goes to the first."""
    s = sum(weights)
    if not s:
        return [total] + [0] * (len(weights) - 1)
    out = [int(total * w / s) for w in weights]
    out[0] += total - sum(out)
    return out


def _ind(G, files, y):
    """(person, deposits, interest on them, debt to banks, interest on it, interest without a debt, owns the home, has shares) of everybody in IND, in its order."""
    at = {v[0]: k for k, v in enumerate(v for v in G.SCHEMA["IND"][3] if G.in_file(v, y))}
    q, dep, sav, inc, debt, deed, out, other, own, sha = (at[v] for v in ("PNR", "BANKAKT", "INDESTPI", "QRENTIND", "BANKGAELD", "PANTGAELD", "RUDGBANK", "RENTUDIO", "LEJEV_EGEN_BOLIG", "KURSAKT"))
    return [(r[q], r[dep], round(r[inc] * r[dep] / r[sav]) if r[sav] else r[inc], r[debt], round(r[out] * r[debt] / (r[debt] + r[deed])) if r[debt] else 0, r[other], r[own] > 0, r[sha] > 0) for r in files[f"IND{y}12"]]


def _bef(G, files, y):
    """{person: (age, partner in the home or "")} on 31 December."""
    at = {v[0]: k for k, v in enumerate(v for v in G.SCHEMA["BEF"][3] if G.in_file(v, y))}
    q, age, a, b = (at[v] for v in ("PNR", "ALDER", "AEGTE_ID", "E_FAELLE_ID"))
    return {r[q]: (r[age], r[a] or r[b]) for r in files[f"BEF{y}12"]}


def _entries(r, day, amounts):
    """The rows of an account in a year as (amounts, RETTE_KOD, time): one, or an entry, its reversal and the right one."""
    turn, a, b, second, date, gap = (r.random() for _ in range(6))
    stamp = day + datetime.timedelta(seconds=int(86_400 * second))
    if turn >= WRONG or not any(amounts):
        return [(amounts, 0, stamp.isoformat())]
    wrong = tuple(int(v * (0.2 + 1.6 * u)) for v, u in zip(amounts, (a, b)))
    if wrong == amounts:
        wrong = amounts[0] + 100, amounts[1]
    later = datetime.datetime(day.year, 2, 1) + datetime.timedelta(seconds=int(302 * 86_400 * date))
    return [(wrong, 0, stamp.isoformat()), (tuple(-v for v in wrong), 1, later.isoformat()), (amounts, 1, (later + datetime.timedelta(seconds=1 + int(600 * gap))).isoformat())]


def after(G, files, big, rnd):
    """Both registers, made once IND has its last columns, year by year; a file is on disk when its year is over."""
    base = rnd.getrandbits(64)
    Account.made = 0
    people, pairs, last = {}, {}, 0.0
    counts = {reg: 0 for reg in SCHEMA}
    for y in range(FIRST, LAST + 1):
        ind, bef = _ind(G, files, y), _bef(G, files, y)
        inside = {v[0]: v for v in ind}
        r_of, closed = {}, {}
        for v in ind:
            q = v[0]
            r = r_of[q] = random.Random(f"{base}:{q}:{y}")
            if q not in people:
                people[q] = _enter(r, y)
            closed[q] = _year(people[q], r, y, bef[q][0] >= ADULT, v[6], v[7])
        people = {q: people[q] for q in inside}
        # couples who live together and own their home, and what they have together: joint[person][what] = the open account, its amounts; ended = closed ones
        now, joint, ended = {}, {}, {}

        def end(a, couple, what):
            for who in couple:
                if who in inside:
                    ended.setdefault((who, what), []).append([a, (0, 0), True])
        for q, v in inside.items():
            p = bef[q][1]
            if p and q < p and p in inside and (v[6] or inside[p][6]) and min(bef[q][0], bef[p][0]) >= ADULT:
                c = pairs.get((q, p))
                if c is None:
                    r = random.Random(f"{base}:{q}:{p}:{y}")
                    c = {"r": r, "loan": [r.random() < JOINT_LOAN, r.random(), 0.3 + 0.6 * r.random(), None], "save": [r.random() < JOINT_SAVE, r.random(), 0.3 + 0.6 * r.random(), None], "from": y}
                now[q, p] = c
                for what, kind, at in (("loan", "53", 3), ("save", "13", 1)):
                    has, u, share, a = c[what]
                    wait = 0 if c["from"] == FIRST else int(math.log(1 - u) / math.log(1 - WAIT))
                    if has and a is None and y >= c["from"] + wait:
                        a = c[what][3] = Account(c["r"], kind, people[q].main, y, "4", y == FIRST)
                    if a and a.over(y):
                        end(a, (q, p), what)
                        a = c[what][3] = Account(c["r"], kind, a.place, y, "4")
                    if a:
                        kr = int(share * min(v[at], inside[p][at]))
                        i, j = v[at + 1], inside[p][at + 1]
                        rent = int(share * min(i, j, key=abs)) if i * j > 0 else 0
                        for who in (q, p):
                            joint.setdefault(who, {})[what] = a, (kr, rent)
        for couple in sorted(pairs.keys() - now.keys()):
            for what in ("loan", "save"):
                if pairs[couple][what][3]:
                    end(pairs[couple][what][3], couple, what)
        pairs = now
        half = lambda q, what: joint[q][what][1] if q in joint and what in joint[q] else (0, 0)
        # the part of an owner's debt that is not in the loan of type 53, so that these loans have the published share
        own = sum(v[3] - half(v[0], "loan")[0] for v in ind if people[v[0]].home)
        together = sum(half(v[0], "loan")[0] for v in ind)
        aside = min(0.45, max(0.0, (own + together - D["house"][str(y)] * sum(v[3] for v in ind)) / own))
        # balances and interest of the accounts that are one's own
        loans, saves, able = {}, {}, {}
        for q, dep, dep_rent, debt, debt_rent, other, _, _ in ind:
            p = people[q]
            for what, total, rent, mine, out in (("loan", debt, debt_rent, [a for a in (p.home, p.line) if a], loans), ("save", dep, dep_rent, [p.save] + [e[1] for e in p.extra if e[1]], saves)):
                kr, i = half(q, what)
                total, rent = total - kr, rent - i
                if not mine:
                    assert not total and not rent, f"{q} {y}: a loan before the age of {ADULT}"
                    out[q] = []
                    continue
                if what == "loan":
                    aside_here = min(0.95, 2 * aside * math.erf(p.line.weight / 2)) if p.home else 0       # between 0 and twice the mean, one for each account
                    balance = _split(total, [1 - aside_here, aside_here] if p.home else [1])
                    weight = [b * a.rate(y) for a, b in zip(mine, balance)]
                else:
                    balance = _split(total, [1] + [a.weight for a in mine[1:]])
                    weight = balance
                before = {id(new): (a, part) for a, new, part in closed[q] if new and (a.kind == "13") == (what == "save")}
                mine, balance, weight = list(mine), list(balance), list(weight)
                for k in range(len(mine)):                     # an account closed in the year had the interest of its part of the year
                    if id(mine[k]) in before:
                        a, part = before[id(mine[k])]
                        mine.append(a)
                        balance.append(0)
                        weight.append(weight[k] * part)
                        weight[k] *= 1 - part
                for a, new, _ in closed[q]:
                    if not new and (a.kind == "13") == (what == "save"):
                        mine.append(a)
                        balance.append(0)
                        weight.append(0)
                out[q] = [[a, (b, i), id(a) in {id(c[0]) for c in closed[q]}] for a, b, i in zip(mine, balance, _split(rent, weight))]
            if p.shares:
                saves[q].append([p.shares, (0, 0), False])
            old = [(b, a.nr) for a, (b, _), _ in loans[q] if b > 0 and (a.used or y == FIRST)]
            if old:
                able[q] = max(old)[1]
            for a, amounts, _ in loans[q]:
                a.used = a.used or any(amounts)
            if other:
                loans[q].append([Account(r_of[q], "56", None, y), (0, other), False])
        # arrears: a state of the person that lasts three years on average and shows on a loan of theirs
        level = D["arrears"][str(y)] / 100 * len(ind) / len(able)
        start = level if y == FIRST else max(0.0, (level - STAY * last) / (1 - last))
        for q, p in people.items():
            u = r_of[q].random()
            p.behind = u < (level if p.behind is None else STAY if p.behind else start)
        last = level
        days, numbers = {}, {}
        for reg, table, what in (("RAW_URTE_PERS", loans, "loan"), ("RAW_IRTE_PERS", saves, "save")):
            name, n = f"{reg}{y}12", 0
            with open(os.path.join(G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow([v[0] for v in SCHEMA[reg][3] if G.in_file(v, y)])
                for q in inside:
                    mine = table[q] + ended.get((q, what), [])
                    if q in joint and what in joint[q]:
                        mine = mine + [[*joint[q][what], False]]
                    for a, amounts, shut in sorted(mine, key=lambda m: m[0].nr):
                        lender = a.ib or a.op
                        if lender not in days:
                            days[lender] = datetime.datetime(y + 1, 1, 5 + random.Random(f"{base}:{lender}:{y}").randrange(20))
                        if a.code == "4":                      # one entry for both
                            if a.nr not in numbers:
                                numbers[a.nr] = _entries(random.Random(f"{base}:{a.nr}:{y}"), days[lender], amounts)
                            rows = numbers[a.nr]
                        else:
                            rows = _entries(r_of[q], days[lender], amounts)
                        head = [q, y, a.op, a.ib, a.branch, a.nr, a.kind]
                        for (kr, rent), code, stamp in rows:
                            row = head + [kr, rent, a.code, code, stamp]
                            if what == "loan":
                                left = a.years_left(y)
                                row += ["2" if people[q].behind and able.get(q) == a.nr else "0", f"{a.rate(y):.2f}", kr, 0 if shut else left]
                            w.writerow(row)
                        n += len(rows)
            big[name] = n
            counts[reg] += n
    print("   accounts of people: " + ", ".join(f"{reg} {n / (LAST - FIRST + 1):,.0f} rows a year" for reg, n in counts.items()), flush=True)


def checks(G, files, big):
    """What must hold in the files, read back from disk. The run stops if one fails."""
    assert sorted(n for n in big if n.startswith("RAW_")) == sorted(FILES), "accounts of people: files"
    firms = {r[0] for n in files if n.startswith("FIRM") for r in files[n]}
    assert not firms & {CENTRE, *BANK, *COMPANY}, "accounts of people: a bank has the number of a firm"
    for reg in SCHEMA:
        known, over = {}, set()
        for y in range(FIRST, LAST + 1):
            name, ind, here, n = f"{reg}{y}12", _ind(G, files, y), {}, 0
            want = {v[0]: (v[3], v[4] + v[5]) if reg == "RAW_URTE_PERS" else (v[1], v[2]) for v in ind}
            got = dict.fromkeys(want, (0, 0))
            with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
                rd = csv.reader(fh)
                head = next(rd)
                assert head == [v[0] for v in SCHEMA[reg][3] if G.in_file(v, y)], f"{name}: columns"
                for (q, nr), rows in groupby(rd, key=itemgetter(0, 5)):
                    rows = list(rows)
                    n += len(rows)
                    kr, rent = sum(int(r[7]) for r in rows), sum(int(r[8]) for r in rows)
                    got[q] = got[q][0] + kr, got[q][1] + rent                 # a person who is not in IND stops the run here
                    fixed = (*rows[0][2:5], rows[0][6], rows[0][9])
                    assert all((*r[2:5], r[6], r[9]) == fixed for r in rows) and kr >= 0, f"{name} {nr}: more than one lender, type or kind of owner, or a balance below 0"
                    here.setdefault(nr, []).append((q, fixed, [r[1:] for r in rows]))
            assert n == big[name] and got == want, f"{name}: rows, or the sums of IND"
            for nr, v in here.items():
                joint = v[0][1][4] == "4"
                alone = joint and len(v) == 1 and nr in known and all(r[6] == r[7] == "0" for r in v[0][2])            # the last row of an account of two, one of whom is gone
                assert (len(v) == 1 + joint or alone) and all(x[1:] == v[0][1:] for x in v), f"{name} {nr}: the halves of a joint account differ"
                same = [x[0] for x in v], v[0][1]
                old = known.get(nr, same)
                assert (old == same or alone and old[1] == same[1] and same[0][0] in old[0]) and nr not in over, f"{name} {nr}: another owner or lender than before, or an account that comes back"
            over |= known.keys() - here.keys()
            known = {nr: ([x[0] for x in v], v[0][1]) for nr, v in here.items()}
