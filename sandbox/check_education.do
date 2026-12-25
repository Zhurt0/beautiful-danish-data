* The education tables in Stata, merged with the UDDA files the way the papers' code does it. Written before the tables were made.
*   do check_education.do "<folder of the tables>/stata" "<folder with udda2008.dta ...>" ["<another build's folder>"]
* (inside Stata: on the command line Stata splits paths with spaces, so call it from a do-file.)
* Every qualification of every year and every table: each must find its row (3379 and 6033 are younger than the version of
* 2018, 6033 is younger than that of 2024). It ends with "all tests pass", or stops at the first table that fails.
version 14
args tables build1 build2
set more off
clear
tempfile codes one
local begun 0
foreach b in "`build1'" "`build2'" {
    if `"`b'"' == "" continue
    forvalues y = 2008/2025 {
        foreach v in hfaudd almaudd erhaudd {
            quietly use `v' using `"`b'/udda`y'.dta"', clear
            confirm numeric variable `v'
            rename `v' start
            quietly drop if missing(start)
            quietly duplicates drop
            if `begun' quietly append using `"`codes'"'
            quietly duplicates drop
            quietly save `"`codes'"', replace
            local begun 1
        }
    }
}
quietly count
display as result r(N) as text " different qualifications in the UDDA files"
assert r(N) > 30
local n 0
local files : dir `"`tables'"' files "*.dta", respectcase
foreach f of local files {
    if substr("`f'", 1, 2) == "._" | !regexm("`f'", "^[nc]_") continue
    if regexm("`f'", "^[nc]_udd") | regexm("`f'", "_l[2-9]l[2-9]_") continue    // keyed by the programme, or by a group
    local col = upper(substr("`f'", 3, length("`f'") - 6))
    quietly use `"`codes'"', clear
    if substr("`f'", 1, 1) == "c" quietly tostring start, replace format(%04.0f)
    quietly merge 1:1 start using `"`tables'/`f'"', keep(master match)
    confirm string variable `col'
    if substr("`f'", 1, 1) == "c" quietly destring start, replace
    quietly count if _merge != 3 & !(regexm("`f'", "audd2018_") & inlist(start, 3379, 6033)) & !(regexm("`f'", "audd2024_") & start == 6033)
    if r(N) {
        display as error "`f': " r(N) " qualifications without a row"
        list start if _merge != 3
        exit 9
    }
    quietly count if _merge == 3 & `col' == ""
    if r(N) {
        display as error "`f': " r(N) " rows without a value"
        exit 9
    }
    local ++n
}
display as result `n' as text " tables keyed by the qualification: every one has a row for every code"
assert `n' >= 60

* the wide older tables, on the text of four characters (hansen2024jole, hjort2017, rossinslater2020)
foreach y in 2008 2011 2014 2015 {
    quietly use `"`codes'"', clear
    quietly tostring start, generate(audd) format(%04.0f)
    quietly merge 1:1 audd using `"`tables'/uddan_`y'_audd.dta"', keep(master match)
    assert _merge == 3
    quietly destring h1, replace
    assert !missing(h1) & h1 >= 10 & h1 <= 70
    confirm numeric variable pria
    assert pria > 0
}
display as text "wide older tables: every qualification has its row"

* whole files: months (as in jensen2025), main area (kleven2025), the older main group (bargain2024), against hfaudd_levels
foreach b in "`build1'" "`build2'" {
    if `"`b'"' == "" continue
    foreach y in 2008 2015 2025 {
        quietly use pnr hfaudd using `"`b'/udda`y'.dta"', clear
        local people = _N
        rename hfaudd start
        foreach t in n_audd_pria_l1lx_k n_audd_hoved_l1l5_k n_audd2015_l1l5_k n_audd_niveau_l1l2_k {
            quietly merge m:1 start using `"`tables'/`t'.dta"', keep(master match)
            assert _merge == 3
            drop _merge
        }
        assert _N == `people'
        quietly destring AUDD_PRIA_L1LX_K, replace
        quietly generate years = AUDD_PRIA_L1LX_K / 12
        assert inrange(years, 10, 21)
        rename start hfaudd
        quietly merge m:1 hfaudd using `"`b'/hfaudd_levels.dta"', keep(master match)
        assert _merge == 3
        assert "H" + AUDD_HOVED_L1L5_K == level
        display as text "udda`y': " as result `people' as text " rows, months, main area and older group found for all"
    }
}

* the main table: seven marked rows
quietly use `"`tables'/audd_klassifikation.dta"', clear
quietly count
assert r(N) == 5656
isid AUDD
quietly count if MARK == 1
assert r(N) == 7
assert inlist(AUDD, 1199, 3080, 3248, 3304, 3342, 3379, 6033) if MARK == 1
quietly use `"`tables'/udd_klassifikation.dta"', clear
quietly count
assert r(N) == 4470
isid UDD
display as result "all tests pass"
