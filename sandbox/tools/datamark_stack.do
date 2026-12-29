* datamark_stack.do: one file per register out of Datamark's yearly Stata files (Stata 14 or later, no user-written command)
*
*   do datamark_stack.do "<folder with bef2008.dta ...>" "<folder to write to>" "<registers>" "<naming>" "<first>" "<last>" "<date BEF>"
*   do datamark_stack.do "C:/datamark/stata" "C:/datamark/stacked" "bef ind udda"
*
* registers  "bef ind udda"; empty = all registers that come as yearly files (in the full version bfl and lmdb need about 1 to 2 GB of memory, sssy 2 to 3)
* naming     how the year column and the file are called. Statistics Denmark hands out one dataset per period and no stacked
*            file, so every name here is a project's own:
*              aar         bef.dta      with aar                 (default; the name DST's own example programs give it)
*              year        bef.dta      with year
*              sourceyear  befv.dta     with befsourceyear       (the views of older projects)
*              upd         befupdv.dta  with befupdsourceyear    (the same, updated views; upd01, upd02 likewise)
* first last the years to stack, by the year in the file's name; empty = all
* date BEF   file = the year in the file's name (default). jan1 = that year plus one: bef2008.dta is 31 December 2008, which
*            StatBank publishes as 1 January 2009. Older project views seem to have carried that year (seen in code only).
* A register you name that has no file for these years stops the program at the end, with error 601: a stack of that name in the folder is then an older one.
* dod2025 and other files that hold all years are not for this program: the year in their name is that of the delivery, not of the row.
* A variable that is not in every year (some in ind, akm, bfl, faik and ejer) is empty in the other years. A variable that is text in some years and a
* number in others (famhoejstudda in faik) becomes text. vark has aar itself, as text: that column is the year and stays as it is; ask for "year" to get a number. An existing file of the same name is replaced.
version 14
args in out regs naming first last befdate
if `"`naming'"' == "" local naming aar
if !inlist("`naming'", "aar", "year", "sourceyear", "upd", "upd01", "upd02") {
    display as error "naming must be aar, year, sourceyear, upd, upd01 or upd02"
    exit 198
}
if "`befdate'" == "" local befdate file
if !inlist("`befdate'", "file", "jan1") {
    display as error "date BEF must be file or jan1"
    exit 198
}
local asked `"`regs'"'
local span = "`first'" != "" & "`last'" != ""
if "`first'" == "" local first 1900
if "`last'"  == "" local last  2100
if `"`regs'"' == "" local regs bef udda ind idan idas idap akm ras bfl firm pensform real lmdb kran krsi kraf krko flyt faik dagi ejer ejvk formejer formand uhdi uh_varer fire fiks moms inpi dmrb formbil fati ifats ofats lon lonn fida mfr krof krin vars vark fui fui_forsk indslut raw_urte_pers raw_irte_pers lpr_adm lpr_diag lpr_bes syin syhb sssy
foreach r of local regs {
    local r = lower("`r'")
    local files : dir `"`in'"' files "`r'*.dta"
    local years
    foreach f of local files {
        if regexm("`f'", "^`r'([0-9][0-9][0-9][0-9])\.dta$") {
            local y = regexs(1)
            if inrange(`y', `first', `last') local years `years' `y'
        }
    }
    local years : list sort years
    if "`years'" == "" {
        display as text "`r': no yearly file for these years in the folder, skipped"
        local none `none' `r'
        continue
    }
    local made `made' `r'
    if `span' {
        numlist "`first'/`last'"
        local gone `r(numlist)'
        local gone : list gone - years
        if "`gone'" != "" display as text "`r': not in the folder, so not in the stack: `gone'"
    }
    if inlist("`naming'", "aar", "year") {
        local col `naming'
        local name `r'
    }
    else {
        local stem = cond("`naming'" == "sourceyear", "`r'", "`r'`naming'")
        local col `stem'sourceyear
        local name `stem'v
    }
    local plus = ("`r'" == "bef" & "`befdate'" == "jan1")
    local rows 0
    local parts
    local texts
    local numbers
    foreach y of local years {
        quietly use `"`in'/`r'`y'.dta"', clear
        capture confirm new variable `col'
        local own = _rc != 0
        if `own' {
            capture assert `col' == "`y'"             // vark: its own aar is the year, as text
            if _rc {
                display as error "`r'`y'.dta already has a variable `col'"
                exit 110
            }
        }
        else quietly generate int `col' = `y' + `plus'
        local rows = `rows' + _N
        quietly ds, has(type string)
        local these `r(varlist)'
        local texts : list texts | these
        quietly ds, has(type numeric)
        local these `r(varlist)'
        local numbers : list numbers | these
        tempfile part`y'
        quietly save `"`part`y''"', replace
        local parts `"`parts' `"`part`y''"'"'
    }
    local mixed : list texts & numbers
    if "`mixed'" != "" {
        foreach y of local years {
            quietly use `"`part`y''"', clear
            foreach v of local mixed {
                capture confirm numeric variable `v'
                if _rc == 0 {
                    quietly tostring `v', replace
                    quietly replace `v' = "" if `v' == "."
                }
            }
            quietly save `"`part`y''"', replace
        }
        display as text "`r': `mixed' is text in some years and a number in others, now text"
    }
    gettoken one parts : parts
    quietly use `"`one'"', clear
    if `"`parts'"' != "" quietly append using `parts'
    foreach y of local years {
        erase `"`part`y''"'
    }
    assert _N == `rows'
    if `own' display as text "`r': `col' is its own column"
    else if `plus' label variable `col' "Year of 1 January after the file's 31 December"
    else label variable `col' "Year in the name of the yearly file"
    order `col', last
    capture confirm variable pnr, exact
    if _rc == 0 sort pnr `col', stable
    else        sort `col', stable
    quietly compress
    quietly save `"`out'/`name'.dta"', replace
    display as text "`name'.dta: " as result _N as text " rows, " as result c(k) as text " variables, files `years'"
}
if "`none'" != "" & (`"`asked'"' != "" | "`made'" == "") {
    display as error "nothing was made for `none'. A file of that name in the folder is an older one"
    exit 601
}
