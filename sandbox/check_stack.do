* The cut-out test of tools/datamark_stack.do. Written before the tools were put here.
*   do check_stack.do "<sandbox/tools>" "<folder of .dta files>" "<empty work folder>" ["<registers>"]
* (inside Stata: on the command line Stata splits paths with spaces, so call it from a do-file.)
* Every register is stacked; then each yearly file is cut out of the stack again and must be the original: the same rows, the same
* variables with the same values, labels and date formats, and nothing but missing values in the variables that year does not have. A variable that is
* a number in this year and text in the stack (famhoejstudda in faik) must be the same number.
* The rows of the stack are the sum of the rows of the files. Each stack is erased after its test. Last, the options, with BEF.
version 16
args tools in work regs
set more off
if `"`regs'"' == "" local regs bef udda ind idan idas idap akm ras bfl firm pensform real lmdb kran krsi kraf krko flyt faik dagi ejer ejvk formejer formand uhdi uh_varer fire fiks moms inpi dmrb formbil fati ifats ofats lon lonn fida mfr krof krin vars vark fui fui_forsk indslut raw_urte_pers raw_irte_pers lpr_adm lpr_diag lpr_bes syin syhb sssy
local tested 0
foreach r of local regs {
    local col = cond("`r'" == "vark", "year", "aar")        // vark has aar itself
    quietly do `"`tools'/datamark_stack.do"' `"`in'"' `"`work'"' "`r'" `col'
    local rows 0
    local files 0
    forvalues y = 2007/2025 {
        capture confirm file `"`in'/`r'`y'.dta"'
        if _rc continue
        quietly use `"`in'/`r'`y'.dta"', clear
        local n = _N
        local rows = `rows' + `n'
        local ++files
        unab vars : _all
        local k 0                                  // by number: the name of a local has at most 31 characters
        foreach v of local vars {
            local ++k
            local l_`k' : variable label `v'
            capture confirm string variable `v'
            local t_`k' = _rc == 0
            local d_`k' = cond(substr("`: format `v''", 1, 2) == "%t", substr("`: format `v''", 1, 3), "")
        }
        capture confirm variable pnr
        if _rc == 0 sort pnr, stable
        tempfile orig
        quietly save `"`orig'"', replace
        quietly use if `col' == `y' using `"`work'/`r'.dta"', clear
        assert _N == `n'
        drop `col'
        unab all : _all
        local other : list all - vars
        foreach v of local other {
            quietly count if !missing(`v')
            assert r(N) == 0
        }
        if "`other'" != "" drop `other'
        local k 0
        foreach v of local vars {
            local ++k
            capture confirm string variable `v'
            if _rc == 0 & "`t_`k''" == "0" quietly destring `v', replace
            assert `"`: variable label `v''"' == `"`l_`k''"'
            assert cond(substr("`: format `v''", 1, 2) == "%t", substr("`: format `v''", 1, 3), "") == "`d_`k''"
        }
        quietly cf _all using `"`orig'"'
        erase `"`orig'"'
    }
    quietly describe using `"`work'/`r'.dta"'
    assert r(N) == `rows'
    assert `files' > 0
    local tested = `tested' + `files'
    display as text "`r': " as result `files' as text " files, " as result %12.0fc `rows' as text " rows, every file cut out again is the original"
    erase `"`work'/`r'.dta"'
}
display as result `tested' as text " yearly files"

* a register with a column aar of its own keeps it
capture confirm file `"`in'/vark2008.dta"'
if _rc == 0 {
    quietly do `"`tools'/datamark_stack.do"' `"`in'"' `"`work'"' "vark"
    quietly use `"`work'/vark.dta"', clear
    confirm string variable aar
    quietly levelsof aar, local(years)
    assert `: list sizeof years' == 17
    erase `"`work'/vark.dta"'
}

* does the test notice a change? one value of one stack is altered, and cf must see it
quietly do `"`tools'/datamark_stack.do"' `"`in'"' `"`work'"' "idas"
quietly use if aar == 2010 using `"`work'/idas.dta"', clear
drop aar
unab vars : _all
local v : word 2 of `vars'
capture confirm string variable `v'
if _rc quietly replace `v' = `v' + 1 in 5
else   quietly replace `v' = `v' + "x" in 5
capture cf _all using `"`in'/idas2010.dta"'
assert _rc == 9
erase `"`work'/idas.dta"'
display as text "a changed value is seen"

* the options: years, the names of older project views, BEF as 1 January
quietly do `"`tools'/datamark_stack.do"' `"`in'"' `"`work'"' "bef" "upd01" "2010" "2012" "jan1"
quietly use `"`work'/befupd01v.dta"', clear
quietly tabulate befupd01sourceyear
assert r(r) == 3
quietly summarize befupd01sourceyear
assert r(min) == 2011 & r(max) == 2013
quietly describe using `"`in'/bef2010.dta"'
local n = r(N)
quietly count if befupd01sourceyear == 2011
assert r(N) == `n'
erase `"`work'/befupd01v.dta"'
quietly do `"`tools'/datamark_stack.do"' `"`in'"' `"`work'"' "bef" "sourceyear" "2024"
quietly use `"`work'/befv.dta"', clear
quietly summarize befsourceyear
assert r(min) == 2024 & r(max) == 2025
erase `"`work'/befv.dta"'
capture do `"`tools'/datamark_stack.do"' `"`in'"' `"`work'"' "bef" "wrong"
assert _rc == 198
foreach bad in `""beff""' `""ind" "aar" "2003" "2006""' {          // nothing made: an error, not only a remark
    capture do `"`tools'/datamark_stack.do"' `"`in'"' `"`work'"' `bad'
    assert _rc == 601
}
display as text "names, years and the reference date of BEF: as asked for"
display as result "all tests pass"
