* =====================================================================
* event_study.do   Event study with intervals
* =====================================================================
* ANSWERS   Did the outcome move after the event, and was it flat before?
* EXAMPLE   Yearly wages of women around the birth of the first child.
* DATA      One row per person and year. A date of the event. Several
*           years before and after it. People without the event (yet).
* REGISTERS BEF (everybody, age and sex), FTBARN (children and their
*           parents), IND (income)
* METHOD    Births in different years are not thrown into one two-way
*           fixed effects regression. For each year in which first
*           children are born, the comparison is women of the same age
*           without a child until the window closes. Both sides come
*           from BEF, 31 December of the event year. The groups are
*           stacked, with weights that give both sides the same mix of
*           ages.
* READ IT   Each dot: the change since the year before the event, for
*           mothers minus the comparison group. Bars: 95% intervals,
*           standard errors clustered by person.
* CAREFUL   The comparison group is chosen by what happens later (no
*           child in the window). Say so in the paper. A child that is
*           not in FTBARN is not seen: its parent counts as childless.
* RUN       do event_study.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 1 of: Andersen, Steffen, Elin Colmsjö,
*           Gianpaolo Parise, and Kim Peijnenburg. 2026. "Breaking Bad:
*           How Health Shocks Prompt Crime." American Economic Journal:
*           Applied Economics 18 (1): 88–119.
*           https://doi.org/10.1257/app.20220769 Cite it if your
*           picture keeps them.
* OPTIONS   User commands that do parts of this: reghdfe, coefplot.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global people  "bef"            // yearly files: pnr koen foed_dag
global child   "ftbarn2025"     // register of children: foed_dag mor1 far1
global income  "ind"            // yearly files: ind2008.dta, ind2009.dta ...
global y       "loenmv_13"      // the outcome
global scale   1000             // divide the outcome by this
global sex     2                // whose event: 2 mothers, 1 fathers
global first   2013             // first and last year of the event
global last    2019
global pre     5                // years before and after in the window
global post    6
global agemin  20               // age in the year of the event
global agemax  40
global perone  20               // at most so many comparisons per mother
global minn    5                // fewest people behind a dot
global title   "Wages around the first birth"
global ytitle  "Change since the year before the birth, 1,000 kroner"
global xtitle  "Years since the birth of the first child"
global colours "49 47 48"
                                // as in Figure 1 of Andersen et al. (2026)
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
st_file "$data/$child.dta" foed_dag mor1 far1
local y0 = $first - $pre
local y1 = $last + $post
forvalues y = `y0'/`y1' {
    st_file "$data/$income`y'.dta" pnr $y
}
forvalues g = $first/$last {
    st_file "$data/$people`g'.dta" pnr koen foed_dag
}
if $pre < 2 st_stop You need at least two years before the event to see if the outcome was flat.

* ---------------------------------------------------------------------
* 2. THE EVENT: one row per person, with the year of the first child
* ---------------------------------------------------------------------
tempfile births people stack
local parent = cond($sex == 2, "mor1", "far1")
use foed_dag `parent' using "$data/$child.dta", clear
rename `parent' pnr
drop if pnr == ""
generate int event = year(foed_dag)
collapse (min) event, by(pnr)
save `"`births'"'

* ---------------------------------------------------------------------
* 3. THE STACK: for each event year the people with the event, and
*    those of the same age whose event comes after the window or never.
*    Everybody who lived in Denmark at the end of the event year.
* ---------------------------------------------------------------------
set seed 20260101
forvalues g = $first/$last {
    use pnr koen foed_dag using "$data/$people`g'.dta", clear
    keep if koen == $sex
    generate int born = year(foed_dag)
    keep if inrange(`g' - born, $agemin, $agemax)
    quietly merge 1:1 pnr using `"`births'"', keep(master match) keepusing(event) nogenerate
    keep pnr born event
    generate int  cohort = `g'
    generate byte treat  = event == `g'
    keep if treat | event > `g' + $post        // missing = no child seen
    if `g' > $first append using `"`stack'"'
    save `"`stack'"', replace
}
* At most $perone comparisons per mother in each cell of event year and
* year of birth, by lot. This keeps the file small in a full population.
generate double u = runiform()
bysort cohort born (treat u pnr): egen cell_t = total(treat)
by cohort born: generate long k = _n if !treat
keep if cell_t > 0 & (treat | k <= $perone * cell_t)
drop u k cell_t
save `"`stack'"', replace

* ---------------------------------------------------------------------
* 4. THE OUTCOME for the years of the window
* ---------------------------------------------------------------------
quietly count if treat
if r(N) == 0 st_stop Nobody has the event at these ages in these years. Widen the event years or the ages.
keep pnr
duplicates drop
save `"`people'"'
clear
tempfile inc
forvalues y = `y0'/`y1' {
    use pnr $y using "$data/$income`y'.dta", clear
    quietly merge 1:1 pnr using `"`people'"', keep(match) nogenerate
    generate int year = `y'
    if `y' > `y0' quietly append using `"`inc'"'
    quietly save `"`inc'"', replace
}
joinby pnr using `"`stack'"'
generate int t = year - cohort
keep if inrange(t, -$pre, $post)
generate double y = $y / $scale
drop if missing(y)
* Only people seen in every year of the window
bysort cohort pnr: keep if _N == $pre + $post + 1

