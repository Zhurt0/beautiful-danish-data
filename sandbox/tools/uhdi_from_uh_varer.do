* uhdi_from_uh_varer.do: foreign trade in goods by year, under the name older code reads (uhdi2010.dta and on), made from uh_varer2010.dta and on.
* Statistics Denmark closed UHDI on 7 April 2025. Its list has the files to 2009; from 2010 the register is UH_VARER, by month. Projects from before
* 2025 can still have UHDI up to 2021. This adds up the months of UH_VARER and gives the country its older name. uhdi2008.dta and uhdi2009.dta are Datamark's own files.
*
*   do uhdi_from_uh_varer.do "<folder with uh_varer2010.dta ...>" "<folder to write to>" <first year> <last year> [stack]
*   do uhdi_from_uh_varer.do "C:/datamark/stata" "C:/datamark/old" 2010 2021 stack
* stack also writes uhdi.dta: all years from <first year>, with uhdi2008 and uhdi2009 if they are in the first folder and asked for, and the year in aar (text)
* Whether the real UHDI and the real UH_VARER give the same sums is not verified: Statistics Denmark revised all years when it made UH_VARER.
version 14
args in out first last stack
if "`first'" == "" local first 2010
if "`last'"  == "" local last  2021
if !inlist("`stack'", "", "stack") {
    display as error "the last word must be stack, or nothing"
    exit 198
}
local here `"`c(pwd)'"'                      // the same folder can be written in several ways (a slash at the end, a relative path): compare where they lead
foreach d in in out {
    capture quietly cd `"``d''"'
    if _rc {
        display as error `"there is no folder ``d''"'
        exit 601
    }
    local at_`d' `"`c(pwd)'"'
    quietly cd `"`here'"'
}
if lower(`"`at_in'"') == lower(`"`at_out'"') {
    display as error "write to a folder of your own, not into Datamark's"
    exit 198
}
local parts
forvalues y = `first'/`last' {
    if `y' < 2010 {
        capture confirm file `"`in'/uhdi`y'.dta"'
        local none = _rc
        if `none' | "`stack'" == "" {
            display as text "uhdi`y'.dta is " cond(`none', "not in the folder, skipped", "Datamark's own file: use it as it is, or ask for a stack")
            continue
        }
        quietly use `"`in'/uhdi`y'.dta"', clear
    }
    else {
        capture confirm file `"`in'/uh_varer`y'.dta"'
        if _rc {
            display as text "uh_varer`y'.dta is not in the folder, skipped"
            continue
        }
        quietly use `"`in'/uh_varer`y'.dta"', clear
        quietly rename uhv_land land
        local rows = _N
        quietly summarize vrd, meanonly
        local kroner = r(sum)
        quietly generate byte none = missing(mgd)
        collapse (sum) vrd vgt mgd (max) none, by(cvrnr senr ie vare land enhedskode statistikkode)
        quietly replace mgd = . if none            // a good without a second unit: empty, not 0
        drop none
        quietly summarize vrd, meanonly
        assert r(sum) == `kroner'
        order cvrnr senr ie vare vrd vgt mgd enhedskode land statistikkode
        sort cvrnr ie vare land
        isid cvrnr senr ie vare land
        label variable vrd "Værdi"
        label variable vgt "Vægt"
        label variable mgd "Mængde, supplerende enhed."
        label variable land "Landekode"
        quietly compress
        quietly save `"`out'/uhdi`y'.dta"', replace
        local made `made' `y'
        display as text "uhdi`y'.dta: " as result _N as text " rows from " as result `rows'
    }
    if "`stack'" == "stack" {
        quietly generate str4 aar = "`y'"
        tempfile f`y'
        quietly save `"`f`y''"'
        local parts `parts' `y'
    }
}
if "`stack'" == "stack" & "`parts'" != "" {
    clear
    foreach y of local parts {
        quietly append using `"`f`y''"'
    }
    label variable aar "AAR"
    quietly save `"`out'/uhdi.dta"', replace
    display as text "uhdi.dta: " as result _N as text " rows, years `parts'"
}
if "`made'`parts'" == "" {
    display as error "nothing was made for `first' to `last'"
    exit 601
}
