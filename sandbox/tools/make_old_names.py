"""Writes old_files.csv, old_columns.csv, psoc_to_pstill.csv and the programs datamark_old_names.do, .R and .sas beside this file, from
old_names_spec.py. Nothing else is read: no data, no build. Run it again whenever that table gains a file or a column.
Run: python3 sandbox/tools/make_old_names.py          then the checks: check_old_names.do, .py, .R and check_old_names_sas.py"""
import csv, os
from old_names_spec import F, PST, SUMS, A, Z
D=os.path.dirname(os.path.abspath(__file__))
REG={"b":"BEF","p":"IDAP","n":"IDAN","s":"IDAS","u":"UDDA","i":"IND","k":"AKM","r":"RAS","f":"BEF","m":"LPR_ADM","g":"LPR_DIAG","d":"DOD","t":"FTBARN","n0":"IDAN","s0":"IDAS","s1":"IDAS","r0":"RAS","w0":"FIRM","k0":"AKM","q0":"BFL","a0":"REAL","z0":"PENSFORM","v0":"FIRE","e0":"EJER","e1":"EJVK","e2":"FORMEJER","e3":"EJSA","o0":"BOL","t0":"FTDB","y0":"FIDA","x0":"KROF","h0":"PSYK_ADM","g0":"VARS","r1":"FUI_FORSK","l0":"RAW_URTE_PERS","d0":"RAW_IRTE_PERS"}
MONTH={"BEF":"12","IND":"12","AKM":"12","BFL":"12","UDDA":"09","RAS":"11","BOL":"12","KROF":"12","RAW_URTE_PERS":"12","RAW_IRTE_PERS":"12"}          # months in the CSV and SAS names
ONE={n:F[n]["y0"] for n in ("dode","ftdb_father","ftdb_mother","mfrmorfar")}; JAN=("fam","efamdata","personer","familie","bef"); JAN0=("fam","efamdata")   # JAN0: 1 January without being asked
OFBEF=("FAMILIE_ID","FAMILIE_TYPE","ANTBOERNF","ANTPERSF","KOM")          # columns of the family table that BEF itself has
MONTHS=("HFPRIA","ALMPRIA","EKPRIA")                                        # months of schooling that can be asked for as text
TODAY=[n for n,f in F.items() if f["today"]]
TYPED=[n for n,f in F.items() if any(c[1].endswith(".TYPE_2008") for c in f["cols"])]
NO3="the older type had a value 3, the most important job outside November. It is gone from 2008: such jobs are E, and code that looks for 3 finds nobody"
def parts(src):
    if src.startswith("@none"): return ("none",None,src[-1])
    if src=="@year": return ("year",None,None)
    if src=="@number": return ("number",None,None)
    if src[0]=="@": return tuple(src[1:].split("."))
    return ("copy",)+tuple(src.split("."))
SCHOOL=sorted({c[0].lower() for f in F.values() for c in f["cols"] if parts(c[1])[0] in("pria","fsp","igfsp")})          # columns made from the education tables
def years(f): return range(f["y0"],f["y1"]+1)
def runs(ys):
    o=[]
    for y in ys:
        if o and o[-1][1]==y-1: o[-1][1]=y
        else: o.append([y,y])
    return o
def inn(y,rs): return any(a<=y<=b for a,b in rs)
def fill(f,c): return [y for y in years(f) if inn(y,c[2])]
def void(f,c): return [y for y in years(f) if not inn(y,c[2]) and inn(y,c[3])]
def unknown(f,c): return [y for y in years(f) if not inn(y,c[2]) and not inn(y,c[3]) and not inn(y,f.get("own",{}).get(c[0],[]))]     # own: years in which today's file has the column itself
def text(c): return parts(c[1])[2]=="c" if parts(c[1])[0]=="none" else c[0] in("DISCO08_ALLE_INDK",)      # type of a column that is empty in all years of a stack
def aar(f): return any(c[0]=="AAR" for c in f["cols"])
def source(src):
    k,a,v=parts(src)
    if k=="none": return "nothing: the real column ends"
    if k=="year": return "year of the file, as text"
    if k=="number": return "year of the file, as a number"
    if k=="sum": return REG[a]+": "+v+"_ columns added up, without -9999"
    if a=="f": return "BEF."+v+" (of the family)" if v in OFBEF else "counted from BEF: "+v
    return {"copy":"","pria":"months of ","fsp":"8-digit code of ","igfsp":"8-digit code of ","pstill":"recoded from "}[k]+REG[a]+"."+v+(" (main job)" if a in("n","s") else "")
def show(ys): return " ".join("%d"%a if a==b else "%d-%d"%(a,b) for a,b in runs(ys))
with open(D+"/old_files.csv","w",newline="",encoding="utf-8") as fh:
    w=csv.writer(fh); w.writerow("older_file view_or_stack first_year last_year made_from one_row_per all_columns_of_the_source_too mark basis evidence address".split())
    for n,f in F.items():
        used=sorted({REG[parts(c[1])[1]] for c in f["cols"] if parts(c[1])[1]}|{REG[f["base"]]}|({f["early"][1]} if "early" in f else set()))
        w.writerow([n,f["view"],f["y0"],f["y1"]," ".join(used),f["rows"] or "as today","yes" if f["all"] else "no",*f["sure"],f["ev"],f["url"]])
with open(D+"/old_columns.csv","w",newline="",encoding="utf-8") as fh:
    w=csv.writer(fh); w.writerow("older_file older_column source years_filled years_known_to_be_empty years_left_out mark basis evidence address".split())
    for n,f in F.items():
        for c in f["cols"]: w.writerow([n,c[0],source(c[1]),show(fill(f,c)),show(void(f,c)),show(unknown(f,c)),*c[4],c[5],c[6]])
with open(D+"/psoc_to_pstill.csv","w",newline="",encoding="utf-8") as fh:
    w=csv.writer(fh); w.writerow(["PSOC_STATUS_KODE","PSTILL","title or reason"]); w.writerows(PST)
HEAD="""Datamark's files under the names older code reads. old_columns.csv says for every column where it comes from, and whether that is
documented by Statistics Denmark or guessed, and from what. Nothing is drawn: every value is copied, recoded or counted.
Made by make_old_names.py (in the repository of Datamark): do not change this file by hand.
None of the older file names is on Statistics Denmark's list of registers today. Use this to run old code here; write new code on today's names.
Write to a folder of your own, never into Datamark's.
No file is made for a year before 2008. A column that cannot be filled in a year is left out and named in the log; it is there but empty
only where the real one is known to end (C_STATUS, C_TYPE and ARBGNR after 2007, DISCOALLE_INDK after 2009, and columns that DST's list ends before 2008)."""
def need(f):
    o={}
    for c in f["cols"]:
        k,a,v=parts(c[1])
        if a and a!=f["base"]: o.setdefault(a,[]); (v in o[a]) or o[a].append(v)
    if "s" in o: o.setdefault("n",[])
    return dict(sorted(o.items(),key=lambda t:t[0]=="s"))
