* =====================================================================
* threshold_density.do   Distribution around a threshold
* =====================================================================
* ANSWERS   Do people pile up at, or avoid, a certain value?
* EXAMPLE   The woman's share of a couple's earnings, around one half.
*           Beside it the same women and men, paired at random.
* DATA      One row per unit and a score with a threshold that somebody
*           may care about.
* REGISTERS BEF (couples, age, sex), IND (earnings)
* METHOD    Counts in narrow bins of the score. A curve of the second
*           degree on each side inside the bandwidth, fitted to the
*           bins, robust standard error (HC3) of the jump. The random
*           pairs show what the two earnings distributions alone would
*           give: each woman gets a man whose own partner is of her age.
* READ IT   A drop at the line in the left panel, and none in the right
*           one, is what avoiding the threshold would look like.
* CAREFUL   The right panel is also a test of the curves: its jump should be
*           near zero. If not, the curves do not fit; a narrower
*           bandwidth may help. The test on bins is rough: use it to
*           look, not to conclude.
*           Couples with exactly one half are left out and counted in the
*           log. Round numbers make heaps that are no behaviour: check
*           other bin widths.
* RUN       do threshold_density.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 9 of: Zinovyeva, Natalia, and Maryna
*           Tverdostup. 2021. "Gender Identity, Coworking Spouses, and
*           Relative Income within Households." American Economic
*           Journal: Applied Economics 13 (4): 258–284.
*           https://doi.org/10.1257/app.20180542 Cite it if your
*           picture keeps them.
* OPTIONS   rddensity, a user command, tests the jump without bins.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global people  "bef"            // yearly files: pnr koen alder and the partner
global partner "e_faelle_id"    // the partner's person number
global income  "ind"            // yearly files: ind2022.dta ...
global y       "erhvervsindk_13"  // earnings, own business included
global year    2022
global agemin  25               // age of the woman
global agemax  59
global cut     0.5              // the threshold of the score
global binw    0.025            // width of a bin
global width   0.25             // bandwidth of the curves on each side
global reps    50               // rounds of random pairs
global seed    20260101
global minn    5                // fewest couples behind a dot
global title   "Who earns more in the couple, $year"
global ytitle  "Percent of couples in a bin of `=100 * $binw' percentage points"
global xtitle  "The woman's share of the couple's earnings"
global colours "116 190 234 | 63 99 124"
                                // dots, curves
                                // as in Figure 9 of Zinovyeva and Tverdostup (2021)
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
if abs($width / $binw - round($width / $binw)) > 1e-6 st_stop The bandwidth must be a multiple of the width of a bin.
st_file "$data/$people$year.dta" pnr koen alder $partner
st_file "$data/$income$year.dta" pnr $y

* ---------------------------------------------------------------------
* 2. ONE ROW PER COUPLE: a woman, her partner, both with earnings
* ---------------------------------------------------------------------
tempfile men couples pairs
use pnr koen using "$data/$people$year.dta", clear
keep if koen == 1
merge 1:1 pnr using "$data/$income$year.dta", keep(match) keepusing($y) nogenerate
rename (pnr $y) ($partner y_man)
keep $partner y_man
save `"`men'"'
use pnr koen alder $partner using "$data/$people$year.dta", clear
keep if koen == 2 & inrange(alder, $agemin, $agemax) & $partner != ""
merge 1:1 pnr using "$data/$income$year.dta", keep(match) keepusing($y) nogenerate
rename $y y_woman
merge m:1 $partner using `"`men'"', keep(match) nogenerate
keep if y_woman > 0 & y_man > 0 & !missing(y_woman, y_man)
quietly count
if r(N) < 500 st_stop Fewer than 500 couples. Take a wider range of ages or more years.
display as text "Couples with earnings on both sides: " r(N)
generate int band = floor(alder / 5)
keep y_woman y_man band
save `"`couples'"'

