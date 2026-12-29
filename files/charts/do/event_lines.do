* =====================================================================
* event_lines.do   Paths around an event, several groups
* =====================================================================
* ANSWERS   Do groups take different paths after the same kind of event?
* EXAMPLE   Wages around the first birth: mothers in three education
*           groups, and all fathers in grey to compare.
* DATA      One row per person and year, a date of the event, a group
*           that is fixed before the event.
* REGISTERS FTBARN (children and their parents), IND (income),
*           UDDA (education), BEF (age)
* METHOD    Raw means. Each wage is first divided by the mean wage of
*           people aged 25 to 54 in the same year, which takes out prices
*           and general growth. Then each line is set to 100 in the year
*           before the event. The same people stand behind every point.
* READ IT   How far a line falls, and if it comes back to 100. Lines may
*           differ before the event too: look there first.
* CAREFUL   Raw paths also hold what comes with age. For an effect with
*           a comparison group and intervals use event_study.do.
* RUN       do event_lines.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 1 of: Bertheau, Antoine, Edoardo Maria Acabbi,
*           Cristina Barceló, Andreas Gulyas, Stefano Lombardi, and
*           Raffaele Saggio. 2023. "The Unequal Consequences of Job
*           Loss across Countries." American Economic Review: Insights
*           5 (3): 393–408. https://doi.org/10.1257/aeri.20220006 Cite
*           it if your picture keeps them.
* OPTIONS   None needed.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global child   "ftbarn2025"     // register of children: pnr foed_dag koen mor1 far1
global income  "ind"            // yearly files: ind2008.dta ...
global people  "bef"            // yearly files: pnr alder
global educ    "udda"           // yearly files: pnr hfaudd
global levels  "hfaudd_levels"  // education code to level, see st_educ in _style.do
global y       "loenmv_13"      // the outcome
global first   2012             // first and last year of the event
global last    2020
global pre     4                // years before and after in the window
global post    5
global minn    5                // fewest people behind a point
global title   "Wages around the first birth, by education of the mother"
global ytitle  "Wage relative to all aged 25 to 54, year before the birth = 100"
global xtitle  "Years since the birth of the first child"
global colours "32 64 154 | 0 142 71 | 184 41 47"
                                // as in Figure 1 of Bertheau et al. (2023)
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
st_file "$data/$child.dta" pnr foed_dag koen mor1 far1
local y0 = $first - $pre
local y1 = $last + $post
forvalues y = `y0'/`y1' {
    st_file "$data/$income`y'.dta" pnr $y
    st_file "$data/$people`y'.dta" pnr alder
}
forvalues y = `=$first - 1'/`=$last - 1' {
    st_file "$data/$educ`y'.dta" pnr hfaudd
}

* ---------------------------------------------------------------------
* 2. THE EVENT: one row per parent, with the year of the first child
* ---------------------------------------------------------------------
tempfile births parents all
forvalues s = 1/2 {
    local parent = cond(`s' == 2, "mor1", "far1")
    use foed_dag `parent' using "$data/$child.dta", clear
    rename `parent' pnr
    drop if pnr == ""
    generate int event = year(foed_dag)
    collapse (min) event, by(pnr)
    generate byte mother = `s' == 2
    if `s' == 2 append using `"`births'"'
    save `"`births'"', replace
}
* One row per person. Somebody can stand as mother of one child and as
* the other parent of another: the first birth counts
bysort pnr (event mother): keep if _n == 1
keep if inrange(event, $first, $last)
save `"`births'"', replace

* ---------------------------------------------------------------------
* 3. THE GROUP, as it was in the year before the event
* ---------------------------------------------------------------------
forvalues g = $first/$last {
    use if event == `g' using `"`births'"', clear
    quietly merge 1:1 pnr using "$data/$educ`=`g' - 1'.dta", keep(master match) keepusing(hfaudd) nogenerate
    st_educ
    if `g' > $first quietly append using `"`parents'"'
    quietly save `"`parents'"', replace
}
generate byte group = 4 if !mother                   // all fathers
replace group = 1 if mother & inlist(educ, 1, 2)
replace group = 2 if mother & educ == 3
replace group = 3 if mother & educ == 4
drop if missing(group)
save `"`parents'"', replace

* ---------------------------------------------------------------------
* 4. THE OUTCOME, relative to the year's mean wage
* ---------------------------------------------------------------------
forvalues y = `y0'/`y1' {
    use pnr $y using "$data/$income`y'.dta", clear
    quietly merge 1:1 pnr using "$data/$people`y'.dta", keep(match) keepusing(alder) nogenerate
    quietly summarize $y if inrange(alder, 25, 54)
    generate double rel = $y / r(mean)
    quietly merge 1:1 pnr using `"`parents'"', keep(match) keepusing(event group) nogenerate
    generate int t = `y' - event
    quietly keep if inrange(t, -$pre, $post) & !missing(rel)
    keep pnr group t rel
    if `y' > `y0' quietly append using `"`all'"'
    quietly save `"`all'"', replace
}
* The same people at every point
bysort pnr: keep if _N == $pre + $post + 1
collapse (mean) rel (count) n = rel, by(group t)
st_cells n
bysort group: egen double base = total(cond(t == -1, rel, .))
generate double index = 100 * rel / base
sort group t
quietly tabulate group
if r(r) < 4 st_stop One of the four groups has fewer than $minn people. Join groups or take more years.
list, noobs sepby(group)

* ---------------------------------------------------------------------
* 5. THE PICTURE. Grey for the comparison, colours for the groups. Names
*    stand at the end of the lines. Names that would touch are moved apart
*    by 5 percent of the height of the plot.
* ---------------------------------------------------------------------
generate str30 name = ""
replace name = "Mothers, no higher educ." if group == 1
replace name = "Mothers, short or medium" if group == 2
replace name = "Mothers, master or PhD" if group == 3
replace name = "All fathers" if group == 4
quietly summarize index
local gap = 0.05 * (r(max) - r(min))
generate double y_name = index if t == $post
sort y_name
replace y_name = max(y_name, y_name[_n - 1] + `gap') if _n > 1 & !missing(y_name)
sort group t
local lines
forvalues g = 1/3 {
    local lines `lines' (connected index t if group == `g', lcolor(${c`g'}) mcolor(${c`g'}) msymbol(${m`g'}) msize($ms) lwidth($w))
}
twoway (connected index t if group == 4, lcolor($ref) mcolor($ref) msymbol(O) msize(small) lwidth($w)) ///
       `lines'                                                           ///
       (scatter y_name t if t == $post, msymbol(none) mlabel(name) mlabcolor($ink) mlabsize($t2) mlabposition(3) mlabgap(3)), ///
    yline(100, lcolor($ref) lwidth($wref))                               ///
    xline(-0.5, lcolor($ref) lwidth($wref) lpattern(dash))               ///
    xscale(range(-$pre `=$post + 3.2')) xlabel(-$pre(1)$post, $xl)       ///
    ylabel(#6, $yl) xtitle("$xtitle", size($t1) color($ink)) ytitle("")  ///
    subtitle("$ytitle", $sub) title("$title", $ttl) legend(off)          ///
    note("Raw means, births $first to $last. The same people at every point." "$source", $nte) ///
    $look $size1
st_export event_lines
