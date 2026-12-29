"""Download what the firms' trade in goods (UHDI, UH_VARER; trade_register.py) is built on, into trade.json.

Statistics Denmark, StatBank (https://www.statistikbanken.dk/ and the name of the table):
- KN8Y: imports and exports by good (Combined Nomenclature, eight digits), country and year, in kroner, kilograms and the second unit. Of each
  direction and kind of goods the largest goods are kept until they make up KEEP of the value of all years, and of each good the largest countries
  the same way. Goods without an eight-digit code (confidential), chapters 98 and 99 (not goods by kind) and countries that begin with Q (not stated,
  confidential) are left out.
- DKTEC1 (2010 to 2018, legal units) and DKTEC01 (2019 to 2022, enterprises): how many firms trade and for how much, by industry and employees.
- DKTEC4 and DKTEC04: how many firms trade with how many countries, by industry.
- TEC02DK (2023 to 2025): what kinds of goods each industry trades. Its industries are those of DB25. Of 480 pairs of industry and kind a fifth is secret in all years, and of four industries the total too: kinds_of_goods() says what they get.
- FOLK1A: people on 1 January.
Statistics Denmark, other pages:
- the key from goods to chapters of the trade classification SITC, Rev. 4: "Udenrigshandel og betalingsbalance, Kilder og metoder 2018", appendix 6 B
  (KEY, a PDF; it is typed in below as CHAPTERS and compared with the PDF when pdftotext is there);
- the rows of UHDI and UHDM in 2009 (ROWS), typed in below: how many lines a firm has, and how many months a line covers.

Commission Regulation (EU) 2015/1711, the list of industrial products for 2015 (PRODCOM): which industry makes the goods of a heading of the Combined Nomenclature.

A figure that Statistics Denmark keeps secret is not read as 0. A weight or a second unit that is secret beside a published value is worked out from the same good in other countries of the year, else in the nearest year; a good whose value
is secret is not here in that year, nor is a good that hardly ever has a weight (electricity).

What check_trade.py tests with (DKTEC5, and the rows of UHDM from 2010) is not stored and not fetched here.
TERMS, read 27 December 2026: Statistics Denmark allows free reuse with the source named (https://www.dst.dk/en/presse/kildeangivelse). The numbers are
changed here: added up, cut off and turned into shares; Statistics Denmark is not responsible for the result. The regulation, read 28 December 2026 at legislation.gov.uk: reuse with the source named, Commission Decision 2011/833/EU
(https://eur-lex.europa.eu/eli/dec/2011/833/oj; the site names it for its texts from EUR-Lex).

Run: python3 sandbox/fetch_trade.py [<folder>]     (KN8Y is 440 MB: with a folder its answers are kept there and not asked for again)"""
import csv, datetime, html, json, os, re, shutil, subprocess, sys, tempfile, urllib.request
from collections import Counter, defaultdict
from fetch_calibration import API, CTX, data, info

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = range(2008, 2025)
KEEP = 0.9
WEIGHED = 0.01                    # STYLISED: a secret weight is worked out if at least this share of the good's value has a published one
KEY = "https://www.dst.dk/pubfile/28426/metode2018"
PRODCOM = "https://www.legislation.gov.uk/eur/2015/1711/data.xht"
# STYLISED: headings that the regulation leaves out, coal, oil and gas, by the name of the industry
FUELS = {"2701": "0510", "2702": "0520", "2703": "0892", "2704": "1910", "2705": "1910", "2706": "1910", "2709": "0610", "2710": "1920", "2711": "0620 1920", "2712": "1920", "2713": "1920"}
ROWS = "https://www.dst.dk/extranet/ForskningVariabellister/"
ROWS_2009 = {"UHDI2009": 1211134, "UHDM2009": 5016909}          # UHDI: a line per firm, direction, good and country; UHDM: the same by month
# The chapters of SITC in codes of the Combined Nomenclature of 2018, typed from KEY. "Kap." is a whole chapter
CHAPTERS = """00 Kap. 01
01 0201-0208; 0210; 0307 60.00; 1601; 1602 20.10-90.99; 1603
02 0401-0408; 2105; 3502 11.10-19.90
03 0301-0306; 0307 11.10-59.00, 71.00-99.00; 0308; 1604-1605
04 Kap. 10; 1101-1104; 1107; 1901 20.00; 1902 11.00-19.90; 1904-1905
05 Kap. 07; Kap. 08; 1105-1106; 1210; 1212 91.20-99.95; 1903; 2001-2004; 2005 20.10-99.80; 2007 91.10-99.97; 2008-2009
06 0409; Kap. 17; 2006
07 Kap. 09; Kap. 18; 2101
08 1213-1214; Kap. 23
09 0410; 1517; 1602 10.00; 1901 10.00, 90.11-90.99; 1902 20.10-40.90; 2005 10.00; 2007 10.10-10.99; 2102-2104; 2106; 2209
11 2201-2206; 2208
12 Kap. 24
21 4101-4103; 4115 20.00; 4301
22 1201-1208
23 4001-4004
24 4401-4403; 4406-4407; 4409; 4501-4502
25 Kap. 47
26 1404 20.00; 5001-5003; 5101-5105; 5201-5203; 5301-5303; 5305; 5501-5507; 6309-6310
27 2501-2521; 2524-2526; 2528-2530; 2618-2619; 2621; 2714; 3101; 3102 50.00; 7102 21.00, 29.00; 7105
28 2601-2617; 2620; 2818 20.00; 7112 92.00, 99.00; 7204; 7401; 7404; 7501; 7503; 7602; 7802; 7902; 8002
29 Kap. 05; Kap. 06; 1209; 1211; 1212 21.00, 29.00; Kap. 13; 1401; 1404 90.00
32 2701-2704
33 2706-2710; 2712-2713; 2715
34 2705; 2711
35 2716
41 0209; 1501-1506
42 1507-1515
43 1516; 1518; 1521-1522
51 1520; 2207; 2901-2935; 2939 80.00; 2940; 2942; 3507; 3823
52 2801-2817; 2818 10.11-10.99, 30.00; 2819-2837; 2839-2847, 2849-50; 2852-2853
53 3201-3214; 3215 11.00, 19.00; 3814
54 2936-2938; 2939 11.00-79.90; 2941; Kap. 30
55 Kap. 33; 3401-3402; 3405
56 3102 10.10-40.90, 60.00-90.00; 3103-3105
57 3901-3915
58 3916-3917; 3919-3921
59 1108-1109; 3403-3404; 3407; 3501; 3502 20.10-90.90; 3503-3506; 3601-3604; 3801-3813; 3815; 3817-3822; 3824-3826
61 4104-4107; 4112-4114; 4115 10.00; 4201; 4205; 4302
62 4005-4014; 4016-4017
63 4404-4405; 4408; 4410-4421; 4503-4504
64 4801-4814; 4816-4820; 4822-4823; 9619 00.71-00.89
65 5004-5007; 5106-5113; 5204-5212; 5306-5311; Kap. 54; 5508-5516; Kap. 56-60; 6301 20.10-90.90; 6302-6308; 6501-6502; 7019 11.00-19.90, 40.00-59.00; 9619 00.30, 00.40
66 2522-2523; 3816; Kap. 68; 6901-6907; 6909; 6911-6914; 7001-7011; 7013-7018; 7019 31.00-39.00, 90.00; 7020; 7101; 7102 10.00, 31.00, 39.00; 7103-7104
67 7201-7203; 7205-7229; 7301-7307
68 7106-7107; 7110-7111; 7402-7403; 7405-7412; 7502; 7504-7507; 7601; 7603-7609; 7801; 7804; 7901; 7903-7905; 8001; 8003; 8101 10.00, 94.00, 97.00; 8102 10.00, 94.00, 97.00; 8103 20.00, 30.00; 8104 11.00-20.00; 8105 20.00, 30.00; 8106; 8107 20.00, 30.00; 8108 20.00, 30.00; 8109 20.00, 30.00; 8110-8111; 8112 12.00, 13.00, 21.10-52.00, 92.10-92.95; 8113
69 7308-7314; 7315 20.00-90.00; 7316-7321; 7323-7326; 7413; 7415; 7418-7419; 7508; 7610-7616; 7806; 7907; 8007; 8101 96.00, 99.10, 99.90; 8102 95.00, 96.00, 99.00; 8103 90.10, 90.90; 8104 30.00, 90.00; 8105 90.00; 8107 90.00; 8108 90.30-90.90; 8109 90.00; 8112 19.00, 59.00, 99.20-99.70; Kap. 82; 8301-8303; 8306-8311; 9620 00.91, 00.99
71 8401 10.00, 30.00, 40.00; 8402; 8404; 8406-8412; 8501-8503
72 8401 20.00; 8429-8430; 8431 41.00-49.80; 8432-8442; 8443 11.00-19.70, 91.10-91.99; 8444-8449; 8450 20.00, 90.00; 8451 10.00, 29.00-90.00; 8452-8453; 8464-8465; 8466 91.20-92.80, 93.50; 8474-8475; 8477-8479; 8486; 8701 10.00, 30.00-95.90
73 8454-8463; 8466 10.20-30.00, 93.40, 93.60, 94.00; 8468; 8515
74 7315 11.10-19.00; 8405; 8413-8417; 8418 50.11-99.90; 8419-8421; 8422 19.00-90.90; 8423-8428; 8431 10.00-39.00; 8467 11.10-19.00, 81.00-99.00; 8476; 8480-8484; 8487; 8514; 8709
75 8443 31.00-39.00, 99.10, 99.90; 8470-8473
76 8517-8519; 8521-8522; 8525-8529; 9620 00.10
77 6301 10.00; 8418 10.20-40.80; 8422 11.00; 8450 11.11-19.00; 8451 21.00; 8467 21.10-29.85; 8504-8512; 8516; 8530-8548; 9018 11.00-20.00; 9022
78 8609; 8701 20.10, 20.90; 8702-8708; 8711-8714; 8716
79 8601-8608; 8801-8803; 8805; Kap. 89
81 6910; 7322; 8403; 8513; 9405 10.21-20.99, 40.10-99.00; 9406
82 9401; 9403-9404
83 4202; 9605
84 3926 20.00; 4015; 4203 10.00, 29.10-40.00; 4303-4304; Kap. 61-62; 6504-6507; 9619 00.50
85 Kap. 64
87 9005; 9011-9017; 9018 31.10-90.84; 9019-9020; 9023-9033; 9402
88 Kap. 37; 9001-9004; 9006-9008; 9010; Kap. 91
89 3215 90.20, 90.70; 3406; 3605-3606; 3918; 3922-3925; 3926 10.00, 30.00-90.97; 4203 21.00; 4206; Kap. 46; 4821; Kap. 49; Kap. 66-67; 7113-7117; 8304-8305; 8523; 8710; 8715; 8804; 9021; Kap. 92-93; 9405 30.00; Kap. 95; 9601-9604; 9606-9618; Kap. 97
93 Kap. 99
95 7118
97 7108-7109; 7112 30.00, 91.00"""
# Statistics Denmark's nine kinds of goods in TEC02DK (their heads there name the sections of SITC) -> which chapters. STYLISED: chapter 79 (trains, ships,
# aircraft) is taken for "Vessels, aircraft etc.", because no page says where the railway's share of it lies
KINDS = {"food": "1.A.A.1.0-4X2-3", "raw": "1.A.A.1.2", "fuel": "1.A.A.1.3", "chemicals": "1.A.A.1.5", "materials": "1.A.A.1.6", "machines": "1.A.A.1.7X78-79",
         "vehicles": "1.A.A.1.78-79", "ships": "1.A.A.1.SOGF", "other": "1.A.A.1.8-9"}
