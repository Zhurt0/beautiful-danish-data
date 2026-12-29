* =====================================================================
* dose_profile.do   Outcome along a dose, by group
* =====================================================================
* ANSWERS   Does the outcome rise or fall with an amount, and does that
*           differ between groups?
* EXAMPLE   Wages by the number of children at home, for women and men,
*           in two education groups.
* DATA      One row per person and year, a few ordered levels, a group, a
*           panel.
* REGISTERS BEF (children in the family, age, sex), IND (income),
*           UDDA (education)
* METHOD    One regression per panel with level times group and dummies
*           for age and year. margins gives the means as if both groups
*           had the same ages. Standard errors clustered by person.
* READ IT   The slope of a line is the message, and the distance between
*           the two lines at each level.
* CAREFUL   People with many children differ in other ways too: this is
*           a description. The last level holds all higher ones too.
* RUN       do dose_profile.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 1 of: Oh, Suanna. 2023. "Does Identity Affect
*           Labor Supply?" American Economic Review 113 (8): 2055–2083.
*           https://doi.org/10.1257/aer.20211826 Cite it if your
*           picture keeps them.
* OPTIONS   marginsplot gives a first look (it comes with Stata).
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global people  "bef"            // yearly files: pnr koen alder antboernf
global income  "ind"            // yearly files: ind2018.dta ...
global educ    "udda"           // yearly files: pnr hfaudd
global levels  "hfaudd_levels"  // education code to level, see st_educ in _style.do
global y       "loenmv_13"      // the outcome
global scale   1000             // divide the outcome by this
global dose    "antboernf"      // the levels on x: children in the family
global top     3                // levels above this are joined to it
global first   2018             // years to pool
global last    2022
global agemin  35
global agemax  49
global minn    5                // fewest people behind a dot
global title   "Wages by number of children at home"
global ytitle  "1,000 kroner a year, ages $agemin to $agemax, same mix of ages"
global xtitle  "Children in the family"
global colours "91 116 184 | 41 164 73"
                                // as in Figure 1 of Oh (2023)
* =====================================================================

global source ""
if `"$out"' == "" global out "."
capture confirm file "_style.do"
if _rc {
    display as error "STOPPED. _style.do is not in the current folder. Use cd to go to the folder with the templates."
    exit 601
}
run "_style.do"
st_colours

* ---------------------------------------------------------------------
* 1. CHECK THE DATA
* ---------------------------------------------------------------------
forvalues y = $first/$last {
    st_file "$data/$people`y'.dta" pnr koen alder $dose
    st_file "$data/$income`y'.dta" pnr $y
    st_file "$data/$educ`y'.dta" pnr hfaudd
}

* ---------------------------------------------------------------------
* 2. ONE ROW PER PERSON AND YEAR
* ---------------------------------------------------------------------
tempfile all
forvalues y = $first/$last {
    use pnr koen alder $dose using "$data/$people`y'.dta", clear
    keep if inrange(alder, $agemin, $agemax)
    quietly merge 1:1 pnr using "$data/$income`y'.dta", keep(match) keepusing($y) nogenerate
    quietly merge 1:1 pnr using "$data/$educ`y'.dta", keep(match) keepusing(hfaudd) nogenerate
    st_educ
    generate int year = `y'
    if `y' > $first quietly append using `"`all'"'
    quietly save `"`all'"', replace
}
generate byte group = cond(koen == 2, 1, 2) if inlist(koen, 1, 2)  // 1 women, 2 men
generate byte panel = cond(educ <= 2, 1, 2) if !missing(educ)
generate byte level = min($dose, $top) if !missing($dose)
generate double y = $y / $scale
drop if missing(panel, group, level, y)
egen long id = group(pnr)
egen byte one = tag(id panel group level)
tabulate level group if one, summarize(y) means obs

* ---------------------------------------------------------------------
* 3. THE ESTIMATES
* ---------------------------------------------------------------------
tempname R M
tempfile dots
postfile `R' panel group level b se n using `"`dots'"'
forvalues p = 1/2 {
    regress y i.level##i.group i.alder i.year if panel == `p', vce(cluster id)
    margins level#group
    matrix `M' = r(table)
    local j 0
    forvalues l = 0/$top {
        forvalues g = 1/2 {
            local ++j
            quietly count if one & panel == `p' & group == `g' & level == `l'
            if r(N) == 0 st_stop A level is empty in one group. Join levels with "top".
            post `R' (`p') (`g') (`l') (`M'[1, `j']) (`M'[2, `j']) (r(N))
        }
    }
}
postclose `R'
use `"`dots'"', clear
label define panel 1 "No higher education" 2 "Higher education"
label values panel panel
generate lo = b - invnormal(0.975) * se
generate hi = b + invnormal(0.975) * se
st_cells n
list, noobs sepby(panel)

* ---------------------------------------------------------------------
* 4. THE PICTURE. The levels stand at their true distance. The two groups
*    are moved apart a little so that the intervals do not overlap.
* ---------------------------------------------------------------------
generate double x = level + cond(group == 1, -0.03, 0.03)
local ticks
forvalues l = 0/$top {
    local ticks `"`ticks' `l' "`l'`=cond(`l' == $top, "+", "")'""'
}
twoway (rcap lo hi x if group == 1, lcolor($c1) lwidth($wci))            ///
       (rcap lo hi x if group == 2, lcolor($c2) lwidth($wci))            ///
       (connected b x if group == 1, lcolor($c1) lpattern($l1) mcolor($c1) msymbol($m1) msize($ms) lwidth($w)) ///
       (connected b x if group == 2, lcolor($c2) lpattern($l2) mcolor($c2) msymbol($m2) msize($ms) lwidth($w)), ///
    by(panel, rows(1) iscale(*1.2) graphregion(color(white) margin(small))            ///
        title("$title", $ttl) subtitle("$ytitle", $sub) legend(position(6)) ///
        note("Lines: 95% intervals. Years $first to $last." "$source", $nte)) ///
    legend(order(3 "Women" 4 "Men") rows(1) $leg)                        ///
    subtitle(, $strip) xlabel(`ticks', $xl) ylabel(#6, $yl) yscale(range(0)) xscale(range(-0.2 `=$top + 0.2')) ///
    xtitle("$xtitle", size($t1) color($ink)) ytitle("")                  ///
    plotregion(lstyle(none) margin(medsmall)) yscale(lcolor($ref)) xscale(lcolor($ref)) $size2
st_export dose_profile
