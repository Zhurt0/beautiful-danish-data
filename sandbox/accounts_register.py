"""What a firm earns, buys and sells, for the firms of FIRM: FIRE 2008 to 2021 (accounts), FIKS 2008 to 2022 (sales and purchases in the VAT returns, by
month) and MOMS 2008 and 2009 (the same by year).

FIRM fixes a firm's turnover, pay, full-time employees, assets, fixed assets, equity, result and investment; these files say the same in thousands of kroner and
divide it up. The trade across the border comes from UHDI and UH_VARER (trade_register.py, made first). The random numbers are its own, so the files of
the other registers stay exactly as they were. **No sum here moves anybody's pay.** XPO is the pay in FIRM. In a build without the planted effect
FIRM has other firms, so these files differ too.

FIRE. Published (fetch_accounts.py has the tables, the addresses and the terms; the numbers are in accounts.json): the shares of each item by 127 industries and year (REGN1), or
by 17 industries where a small industry is not published (REGN2). Documented, and kept to the krone: assets are liabilities; XPO, XVA, XAO, XVT, XINT and DLG by Statistics
Denmark's formulas; BESK is AARSV and one owner of a sole proprietorship, two of a partnership; personally owned firms pay no corporation tax. The industries
are those of the real register: no energy, water, railways, radio or television before 2014.
STYLISED, set by hand:
- How far a firm lies from its industry's shares (SPREAD_FIRM, fixed for life, and SPREAD_YEAR).
- Firms for which FIRM has no accounts, those without employees above all: every item is the published share of turnover of firms with fewer than ten employees in
  the industry. The owner's work is not pay, so it is in the result.
- In some firms pay and result together leave too little of the turnover, or are more than all of it (a flaw of FIRM). There depreciation gives way to LEAST_DEPRECIATION of the industry's
  share, and then other income (ADR) is raised until what the firm buys is at least LEAST_BOUGHT of the industry's share, and at least what it imports. Goods bought (KVV, KRHE and KENE) are at least the goods it imports. That happens in about one
  row in eight. The accounts then balance, and the firm looks as odd as it already does in FIRM. So ADR adds up to two to three times the published share.
- What no published number divides: LIBE, FMAA, LGL, UFKV, ELUL (the constants below). HLUL is the part of the stocks that the industry's goods for resale are of its purchases.
- KVV is Eurostat's share of goods for resale in all purchases; KENE and UDHL are the shares of energy and of rented premises in what the industry uses in the input-output table. Oil for heating
  is not in KENE, because that table does not tell it from fuel.
- PUDG holds all social costs, also those the real file has in AUDG, which is not here. XAO has no losses on debtors (OTDE), and XVT no work on own account (AUER): neither is published.
FIKS and MOMS. The industry's months are published (FIKS33, from 2009; 2008 has those of 2009), and so are purchases over sales in a year (FIKS55, FIKS1). A firm's purchases are those of its
accounts, moved by one factor for all firms of the industry so that together they are the published share; others get the share itself times a factor of their own.
As documented, firms with up to 5 million kroner in sales report by half-year, those up to 50 million by quarter (to 2013 up to 1 and 15 million), and Statistics Denmark spreads the amount over
the months like the rest of the industry; larger firms report by month. STYLISED: how far a firm's period lies from the industry's (SPREAD_PERIOD).
Not here: dividends (UDBY) and the source of the accounts (JKOD), of which no share is published; the limit below which Statistics Denmark leaves a firm out of FIRE, so there are too many
small ones; joint VAT returns and trade in services, so EKSPORT_IALT and IMPORT_IALT are goods alone. EXPORTEU, EXPORTMV, IMPORTEU and IMPORT of 2008 and
2009: that EXPORTMV and IMPORT are the trade outside the EU is read from a paper's code (hummels2014 adds the pairs up), not documented.
Not verified: the unit of MOMS (taken to be thousands of kroner, as in FIKS); that OMS in FIRE is GF_OMS in FIRM."""
import csv, json, math, os, random
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, "accounts.json"), encoding="utf-8"))
_LIST = {reg: {v[0]: v for v in d["variables"]} for reg, d in json.load(open(os.path.join(HERE, "dst_variables.json"), encoding="utf-8"))["registers"].items() if reg in ("FIRE", "FIKS", "MOMS")}
FIRST = 2008
LAST = {"FIRE": 2021, "FIKS": 2022, "MOMS": 2009}
KEY_CHANGES = 2009                # FIRE: CVRNR before, HOVED_CVR_NR from this year
WIDER = 2014                      # FIRE covers energy, water, railways and broadcasting from this year
VAT_LEAST = 50_000                # kroner of sales in a year: firms below need not register for VAT
PERIODS = {2008: (1e6, 15e6), 2014: (5e6, 50e6)}      # from this year on, kroner of sales: up to the first, returns by half-year; up to the second, by quarter; above, by month (https://info.skat.dk/data.aspx?oid=2137175)
PORTS = 522210                    # commercial ports are not in the accounts statistics (Statistics Denmark's description of them)