kind_of = lambda chapter: {"78": "vehicles", "79": "ships"}.get(chapter) or {"0": "food", "1": "food", "2": "raw", "3": "fuel", "4": "food", "5": "chemicals", "6": "materials", "7": "machines", "8": "other", "9": "other"}[chapter[0]]
SECTIONS = "A B C D E F 45 46 47 H J K L M N OTH".split()       # the industries of DKTEC1 used here; OTH: other industries
SIZES = ["0-9", "10-49", "50-249", "250OV"]
PARTNERS = ["1", "2", "3-5", "6-9", "10-14", "15-19", "20OV"]


def ranges(text):
    """'0307 60.00; 1601; 1602 20.10-90.99; Kap. 10' -> [(first code, last code)], eight digits each."""
    out, head = [], None
    for part in filter(None, (p.strip() for p in text.split(";"))):
        for bit in (b.strip() for b in part.split(",")):
            if m := re.fullmatch(r"Kap\. (\d\d)(?:-(\d\d))?", bit):
                out.append((m[1] + "000000", (m[2] or m[1]) + "999999"))
            elif m := re.fullmatch(r"(\d{4})(?:-(\d{4}|\d\d))?", bit):
                last = m[2] or m[1]
                out.append((m[1] + "0000", (m[1][:2] + last if len(last) == 2 else last) + "9999"))
                head = m[1]
            else:
                m = re.fullmatch(r"(?:(\d{4}) )?(\d\d\.\d\d)(?:-(\d\d\.\d\d))?", bit)
                assert m and (m[1] or head), f"CHAPTERS: cannot read {bit!r}"
                head = m[1] or head
                out.append((head + m[2].replace(".", ""), head + (m[3] or m[2]).replace(".", "")))
    return out


