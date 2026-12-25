"""The checks of the education tables (education_tables.py), written before the tables were made.

Run: python3 sandbox/check_education.py <folder of the tables> <CSV folder of a build> [<CSV folder of another build> ...]
The first folder has csv/ and stata/ inside; the builds are only read. Needs pandas for the Stata files. check_education.do and
check_education.R make the merges of the papers' code with the same tables, in Stata and in R.

What must hold (the numbers are those of Statistics Denmark's files of 25 December 2026, education/sources.json):
  the downloaded files have the hashes in sources.json;
  the two main tables have 5,656 and 4,470 rows, one per code, and every value of Statistics Denmark's own columns;
  every HFAUDD, ALMAUDD and ERHAUDD of every UDDA file has a row in every table keyed by the qualification. Two codes are younger than
  the versions of 2018 and 2024: 3379 and 6033 have no row in 2018, 6033 none in 2024, and nothing else may be missing;
  the first two digits of the main area are the level of hfaudd_levels, and the titles are the same;
  every short table is the first digits of the longest one, n_ and c_ agree, and CSV and Stata agree;
  exactly seven rows are marked, 1199, 3080, 3248, 3304, 3342, 3379 and 6033, and nobody else in Datamark lacks a row of 2015;
  PRIA is above 0 for all codes in Datamark."""
import collections, csv, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "education")
MARKED = {1199: 1198, 3080: 7103, 3248: 4272, 3304: 5700, 3342: 8135, 3379: 7081, 6033: 8081}     # our row: the code of 2015 it was copied from
YOUNGER = {"2018": {3379, 6033}, "2024": {6033}}
# digits at each step L1L2, L1L3, ..., and the column they are the first digits of
STEPS = {"HOVED": ("HOVEDOMRAADE_DETALJERET", (8, 6, 4, 2)), "FAG": ("FAGOMRAADE_UNDER", (6, 4, 2)), "TYPE": ("UDDANNELSESTYPE_UNDER", (4, 2)),
         "NIVEAU": ("UDDANNELSESNIVEAU", (2,)), "LEVEL": ("ISCED_P", (3, 2, 1)), "FIELD": ("ISCED_F", (4, 3, 2))}
OLD = (8, 6, 4, 2)
BAD = []


def test(name, ok, note=""):
    print(("pass  " if ok else "FAIL  ") + name + (f"  ({note})" if note != "" else ""), flush=True)
    if not ok:
        BAD.append(name)


def raw(name, sep=","):
    note = json.load(open(os.path.join(SRC, "sources.json"), encoding="utf-8"))["files"][name]
    text = open(os.path.join(SRC, name), "rb").read().decode(note["encoding"]).lstrip("﻿")
    return list(csv.DictReader(text.splitlines(), delimiter=sep))