# ---------- what is set by hand (STYLISED) ----------
SPREAD_FIRM, SPREAD_YEAR = 0.35, 0.1      # sd of the logarithm of a firm's weight on each item
SPREAD_LEVEL = 0.6                # the same for the assets of firms without accounts in FIRM
SPREAD_PERIOD, SPREAD_PURCHASES = 0.15, 0.25
LEAST_BOUGHT = 0.5
LEAST_DEPRECIATION = 0.3          # of the industry's share, where pay and result leave little room
CASH = 0.35                       # LIBE in the current assets that are neither stocks nor debts of customers; the rest is in TGT
UNFINISHED_ASSETS = 0.15          # FMAA in the tangible assets that are neither land nor machinery; the rest is AADI
LONG_SUPPLIERS = 0.01             # LGL in the long-term debt; the rest is ALG
PREPAID = 0.02                    # UFKV in the stocks
FINISHED = 0.5                    # ELUL in what is neither prepaid nor for resale, in manufacturing; none elsewhere
MOST_TAX = 0.25                   # the highest rate of corporation tax in these years

lab = lambda reg, v: _LIST[reg][v][1]
_K = " Thousands of kroner."
_shared = "Shared out by the industry's published shares (REGN1)."


def _fire():
    b = lambda v, t, *years: (v, lab("FIRE", v), t, *years)
    return [
        b("CVRNR", "Number of the firm, as in FIRM. In FIRE2008 only.", (None, KEY_CHANGES - 1)), b("HOVED_CVR_NR", "Number of the firm: CVRNR in FIRM. The name of the key from 2009. Papers' code reads cvrnr in all years: rename it.", (KEY_CHANGES, None)),
        b("OMS", "Turnover: GF_OMS in FIRM." + _K), b("AT", "Total assets at the end of the year: GF_AT. For firms without accounts in FIRM the published share of turnover (STYLISED)." + _K), b("AAT", "Fixed assets: GF_AAT." + _K), b("EGUL", "Equity: GF_EGUL." + _K),
        b("RFEP", "Result before financial and extraordinary items: GF_RFEP. XVT - XPO - XAN." + _K), b("AARSV", "Full-time employees: GF_AARSV."), b("PAST", "Total liabilities and equity: equal to AT." + _K),
        b("BESK", "AARSV plus one for the owner of a sole proprietorship and two for a partnership, as documented."), b("XPO", "Staff costs: GF_LGAGMV. LGAG + PUDG here." + _K), b("LGAG", "Wages and salaries: XPO without PUDG." + _K),
        b("PUDG", "Pension costs: the published share of social costs in the industry's staff costs (Eurostat). Holds also what the real file has in AUDG." + _K),
        b("IAAT", "Intangible fixed assets. " + _shared + _K), b("FAAT", "Financial fixed assets. " + _shared + _K), b("GRBY", "Land and buildings. " + _shared + _K), b("ATAM", "Production plant and machinery. " + _shared + _K),
        b("AADI", "Other plant and equipment: the rest of the published other tangible assets." + _K), b("FMAA", "Tangible assets under construction and prepayments. STYLISED: 15% of the published other tangible assets." + _K), b("MAAT", "Tangible fixed assets: GRBY + ATAM + AADI + FMAA." + _K),
        b("UVBT", "Stocks at the end of the year. " + _shared + _K), b("LIBE", "Cash. STYLISED: 35% of the current assets that are neither stocks nor debts of customers." + _K), b("TSVT", "Debts of customers, a part of TGT. " + _shared + _K), b("TGT", "All receivables among the current assets: OMAT - UVBT - LIBE." + _K),
        b("OMAT", "Current assets: AT - AAT." + _K), b("HLUL", "Goods for resale in stock at the end of the year, a part of UVBT. STYLISED: the share that goods for resale have in the firm's purchases of goods." + _K), b("ELUL", "Own finished goods in stock at the end of the year, a part of UVBT. STYLISED: half of the rest in manufacturing, 0 elsewhere." + _K),
        b("HLPR", "Goods for resale in stock at the start of the year: HLUL of the year before. STYLISED: equal to HLUL in a firm's first year." + _K), b("ELPR", "Own finished goods in stock at the start of the year: ELUL of the year before; as HLPR." + _K), b("UFKV", "Prepayments for goods. STYLISED: 2% of UVBT." + _K),
        b("HENS", "Provisions. " + _shared + _K), b("ALG", "Long-term debt but to suppliers: the published long-term debt without LGL." + _K), b("LGL", "Long-term debt to suppliers. STYLISED: 1% of the long-term debt." + _K), b("KGL", "Short-term debt to suppliers. " + _shared + _K), b("AKG", "Other short-term debt. " + _shared + _K),
        b("KRHE", "Purchases of raw materials and packaging: XVA + DLG - KVV - KENE. To 2016, as in the real register." + _K, (None, 2016)), b("KVV", "Purchases of goods for resale: the industry's published share in all purchases (Eurostat). To 2016." + _K, (None, 2016)),
        b("KENE", "Purchases of energy: the share of electricity, gas and heat in what the industry uses (input-output table). To 2016." + _K, (None, 2016)),
        b("KLOE", "Subcontractors and other work by others. " + _shared + _K), b("UDHL", "Rent, a part of XAO: the share of rented premises in what the industry uses (input-output table)." + _K), b("ADR", "Other operating income, by the published share of turnover. STYLISED: raised in about one row in eight, where pay and result in FIRM leave too little of the turnover, so it adds up to too much." + _K),
        b("XVA", "Goods used: KVV + KRHE + KENE - DLG, as documented. " + _shared + _K), b("XAO", "Other ordinary costs. " + _shared + " Without losses on debtors." + _K), b("XAN", "Depreciation, by the published share of fixed assets." + _K), b("XVT", "Value added: OMS + ADR - XVA - KLOE - XAO, the documented sum without work on own account." + _K),
        b("RUDG", "Interest paid and other financial expenses, by the published share of assets." + _K), b("ARFS", "Result before tax: RFEP plus financial income (not in the file), less RUDG and, to 2016, extraordinary items." + _K),
        b("SSAR", "Corporation tax: the industry's published share of the result before tax, at most 25%. 0 for sole proprietorships and partnerships, as documented, and for a loss." + _K), b("AARE", "Result of the year: ARFS - SSAR." + _K),
        b("ATIT", "Investment in the year, additions: XINT + AFAT." + _K), b("TDRT", "Additions of machinery and equipment, a part of ATIT. " + _shared + _K), b("KEB", "Purchases of existing buildings with land, a part of ATIT. " + _shared + _K), b("AFAT", "Disposals of fixed assets, by the published share of fixed assets." + _K), b("XINT", "Net investment: GF_AINV in FIRM." + _K),
        b("NACE_DB07", "Industry, the first four digits of DB07. Text here (GF_NACE_DB07 in FIRM is a number)."), b("VIRKFORM", "Legal form, the codes of JUR_VIRK_FORM in FIRM. Text."), b("KOMKOD2007", "Municipality of the firm. Text. To 2016.", (None, 2016)),
        b("DLG", "Rise in stocks: UVBT less UVBT of the year before. 0 in a firm's first year (STYLISED). To 2016, as in the real register." + _K, (None, 2016))]


