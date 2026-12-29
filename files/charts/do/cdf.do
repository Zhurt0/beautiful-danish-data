* =====================================================================
* cdf.do   Cumulative distributions
* =====================================================================
* ANSWERS   Where in the distribution do two groups differ?
* EXAMPLE   Net wealth of people aged 35 to 44 and aged 55 to 64.
* DATA      One row per person, with the outcome and two groups.
* REGISTERS IND (wealth), BEF (age)
* METHOD    The share of each group at or below fixed round amounts. No
*           bin width shapes the picture as in a histogram. The log also
*           shows the Kolmogorov-Smirnov test (ksmirnov).
* READ IT   At any amount the height is the share who have that much or
*           less. The line further to the right belongs to the group with
*           more. The largest distance is marked.
* CAREFUL   A usual cumulative curve has a step for every single person
*           and may not leave a research server. Here every step holds at
*           least "minn" people: amounts with fewer are joined with the
*           next one. The ends of the axis are cut, the shares are not.
* RUN       do cdf.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 2 of: Kofoed, Michael S., Lucas Gebhart,
*           Dallas Gilmore, and Ryan Moschitto. 2024. "Zooming to
*           Class? Experimental Evidence on College Students’ Online
*           Learning during COVID-19." American Economic Review:
*           Insights 6 (3): 324–340.
*           https://doi.org/10.1257/aeri.20230077 Cite it if your
*           picture keeps them.
* OPTIONS   cumul makes the curve of single people (it comes with Stata).
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global income  "ind"            // yearly files: ind2022.dta ...
global people  "bef"            // yearly files: pnr alder
global year    2022
global y       "formrest_ny05"  // the outcome: net wealth without pensions
global scale   1000000          // divide the outcome by this
global a1      "35, 44"         // ages of the first group
global a2      "55, 64"         // ages of the second group
global low     -1               // the axis, in the unit of the picture
global high    6
global step    0.1              // distance between the amounts
global tick    1                // distance between the labels on x
global minn    5                // fewest people in a step
global title   "Net wealth of two age groups, $year"
global ytitle  "Percent of the group with this much or less"
global xtitle  "Net wealth without pensions, million kroner"
global unit    "million kroner"
global name1   "Aged 35 to 44"
global name2   "Aged 55 to 64"
global colours "35 31 32 | 129 130 133"
                                // as in Figure 2 of Kofoed et al. (2024)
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
st_file "$data/$income$year.dta" pnr $y
st_file "$data/$people$year.dta" pnr alder

* ---------------------------------------------------------------------
* 2. ONE ROW PER PERSON
* ---------------------------------------------------------------------
use pnr alder using "$data/$people$year.dta", clear
generate byte group = cond(inrange(alder, $a1), 1, cond(inrange(alder, $a2), 2, .))
keep if !missing(group)
merge 1:1 pnr using "$data/$income$year.dta", keep(match) keepusing($y) nogenerate
generate double y = $y / $scale
drop if missing(y)
tabulate group, summarize(y)
forvalues g = 1/2 {
    quietly count if group == `g'
    local N`g' = r(N)
    if r(N) < 50 st_stop Fewer than 50 people in a group. Take more ages or years.
}
ksmirnov y, by(group)

* ---------------------------------------------------------------------
* 3. THE SHARES at round amounts
* ---------------------------------------------------------------------
tempname R
tempfile steps
postfile `R' group x share n using `"`steps'"'
local K = round(($high - $low) / $step)
forvalues g = 1/2 {
    local before 0
    local last .
    forvalues k = 0/`=`K' - 1' {
        local x = $low + `k' * $step
        quietly count if group == `g' & y <= `x' + 1e-9
        local cum = r(N)
        * a step is written when it holds enough people, and when enough
        * people are left above it
        if `cum' - `before' >= $minn & `N`g'' - `cum' >= $minn {
            post `R' (`g') (`x') (100 * `cum' / `N`g'') (`cum' - `before')
            local before `cum'
            local last = 100 * `cum' / `N`g''
        }
    }
    if `last' == . st_stop A group has no step with $minn people. Change low, high or step.
    post `R' (`g') ($high) (`last') (.)            // the line runs flat to the end of the axis
}
postclose `R'
use `"`steps'"', clear
st_cells n
tabulate group
preserve
keep group x share
generate long k = round((x - $low) / $step)
reshape wide share x, i(k) j(group)
generate double gap = abs(share1 - share2)
quietly count if !missing(gap)
if r(N) == 0 st_stop The two groups share no amount on the axis. Change low, high or step.
gsort -gap
local gx = x1[1]
local g1 = share1[1]
local g2 = share2[1]
local gap = string(gap[1], "%3.0f")
restore
display as text "Largest distance: `gap' points at `gx'"

* ---------------------------------------------------------------------
* 4. THE PICTURE
* ---------------------------------------------------------------------
local at = $low + 0.5 * ($high - $low)
local gxs = string(`gx', "%9.3g")
local gxs = subinstr("`gxs'", ".", cond(abs(`gx') < 1, "0.", "."), 1)
sort group x
twoway (line share x if group == 1, connect(stairstep) lcolor($c1) lpattern($l1) lwidth($w)) ///
       (line share x if group == 2, connect(stairstep) lcolor($c2) lpattern($l2) lwidth($w)) ///
       (pcarrowi `g1' `gx' `g2' `gx', lcolor($ink) mcolor($ink) lwidth(medthick)),         ///
    text(20 `at' "Largest distance (arrow):" "`gap' points at `gxs' $unit", placement(e) $box) ///
    yline(50, lcolor($ref) lpattern(dash) lwidth($wref))                 ///
    xlabel($low($tick)$high, $xl) ylabel(0(25)100, $yl)                  ///
    xtitle("$xtitle", size($t1) color($ink)) ytitle("")                  ///
    title("$title", $ttl) subtitle("$ytitle", $sub)                      ///
    legend(order(1 "$name1" 2 "$name2") rows(1) $leg)                    ///
    note("Every step holds at least $minn people. The ends of the axis are cut." "$source", $nte) ///
    $look $size1
st_export cdf
