"""Read what the cancer register (t_tumor) in the sandbox is built from, out of three public files of the Danish Health
Data Authority (Sundhedsdatastyrelsen), and write sandbox/cancer.json.

  dokumentation-af-cancerregisteret.xlsx   the authority's documentation of the register: the table t_tumor, its variables,
                                           their code lists and the ICD-10 codes in use
  Kraefttilfaelde_2016.pdf                 "Nye kræfttilfælde i Danmark, Cancerregisteret 2016": new cases by sex, group and year, 2007 to 2016
  Kraefttilfaelde_2024.pdf                 "Nye kræfttilfælde i Danmark 2024": the same for 2015 to 2024, by age for 2024, and the
                                           ICD-10 codes of each group

Only published documentation and published counts; no microdata. The files are downloaded into the folder given, if
they are not there already. Needs openpyxl and the pdftotext program.
Every table read from the reports is checked against its own Total row, and the run stops if one does not add up.
Run: python3 sandbox/fetch_cancer.py <folder for the three files>"""
import datetime, json, os, re, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = {
    "dokumentation-af-cancerregisteret.xlsx": "https://sundhedsdatastyrelsen.dk/Media/639269559521474006/dokumentation-af-cancerregisteret.xlsx",
    "Kraefttilfaelde_2016.pdf": "https://cdn1.gopublic.dk/sundhedsdatastyrelsen/media/16534/Kraefttilfaelde%202016.pdf",
    "Kraefttilfaelde_2024.pdf": "https://sundhedsdatastyrelsen.dk/Media/638863629605245206/Kraefttilf%C3%A6lde_2024.pdf",
}
# The reports' groups of cancers: our key, a pattern that finds the group's label in every table (the wording differs
# between tables), and the ICD-10 codes as transcribed by hand from Bilagstabel 2 of the 2024 report. The codes are also
# read from the report below and must come out the same. "other" (Øvrige, Anden kræft) is every cancer in no group.
GROUPS = [("head_neck", "Hoved", ["C00-C14", "C30-C32", "C73"]), ("colon", "Tyktarm", ["C18-C19"]), ("rectum", "Endetarm", ["C20"]),
          ("lung", "Lunge", ["C33-C34"]), ("melanoma", "Modermærke", ["C43"]), ("other_skin", "Anden hudkræft", ["C44"]),
          ("breast", "Bryst", ["C50"]), ("cervix", "Livmoderhals", ["C53"]), ("uterus", "Livmoder", ["C54-C55"]), ("ovary", "Æggestok", ["C56", "C570-C574"]),
          ("prostate", "Prostata", ["C61"]), ("testis", "Testikel", ["C62"]), ("urinary", "Urinveje", ["C64-C68", "D090-D091", "D095-D096", "D301-D309", "D411-D419"]),
          ("brain", "Hjerne", ["C70-C72", "C751-C753", "D32-D33", "D352-D354", "D42-D43", "D443", "D444", "D445"]), ("other", "Øvrige|Anden kræft", [])]
ONLY = {"M": {"prostate", "testis"}, "K": {"breast", "cervix", "uterus", "ovary"}}   # groups that are in one sex's tables only
BANDS = ["0-14", "15-29", "30-44", "45-59", "60-74", "75+"]
HIDDEN = 2.5        # the reports print "1-4" for a count of 1 to 4
NUMBER = r"(?:1-4|\d{1,3}(?: \d{3})*)"


def within(code, spans):
    """Is the code (C50, C570, D301) inside one of the ranges (C50, C00-C14, C570-C574)?"""
    for s in spans:
        lo, _, hi = s.partition("-")
        if lo <= code[:len(lo)] <= (hi or lo):
            return True
    return False


def group_of(label):
    for key, pat, _ in GROUPS:
        if re.search(pat, label, re.I):
            return key
    return None


