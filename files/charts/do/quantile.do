* =====================================================================
* quantile.do   Effects along the distribution
* =====================================================================
* ANSWERS   Is a gap the same at the bottom and at the top?
* EXAMPLE   The hourly wage of women against men at the 10th to the 90th
*           percentile, for people with and without higher education.
* DATA      One row per person, with the outcome, who is compared (0/1)
*           and a group.
* REGISTERS IDAN (jobs), BEF (age and sex), UDDA (education)
* METHOD    One quantile regression (qreg) of the log wage on sex for
*           each percentile and group, robust standard errors. With no
*           controls this is the percentile of women minus the
*           percentile of men. Logs are turned into percent.
* READ IT   A flat line: the same gap everywhere. A line that falls to
*           the right: the gap is larger among the well paid.
* CAREFUL   This compares two distributions. It does not follow a person:
*           an effect at the 90th percentile is not the effect on those
*           who were there before. With controls in qreg the percentiles
*           are those within the controls, which is another question.
* RUN       do quantile.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 1 of: Carpenter, Christopher S., Donn Feir,
*           Krishna Pendakur, and Casey Warman. 2026. "Nonbinary and
*           Transgender Identities and Earnings: Evidence from a
*           National Census." American Economic Review: Insights 8 (1):
*           36–52. https://doi.org/10.1257/aeri.20240571 Cite it if
*           your picture keeps them.
* OPTIONS   sqreg gives tests between percentiles (slow). rifhdreg, a user
*           command, gives effects on the percentiles of all people.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global jobs    "idan"           // yearly files, one row per job: pnr type_2008
global people  "bef"            // yearly files: pnr koen alder
global educ    "udda"           // yearly files: pnr hfaudd
global levels  "hfaudd_levels"  // education code to level, see st_educ in _style.do
global year    2022
global y       "smal_timeloen"  // the outcome, taken in logs: hourly wage
global ymin    50               // lower wages are taken as errors in the hours
global main    `"type_2008 == "H""'  // keeps the main job, one row per person
global agemin  25
global agemax  64
global step    10               // a dot at every 10th percentile
global minn    5                // fewest people beyond a percentile
global title   "Hourly wage of women against men along the distribution, $year"
global ytitle  "Gap in percent"
global xtitle  "Percentile of the hourly wage"
global colours "39 91 169 | 219 33 41"
                                // as in Figure 1 of Carpenter et al. (2026)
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
if mod(100, $step) st_stop 100 must be a multiple of the step between percentiles.
st_file "$data/$jobs$year.dta" pnr $y type_2008
st_file "$data/$people$year.dta" pnr koen alder
st_file "$data/$educ$year.dta" pnr hfaudd

* ---------------------------------------------------------------------
* 2. ONE ROW PER PERSON
* ---------------------------------------------------------------------
use if $main using "$data/$jobs$year.dta", clear
capture isid pnr
if _rc st_stop A person has more than one row. Change the line that keeps the main job.
keep pnr $y
merge 1:1 pnr using "$data/$people$year.dta", keep(match) keepusing(koen alder) nogenerate
merge 1:1 pnr using "$data/$educ$year.dta", keep(master match) keepusing(hfaudd) nogenerate
st_educ
keep if inrange(alder, $agemin, $agemax) & !missing($y, educ, koen)
quietly count if $y < $ymin
display as text "Taken out: " r(N) " people with less than $ymin."
drop if $y < $ymin
generate double lny = ln($y)
generate byte who = koen == 2                       // 1 = the group that is compared
generate byte group = cond(educ <= 2, 1, 2)         // 1 no higher education, 2 higher
tabulate group who

* ---------------------------------------------------------------------
* 3. THE ESTIMATES: percentile by percentile, and the mean
* ---------------------------------------------------------------------
tempname R
tempfile path
postfile `R' group q b lo hi n using `"`path'"'
forvalues g = 1/2 {
    quietly count if group == `g' & who == 1
    local n = r(N)
    quietly count if group == `g' & who == 0
    local n = min(`n', r(N))
    if `n' < 100 st_stop Fewer than 100 women or men in a group. Join groups or years.
    quietly regress lny who if group == `g', vce(robust)
    local mean`g' = 100 * (exp(_b[who]) - 1)
    display as text "Group `g', gap in the mean of logs, percent: " %5.1f `mean`g''
    local top = 100 - $step
    forvalues q = $step($step)`top' {
        capture qreg lny who if group == `g', quantile(`=`q' / 100') vce(robust)
        if _rc st_stop qreg found no standard error at percentile `q' of group `g'. Take a larger step or more people.
        local b = _b[who]
        local d = invttail(e(df_r), 0.025) * _se[who]
        * people beyond the percentile in the smaller of the two groups
        post `R' (`g') (`q') (100 * (exp(`b') - 1)) (100 * (exp(`b' - `d') - 1)) (100 * (exp(`b' + `d') - 1)) ///
            (floor(`n' * min(`q', 100 - `q') / 100))
    }
}
postclose `R'
use `"`path'"', clear
st_cells n
list, noobs sepby(group)

* ---------------------------------------------------------------------
* 4. THE PICTURE. The thin line is the gap in the mean, for comparison.
* ---------------------------------------------------------------------
twoway (rarea lo hi q if group == 1, color($p1) lwidth(none))            ///
       (rarea lo hi q if group == 2, color($p2) lwidth(none))            ///
       (function y = `mean1', range($step `top') n(2) lcolor($c1) lpattern($l1) lwidth(thin)) ///
       (function y = `mean2', range($step `top') n(2) lcolor($c2) lpattern($l2) lwidth(thin)) ///
       (connected b q if group == 1, lcolor($c1) lpattern($l1) mcolor($c1) msymbol($m1) msize($ms) lwidth($w)) ///
       (connected b q if group == 2, lcolor($c2) lpattern($l2) mcolor($c2) msymbol($m2) msize($ms) lwidth($w)), ///
    yline(0, lcolor($ref) lwidth($wref))                                 ///
    xlabel($step($step)`top', $xl) ylabel(#6, $yl) yscale(range(0))      ///
    xtitle("$xtitle", size($t1) color($ink)) ytitle("")                  ///
    title("$title", $ttl) subtitle("$ytitle", $sub)                      ///
    legend(order(5 "No higher education" 6 "Higher education") rows(1) $leg) ///
    note("Bands: 95% intervals. Thin flat lines: the gap in the mean of log wages. Ages $agemin to $agemax." "$source", $nte) ///
    $look $size1
st_export quantile
