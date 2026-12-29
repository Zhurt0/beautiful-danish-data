* =====================================================================
* raincloud.do   Dots, box and density together
* =====================================================================
* ANSWERS   What do the values really look like: spread, heaps, tails?
* EXAMPLE   Average exam grade at the end of grade 9, by the education of
*           the mother.
* DATA      One row per person, with the outcome and a few groups.
* REGISTERS UDFK (grades), BEF (the mother), UDDA (her education)
* METHOD    For each group a density (kdensity), a box from the 25th to
*           the 75th percentile with the median, the mean, and single
*           persons as dots.
* READ IT   The hill shows the shape, the box the middle half, the dots
*           how many people stand behind both.
* CAREFUL   Dots are single persons. They are drawn only when the data
*           say that the people are made up: on real registers this file
*           leaves them out by itself. Percentiles are means of the "near"
*           people around them, so no number belongs to one person. Ask
*           for your project's rules on densities.
* RUN       do raincloud.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 1 of: Drupp, Moritz A., Frikk Nesje, and
*           Robert C. Schmidt. 2024. "Pricing Carbon: Evidence from
*           Expert Recommendations." American Economic Journal:
*           Economic Policy 16 (4): 68–99.
*           https://doi.org/10.1257/pol.20220571 Cite it if your
*           picture keeps them.
* OPTIONS   None needed. graph box is the plain box plot.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global grades  "udfk2026"       // one row per grade: pnr skoleaar proeveform
global exam    `"proeveform == "Bundne prøvefag" & grundskoleniveau == "FP9""'  // fixed exams of grade 9
global y       "grundskolekarakter"  // the grade
global people  "bef"            // yearly files: pnr mor_id
global educ    "udda"           // yearly files: pnr hfaudd
global levels  "hfaudd_levels"  // education code to level, see st_educ in _style.do
global first   2018             // years of the exam, in the summer
global last    2022
global least   4                // fewest grades behind an average
global dots    150              // dots per group, a random draw; 0 = none
global near    11               // people behind a percentile, an odd number
global seed    20260101
global minn    5                // fewest people behind any other number
global title   "Exam grades in grade 9 by the mother's education"
global xtitle  "Average of the fixed exams, Danish seven-point scale (-3 to 12)"
global ticks   "0 2 4 7 10 12"  // labels on x
global colours "221 99 40 | 37 160 109 | 107 108 178 | 231 41 138"
                                // one per group; the fourth is ours
                                // as in Figure 1 of Drupp et al. (2024)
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
if $near < $minn st_stop A percentile must rest on at least $minn people. Raise "near".
st_file "$data/$grades.dta" pnr skoleaar proeveform grundskoleniveau $y
forvalues y = $first/$last {
    st_file "$data/$people`y'.dta" pnr mor_id
    st_file "$data/$educ`y'.dta" pnr hfaudd
}

* ---------------------------------------------------------------------
* 2. ONE ROW PER PUPIL, with the mother's education in the exam year
* ---------------------------------------------------------------------
use if $exam using "$data/$grades.dta", clear
quietly count
if r(N) == 0 st_stop No row is left with these exams. Check the texts in the line "exam".
generate int year = real(substr(skoleaar, 6, 4))    // 2017/2018 ends in 2018
keep if inrange(year, $first, $last) & !missing($y)
collapse (mean) y = $y (count) grades = $y, by(pnr year)
keep if grades >= $least
bysort pnr (year): keep if _n == _N                  // the last exam of a pupil
tempfile pupils all
save `"`pupils'"'
forvalues y = $first/$last {
    use if year == `y' using `"`pupils'"', clear
    quietly merge 1:1 pnr using "$data/$people`y'.dta", keep(match) keepusing(mor_id) nogenerate
    quietly drop if mor_id == ""
    rename (pnr mor_id) (child pnr)
    quietly merge m:1 pnr using "$data/$educ`y'.dta", keep(match) keepusing(hfaudd) nogenerate
    st_educ
    if `y' > $first quietly append using `"`all'"'
    quietly save `"`all'"', replace
}
drop if missing(educ)
tabulate educ, summarize(y)