def cells(text, n):
    """The n numbers of a table row. Columns are two or more spaces apart and thousands one space; where a row of
    numbers above 999 is printed with single spaces all through (the TOTAL rows of the 2016 report), they pair up."""
    parts = re.split(r"\s{2,}", text.strip())
    if len(parts) != n or not all(re.fullmatch(NUMBER, c) for c in parts):
        tokens = text.split()
        if len(tokens) == 2 * n and all(re.fullmatch(r"\d{1,3} \d{3}", " ".join(tokens[k:k + 2])) for k in range(0, 2 * n, 2)):
            parts = [" ".join(tokens[k:k + 2]) for k in range(0, 2 * n, 2)]
        else:
            raise ValueError(f"cannot read {n} numbers from {text!r}")
    return [HIDDEN if c == "1-4" else int(c.replace(" ", "")) for c in parts]


def table(lines, start, n, sex):
    """The table whose heading matches `start`: (group -> the n numbers of its row, the n numbers of its Total row).
    A label can stand on the line of its numbers, or on the line above them, and can run on to the line below."""
    i = next(k for k, l in enumerate(lines) if re.match(start, l.lstrip("\f")))
    rows, above = {}, []
    for l in lines[i + 1:]:
        l = l.strip("\f ")
        m = re.fullmatch(rf"(.*?)((?:\s+{NUMBER})+)", " " + l)
        if not l or re.match(r"(Mænd|Kvinder)\b", l) or (not m and not rows and not above and group_of(l) is None):
            continue            # blank, the header with the years or age bands, or the rest of a heading
        if not m:
            above.append(l)     # a label without numbers: it belongs to the row below, or ends the label of the row above
            continue
        label, nums = m.group(1).strip().rstrip("*"), cells(m.group(2), n)
        if re.fullmatch("total", label, re.I):
            want = {k for k, _, _ in GROUPS} - ONLY["K" if sex == "M" else "M"]
            assert set(rows) == want, (start, sorted(want - set(rows)), sorted(set(rows) - want))
            return rows, nums
        g = group_of(label) if label else next((group_of(a) for a in reversed(above) if group_of(a)), None)
        assert g is not None and g not in rows, (start, label, above)
        rows[g], above = nums, []
    raise ValueError(f"{start}: no Total row")


def adds_up(name, rows, total):
    """Every column of a table adds up to its Total row. With hidden counts in a column the report may round the total
    to a multiple of 5 (off by less than 5: 1 487 is printed as 1 490), and each hidden count is 1 to 4 (up to 1.5 from
    the 2.5 put in its place)."""
    for k, t in enumerate(total):
        col = [r[k] for r in rows.values()]
        hidden = col.count(HIDDEN)
        assert abs(sum(col) - t) <= (4 + 1.5 * hidden if hidden else 0), (name, k, sum(col), t)


def icd_groups(lines):
    """Bilagstabel 2 of the 2024 report: group -> ICD-10 codes, written out in full ('C00-14' is C00-C14)."""
    i = next(k for k, l in enumerate(lines) if re.match(r"Bilagstabel 2\s", l.lstrip("\f")))
    out, g = {}, None
    for l in lines[i + 1:]:
        if re.search(r"\d+ / \d+\s*$", l):      # the footer of the page
            break
        found = list(re.finditer(r"\b([CD]\d{2,3})(?:-(\d{1,3}))?\b", l))
        if not found:
            continue
        label = l[:found[0].start()].strip()
        if label:
            g = group_of(label)
            assert g is not None and g not in out, l
        for m in found:
            lo, end = m.group(1), m.group(2)
            out.setdefault(g, []).append(lo if end is None else f"{lo}-{lo[:len(lo) - len(end)]}{end}")
    return out


