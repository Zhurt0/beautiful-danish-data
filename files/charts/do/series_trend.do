* =====================================================================
* series_trend.do   Long trends, several groups
* =====================================================================
* ANSWERS   How did a level, a share or a gap change over the years?
* EXAMPLE   Personal income by education, people aged 30 to 59, as a
*           percent of the average of everybody that age in the year.
* DATA      One row per person and year, with the outcome and a group.
* REGISTERS IND (income), BEF (age), UDDA (education)
* METHOD    Means by year and group. Dividing by the year's average
*           takes prices and general growth out, so no price index is
*           needed. No regression.
* READ IT   100 is the average of all. A line that falls loses ground
*           against the others; the group may still earn more kroner.
* CAREFUL   Groups change over time: who has only school in 2025 is not
*           who had it in 2008. This picture says nothing about causes.
* RUN       do series_trend.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 2 of: Kuruc, Kevin, Melissa LoPalo, and Sean
*           O'Connor. 2025. "The Willingness to Pay for a Cooler Day:
*           Evidence from 50 Years of Major League Baseball Games."
*           American Economic Journal: Applied Economics 17 (1):
*           126–159. https://doi.org/10.1257/app.20220606 Cite it if
*           your picture keeps them.
* OPTIONS   None needed.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global income  "ind"            // yearly files: ind2008.dta ...
global people  "bef"            // yearly files: pnr alder
global educ    "udda"           // yearly files: pnr hfaudd
global levels  "hfaudd_levels"  // education code to level, see st_educ in _style.do
global y       "perindkialt_13" // the outcome
global first   2008
global last    2025
global agemin  30
global agemax  59
global minn    5                // fewest people behind a point
global title   "Personal income by education"
global ytitle  "Percent of the average income of the year, ages $agemin to $agemax"
global colours "62 60 147 | 243 110 34 | 201 36 53 | 0 88 168"
                                // as in Figure 2 of Kuruc et al. (2025)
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
if $last - $first < 4 st_stop A trend needs at least five years. For two years use bars.
forvalues y = $first/$last {
    st_file "$data/$income`y'.dta" pnr $y
    st_file "$data/$people`y'.dta" pnr alder
    st_file "$data/$educ`y'.dta" pnr hfaudd
}

* ---------------------------------------------------------------------
* 2. ONE ROW PER YEAR AND GROUP
* ---------------------------------------------------------------------
tempfile all
forvalues y = $first/$last {
    use pnr alder using "$data/$people`y'.dta", clear
    keep if inrange(alder, $agemin, $agemax)
    quietly merge 1:1 pnr using "$data/$income`y'.dta", keep(match) keepusing($y) nogenerate
    quietly merge 1:1 pnr using "$data/$educ`y'.dta", keep(master match) keepusing(hfaudd) nogenerate
    st_educ
    quietly summarize $y
    generate double rel = 100 * $y / r(mean)
    drop if missing(educ, rel)
    collapse (mean) rel (count) n = rel, by(educ)
    generate int year = `y'
    if `y' > $first quietly append using `"`all'"'
    quietly save `"`all'"', replace
}
st_cells n
quietly tabulate educ
if r(r) < 2 st_stop Only one group is left. Widen the ages or change the groups.
if _N < r(r) * ($last - $first + 1) display as error "Some group has no point in some year. The line runs across the gap."
sort educ year
table year educ, contents(mean rel) format(%5.0f)

* ---------------------------------------------------------------------
* 3. THE PICTURE. Every line carries its name at its end, in place of a
*    legend. The names need room on the right: "room" is in years.
* ---------------------------------------------------------------------
local room = ceil(($last - $first) * 0.42)
decode educ, generate(name)
local tick = $last - mod($last - $first, 3)
local lines
local names
forvalues g = 1/4 {
    local lines `lines' (line rel year if educ == `g', lcolor(${c`g'}) lpattern(${l`g'}) lwidth($w))
    local names `names' (scatter rel year if educ == `g' & year == $last, msymbol(${m`g'}) mcolor(${c`g'}) msize($ms) mlabel(name) mlabcolor($ink) mlabsize($t1) mlabposition(3) mlabgap(2))
}
twoway `lines' `names',                                                  ///
    yline(100, lcolor($ref) lwidth($wref))                               ///
    text(100 $first "Average of all", placement(ne) size($t2) color(gs6)) ///
    xscale(range($first `=$last + `room'')) xlabel($first(3)`tick', $xl)  ///
    ylabel(#6, $yl) xtitle("") ytitle("") subtitle("$ytitle", $sub)      ///
    title("$title", $ttl) legend(off)                                    ///
    note("Means. Education is the highest completed in the year." "$source", $nte) ///
    $look $size1
st_export series_trend
