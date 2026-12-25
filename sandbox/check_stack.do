* The cut-out test of tools/datamark_stack.do. Written before the tools were put here.
*   do check_stack.do "<sandbox/tools>" "<folder of .dta files>" "<empty work folder>" ["<registers>"]
* (inside Stata: on the command line Stata splits paths with spaces, so call it from a do-file.)
* Every register is stacked; then each yearly file is cut out of the stack again and must be the original: the same rows, the same
* variables with the same values, labels and date formats, and nothing but missing values in the variables that year does not have.
* The rows of the stack are the sum of the rows of the files. Each stack is erased after its test. Last, the options, with BEF.
version 16
args tools in work regs
set more off
if `"`regs'"' == "" local regs bef udda ind idan idas idap akm ras bfl firm pensform real lmdb kran krsi kraf krko
local tested 0
foreach r of local regs {
    quietly do `"`tools'/datamark_stack.do"' `"`in'"' `"`work'"' "`r'"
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
        foreach v of local vars {
            local l_`v' : variable label `v'
            local d_`v' = substr("`: format `v''", 1, 2) == "%t"
        }
        capture confirm variable pnr
        if _rc == 0 sort pnr, stable
        tempfile orig
        quietly save `"`orig'"', replace
        quietly use if aar == `y' using `"`work'/`r'.dta"', clear
        assert _N == `n'
        drop aar
        unab all : _all
        local other : list all - vars
        foreach v of local other {
            quietly count if !missing(`v')
            assert r(N) == 0
        }
        if "`other'" != "" drop `other'
        foreach v of local vars {
            assert `"`: variable label `v''"' == `"`l_`v''"'
            assert (substr("`: format `v''", 1, 2) == "%t") == `d_`v''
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
display as text "names, years and the reference date of BEF: as asked for"
display as result "all tests pass"
