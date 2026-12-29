* =====================================================================
* rd.do   Regression discontinuity
* =====================================================================
* ANSWERS   Does the outcome jump where a rule changes at a cutoff?
* EXAMPLE   Public pension and wages at age 65, in years when 65 was the
*           state pension age.
* DATA      One row per unit, a score with a known cutoff (here age in
*           months on 31 December) and the outcomes.
* REGISTERS BEF (date of birth), IND (pension and wages)
* METHOD    A straight line on each side inside the bandwidth, weights
*           that fall with the distance to the cutoff (triangular),
*           standard errors clustered by person. Dots are plain means.
* READ IT   The gap between the two lines at the cutoff is the estimate,
*           printed in each panel.
* CAREFUL   The bandwidth is set by hand: show others in an appendix.
*           The log counts people on each side: nobody can choose a date
*           of birth, but with other scores people may sort. Early
*           retirement pay is part of the pension variable, so the share
*           is not zero before 65. In Datamark the rule is built in and
*           holds for the whole year. Real yearly amounts mix the months
*           before and after the birthday, so there the change spreads
*           over the first 12 months to the right: set "skip" to 12, or
*           use a monthly register.
* RUN       do rd.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 4 of: Akhtari, Mitra, Diana Moreira, and Laura
*           Trucco. 2022. "Political Turnover, Bureaucratic Turnover,
*           and the Quality of Public Services." American Economic
*           Review 112 (2): 442–493.
*           https://doi.org/10.1257/aer.20171867 Cite it if your
*           picture keeps them.
* OPTIONS   rdrobust chooses the bandwidth and corrects the intervals.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global people  "bef"            // yearly files: pnr foed_dag
global income  "ind"            // yearly files: ind2010.dta ...
global y1      "offpens_efterlon_13"  // first outcome: any public pension
global y2      "loenmv_13"      // second outcome: wages
global first   2010             // years when the cutoff was the same for all
global last    2018
global cut     780              // the cutoff in months: 65 years
global width   36               // bandwidth in months on each side
global binw    3                // width of a dot in months
global skip    0                // months right of the cutoff that the lines leave out
global minn    5                // fewest people behind a dot
global title   "Around the state pension age"
global name1   "Received a public pension, percent"
global name2   "Wages, 1,000 kroner a year"
global xtitle  "Age on 31 December"
global colours "44 88 153 | 169 55 79"
                                // dots, lines
                                // as in Figure 4 of Akhtari et al. (2022)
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
if $skip < 0 | $skip > $width / 2 st_stop The months left out must lie between 0 and half the bandwidth.
if mod($width, $binw) st_stop The bandwidth must be a multiple of the width of a dot.
forvalues y = $first/$last {
    st_file "$data/$people`y'.dta" pnr foed_dag
    st_file "$data/$income`y'.dta" pnr $y1 $y2
}

* ---------------------------------------------------------------------
* 2. ONE ROW PER PERSON AND YEAR, with the distance to the cutoff
* ---------------------------------------------------------------------
tempfile all
forvalues y = $first/$last {
    use pnr foed_dag using "$data/$people`y'.dta", clear
    generate int x = ym(`y', 12) - mofd(foed_dag) - $cut   // 0 = turned 65 in December
    keep if x >= -$width & x < $width
    quietly merge 1:1 pnr using "$data/$income`y'.dta", keep(match) keepusing($y1 $y2) nogenerate
    if `y' > $first quietly append using `"`all'"'
    quietly save `"`all'"', replace
}
generate byte over = x >= 0
generate double out1 = 100 * ($y1 > 0) if !missing($y1)
generate double out2 = $y2 / 1000
egen long id = group(pnr)
display as text "Rows on each side of the cutoff (a jump here is a warning):"
tabulate over
quietly count if x >= $skip
local right = r(N)
quietly count if x < 0
if `right' < 100 | r(N) < 100 st_stop Fewer than 100 rows on one side. Take a wider bandwidth or more years.

* ---------------------------------------------------------------------
* 3. THE ESTIMATES
* ---------------------------------------------------------------------
* x + 0.5 is the middle of the month, so the cutoff lies between months
generate double dist = x + 0.5
generate double weight = 1 - abs(dist) / $width
forvalues k = 1/2 {
    regress out`k' i.over##c.dist [aweight = weight] if !(x >= 0 & x < $skip), vce(cluster id)
    local jump`k' = trim(string(_b[1.over], "%6.1f")) + " (s.e. " + trim(string(_se[1.over], "%5.1f")) + ")"
    local a`k' = _b[_cons]
    local b`k' = _b[dist]
    local c`k' = _b[_cons] + _b[1.over]
    local d`k' = _b[dist] + _b[1.over#c.dist]
}

* ---------------------------------------------------------------------
* 4. THE DOTS: means of $binw months, counted from the cutoff
* ---------------------------------------------------------------------
generate int bin = floor(x / $binw)
egen byte one = tag(id bin)
collapse (mean) out1 out2 (sum) n = one, by(bin)
generate double mid = (bin + 0.5) * $binw
st_cells n
list, noobs separator(0)

* ---------------------------------------------------------------------
* 5. THE PICTURE. Each line is fitted on its own side and stops at the
*    cutoff. The text stands in the corner that is empty: change "at".
* ---------------------------------------------------------------------
local at1 "0 $width"
local pos1 "nw"
quietly summarize out2
local at2 "0 -$width"
local pos2 "ne"
local ticks
forvalues m = -$width(12)$width {
    local ticks `ticks' `m' "`=($cut + `m') / 12'"
}
local left = cond($skip > 0, " Left out of the lines: the first $skip months after.", "")
forvalues k = 1/2 {
    twoway (scatter out`k' mid, msymbol(O) mcolor($c1) mlwidth(none) msize($ms)) ///
           (function y = `a`k'' + `b`k'' * x, range(-$width 0) n(2) lcolor($c2) lwidth(thick)) ///
           (function y = `c`k'' + `d`k'' * x, range(0 $width) n(2) lcolor($c2) lwidth(thick)), ///
        xline(0, lcolor($ref) lpattern(dash) lwidth($wref))              ///
        text(`at`k'' "Jump: `jump`k''" "Bandwidth: $width months", placement(`pos`k'') $box) ///
        xlabel(`ticks', $xl) ylabel(#6, $yl) yscale(range(0))            ///
        xtitle("$xtitle", size($t1) color($ink)) ytitle("")              ///
        subtitle("${name`k'}", $sub) legend(off) $look                   ///
        name(g`k', replace) nodraw
}
graph combine g1 g2, rows(1) graphregion(color(white) margin(small)) iscale(*1.15) ///
    title("$title", $ttl)                                                ///
    note("Dots: means of $binw months of age, $first to $last. Lines: weighted fits on each side.`left'" "$source", $nte) ///
    $size2
st_export rd