* ---------------------------------------------------------------------
* 3. DENSITY, BOX AND DOTS for each group. Group 1 stands at the top.
* ---------------------------------------------------------------------
local G 4
set seed $seed
generate double u = runiform()
sort educ y u
generate double base = `G' + 1 - educ                // height of the group on y
generate double grid = .
generate double hill = .
generate double foot = .
foreach s in p25 p50 p75 mean at {
    generate double `s' = .
}
if "$source" == " " & $dots > 0 {
    display as text "The data do not say that they are made up: no dots of single persons."
    global dots 0
}
local ylabs
local half = floor($near / 2)
tempfile people
forvalues g = 1/`G' {
    quietly count if educ == `g'
    local N`g' = r(N)
    if r(N) < 40 st_stop Fewer than 40 people in a group. Join groups or take more years.
    quietly summarize y if educ == `g'
    local m`g' = r(mean)
    by educ: generate long k = _n if educ == `g'
    foreach p in 2 25 50 75 98 {
        local r = min(max(round(`p' / 100 * `N`g''), `half' + 1), `N`g'' - `half')
        quietly summarize y if educ == `g' & inrange(k, `r' - `half', `r' + `half')
        local q`p' = r(mean)
    }
    drop k
    local b = `G' + 1 - `g'
    quietly replace p25 = `q25' in `g'
    quietly replace p50 = `q50' in `g'
    quietly replace p75 = `q75' in `g'
    quietly replace mean = `m`g'' in `g'
    quietly replace at = `b' in `g'
    display as text "Group `g': n = `N`g'', mean " %5.2f `m`g'' ", quartiles " %5.2f `q25' %6.2f `q50' %6.2f `q75'
    * the density at 60 points between the 2nd and the 98th percentile
    quietly generate double gx`g' = `q2' + (_n - 1) * (`q98' - `q2') / 59 in 1/60
    quietly kdensity y if educ == `g', at(gx`g') generate(gd`g') nograph
    local name : label educ `g'
    local ylabs `"`ylabs' `b' `""`name'" "n = `N`g''""'"'
}
* one height for all: the highest hill takes 0.36 of the way to the next group
local top 0
forvalues g = 1/`G' {
    quietly summarize gd`g'
    local top = max(`top', r(max))
}
local hills
forvalues g = 1/`G' {
    quietly generate double lo`g' = `G' + 1 - `g' + 0.12 in 1/60
    quietly generate double hi`g' = lo`g' + 0.36 * gd`g' / `top'
    local hills `hills' (rarea lo`g' hi`g' gx`g', sort fcolor(${c`g'}) lcolor(${c`g'}) lwidth(thin))
}
* the dots: a random draw, spread a little up and down
sort educ u
by educ: generate byte draw = _n <= $dots
generate double doty = base - 0.17 - 0.2 * runiform()
local rain
local boxes
forvalues g = 1/`G' {
    if $dots > 0 local rain `rain' (scatter doty y if draw & educ == `g', msymbol(o) mcolor(${h`g'}) mlwidth(none) msize(small))
    local boxes `boxes' (rbar p25 p75 at if at == `G' + 1 - `g', horizontal barwidth(0.14) fcolor(${h`g'}) lcolor($ink) lwidth(thin))
}
generate double lomid = at - 0.09
generate double himid = at + 0.09
local dotnote = cond($dots > 0, "Dots: up to $dots pupils drawn at random. ", "")

* ---------------------------------------------------------------------
* 4. THE PICTURE. Hill above, box in the middle, dots below.
* ---------------------------------------------------------------------
twoway `hills' `rain'                                                    ///
       `boxes'                                                           ///
       (rspike lomid himid p50, lcolor($ink) lwidth(thick))              ///
       (scatter at mean, msymbol(X) mcolor(black) msize(large)), ///
    ylabel(`ylabs', angle(0) labsize($t1) labcolor($ink) nogrid noticks) ///
    yscale(range(0.55 `=`G' + 0.55') lstyle(none)) ytitle("")            ///
    xlabel($ticks, labsize($t2) labcolor($ink) grid glcolor($grid) glwidth($wref) tlcolor($ref)) ///
    xtitle("$xtitle", size($t1) color($ink)) legend(off)                 ///
    title("$title", $ttl)                                                ///
    note("Box: middle half and median. Cross: mean. The hills end at the 2nd and 98th percentile." "`dotnote'Exams $first to $last." "$source", $nte) ///
    graphregion(color(white) margin(small)) plotregion(lstyle(none) margin(medsmall)) xscale(lcolor($ref)) $size1
st_export raincloud