def test(ys,f,form):
    if len(ys)==len(years(f)): return ""
    return form(runs(ys))
# =================================================================== Stata
def stata():
    o=["* datamark_old_names.do (Stata 14 or later, no user-written command)"]+["* "+l for l in HEAD.split("\n")]
    names=[n for n in F if n not in TODAY]
    o+=f'''*
*   do datamark_old_names.do "<folder with bef2008.dta ...>" "<folder to write to>" "<files>" "<first>" "<last>" "<shape>" "<columns>" "<date BEF>" "<education tables>" "<view>" "<months>" "<empty columns>"
*   do datamark_old_names.do "C:/datamark/stata" "C:/datamark/old" "indh indk uddany" 2009 2013
* files      any of: {" ".join(names[:12])}
*            {" ".join(names[12:22])}
*            {" ".join(names[22:])}
*            and today's files with older column names added: {" ".join(TODAY)}
* first last years in the names of Datamark's files; empty = the years in old_files.csv
* shape      year = indh2009.dta (default); stack = one file under the name of the papers' view (indhv, personer, famv), with <name>sourceyear, or
*            with aar as text where the view has aar; both
* columns    plain (default), or year: every column but pnr, recnum, lbnr and the *_id gets the year at its end (loenmv2009), as some deliveries have it; a name
*            that would be longer than 32 letters stays as it is
* date BEF   file: the year of the file of BEF (31 December). jan1: the file of 2009 is made from bef2008.dta, which is 1 January 2009.
*            For {" ".join(JAN)} only; bef then begins with 2008, and 2026, from bef2025, is made when you ask for it. Default: jan1 for {" and ".join(JAN0)}, file for the others. andersen2024restat 0c_Familydata.sas:858-864,
*            crawley2023 and faccini2026 join FAM of year t+1 to the income of year t, and DST's list dates the last FAIN and FAFA, 2007, 31/12/2006
* education  folder with audd_klassifikation.dta and udd_klassifikation.dta (the education tables of 1.1); without it {", ".join(SCHOOL)} are left out
* view       upd, upd01 or upd02: the stack of one of today's files is called idapupd01v and its year column idapupd01sourceyear, as the updated
*            views of older projects; it then also has the columns that ended before 2008 (datamark_stack.do has the same names without them)
* months     number (default) or text: hfpria, almpria and ekpria as text without leading zeros, for code that turns them into numbers itself
* empty      columns to add, empty, to the files asked for: for code that only drops them by name ("cprtype cprtjek version bop_rfra bop_ajour").
*            Datamark does not have them and does not know what is in them. With this option any other yearly file of today (kraf, lmdb ...) can be named too
version 14
args in out files first last shape names befdate edu view months empty
if "`shape'" == "" local shape year
if "`names'" == "" local names plain
if "`months'" == "" local months number
local empty = lower("`empty'")
if !inlist("`shape'", "year", "stack", "both") | !inlist("`names'", "plain", "year") | !inlist("`befdate'", "", "file", "jan1") {{
    display as error "shape: year, stack or both; columns: plain or year; date BEF: file or jan1"
    exit 198
}}
if !inlist("`view'", "", "upd", "upd01", "upd02") | !inlist("`months'", "number", "text") {{
    display as error "view: upd, upd01 or upd02; months: number or text"
    exit 198
}}
local here `"`c(pwd)'"'                      // the same folder can be written in several ways (a slash at the end, a relative path): compare where they lead
foreach d in in out {{
    capture quietly cd `"``d''"'
    if _rc {{
        display as error `"there is no folder ``d''"'
        exit 601
    }}
    local at_`d' `"`c(pwd)'"'
    quietly cd `"`here'"'
}}
if lower(`"`at_in'"') == lower(`"`at_out'"') {{
    display as error "write to a folder of your own: some of the files have the names of Datamark's own"
    exit 198
}}
global DM_in `"`in'"'
global DM_edu `"`edu'"'
global DM_months `months'

capture program drop dm_family
program dm_family          // one row per family of BEF, with its children counted by age
    args y
    quietly use pnr familie_id familie_type plads alder antpersf antboernf kom using "$DM_in/bef`y'.dta", clear
    quietly generate byte kid = plads == 3
    quietly bysort familie_id: egen aldaeldst = max(cond(kid, alder, .))
    quietly by familie_id: egen aldyngst = min(cond(kid, alder, .))
    quietly by familie_id: egen old17 = max(cond(kid & alder < 18, alder, .))
    quietly by familie_id: egen young17 = min(cond(kid & alder < 18, alder, .))
    quietly by familie_id: egen kids17 = total(kid & alder < 18)
    quietly by familie_id: egen pers17 = total(!kid | alder < 18)
    local sum 0
    forvalues k = 0/24 {{
        local kk = string(`k', "%02.0f")
        quietly by familie_id: egen antb`kk' = total(kid & alder == `k')
        local sum `sum' + antb`kk'
    }}
    assert antboernf == `sum'            // the count by age is DST's own number of children
    tempfile partner
    preserve
    quietly keep if plads == 2
    keep familie_id pnr
    rename pnr papnr
    quietly save `"`partner'"'
    restore
    quietly keep if plads == 1
    rename pnr hovedperson
    isid familie_id
    quietly merge 1:1 familie_id using `"`partner'"', assert(master match) nogenerate
    drop plads alder kid
    sort familie_id
end

capture program drop dm_mainjob
program dm_mainjob         // one row per person: the main job of IDAN (types H, A, S, M)
    args y
    quietly use "$DM_in/idan`y'.dta" if inlist(type_2008, "H", "A", "S", "M"), clear
    quietly merge m:1 pnr using "$DM_in/idap`y'.dta", keepusing(psoc_status_kode) keep(match) nogenerate
    * DST: nobody is in more than one of H, A, S and M in a year. In Datamark about 600 of 100,000 people have H and S; the row that fits the primary status stays
    quietly generate byte wrong = (type_2008 != "H") != inlist(psoc_status_kode, 110, 112, 120)
    quietly bysort pnr (wrong lbnr type_2008): keep if _n == 1
    drop wrong psoc_status_kode
end

capture program drop dm_left
program dm_left            // brings columns of another file to the rows in memory, with a prefix
    args key file prefix vars
    tempfile t
    preserve
    quietly use `"`file'"', clear
    local have
    foreach v of local vars {{
        capture confirm variable `v', exact
        if !_rc local have `have' `v'
    }}
    keep `key' `have'
    foreach v of local have {{
        rename `v' `prefix'`v'
    }}
    quietly save `"`t'"'
    restore
    quietly merge m:1 `key' using `"`t'"', keep(master match) nogenerate
end

capture program drop dm_today
program dm_today           // a file of today that has no older names, copied as it is
    args file src
    quietly use "$DM_in/`file'`src'.dta", clear
end

capture program drop dm_text
program dm_text            // months as text, a missing value as an empty text
    args v
    if "$DM_months" == "text" {{
        quietly tostring `v', replace
        quietly replace `v' = "" if `v' == "."
    }}
end

capture program drop dm_void
program dm_void            // a column that is empty because the real one ended: c text, n number
    args type v
    if "`type'" == "c" | ("$DM_months" == "text" & inlist("`v'", {", ".join('"%s"'%x.lower() for x in MONTHS)})) quietly generate str1 `v' = ""
    else quietly generate byte `v' = .
end

capture program drop dm_table
program dm_table           // months or 8-digit code from an education table: dm_table <column with the code> <new column> <table> <column of the table>
    args code new table what
    tempfile t
    preserve
    quietly use "$DM_edu/`table'_klassifikation.dta", clear
    if "`what'" == "AFSP1E" {{                // seven codes younger than the table have a code set by hand: no official 8-digit code
        quietly replace AFSP1E = "" if MARK == 1
    }}
    keep `=upper("`table'")' `what'
    order `=upper("`table'")' `what'
    rename (*) (dm_code `new')
    quietly destring `new', replace
    quietly save `"`t'"'
    restore
    quietly generate dm_code = `code'
    quietly merge m:1 dm_code using `"`t'"', keep(master match) nogenerate
    drop dm_code
end
'''.split("\n")
    for n,f in F.items():
        b=f["base"]; P=lambda a: f'"$DM_in/{REG[a].lower()}`src\'.dta"'
        o+=[f"capture program drop dm_{n.replace('_udd','x_udd')}",f"program dm_{n.replace('_udd','x_udd')}","    args y src"]
        if "early" in f: o.append(f'    local reg = cond(`y\' <= {f["early"][0]}, "{f["early"][1].lower()}", "{REG[b].lower()}")')
        o.append("    dm_family `src'" if b=="f" else "    quietly use \"$DM_in/`reg'`src'.dta\", clear" if "early" in f else f"    quietly use {P(b)}, clear")
        if f["all"]: o+=["    quietly ds","    global DM_got `r(varlist)'"]
        else: o.append("    global DM_got")
        if b=="d": o.append("    quietly keep if year(doddato) <= `y'")
        nd=need(f)
        if nd or any(parts(c[1])[0] in("pria","fsp","igfsp") for c in f["cols"]): o.append("    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end"); back=1
        else: back=0
        for a in ("f","n"):
            if a in nd: o+=[f"    tempfile {REG[a].lower()}",  "    preserve",f"    dm_{'family' if a=='f' else 'mainjob'} `src'",f"    quietly save `\"`{REG[a].lower()}'\"'","    restore"]
        for a,vs in nd.items():
            key={"f":"familie_id","m":"recnum","s":"jn_lbnr"}.get(a,"pnr"); file={"f":'"`bef\'"',"n":'"`idan\'"'}.get(a,P(a)); vv=" ".join(v.lower() for v in vs)
            if a=="n" and "s" in nd and "lbnr" not in vv.split(): vv+=" lbnr"
            if a=="s1": o+=["    if `y' <= 2023 {",f'        dm_left lbnr {P("s1")} js1_ "{vv}"',"    }"]
            elif a=="s": o+=["    if `y' <= 2023 {","        rename jn_lbnr lbnr",f'        dm_left lbnr {P("s")} js_ "{vv}"',"        rename lbnr jn_lbnr","    }"]
            else: o.append(f'    dm_left {key} {file} j{a}_ "{vv}"')
        for c in f["cols"]:
            k,a,v=parts(c[1]); new="FOED_DAG" if (n=="grund" and c[0]=="FOED_DAG") else c[0].lower()
            ys=fill(f,c)
            if k=="none" or not ys: continue
            col=v.lower() if a==b else f"j{a}_{(v or '').lower()}"
            t=[]; tst=test(ys,f,lambda rs:" | ".join(f"inrange(`y', {x}, {y})" for x,y in rs)); 
            if k in("pria","fsp","igfsp"): tst=("("+tst+") & " if tst else "")+'`"$DM_edu"\' != ""'
            if k=="sum":
                t=[f"quietly generate double {new} = 0"]
                for (x,y),l in SUMS[v]: t+=[f"if inrange(`y', {x}, {y}) foreach v in {' '.join(l).lower()} {{",f"    quietly replace {new} = {new} + `v' if `v' > 0 & !missing(`v')","}"]
            if k=="year": t=[f'quietly generate str4 {new} = "`y\'"']
            elif k=="number": t=[f"quietly generate int {new} = `y'"]
            elif k=="copy": t=[] if col==new else [f"quietly clonevar {new} = {col}"]
            elif k=="pria": t=[f"dm_table {col} {new} audd PRIA_2015",f"if `y' <= 2011 quietly replace {new} = {new} - 12 if {new} > 0 & !missing({new})"]
            elif k=="fsp": t=[f"dm_table {col} {new} audd AFSP1E"]
            elif k=="igfsp": t=[f"dm_table {col} {new} udd FSP1E"]
            elif k=="pstill": t=[f"quietly recode {col} "+" ".join(f"({x}={y})" for x,y,_ in PST[:14])+" ///","    "+" ".join(f"({x}={y})" for x,y,_ in PST[14:])+f" (nonmissing=.), generate({new})"]
            if k=="pria" and c[0] in MONTHS: t.append(f"dm_text {new}")
            if new!=v.lower() if a==b and k=="copy" else True: t+=[f"label variable {new} \"{source(c[1])}\""]
            t.append(f"global DM_got $DM_got {new}")
            if tst: o+=["    if "+tst+" {"]+["        "+x for x in t]+["    }"]
            else: o+=["    "+x for x in t]
        if n in("ftdb_father","ftdb_mother"): o.append('    quietly drop if %s == ""'%{"ftdb_father":"pnrf","ftdb_mother":"pnrm"}[n])
        if back: o.append("    sort dm_row")
        o+=["    local got $DM_got","    local got : list uniq got","    keep `got'","    order `got'","end",""]
    o.append("* years, names of the stacks, columns known to be empty (type:name:first:last) and columns nobody can fill (name:first:last)")
    for n,f in F.items():
        vo=[]; un=[]
        for c in f["cols"]:
            nm=c[0].lower()
            for x,y in runs(void(f,c)): vo.append(f"{'c' if text(c) else 'n'}:{nm}:{x}:{y}")
            u=unknown(f,c)
            if parts(c[1])[0]!="copy" or c[1].split(".")[1]!=c[0] or f["all"]:
                for x,y in runs(u): un.append(f"{nm}:{x}:{y}")
        o+=[f"local y0_{n} {f['y0']}",f"local y1_{n} {f['y1']}",f"local view_{n} {f['view'] or n}",f"local aar_{n} {int(aar(f))}",f"local void_{n} {' '.join(vo)}",f"local none_{n} {' '.join(un)}"]
    o+=f'''local all {" ".join(F)}
local today {" ".join(TODAY)}
local asked `"`files'"'
if "`files'" == "" local files `all'
if `"`edu'"' != "" {{
    foreach t in audd udd {{
        capture confirm file `"`edu'/`t'_klassifikation.dta"'
        if _rc {{
            display as error `"`t'_klassifikation.dta is not in `edu'"'
            exit 601
        }}
    }}
}}
foreach f of local files {{
    if !`: list f in all' {{
        if "`empty'" == "" {{
            display as error "`f': not one of `all'"
            exit 198
        }}
        local y0_`f' 2007
        local y1_`f' 2025
        local aar_`f' 0
        local today `today' `f'
    }}
    local stem `f'
    if "`view'" != "" & `: list f in today' local stem `f'`view'
    if "`view'" != "" & !`: list f in today' display as text "`f': has its own name, the view `view' is not used"
    local stack = cond(`: list f in today', "`stem'v", "`view_`f''")
    local one = inlist("`f'", {", ".join('"%s"'%x for x in sorted(ONE))})          // one file for all years
    local a = cond("`first'" == "" | `one', `y0_`f'', max(real("0`first'"), `y0_`f''))
    local z = cond("`last'" == "" | `one', `y1_`f'', real("0`last'"))
    if "`first'" != "" & real("0`first'") < `a' & !`one' display as text "`f': begins with `a'; no earlier year is made"
    if `z' > `y1_`f'' display as text "`f': no evidence that this file goes past `y1_`f''; made because you asked for it"
    local jan = ("`befdate'" == "jan1" & inlist("`f'", {", ".join('"%s"'%x for x in JAN)})) | ("`befdate'" == "" & inlist("`f'", {", ".join('"%s"'%x for x in JAN0)}))
    if inlist("`f'", {", ".join('"%s"'%x for x in TYPED)}) display as text "`f': {NO3}"
    if inlist("`f'", {", ".join('"%s"'%x for x in JAN)}) display as text "`f': the year is that of " cond(`jan', "1 January: `f'2009 is made from bef2008", "31 December: `f'2009 is made from bef2009")
    if `"`edu'"' == "" {{                        // without the education tables their columns are left out of a stack too, and not shown empty
        local keep
        foreach e of local void_`f' {{
            tokenize "`e'", parse(":")
            if inlist("`3'", {", ".join('"%s"'%x for x in SCHOOL)}) display as text "`f': no `3', because no folder with the education tables was named"
            else local keep `keep' `e'
        }}
        local void_`f' `keep'
    }}
    local rows 0
    local done
    local drop
    foreach u of local none_`f' {{
        tokenize "`u'", parse(":")
        if `3' <= `z' & `5' >= `a' {{
            local drop `drop' `1'
            display as text "`f': no `1' in `3' to `5': Datamark cannot fill it"
        }}
    }}
    forvalues y = `a'/`z' {{
        local src = `y' - `jan'
        if "`f'" == "dode" local src 2025
        if `: list f in all' capture noisily dm_`=cond("`f'" == "_udd", "x_udd", "`f'")' `y' `src'
        else                 capture noisily dm_today `f' `src'
        if _rc == 601 {{
            display as text "`f'`y': a file it is made from is not in the folder, skipped"
            continue
        }}
        if _rc exit _rc
        if `aar_`f'' {{                          // views show their empty columns in every year
            foreach e of local void_`f' {{
                tokenize "`e'", parse(":")
                if inrange(`y', `5', `7') dm_void `1' `3'
            }}
        }}
        foreach e of local empty {{
            capture confirm new variable `e'
            if _rc display as text "`f'`y': `e' is in the file, so it is not emptied"
            else   quietly generate str1 `e' = ""
        }}
        quietly compress
        if `one' {{
            quietly save `"`out'/`stack'.dta"', replace
            display as text "`stack'.dta: " as result _N as text " rows, " as result c(k) as text " variables"
            local made `made' `f'
            continue
        }}
        local rows = `rows' + _N
        local made `made' `f'
        if "`shape'" != "year" {{
            tempfile s`y'
            preserve
            if !`aar_`f'' quietly generate int `stem'sourceyear = `y'
            quietly save `"`s`y''"'
            restore
            local done `done' `y'
        }}
        if "`shape'" != "stack" {{
            if "`names'" == "year" {{
                foreach v of varlist _all {{
                    if inlist(lower("`v'"), "pnr", "recnum", "lbnr") | substr(lower("`v'"), -3, 3) == "_id" continue
                    if strlen("`v'`y'") > 32 display as text "`f'`y': `v' keeps its name, because with the year it has more than the 32 letters Stata allows"
                    else rename `v' `v'`y'
                }}
            }}
            quietly save `"`out'/`f'`y'.dta"', replace
            display as text "`f'`y'.dta: " as result _N as text " rows, " as result c(k) as text " variables"
        }}
    }}
    if "`done'" != "" {{
        gettoken one more : done
        quietly use `"`s`one''"', clear
        foreach y of local more {{
            quietly append using `"`s`y''"'
        }}
        assert _N == `rows'
        foreach v of local drop {{                 // filled in some of the years only: out, so that no year looks empty by our doing
            capture confirm variable `v', exact    // exact: a shorter name must not take a longer one with it
            if !_rc drop `v'
        }}
        foreach e of local void_`f' {{
            tokenize "`e'", parse(":")
            capture confirm variable `3', exact
            if _rc & `5' <= `z' & `7' >= `a' & !`: list 3 in drop' dm_void `1' `3'
        }}
        quietly compress
        quietly save `"`out'/`stack'.dta"', replace
        display as text "`stack'.dta: " as result _N as text " rows, " as result c(k) as text " variables, files `done'"
    }}
}}
local none : list files - made
if "`none'" != "" & (`"`asked'"' != "" | "`made'" == "") {{
    display as error "nothing was made for `none'. A file of that name in the folder is an older one"
    exit 601
}}'''.split("\n")
    return "\n".join(o)+"\n"