_f = lambda reg, v, t, *years: (v, lab(reg, v), t, *years)
_NEW, _OLD = (2009, None), (None, 2008)
_goods = " Goods in UHDI or UH_VARER; services are not in the sandbox." + _K
_eu, _out = "Members of the European Union in the month.", "Read from a paper's code, not documented: the trade with countries outside the European Union, and EXPORTEU or IMPORTEU the rest."
SCHEMA = {
    "FIRE": ("Regnskabsstatistikken", "Accounts of private firms: one row per firm in the industries the statistics cover, with or without employees. One file per year. Amounts are in thousands of kroner, those of FIRM in kroner", "FIRE2008 ... FIRE2021", _fire()),
    "FIKS": ("Firmaernes køb og salg", "Purchases and sales in the VAT returns: one row per firm and month, for firms with more than 50,000 kroner of turnover in the year. One file per year. It ends in 2022 because FIRM does", "FIKS200812 ... FIKS202212", [
        _f("FIKS", "CVRNR", "Number of the firm, as in FIRM."), _f("FIKS", "PERIODE_AAR", "Year."), _f("FIKS", "PERIODE_MD", "Month, 1 to 12."),
        _f("FIKS", "SALG_IALT", "Sales, at home and abroad. A firm's twelve months are GF_OMS in FIRM. The months follow the industry's published ones (FIKS33); firms with less than 50 million kroner report by quarter or half-year and have the industry's months inside it." + _K),
        _f("FIKS", "KOB_IALT", "Purchases, at home and abroad. A year's purchases of all firms of an industry over their sales are the published share (FIKS55); a firm's own come from its accounts in FIRE." + _K),
        _f("FIKS", "EKSPORT_IALT", "Exports." + _goods, _NEW), _f("FIKS", "IMPORT_IALT", "Imports." + _goods, _NEW),
        _f("FIKS", "INDENLANDSK_SALG", "Sales at home: SALG_IALT - EKSPORT_IALT." + _K, _NEW), _f("FIKS", "INDENLANDSK_KOB", "Purchases at home: KOB_IALT - IMPORT_IALT." + _K, _NEW),
        _f("FIKS", "EKSPORT_EU_VARER", "Exports of goods to other countries of the EU. " + _eu + _K, _NEW), _f("FIKS", "EKSPORT_3LANDE", "Box C of the VAT return. Here the exports of goods to countries outside the EU, EKSPORT_IALT - EKSPORT_EU_VARER. The real column is wider: goods and services sold without VAT in Denmark and to other EU countries are in it too, so it is not exports outside the EU, though these are most of it." + _K, _NEW),
        _f("FIKS", "IMPORT_EU_VARER", "Imports of goods from other countries of the EU. " + _eu + _K, _NEW),
        _f("FIKS", "BRANCHE_DB07", "Industry, six-digit DB07 code: GF_BRANCHE in FIRM. Text."), _f("FIKS", "CVR_VIRK_FORM", "Legal form, the codes of JUR_VIRK_FORM in FIRM. Text."),
        _f("FIKS", "JUR_BEL_KOM_KODE", "Municipality of the firm, as in FIRM.", _NEW),
        _f("FIKS", "EXPORTEU", "Exports to other countries of the EU, in FIKS200812 only." + _K, _OLD), _f("FIKS", "EXPORTMV", "Exports outside the EU, in FIKS200812 only. " + _out + _K, _OLD),
        _f("FIKS", "IMPORTEU", "Imports from other countries of the EU, in FIKS200812 only." + _K, _OLD), _f("FIKS", "IMPORT", "Imports from outside the EU, in FIKS200812 only. " + _out + _K, _OLD)]),
    "MOMS": ("Firmaernes køb og salg (moms)", "Purchases and sales in the VAT returns by year: one row per firm, the sum of its months in FIKS. The register ended in 2009; FIKS goes on", "MOMS2008, MOMS2009", [
        _f("MOMS", "CVRNR", "Number of the firm, as in FIRM."), _f("MOMS", "KOBIALT", "Purchases: KOB_IALT of the twelve months in FIKS." + _K), _f("MOMS", "SALGIALT", "Sales: SALG_IALT of the twelve months." + _K),
        _f("MOMS", "EXPORTEU", "Exports to other countries of the EU." + _K), _f("MOMS", "EXPORTMV", "Exports outside the EU. " + _out + _K), _f("MOMS", "IMPORTEU", "Imports from other countries of the EU." + _K), _f("MOMS", "IMPORT", "Imports from outside the EU. " + _out + _K),
        _f("MOMS", "BRANCHE_DB07", "Industry, six-digit DB07 code. Text."), _f("MOMS", "KOMMUNE2007", "Municipality of the firm.")]),
}
TEXT = {"HOVED_CVR_NR", "NACE_DB07", "VIRKFORM", "KOMKOD2007", "BRANCHE_DB07", "CVR_VIRK_FORM"}
FILES = [f"FIRE{y}" for y in range(FIRST, LAST["FIRE"] + 1)] + [f"FIKS{y}12" for y in range(FIRST, LAST["FIKS"] + 1)] + [f"MOMS{y}" for y in range(FIRST, LAST["MOMS"] + 1)]
inside = lambda v, y: len(v) < 4 or ((v[3][0] is None or y >= v[3][0]) and (v[3][1] is None or y <= v[3][1]))
columns = lambda reg, y: [v[0] for v in SCHEMA[reg][3] if inside(v, y)]
ITEMS = A["items"]


