"""Writes datamark_import.sas from the CSV files of a build. Run it again whenever a register gains a variable, on the full version.
Run: python3 sandbox/tools/make_sas_import.py <folder of CSVs with variables.csv> sandbox/tools/datamark_import.sas
Order of the variables: the header of each register's files. Types: variables.csv, with the exceptions in DST_CHAR, where Statistics
Denmark's own update history says the variable is text (so KOM of BEF, BEFADR and BOL, BEF.REG and IDAP.PSOC_STATUS_KODE are text in SAS and numbers in the Stata files). Lengths: the longest value, in bytes (UTF-8), over all files read."""
import collections, csv, os, re, sys
DST_CHAR = {("BEF", "KOM"): 3, ("BEF", "REG"): 2, ("IDAP", "PSOC_STATUS_KODE"): 3,
            ("BOL", "KOM"): 3, ("BEFADR", "KOM"): 3,
            ("EJER", "KOM"): 3, ("EJVK", "KOM"): 3, ("EJSA", "KOM_KD"): 3, ("FORMEJER", "KOM"): 3}   # history pages of BEF (27 March 2020), IDAP (20 April 2023) and BOL (11 July 2017); BEFADR: no page says it, papers' code compares it with quoted codes. EJER, EJVK, EJSA: no page says it, papers' code joins them with BOL or puts letters beside it (andersen2022, crawley2023); FORMEJER: so that it joins them
NUMBER_IN = {("FAIK", "201512"): {"FAMHOEJSTUDDA"}}   # text in the other years, a number in this one, as in export_stata.py (families_register.py says why)
src, out = sys.argv[1:3]
stored, label = {}, {}
for r in csv.DictReader(open(os.path.join(src, "variables.csv"), encoding="utf-8")):
    stored[r["register"], r["variable"]] = r["stored_as"]; label[r["register"], r["variable"]] = r["label_dst"]
heads, length = collections.defaultdict(dict), collections.defaultdict(lambda: 1)
for f in sorted(os.listdir(src)):
    m = re.fullmatch(r"([A-Z_]+?)(\d{4}(?:\d{2})?)\.csv", f)
    if not m:
        continue
    with open(os.path.join(src, f), encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh); h = next(rd); heads[m[1]][m[2]] = tuple(h)
        text = [i for i, c in enumerate(h) if stored[m[1], c] == "text"]
        for row in rd:
            for i in text:
                if (n := len(row[i].encode())) > length[m[1], h[i]]:
                    length[m[1], h[i]] = n
L = ["/* datamark_import.sas: the CSV files of Datamark as SAS datasets, one library, and stacked views. Made by make_sas_import.py.",
     "   NOT RUN IN SAS. Its names, order, types and lengths were compared with every CSV file by a program (check_sas_import.py);",
     "   that SAS accepts it, the macros and the views are not verified. Base SAS only (no SAS/ACCESS).",
     "   Fill in the two folders, submit the file. Files that are not in the folder are skipped with a note.",
     "   KOM of BEF, BEFADR and BOL, BEF.REG and IDAP.PSOC_STATUS_KODE are text here, as Statistics Denmark says (BEFADR: as code reads it);",
     "   in Datamark's Stata files they are numbers. FLYT.KOM and FLYT.GL_KOM are numbers in both: make them text before a merge with BEF.",
     "   Source of the labels: Statistics Denmark. */",
     "%let dm_csv = C:\\datamark\\csv;      /* folder with BEF200812.csv ... */",
     "%let dm_lib = C:\\datamark\\sas;      /* an existing, empty folder */",
     "libname raw \"&dm_lib\";", "options validvarname=v7 compress=yes;", ""]
def q(s):   # plain letters, so that the program reads the same in every SAS session encoding
    for a, b in (("æ", "ae"), ("ø", "oe"), ("å", "aa"), ("Æ", "Ae"), ("Ø", "Oe"), ("Å", "Aa"), ("é", "e"), ("’", " "), ("–", "-"), ("'", " ")):
        s = s.replace(a, b)
    return s
