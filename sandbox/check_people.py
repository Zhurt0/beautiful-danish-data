"""Checks the three people of the Datamark page against the CSV files. Nothing is written.

Three links are checked, each with code that shares nothing with people.py and build.py:
  1. data/people.json against sandbox/out: every value before and after in a timeline, every number in a note and every
     fact of a biography is read again from the CSV file its "src" names; facts without a file (ages, months between two
     dates, names of municipalities and educations, meanings of codes) are worked out again here.
  2. datamark/files.html against data/people.json: every row of the three tables, cell by cell (on the English page also who
     the row is about), and every number in the biographies and in the lines on how a person was chosen.
  3. zh/datamark/files.html: the same numbers, and no English sentence left in the section.
Not checked here: how many people fit a rule (the counts are in the "funnel" of each person in data/people.json), and
the running text sentence by sentence: a number in it must occur in that person's data, which finds an invented number
but not two true numbers in each other's place or a wrong word. The sentences were read against the files
by hand on 24 December 2026; read them again when the people change.

Run after build.py:  python3 sandbox/check_people.py      (about a minute; it stops with exit code 1 on the first list of errors)"""
import csv, html, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT, ROOT = HERE / "out", HERE.parent
BAD, DONE = [], {"timeline values": 0, "note values": 0, "facts from a file": 0, "facts worked out": 0, "table cells": 0, "numbers in the text": 0}
WHO = {"child": "The child", "mother": "The mother", "father": "The father", "mother father": "Both parents", "graduate": "The graduate", "workplace": "The workplace",
       "firm": "The firm", "pensioner": "The pensioner", "spouse": "The spouse"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
_cache = {}


def bad(*a):
    BAD.append(" ".join(str(x) for x in a))


def match(name, where):
    """The rows of one file in which every column of `where` has the given value. Only lines that contain the first value are parsed."""
    key = (name, tuple(sorted(where.items())))
    if key not in _cache:
        needle = next(iter(where.values()))
        with open(OUT / f"{name}.csv", encoding="utf-8", newline="") as fh:
            head = next(csv.reader([fh.readline()]))
            _cache[key] = [r for r in (dict(zip(head, next(csv.reader([line])))) for line in fh if needle in line) if all(r.get(c) == v for c, v in where.items())]
    return _cache[key]


def year_of(name):
    return int(re.search(r"\d{4}", name).group())


def read(src):
    """What the files hold for a source of people.json."""
    op, var, where = src["op"], src["var"], src["where"]
    per_file = [(f, match(f, where)) for f in src["files"]]
    vals = [r[var] for _, rs in per_file for r in rs]
    full = [v for v in vals if v != ""]
    if op == "value":
        assert len(vals) <= 1, f"{src}: more than one row"
        return vals[0] if vals else None
    if op == "first":
        return vals[0] if vals else None
    if op in ("min", "max"):
        return (min if op == "min" else max)(full) if full else None
    if op.startswith("min after "):
        later = [v for v in full if v > op[10:]]
        return min(later) if later else None
    if op.startswith("max before "):
        earlier = [v for v in full if v < op[11:]]
        return max(earlier) if earlier else None
    if op == "count":
        return len(full)
    if op.startswith("count in "):
        return sum(v in op[9:].split() for v in vals)
    if op == "sum":
        return sum(int(v) for v in full)
    if op == "mean1":
        return f"{sum(int(v) for v in full) / len(full) + 1e-9:.1f}"
    if op == "set":
        return " ".join(sorted(set(vals))) if vals else None
    if op == "distinct":
        return len(set(full))
    if op == "distinct less one":
        return len(set(full)) - 1
    if op in ("changes", "moves"):
        seq = []
        for f, rs in per_file:
            assert len(rs) == 1, f"{src}: {len(rs)} rows in {f}"
            seq.append((rs[0][var], year_of(f)))
        if op == "changes":
            return [v for i, (v, _) in enumerate(seq) if i == 0 or v != seq[i - 1][0]]
        return [[seq[i - 1][0], v, y] for i, (v, y) in enumerate(seq) if i and v != seq[i - 1][0]]
    raise ValueError(op)


def same(found, said):
    """A value of the files against a value of people.json: an empty field and a missing row both count as nothing."""
    norm = lambda v: None if v in ("", None) else str(v) if isinstance(v, (int, str)) else v
    return norm(found) == norm(said)


def whole_years(born, on):
    return int(on[:4]) - int(born[:4]) - (on[5:] < born[5:])


def note_says(notes, reg, var, code, meaning):
    """Whether the note of a variable in variables.csv gives the code together with a word of the meaning."""
    words = {w for w in re.findall(r"[a-zæøå-]{4,}", meaning.lower())} | ({meaning.upper()} if meaning.isupper() else set())
    for seg in re.split(r"[;,.:]\s", notes[reg, var]):
        named = re.search(rf"(?<![\w]){re.escape(code)}(?![\w])", seg) is not None
        for a, b in re.findall(r"(\d+) (?:to|and) (\d+)", seg):
            named = named or (code.isdigit() and int(a) <= int(code) <= int(b))
        if named and (words & set(re.findall(r"[a-zæøå-]{4,}", seg.lower())) or any(w in seg for w in words)):
            return True
    return False


def check_json(P):
    notes = {(r["register"], r["variable"]): r["in_the_sandbox"] for r in csv.DictReader(open(OUT / "variables.csv", encoding="utf-8"))}
    kom = {r["KOM"]: r["name"] for r in csv.DictReader(open(OUT / "kom.csv", encoding="utf-8"))}
    edu = {r["HFAUDD"]: r for r in csv.DictReader(open(OUT / "hfaudd_levels.csv", encoding="utf-8"))}
    bef_files = sorted(f.stem for f in OUT.glob("BEF2*.csv") if not f.name.startswith("."))
    for p in P["people"]:
        who = p["key"]
        # the timeline
        for r in p["timeline"]:
            tag = f'{who} {r["when"]} {r["register"]}.{r["variable"]}'
            for side in ("from", "to"):
                srcs = r[f"{side}_src"]
                srcs = srcs if isinstance(srcs, list) else [srcs]
                if len(srcs) != len(r["who"]):
                    bad(tag, side, "sources and people differ in number")
                for s in srcs:
                    if s is None:
                        if r[side] is not None:
                            bad(tag, side, "has a value and no source")
                        continue
                    found = read(s)
                    if s["op"] == "count" and r[side] is None:
                        found = None if found == 0 else found
                    if not same(found, r[side]):
                        bad(tag, side, "the files hold", found, "and people.json", r[side])
                    DONE["timeline values"] += 1
                code = r[side]
                if r[f"{side}_means"] and code is not None:
                    reg, var, m = r["register"], r["variable"], r[f"{side}_means"]
                    if var == "KOM":
                        ok = kom.get(code) == m
                    elif var in ("HFAUDD", "UDD"):
                        ok = edu[code]["title"] == m and edu[code]["level_name"] == r[f"{side}_level"]
                    elif var == "SSKTYPKOD":      # "Here only A, D, K, L and P, for the published table's ATP, LD, pension funds, insurance companies and banks"
                        here = re.search(r"Here only (.+?), for the published table's (.+?), matched by name", notes[reg, var])
                        said = dict(zip(*(re.split(r", | and ", here.group(i)) for i in (1, 2))))
                        pairs = [x.split(" ", 1) for x in m.split("; ")]
                        ok = [c for c, _ in pairs] == code.split() and all(said[c].startswith(t.split(" (")[0].rstrip("y")) or t.startswith(said[c]) for c, t in pairs)
                    else:
                        ok = note_says(notes, reg, var, code, m)
                    if not ok:
                        bad(tag, side, "meaning", repr(m), "of", code, "is not what the lists say")
                    DONE["note values"] += 1
            n = r.get("note") or {}
            for k, s in n.get("src", {}).items():
                if not same(read(s), n[k]):
                    bad(tag, "note", k, "the files hold", read(s), "and people.json", n[k])
                DONE["note values"] += 1
            if "kom_name" in n and kom[n["KOM"]] != n["kom_name"]:
                bad(tag, "note: name of the municipality")
        # the facts
        F = {k: v["value"] for k, v in p["facts"].items()}
        worked = {}
        for k, v in p["facts"].items():
            if "src" in v:
                if not same(read(v["src"]), v["value"]):
                    bad(who, "fact", k, "the files hold", read(v["src"]), "and people.json", v["value"])
                DONE["facts from a file"] += 1
        name = lambda c: kom[c] if c else None
        title = lambda c: edu[c]["title"] if c else None
        pnr = p["PNR"]
        if who == "child":
            mor, far, b = F["mother"], F["father"], int(F["born"][:4])
            wages = lambda q, y: int(match(f"IND{y}12", {"PNR": q})[0]["LOENMV_13"])
            fm = {year_of(f): match(f, {"PNR": pnr})[0]["FM_MARK"] for f in bef_files if year_of(f) >= b}
            kids = {r["PNR"]: r["FOED_DAG"] for f in bef_files for r in match(f, {"MOR_ID": mor}) if r["PNR"] != pnr}
            left = min((y for y, v in fm.items() if y > b and v != "1"), default=None)
            worked = {
                "kom_birth_name": name(F["kom_birth"]), "path_names": [name(c) for c in F["path"]],
                "mother_age": whole_years(F["mother_born"], F["born"]), "father_age": whole_years(F["father_born"], F["born"]),
                "family_type_before_means": F["family_type_before_means"] if note_says(notes, "BEF", "FAMILIE_TYPE", F["family_type_before"], F["family_type_before_means"]) else "?",
                "parents_from": year_of(bef_files[0]), "year_before": b - 1, "birth_year": b, "last_year": year_of(bef_files[-1]),
                "together_before": all(match(f, {"PNR": mor})[0]["FAMILIE_ID"] == match(f, {"PNR": far})[0]["FAMILIE_ID"] for f in bef_files if year_of(f) <= b),
                "mother_back": next((y for y in range(b + 1, b + 6) if wages(mor, y) >= wages(mor, b - 1)), None),
                "last_sibling": int(max(kids.values())[:4]) if kids else None,
                "leaves_both": left,
                "fm_then_means": F["fm_then_means"] if left is None or note_says(notes, "BEF", "FM_MARK", F["fm_then"], F["fm_then_means"].replace("lives ", "")) else "?",
                "school_year": " ".join(sorted({r["SKOLEAAR"] for r in match("UDFK202607", {"PNR": pnr, "KLTRIN": "09", "PROEVEFORM": "Bundne prøvefag"})})),
                "school_title": title(F["school_code"]), "next_title": title(F["next_code"]),
            }
        elif who == "graduate":
            d, j = F["degree_date"], F["job_start"]
            m_after, m_job = int(d[:4]) * 12 + int(d[5:7]), int(j[:4]) * 12 + int(j[5:7]) - 1      # months counted from year 0: the one after the degree, the one of the job
            ym = lambda m: f"{m // 12}-{m % 12 + 1:02d}"
            akm_years = sorted(year_of(f.stem) for f in OUT.glob("AKM2*.csv") if not f.name.startswith("."))
            worked = {
                "degree_title": title(F["degree_code"]), "degree_level": edu[F["degree_code"]]["level_name"],
                "degree_year": int(d[:4]), "job_year": int(j[:4]), "months_without_pay": m_job - m_after, "no_pay_from": ym(m_after), "no_pay_to": ym(m_job - 1),
                "spell_first": int(d[:4]), "spell_last": int(j[:4]) - 1,
                "ras_means": F["ras_means"] if note_says(notes, "RAS", "SOC_STATUS_KODE", F["ras_code"], F["ras_means"]) else "?",
                "work_kom_name": name(F["work_kom"]), "home_kom_name": name(F["home_kom"]),
                "last_year": max(year_of(f.stem) for f in OUT.glob("IND2*.csv") if not f.name.startswith(".")),
                "years_after": sum(y >= int(j[:4]) for y in akm_years),
            }
        else:
            socio = {year_of(f.stem): match(f.stem, {"PNR": pnr})[0]["SOCIO13"] for f in sorted(OUT.glob("AKM2*.csv")) if not f.name.startswith(".")}
            r_ = min(y for y, v in socio.items() if v == "322")
            spouse = next((r["AEGTE_ID"] for f in bef_files for r in match(f, {"PNR": pnr}) if r["AEGTE_ID"]), None)
            worked = {
                "first_year": min(socio), "retires": r_, "last_work_year": r_ - 1, "education_title": title(F["education_code"]),
                "move_names": [[name(a), name(c)] for a, c, _ in F["moves"]], "spouse": spouse,
                "akm_before_means": F["akm_before_means"] if note_says(notes, "AKM", "SOCIO13", F["akm_before"], F["akm_before_means"]) else "?",
                "akm_then_means": F["akm_then_means"] if note_says(notes, "AKM", "SOCIO13", F["akm_then"], F["akm_then_means"]) else "?",
                "ras_then_means": F["ras_then_means"] if note_says(notes, "RAS", "SOC_STATUS_KODE", F["ras_then"], F["ras_then_means"]) else "?",
            }
        for k, v in worked.items():
            if v != F[k]:
                bad(who, "fact", k, "worked out again:", v, "people.json:", F[k])
            DONE["facts worked out"] += 1
        loose = [k for k, v in p["facts"].items() if "src" not in v and k not in worked]
        if loose:
            bad(who, "facts that nothing checks:", loose)


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def section(page):
    s = (ROOT / page).read_text(encoding="utf-8")
    a = s.index('<section class="section" id="people">')
    return s[a:s.index('<details class="sb-more sb-six"', a)]


def tokens(P, p):
    """Every way a value of people.json may be printed: as it is, with thousands separators, and the day, month and year of a date."""
    out = set()

    def add(v):
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, (list, dict)):
            for x in (v.values() if isinstance(v, dict) else v):
                add(x)
            return
        s = str(v)
        out.update(re.findall(r"\d[\d,.]*\d|\d", s))
        if isinstance(v, int):
            out.add(f"{v:,}")
        elif re.fullmatch(r"\d+", s) and len(s) < 10:
            out.add(str(int(s)))
        for part in re.findall(r"\d+", s) if re.fullmatch(r"[\d/-]+", s) else []:
            out.update({part, str(int(part))})
    add({k: v["value"] for k, v in p["facts"].items()})
    add([p["PNR"], p["relatives"], p["rule"]["fits"], f'{p["rule"]["fits"]:,}', p["rule"].get("months_seen"), P["rule_years"], P["years"]])
    for r in p["timeline"]:
        add([r["when"], r["from"], r["to"], r.get("from_when"), {k: v for k, v in (r.get("note") or {}).items() if k != "src"}])
        for side in ("from", "to"):
            if r["kind"] in ("amount", "count") and r[side] not in (None, ""):
                out.add(f'{int(r[side]):,}')
    return out