def split(total, weights):
    """Whole numbers in proportion to the weights that add up to the total (largest remainders). A total below 0 is split the same way."""
    if total < 0:
        return [-x for x in split(-total, weights)]
    s = sum(weights)
    if s <= 0:
        weights, s = [1] * len(weights), len(weights)
    raw = [total * w / s for w in weights]
    out = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: (out[i] - raw[i], i))[:total - sum(out)]:
        out[i] += 1
    return out


def covered(branche, sec, y):
    """Is an industry in the accounts statistics of the year? (Statistics Denmark's history of FIRE, and the industries of REGN1)"""
    b = f"{branche:06d}"
    if branche == PORTS:
        return False
    if sec in "BCFGILMN" or b[:2] == "95":
        return True
    if y >= WIDER:
        return sec in "DEHJ"
    return b[:3] == "383" or (sec == "H" and b[:3] != "491") or (sec == "J" and b[:2] != "60")


def period(sales, y):
    """Months in a firm's VAT period."""
    half, quarter = PERIODS[max(x for x in PERIODS if x <= y)]
    return 6 if sales <= half else 3 if sales <= quarter else 1


def of_division(table, branche, sec):
    """An entry of accounts.json for the division (28 -> C28) or, failing that, the section, or that of trade."""
    d = f"{branche:06d}"[:2]
    return next((table[k] for k in (f"{'S' if d == '95' else sec}{d}", sec) if k in table), None)


def _inputs():
    out = {}
    for k, v in A["inputs"].items():
        lo, hi = map(int, k.split("-"))
        out.update({d: v for d in range(lo, hi + 1)})
    return out


INPUTS = _inputs()
VAT_GROUP = {"A": "A", "B": "B", "C": "C", "D": "DE", "E": "DE", "F": "F", "H": "H", "I": "I", "J": "J", "K": "K", "L": "L", "M": "MN", "N": "MN", "O": "OPQ", "P": "OPQ", "Q": "OPQ", "R": "RS", "S": "RS", "X": "RS"}