def table(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    folder, builds = sys.argv[1], sys.argv[2:]
    c = os.path.join(folder, "csv")
    note = json.load(open(os.path.join(SRC, "sources.json"), encoding="utf-8"))
    test("the downloaded files have the hashes in sources.json", all(hashlib.sha256(open(os.path.join(SRC, f), "rb").read()).hexdigest() == d["sha256"] for f, d in note["files"].items()), f"{len(note['files'])} files")

    # the main tables against the downloads
    A, U = table(os.path.join(c, "audd_klassifikation.csv")), table(os.path.join(c, "udd_klassifikation.csv"))
    a, u = {int(r["AUDD"]): r for r in A}, {int(r["UDD"]): r for r in U}
    test("5,656 qualifications and 4,470 programmes, each code once", (len(A), len(a), len(U), len(u)) == (5656, 5656, 4470, 4470), (len(A), len(a), len(U), len(u)))
    for mine, key, codes, titles, name in ((a, "AUDD", "Audd_klassifikation.csv", "audd.csv", "ATEXT"), (u, "UDD", "Udd_klassifikation.csv", "udd.csv", "TEXT")):
        off, n = [], 0
        for r in raw(codes):
            for k, v in r.items():
                n += 1
                if int(mine[int(r[key])][k]) != int(v):
                    off.append((r[key], k))
        for r in raw(titles):
            n += 2
            if (mine[int(r[key])][name], mine[int(r[key])]["ENGELSK"]) != (r[name].strip(), (r["ENGELSK"] or "").strip()):
                off.append((r[key], "title"))
        test(f"{key}: every value of Statistics Denmark's columns", not off and len(mine) == len(raw(codes)), off[:3] or f"{n:,} values")
        width = {col: {len(r[col]) for r in mine.values()} for col, _ in STEPS.values()}
        test(f"{key}: the group codes have their leading zeros", all(width[col] == {w[0]} for col, w in STEPS.values()), width)
    reg = raw("uddannelsesregister.csv")
    old = {int(r["AUDD"]): r for r in reg}
    old_u = {int(r["UDD"]): r for r in reg}
    marked = {k for k, r in a.items() if r["MARK"] == "1"}
    test("exactly seven rows are marked", marked == set(MARKED) and {r["MARK"] for r in A} == {"0", "1"}, sorted(marked))
    off = [k for k, r in a.items() if k not in marked and (r["AFSP1E"], r["AFSP4E"], r["PRIA_2015"]) != ((old[k]["AFSP1E"], old[k]["AFSP4E"], old[k]["PRIA"]) if k in old else ("", "", ""))]
    test("the older classification: 4,130 official rows as in the register of 2015, none for codes it lacks", not off and len(old) == 4130 and not marked & set(old), off[:5] or f"{len(old)} rows")
    test("... and the marked rows are those of the code beside them in MARKED", all((a[k]["AFSP1E"], a[k]["AFSP4E"], a[k]["PRIA_2015"]) == (old[j]["AFSP1E"], old[j]["AFSP4E"], old[j]["PRIA"]) for k, j in MARKED.items()))
    test("programmes: FSP1E of 2015 where the register has the code, else empty", all(r["FSP1E"] == (old_u[k]["FSP1E"] if k in old_u else "") for k, r in u.items()), f"{sum(bool(r['FSP1E']) for r in U)} rows")

    # the people: codes of every UDDA file
    seen, levels, udd = {k: collections.Counter() for k in ("HFAUDD", "ALMAUDD", "ERHAUDD")}, {}, collections.Counter()
    n_files = 0
    for b in builds:
        for f in sorted(os.listdir(b)):
            if re.fullmatch(r"UDDA\d{6}\.csv", f):
                n_files += 1
                for r in table(os.path.join(b, f)):
                    for k in seen:
                        if r[k]:
                            seen[k][int(r[k])] += 1
                    if r["UDD"]:
                        udd[int(r["UDD"])] += 1
        levels.update({int(r["HFAUDD"]): r for r in table(os.path.join(b, "hfaudd_levels.csv"))})
    have = set().union(*seen.values())
    test("the UDDA files were read", n_files == 18 * len(builds) and len(have) > 30, f"{n_files} files, {len(have)} different codes, {len(levels)} in hfaudd_levels")
    have |= set(levels)
    test("every code of the people is in the main table", have <= set(a), sorted(have - set(a)))
    test("main area, first two digits = level in hfaudd_levels", all("H" + a[k]["HOVEDOMRAADE_DETALJERET"][:2] == r["level"] for k, r in levels.items()), f"{len(levels)} codes")
    test("titles as in hfaudd_levels", all(a[k]["ATEXT"] == r["title"] for k, r in levels.items()))
    test("months of schooling above 0", all(int(a[k]["PRIA"]) > 0 for k in have), sorted({int(a[k]["PRIA"]) for k in have}))
    to = {"H10": {"10"}, "H20": {"20", "25"}, "H30": {"35"}, "H40": {"40"}, "H50": {"50"}, "H60": {"60"}, "H70": {"65"}, "H80": {"70"}}
    test("the older main group fits the level", all(a[k]["AFSP1E"][:2] in to[r["level"]] for k, r in levels.items()))
    test("the only people without an official row of 2015 are those with a marked one", have - set(old) == set(MARKED), sorted(have - set(old)))
    test("level of education and ISCED level go together", all({"20": "2", "30": "3", "50": "5", "60": "6", "70": "7", "80": "8"}[a[k]["UDDANNELSESNIVEAU"]] == a[k]["ISCED_P"][0] for k in have))
    test("general qualifications have KOMP 1 and main area 10 or 20, vocational ones KOMP 3 and 30 to 80", all(a[k]["KOMP"] == "1" and a[k]["HOVEDOMRAADE_DETALJERET"][:2] in ("10", "20") for k in seen["ALMAUDD"])
         and all(a[k]["KOMP"] == "3" and "30" <= a[k]["HOVEDOMRAADE_DETALJERET"][:2] <= "80" for k in seen["ERHAUDD"]))
    way = {(int(r["UDD"]), int(r["AUDD"])) for r in raw("Uddvej.csv")}
    test("UDD in Datamark: four codes are no programme, 3248 is a master's programme there, and the programmes the README names lead to the right qualification",
         set(udd) - set(u) == {4060, 4283, 4424, 4978} and u[3248]["HOVEDOMRAADE_DETALJERET"][:2] == "70" and {(4158, 4283), (4164, 4424), (4190, 4978), (5640, 4060), (5641, 4060), (4112, 3248)} <= way,
         f"{sum(udd[k] for k in (4060, 4283, 4424, 4978, 3248))} of {sum(udd.values())} rows with a UDD")

    # the small tables
    names = sorted(f[:-4] for f in os.listdir(c) if f.endswith(".csv") and not f.startswith("."))
    small = [n for n in names if re.match(r"[nc]_", n)]
    big = [n for n in names if n.startswith("uddan_")]
    test("small tables come in pairs, a number and a text", {n[2:] for n in small if n[0] == "n"} == {n[2:] for n in small if n[0] == "c"}, f"{len(small) // 2} pairs, {len(big)} wide older ones")
    test("... and every name is lower case", all(n == n.lower() for n in names))
    lack, cut, shape = [], [], []
    text_en = {v["id"][1:]: v["text"].split(" ", 1)[1] for x in json.load(open(os.path.join(SRC, "hfudd11_en.json"), encoding="utf-8"))["variables"] if x["id"] == "HFUDD" for v in x["values"] if v["id"] != "TOT"}
    TEXTS = {}
    for area, files in (("HOVED", ["Disced_hovedomraade_" + x for x in ("detaljeret", "under", "mellem", "over")]), ("FAG", ["Disced_fagomraade_" + x for x in ("under", "mellem", "over")]), ("TYPE", ["Disced_uddannelsestype_under", "Disced_uddannelsestype_over"]),
                        ("NIVEAU", ["Disced_uddannelsesniveau"]), ("LEVEL", ["Isced2011_sub_category", "Isced2011_category", "Isced2011_level"]), ("FIELD", ["Isced2011_detailed_field", "Isced2011_narrow_field", "Isced2011_broad_field"])):
        for w, f in zip(STEPS[area][1], files):
            for r in raw(f + ".csv"):
                v = list(r.values())
                TEXTS[area, v[0].zfill(w)] = v[1].strip()
    for r in raw("Fsp1h.csv") + raw("Fsp1m.csv") + raw("Fsp1u.csv") + raw("ISCED1997_d.csv"):
        k, v = r.items()
        for x in ("ISCED97",) if k[0] == "FSP4D" else ("AFSP1E", "FSP1E"):
            TEXTS[x, k[1].zfill({"FSP1H": 2, "FSP1M": 4, "FSP1U": 6, "FSP4D": 2}[k[0]])] = v[1].strip()
    for r in reg:
        TEXTS["AFSP1E", r["AFSP1E"]], TEXTS["FSP1E", r["FSP1E"]] = r["APUBL1"].strip(), r["PUBL1"].strip()     # the texts of qualifications and programmes differ for 466 codes
    version = {}
    for y in YOUNGER:
        version[y], now = {}, None
        for r in raw(f"disced15_{y}.csv", ";"):
            now = r["KODE"] if r["NIVEAU"] == "4" else now
            if r["NIVEAU"] == "5":
                version[y][int(r["KODE"])] = now
    for n in small:
        rows = table(os.path.join(c, n + ".csv"))
        col = n[2:].upper()
        if [*rows[0]] != ["start", col] or len({r["start"] for r in rows}) != len(rows):
            shape.append(n)
            continue
        if n[0] == "c":
            other = {int(r["start"]): r[col] for r in table(os.path.join(c, "n_" + n[2:] + ".csv"))}
            if {int(r["start"]): r[col] for r in rows} != other or len({len(r["start"]) for r in rows}) != 1:
                shape.append(n)
            continue
        m = re.fullmatch(r"(ISCED_)?(AUDD|UDD)(\d{4})?_((?!L\d)[A-Z0-9]+?)?(_E)?_?(?:L(\d)L([\dX])_)?(K|T|KT)", col)
        key, year, area, english, lo, hi, kind = m.group(2), m.group(3), m.group(4), m.group(5), m.group(6), m.group(7), m.group(8)
        main = a if key == "AUDD" else u
        fsp = "AFSP1E" if key == "AUDD" else "FSP1E"
        got = {int(r["start"]): r[col] for r in rows}
        say = lambda code, words: {"K": code, "T": words, "KT": (code + " " + words).strip()}[kind]
        if m.group(1):
            want = {k: say(r["AFSP4E"][:2], "") for k, r in main.items() if r["AFSP4E"]}
        elif area in ("PRIA", "PRIO"):
            want = {k: r[area] for k, r in main.items()}
        elif area == key:
            want = {k: say(f"{k:04d}", r["ATEXT" if key == "AUDD" else "TEXT"]) for k, r in main.items()}
        elif area is None:
            w = OLD[int(hi) - 2]
            want = {k: say(r[fsp][:w], TEXTS[fsp, r[fsp][:w]]) for k, r in main.items() if r[fsp]}
        else:
            column, steps = STEPS[area]
            w = steps[int(hi) - 2]
            words = lambda code: (text_en.get(code, "") if english else TEXTS[area, code])
            if lo != "1":
                codes = {t for (x, t) in TEXTS if x == area and len(t) == w}
                want = {int(t): say(t, words(t)) for t in codes}
            elif year:
                want = {k: say(v[:w], TEXTS[area, v[:w]]) for k, v in version[year].items()}
            else:
                want = {k: say(r[column][:w], "" if english and kind == "K" else words(r[column][:w])) for k, r in main.items()}
        if got != want:
            cut.append((n, [(k, got.get(k), want.get(k)) for k in sorted(set(got) | set(want)) if got.get(k) != want.get(k)][:2]))
        if key == "AUDD" and lo in ("1", None) and have - set(got) != (YOUNGER[year] if area and year else set()):
            lack.append((n, sorted(have - set(got))))
    test("each small table: start and one column named after it, a code once, c_ equal to n_", not shape, shape[:4])
    test("each small table equals the first digits, or the text, worked out here from the downloads", not cut, cut[:2] or f"{len(small) // 2} tables")
    test("every qualification of the people has a row in every table (3379 and 6033 are younger than the version of 2018, 6033 than that of 2024)", not lack, lack[:4])
    off = []
    for n in big:
        key = n.split("_")[2]
        rows = table(os.path.join(c, n + ".csv"))
        main, src = (a, old) if key == "audd" else (u, old_u)
        want = {k for k, r in main.items() if r["AFSP1E" if key == "audd" else "FSP1E"]}
        ok = {int(r[key]) for r in rows} == want and len(rows) == len(want) and all(len(r[key]) == 4 for r in rows)
        for r in rows:
            code = r[next(x for x in ("afsp1e", "fsp1e") if x in r)]
            ok = ok and code == main[int(r[key])]["AFSP1E" if key == "audd" else "FSP1E"] and (r["u1"], r["m1"], r["h1"]) == (code[:6], code[:4], code[:2])
            ok = ok and (r["u1tekst"], r["m1tekst"], r["h1tekst"]) == tuple(TEXTS["AFSP1E", code[:w]] for w in (6, 4, 2))
        if not ok or key == "audd" and not have <= {int(r[key]) for r in rows}:
            off.append(n)
    test("the wide older tables: codes, groups and texts of the register of 2015, and every qualification of the people", not off, off or big)

    import pandas as pd
    off, s = [], os.path.join(folder, "stata")
    test("the same tables in both formats", names == sorted(f[:-4] for f in os.listdir(s) if f.endswith(".dta") and not f.startswith(".")), f"{len(names)} each")
    for n in names:
        d, t = pd.read_stata(os.path.join(s, n + ".dta")), pd.read_csv(os.path.join(c, n + ".csv"), dtype=str, keep_default_na=False)
        if [x.lower() for x in d.columns] != [x.lower() for x in t.columns] or len(d) != len(t):
            off.append(n)
            continue
        for x, y in zip(d.columns, t.columns):
            v = ["" if z != z else str(int(z)) for z in d[x]] if d[x].dtype != object else list(d[x])
            if v != list(t[y]):
                off.append((n, x))
    test("... with the same values", not off, off[:4])
    print("all tests pass" if not BAD else f"{len(BAD)} FAILED: {BAD}")
    sys.exit(bool(BAD))


if __name__ == "__main__":
    main()