* The same women and men in random pairs, inside five-year age bands
set seed $seed
forvalues r = 1/$reps {
    use band y_man using `"`couples'"', clear
    generate double u = runiform()
    sort band u
    by band: generate long k = _n
    drop u
    tempfile shuffled
    quietly save `"`shuffled'"', replace
    use band y_woman using `"`couples'"', clear
    sort band, stable
    by band: generate long k = _n
    quietly merge 1:1 band k using `"`shuffled'"', assert(match) nogenerate
    if `r' > 1 quietly append using `"`pairs'"'
    quietly save `"`pairs'"', replace
}
generate byte panel = 2
append using `"`couples'"'
replace panel = 1 if missing(panel)
generate double score = y_woman / (y_woman + y_man)
quietly count if score == $cut & panel == 1
display as text "Couples exactly at the threshold, left out: " r(N)
drop if score == $cut

* ---------------------------------------------------------------------
* 3. COUNTS IN BINS that never cross the threshold, empty bins too
* ---------------------------------------------------------------------
generate int bin = floor((score - $cut) / $binw)
contract panel bin, freq(n)
fillin panel bin
replace n = 0 if _fillin
bysort panel: egen double total = total(n)
generate double share = 100 * n / total
generate double dist = (bin + 0.5) * $binw
generate double x = 100 * ($cut + dist)
generate byte over = dist > 0
label define panel 1 "Couples" 2 "The same people, paired at random"
label values panel panel
forvalues p = 1/2 {
    quietly count if panel == `p' & abs(dist) < $width & n >= $minn
    if r(N) < 8 st_stop Fewer than eight bins with enough couples near the threshold. Use wider bins.
    regress share i.over##c.dist##c.dist if panel == `p' & abs(dist) < $width, vce(hc3)
    local jump`p' = trim(string(_b[1.over], "%5.2f"))
    if `p' == 1 local jump1 "`jump1' (s.e. `=trim(string(_se[1.over], "%5.2f"))')"
    local a`p' = _b[_cons]
    local b`p' = _b[dist]
    local c`p' = _b[_cons] + _b[1.over]
    local d`p' = _b[dist] + _b[1.over#c.dist]
    local e`p' = _b[c.dist#c.dist]
    local f`p' = _b[c.dist#c.dist] + _b[1.over#c.dist#c.dist]
}
st_cells n
list panel x n share, noobs sepby(panel)
* The curves, over the bins they were fitted to
forvalues p = 1/2 {
    if `p' == 1 generate double fit = .
    foreach s in 0 1 {
        forvalues j = 0/20 {
            local t = `j' / 20 * cond(`s' == 0, -$width, $width)
            local N = _N + 1
            set obs `N'
            replace panel = `p' in `N'
            replace over = `s' in `N'
            replace x = 100 * ($cut + `t') in `N'
            replace fit = cond(`s' == 0, `a`p'' + `b`p'' * `t' + `e`p'' * (`t')^2, `c`p'' + `d`p'' * `t' + `f`p'' * (`t')^2) in `N'
        }
    }
}
generate str60 note = "Jump: `jump1'" if panel == 1
replace note = "Jump: `jump2'" if panel == 2
quietly summarize share
generate double notey = r(max) * 1.12
generate double notex = 2
bysort panel (fit): replace note = "" if _n > 1

* ---------------------------------------------------------------------
* 4. THE PICTURE
* ---------------------------------------------------------------------
local c = 100 * $cut
twoway (scatter share x, msymbol(O) mcolor($c1) mlwidth(none) msize($ms)) ///
       (line fit x if over == 0, sort lcolor($c2) lwidth(thick))         ///
       (line fit x if over == 1, sort lcolor($c2) lwidth(thick))         ///
       (scatter notey notex, msymbol(none) mlabel(note) mlabposition(3) mlabgap(0) mlabcolor($ink) mlabsize($t2)), ///
    by(panel, rows(1) iscale(*1.2) legend(off) graphregion(color(white) margin(small)) ///
        title("$title", $ttl) subtitle("$ytitle", $sub)                  ///
        note("Dots: bins. Curves: fits on each side of `c' percent. Women aged $agemin to $agemax, both partners with earnings." "$source", $nte)) ///
    subtitle(, $strip) xline(`c', lcolor($ref) lpattern(dash) lwidth($wref)) ///
    xlabel(0(25)100, $xl) ylabel(#5, $yl) yscale(range(0))               ///
    xtitle("$xtitle, percent", size($t1) color($ink)) ytitle("")         ///
    plotregion(lstyle(none) margin(medsmall)) yscale(lcolor($ref)) xscale(lcolor($ref)) $size2
st_export threshold_density