def check_page(P, page, zh=False):
    sec = section(page)
    blocks = re.split(r'<div class="sb-person" id="person-(\w+)">', sec)[1:]
    if [blocks[i] for i in range(0, len(blocks), 2)] != [p["key"] for p in P["people"]]:
        bad(page, "the three people are not on the page in the order of people.json")
        return
    kom_names = {r["name"] for r in csv.DictReader(open(OUT / "kom.csv", encoding="utf-8"))}
    for p, block in zip(P["people"], blocks[1::2]):
        who, allowed = p["key"], tokens(P, p)
        if p["PNR"] not in text(re.search(r"<h3[^>]*>(.*?)</h3>", block, re.S).group(1)):
            bad(page, who, "the person number is not in the heading")
        # the table against people.json
        rows = [re.findall(r"<td[^>]*>(.*?)</td>", m, re.S) for m in re.findall(r"<tr>(.*?)</tr>", block, re.S)]
        rows = [r for r in rows if r]
        if len(rows) != len(p["timeline"]):
            bad(page, who, "rows on the page:", len(rows), "in people.json:", len(p["timeline"]))
            continue
        for cells, r in zip(rows, p["timeline"]):
            shown = [text(c) for c in cells]
            if zh:
                shown[6] = re.sub(r"(?<!年 )\b1?1 月|\b11 月底", "月", shown[6])       # November and January, which the English page writes as words

            def want(v, when=None):
                if v is None or v == "":
                    return None
                s = f"{int(v):,}" if r["kind"] in ("amount", "count") else v
                return s + (f" ({when})" if when else "")
            here = [shown[0], shown[2], shown[3], None if cells[4].count('class="muted"') and "(" not in shown[4] else shown[4], None if 'class="muted"' in cells[5] else shown[5]]
            there = [r["when"], r["register"], r["variable"], want(r["from"], r.get("from_when")), want(r["to"])]
            if here != there:
                bad(page, who, "row", there, "is shown as", here)
            if not zh and shown[1] != WHO[" ".join(r["who"])]:
                bad(page, who, "row", there, "is about", r["who"], "and is shown as", shown[1])
            DONE["table cells"] += 5
            for t in re.findall(r"\d[\d,.]*\d|\d", shown[6]):
                if t not in allowed and t not in ("201512",):          # BEF201512 is the name of a file
                    bad(page, who, "a number in the meaning of", r["when"], r["variable"], "is not in people.json:", t)
                DONE["numbers in the text"] += 1
            if not zh:
                m = shown[6]
                for part in (r["what"], r["from_means"] if r["from_means"] != r["to_means"] else "", r["to_means"].replace("; ", ", ") if r["variable"] == "SSKTYPKOD" else r["to_means"]):
                    if part and part.replace(" ", "") not in m.replace(" ", ""):
                        bad(page, who, "meaning", repr(part), "is not shown for", r["when"], r["variable"])
        # the running text: every number must be a value of people.json
        paras = [m for m in re.findall(r'<p class="(?:blurb|note)">(.*?)</p>', block, re.S)]
        if len(paras) != 2:
            bad(page, who, "expected a biography and a line on the choice, found", len(paras))
        for para in paras:
            t = text(para)
            if zh:
                t = re.sub(r"(?<!年 )\b1?1 月|\b11 月底", "月", t)
            for tok in re.findall(r"\d[\d,.]*\d|\d", t):
                tok = tok.rstrip(".,")
                if tok not in allowed:
                    bad(page, who, "a number in the text is not in people.json:", tok, "...", t[max(0, t.find(tok) - 40):t.find(tok) + 30])
                DONE["numbers in the text"] += 1
        words = len(html.unescape(re.sub(r"<[^>]+>", "", paras[0])).split())
        if not zh and not 90 <= words <= 140:
            bad(page, who, "the biography has", words, "words")
        if zh:
            plain = re.sub(r'<(\w+)\b[^>]*(?:translate="no"|lang="da")[^>]*>.*?</\1>', " ", block, flags=re.S)
            plain = re.sub(r"<code>.*?</code>", " ", plain, flags=re.S)
            for node in re.findall(r">([^<>]+)<", plain):
                node = html.unescape(node).strip()
                for name in sorted(kom_names, key=len, reverse=True):
                    node = node.replace(name, " ")
                if re.search(r"[A-Za-z]{2,}(?:\s+[A-Za-z]{2,}){2,}", node) or (re.search(r"[A-Za-z]{3,}", node) and not re.search(r"[\u4e00-\u9fff]", node) and not re.fullmatch(r"[A-Z0-9 .,;:()→_-]+", node)):
                    bad(page, who, "English left in the Chinese page:", node[:120])
    head = re.search(r"<h2[^>]*>(.*?)</h2>\s*<p class=\"blurb\">(.*?)</p>", sec, re.S)
    if zh and (not re.search(r"[\u4e00-\u9fff]", head.group(1)) or re.search(r"[A-Za-z]{2,}(?:\s+[A-Za-z]{2,}){2,}", text(re.sub(r"<code>.*?</code>", "", head.group(2))))):
        bad(page, "the heading or the opening sentence is not in Chinese")
    if not zh and "made-up" not in head.group(2):
        bad(page, "the opening sentence does not say that the people are made up")


def main():
    P = json.loads((ROOT / "data" / "people.json").read_text(encoding="utf-8"))
    check_json(P)
    check_page(P, "datamark/files.html")
    check_page(P, "zh/datamark/files.html", zh=True)
    for k, n in DONE.items():
        print(f"{n:5d}  {k}")
    if BAD:
        print(f"\n{len(BAD)} errors:")
        for b in BAD:
            print("  " + b)
        sys.exit(1)
    print("all agree: people.json with the CSV files, the tables of datamark/files.html with people.json, no number in the text that is not in the data, and zh/datamark/files.html has the same numbers and no English sentence in the section")


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
