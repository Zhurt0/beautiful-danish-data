"""Checks of people's bank accounts (RAW_URTE_PERS, loans; RAW_IRTE_PERS, deposits): the finished files counted again from the CSV files, and nine tests.

Written and committed before the first line of the code that makes these files (bank_accounts.py) and before any build with them.
1. What must hold in every year, at any size. Exit code 1 if one of these fails:
   - names and order of the columns (INDK_AAR to 2019, _INDK_AAR from 2020), codes only from the lists, everybody in IND of the year and nobody else;
   - the four sums per person, to the krone: balances of loans are BANKGAELD and of deposits BANKAKT; interest on loans is RUDGBANK x BANKGAELD / (BANKGAELD + PANTGAELD) plus RENTUDIO,
     on deposits QRENTIND x BANKAKT / INDESTPI, or all of QRENTIND where INDESTPI is 0;
   - an account keeps its lender, branch, type and kind of owner in all its years, its years follow each other, and it does not come back; no number stands in both registers;
     one with money in a year (every open loan account too) is there the next year, with the balance 0 if it was closed, unless none of its people is in IND any more;
   - a correction is three rows: the entry (RETTE_KOD 0), the same with minus, and the right one (both 1), in this order of time; everything is registered after the end of the year;
   - a joint account (code 4) has two rows of people who are each other's partner in BEF of the year, one of whom owns the home, alike in everything but PNR; every other account has one person.
     In the year in which it ends it has a last row with the balance 0, no interest and, for a loan, 0 years left, for those of the two who are still in IND;
   - KURS_VAERDI_BLB is the balance; a lender without a branch is no bank: it has no deposits, and its accounts have the balance 0, the interest RENTUDIO and one year;
   - arrears (code 2) only on an own account with a balance that had a balance or interest in an earlier year (the first year apart), once per person;
   - no lender's number is a firm's in FIRM; 60 banks; the years left on a loan are 0 to 30, or 99. They fall by one a year, or are 0 in the year in which the account is closed; 99 stays 99.
2. What the draw is told to give, with room for chance: rows per inhabitant (60 per cent of the real files of 2008, to within a tenth), the five largest banks and the Herfindahl index (ECB), the share of loans for
   house purchase in the debt (Danmarks Nationalbank), the share of people in arrears (Eurostat) and how often it goes on (two in three years), and corrections (2 per cent of the accounts with an amount).
3. Nine tests of interest over balance (tests_bank_accounts.csv), fixed in the design of 28 December 2026. **All nine are known to miss**: the interest and the balances of IND were drawn apart.
   They stand here so that nobody forgets it. For another size than 100,000 people the numbers are shown without a verdict.
Changed on 29 December 2026 after a review, before the code that it led to: the four rules on closing rows, arrears and years left above, and the sizes of the banks, which now count every person, at the
bank of the own account with most money (before, people whose first row was a joint account were left out). No band moved.

Run: python3 sandbox/check_bank_accounts.py [<folder of CSVs>]"""
import csv, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE, YEARS, LOAN, SAVE = 100_000, range(2008, 2026), "RAW_URTE_PERS", "RAW_IRTE_PERS"
COLUMNS = {LOAN: "PNR INDK_AAR OP_SE_NR IBERT_SE_NR BANKRGIST_NR KTO_NR KTOTYPE_KOD REST_GAELD_BLB RNT_BLB EJERSTATUS_KOD RETTE_KOD REGISTMP REST_MARK_KOD RNT_FOD_PCT KURS_VAERDI_BLB REST_LB_AAR_ANT".split(),
           SAVE: "PNR INDK_AAR OP_SE_NR IBERT_SE_NR BANKRGIST_NR KTO_NR KTOTYPE_KOD ISTAA_BLB RNT_BLB EJERSTATU_KOD RETTE_KOD REGISTMP".split()}
bad = Counter()


def ok(what, good, more=""):
    if not good:
        bad[what] += 1
        if bad[what] <= 3:
            print(f"  FAILS: {what} {more}")


def near(what, got, want, room):
    ok(what, abs(got - want) <= room, f"({got:.4g}, not {want:.4g} within {room:.2g})")