class Accounts:
    def __init__(self, G, files, big, rnd, trade):
        self.G, self.big, self.base, self.trade = G, big, rnd.getrandbits(64), trade
        self.firm = {y: files[f"FIRM{y}"] for y in range(FIRST, LAST["FIKS"] + 1)}
        self.last, self.count, self.shares, self.own = {}, Counter(), {}, {}

    def rng(self, *what):
        return random.Random(":".join(map(str, (self.base, *what))))

    # ---------- published shares ----------
    def share(self, branche, sec, small, y):
        """{item: millions of kroner} of the firm's industry in the year (the last published year after it): one of 127 industries, or one of 17 where that is not published. Small: firms with fewer than ten employees."""
        t = str(min(max(y, A["years"][0]), A["years"][1]))
        g = A["group"][f"{branche:06d}"] if f"{branche:06d}" in A["group"] else ""
        key = (g, sec, small, t)
        if key not in self.shares:
            wide = "383" if g == "383" else g[:2] if g[:2] in ("45", "46", "47", "95") else sec
            options = ([A["regn2"]["0-9"].get(wide, {}).get(t)] if small else [A["regn1"].get(g, {}).get(t)]) + [A["regn2"]["TOT"].get(wide, {}).get(t), A["regn2"]["TOT"]["TOTR"][t]]
            if not small and g in A["regn1"] and wide == "E":            # before 2014 only 383 of E is published
                options.insert(1, A["regn1"].get("383", {}).get(t))
            for v in options:
                d = dict(zip(ITEMS, v)) if v else {}
                # whole: every item there but the tax and the extraordinary items, which are not published in all years, and sums that can carry shares
                if d and all(d[k] is not None for k in ITEMS if k not in ("SSAR", "AARE", "XXP")) and min(d["XOM"], d["AAT"], d["OMAT"], d["PAST"], d["XVA"] + d["KLOE"] + d["XAO"]) > 0:
                    break
            self.shares[key] = d
        return self.shares[key]

    # ---------- one firm's accounts ----------
    def accounts(self, r, y):
        """The row of FIRE of a firm (by name) in whole thousands, and what it bought. r: its row of FIRM."""
        cvr, branche, sec, form = r[0], r[11], r[13], r[14]
        fte, no_accounts = float(r[3]), r[6] == ""
        P = self.share(branche, sec, no_accounts and fte < 10, y)
        if cvr not in self.own:
            q = self.rng(cvr, "accounts")
            self.own[cvr] = [q.gauss(0, 1) for _ in range(30)]
        own, q = self.own[cvr], self.rng(cvr, y, "accounts")
        year = [q.gauss(0, 1) for _ in range(30)]
        w = lambda i, sd=SPREAD_FIRM: math.exp(sd * own[i] + SPREAD_YEAR * year[i])
        pos = lambda k: max(0, P[k])
        k1 = lambda x: round(x / 1000)
        oms, xpo = k1(r[5]), k1(r[4])
        costs = [pos("XVA") * w(0), pos("KLOE") * w(1), pos("XAO") * w(2)]
        bought = P["XVA"] + P["KLOE"] + P["XAO"]
        adr = round(oms * pos("ADR") / P["XOM"] * w(3))
        if no_accounts:
            level = math.exp(SPREAD_LEVEL * own[4] - SPREAD_LEVEL ** 2 / 2 + SPREAD_YEAR * year[4])
            at = round(oms * P["PAST"] / P["XOM"] * level)
            aat = round(at * min(0.98, P["AAT"] / P["PAST"] * w(5)))
            egul = round(at * min(0.98, pos("EGUL") / P["PAST"] * w(6)))
            xint = round(oms * P["XINT"] / P["XOM"] * w(7))
        else:
            at, aat, egul, xint = k1(r[6]), k1(r[7]), k1(r[8]), k1(r[10])
        xan = round(aat * pos("XAN") / P["AAT"] * w(8, 0.2))
        aat = min(aat, at)
        omat = at - aat
        # stocks, before the costs: their rise is part of what is bought
        uvbt, tsvt, xoa = split(omat, [pos("UVBT") * w(9), pos("TSVT") * w(10), pos("XOA") * w(11)])
        before = self.last.get(cvr) if self.last.get(cvr, (0,))[0] == y - 1 else None
        dlg = uvbt - before[1] if before else 0
        imports = math.ceil(sum(sum(v) for (d, _), v in self.trade.monthly[y].get(cvr, {}).items() if d == "1") / 1000)
        least = max(math.ceil(oms * LEAST_BOUGHT * bought / P["XOM"]), imports, 0)
        if no_accounts:
            all_costs = max(least, round(oms * bought / P["XOM"] * w(12, 0.15)))
            most = oms + adr - xpo - xan
            if fte > 0:
                all_costs = min(all_costs, max(least, most))
        else:
            rfep = k1(r[9])
            all_costs = oms + adr - xpo - xan - rfep
        need = max(least, least - dlg) - all_costs           # what is bought is what is used and the rise of the stocks: when they fall, less is bought than used
        if need > 0 and not no_accounts:                     # the depreciation gives way first
            give = min(need, xan - round(LEAST_DEPRECIATION * xan))
            xan, all_costs, need = xan - give, all_costs + give, need - give
        if need > 0:
            adr += need
            all_costs += need
            self.count["accounts with more other income"] += 1
        xva, kloe, xao = split(all_costs, costs)
        if xva + dlg < 0:                                    # more stock sold than goods used: the others give way
            short = -dlg - xva
            xva += short
            take = min(short, xao)
            xao, kloe = xao - take, kloe - (short - take)
        short = imports - (xva + dlg)
        if short > 0:                                        # goods bought cannot be less than goods imported: again the others give way
            take = min(short, xao)
            xva, xao, kloe = xva + short, xao - take, kloe - (short - take)
        xvt = oms + adr - xva - kloe - xao
        rfep = xvt - xpo - xan
        total = xva + dlg + kloe + xao                       # everything bought
        resale, inputs = of_division(A["resale"], branche, sec) or 0, INPUTS.get(branche // 10000, {"energy": 0, "rent": 0})
        goods = xva + dlg
        kvv = min(goods, round(total * min(0.97, resale * w(13, 0.1))))
        kene = min(goods - kvv, round((total - kvv) * inputs["energy"] * w(14)))
        udhl = min(xao, round((total - kvv) * inputs["rent"] * w(15)))
        iaat, faat, grby, atam, rest = split(aat, [pos("IAAT") * w(16), pos("FAAT") * w(17), pos("GRBY") * w(18), pos("ATAM") * w(19), pos("XAF") * w(20)])
        fmaa = round(UNFINISHED_ASSETS * rest)
        libe = round(CASH * xoa)
        ufkv = round(PREPAID * uvbt)
        hlul = min(uvbt - ufkv, round((uvbt - ufkv) * (kvv / goods if goods else 0)))
        if before:
            hlul = min(hlul, before[2] + kvv)                # no more is left than there was and was bought
        elul = round(FINISHED * (uvbt - ufkv - hlul)) if sec == "C" else 0
        hens, xlg, kgl, akg = split(at - egul, [pos("HENS") * w(21), pos("XLG") * w(22), pos("KGL") * w(23), pos("AKG") * w(24)])
        lgl = round(LONG_SUPPLIERS * xlg)
        rudg = round(at * pos("XFU") / P["PAST"] * w(25))
        income = round(at * pos("XFI") / P["PAST"] * w(26))
        extra = round(at * (P["XXP"] or 0) / P["PAST"]) if y <= 2016 else 0
        arfs = rfep + income - rudg - extra
        base = (P["AARE"] or 0) + (P["SSAR"] or 0)
        rate = min(MOST_TAX, max(0.0, (P["SSAR"] or 0) / base)) if base > 0 else 0
        ssar = round(rate * arfs) if form not in (10, 30) and arfs > 0 else 0
        afat = max(round(aat * pos("AFAT") / P["AAT"] * w(27)), -xint, 0)
        atit = xint + afat
        t = max(1, P["ATIT"])
        tdrt = min(atit, round(atit * min(1, pos("TDRT") / t) * w(28, 0.2)))
        keb = min(atit - tdrt, round(atit * min(1, pos("XIKF") / t) * w(29)))
        pudg = round(xpo * (of_division(A["social"], branche, sec) or 0))
        self.last[cvr] = (y, uvbt, hlul, elul)
        return {"CVRNR": cvr, "HOVED_CVR_NR": cvr, "OMS": oms, "AT": at, "AAT": aat, "EGUL": egul, "RFEP": rfep, "AARSV": r[3], "PAST": at, "BESK": f"{fte + {10: 1, 30: 2}.get(form, 0):.2f}", "XPO": xpo, "LGAG": xpo - pudg, "PUDG": pudg,
                "IAAT": iaat, "FAAT": faat, "GRBY": grby, "ATAM": atam, "AADI": rest - fmaa, "FMAA": fmaa, "MAAT": grby + atam + rest, "UVBT": uvbt, "LIBE": libe, "TSVT": tsvt, "TGT": omat - uvbt - libe, "OMAT": omat,
                "HLUL": hlul, "ELUL": elul, "HLPR": before[2] if before else hlul, "ELPR": before[3] if before else elul, "UFKV": ufkv, "HENS": hens, "ALG": xlg - lgl, "LGL": lgl, "KGL": kgl, "AKG": akg,
                "KRHE": goods - kvv - kene, "KVV": kvv, "KENE": kene, "KLOE": kloe, "UDHL": udhl, "ADR": adr, "XVA": xva, "XAO": xao, "XAN": xan, "XVT": xvt, "RUDG": rudg, "ARFS": arfs, "SSAR": ssar, "AARE": arfs - ssar,
                "ATIT": atit, "TDRT": tdrt, "KEB": keb, "AFAT": afat, "XINT": xint, "NACE_DB07": f"{branche:06d}"[:4], "VIRKFORM": str(form), "KOMKOD2007": str(r[15]), "DLG": dlg}, total

    # ---------- the VAT returns ----------
    def months(self, what, branche, y):
        g, t = A["group"].get(f"{branche:06d}", "TOT"), str(max(y, 2009))
        d = A["months"][what]
        return (d.get(g, {}).get(t)) or d["TOT"][t]

    def spread(self, total, what, r, y, q):
        """A year's amount at home over the months: the industry's months, times a factor of the firm for each period it reports."""
        shape = self.months(what, r[11], y)
        long = period(r[5], y)
        own = [math.exp(SPREAD_PERIOD * q.gauss(0, 1)) for _ in range(12)]          # twelve for everybody
        return split(total, [s * own[m // long] for m, s in enumerate(shape)])

    def vat(self, y, bought):
        """The rows of FIKS of a year."""
        trade, firms = self.trade.monthly[y], [r for r in self.firm[y] if r[5] > VAT_LEAST]
        ratio = {}
        group = lambda r: g if (g := f"{r[11]:06d}"[:2]) in ("45", "46", "47") else VAT_GROUP[r[13]]
        guess, sales, sums = {}, Counter(), Counter()
        for r in firms:
            g = group(r)
            ratio[g] = A["purchases"][g][str(y)]
            guess[r[0]] = bought[r[0]] if r[0] in bought else ratio[g] * r[5] / 1000 * math.exp(SPREAD_PURCHASES * self.rng(r[0], "purchases").gauss(0, 1))
            sales[g] += r[5] / 1000
            sums[g] += guess[r[0]]
        move = {g: ratio[g] * sales[g] / sums[g] if sums[g] else 1 for g in ratio}
        rows = []
        for r in firms:
            cvr, q = r[0], self.rng(r[0], y, "months")
            t = trade.get(cvr, {})
            cut = {d: [[round(x / 1000) for x in t.get((d, m), (0, 0))] for m in range(1, 13)] for d in "12"}
            ex, im = sum(map(sum, cut["2"])), sum(map(sum, cut["1"]))
            home = self.spread(max(0, round(r[5] / 1000) - ex), "sales", r, y, q)
            buys = self.spread(max(0, round(guess[cvr] * move[group(r)]) - im), "purchases", r, y, q)
            for m in range(12):
                (e1, e2), (i1, i2) = cut["2"][m], cut["1"][m]
                rows.append({"CVRNR": cvr, "PERIODE_AAR": y, "PERIODE_MD": m + 1, "SALG_IALT": home[m] + e1 + e2, "KOB_IALT": buys[m] + i1 + i2, "EKSPORT_IALT": e1 + e2, "IMPORT_IALT": i1 + i2, "INDENLANDSK_SALG": home[m], "INDENLANDSK_KOB": buys[m],
                             "EKSPORT_EU_VARER": e1, "EKSPORT_3LANDE": e2, "IMPORT_EU_VARER": i1, "BRANCHE_DB07": f"{r[11]:06d}", "CVR_VIRK_FORM": str(r[14]), "JUR_BEL_KOM_KODE": r[15], "EXPORTEU": e1, "EXPORTMV": e2, "IMPORTEU": i1, "IMPORT": i2})
        return rows

    def write(self, name, reg, y, rows):
        head = columns(reg, y)
        with open(os.path.join(self.G.OUT, name + ".csv"), "w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(head)
            w.writerows([r[c] for c in head] for r in rows)
        self.big[name] = len(rows)
        self.count[f"rows of {reg}"] += len(rows)

    def run(self):
        for y in range(FIRST, LAST["FIKS"] + 1):
            fire, bought = [], {}
            for r in self.firm[y]:
                if covered(r[11], r[13], y):
                    row, bought[r[0]] = self.accounts(r, y)
                    fire.append(row)
            if y <= LAST["FIRE"]:                            # FIRE has ended by 2022; the accounts of that year only serve the VAT returns
                self.write(f"FIRE{y}", "FIRE", y, fire)
            rows = self.vat(y, bought)
            self.write(f"FIKS{y}12", "FIKS", y, rows)
            if y <= LAST["MOMS"]:
                out = {}
                for r in rows:
                    m = out.setdefault(r["CVRNR"], {"CVRNR": r["CVRNR"], "BRANCHE_DB07": r["BRANCHE_DB07"], "KOMMUNE2007": r["JUR_BEL_KOM_KODE"], **dict.fromkeys(("KOBIALT", "SALGIALT", "EXPORTEU", "EXPORTMV", "IMPORTEU", "IMPORT"), 0)})
                    m["KOBIALT"] += r["KOB_IALT"]
                    m["SALGIALT"] += r["SALG_IALT"]
                    for k in ("EXPORTEU", "EXPORTMV", "IMPORTEU", "IMPORT"):
                        m[k] += r[k]
                self.write(f"MOMS{y}", "MOMS", y, list(out.values()))


def after(G, files, big, rnd, trade):
    """The three registers, made once the firms and their trade are there."""
    a = Accounts(G, files, big, rnd, trade)
    a.run()
    print("   accounts and VAT returns:", "; ".join(f"{k} {v:,}" for k, v in sorted(a.count.items())), flush=True)


# ---------- what must hold ----------
def checks(G, files, big, trade):
    """trade: that of trade_register.py. What must hold in the files, read back from disk, and between them and FIRM. The run stops if one fails."""
    assert sorted(n for n in big if n.rstrip("0123456789") in SCHEMA) == sorted(FILES), "accounts: a file is missing or too many"
    assert all(v[0] in _LIST[reg] for reg in SCHEMA for v in SCHEMA[reg][3]), "accounts: a name that is not in Statistics Denmark's list"

    def read(name, reg, y):
        with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            assert next(rd) == columns(reg, y), f"{name}: columns"
            n = 0
            for r in rd:
                n += 1
                yield {k: v if k in TEXT or k == "CVRNR" else float(v) if k in ("AARSV", "BESK") else int(v) for k, v in zip(columns(reg, y), r)}
        assert n == big[name] and n > 0, f"{name}: rows"
    near = lambda a, kroner: abs(a - kroner / 1000) <= 0.5
    stock = {}
    for y in range(FIRST, LAST["FIKS"] + 1):
        firm = {r[0]: r for r in files[f"FIRM{y}"]}
        if y <= LAST["FIRE"]:
            now = {}
            for r in read(f"FIRE{y}", "FIRE", y):
                c = r["CVRNR" if y < KEY_CHANGES else "HOVED_CVR_NR"]
                f, what = firm[c], f"FIRE{y}, {c}"
                assert c not in now and covered(f[11], f[13], y), f"{what}: twice, or an industry the register does not cover"
                assert near(r["OMS"], f[5]) and near(r["XPO"], f[4]) and r["AARSV"] == float(f[3]) and (f[6] == "" or near(r["AT"], f[6]) and near(r["AAT"], f[7]) and near(r["EGUL"], f[8]) and near(r["RFEP"], f[9]) and near(r["XINT"], f[10])), f"{what}: not what FIRM says"
                assert r["AT"] == r["PAST"] == r["AAT"] + r["OMAT"] and r["AAT"] == r["IAAT"] + r["MAAT"] + r["FAAT"] and r["MAAT"] == r["GRBY"] + r["ATAM"] + r["AADI"] + r["FMAA"] and r["OMAT"] == r["UVBT"] + r["TGT"] + r["LIBE"], f"{what}: assets"
                assert r["PAST"] == r["EGUL"] + r["HENS"] + r["ALG"] + r["LGL"] + r["KGL"] + r["AKG"], f"{what}: liabilities"
                assert r["XVT"] == r["OMS"] + r["ADR"] - r["XVA"] - r["KLOE"] - r["XAO"] and r["RFEP"] == r["XVT"] - r["XPO"] - r["XAN"] and r["AARE"] == r["ARFS"] - r["SSAR"] and r["XINT"] == r["ATIT"] - r["AFAT"], f"{what}: the result, or investment"
                assert min(v for k, v in r.items() if k not in TEXT and k not in ("CVRNR", "RFEP", "XVT", "ARFS", "AARE", "XINT", "DLG")) >= 0, f"{what}: an amount below 0: {r}"
                bought = sum(sum(v) for (d, _), v in trade.monthly[y].get(c, {}).items() if d == "1") / 1000
                assert y > 2016 or r["KVV"] + r["KRHE"] + r["KENE"] >= bought - 1 and r["HLUL"] <= r["HLPR"] + r["KVV"], f"{what}: less bought than imported, or more goods for resale left than there were"
                assert r["HLUL"] + r["ELUL"] + r["UFKV"] <= r["UVBT"] and r["TSVT"] <= r["TGT"] and r["UDHL"] <= r["XAO"] and r["TDRT"] + r["KEB"] <= r["ATIT"], f"{what}: a part larger than the whole"
                if y <= 2016:
                    assert r["XVA"] == r["KVV"] + r["KRHE"] + r["KENE"] - r["DLG"], f"{what}: goods used"
                if c in stock:
                    assert (r["HLPR"], r["ELPR"]) == stock[c][:2] and (y > 2016 or r["DLG"] == r["UVBT"] - stock[c][2]), f"{what}: opening stock"
                now[c] = (r["HLUL"], r["ELUL"], r["UVBT"])
            assert set(now) == {c for c, f in firm.items() if covered(f[11], f[13], y)}, f"FIRE{y}: firms are missing"
            stock = now
        sums = defaultdict(lambda: [0, 0, 0, 0, 0, 0, 0])
        for r in read(f"FIKS{y}12", "FIKS", y):
            s = sums[r["CVRNR"]]
            assert r["PERIODE_MD"] == s[0] + 1 and r["PERIODE_AAR"] == y, f"FIKS{y}12: months of {r['CVRNR']}"
            if y > 2008:
                assert r["SALG_IALT"] == r["INDENLANDSK_SALG"] + r["EKSPORT_IALT"] and r["KOB_IALT"] == r["INDENLANDSK_KOB"] + r["IMPORT_IALT"] and r["EKSPORT_IALT"] == r["EKSPORT_EU_VARER"] + r["EKSPORT_3LANDE"] and r["IMPORT_EU_VARER"] <= r["IMPORT_IALT"], f"FIKS{y}12: {r}"
                parts = (r["EKSPORT_EU_VARER"], r["EKSPORT_3LANDE"], r["IMPORT_EU_VARER"], r["IMPORT_IALT"] - r["IMPORT_EU_VARER"])
            else:
                parts = (r["EXPORTEU"], r["EXPORTMV"], r["IMPORTEU"], r["IMPORT"])
            assert min(r["SALG_IALT"] - parts[0] - parts[1], r["KOB_IALT"] - parts[2] - parts[3], *parts) >= 0, f"FIKS{y}12: an amount below 0: {r}"
            for k, v in enumerate((1, r["SALG_IALT"], r["KOB_IALT"], *parts)):
                s[k] += v
        assert all(s[0] == 12 and near(s[1], firm[c][5]) for c, s in sums.items()) and set(sums) == {c for c, f in firm.items() if f[5] > VAT_LEAST}, f"FIKS{y}12: a year that is not GF_OMS, or firms missing"
        if y <= LAST["MOMS"]:
            got = {r["CVRNR"]: [12, r["SALGIALT"], r["KOBIALT"], r["EXPORTEU"], r["EXPORTMV"], r["IMPORTEU"], r["IMPORT"]] for r in read(f"MOMS{y}", "MOMS", y)}
            assert got == dict(sums), f"MOMS{y}: not the sum of FIKS{y}12"
