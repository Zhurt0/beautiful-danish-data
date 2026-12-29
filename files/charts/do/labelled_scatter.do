* =====================================================================
* labelled_scatter.do   Scatter with named points
* =====================================================================
* ANSWERS   How do places compare on two measures, and which one is
*           where?
* EXAMPLE   Municipalities: share with a higher education and average
*           income. The area of a bubble is the number of people.
* DATA      One row per place with two measures, its size and its name.
* REGISTERS BEF (municipality, age), UDDA (education), IND (income)
* METHOD    Means per place. No model. The log shows the correlation,
*           with places counted by their size.
* READ IT   Find the named places first, then see how they lie in the
*           cloud of the others.
* CAREFUL   Name places, never single firms or people. Small places move
*           at random: leave out those under "minpop" and say so.
* RUN       do labelled_scatter.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 1 of: Clausing, Kimberly A., and Catherine
*           Wolfram. 2023. "Carbon Border Adjustments, Climate Clubs,
*           and Subsidy Races When Climate Policies Vary." Journal of
*           Economic Perspectives 37 (3): 137–162.
*           https://doi.org/10.1257/jep.37.3.137 Cite it if your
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
global people  "bef"            // yearly files: pnr alder and the place
global income  "ind"            // yearly files: ind2022.dta ...
global educ    "udda"           // yearly files: pnr hfaudd
global levels  "hfaudd_levels"  // education code to level, see st_educ in _style.do
global place   "kom"            // the place: code of the municipality
global names   "kom"            // a file with the code and the variable name
global y       "perindkialt_13" // the measure on y
global scale   1000             // divide it by this
global year    2022
global agemin  25
global agemax  64
global minpop  25               // smallest place that is shown, in people
global named   "101 147 157 461 751 851"  // codes of the places with a name
global left    "461 851"        // those whose name stands on the left of the dot
global key     "50 200 500"     // sizes in the key
global title   "Education and income in the municipalities, $year"
global ytitle  "Average personal income, 1,000 kroner, ages $agemin to $agemax"
global xtitle  "Percent with a higher education"
global colours "6 76 161"
                                // the named places
                                // as in Figure 1 of Clausing and Wolfram (2023)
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
st_file "$data/$people$year.dta" pnr alder $place
st_file "$data/$income$year.dta" pnr $y
st_file "$data/$educ$year.dta" pnr hfaudd
st_file "$data/$names.dta" $place name

* ---------------------------------------------------------------------
* 2. ONE ROW PER PLACE
* ---------------------------------------------------------------------
use pnr alder $place using "$data/$people$year.dta", clear
keep if inrange(alder, $agemin, $agemax)
merge 1:1 pnr using "$data/$income$year.dta", keep(match) keepusing($y) nogenerate
merge 1:1 pnr using "$data/$educ$year.dta", keep(match) keepusing(hfaudd) nogenerate
st_educ
generate double high = 100 * (educ >= 3) if !missing(educ)
generate double y = $y / $scale
drop if missing(high, y, $place)
collapse (mean) high y (count) n = y, by($place)
merge 1:1 $place using "$data/$names.dta", keep(master match) keepusing(name)
quietly count if _merge == 1
if r(N) > 0 display as error "Places without a name in the file $names: " r(N)
drop _merge
quietly count if n < $minpop
display as text "Taken out: " r(N) " places with fewer than $minpop people."
local left = r(N)
drop if n < $minpop
quietly count
if r(N) < 10 st_stop Fewer than ten places are left. Lower "minpop" or use larger places.
local places = r(N)
correlate y high [aweight = n]
generate byte named = 0
foreach p of global named {
    quietly count if $place == `p'
    if r(N) == 0 display as error "The place `p' is not in the picture."
    quietly replace named = 1 if $place == `p'
}
generate byte where = 2                              // the clock: 2 right, 10 left
foreach p of global left {
    quietly replace where = 10 if $place == `p'
}
list name high y n if named, noobs separator(0)
if strpos("$source", "Made-up") global source "$source The names are real, the values are not."

* ---------------------------------------------------------------------
* 3. THE KEY. The bubbles of the key are rows of the same data, so that
*    Stata draws them on the same scale. They stand in the lower right.
* ---------------------------------------------------------------------
quietly summarize high
local x0 = r(min)
local dx = r(max) - r(min)
quietly summarize y
local y0 = r(min)
local dy = r(max) - r(min)
generate str40 size = ""
local i 0
foreach k of global key {
    local N = _N + 1
    set obs `N'
    quietly replace n = `k' in `N'
    quietly replace high = `x0' + (0.80 + 0.09 * `i') * `dx' in `N'
    quietly replace y = `y0' + 0.02 * `dy' in `N'
    quietly replace size = "`k'" in `N'
    local ++i
}
local kx = `x0' + 0.89 * `dx'
local ky = `y0' + 0.15 * `dy'
gsort -n                                             // small bubbles on top

* ---------------------------------------------------------------------
* 4. THE PICTURE. Grey for all, one colour for the named places.
* ---------------------------------------------------------------------
twoway (scatter y high [aweight = n], msymbol(O) mfcolor("gs8%35") mlcolor(gs8) mlwidth(vthin) msize(*0.6)) ///
       (scatter y high if named == 1, msymbol(O) mcolor($c1) msize(small) mlabel(name) mlabvposition(where) mlabcolor($c1) mlabsize($t1)) ///
       (scatter y high if size != "", msymbol(none) mlabel(size) mlabposition(6) mlabgap(3) mlabcolor($ink) mlabsize($t2)), ///
    text(`ky' `kx' "People behind a bubble", size($t2) color($ink))      ///
    xlabel(#6, $xl) ylabel(#6, $yl) yscale(range(`=`y0' - 0.1 * `dy'')) xscale(range(`=`x0' + 1.05 * `dx'')) ///
    xtitle("$xtitle", size($t1) color($ink)) ytitle("")                  ///
    title("$title", $ttl) subtitle("$ytitle", $sub) legend(off)          ///
    note("`places' places. Left out: `left' with fewer than $minpop people. The axes do not start at zero." "$source", $nte) ///
    $look $size1
st_export labelled_scatter