open(D+"/datamark_old_names.do","w",encoding="utf-8").write(stata())

# =================================================================== R
def rlang():
    o=["# datamark_old_names.R: "+HEAD.split("\n")[0]]+["# "+l for l in HEAD.split("\n")[1:]]
    o+=f'''#   source("datamark_old_names.R")
#   indh <- datamark_old("<folder with bef2008.dta ...>", "indh", 2009:2013, education = "<folder with audd_klassifikation.dta>")
#   all years in one table with the year column of the papers' view (indhsourceyear, or aar as text). Needs data.table and haven.
#   one_year = TRUE gives a list of tables, one per year, without that column. bef_date = "jan1", view = "upd01", months = "text" and
#   empty = c("cprtype", "cprtjek"): as the options of the Stata version, explained there. columns = "year" (loenmv2009) needs one_year = TRUE.
# files: {" ".join(F)}
datamark_old <- function(folder, file, years = NULL, education = NULL, bef_date = NULL, one_year = FALSE,
                         columns = c("plain", "year"), view = c("", "upd", "upd01", "upd02"), months = c("number", "text"), empty = NULL) {{
  columns <- match.arg(columns); view <- match.arg(view); months <- match.arg(months); empty <- tolower(empty)
  if (columns == "year" && !one_year) stop('columns = "year" needs one_year = TRUE')
  if (!is.null(education) && !file.exists(file.path(education, "audd_klassifikation.dta"))) stop("audd_klassifikation.dta is not in ", education)
  if (is.null(bef_date)) bef_date <- if (file %in% c({", ".join('"%s"'%x for x in JAN0)})) "jan1" else "file"
  stopifnot(bef_date %in% c("file", "jan1"))
  rd <- function(reg, y, vars = NULL) {{
    d <- data.table::as.data.table(haven::zap_formats(haven::zap_label(haven::read_dta(file.path(folder, paste0(reg, y, ".dta"))))))
    if (is.null(vars)) d else d[, intersect(vars, names(d)), with = FALSE]
  }}
  left <- function(x, y, by, by_y = by) {{ i <- match(x[[by]], y[[by_y]]); y[i] }}
  table_ <- function(code, table, what) {{                         # a column of an education table, by code
    e <- haven::read_dta(file.path(education, paste0(table, "_klassifikation.dta"))); v <- as.numeric(e[[what]]); if (what == "AFSP1E") v[as.numeric(e$MARK) %in% 1] <- NA; v[match(code, e[[toupper(table)]])] }}
  schooling <- function(code, y) {{ m <- table_(code, "audd", "PRIA_2015"); if (y <= 2011) ifelse(!is.na(m) & m > 0, m - 12, m) else m }}
  as_asked <- function(m) if (months == "text") ifelse(is.na(m), "", as.character(m)) else m
  pstill <- function(x) c({", ".join(str(b) for a,b,_ in PST)})[match(x, c({", ".join(str(a) for a,b,_ in PST)}))]
  add_up <- function(d, columns) rowSums(sapply(columns, function(v) pmax(as.numeric(d[[v]]), 0, na.rm = TRUE)))          # without -9999, not asked
  family <- function(y) {{                                         # one row per family of BEF, children counted by age
    b <- rd("bef", y, c("pnr", "familie_id", "familie_type", "plads", "alder", "antpersf", "antboernf", "kom"))
    h <- b[b$plads == 1]; p <- b[b$plads == 2]; k <- b[b$plads == 3]; stopifnot(!anyDuplicated(h$familie_id), !anyDuplicated(p$familie_id))
    f <- data.table::data.table(familie_id = h$familie_id, familie_type = h$familie_type, antpersf = h$antpersf, antboernf = h$antboernf, kom = h$kom,
                                hovedperson = h$pnr, papnr = p$pnr[match(h$familie_id, p$familie_id)])
    f$papnr[is.na(f$papnr)] <- ""
    by_age <- function(z, fun) {{ if (!nrow(z)) return(rep(NA_real_, nrow(f))); a <- tapply(z$alder, z$familie_id, fun); as.numeric(a[match(f$familie_id, as.numeric(names(a)))]) }}
    n0 <- function(x) ifelse(is.na(x), 0, x)
    y17 <- k[k$alder < 18]
    f$aldaeldst <- by_age(k, max); f$aldyngst <- by_age(k, min); f$old17 <- by_age(y17, max); f$young17 <- by_age(y17, min)
    f$kids17 <- n0(by_age(y17, length)); f$pers17 <- 1 + (f$papnr != "") + f$kids17
    for (a in 0:24) f[[sprintf("antb%02d", a)]] <- n0(by_age(k[k$alder == a], length))
    f <- f[order(f$familie_id)]
    stopifnot(rowSums(as.data.frame(f)[, sprintf("antb%02d", 0:24)]) == f$antboernf)
    f
  }}
  mainjob <- function(y) {{                                        # one row per person: types H, A, S, M; of two, the one that fits the primary status
    n <- rd("idan", y); n <- n[n$type_2008 %in% c("H", "A", "S", "M")]; p <- rd("idap", y, c("pnr", "psoc_status_kode"))
    wrong <- (n$type_2008 != "H") != (p$psoc_status_kode[match(n$pnr, p$pnr)] %in% c(110, 112, 120))
    n <- n[order(n$pnr, wrong, n$lbnr, n$type_2008)]; n[!duplicated(n$pnr)]
  }}
  make <- list()'''.split("\n")
    for n,f in F.items():
        b=f["base"]; o.append(f'  make[["{n}"]] <- function(y, src) {{')
        o.append("    x <- family(src)" if b=="f" else f'    x <- rd(if (y <= {f["early"][0]}) "{f["early"][1].lower()}" else "{REG[b].lower()}", src)' if "early" in f else f'    x <- rd("{REG[b].lower()}", src)')
        if b=="d": o.append('    x <- x[as.integer(format(x$doddato, "%Y")) <= y]')
        nd=need(f)
        for a in nd:
            v="j"+a
            if a=="f": o.append(f"    {v} <- left(x, family(src), \"familie_id\")")
            elif a=="n": o.append(f"    {v} <- left(x, mainjob(src), \"pnr\")")
            elif a in("s","s1"): o.append(f'    {v} <- if (y <= 2023) left({"jn" if a=="s" else "x"}, rd("idas", src), "lbnr") else list()')
            else: o.append(f'    {v} <- left(x, rd("{REG[a].lower()}", src), "{"recnum" if a=="m" else "pnr"}")')
        o.append("    o <- "+("data.table::copy(x)" if f["all"] else "data.table::data.table(.n = seq_len(nrow(x)))"))
        for c in f["cols"]:
            k,a,v=parts(c[1]); new="FOED_DAG" if (n=="grund" and c[0]=="FOED_DAG") else c[0].lower(); ys=fill(f,c)
            if k=="none" or not ys: continue
            src=("x" if a==b else f"j{a}")+f"$"+(v or "").lower()
            e={"year":"as.character(y)","number":"as.integer(y)","copy":src,"pria":f"as_asked(schooling({src}, y))" if c[0] in MONTHS else f"schooling({src}, y)","fsp":f'table_({src}, "audd", "AFSP1E")',"igfsp":f'table_({src}, "udd", "FSP1E")',"pstill":f"pstill({src})","sum":"add_up(x, "+" else ".join((f"if (y >= {p} && y <= {q}) " if len(SUMS[v])>1 else "")+"c("+", ".join('"%s"'%z.lower() for z in l)+")" for (p,q),l in SUMS[v])+")" if k=="sum" else ""}[k]
            if a in nd and k=="copy" and v in("PAPNR","HOVEDPERSON","CVRNR","LBNR","TYPE_2008","IGINSTNR","AEGTE_ID","PNR","C_PATTYPE","C_ADIAG"): e=f'(function(z) ifelse(is.na(z), "", z))({src})'
            tst=test(ys,f,lambda rs:" || ".join(f"(y >= {p} && y <= {q})" for p,q in rs))
            if k in("pria","fsp","igfsp"): tst=("("+tst+") && " if tst else "")+"!is.null(education)"
            o.append("    "+(f"if ({tst}) " if tst else "")+f"o${new} <- {e}")
        if not f["all"]: o.append("    o$.n <- NULL")
        if n=="ftdb_father": o.append('    o <- o[o$pnrf != ""]')
        if n=="ftdb_mother": o.append('    o <- o[o$pnrm != ""]')
        o+=["    o","  }"]
    o.append("  first_last <- list("+", ".join(f'"{n}" = c({f["y0"]}, {f["y1"]})' for n,f in F.items())+")")
    o.append("  has_aar <- c("+", ".join(f'"{n}"' for n,f in F.items() if aar(f))+")")
    o.append("  one_file <- c("+", ".join(f'"{n}"' for n in sorted(ONE))+")")
    vo=[];un=[]
    for n,f in F.items():
        for c in f["cols"]:
            nm=c[0].lower()
            for x,y in runs(void(f,c)): vo.append((n,nm,"c" if text(c) else "n",x,y))
            if parts(c[1])[0]!="copy" or c[1].split(".")[1]!=c[0] or f["all"]:
                for x,y in runs(unknown(f,c)): un.append((n,nm,"",x,y))
    for nm,t in (("void",vo),("none",un)):
        o.append(f"  {nm} <- utils::read.table(header = TRUE, stringsAsFactors = FALSE, text = \"file col type a b"); o+=["    "+" ".join(str(z) if z!="" else "-" for z in r) for r in t]; o[-1]+='")'
    o+=f'''  if (is.null(education)) {{                                          # without the education tables their columns are left out of a stack too, and not shown empty
    gone <- void$file == file & void$col %in% c({", ".join('"%s"'%x for x in SCHOOL)})
    if (any(gone)) message(file, ": no ", paste(unique(void$col[gone]), collapse = " "), ", because no folder with the education tables was named")
    void <- void[!gone, ]
  }}
  today <- file %in% c({", ".join('"%s"'%x for x in TODAY)})
  if (!file %in% names(make)) {{
    if (!length(empty)) stop(file, ": not one of ", paste(names(make), collapse = " "))
    today <- TRUE; make[[file]] <- function(y, src) rd(file, src)
    on_disk <- as.integer(substr(list.files(folder, paste0("^", file, "[0-9]{{4}}[.]dta$")), nchar(file) + 1, nchar(file) + 4))
    if (!length(on_disk)) stop(file, ": no such file in ", folder)
    first_last[[file]] <- range(on_disk)                                                     # a file of today without older names, as it is
  }}
  void_of <- function(y) void[void$file == file & void$a <= max(y) & void$b >= min(y), ]
  add_void <- function(d, v) {{                                     # columns that are empty because the real ones ended
    for (i in which(!v$col %in% names(d))) d[[v$col[i]]] <- rep(if (v$type[i] == "c" || (months == "text" && v$col[i] %in% c({", ".join('"%s"'%x.lower() for x in MONTHS)}))) "" else NA_real_, nrow(d))
    d
  }}
  add_empty <- function(d) {{ for (v in empty) if (v %in% names(d)) message(file, ": ", v, " is in the file, so it is not emptied") else d[[v]] <- rep("", nrow(d)); d }}
  span <- first_last[[file]]
  if (file %in% one_file) return(add_empty(make[[file]](span[1], if (file == "dode") 2025 else span[1])))
  jan <- as.integer(bef_date == "jan1" && file %in% c({", ".join('"%s"'%x for x in JAN)}))
  years <- if (is.null(years)) max(span[1], 2007 + jan):span[2] else {{                          # BEF begins with bef2007
    if (any(years < span[1])) message(file, ": begins with ", span[1], "; no earlier year is made")
    sort(unique(years[years >= span[1]])) }}
  if (!length(years)) stop(file, ": none of these years can be made")
  if (max(years) > span[2]) message(file, ": no evidence that this file goes past ", span[2], "; made because you asked for it")
  if (file %in% c({", ".join('"%s"'%x for x in TYPED)})) message(file, ": {NO3}")
  out <- lapply(years, function(y) {{ d <- make[[file]](y, y - jan); if (file %in% has_aar) d <- add_void(d, void_of(y)); add_empty(d) }}); names(out) <- years
  n <- none[none$file == file & none$a <= max(years) & none$b >= min(years), ]
  if (nrow(n)) message(file, ": left out, because Datamark cannot fill every year: ", paste0(n$col, " (", n$a, "-", n$b, ")", collapse = ", "))
  if (one_year && columns == "year") for (y in names(out)) {{ v <- names(out[[y]]); k <- !tolower(v) %in% c("pnr", "recnum", "lbnr") & !grepl("_id$", tolower(v)) & nchar(paste0(v, y)) <= 32; names(out[[y]])[k] <- paste0(v[k], y) }}
  if (one_year) return(out)
  if (view != "" && !today) message(file, ": has its own name, the view ", view, " is not used")
  if (!file %in% has_aar) for (y in names(out)) out[[y]][[paste0(file, if (today) view, "sourceyear")]] <- as.integer(y)
  out <- data.table::rbindlist(out, use.names = TRUE, fill = TRUE)
  for (v in names(out)) if (is.character(out[[v]])) data.table::set(out, which(is.na(out[[v]])), v, "")      # a missing text is an empty one, as in Stata
  for (v in intersect(n$col, names(out))) out[[v]] <- NULL
  v <- void_of(years)
  out <- add_void(out, v[!v$col %in% n$col, ])
  out[]
}}'''.split("\n")
    return "\n".join(o)+"\n"
