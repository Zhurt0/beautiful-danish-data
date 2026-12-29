"""The parts of income: 25 variables of version 1.1 at the end of IND (22 from 2014).

    pensions and benefits  QPENSNY EFTLOEN QTILPENS QTJPENS QANDPENS QPENSPRI, ARBLHUMV ARBLHU KONTHJ ADAGP BDAGP
    capital and interest   QRENTIND AKTIEINDK RENTEINDK, RENTUPRI RUDGBANK RENTUDIO
    contributions and tax  ATPSAML SLUTBID FRADRAGBES LIGNFRDP KAPINDKP PERINDKP QSPLINDK, and the status BESKST02

They split sums that IND already holds, or are worked out from them, with random draws of their own (streams 25 and 26), so every
older column stays exactly as it was. All amounts are whole kroner, and 0 (not empty) for people without. Names and labels come from Statistics
Denmark's list of variables, meanings from its documentation; the published tables and all addresses are in income_parts.json (fetch_income_parts.py).

FOLLOWS EXACTLY, nothing is drawn:
- QPENSNY (to 2013) = OFFPENS_EFTERLON_13 - QEFTLON; EFTLOEN = QEFTLON; BESKST02 (to 2013) = BESKST13 in AKM.
- ATPSAML = the months behind ATPXX in IDAP at ATP's A rate instead of the B rate, rounded once (not worked out from ATPXX, which is rounded per job); twelve full months of
  2024 give 12 x 297 = 3,564 kroner. For 2025, which has no IDAP, the months are read from BFL by the same rule.
- SLUTBID = 8 per cent of LOENMV_13 and of a positive NETOVSKUD_13. FRADRAGBES = the year's rate x the same earnings, at most the year's maximum.
- KAPINDKP = QRENTIND - RENTUDGPR; PERINDKP = PERSONINDK - SLUTBID - what is left of DAGPENGE_KONTANT_13 after the named benefits;
  QSPLINDK = PERINDKP + KAPINDKP - LIGNFRDP.
- The sums: QRENTIND + AKTIEINDK = FORMUEINDK_BRUTTO; RENTUPRI + RUDGBANK + RENTUDIO = RENTUDGPR; QTILPENS + QTJPENS + QANDPENS = PRIVAT_PENSION_13;
  ARBLHUMV + KONTHJ + ADAGP + BDAGP is never above DAGPENGE_KONTANT_13.

STYLISED, that is, chosen by hand and in no table:
- Interest and share income: a positive FORMUEINDK_BRUTTO of somebody without shares is all interest, whatever the person has in the bank, so for some of them it is more than
  their deposits could give. A shareholder's interest is INDESTPI times one rate a year (the published
  interest received per adult over the average INDESTPI here), never more than FORMUEINDK_BRUTTO; the rest is AKTIEINDK. A loss is a loss on shares, also for people
  who hold none at the end of the year (most of the losses in FORMUEINDK_BRUTTO are small and theirs); in 2021 and 2022 (NEGATIVE), when the published
  lower quartile of interest received was below zero, the losses of people without shares are interest. All other property income counts as share income. RENTEINDK (to 2013) equals QRENTIND.
- Interest paid: shared out by the person's own debts on 31 December times the published average rates of the year for mortgage credit
  (OBLGAELD: RENTUPRI) and for bank loans (BANKGAELD and PANTGAELD: RUDGBANK); all of it is RENTUDIO for people without debt that day.
- QTILPENS: who has a pension from ATP. Only people who have reached their state pension age by the end of the year (65 to 67, by date of birth): Statistics Denmark's page
  says that it is normally paid from that age. A state that lasts: it ends only when no private pension is paid any more. The published number by sex and age is met, as far as
  there are people enough, with those whose private pension is smallest. From 2014 they have an ATP scheme in PENSFORM, and nobody gets it earlier who lives in 2014 without one.
- QTJPENS: who was a civil servant. A state that is never lost: only people who are paid a private pension in every later year they live can
  have it, and the published number by sex and age is met with those whose private pension beside ATP is closest to the published average.
- The amounts of both: the published average by sex and age times a factor (SPREAD), one draw per person, the largest factor to the person whose private pension
  is largest; at most the private pension, or what ATP leaves of it. QANDPENS is the remainder. QPENSPRI equals QANDPENS.
- The benefits, in this order. ARBLHUMV: gross unemployment (ARLEDGR_BRUTTO) times the published amount per insured full-time unemployed. Insured or not follows one
  draw a person keeps for life; insured are those below the published share of the year and of their age group, and nobody who is under 20 at the end of the year: by law one must be
  18 to join and a member for a year before there is a benefit (the few who get it in the year they turn 19 are left out). ARBLHU equals ARBLHUMV.
  KONTHJ: people with status 330 in AKM and the uninsured unemployed. ADAGP: women who gave birth in the year, then people with status 220, then others with earnings, then the rest,
  up to the published number by sex and age (below 65: DAGPENGE_KONTANT_13 is 0 for everybody older, so nobody of 65 or more has any of the four benefits); it is BDAGP instead for people whose NETOVSKUD_13 is above LOENMV_13.
- The amounts of KONTHJ, ADAGP and BDAGP: the published average by sex and age times a draw (gamma, SHAPE), the largest draw to the person who has the most of
  DAGPENGE_KONTANT_13 left; never more than what is left. Without this matching two fifths of the money would be lost.
- LIGNFRDP = FRADRAGBES x (all deductions / employment allowance) in the tax statistics of the year: nobody has a mileage or union deduction of their own.
- What is left of DAGPENGE_KONTANT_13 counts as tax-free in PERINDKP: it is mostly child and housing benefit.
NOT AS PLANNED: two rules look at wages, and so at the planted effect, although who gets what should not.
- QTILPENS needs an ATP scheme in PENSFORM, and whether somebody has one there depends a little on having had wages. So, of 100,000 people, the planted
  effect changes who has this pension for 20 to 47 a year from 2009 on and who has QTJPENS for 6 to 20, nobody in 2008. The amounts follow, because they are dealt out by rank within sex and age: QTILPENS by at most
  106 kroner, QTJPENS by more than 100 kroner for one recipient in nine over all years and by more than 1,000 for one in seventy-four (at most 3,996). For 2008 to 2013 the scheme of 2014 is used.
  The two rules of the plan, "an ATP pensioner has an ATP scheme" and "never on wages", cannot both hold, because PENSFORM itself follows wages.
- ADAGP and BDAGP go to people with earnings before others, because they replace earnings. Whose earnings turn to zero or from zero through the planted effect can change
  place in that order. Far more changes because DAGPENGE_KONTANT_13 itself, which is of version 1.0, differs with the planted effect.

- Not imitated: taxes by kind, pension contributions, deficits carried forward, interest in a business, lower ATP rates, ATP paid on benefits."""
import json, math, os, random
from collections import Counter, defaultdict