* Weights: in each cell the comparisons count as much as the mothers
bysort cohort born: egen double n1 = total(treat)
by cohort born: egen double n0 = total(1 - treat)
keep if n1 > 0 & n0 > 0
generate double weight = cond(treat, 1, n1 / n0)

egen long id = group(cohort pnr)
egen byte one = tag(id)
quietly count if one & treat
local N1 = r(N)
quietly count if one & !treat
local N0 = r(N)
display as text "People with the event: `N1'. Comparison rows: `N0'."
if `N1' < 30 | `N0' < 30 st_stop Fewer than 30 people on one side. Widen the event years or the ages.

* ---------------------------------------------------------------------
* 5. THE ESTIMATES. Person effects, year effects by side; the year
*    before the event is the base. tt is t moved up, as Stata's dummies
*    cannot be negative.
* ---------------------------------------------------------------------
generate byte tt = t + $pre
local base = $pre - 1
xtset id tt
xtreg y ib`base'.tt##i.treat [pweight = weight], fe vce(cluster pnr)

* Were the years before flat? One joint test
local terms
forvalues k = 0/`=`base' - 1' {
    local terms `terms' `k'.tt#1.treat
}
testparm `terms'
local p_pre : display %4.2f r(p)

* The average effect of the years 1 to $post
local sum 0
forvalues k = `=$pre + 1'/`=$pre + $post' {
    local sum `sum' + `k'.tt#1.treat
}
lincom (`sum') / $post
local avg : display %5.1f r(estimate)
local avgse : display %4.1f r(se)
local small = min(`N1', `N0')
quietly summarize y if treat & t == -1
local ymean : display %5.0f r(mean)

* One row per dot
tempname R
tempfile dots
postfile `R' t b se n using `"`dots'"'
forvalues k = 0/`=$pre + $post' {
    if `k' == `base' {
        post `R' (-1) (0) (.) (`small')
        continue
    }
    * If Stata left another year out than the base, every dot is wrong
    if _se[`k'.tt#1.treat] == 0 st_stop Stata dropped an event year from the regression. Look at the table above.
    post `R' (`k' - $pre) (_b[`k'.tt#1.treat]) (_se[`k'.tt#1.treat]) (`small')
}
postclose `R'
use `"`dots'"', clear
generate lo = b - invnormal(0.975) * se
generate hi = b + invnormal(0.975) * se
st_cells n
list, noobs separator(0)

* ---------------------------------------------------------------------
* 6. THE PICTURE. The event line stands between the last year before
*    and the first year with the event. The base year is hollow. The
*    three lines of text start at the lower left: move them if your dots
*    are there.
* ---------------------------------------------------------------------
local who = cond($sex == 2, "mothers", "fathers")
quietly summarize lo
local low = r(min)
local text1 "Average of years 1 to $post: `=trim("`avg'")' (s.e. `=trim("`avgse'")')"
local text2 "Mean in the year before: `=trim("`ymean'")'"
local text3 "Test that all years before are zero: p = `p_pre'"
twoway (rcap lo hi t, lcolor($c1) lwidth($wci))                          ///
       (scatter b t if t != -1, msymbol(O) mcolor($c1) msize($ms))       ///
       (scatter b t if t == -1, msymbol(O) mlcolor($c1) mfcolor(white) msize($ms) mlwidth(medthick)), ///
    yline(0, lcolor($ref) lwidth($wref))                                 ///
    xline(-0.5, lcolor($ref) lwidth($wref) lpattern(dash))               ///
    text(`low' -$pre "`text1'" "`text2'" "`text3'", placement(ne) $box)       ///
    xlabel(-$pre(1)$post, $xl) ylabel(#6, $yl)                           ///
    xtitle("$xtitle", size($t1) color($ink))                             ///
    ytitle("") subtitle("$ytitle", $sub)                                 ///
    title("$title", $ttl) legend(off)                                    ///
    note("`N1' `who', births $first to $last. 95% intervals. Hollow dot: base year." "$source", $nte) ///
    $look $size1
st_export event_study