def same_as_pdf():
    """Every code of CHAPTERS, in its order, against the text of appendix 6 B."""
    if not shutil.which("pdftotext"):
        return "not compared: pdftotext is not there"
    with tempfile.TemporaryDirectory() as t:
        pdf = os.path.join(t, "k.pdf")
        open(pdf, "wb").write(urllib.request.urlopen(urllib.request.Request(KEY, headers={"User-Agent": "Mozilla/5.0"}), timeout=120, context=CTX).read())
        text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    pages = [p for p in text.split("\f") if re.search(r"Bilag 6 B\s+Nøgle mellem SITC, Rev\. 4-kapitler", p) and "SITC-" in p]
    codes = lambda s: Counter(re.findall(r"(?<![\d.])\d{4}(?![\d.])|\d\d\.\d\d", s))
    theirs, mine = codes("\n".join(pages).replace("2018", "")), codes("\n".join(l[3:] for l in CHAPTERS.splitlines()))
    assert theirs == mine, f"CHAPTERS differs from the PDF: {theirs - mine} {mine - theirs}"
    return f"the same {sum(mine.values())} codes as in the PDF"


def beside_a_value(cells):
    """Weights and second units that are secret beside a published value: what the good has per krone in the year in the other countries, else in the nearest year with a number (the earlier of two). Mostly ships, whose weight is
    published for few countries. None, and the good is not here for these cells, if less than WEIGHED of the good's value has a published number (electricity)."""
    some = {(d, g) for (d, g, _), years in cells.items() for v in years.values() if v[0] > 0 and None in v}
    per, value = defaultdict(lambda: [0.0, 0.0]), Counter()
    for (d, g, _), years in cells.items():
        if (d, g) in some:
            for y, v in years.items():
                value[d, g] += v[0]
                for at in (1, 2):
                    if v[0] > 0 and v[at]:
                        value[d, g, at] += v[0]
                        per[d, g, at, y][0] += v[0]
                        per[d, g, at, y][1] += v[at]
    known, done = defaultdict(list), Counter()
    for d, g, at, y in per:
        if value[d, g, at] >= WEIGHED * value[d, g]:
            known[d, g, at].append(y)
    for (d, g, _), years in cells.items():
        for y, v in years.items():
            for at in (1, 2):
                if v[at] is None:
                    near = min(known.get((d, g, at), ()), key=lambda t: (abs(t - y), t), default=None)
                    v[at] = v[0] * per[d, g, at, near][1] / per[d, g, at, near][0] if near and v[0] > 0 else 0.0
                    if v[0] > 0:
                        done[("weights", "second units")[at - 1], "worked out" if v[at] else "left out"] += 1
    print("secret beside a value:", dict(done), flush=True)


