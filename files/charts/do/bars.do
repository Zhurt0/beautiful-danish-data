* =====================================================================
* bars.do   Bars by group
* =====================================================================
* ANSWERS   How large are a few group means, and do they differ?
* EXAMPLE   Hourly wage of women and men in four education groups.
* DATA      One row per person, with the outcome, a group and a pair.
* REGISTERS IDAN (jobs), BEF (age and sex), UDDA (education)
* METHOD    One regression with all groups gives the means, robust
*           standard errors and the test of the difference in each pair.
* READ IT   The height of a bar is the mean, written at its foot. Under
*           each pair: women minus men and the p-value of that.
* CAREFUL   Bars start at zero, always. If a small difference far from
*           zero is the point, use dots. People at one workplace count
*           as independent here; coef_groups.do shows how to cluster.
* RUN       do bars.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 2 of: Jensen, Mathias Fjællegaard, and Ning
*           Zhang. 2026. "Effects of Parental Death on Labor Market
*           Outcomes." American Economic Review 116 (5): 1811–1836.
*           https://doi.org/10.1257/aer.20240432 Cite it if your
*           picture keeps them.
* OPTIONS   None needed.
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
global y       "smal_timeloen"  // the outcome: hourly wage
global main    `"type_2008 == "H""'  // keeps the main job, one row per person
global agemin  25
global agemax  64
global minn    5                // fewest people behind a bar
global title   "Hourly wage by sex and education, $year"
global ytitle  "Kroner per hour in the main job, ages $agemin to $agemax"
global colours "222 117 121 | 118 135 164 | 144 32 35 | 34 91 126 | 237 28 37"
                                // women, men, their intervals, the zero line
                                // as in Figure 2 of Jensen and Zhang (2026)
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
keep if inrange(alder, $agemin, $agemax) & $y > 0 & !missing($y, educ, koen)
generate byte pair = cond(koen == 2, 1, 2)         // 1 women, 2 men

* ---------------------------------------------------------------------
* 3. THE MEANS, their intervals, and the difference in each pair
* ---------------------------------------------------------------------
forvalues g = 1/4 {
    forvalues p = 1/2 {
        quietly count if educ == `g' & pair == `p'
        local n`g'`p' = r(N)
        * a bar that is left out would still show in the difference below it
        if r(N) < max(2, $minn) st_stop One of the eight groups has fewer than $minn people. Join groups or ages.
    }
}
tabulate educ pair
regress $y ibn.educ#ibn.pair, noconstant vce(robust)
tempname R
tempfile bars
postfile `R' educ pair b se n using `"`bars'"'
forvalues g = 1/4 {
    forvalues p = 1/2 {
        post `R' (`g') (`p') (_b[`g'.educ#`p'.pair]) (_se[`g'.educ#`p'.pair]) (`n`g'`p'')
    }
    quietly lincom `g'.educ#1.pair - `g'.educ#2.pair
    local d : display %4.0f r(estimate)
    local p = 2 * ttail(e(df_r), abs(r(estimate) / r(se)))
    local p`g' = cond(`p' < 0.001, "p < 0.001", "p = " + string(`p', "%5.3f"))
    local d`g' = "Difference " + trim("`d'")
}
postclose `R'

* ---------------------------------------------------------------------
* 4. THE PICTURE. Soft bars and dark intervals keep the interval and the
*    number readable. The two bars look alike in a grey print, so the note
*    says which comes first. The tests are the second and third line of the
*    group's name. More groups: change the 4 in the loops.
* ---------------------------------------------------------------------
local xlabs
forvalues g = 1/4 {
    local at = 3 * (`g' - 1) + 1.5
    local name : label educ `g'
    local xlabs `"`xlabs' `at' `""`name'" "`d`g''" "`p`g''""'"'
}
use `"`bars'"', clear
generate lo = b - invnormal(0.975) * se
generate hi = b + invnormal(0.975) * se
st_cells n
list, noobs sepby(educ)
generate double x = 3 * (educ - 1) + pair
generate double foot = 0
generate str8 value = string(b, "%4.0f")
twoway (bar b x if pair == 1, barwidth(0.92) fcolor($c1) lcolor($c1) lwidth(thin)) ///
       (bar b x if pair == 2, barwidth(0.92) fcolor($c2) lcolor($c2) lwidth(thin)) ///
       (rcap lo hi x if pair == 1, lcolor($c3) lwidth($wci))             ///
       (rcap lo hi x if pair == 2, lcolor($c4) lwidth($wci))             ///
       (scatter foot x, msymbol(none) mlabel(value) mlabposition(12) mlabcolor(black) mlabsize($t1)), ///
    xlabel(`xlabs', labsize($t2) labcolor($ink) nogrid noticks)          ///
    ylabel(#6, $yl) yscale(range(0)) yline(0, lcolor($c5) lwidth($wci)) xtitle("") ytitle("") subtitle("$ytitle", $sub)    ///
    title("$title", $ttl) legend(order(1 "Women" 2 "Men") rows(1) $leg)          ///
    note("Bars: means, women left, men right. Lines: 95% intervals. Difference: women minus men." "$source", $nte) ///
    $look $size1
st_export bars
