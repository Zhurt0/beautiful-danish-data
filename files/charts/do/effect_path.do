* =====================================================================
* effect_path.do   Effect by age or time since the start
* =====================================================================
* ANSWERS   How does an effect or a gap grow or fade, year by year?
* EXAMPLE   Personal income of people with a higher education minus that
*           of people with a vocational education, at each age.
* DATA      One row per person and year, two groups, and a clock: age,
*           or years since a programme started.
* REGISTERS IND (income), BEF (age and sex), UDDA (education)
* METHOD    One regression per panel: income on age, on age times group
*           and on calendar year. Standard errors clustered by person.
* READ IT   The line is the gap at each age, the band its 95% interval.
*           Both panels have one scale, so they can be compared.
* CAREFUL   Here it is a gap and not an effect: nobody drew lots for
*           education. With a trial, put the treatment in "high" and the
*           years since the start in "clock"; the rest stays the same.
*           If you have years before the start, use event_study.do.
* RUN       do effect_path.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 4 of: Ager, Philipp, Marc Goñi, and Kjell G.
*           Salvanes. 2026. "Gender-Biased Technological Change:
*           Milking Machines and the Exodus of Women from Farming."
*           American Economic Review 116 (1): 246–286.
*           https://doi.org/10.1257/aer.20240167 Cite it if your
*           picture keeps them.
* OPTIONS   reghdfe is faster with many fixed effects; coefplot draws the points.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global income  "ind"            // yearly files: ind2008.dta ...
global people  "bef"            // yearly files: pnr koen alder
global educ    "udda"           // yearly files: pnr hfaudd
global levels  "hfaudd_levels"  // education code to level, see st_educ in _style.do
global y       "perindkialt_13" // the outcome
global scale   1000             // divide the outcome by this
global first   2016             // calendar years to pool
global last    2025
global agemin  24
global agemax  60
global minn    5                // fewest people behind a point
global title   "Higher minus vocational education: personal income by age"
global ytitle  "Gap in 1,000 kroner a year"
global xtitle  "Age"
global colours "35 31 32 | 0 163 99 | 219 33 41"
                                // panel 1, panel 2, the zero line
                                // as in Figure 4 of Ager et al. (2026)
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
    st_file "$data/$income`y'.dta" pnr $y
    st_file "$data/$people`y'.dta" pnr koen alder
    st_file "$data/$educ`y'.dta" pnr hfaudd
}

* ---------------------------------------------------------------------
* 2. ONE ROW PER PERSON AND YEAR
* ---------------------------------------------------------------------
tempfile all
forvalues y = $first/$last {
    use pnr koen alder using "$data/$people`y'.dta", clear
    keep if inrange(alder, $agemin, $agemax)
    quietly merge 1:1 pnr using "$data/$income`y'.dta", keep(match) keepusing($y) nogenerate
    quietly merge 1:1 pnr using "$data/$educ`y'.dta", keep(match) keepusing(hfaudd) nogenerate
    st_educ
    generate int year = `y'
    if `y' > $first quietly append using `"`all'"'
    quietly save `"`all'"', replace
}
keep if inlist(educ, 2, 3, 4)
generate byte high  = educ >= 3                     // the group that is compared
generate int  clock = alder                         // the clock on x
generate byte panel = cond(koen == 2, 1, 2) if inlist(koen, 1, 2)
generate double y = $y / $scale
drop if missing(y, panel)
egen long id = group(pnr)

* ---------------------------------------------------------------------
* 3. THE ESTIMATES: one gap for each year on the clock
* ---------------------------------------------------------------------
quietly summarize clock
local c0 = r(min)
local c1 = r(max)
tempname R
tempfile path
postfile `R' panel clock b se n using `"`path'"'
forvalues p = 1/2 {
    regress y ibn.clock ibn.clock#1.high i.year if panel == `p', noconstant vce(cluster id)
    forvalues c = `c0'/`c1' {
        * people, not rows, in the smaller of the two groups
        local n = .
        forvalues h = 0/1 {
            egen byte one = tag(id) if panel == `p' & clock == `c' & high == `h'
            quietly count if one == 1
            local n = min(`n', r(N))
            drop one
        }
        if `n' == 0 st_stop At some age one of the two groups is empty. Take a narrower range of ages.
        post `R' (`p') (`c') (_b[`c'.clock#1.high]) (_se[`c'.clock#1.high]) (`n')
    }
}
postclose `R'
use `"`path'"', clear
label define panel 1 "Women" 2 "Men"
label values panel panel
generate lo = b - invnormal(0.975) * se
generate hi = b + invnormal(0.975) * se
st_cells n
list, noobs sepby(panel)

* ---------------------------------------------------------------------
* 4. THE PICTURE: two panels on one scale
* ---------------------------------------------------------------------
local ticks = 5 * ceil(`c0' / 5)
twoway (rarea lo hi clock if panel == 1, color($p1) lwidth(none))        ///
       (rarea lo hi clock if panel == 2, color($p2) lwidth(none))        ///
       (connected b clock if panel == 1, lcolor($c1) mcolor($c1) msymbol($m1) msize(small) lwidth($w)) ///
       (connected b clock if panel == 2, lcolor($c2) mcolor($c2) msymbol($m2) msize(small) lwidth($w)), ///
    by(panel, rows(1) iscale(*1.2) legend(off) graphregion(color(white) margin(small)) ///
        title("$title", $ttl) subtitle("$ytitle", $sub)                  ///
        note("Line: gap at each age, years $first to $last. Band: 95% interval." "$source", $nte)) ///
    subtitle(, $strip) yline(0, lcolor($c3) lpattern(dash) lwidth($wref))              ///
    xlabel(`ticks'(5)`c1', $xl) ylabel(#6, $yl)                          ///
    xtitle("$xtitle", size($t1) color($ink)) ytitle("")                  ///
    plotregion(lstyle(none) margin(medsmall)) yscale(lcolor($ref)) xscale(lcolor($ref)) $size2
st_export effect_path