def macro(reg, no, h, number):
    """One macro per register and set of variables: %read_BEF_1(200812) reads BEF200812.csv into raw.BEF200812."""
    ch, dt, tm, ln = [], [], [], []
    for c in h:
        k = "number" if c in number else stored[reg, c]
        if (reg, c) in DST_CHAR: ln.append(f"{c} ${DST_CHAR[reg, c]}"); ch.append(c)
        elif k == "text": ln.append(f"{c} ${length[reg, c]}"); ch.append(c)
        else:
            ln.append(f"{c} 8")
            if k == "date": dt.append(c)
            if k == "datetime": tm.append(c)
    o = [f"%macro read_{reg}_{no}(period);", f"%if %sysfunc(fileexist(&dm_csv/{reg}&period..csv)) %then %do;", f"data raw.{reg}&period;",
         f"  infile \"&dm_csv/{reg}&period..csv\" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;"]
    o += wrap("  length ", ln)
    for of, form in (dt, "yymmdd10."), (tm, "e8601dt19."):
        if of: o += wrap("  informat ", of + [form]) + wrap("  format ", of + [form])
    o += wrap("  input ", [c + (" $" if c in ch else "") for c in h])
    o += wrap("  label ", [f"{c}='{q(label[reg, c])}'" for c in h])
    return o + ["run;", "%end;", f"%else %put NOTE: {reg}&period..csv is not in the folder, skipped.;", "%mend;"]
def wrap(head, words, width=120):
    lines, now = [], head
    for w in words:
        if len(now) + len(w) > width and now != head: lines.append(now.rstrip()); now = "    "
        now += w + " "
    return lines + [now.rstrip() + ";"]
for reg, per in heads.items():
    of = {p: (h, frozenset(NUMBER_IN.get((reg, p), ()))) for p, h in per.items()}
    for no, h in enumerate(dict.fromkeys(of.values()), 1):
        L += macro(reg, no, *h) + wrap("", [f"%read_{reg}_{no}({p})" for p in per if of[p] == h])
        L[-1] = L[-1].rstrip(";"); L.append("")
L += ["/* Stacked views: nothing is stored twice. dm_stack(BEF, befv, befSourceYear) gives raw.befv with the year of each file.",
      "   plus=1 for BEF where older code takes the year as 1 January. */",
      "%macro dm_stack(reg, name, col=aar, plus=0);", "%local list k ds;",
      "proc sql noprint;",
      "  select memname into :list separated by ' ' from dictionary.tables",
      "  where libname='RAW' and memtype='DATA' and prxmatch(\"/^%upcase(&reg)\\d{4}(\\d{2})?\\s*$/\", memname) order by memname;", "quit;",
      "%if %superq(list)= %then %do; %put NOTE: no yearly file of &reg in RAW.; %return; %end;",
      "data raw.&name / view=raw.&name;", "  length dm_src $41 &col 8;", "  set",
      "  %let k=1; %let ds=%scan(&list,1,%str( ));",
      "  %do %while(&ds ne ); raw.&ds %let k=%eval(&k+1); %let ds=%scan(&list,&k,%str( )); %end;",
      "  indsname=dm_src;",
      "  &col = input(substr(scan(dm_src,2,'.'), %length(&reg)+1, 4), 4.) + &plus;", "run;", "%mend;", ""]
for reg, per in heads.items():
    if any(r == reg for r, _ in NUMBER_IN): L.append(f"/* {reg}: no view over all years, because {', '.join(sorted(set().union(*(v for (r, _), v in NUMBER_IN.items() if r == reg))))} is a number in {', '.join(p for r, p in NUMBER_IN if r == reg)} and text in the other years. Make it one type first. */")
    elif len(per) > 1: L.append(f"%dm_stack({reg}, {reg.lower()}v" + (", col=year)      /* it has AAR itself, as text */" if any("AAR" in h for h in per.values()) else ")"))
open(out, "w", encoding="ascii", errors="strict").write("\n".join(L) + "\n")