def kn8y(folder):
    """(direction, good, country) -> {year: [kroner, kilograms, second unit]}, from KN8Y; a unit is asked for at a time."""
    out = defaultdict(dict)
    total = defaultdict(dict)
    for y in YEARS:
        for at, unit in enumerate(("99", "98", "97")):
            path = os.path.join(folder, f"{y}_{unit}.csv")
            if not os.path.exists(path):
                body = {"table": "KN8Y", "format": "BULK", "lang": "en", "valuePresentation": "Code",
                        "variables": [{"code": "INDUD", "values": ["*"]}, {"code": "VARE", "values": ["*"]}, {"code": "LAND", "values": ["*"]}, {"code": "ENHED", "values": [unit]}, {"code": "Tid", "values": [str(y)]}]}
                req = urllib.request.Request(API + "data", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=900, context=CTX) as r, open(path + ".part", "wb") as fh:
                    shutil.copyfileobj(r, fh)
                os.replace(path + ".part", path)
            with open(path, encoding="utf-8-sig") as fh:
                for r in csv.DictReader(fh, delimiter=";"):
                    d, g, c = r["INDUD"], r["VARE"], r["LAND"]
                    v = r["INDHOLD"]
                    v = float(v) if v not in ("..", "", "-") else None if v == ".." else 0.0          # None: secret
                    if g == "TOT" and c == "TOT" and unit == "99":
                        total[y][d] = v
                    if (v is None and unit != "99" or v) and len(g) == 8 and g.isdigit() and g[:2] not in ("98", "99") and len(c) == 2 and c.isalpha() and c[0] != "Q" and c != "DK":
                        cell = out[d, g, c].setdefault(y, [0.0, 0.0, 0.0])
                        cell[at] = v
        print(y, "read", flush=True)
    beside_a_value(out)
    return {k: {y: v for y, v in d.items() if v[0] > 0 and v[1] > 0} for k, d in out.items()}, total