# The primary sites of the reports' table "Incidens fordelt på primær lokalisation" (Bilag 2 of the 2016 report, Bilagstabel
# 19 of the 2024 report): the name as the 2024 report prints it, a pattern that finds the row in both reports, and the
# ICD-10 codes, transcribed by hand from Bilag 9 of the 2016 report ("Detaljeret gruppering anvendt i Cancerregisteret").
# main() checks the transcription twice: every code stands in Bilag 9, and the sites of each group add up to the group.
SITES = [
    ("Læbe", r"Læbe$", ["C00"]), ("Tunge", r"Tunge$", ["C01-C02"]), ("Mundhule", r"Mundhule$", ["C03-C06"]), ("Spytkirtel", r"Spytkirtel$", ["C07-C08"]),
    ("Tonsil og mundsvælg", r"Tonsil", ["C09-C10"]), ("Næsesvælg", r"Næsesvælg$", ["C11"]), ("Andre dele af svælg", r"Andre dele af svælg", ["C12-C13"]),
    ("Anden og dårligt specificeret lokalisation i læbe, mundhule og svælg", r"Anden og dårligt.* læbe", ["C14"]),
    ("Spiserør", r"Spiserør", ["C15"]), ("Mavesæk", r"Mavesæk", ["C16"]), ("Tyndtarm", r"Tyndtarm", ["C17"]), ("Tyktarm (inkl. colon-rectosigmoideum)", r"Tyktarm", ["C18-C19"]),
    ("Endetarm", r"Endetarm$", ["C20"]), ("Endetarmsåbning", r"Endetarmsåbning", ["C21"]), ("Lever", r"Lever$", ["C22"]), ("Galdeblære og galdeveje", r"Galdeblære", ["C23-C24"]),
    ("Bugspytkirtel", r"Bugspytkirtel", ["C25"]), ("Anden og dårligt specificeret lokalisation i fordøjelsesorganer", r"Anden og dårligt.* fordøjelsesorganer", ["C26"]),
    ("Næsehule, mellemøre og bihuler", r"Næsehule", ["C30-C31"]), ("Strubehoved", r"Strubehoved", ["C32"]), ("Lunge, bronkier og luftrør", r"Lunge, bronkier", ["C33-C34"]),
    ("Brissel", r"Brissel", ["C37"]), ("Hjerte og brysthule", r"Hjerte og brysthule", ["C380-C383", "C388"]), ("Lungehinde", r"Lungehinde", ["C384", "C450"]),
    ("Anden og dårligt specificeret lokalisation i luftveje og respirationsorganer", r"Anden og dårligt.* luftveje", ["C39"]),
    ("Knogler og ledbrusk", r"Knogler", ["C40-C41"]), ("Modermærke", r"Modermærke", ["C43"]), ("Anden hud", r"Anden hud", ["C44"]),
    ("Mesoteliom, anden lokalisation", r"Mesoteliom", ["C451-C459"]), ("Kaposis sarkom", r"Kaposi", ["C46", "B210"]), ("Perifere nerver og autonome nervesystem", r"Perifere nerver", ["C47"]),
    ("Bughinde og bindevæv i bughulens bagvæg", r"Bughinde", ["C48"]), ("Andet bindevæv", r"Andet bindevæv", ["C49"]), ("Bryst", r"Bryst$", ["C50"]),
    ("Ydre kvindelige kønsorganer", r"Ydre kvindelige", ["C51"]), ("Skede", r"Skede", ["C52"]), ("Livmoderhals", r"Livmoderhals", ["C53"]), ("Livmoder", r"Livmoder$", ["C54-C55"]),
    ("Æggestok", r"Æggestok", ["C56", "C570-C574"]), ("Moderkage", r"Moderkage", ["C58"]),
    ("Anden og dårligt specificeret lokalisation i kvindelige kønsorganer", r"Anden og dårligt.* kvindelige", ["C577-C579"]),
    ("Penis", r"Penis", ["C60"]), ("Prostata", r"Prostata", ["C61"]), ("Testikel", r"Testikel", ["C62"]),
    ("Anden og dårligt specificeret lokalisation i mandlige kønsorganer", r"Anden og dårligt.* mandlige", ["C63"]),
    ("Nyre", r"Nyre$", ["C64"]), ("Nyrebækken", r"Nyrebækken", ["C65", "D301", "D411"]), ("Urinleder", r"Urinleder", ["C66", "D302", "D412"]),
    ("Urinblære", r"Urinblære", ["C67", "D090", "D095", "D303", "D414"]),
    ("Anden og dårligt specificeret lokalisation i urinveje", r"Anden og dårligt.* urinveje", ["C68", "D091", "D096", "D304-D309", "D413", "D417-D419"]),
    ("Øje", r"Øje", ["C69"]), ("Hjerne- og rygmarvshinder", r"Hjerne-? ?og rygmarvshinder", ["C70", "D32", "D42"]),
    ("Hjerne", r"Hjerne$", ["C71", "C751-C753", "D330-D332", "D352-D354", "D430-D432", "D443-D445"]),
    ("Rygmarv, kranienerver og centralnervesystem", r"Rygmarv", ["C72", "D333-D339", "D433-D439"]),
    ("Skjoldbruskkirtel", r"Skjoldbruskkirtel", ["C73"]), ("Binyre", r"Binyre", ["C74"]), ("Andre endokrine kirtler", r"Andre endokrine", ["C750", "C754-C759"]),
    ("Hodgkin malignt lymfom", r"Hodgkin", ["C81"]), ("Non-Hodgkin malignt lymfom", r"Non-Hodgkin", ["C82-C86", "C90"]), ("Ondartet myeloproliferativ sygdom", r"Ondartet myelo", ["C88"]),
    ("Polycytaemia vera", r"Polycytaemia", ["D459"]), ("Morbus myeloproliferativus chronicus", r"Morbus", ["D471"]), ("Thrombocytaemia essentialis (haemorrhagica)", r"Thrombocytaemia", ["D473"]),
    ("Hypereosinofilt syndrom", r"Hypereosinofilt", ["D475"]), ("Lymfatisk leukæmi", r"Lymfatisk leukæmi", ["C91"]), ("Myeloid leukæmi", r"Myeloid", ["C92"]),
    ("Monocytleukæmi", r"Monocyt", ["C93"]), ("Anden leukæmi", r"Anden leukæmi", ["C94-C95"]), ("Anden og ikke spec. lymfatisk og bloddannende væv", r"Anden og ikke spec", ["C96"]),
    ("Myelodysplastiske syndromer", r"Myelodysplastiske", ["D46"]), ("Primær og sekundær myelofibrose", r"Primær og sekundær", ["D474"]),
    ("Metastaser og ikke specificeret kræft", r"Metastaser", ["C77-C79"]), ("Anden og dårlig specificeret kræft", r"Anden (kræft med dårligt|og dårlig specificeret kræft)", ["C76", "C80"]),
]
CELL = r"(?:1-4|\d{1,3}(?: \d{3})+|\d+|\.|-)"


