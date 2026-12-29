* =====================================================================
* series_shock.do   Series around a dated shock
* =====================================================================
* ANSWERS   What did the raw numbers do when something happened?
* EXAMPLE   Prescriptions per day for diabetes medicine (ATC A10B, which
*           also holds the newer weight-loss injections) and, to compare,
*           cholesterol medicine (C10A), before and after January 2023.
* DATA      One row per event (a prescription, a job, a visit) with its
*           date, and the date of the shock.
* REGISTERS LMDB (prescriptions), BEF (number of people)
* METHOD    Counts per month, per day of the month and per person, as a
*           percent of the average of the $before months before. One
*           straight line on each side, by newey: its standard errors
*           allow a month to depend on the $lags months before it.
* READ IT   Dots are the months. The step between the two lines is the
*           message; the other series shows what a normal month does.
* CAREFUL   Datamark takes the yearly numbers from published tables, so
*           a change between two years falls on 1 January there. In the
*           real register the change comes on its own date. A picture of
*           two series is not yet a causal estimate.
* RUN       do series_shock.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 2 of: Tanaka, Shinsuke, Kensuke Teshima, and
*           Eric Verhoogen. 2022. "North-South Displacement Effects of
*           Environmental Regulation: The Case of Battery Recycling."
*           American Economic Review: Insights 4 (3): 271–288.
*           https://doi.org/10.1257/aeri.20210201 Cite it if your
*           picture keeps them.
* OPTIONS   None needed. lowess gives a curved line on each side.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global events  "lmdb"           // yearly files with one row per event: pnr eksd atc3
global people  "bef"            // yearly files, one row per person on 31 December
global date    "eksd"           // date of the event
global code    "atc3"           // variable that tells the two series apart
global code1   "A10B"           // the series that should react
global code2   "C10A"           // the series to compare with
global name1   "Diabetes medicine (A10B)"
global name2   "Cholesterol medicine (C10A)"
global shock   "2023m1"         // first month after the shock
global sname   "January 2023"   // its name on the picture
global before  24               // months before and after
global after   24
global lags    3                // months that may hang together, for the standard errors
global minn    5                // fewest people behind a dot
global title   "Prescriptions around a date"
global ytitle  "Prescriptions per day and person, average before = 100"
global colours "40 92 170 | 237 29 36"
                                // as in Figure 2 of Tanaka et al. (2022)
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
local m0 = tm($shock)
local m1 = `m0' - $before
local m2 = `m0' + $after - 1
local y1 = year(dofm(`m1'))
local y2 = year(dofm(`m2'))
if $before < 6 | $after < 6 st_stop You need at least six months on each side of the shock.
forvalues y = `y1'/`y2' {
    st_file "$data/$events`y'.dta" pnr $date $code
    st_file "$data/$people`y'.dta" pnr
}

* ---------------------------------------------------------------------
* 2. ONE ROW PER MONTH AND SERIES
* ---------------------------------------------------------------------
tempfile all
forvalues y = `y1'/`y2' {
    quietly describe using "$data/$people`y'.dta"
    local persons = r(N)
    use pnr $date $code using "$data/$events`y'.dta", clear
    generate byte series = 1 if $code == "$code1"
    replace series = 2 if $code == "$code2"
    drop if missing(series)
    generate int month = mofd($date)
    egen byte one = tag(pnr series month)              // n counts people, not events
    collapse (count) events = one (sum) n = one, by(series month)
    * months differ in length, years in the number of people
    generate double rate = events / (dofm(month + 1) - dofm(month)) / `persons'
    if `y' > `y1' quietly append using `"`all'"'
    quietly save `"`all'"', replace
}
keep if inrange(month, `m1', `m2')
quietly count if series == 1
if r(N) < $before + $after st_stop Series 1 has months without any event. Take a larger group or quarters.
quietly count if series == 2
if r(N) < $before + $after st_stop Series 2 has months without any event. Take a larger group or quarters.
st_cells n
generate byte after = month >= `m0'
generate double base = rate if !after
bysort series: egen double base_mean = mean(base)
generate double index = 100 * rate / base_mean

* ---------------------------------------------------------------------
* 3. A STRAIGHT LINE ON EACH SIDE, and the step between them
* ---------------------------------------------------------------------
generate int x = month - `m0'
generate double fit = .
tsset series month
forvalues s = 1/2 {
    newey index i.after##c.x if series == `s', lag($lags)
    predict double f if e(sample)
    replace fit = f if series == `s'
    drop f
    local step`s' : display %4.0f _b[1.after]
    local step`s'se : display %3.0f _se[1.after]
    foreach v in step`s' step`s'se {
        local `v' = trim("``v''")
    }
}
format month %tmCCYY
sort series month
list series month events n index fit, noobs sepby(series)

* ---------------------------------------------------------------------
* 4. THE PICTURE. Small dots for the months, thick lines for the fit.
*    The lines stop at the shock, they do not run through it.
* ---------------------------------------------------------------------
local lines
forvalues s = 1/2 {
    local lines `lines' (scatter index month if series == `s', msymbol(${m`s'}) mcolor(${c`s'}) mlwidth(none) msize(small))
    local lines `lines' (line fit month if series == `s' & !after, lcolor(${c`s'}) lpattern(${l`s'}) lwidth(thick))
    local lines `lines' (line fit month if series == `s' & after, lcolor(${c`s'}) lpattern(${l`s'}) lwidth(thick))
}
quietly summarize index
local top = r(max)
local ticks
forvalues y = `y1'/`y2' {
    local ticks `ticks' `=ym(`y', 1)'
}
twoway `lines',                                                          ///
    xline(`=`m0' - 0.5', lcolor($ref) lpattern(dash) lwidth($wref))      ///
    text(`top' `=`m0' - 1' "$sname", placement(w) size($t2) color($ink)) ///
    xlabel(`ticks', $xl) ylabel(#6, $yl) xtitle("") ytitle("")           ///
    subtitle("$ytitle", $sub) title("$title", $ttl)                      ///
    legend(order(2 "$name1, step `step1' (s.e. `step1se')" 5 "$name2, step `step2' (s.e. `step2se')") rows(2) $leg) ///
    note("Dots: months. Lines: straight fits on each side." "$source", $nte) ///
    $look $size1
st_export series_shock