def most(items, whole):
    """The largest of [(value, key)] until they make up KEEP of the whole."""
    out, s = [], 0.0
    for v, k in sorted(items, key=lambda x: (-x[0], x[1])):
        if s >= KEEP * whole:
            break
        out.append(k)
        s += v
    return out


def goods(cells):
    chapter = [(lo, hi, l[:2]) for l in CHAPTERS.splitlines() for lo, hi in ranges(l[3:])]
    found = lambda g: next((c for lo, hi, c in chapter if lo <= g <= hi), None)
    codes = sorted({g for _, g, _ in cells})
    of = {g: found(g) for g in codes}
    heading = defaultdict(Counter)
    for g, c in of.items():
        if c:
            heading[g[:4]][c] += 1
    # a good of another year than 2018 that the key does not have: the chapter most goods of its heading are in; a heading the key does not have at all is left out
    of = {g: c or (min(heading[g[:4]].items(), key=lambda x: (-x[1], x[0]))[0] if g[:4] in heading else None) for g, c in of.items()}
    value, by = Counter(), defaultdict(lambda: defaultdict(dict))
    for (d, g, c), years in cells.items():
        if of[g] and years:
            value[d, g] += sum(v[0] for v in years.values())
            by[d, g][c] = years
    out, kept = {"1": {}, "2": {}}, Counter()
    mask = lambda ys: sum(1 << (y - YEARS[0]) for y in ys)
    for d in "12":
        for kind in KINDS:
            mine = [(v, g) for (d_, g), v in value.items() if d_ == d and kind_of(of[g]) == kind]
            for g in most(mine, sum(v for v, _ in mine)):
                lands = by[d, g]
                keep = most([(sum(v[0] for v in ys.values()), c) for c, ys in lands.items()], value[d, g])
                # the largest country of every year in which the good was traded, so that no year is left without one
                years = sorted({y for ys in lands.values() for y in ys})
                for y in years:
                    if not any(y in lands[c] for c in keep):
                        keep.append(max((c for c in lands if y in lands[c]), key=lambda c: (lands[c][y][0], c)))
                every = {y: [sum(lands[c][y][i] for c in lands if y in lands[c]) for i in range(3)] for y in years}
                # the second unit: in all years or in none; goods whose unit comes or goes are given it only where it is
                kr, kg = sum(v[0] for v in every.values()), sum(v[1] for v in every.values())
                per = lambda y, i: float(f"{1000 * every[y][i] / every[y][0]:.4g}")
                rows = []
                for c in keep:
                    k, w = sum(v[0] for v in lands[c].values()), sum(v[1] for v in lands[c].values())
                    want = sum(1000 * every[y][1] / every[y][0] * lands[c][y][0] / 1000 for y in lands[c])      # the kilograms if the country paid the good's average price each year
                    rows.append([c, round(1000 * k / value[d, g]) or 1, mask(lands[c]), float(f"{min(20, max(0.05, w / want)):.3g}")])
                    kept[d] += k
                out[d][g] = {"kind": kind, "years": mask(years), "value": [round(every[y][0] / 1e6, 1) if y in every else 0 for y in YEARS],
                             "kg": [per(y, 1) if y in every else 0 for y in YEARS], "unit": [per(y, 2) if y in every else 0 for y in YEARS], "countries": rows}
    share = {d: kept[d] / sum(v for (d_, g), v in value.items() if d_ == d) for d in "12"}
    print("goods", {d: len(v) for d, v in out.items()}, "countries of goods", {d: sum(len(g["countries"]) for g in v.values()) for d, v in out.items()}, "share of the value", share, flush=True)
    return out, share, sorted({g[:4] for g in codes if not of[g]})