def site_table(lines, start, n):
    """The table by primary site whose heading matches `start`: (site -> sex -> its n numbers, the TOTAL row by sex).
    A row for men is followed by a row for women; the name stands on either or both, or on lines of its own around
    them. '.' is no cases, '-' means the site is not this sex's, and a row that starts in a later year has no numbers
    under the earlier years (they are 0)."""
    i = next(k for k, l in enumerate(lines) if re.match(start, l.lstrip("\f")))
    rows = []                                           # [name, {sex: numbers}]
    for l in lines[i + 1:]:
        l = l.strip("\f ")
        if re.match(r"Bilagstabel 20|Bilag 3\b|Kilde:|Note:", l):
            break
        if not l or re.search(r"\d+ / \d+$", l) or re.match(r"Køn\b|Bilag 2 \(fortsat\)|\d{4}-\d{4}$", l):
            continue                                    # blank, the foot of a page, the header with the years
        m = re.fullmatch(rf"(.*?)(?:^|\s+)([MK])((?:\s+{CELL})*)", l)
        label, sex, nums = (m.group(1).strip(), m.group(2), m.group(3)) if m else (l, None, "")
        if sex == "M" or not rows:
            if rows and "\n" in rows[-1][0] and (not label or label[0].islower()):    # the name began on a line of its own, above the men's row
                rows[-1][0], _, tail = rows[-1][0].rpartition("\n")
                label = (tail + " " + label).strip()
            rows.append([label, {}])
        elif label:
            rows[-1][0] += ("\n" if sex is None and "K" in rows[-1][1] else " ") + label
        if sex:
            parts = re.split(r"\s{2,}", nums.strip()) if nums.strip() else []
            if len(parts) > n or not all(re.fullmatch(CELL, c) for c in parts):
                parts = nums.split()
                if len(parts) == 2 * n:                 # a row of numbers above 999 printed with single spaces
                    parts = [a + b for a, b in zip(parts[::2], parts[1::2])]
            assert len(parts) <= n and sex not in rows[-1][1], (l, parts)
            vals = [HIDDEN if c == "1-4" else 0 if c == "." else None if c == "-" else int(c.replace(" ", "")) for c in parts]
            assert all(v is None for v in vals) or None not in vals, l
            rows[-1][1][sex] = [0] * (n - len(vals)) + vals if vals and vals[0] is not None else None
    out, total = {}, None
    for label, d in rows:
        label = re.sub(r"(?<=[a-zæøå])- (?=[a-zæøå])", "", re.sub(r"\s+", " ", label.replace("\n", " "))).strip().rstrip("*").strip()
        assert sorted(d) == ["K", "M"], (label, d)
        if label.lower() == "total":
            total = d
            continue
        hit = [name for name, pat, _ in SITES if re.match(pat, label)]
        assert len(hit) == 1 and hit[0] not in out, (start, label, hit)
        out[hit[0]] = d
    assert list(out) == [name for name, _, _ in SITES] and total, (start, [name for name, _, _ in SITES if name not in out])
    return out, total