open(D+"/datamark_old_names.R","w",encoding="utf-8").write(rlang())
# =================================================================== SAS
def sas():
    o=["/* datamark_old_names.sas: "+HEAD.split("\n")[0]]+["   "+l for l in HEAD.split("\n")[1:]]
    o+=f'''   NOT RUN IN SAS: there is no SAS here. It is made from the same table as the Stata and R versions, which were run and agree.
   Run datamark_import.sas first (it fills the library raw). Then fill in the lines below and submit.
     %old_file(indh, 2009, 2013);            one table per year, old.indh2009 ..., and the stack old.indhv with indhsourceyear
     %old_file(personer, 2008, 2018);        the stack old.personer, with aar as text
     %old_file(ftdb_father, 2025, 2025);     one table
     %old_file(idap, 2008, 2012, view=upd01);          the stack old.idapupd01v with idapupd01sourceyear, as the updated views of older projects
     %old_file(bef, 2010, 2011, empty=CPRTYPE CPRTJEK);   empty text columns for code that only drops them by name; Datamark does not have them.
                                             With this option any other yearly file of today (kraf, lmdb ...) can be named too
   Files: {" ".join(F)}
   What datamark_import.sas declares as text stays text here, also under an older name: KOM and REG (BKOM, KOMNR) and PSOC_STATUS_KODE (JOB_P_SOCIO_KODE).
   The Stata and R versions have numbers there, as Datamark's Stata files do. PSTILL is a number in all three. */
%let dm_edu = C:\\datamark\\education\\csv;    /* folder with audd_klassifikation.csv and udd_klassifikation.csv, the education tables */
%let dm_months = number;                     /* text: HFPRIA, ALMPRIA and EKPRIA as text without leading zeros */
libname old 'C:\\datamark\\old';              /* an existing, empty folder */
options mprint;

/* the education tables: code, months of 2015, 8-digit code */
data work.dm_audd;
  infile "&dm_edu\\audd_klassifikation.csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length AUDD 8 ATEXT ENGELSK $200 PRIA KOMP 8 HOVEDOMRAADE_DETALJERET FAGOMRAADE_UNDER UDDANNELSESTYPE_UNDER UDDANNELSESNIVEAU ISCED_P ISCED_F $8
    AFSP1E 8 AFSP4E $8 PRIA_2015 MARK 8;
  input AUDD ATEXT $ ENGELSK $ PRIA KOMP HOVEDOMRAADE_DETALJERET $ FAGOMRAADE_UNDER $ UDDANNELSESTYPE_UNDER $ UDDANNELSESNIVEAU $ ISCED_P $ ISCED_F $
    AFSP1E AFSP4E $ PRIA_2015 MARK;
  if MARK = 1 then AFSP1E = .;      /* seven codes younger than the table: no official 8-digit code */
  keep AUDD AFSP1E PRIA_2015;
run;
data work.dm_udd;
  infile "&dm_edu\\udd_klassifikation.csv" dsd dlm=',' firstobs=2 truncover lrecl=32767 encoding='utf-8' termstr=lf;
  length UDD 8 TEXT ENGELSK $200 PRIO 8 HOVEDOMRAADE_DETALJERET FAGOMRAADE_UNDER UDDANNELSESTYPE_UNDER UDDANNELSESNIVEAU ISCED_P ISCED_F $8
    OMR MINI TP L UNDERVISNINGSSPROG FSP1E 8;
  input UDD TEXT $ ENGELSK $ PRIO HOVEDOMRAADE_DETALJERET $ FAGOMRAADE_UNDER $ UDDANNELSESTYPE_UNDER $ UDDANNELSESNIVEAU $ ISCED_P $ ISCED_F $
    OMR MINI TP L UNDERVISNINGSSPROG FSP1E;
  keep UDD FSP1E;
run;

%macro dm_family(y);      /* one row per family of BEF, with its children counted by age */
proc sql;
  create table work.dm_family as select FAMILIE_ID,
    max(case when PLADS=1 then FAMILIE_TYPE end) as FAMILIE_TYPE, max(ANTPERSF) as ANTPERSF, max(ANTBOERNF) as ANTBOERNF,
    max(case when PLADS=1 then KOM else ' ' end) as KOM, max(case when PLADS=1 then PNR else ' ' end) as HOVEDPERSON, max(case when PLADS=2 then PNR else ' ' end) as PAPNR,
    max(case when PLADS=3 then ALDER end) as ALDAELDST, min(case when PLADS=3 then ALDER end) as ALDYNGST,
    max(case when PLADS=3 and ALDER<18 then ALDER end) as OLD17, min(case when PLADS=3 and ALDER<18 then ALDER end) as YOUNG17,
    sum(PLADS=3 and ALDER<18) as KIDS17, sum(PLADS ne 3 or ALDER<18) as PERS17
    %do k=0 %to 24; , sum(PLADS=3 and ALDER=&k) as ANTB%sysfunc(putn(&k,z2.)) %end;
  from raw.BEF&y.12 group by FAMILIE_ID;
quit;
%mend;

%macro dm_mainjob(y);     /* one row per person: types H, A, S, M; of two, the one that fits the primary status */
proc sql;
  create table work.dm_job as select n.*, ((n.TYPE_2008 ne 'H') ne (input(p.PSOC_STATUS_KODE, 8.) in (110,112,120))) as wrong
  from raw.IDAN&y as n inner join raw.IDAP&y as p on n.PNR=p.PNR where n.TYPE_2008 in ('H','A','S','M')
  order by n.PNR, wrong, n.LBNR, n.TYPE_2008;
quit;
data work.dm_job; set work.dm_job; by PNR; if first.PNR; drop wrong; run;
%mend;
'''.split("\n")
    tab=lambda a: {"f":"work.dm_family","n":"work.dm_job"}.get(a) or f"raw.{REG[a]}&src.{MONTH.get(REG[a],'')}"
    for n,f in F.items():
        b=f["base"]; nd=need(f)
        o+=[f"%macro old_{n}(y, src);"]
        if b=="f" or "f" in nd: o.append("%dm_family(&src);")
        if "n" in nd: o.append("%dm_mainjob(&src);")
        o+=["proc sql;",f"  create table old.{(f['view'] or n) if n in ONE else n+'&y'} as select "+(b+".*" if f["all"] else f"{b}.{ {'f':'FAMILIE_ID','g':'RECNUM','t0':'PNRB'}.get(b,'PNR')} as dm_key")]
        joins=[]
        for a in nd: joins.append(f"    %if &y <= 2023 %then %do; left join {tab(a)} as s1 on {b}.LBNR=s1.LBNR %end;" if a=="s1" else f"    left join {tab(a)} as {a} on "+{"f":f"{b}.FAMILIE_ID=f.FAMILIE_ID","s":"n.LBNR=s.LBNR","m":f"{b}.RECNUM=m.RECNUM"}.get(a,f"{b}.PNR={a}.PNR"))
        for i,c in enumerate(f["cols"]):
            k,a,v=parts(c[1]); ys=fill(f,c); vs=void(f,c)
            if aar(f) and vs:                   # the views show their empty columns in every year
                tst=test(vs,f,lambda rs:" or ".join(f"(&y >= {p} and &y <= {q})" for p,q in rs)); e=("' '" if text(c) else ".")+f" as {c[0]}"+(" length=8" if text(c) else "")
                o.append("    "+(f"%if {tst} %then %do; , {e} %end;" if tst else ", "+e))
            if k=="none" or not ys: continue
            if k=="year": e=f"put(&y, 4.) as AAR length=4"
            elif k=="number": e=f"&y as {c[0]}"
            elif n=="fam" and v=="KOM": e="%if &y=2016 %then %do; input(f.KOM, 8.) as KOM %end; %else %do; f.KOM as KOM %end;"
            elif k=="sum": e="("+" ".join((f"%if &y >= {p} and &y <= {q} %then %do; " if len(SUMS[v])>1 else "")+" + ".join(f"case when {a}.{z} > 0 then {a}.{z} else 0 end" for z in l)+(" %end;" if len(SUMS[v])>1 else "") for (p,q),l in SUMS[v])+f") as {c[0]}"
            elif k=="copy": e=f"{a}.{v} as {c[0]}"
            elif k=="pria":
                al=f"e{i}"; joins.append(f"    left join work.dm_audd as {al} on {a}.{v}={al}.AUDD"); m=f"case when &y <= 2011 and {al}.PRIA_2015 > 0 then {al}.PRIA_2015-12 else {al}.PRIA_2015 end"
                e=f"{m} as {c[0]}" if c[0] not in MONTHS else f"%if &dm_months=text %then %do; case when {al}.PRIA_2015 is missing then ' ' else put({m}, 3. -l) end as {c[0]} length=3 %end; %else %do; {m} as {c[0]} %end;"
            elif k=="fsp": al=f"e{i}"; joins.append(f"    left join work.dm_audd as {al} on {a}.{v}={al}.AUDD"); e=f"{al}.AFSP1E as {c[0]}"
            elif k=="igfsp": al=f"e{i}"; joins.append(f"    left join work.dm_udd as {al} on {a}.{v}={al}.UDD"); e=f"{al}.FSP1E as {c[0]}"
            elif k=="pstill": e=f"case input({a}.{v}, 8.) "+" ".join(f"when {x} then {y}" for x,y,_ in PST)+f" else . end as {c[0]}"
            tst=test(ys,f,lambda rs:" or ".join(f"(&y >= {p} and &y <= {q})" for p,q in rs))
            o.append("    "+(f"%if {tst} %then %do; , {e} %end;" if tst else ", "+e))
        o.append("  from "+("raw.DOD2025" if n=="dode" else f"%if &y <= {f['early'][0]} %then raw.{f['early'][1]}&src.; %else {tab(b)};" if "early" in f else tab(b))+f" as {b}"); o+=joins
        if n=="dode": o.append("  where year(d.DODDATO) <= &y")
        if n in("ftdb_father","ftdb_mother"): o.append("  where t.%s ne ' '"%{"ftdb_father":"FAR1","ftdb_mother":"MOR1"}[n])
        o[-1]+=";"
        if not f["all"]: o.append(f"  alter table old.{(f['view'] or n) if n in ONE else n+'&y'} drop dm_key;")
        o+=["quit;","%mend;",""]
    o+='''%macro old_empty(table, columns);      /* adds columns, empty, unless the table has them */
%local k c id new;
%let id=%sysfunc(open(&table)); %let new=;
%do k=1 %to %sysfunc(countw(&columns, %str( )));
  %let c=%scan(&columns, &k, %str( ));
  %if %sysfunc(varnum(&id, &c))=0 %then %let new=&new &c; %else %put NOTE: &table: &c is in the table, so it is not emptied.;
%end;
%let id=%sysfunc(close(&id));
%if %length(&new) %then %do; data &table; set &table; length &new $ 1; run; %end;
%mend;

%macro old_today(file, y);      /* a file of today that has no older names, copied as it is */
%local ds;
proc sql noprint;
  select strip(memname) into :ds trimmed from dictionary.tables where libname='RAW' and memtype='DATA' and prxmatch("/^%upcase(&file)&y(\\d\\d)?\\s*$/", memname);
quit;
data old.&file&y; set raw.&ds; run;
%mend;
'''.split("\n")
    def shown_empty(f):      # columns that are empty in every year asked for: the stack still shows them. The others are empty by themselves, where a year has no such column
        s=""
        for (y0,y1),kind in dict.fromkeys(((x,y),k) for c in f["cols"] if not fill(f,c) for x,y in runs(void(f,c)) for k in "nc"):
            v=" ".join(c[0] for c in f["cols"] if not fill(f,c) and runs(void(f,c))==[[y0,y1]] and text(c)==(kind=="c"))
            if v: s+=f" %if &first <= {y1} and &last >= {y0} %then %let {kind}v=&{kind}v {v};"
        for c in f["cols"]:
            if fill(f,c) and void(f,c):
                tst=" and ".join([f"not (&first <= {y} and &last >= {x})" for x,y in runs(fill(f,c))]+["("+" or ".join(f"(&first <= {y} and &last >= {x})" for x,y in runs(void(f,c)))+")"])
                for k in ("nc" if c[0] in MONTHS else "c" if c[0]=="DISCO08_ALLE_INDK" else "n"):
                    s+=f" %if {tst}{' and &dm_months=%s'%('text' if k=='c' else 'number') if c[0] in MONTHS else ''} %then %let {k}v=&{k}v {c[0]};"
        return s
    o+=["%macro old_file(file, first, last, jan, view=, empty=);","%local y stem name aar drop nv cv known updated one;","%if %length(&jan)=0 %then %let jan=%eval(%sysfunc(findw("+" ".join(JAN0)+", %lowcase(&file)))>0);   /* 1: the year of 1 January, the default for "+" and ".join(JAN0)+" */","%if &jan and %sysfunc(findw("+" ".join(JAN)+", %lowcase(&file)))=0 %then %do; %put WARNING: &file: only "+" ".join(JAN)+" can have the year of 1 January, so the years asked for are made from the files of the same years.; %let jan=0; %end;","%let file=%lowcase(&file); %let one=0; %let updated=&view; %let name=&file.v; %let stem=&file; %let known=0; %let aar=0; %let drop=; %let nv=; %let cv=;"]
    for n,f in F.items():
        un=[(c[0],x,y) for c in f["cols"] if f["all"] or parts(c[1])[0]!="copy" or c[1].split(".")[1]!=c[0] for x,y in runs(unknown(f,c))]
        o.append(f"%if &file=%str({n}) %then %do; %let known=1; %let name={f['view'] or n}; %let aar={int(aar(f))};"+(f" %let one={f['y0']};" if n in ONE else "")+(" %let stem=&file&updated; %let name=&stem.v;" if f["today"] else "")+"".join(f" %if &first <= {y} and &last >= {x} %then %let drop=&drop {c};" for c,x,y in un)+("" if aar(f) else shown_empty(f))+" %end;")
    o+=["%if &known=0 and %length(&empty)=0 %then %do; %put ERROR: &file is not a file of this program.; %return; %end;"]
    o+=[f"%if %sysfunc(findw({' '.join(TYPED)}, %lowcase(&file))) %then %put NOTE: &file: {NO3}.;"]
    o+=["%if &one=0 and &first > &last %then %do; %put ERROR: &file: the first year is after the last, so nothing is made.; %return; %end;","%if &one %then %do; %put NOTE: &file is one file for all years, and the years asked for are not used.; %old_&file(&one, &one); %if %length(&empty) %then %old_empty(old.&name, &empty); %end;","%else %do;",
        "  %do y=&first %to &last;","    %if &known %then %old_&file(&y, %eval(&y-&jan)); %else %old_today(&file, &y);","    %if %length(&empty) %then %old_empty(old.&file&y, &empty);","  %end;",
        "  data old.&name;","    %if &file=fam %then %do; length KOM $ 3; %end;      /* a number in the file of 2016, text in the others */",
        "    set %do y=&first %to &last; old.&file&y %if &file=fam and &y=2016 %then (rename=(KOM=dm_kom)); %end; %if &aar=0 %then indsname=dm_from;;",
        "    %if &file=fam and &first <= 2016 and &last >= 2016 %then %do; if dm_kom ne . then KOM = put(dm_kom, 3.); drop dm_kom; %end;",
        "    %if &aar=0 %then %do; &stem.sourceyear = input(substr(dm_from, length(dm_from)-3), 4.); %end;",
        "    %if %length(&nv) %then %do; length &nv 8; %end; %if %length(&cv) %then %do; length &cv $ 8; %end;      /* columns the real file has in earlier years only: empty */","    %if %length(&drop) %then %do; drop &drop; %put NOTE: &file: left out of the stack, because Datamark cannot fill every year: &drop; %end;","  run;","%end;","%mend;"]
    return "\n".join(o)+"\n"
open(D+"/datamark_old_names.sas","w",encoding="utf-8").write(sas())