def made_by():
    """heading (four digits of the Combined Nomenclature) -> the industries (four digits of DB07) that make it."""
    t = urllib.request.urlopen(urllib.request.Request(PRODCOM, headers={"User-Agent": "Mozilla/5.0"}), timeout=120, context=CTX).read().decode("utf-8", "replace")
    out = defaultdict(set)
    for row in re.findall(r"(?s)<tr.*?</tr>", t):
        c = [x for x in (re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in re.findall(r"(?s)<t[dh].*?</t[dh]>", row)) if x]
        if len(c) > 2 and re.fullmatch(r"\d{2}[. ]?\d{2}[. ]?\d{2}[. ]?\d{2}", c[0]):          # an industrial product: its number, its name, its codes of the Combined Nomenclature
            for heading in re.findall(r"(?<![\d.])(\d{4})(?!\d)", c[2]):
                out[heading].add(re.sub(r"\D", "", c[0])[:4])
    assert not set(FUELS) & set(out), "the regulation has coal, oil or gas now"
    return {h: sorted(v) for h, v in sorted({**out, **{h: set(v.split()) for h, v in FUELS.items()}}.items())}


def kinds_of_goods(goods, made):
    """direction -> industry -> kind -> share. The mean of the published years, after what is secret has been filled in (STYLISED), never as 0:
    - the industry's total is published: the kinds that are secret in every year share what the published ones leave of it, like the kinds of all industries. Where the means leave nothing, because a kind is secret in one year and not in the next,
      the same is done year by year;
    - the total is secret (clothes, leather and shoes, refineries, medicine). Exports: a secret kind gets what Denmark exports (KN8Y, mean of the years) of the goods of that kind that the industry makes. Imports: the secret kinds
      stand to the published ones as in manufacturing together."""
    n = defaultdict(dict)
    for r in data("TEC02DK", INDUD=["IMP", "EXP"], BRANCHEDB25UDVALG=["*"], POST=["*"], Tid=["*"]):
        n[{"IMP": "1", "EXP": "2"}[r["INDUD"]], r["BRANCHEDB25UDVALG"], r["POST"]][r["TID"]] = r["n"]
    def mean(d, b, p):
        v = [x for x in n[d, b, p].values() if x is not None]
        return sum(v) / len(v) if v else None
    out, how = {"1": {}, "2": {}}, defaultdict(list)
    for d in "12":
        every = {k: mean(d, "A-V", p) for k, p in KINDS.items()}
        for b in sorted({k[1] for k in n} - {"A-V", "0000", "G"}, key=lambda b: (b != "C", b)):          # manufacturing together first: the others read it
            w, whole = {k: mean(d, b, p) for k, p in KINDS.items()}, mean(d, b, "1.A.A")
            gone, known = [k for k in w if w[k] is None], sum(v or 0 for v in w.values())
            if gone and whole is not None and whole > known:
                w.update({k: (whole - known) * every[k] / sum(every[g] for g in gone) for k in gone})
            elif gone and whole is not None:
                size = {k: whole * every[k] / sum(every.values()) if w[k] is None else w[k] for k in w}
                add, years = Counter(), [y for y, x in n[d, b, "1.A.A"].items() if x is not None]
                for y in years:
                    now = {k: n[d, b, p][y] for k, p in KINDS.items()}
                    here = [k for k in now if now[k] is None]
                    left = max(0, n[d, b, "1.A.A"][y] - sum(v or 0 for v in now.values()))
                    for k in here:
                        add[k] += left * size[k] / (sum(size[g] for g in here) or 1) / len(years)
                w.update({k: add[k] for k in gone})
                how["year by year"].append(d + " " + b)
            elif gone and d == "2":
                own = Counter()
                for g, x in goods["2"].items():
                    if any(i[:2] == b[1:] for i in made.get(g[:4], ())):
                        own[x["kind"]] += sum(x["value"]) / len(x["value"])
                w.update({k: own[k] for k in gone})
                how["total secret"].append(d + " " + b)
            elif gone:
                like = out["1"]["C"]
                w.update({k: like[k] * known / sum(like[g] for g in w if g not in gone) for k in gone})
                how["total secret"].append(d + " " + b)
            out[d][b] = {k: round(v / sum(w.values()), 4) or (0.0001 if k in gone and v > 0 else 0.0) for k, v in w.items()}
        out[d] = dict(sorted(out[d].items()))
    print("kinds of goods:", dict(how), flush=True)
    return out


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    print("the key from goods to chapters:", same_as_pdf(), flush=True)
    T = {"retrieved": datetime.date.today().isoformat(), "years": [YEARS[0], YEARS[-1]], "terms": "https://www.dst.dk/en/presse/kildeangivelse", "key": KEY, "tables": {}, "rows_2009": {**ROWS_2009, "source": ROWS}}
    for t, use in (("KN8Y", "goods, countries, prices"), ("DKTEC1", "firms that trade and value, 2010 to 2018"), ("DKTEC01", "the same, 2019 to 2022"), ("DKTEC4", "number of countries, 2010 to 2018"),
                   ("DKTEC04", "the same, 2019 to 2022"), ("TEC02DK", "kinds of goods by industry"), ("FOLK1A", "people")):
        i = info(t)
        T["tables"][t] = {"title": i["text"], "updated": i.get("updated", "")[:10], "used_for": use}
    T["people"] = {r["TID"][:4]: int(r["n"]) for r in data("FOLK1A", **{"OMRÅDE": "000", "KØN": "TOT", "ALDER": "IALT", "CIVILSTAND": "TOT", "Tid": [f"{y}K1" for y in range(YEARS[0], YEARS[-1] + 2)]})}
    # firms that trade and what one of them trades for on average, millions of kroner; a value that is not published is the average of what is left of its industry
    T["traders"] = {}
    for table, years in (("DKTEC1", range(2010, 2019)), ("DKTEC01", range(2019, 2023))):
        cell = {(r["TID"], r["INDUD"], r["ENHED"], r["BRANCHE"], r["VIRKSTRRDA"]): r["n"] for r in data(table, INDUD=["1", "2"], ENHED=["ANTVRK", "VRD"], VIRKSTRRDA=["*"], BRANCHE=SECTIONS + ["TOT"], Tid=[str(y) for y in years])}
        if table == "DKTEC1":
            T["traders_2010"] = int(sum(cell["2010", d, "ANTVRK", "TOT", "TOT"] for d in "12"))       # with those of no known size: the lines of 2009 are theirs too
        for y in map(str, years):
            for d in "12":
                table_ = T["traders"].setdefault(y, {}).setdefault(d, {})
                for s in SECTIONS:
                    n, v = ({z: cell.get((y, d, u, s, z)) for z in SIZES + ["EJ_FORDEL", "TOT"]} for u in ("ANTVRK", "VRD"))
                    gone = [z for z in SIZES + ["EJ_FORDEL"] if v[z] is None]
                    left = (v["TOT"] - sum(v[z] or 0 for z in SIZES + ["EJ_FORDEL"])) if v["TOT"] is not None else None
                    many = sum(n[z] or 0 for z in gone)
                    average = {z: cell[y, d, "VRD", "TOT", z] / cell[y, d, "ANTVRK", "TOT", z] for z in SIZES}
                    # shared by the average of the size in all industries, so that the largest firms get the largest part
                    weight = sum((n[z] or 0) * average.get(z, 0) for z in gone)
                    row = []
                    for z in SIZES:
                        k = int(n[z] or 0)
                        mean = 0 if not k else v[z] / k if v[z] is not None else average[z] * (left / weight if left is not None and left > 0 and weight else 1)
                        row.append([k, float(f"{mean:.4g}")])
                    table_[s] = row
    T["partners"] = {}
    many = defaultdict(Counter)
    for table, years in (("DKTEC4", range(2010, 2019)), ("DKTEC04", range(2019, 2023))):
        for r in data(table, INDUD=["1", "2"], ENHED="ANTVRK", PLAND=PARTNERS, HOVBRAN=["B-E", "G", "OTH"], Tid=[str(y) for y in years]):
            many[r["INDUD"], r["HOVBRAN"]][r["PLAND"]] += r["n"] or 0
    for d in "12":
        T["partners"][d] = {h: [round(many[d, h][p] / sum(many[d, h].values()), 4) for p in PARTNERS] for h in ("B-E", "G", "OTH")}
    T["partner_classes"] = PARTNERS
    cells, total = kn8y(folder)
    T["total"] = {str(y): {d: round(v / 1e6) for d, v in total[y].items()} for y in YEARS}        # millions of kroner, all goods and countries
    T["goods"], T["kept"], T["headings_without_kind"] = goods(cells)
    T["made_by"], T["made_by_source"] = made_by(), PRODCOM
    T["kinds"] = kinds_of_goods(T["goods"], T["made_by"])
    path = os.path.join(HERE, "trade.json")
    json.dump(T, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{path}: {os.path.getsize(path):,} bytes")


if __name__ == "__main__":
    main()