def bilag9(lines):
    """The text of Bilag 9 of the 2016 report, without spaces, to look the transcribed codes up in."""
    i = next(k for k, l in enumerate(lines) if re.match(r"Bilag 9\s+Detaljeret gruppering", l.lstrip("\f")))
    j = next(k for k, l in enumerate(lines) if k > i and "Udvalgte neoplasier og dysplasier" in l)
    return re.sub(r"\s+", "", " ".join(l[:75] for l in lines[i:j]))      # the comments in the last column are cut off


def iso(x):
    """The workbook's dates are dates in some cells and text (30-06-2018) in others; 2500 stands for 'still in use'."""
    if isinstance(x, (datetime.datetime, datetime.date)):
        return x.strftime("%Y-%m-%d")
    s = str(x).strip()
    m = re.fullmatch(r"(\d{2})-(\d{2})-(\d{4})", s)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    m = re.fullmatch(r"(\d{4})-?(\d{2})-?(\d{2})(?: 00:00:00)?", s)
    assert m, x
    return "-".join(m.groups())


def workbook(path):
    import openpyxl
    clean = lambda x: "" if x is None else re.sub(r"\s+", " ", str(x).replace("\xa0", " ")).strip()
    wb = openpyxl.load_workbook(path, data_only=True)
    # sheet Variable: the variables of t_tumor. The sheet marks by background colour the ones that are not handed out
    # (light grey) and the ones handed out for 1943-1977 only (light green).
    shade = {22: "not handed out", 42: "handed out for 1943-1977 only"}
    variables, on = [], False
    for row in wb["Variable"].iter_rows(max_col=5):
        c = [clean(x.value) for x in row]
        if c[0] == "Variabel":
            on = True
        elif on and c[0] and c[2]:
            colour = row[0].fill.fgColor
            variables.append([c[0], c[1], c[2], c[3], c[4], shade.get(colour.indexed if colour.type == "indexed" else None, "")])
    assert variables[0][:3] == ["K_CPRNR", "1943-", "Char"], variables[0]
    # sheet Koder: one code list after another, each under a line 'variable | v_betydning | k_fradto | d_tildto'.
    # C_ICD10 comes three times: the diagnoses to be reported, those staged with TNM and those staged with Ann Arbor.
    codes, key, title = {}, None, ""
    for r in wb["Koder"].iter_rows(values_only=True, max_col=4):
        c = [clean(x) for x in r[:2]]
        if c[1] == "v_betydning":
            key = c[0].upper()
            if key == "C_ICD10":
                key = "TNM_DIAGNOSES" if "TNM" in title else "ANN_ARBOR_DIAGNOSES" if "Ann Arbor" in title else "REPORTABLE_DIAGNOSES"
            assert key not in codes, key
            codes[key] = []
        elif c[0] and not c[1]:
            key, title = None, c[0]
        elif key and c[0] and c[1]:
            codes[key].append(c + ([iso(r[2]), iso(r[3])] if r[2] is not None else []))
    # sheet Koder_til_icd10_morfo3_topo3: the ICD-10 codes of C_ICD10 with the dates each was in use; the lists of
    # c_topo3 and c_morfo3 follow further down and are not read. A code listed twice gets the whole span of its lines.
    icd = {}
    for r in wb["Koder_til_icd10_morfo3_topo3"].iter_rows(min_row=2, max_col=4, values_only=True):
        code = clean(r[0])
        if code == "c_topo3":
            break
        if len(code) == 5 and code[0] == "D":
            a, b = iso(r[2]), iso(r[3])
            old = icd.get(code)
            icd[code] = [code, clean(r[1]) if old is None or b >= old[3] else old[1], min(a, old[2]) if old else a, max(b, old[3]) if old else b]
    return variables, codes, [icd[k] for k in sorted(icd)]