import experience as EXP

HERE = os.path.dirname(os.path.abspath(__file__))
K = json.load(open(os.path.join(HERE, "income_parts.json"), encoding="utf-8"))
_LIST = {v[0]: v for v in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"]["IND"]["variables"]}
# the list says "Ingen label" for these three; the words are those of their pages (addresses in income_parts.json)
_PAGE = {"QPENSNY": "Folke- og førtidspension, delpension samt skattefrie tillæg til førtidspensionister.", "BESKST02": "Beskæftigelsesstatus fra 2002 (Indkomst/AKM)",
         "RENTEINDK": "Samlede skattepligtige renteindtægter fra Danmark-fra 2010 ekskl. renteindtægt af pantebreve uden for depot)"}

NEGATIVE = (2021, 2022)     # the years in which interest received can be negative (INDKP201, type 230: lower quartile below zero)
SPREAD = (0.5, 1.5)         # STYLISED: a pension from ATP, or a civil servant's, is the average of the sex and age times a factor between these two
SHAPE = 1.2                 # STYLISED: shape of the gamma draw for the amounts of cash, sickness and parental benefit (average 1)
B_RATE = EXP.K["atp"]["full_rate_a_month"]      # 97.20 kroner
TO_2013 = (None, 2013)

ADDED = [       # (variable, what the sandbox puts there[, years])
    ("QPENSNY", "Old-age and disability pension, up to 2013 only. Here OFFPENS_EFTERLON_13 - QEFTLON; heating support, which the documentation takes out, is not in the sandbox.", TO_2013),
    ("EFTLOEN", "Early retirement pay. Equal to QEFTLON here; in the real files of 2008 the two differ by flexible benefit. The ages are not the real ones: here it is for ages 60 to 64 in every year, although the age of early retirement rises for people born from 1954 on and the real one is also paid at 65 to 69. Do not study retirement ages with it."),
    ("BESKST02", "Main source of income in the year, two characters as text, up to 2013 only. Equal to BESKST13 in AKM, whose thirteen codes and texts are the same; what changed between the two versions is not documented.", TO_2013),
    ("ATPSAML", "ATP contributions of the year at the A rate: 243.90 (2008), 270 (2009 to 2015), 284 (2016 to 2023) or 297 (from 2024) kroner for each full month behind ATPXX in IDAP, a third or two thirds of it for the shorter ones, rounded once a year. A full year is 2,927, 3,240, 3,408 or 3,564. STYLISED: everybody has the A rate, although parts of the public sector have lower ones. Not verified: whether contributions paid on benefits are in the real variable; here they are not."),
    ("SLUTBID", "Labour market contribution: 8 per cent of LOENMV_13 and of a positive NETOVSKUD_13, so SLUTBID / 0.08 is earnings. In a little over 1 per cent of rows it is above SKATMVIALT_13, because the sandbox's total tax is a flat rate above an allowance."),
    ("FRADRAGBES", "Employment allowance, a deduction: the year's rate times the same earnings, at most the year's maximum (4 per cent and 12,300 kroner in 2008, 12.3 per cent and 55,600 in 2025). Without the extra allowance for single parents and before own pension contributions."),
    ("QRENTIND", "Interest received. STYLISED split of FORMUEINDK_BRUTTO: for people without shares all of a positive amount, whatever they have in the bank (a loss of theirs is in AKTIEINDK); for shareholders INDESTPI times one rate a year, never more than FORMUEINDK_BRUTTO. Never negative except in 2021 and 2022, when small losses of people without shares are here. So the ratio to INDESTPI is no interest rate."),
    ("AKTIEINDK", "Share income: FORMUEINDK_BRUTTO - QRENTIND. STYLISED: other property income counts as share income. A positive amount needs shares (KURSAKT); not 0 does not mean that somebody has shares: most negative amounts are small and belong to people without shares on 31 December. Up to 2013 it is part of BRUTTO here and not in the real register: BRUTTO + AKTIEINDK counts it twice."),
    ("RENTEINDK", "Interest received with interest in a business, up to 2013 only. Equal to QRENTIND: the sandbox has no interest in a business.", TO_2013),
    ("RENTUPRI", "Interest paid on mortgages. STYLISED split of RENTUDGPR by the person's own debts on 31 December times the published average rates: the part of OBLGAELD. It does not equal interest worked out from REAL, whose rates are set by hand."),
    ("RUDGBANK", "Interest paid to banks: the part of RENTUDGPR that goes with BANKGAELD and PANTGAELD. STYLISED, see RENTUPRI. Student loans do not exist in the sandbox."),
    ("RENTUDIO", "Other interest paid: all of RENTUDGPR for people without debt on 31 December, 0 for others. A remainder, not a measured kind. The three add up to RENTUDGPR."),
    ("QTILPENS", "Pension paid by ATP, a part of PRIVAT_PENSION_13, for people who have reached their state pension age (65 to 67, by date of birth) by the end of the year. The number of people and the average aim at the published ones by sex and age and miss some of them, because nobody gets more than PRIVAT_PENSION_13. STYLISED: who has it (first those with the smallest private pensions) and the spread of the amounts. Kept from year to year; from 2014 everybody with it has an ATP scheme in PENSFORM."),
    ("QTJPENS", "Civil servants' pension, a part of PRIVAT_PENSION_13. The number of people and the average aim at the published ones by sex and age; the average misses many of them, because nobody gets more than what ATP leaves of PRIVAT_PENSION_13 and nobody loses this pension. STYLISED: who was a civil servant, which is kept for life, and the spread of the amounts. Pensions to widows, widowers and children are not told apart."),
    ("QANDPENS", "Labour-market and private pensions: PRIVAT_PENSION_13 - QTILPENS - QTJPENS. The remainder."),
    ("QPENSPRI", "The same without pensions from abroad and from a former employer. Equal to QANDPENS: pensions from abroad are not simulated (immigrants have none either), and pensions from employers have no table."),
    ("ARBLHUMV", "Unemployment insurance benefit, with training allowance: ARLEDGR_BRUTTO / 1000 times the published amount per insured full-time unemployed (214,000 kroner in 2024), at most DAGPENGE_KONTANT_13. STYLISED: who is insured, one draw a person keeps for life against the published share of the year and age group; nobody under 20, because one must be 18 to join and a member for a year. Nobody of 65 or more has it."),
    ("ARBLHU", "Unemployment insurance benefit without training allowance. Equal to ARBLHUMV: the allowance has no table."),
    ("KONTHJ", "Taxable cash benefit, for people with status 330 in AKM and for the uninsured unemployed: the published average by sex and age times a draw, at most what ARBLHUMV leaves of DAGPENGE_KONTANT_13. Tax-free help and repayments are not separated. Nobody of 65 or more has it."),
    ("ADAGP", "Sickness and parental benefit from the municipality, not to the self-employed. Up to the age of 64 the number of people follows the published one by sex and age and the average aims at it, at most what is left of DAGPENGE_KONTANT_13; nobody of 65 or more has it here, because that sum is 0 for them (published in 2024: 1.5 per cent of those aged 65 to 69). STYLISED: who is ill; women who gave birth in the year and people with status 220 in AKM come first."),
    ("BDAGP", "The same for the self-employed: people whose NETOVSKUD_13 is above LOENMV_13. Nobody has both. Rare: about one adult in a thousand here; in 2025 there were 4 self-employed recipients of sickness benefit per thousand adults."),
    ("LIGNFRDP", "All deductions in taxable income. STYLISED: FRADRAGBES times the ratio of all deductions to the employment allowance in the tax statistics of the year, so the other deductions are laid out like the employment allowance."),
    ("KAPINDKP", "Capital income for tax: QRENTIND - RENTUDGPR. Business and other capital income are missing, so it is more negative than the published total."),
    ("PERINDKP", "Personal income for tax: PERSONINDK - SLUTBID - the rest of DAGPENGE_KONTANT_13, which counts as tax-free because it is mostly child and housing benefit. The formula is ours, from the parts in the tax statistics; pension contributions are not deducted."),
    ("QSPLINDK", "Taxable income: PERINDKP + KAPINDKP - LIGNFRDP, as in the tax statistics. Share income is not in it. Deficits carried forward and the business tax scheme are missing; a few are negative."),
    ("OMFANG", "Tax liability: 1 fully taxable all year, at least 15 years old, and living in Denmark at both ends of the year. There is one value here, so it cannot be analysed: everybody in IND is. The real files also have 2 not here all year or died in it, 3 pay from Denmark but not taxable here (from 2002), 4 children under 15 without income and people who are not taxable, 5 died and not assessed (from 2002). Keep 1 in your code."),
    ("DSPSUM", "Special pension contribution, 1 per cent of earnings from 1998 to 2003: 0, in the file of 2008 only, the last one of the real register. There is one value here, so it cannot be analysed: the scheme had ended.", (None, 2008)),
]
NEW = [a[0] for a in ADDED]
TEXT = {"BESKST02"}


def extend(schema):
    """Put the new variables at the end of IND in SCHEMA."""
    schema["IND"][3].extend((a[0], _PAGE.get(a[0]) or _LIST[a[0]][1], *a[1:]) for a in ADDED)


# ---------- rules that nothing is drawn for ----------
def earnings(x):
    """What the labour market contribution and the employment allowance are worked out from."""
    return x["LOENMV_13"] + max(x["NETOVSKUD_13"], 0)


def contribution(x):
    return (K["law"]["contribution_per_cent"] * earnings(x) + 50) // 100


def allowance(x, y):
    rate, most = K["law"]["employment_allowance"][str(y)]
    return min(round(rate * earnings(x) / 100), most)


def deductions(x, y):
    d = K["deductions_mkr"][str(y)]
    return round(x["FRADRAGBES"] * d["all"] / d["employment_allowance"])


def interest(x, y):
    """RENTUDGPR shared out: mortgage, bank, other."""
    paid, rate = x["RENTUDGPR"], K["lending_rate"][str(y)]
    a, b = x["OBLGAELD"] * rate["mortgage"], (x["BANKGAELD"] + x["PANTGAELD"]) * rate["bank"]
    if a + b <= 0:
        return 0, 0, paid
    mortgage = round(paid * a / (a + b))
    return mortgage, paid - mortgage, 0


def rate_received(rows, y):
    """The one rate a year at which a shareholder's INDESTPI earns interest."""
    held = sum(x["INDESTPI"] for x in rows)
    return max(0, K["total"]["230"][str(y)] / K["adults"][str(y)] * len(rows) / held) if held else 0


def received(x, y, rate):
    """QRENTIND."""
    f = x["FORMUEINDK_BRUTTO"]
    if x["KURSAKT"] > 0:
        return max(0, min(f, round(rate * x["INDESTPI"])))
    return f if f > 0 or y in NEGATIVE else 0


def pension_age(born):
    """State pension age in years, by date of birth."""
    d = born.isoformat()
    return next((a for last, a in K["law"]["state_pension_age"] if d <= last), K["law"]["state_pension_age"][-1][1])


def retired(born, y):
    """Has the person reached the state pension age by the end of the year?"""
    return born.year * 12 + born.month - 1 + 12 * pension_age(born) <= y * 12 + 11


OLD_ENOUGH = K["law"]["insured_from_age"] + K["law"]["insured_after_years"] + 1     # 20: the age at the end of the year from which somebody can be insured with a right to benefit all year


def insured(G, y, age, place):
    """Insured against unemployment: the person's draw for life lies below the published share of the year and the age group."""
    return age >= OLD_ENOUGH and place < K["insured_share"][str(y)][G.UAGE(age)]


def thirds(G, y, born):
    """ATP of the year by person, in thirds of a month's full rate: as experience.py found it, or, for a year without IDAP, from the months in BFL by the same rule."""
    if y in EXP.MADE["thirds"]:
        return EXP.MADE["thirds"][y]
    out = defaultdict(int)
    for (q, _), months in EXP.payroll(G, y, born)[0].items():
        out[q] += sum(m[3] for m in months)
    return out


def contributions(G, y, files, born):
    """ATPXX of the year by person: from IDAP, or, for a year without IDAP, from the months in BFL by the same rule."""
    if f"IDAP{y}" in files:
        k = [v[0] for v in G.SCHEMA["IDAP"][3]].index("ATPXX")
        return {r[0]: r[k] for r in files[f"IDAP{y}"]}
    out = defaultdict(int)
    for (q, _), months in EXP.payroll(G, y, born)[0].items():
        out[q] += round(sum(m[3] for m in months) * B_RATE / 3)
    return out


def unemployed(G, y, files):
    """ARLEDGR_BRUTTO by person: from IDAP, or, for the last year, which has no IDAP, from the simulation."""
    if f"IDAP{y}" in files:
        return {r[0]: r[1] for r in files[f"IDAP{y}"]}
    assert y == G.Y1, f"IND{y}: neither IDAP nor the simulation has the unemployment of the year"
    return {p.pnr: p.led[0] for p in G.ALL}


# ---------- the draws ----------
def own(base, *key):
    """A person's own draws: keyed by the place in G.ALL and not by the person number."""
    return random.Random(":".join(map(str, (base, *key))))


def match(draws, room):
    """Give the largest draw to the person with the most room, and so on. draws, room: by person."""
    return dict(zip(sorted(room, key=lambda i: (room[i], i)), sorted(draws.values())))


def columns(G, y):
    """The variables of IND in the year, and how many of them were there before."""
    names = [v[0] for v in G.SCHEMA["IND"][3] if G.in_file(v, y)]
    return names, sum(n not in NEW for n in names)


def groups(files, y, at, xs):
    """sex, age group -> places in G.ALL of the people in IND, lowest first; and how the published tables name the group."""
    out = defaultdict(list)
    for r in files[f"BEF{y}12"]:
        i = at[r[0]]
        if i in xs:
            out[("M" if r[3] == 1 else "K", "80-00" if r[2] >= 80 else f"{r[2] // 5 * 5}-{r[2] // 5 * 5 + 4}")].append(i)
    return {c: sorted(out[c]) for c in sorted(out)}


def cell(t, y, c):
    """Published share of the sex and age group with the income, and its average in kroner."""
    return K["share_and_mean"][t][str(y)][c[0]].get(c[1], (0, 0))


def with_atp(G, files, at):
    """By year from 2014: who has an ATP scheme in PENSFORM; and who is in BEF aged 18 or more in 2014 without one."""
    cols = [v[0] for v in G.SCHEMA["PENSFORM"][3]]
    q, k = cols.index("PNR"), cols.index("SSKTYPKOD")
    has = {int(n[8:]): {at[r[q]] for r in rows if r[k] == "A"} for n, rows in files.items() if n.startswith("PENSFORM")}
    first = min(has)
    return has, {at[r[0]] for r in files[f"BEF{first}12"]} - has[first]


def dealt(factor, mean, room):
    """The published average times each person's factor, the largest to the person with the most room."""
    return {i: max(1, round(mean * w)) for i, w in match({i: factor[i] for i in room}, room).items()} if mean else dict(room)


def pensions(G, files, X, groups_of, at, factor):
    """QTILPENS and QTJPENS in every year: two states that last."""
    paid = {y: {i: x["PRIVAT_PENSION_13"] for i, x in xs.items()} for y, xs in X.items()}
    has, without = with_atp(G, files, at)
    steady = {}                                     # year -> those who are paid a private pension of at least 2 kroner in this and every later year they live
    ok = None
    for y in sorted(X, reverse=True):
        ok = {i for i, v in paid[y].items() if v >= 2 and (ok is None or i in ok or i not in paid[y + 1])}
        steady[y] = ok
    atp, servant = set(), set()
    for y in sorted(X):
        p = paid[y]
        can = {i for i in p if p[i] > 0 and retired(G.ALL[i].born, y) and (i in has[y] if y in has else i not in without)}
        atp &= can
        servant &= set(p)
        for c, L in groups_of[y].items():
            share, mean = cell("215", y, c)
            n = round(share * len(L)) - sum(i in atp for i in L)
            if n > 0:
                atp.update(sorted((i for i in L if i in can and i not in atp), key=lambda i: (p[i], i))[:n])
            amount = dealt(factor, mean, {i: p[i] for i in L if i in atp})
            for i in L:
                X[y][i]["QTILPENS"] = min(p[i] - (i in servant), amount[i]) if i in atp else 0
            share, mean = cell("210", y, c)
            rest = {i: p[i] - X[y][i]["QTILPENS"] for i in L}
            n = round(share * len(L)) - sum(i in servant for i in L)
            if n > 0:
                servant.update(sorted((i for i in L if i in steady[y] and i not in servant and rest[i] > 0), key=lambda i: (abs(rest[i] - mean), i))[:n])
            amount = dealt(factor, mean, {i: rest[i] for i in L if i in servant})
            for i in L:
                X[y][i]["QTJPENS"] = min(rest[i], amount[i]) if i in servant else 0
                X[y][i]["QANDPENS"] = X[y][i]["QPENSPRI"] = rest[i] - X[y][i]["QTJPENS"]


def benefits(G, y, files, xs, cells, at, place, base):
    """ARBLHUMV, ARBLHU, KONTHJ, ADAGP and BDAGP of a year."""
    rate = K["total"]["140"][str(y)] / K["unemployed"][str(y)][0]        # kroner per insured full-time unemployed
    member = {at[r[0]] for r in files[f"BEF{y}12"] if insured(G, y, r[2], place[at[r[0]]])}
    out = {at[q]: v for q, v in unemployed(G, y, files).items() if v}   # thousandths of the year
    status = {at[r[0]]: r[1] for r in files[f"AKM{y}12"]}
    mothers = {at[r[14]] for r in files[f"BEF{y}12"] if r[14] in at and r[1][:4] == str(y)}
    for c, L in cells.items():
        left = {}
        for i in L:
            x = xs[i]
            x["ARBLHUMV"] = x["ARBLHU"] = min(x["DAGPENGE_KONTANT_13"], round(out.get(i, 0) / 1000 * rate)) if i in member else 0
            x["KONTHJ"] = x["ADAGP"] = x["BDAGP"] = 0
            if x["DAGPENGE_KONTANT_13"] > x["ARBLHUMV"]:
                left[i] = x["DAGPENGE_KONTANT_13"] - x["ARBLHUMV"]
        draw = {}
        for i in left:
            r = own(base, y, i)
            draw[i] = r.random(), r.gammavariate(SHAPE, 1 / SHAPE), r.gammavariate(SHAPE, 1 / SHAPE)
        mean = K["mean"]["150"][str(y)][c[0]].get(c[1], 0)
        who = [i for i in left if status[i] == 330 or out.get(i) and i not in member] if mean else []
        for i, w in match({i: draw[i][1] for i in who}, {i: left[i] for i in who}).items():
            xs[i]["KONTHJ"] = min(left[i], max(1, round(mean * w)))
            left[i] -= xs[i]["KONTHJ"]
        share, mean = cell("160", y, c)
        first = lambda i: 3 if i in mothers else 2 if status[i] == 220 else 1 if xs[i]["LOENMV_13"] + xs[i]["NETOVSKUD_13"] > 0 else 0
        who = sorted((i for i in left if left[i] > 0), key=lambda i: (-first(i), draw[i][0], i))[:round(share * len(L))] if mean else []
        for i, w in match({i: draw[i][2] for i in who}, {i: left[i] for i in who}).items():
            xs[i]["BDAGP" if xs[i]["NETOVSKUD_13"] > xs[i]["LOENMV_13"] else "ADAGP"] = min(left[i], max(1, round(mean * w)))


def after(G, files, rnd, rnd_amounts):
    """Add the new columns at the end of the rows of IND."""
    at = {p.pnr: i for i, p in enumerate(G.ALL)}
    born = {p.pnr: p.born for p in G.ALL}
    base, base_amounts = rnd.getrandbits(64), rnd_amounts.getrandbits(64)
    place, factor = {}, {}                          # the two draws a person keeps for life: insured or not, and the size of a pension
    for i in range(len(G.ALL)):
        r = own(base, i)
        place[i], factor[i] = r.random(), r.uniform(*SPREAD)
    years = [y for y in range(G.Y0, G.Y1 + 1) if f"IND{y}12" in files]
    need = ("LOENMV_13", "NETOVSKUD_13", "PRIVAT_PENSION_13", "FORMUEINDK_BRUTTO", "RENTUDGPR", "KURSAKT", "INDESTPI", "OBLGAELD", "BANKGAELD", "PANTGAELD",
            "PERSONINDK", "DAGPENGE_KONTANT_13", "OFFPENS_EFTERLON_13", "QEFTLON")
    X, cells = {}, {}
    for y in years:
        names, _ = columns(G, y)
        k = [(n, names.index(n)) for n in need]
        X[y] = {at[r[0]]: {n: r[j] for n, j in k} for r in files[f"IND{y}12"]}
        cells[y] = groups(files, y, at, X[y])
    pensions(G, files, X, cells, at, factor)
    for y in years:
        xs = X.pop(y)
        benefits(G, y, files, xs, cells[y], at, place, base_amounts)
        atp, a_rate = thirds(G, y, born), K["law"]["atp_a_rate_a_month"][str(y)]
        status, rate = {r[0]: r[4] for r in files[f"AKM{y}12"]}, rate_received(xs.values(), y)
        names, old = columns(G, y)
        for r in files[f"IND{y}12"]:
            x = xs[at[r[0]]]
            x["QPENSNY"], x["EFTLOEN"], x["BESKST02"] = x["OFFPENS_EFTERLON_13"] - x["QEFTLON"], x["QEFTLON"], status[r[0]]
            x["ATPSAML"] = round(atp.get(r[0], 0) * a_rate / 3)
            x["SLUTBID"], x["FRADRAGBES"] = contribution(x), allowance(x, y)
            x["QRENTIND"] = x["RENTEINDK"] = received(x, y, rate)
            x["AKTIEINDK"] = x["FORMUEINDK_BRUTTO"] - x["QRENTIND"]
            x["RENTUPRI"], x["RUDGBANK"], x["RENTUDIO"] = interest(x, y)
            x["LIGNFRDP"] = deductions(x, y)
            x["KAPINDKP"] = x["QRENTIND"] - x["RENTUDGPR"]
            x["PERINDKP"] = x["PERSONINDK"] - x["SLUTBID"] - (x["DAGPENGE_KONTANT_13"] - x["ARBLHUMV"] - x["KONTHJ"] - x["ADAGP"] - x["BDAGP"])
            x["QSPLINDK"] = x["PERINDKP"] + x["KAPINDKP"] - x["LIGNFRDP"]
            x["OMFANG"], x["DSPSUM"] = 1, 0                # one value for everybody here
            r += [x[n] for n in names[old:]]


# ---------- what must hold ----------
def checks(G, files):
    """What must hold in the files; the run stops if one fails."""
    assert [v[0] for v in G.SCHEMA["IND"][3]][-len(NEW):] == NEW, "IND: the new variables are not the last"
    for a in ADDED:     # the years of Statistics Denmark's list (it gives none for ADAGP)
        first, last = _LIST[a[0]][2:4]
        assert a[0] == "ADAGP" or int(first) <= G.Y0 * 100 + 12 and int(last) == (a[2][1] if len(a) > 2 else G.Y1) * 100 + 12, f"IND: {a[0]} has other years in Statistics Denmark's list"
    born = {p.pnr: p.born for p in G.ALL}
    law = lambda b: 65 if b < "1954-01-01" else 65.5 if b < "1954-07-01" else 66 if b < "1955-01-01" else 66.5 if b < "1955-07-01" else 67     # written out again, not read from the table
    old_enough = {q: (b.year * 12 + b.month - 1 + 12 * law(b.isoformat())) // 12 for q, b in born.items()}                                        # the year the state pension age is reached
    servants, atps = set(), set()
    for y in range(G.Y0, G.Y1 + 1):
        name = f"IND{y}12"
        if name not in files:
            continue
        names, old = columns(G, y)
        assert len(names) - old == (27 if y == 2008 else 26 if y <= 2013 else 23) and len({len(r) for r in files[name]} | {len(names)}) == 1, f"{name}: a row with the wrong number of columns"
        rows = [dict(zip(names, r)) for r in files[name]]
        atp, akm, out = contributions(G, y, files, born), {r[0]: r for r in files[f"AKM{y}12"]}, unemployed(G, y, files)
        scheme = {r[0] for r in files[f"PENSFORM{y}"] if r[3] == "A"} if f"PENSFORM{y}" in files else None
        a_rate, d = K["law"]["atp_a_rate_a_month"][str(y)], K["deductions_mkr"][str(y)]
        age, places = {r[0]: r[2] for r in files[f"BEF{y}12"]}, Counter(r[0] for r in files.get(f"IDAN{y}", ()) if r[4] != "S")
        paid, now, mine = set(), set(), set()
        for x in rows:
            q = x["PNR"]
            assert all(isinstance(x[n], int) for n in names[old:] if n != "BESKST02"), f"{name}: an amount that is not in whole kroner, or missing"
            assert all(x[n] >= 0 for n in names[old:] if n not in ("BESKST02", "QRENTIND", "RENTEINDK", "AKTIEINDK", "KAPINDKP", "PERINDKP", "QSPLINDK")), f"{name}: a negative amount"
            # capital income and interest paid
            f = x["FORMUEINDK_BRUTTO"]
            assert x["QRENTIND"] + x["AKTIEINDK"] == f, f"{name}: interest and share income do not add up to FORMUEINDK_BRUTTO"
            assert x["QRENTIND"] >= 0 or y in NEGATIVE and x["KURSAKT"] == 0 and x["QRENTIND"] == f, f"{name}: negative interest outside {NEGATIVE}, or for somebody with shares"
            assert x["AKTIEINDK"] <= 0 or x["KURSAKT"] > 0, f"{name}: share income without shares"
            assert y not in NEGATIVE or x["KURSAKT"] > 0 or x["AKTIEINDK"] == 0, f"{name}: a loss of somebody without shares is not interest"
            assert x["RENTUPRI"] + x["RUDGBANK"] + x["RENTUDIO"] == x["RENTUDGPR"], f"{name}: the kinds of interest do not add up to RENTUDGPR"
            assert (not x["RENTUPRI"] or x["OBLGAELD"] > 0) and (not x["RUDGBANK"] or x["BANKGAELD"] + x["PANTGAELD"] > 0) and (not x["RENTUDIO"] or x["QPASSIVN"] == 0), f"{name}: interest without its debt"
            # pensions
            assert x["QTILPENS"] + x["QTJPENS"] + x["QANDPENS"] == x["PRIVAT_PENSION_13"] and x["QPENSPRI"] == x["QANDPENS"], f"{name}: the pensions do not add up to PRIVAT_PENSION_13"
            assert not x["QTILPENS"] or scheme is None or q in scheme, f"{name}: a pension from ATP without an ATP scheme in PENSFORM"
            assert not x["QTILPENS"] or old_enough[q] <= y, f"{name}: a pension from ATP before the state pension age"
            for n, s in (("QTJPENS", mine), ("QTILPENS", now), ("PRIVAT_PENSION_13", paid)):
                if x[n] > 0:
                    s.add(q)
            # benefits
            four = x["ARBLHUMV"] + x["KONTHJ"] + x["ADAGP"] + x["BDAGP"]
            assert four <= x["DAGPENGE_KONTANT_13"], f"{name}: the benefits are above DAGPENGE_KONTANT_13"
            assert not (x["ADAGP"] and x["BDAGP"]) and (not x["BDAGP"] or x["NETOVSKUD_13"] > x["LOENMV_13"]) and (not x["ADAGP"] or x["NETOVSKUD_13"] <= x["LOENMV_13"]), f"{name}: ADAGP and BDAGP for one person, or for the wrong one"
            assert (not x["ARBLHUMV"] or out.get(q, 0) > 0) and x["ARBLHU"] == x["ARBLHUMV"], f"{name}: unemployment benefit without unemployment"
            assert not x["ARBLHUMV"] or 20 <= age[q] <= 64, f"{name}: unemployment benefit under 20 or from 65 on"
            assert not x["KONTHJ"] or akm[q][1] == 330 or out.get(q, 0) > 0 and not x["ARBLHUMV"], f"{name}: cash benefit for somebody who is neither on status 330 nor unemployed without insurance"
            # contributions and tax
            e = x["LOENMV_13"] + max(0, x["NETOVSKUD_13"])
            assert abs(x["SLUTBID"] - 0.08 * e) <= 0.5 and abs(x["SLUTBID"] / 0.08 - e) < 7, f"{name}: SLUTBID is not 8 per cent of earnings"
            rate, most = K["law"]["employment_allowance"][str(y)]
            assert abs(x["FRADRAGBES"] - min(rate * e / 100, most)) <= 0.51, f"{name}: FRADRAGBES is not the rate times earnings, or above the maximum"
            assert abs(x["LIGNFRDP"] - x["FRADRAGBES"] * d["all"] / d["employment_allowance"]) <= 0.51 and x["LIGNFRDP"] >= x["FRADRAGBES"], f"{name}: LIGNFRDP is not in the published ratio to FRADRAGBES"
            assert x["KAPINDKP"] == x["QRENTIND"] - x["RENTUDGPR"] and x["PERINDKP"] == x["PERSONINDK"] - x["SLUTBID"] - x["DAGPENGE_KONTANT_13"] + four, f"{name}: KAPINDKP or PERINDKP is not its sum"
            assert x["QSPLINDK"] == x["PERINDKP"] + x["KAPINDKP"] - x["LIGNFRDP"], f"{name}: QSPLINDK is not its sum"
            n = round(x["ATPSAML"] * 3 / a_rate)            # the months behind it, in thirds: a whole number of them, and the same as behind ATPXX (rounded per job; 2025 has no IDAN to count the jobs)
            assert x["ATPSAML"] == round(n * a_rate / 3) and abs(atp.get(q, 0) - n * B_RATE / 3) <= 0.5 * (places[q] if places else 5) + 1e-6 and (n == 0) == (atp.get(q, 0) == 0), f"{name}: ATPSAML is not the months behind ATPXX at the A rate"
            # copies, and the names that end in 2013
            assert x["EFTLOEN"] == x["QEFTLON"], f"{name}: EFTLOEN is not QEFTLON"
            if y <= 2013:
                assert x["BESKST02"] == akm[q][4] and len(x["BESKST02"]) == 2, f"{name}: BESKST02 is not BESKST13 in AKM"
                assert x["QPENSNY"] + x["QEFTLON"] == x["OFFPENS_EFTERLON_13"] and x["QPENSNY"] + x["QEFTLON"] + x["PRIVAT_PENSION_13"] == x["QPENSIALT"], f"{name}: the public pensions do not add up"
                assert x["RENTEINDK"] == x["QRENTIND"], f"{name}: RENTEINDK is not QRENTIND"
        here = {x["PNR"] for x in rows}
        assert not (servants & here) - mine, f"{name}: somebody has lost a civil servant's pension"
        assert not (atps & paid) - now or scheme is not None and not ((atps & paid) - now) & scheme, f"{name}: somebody with a private pension has lost the pension from ATP"
        servants, atps = mine, now
