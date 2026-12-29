* =====================================================================
* coef_groups.do   Estimates by group or quartile
* =====================================================================
* ANSWERS   For whom is an effect or a gap large?
* EXAMPLE   The hourly wage of women against men, in four quarters of
*           workplace size and in four quarters of age.
* DATA      One row per person, with the outcome, who is compared (0/1)
*           and two variables to split by.
* REGISTERS IDAN (jobs), IDAS (workplaces), BEF (age and sex),
*           UDDA (education)
* METHOD    One regression of the log wage per split, with quarter times
*           sex and dummies for age and education. Standard errors
*           clustered by workplace. Logs are turned into percent.
* READ IT   A dot is the gap in that quarter. The p-value asks if all
*           four gaps are the same. Overlapping intervals do not show
*           that two gaps are equal: use the test.
* CAREFUL   Choose the splits before you see the result. This is a gap
*           after controls, not an effect. Join dots with a line only if
*           the groups have an order.
* RUN       do coef_groups.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 9 of: Hankins, Kristine W., Morteza Momeni,
*           and David Sovich. 2026. "Consumer Credit and the Incidence
*           of Tariffs: Evidence from the Auto Industry." American
*           Economic Review 116 (2): 627–673.
*           https://doi.org/10.1257/aer.20230432 Cite it if your
*           picture keeps them.
* OPTIONS   coefplot draws the same from stored estimates.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global jobs    "idan"           // yearly files, one row per job: pnr lbnr type_2008
global places  "idas"           // yearly files, one row per workplace: lbnr
global people  "bef"            // yearly files: pnr koen alder
global educ    "udda"           // yearly files: pnr hfaudd
global levels  "hfaudd_levels"  // education code to level, see st_educ in _style.do
global year    2022
global y       "smal_timeloen"  // the outcome, taken in logs: hourly wage
global main    `"type_2008 == "H""'  // keeps the main job, one row per person
global split1  "antnov"         // first split: employees at the workplace
global split2  "alder"          // second split: age
global agemin  25
global agemax  64
global minn    5                // fewest people behind a dot
global title   "Hourly wage of women against men, $year"
global ytitle  "Gap in percent, same age and education"
global name1   "Quarters of workplace size"
global name2   "Quarters of age"
global colours "35 31 32"
                                // as in Figure 9 of Hankins et al. (2026)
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
st_file "$data/$jobs$year.dta" pnr lbnr type_2008 $y
st_file "$data/$places$year.dta" lbnr $split1
st_file "$data/$people$year.dta" pnr koen $split2 alder
st_file "$data/$educ$year.dta" pnr hfaudd

* ---------------------------------------------------------------------
* 2. ONE ROW PER PERSON
* ---------------------------------------------------------------------
use if $main using "$data/$jobs$year.dta", clear
capture isid pnr
if _rc st_stop A person has more than one row. Change the line that keeps the main job.
keep pnr lbnr $y
local more alder
if "$split2" != "alder" local more alder $split2
merge m:1 lbnr using "$data/$places$year.dta", keep(match) keepusing($split1) nogenerate
merge 1:1 pnr using "$data/$people$year.dta", keep(match) keepusing(koen `more') nogenerate
merge 1:1 pnr using "$data/$educ$year.dta", keep(master match) keepusing(hfaudd) nogenerate
st_educ
keep if inrange(alder, $agemin, $agemax) & $y > 0 & !missing($y, educ, koen)
generate double lny = ln($y)
generate byte who = koen == 2                       // 1 = the group that is compared
egen long place = group(lbnr)

* ---------------------------------------------------------------------
* 3. THE ESTIMATES: one regression per split
* ---------------------------------------------------------------------
tempname R
tempfile dots
postfile `R' panel q b lo hi n using `"`dots'"'
regress lny i.who i.alder i.educ, vce(cluster place)
local all = 100 * (exp(_b[1.who]) - 1)
forvalues p = 1/2 {
    xtile q`p' = ${split`p'}, nquantiles(4)
    forvalues q = 1/4 {
        forvalues s = 0/1 {
            quietly count if q`p' == `q' & who == `s'
            if r(N) < max(2, $minn) st_stop A quarter of ${split`p'} has fewer than $minn people on one side. Use another split or more years.
        }
    }
    regress lny i.q`p'##i.who i.alder i.educ, vce(cluster place)
    testparm i.q`p'#i.who
    local p`p' = cond(r(p) < 0.001, "p < 0.001", "p = " + string(r(p), "%5.3f"))
    forvalues q = 1/4 {
        * people in the smaller of the two groups
        quietly count if q`p' == `q' & who == 1
        local n = r(N)
        quietly count if q`p' == `q' & who == 0
        local n = min(`n', r(N))
        quietly lincom 1.who + `q'.q`p'#1.who
        local b = r(estimate)
        local d = invttail(e(df_r), 0.025) * r(se)
        post `R' (`p') (`q') (100 * (exp(`b') - 1)) (100 * (exp(`b' - `d') - 1)) (100 * (exp(`b' + `d') - 1)) (`n')
    }
}
postclose `R'
use `"`dots'"', clear
label define panel 1 "$name1 (all equal: `p1')" 2 "$name2 (all equal: `p2')"
label values panel panel
st_cells n
list, noobs sepby(panel)

* ---------------------------------------------------------------------
* 4. THE PICTURE: two splits on one scale, the zero line always in view
* ---------------------------------------------------------------------
twoway (function y = `all', range(0.7 4.3) n(2) lcolor($ref) lpattern(dash) lwidth($wref)) ///
       (line b q, lcolor($c1) lwidth(thin))                              ///
       (rcap lo hi q, lcolor($c1) lwidth($wci))                          ///
       (scatter b q, mcolor($c1) msymbol($m1) msize($ms)),               ///
    by(panel, rows(1) iscale(*1.2) legend(off) graphregion(color(white) margin(small)) ///
        title("$title", $ttl) subtitle("$ytitle", $sub)                  ///
        note("Lines: 95% intervals. Dashed: the gap for all together." "$source", $nte)) ///
    subtitle(, $strip) yline(0, lcolor($ink) lwidth($wref))              ///
    xlabel(1 "Lowest" 2 "Second" 3 "Third" 4 "Highest", $xl) ///
    ylabel(#6, $yl) yscale(range(0)) xscale(range(0.7 4.3))              ///
    xtitle("") ytitle("")                                                ///
    plotregion(lstyle(none) margin(medsmall)) yscale(lcolor($ref)) xscale(lcolor($ref)) $size2
st_export coef_groups