def main():
    folder = sys.argv[1]
    os.makedirs(folder, exist_ok=True)
    for name, url in SOURCES.items():
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            open(path, "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=180).read())
    text = {y: subprocess.run(["pdftotext", "-layout", os.path.join(folder, f"Kraefttilfaelde_{y}.pdf"), "-"], capture_output=True, text=True, check=True).stdout.split("\n") for y in (2016, 2024)}

    groups = icd_groups(text[2024])
    assert groups == {k: r for k, _, r in GROUPS if r}, groups
    counts, totals, ages, own = {}, {}, {}, {}           # own: (report, sex) -> its table by group and its Total row
    for sex, word, t16, t24, t_age in (("M", "mænd", 6, 3, 11), ("K", "kvinder", 7, 4, 12)):
        old, old_total = table(text[2016], rf"Tabel {t16}\s+Nye kræfttilfælde .*2007 - 2016, {word}", 10, sex)
        new, new_total = table(text[2024], rf"Bilagstabel {t24}\s+Nye kræfttilfælde for {word} .*2015 - 2024", 10, sex)
        age, age_total = table(text[2024], rf"Bilagstabel {t_age}\s+Antal nye tilfælde .* for {word} fordelt", 7, sex)
        own[(2016, sex)], own[(2024, sex)] = (old, old_total), (new, new_total)
        adds_up(f"2016 report, {word}", old, old_total)
        adds_up(f"2024 report, {word}", new, new_total)
        adds_up(f"2024 report by age, {word}", {g: r[:6] for g, r in age.items()}, age_total[:6])
        assert age_total[6] == new_total[9], (word, age_total[6], new_total[9])
        for g, r in age.items():      # along the rows too: the bands add up to the group's count for 2024 in the table by year
            hidden = r[:6].count(HIDDEN)
            assert abs(sum(r[:6]) - new[g][9]) <= 1.5 * hidden, (word, g, r, new[g][9])
            assert abs(r[6] - new[g][9]) <= (4 if hidden else 0), (word, g, r[6], new[g][9])
        assert sorted(old) == sorted(new) == sorted(age)
        series = lambda a, b: {**{str(y): n for y, n in zip(range(2007, 2017), a)}, **{str(y): n for y, n in zip(range(2015, 2025), b)}}   # the later report wins where they overlap
        counts[sex] = {g: series(old[g], new[g]) for g in sorted(old)}
        totals[sex] = series(old_total, new_total)
        ages[sex] = {g: age[g][:6] for g in sorted(age)}
        assert all(len(c) == 18 for c in counts[sex].values()) and all(sum(c[y] for c in counts[sex].values()) == t for y, t in totals[sex].items())

    # ---- the same counts by primary site
    b9 = bilag9(text[2016])
    for name, _, spans in SITES:
        for s in spans:
            lo, _, hi = s.partition("-")
            assert (lo + "-" + hi[1:] if hi else lo) in b9, (name, s)
    site_group = {}
    for sex in "MK":
        for name, _, spans in SITES:
            ends = [c for s in spans for c in s.split("-")]
            gs = {next((k for k, _, r in GROUPS if r and k not in ONLY["K" if sex == "M" else "M"] and within(c, r)), "other") for c in ends}
            assert len(gs) == 1, (name, gs)             # a site lies in one group
            site_group[(sex, name)] = gs.pop()
    sites = {name: {} for name, _, _ in SITES}
    for year, start, first in ((2016, r"Bilag 2\s+Incidens 2007-2016", 2007), (2024, r"Bilagstabel 19\s", 2015)):
        rows, total = site_table(text[year], start, 10)
        for sex in "MK":
            for k in range(10):
                y = str(first + k)
                col = {name: d[sex][k] for name, d in rows.items() if d[sex] is not None}
                by_group, by_group_total = own[(year, sex)]
                assert total[sex][k] == by_group_total[k], (year, sex, y)
                for g, row in by_group.items():         # the sites of a group add up to the group in the table by group
                    part = [n for name, n in col.items() if site_group[(sex, name)] == g]
                    assert abs(sum(part) - row[k]) <= 1.5 * part.count(HIDDEN) + 1.5 * (row[k] == HIDDEN), (year, sex, y, g, sum(part), row[k])
                for name, n in col.items():             # the later report wins where they overlap
                    sites[name].setdefault(sex, {})[y] = n
    assert all(len(years) == 18 for d in sites.values() for years in d.values())

    variables, codes, icd = workbook(os.path.join(folder, "dokumentation-af-cancerregisteret.xlsx"))
    keep = ("C_LATERAL", "C_TNM_T", "C_TNM_N", "C_TNM_M", "C_MAKROGRUNDLAG", "C_MIKROGRUNDLAG", "REPORTABLE_DIAGNOSES", "TNM_DIAGNOSES")
    out = {"retrieved": datetime.date.today().isoformat(), "sources": SOURCES, "table": "t_tumor",
           "note": "variables: name, years, type, content, remark, whether handed out. codes: code, text, valid from, valid to (2500-01-01: still in use). "
                   "icd10: the five-character codes of C_ICD10 with text and dates. new_cases: sex, group, year; from the 2016 report for 2007-2014 and the 2024 report for 2015-2024. "
                   "A count of 2.5 stands for '1-4' in the report. sites: the reports' primary sites in the order of their table, each with its ICD-10 codes "
                   "(Bilag 9 of the 2016 report) and its new cases by sex and year (Bilag 2 of the 2016 report, Bilagstabel 19 of the 2024 report); a sex that the site is not counted for is left out.",
           "variables": variables, "codes": {v: codes[v] for v in keep}, "icd10": icd,
           "groups": {k: r for k, _, r in GROUPS}, "bands": BANDS, "new_cases": counts, "new_cases_total": totals, "new_cases_by_age_2024": ages,
           "sites": [{"name": name, "icd10": spans, **sites[name]} for name, _, spans in SITES]}
    path = os.path.join(HERE, "cancer.json")
    json.dump(out, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
    print("variables", len(variables), "| ICD-10 codes", len(icd), "| code lists", {v: len(codes[v]) for v in keep})
    print("primary sites", len(SITES))
    print("new cases, men and women:", {y: (totals["M"][str(y)], totals["K"][str(y)]) for y in (2008, 2016, 2024)}, "| size", os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main()