def main(folder):
    def read(name):
        with open(os.path.join(folder, name + ".csv"), encoding="utf-8", newline="") as fh:
            yield from csv.DictReader(fh)
    D = json.load(open(os.path.join(HERE, "bank_accounts.json"), encoding="utf-8"))
    firms = {r["CVRNR"] for y in YEARS if os.path.exists(os.path.join(folder, f"FIRM{y}.csv")) for r in read(f"FIRM{y}")}
    seen = {}                                      # account of this or the last year -> (register, what never changes, last year, people); the older ones are in gone
    gone, lenders, size, marked, stays, ratio, used, before, main = set(), set(), Counter(), {}, [0, 0], {}, set(), {}, {}
    start = sum(1 for _ in read("BEF200712"))
    print(f"{folder}: {start:,} people\nyear: rows of loans and deposits; accounts of loans and deposits; per cent of the debt in loans of type 53 (published); per cent of the people in arrears (published); interest over loans and deposits, per cent")
    for y in YEARS:
        bef = {r["PNR"]: r["AEGTE_ID"] or r["E_FAELLE_ID"] for r in read(f"BEF{y}12")}
        ind = {r["PNR"]: {k: int(r[k]) for k in ("BANKGAELD", "PANTGAELD", "RUDGBANK", "RENTUDIO", "BANKAKT", "INDESTPI", "QRENTIND", "LEJEV_EGEN_BOLIG")} for r in read(f"IND{y}12")}
        line, rates = [], []
        couple = lambda pair: bef.get(pair[0]) == pair[1] and all(q in ind for q in pair) and max(ind[q]["LEJEV_EGEN_BOLIG"] for q in pair) > 0
        for reg in (LOAN, SAVE):
            name, amount, owner = f"{reg}{y}12", "REST_GAELD_BLB" if reg == LOAN else "ISTAA_BLB", "EJERSTATUS_KOD" if reg == LOAN else "EJERSTATU_KOD"
            with open(os.path.join(folder, name + ".csv"), encoding="utf-8", newline="") as fh:
                rd = csv.reader(fh)
                ok(f"{reg}: the columns", next(rd) == [("_" if y >= 2020 and c == "INDK_AAR" else "") + c for c in COLUMNS[reg]], name)
                accounts, n = defaultdict(lambda: defaultdict(list)), 0
                for r in rd:
                    n += 1
                    r = dict(zip(COLUMNS[reg], r))
                    accounts[r["KTO_NR"]][r["PNR"]].append(r)
            near(f"{reg}: rows per inhabitant", n / len(bef) / (0.6 * D["rows"][reg] / D["people_2008"]), 1, 0.1)
            money, interest, first, corrected, filled = Counter(), Counter(), Counter(), 0, 0
            house = total = 0
            now, left, money_of, rent_of = {}, {}, {}, {}
            before.setdefault(reg, {})
            for nr, (who, _) in before[reg].items():
                ok(f"{reg}: an account with money is gone without a last row", nr in accounts or not any(q in ind for q in who), f"{name} {nr}")
            for nr, who in accounts.items():
                halves = []
                for q, e in who.items():
                    a = e[0]
                    ok(f"{reg}: people of IND", q in ind, f"{name} {q}")
                    ok(f"{reg}: the year", all(r["INDK_AAR"] == str(y) for r in e), name)
                    fixed = tuple(a[c] for c in ("OP_SE_NR", "IBERT_SE_NR", "BANKRGIST_NR", "KTOTYPE_KOD", owner))
                    ok(f"{reg}: one lender, type and kind of owner in the year", all(tuple(r[c] for c in ("OP_SE_NR", "IBERT_SE_NR", "BANKRGIST_NR", "KTOTYPE_KOD", owner)) == fixed for r in e), f"{name} {nr}")
                    ok(f"{reg}: codes", fixed[3] in (("53", "56") if reg == LOAN else ("13", "8")) and fixed[4] in ("0", "4") and (fixed[3] != "8" or y >= 2019), f"{name} {fixed}")
                    ok(f"{reg}: numbers of eight digits", all(len(v) == 8 and v.isdigit() for v in (fixed[0], fixed[1] or fixed[0], fixed[2] or fixed[0])) and nr.isdigit() and len(nr) == 10, f"{name} {fixed} {nr}")
                    amounts = [(int(r[amount]), int(r["RNT_BLB"])) for r in e]
                    stamps = [r["REGISTMP"] for r in e]
                    ok(f"{reg}: registered after the year, in order", all(f"{y + 1}-01-01T" < s < f"{y + 1}-12-31T" and len(s) == 19 for s in stamps) and stamps[0] < f"{y + 1}-02-01T" and stamps == sorted(set(stamps)), f"{name} {stamps}")
                    ok(f"{reg}: an entry, or an entry, its reversal and the right one", [r["RETTE_KOD"] for r in e] in (["0"], ["0", "1", "1"]) and (len(e) == 1 or (amounts[1] == (-amounts[0][0], -amounts[0][1]) and amounts[0] != amounts[2])), f"{name} {nr}")
                    kr, rent = map(sum, zip(*amounts))
                    ok(f"{reg}: a balance below 0", kr >= 0, f"{name} {nr}")
                    money_of[nr, q], rent_of[nr, q] = kr, rent
                    money[q] += kr
                    interest[q] += rent
                    filled += kr != 0 or rent != 0
                    corrected += len(e) == 3
                    halves.append([[r[c] for c in COLUMNS[reg] if c != "PNR"] for r in e])
                    lender = fixed[1] or fixed[0]
                    lenders.add((lender, bool(fixed[2])))
                    lenders.add((fixed[0], bool(fixed[2])))
                    if reg == SAVE:
                        ok(f"{reg}: only banks", fixed[2] != "", name)
                        ok(f"{reg}: a share savings account has the amount 0", fixed[3] != "8" or (kr, rent) == (0, 0), f"{name} {nr}")
                        if fixed[3] == "13" and fixed[4] == "0" and y == YEARS[0]:
                            main[q] = max(main.get(q, (-1, "")), (kr, lender))
                        first[q] += 1
                        continue
                    total += kr
                    house += kr * (fixed[3] == "53")
                    first[q] += 1
                    ok(f"{reg}: KURS_VAERDI_BLB is the balance", all(r["KURS_VAERDI_BLB"] == r[amount] for r in e), f"{name} {nr}")
                    ok(f"{reg}: the rate", all(float(r["RNT_FOD_PCT"]) > 0 for r in e), f"{name} {nr}")
                    ok(f"{reg}: the years left", all(r["REST_LB_AAR_ANT"] == "99" or 0 <= int(r["REST_LB_AAR_ANT"]) <= 30 for r in e), f"{name} {nr}")
                    left[nr] = int(a["REST_LB_AAR_ANT"])
                    if nr in before[reg]:
                        was = before[reg][nr][1]
                        ok(f"{reg}: the years left fall by one a year, or are 0 at the end", left[nr] == (99 if was == 99 else was - 1) and left[nr] > 0 or left[nr] == 0 and kr == 0, f"{name} {nr}: {was}, then {left[nr]}")
                    marks = {r["REST_MARK_KOD"] for r in e}
                    ok(f"{reg}: codes of arrears", marks in ({"0"}, {"2"}), f"{name} {marks}")
                    if marks == {"2"}:
                        ok(f"{reg}: arrears on an own account with a balance and a past, once per person", kr > 0 and fixed[4] == "0" and fixed[2] and (y == YEARS[0] or nr in used) and q not in now, f"{name} {nr}")
                        now[q] = nr
                    if not fixed[2]:
                        ok(f"{reg}: a lender without a branch has RENTUDIO, the balance 0 and one year", kr == 0 and rent == ind[q]["RENTUDIO"] > 0 and nr not in seen, f"{name} {nr}")
                people = tuple(sorted(who))
                old = seen.get(nr)
                shut = a[owner] == "4" and old and all((money_of[nr, q], rent_of[nr, q]) == (0, 0) for q in people) and (reg == SAVE or left[nr] == 0) and not (len(people) == 2 and couple(people))
                if shut:
                    ok(f"{reg}: the last row of a joint account, for those still in IND", people == tuple(q for q in old[3] if q in ind), f"{name} {nr}")
                    people = old[3]
                elif a[owner] == "4":
                    ok(f"{reg}: a joint account is a couple's who own their home, half each", len(people) == 2 and halves[0] == halves[1] and couple(people), f"{name} {nr}")
                else:
                    ok(f"{reg}: one person per account", len(people) == 1, f"{name} {nr}")
                ok(f"{reg}: an account stays what it was, and its years follow each other", (old is None and nr not in gone) or old == (reg, fixed, y - 1, people), f"{name} {nr}")
                seen[nr] = reg, fixed, y, people
            for q, v in ind.items():
                if reg == LOAN:
                    b = v["BANKGAELD"] + v["PANTGAELD"]
                    want = v["BANKGAELD"], v["RUDGBANK"] * v["BANKGAELD"] / (b or 1) + v["RENTUDIO"]
                else:
                    want = v["BANKAKT"], v["QRENTIND"] * v["BANKAKT"] / v["INDESTPI"] if v["INDESTPI"] else v["QRENTIND"]
                    ok(f"{reg}: everybody has an account", first[q] > 0, f"{name} {q}")
                ok(f"{reg}: the balances add up to IND", money[q] == want[0], f"{name} {q} {money[q]} {want[0]}")
                ok(f"{reg}: the interest adds up to IND", abs(interest[q] - want[1]) < 1, f"{name} {q} {interest[q]} {want[1]:.1f}")
            used |= {nr for (nr, q) in money_of if money_of[nr, q] or rent_of[nr, q]}
            before[reg] = {nr: (tuple(who), left.get(nr)) for nr, who in accounts.items() if (reg == LOAN and left[nr]) or (reg == SAVE and any(money_of[nr, q] for q in who))}
            near(f"{reg}: corrections", corrected / filled, 0.02, 0.002 + 5 * (0.02 / filled) ** 0.5)
            line.append((n, len(accounts)))
            rates.append(100 * sum(interest.values()) / sum(money.values()))
            if reg == LOAN:
                near(f"{reg}: loans for house purchase", 100 * house / total, 100 * D["house"][str(y)], 3)
                want = D["arrears"][str(y)] / 100
                near(f"{reg}: people in arrears", len(now) / len(ind), want, 5 * (want / len(ind)) ** 0.5)
                for q, nr in marked.items():       # of those marked the year before whose account is still theirs and has a balance
                    if nr in accounts and q in accounts[nr] and sum(int(r[amount]) for r in accounts[nr][q]) > 0:
                        stays[0] += q in now
                        stays[1] += 1
                marked, share = now, (100 * house / total, 100 * len(now) / len(ind))
        ratio[y] = rates
        gone |= {nr for nr, v in seen.items() if v[2] < y}
        seen = {nr: v for nr, v in seen.items() if v[2] == y}
        print(f"  {y}: {line[0][0]:,} {line[1][0]:,}; {line[0][1]:,} {line[1][1]:,}; {share[0]:.1f} ({100 * D['house'][str(y)]:.1f}); {share[1]:.1f} ({D['arrears'][str(y)]:.1f}); {rates[0]:.2f} {rates[1]:.2f}")
    ok("no lender is a firm in FIRM", not firms & {n for n, _ in lenders})
    banks = {n for n, b in lenders if b}
    ok("a lender is a bank or not", not banks & {n for n, b in lenders if not b})
    size.update(bank for _, bank in main.values())
    top = sorted(size.values(), reverse=True)
    n = sum(top)
    chance = 5 * (0.25 / n) ** 0.5
    print(f"banks: {len(size)} in 2008; the five largest have {sum(top[:5]) / n:.3f} of the people, by the own account with most money ({D['cr5']:.3f}), Herfindahl {sum((v / n) ** 2 for v in top):.3f} ({D['hhi']:.3f})\nstill in arrears the year after: {stays[0]} of {stays[1]}")
    ok("60 banks", len(size) <= 60 and (start < PEOPLE or len(size) == 60), len(size))
    near("the five largest banks", sum(top[:5]) / n, D["cr5"], 0.02 + chance)
    near("the Herfindahl index", sum((v / n) ** 2 for v in top), D["hhi"], 0.005 + chance / 2)
    near("arrears go on", stays[0] / stays[1], 2 / 3, 0.02 + 5 * (0.25 / stays[1]) ** 0.5)
    print("  all hold" if not bad else f"  {len(bad)} kinds of rules fail: " + "; ".join(f"{k} ({v:,})" for k, v in bad.items()))
    print("tests against published numbers" + ("" if start == PEOPLE else f" (the bands are for {PEOPLE:,} people: no verdict)"))
    score = [0, 0]
    for r in csv.DictReader(open(os.path.join(HERE, "tests_bank_accounts.csv"), encoding="utf-8")):
        got = ratio[int(r["year"])][r["register"] == SAVE]
        good = float(r["low"]) <= got <= float(r["high"])
        score = [score[0] + good, score[1] + 1]
        print(f"  {r['id']:8} {r['what']}, {r['year']}: {got:.2f} | {float(r['expected']):.2f} [{float(r['low']):.2f} to {float(r['high']):.2f}]" + (("  pass" if good else "  MISS (known beforehand)") if start == PEOPLE else ""))
    if start == PEOPLE:
        print(f"  {score[0]} of {score[1]} pass")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
