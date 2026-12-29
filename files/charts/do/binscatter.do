* =====================================================================
* binscatter.do   Binned scatter with a fit, by group
* =====================================================================
* ANSWERS   What shape does the relation between two variables have?
* EXAMPLE   Income rank of grown-up children against the income rank of
*           their parents, for daughters and sons.
* DATA      One row per person with both variables and a group.
* REGISTERS BEF (who is whose parent), IND (income)
* METHOD    Ranks from 0 to 100 inside each year of birth of the child.
*           Dots are means of $bins equal groups of the parents' rank. The
*           line and the slope come from all persons, not from the dots.
*           Standard errors clustered by mother, as siblings share the
*           income of their parents.
* READ IT   Slope 0: parents' income tells nothing. Slope 1 (grey line):
*           ranks are handed on in full.
* CAREFUL   The dots hide the spread: people differ far more than the
*           dots do. Without controls. With controls: regress both sides
*           on them, add the means back and bin the residuals. In Datamark
*           the slopes are close to zero: parents and children are linked,
*           their incomes hardly.
* RUN       do binscatter.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 3 of: Bloom, Nicholas, Leonardo Iacovone,
*           Mariana Pereira-López, and John Van Reenen. 2026.
*           "Management and Misallocation in Mexico." American Economic
*           Journal: Macroeconomics 18 (2): 429–456.
*           https://doi.org/10.1257/mac.20220034 Cite it if your
*           picture keeps them.
* OPTIONS   binscatter or binsreg.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global people  "bef2025"        // pnr koen foed_dag mor_id far_id
global income  "ind"            // yearly files: ind2008.dta ...
global y       "perindkialt_13" // income of both generations
global born1   1980             // years of birth of the children
global born2   1995
global kid1    2023             // years over which the child's income is averaged
global kid2    2025
global par1    2008             // the same for the parents
global par2    2012
global bins    10               // dots per group
global minn    5                // fewest people behind a dot
global title   "Income rank of children and of their parents"
global ytitle  "Mean income rank of the child, 0 to 100"
global xtitle  "Income rank of the parents, 0 to 100"
global colours "36 75 131 | 52 153 97"
                                // as in Figure 3 of Bloom et al. (2026)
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
st_file "$data/$people.dta" pnr koen foed_dag mor_id far_id
foreach y of numlist $par1/$par2 $kid1/$kid2 {
    st_file "$data/$income`y'.dta" pnr $y
}

* ---------------------------------------------------------------------
* 2. MEAN INCOME PER PERSON, for the years of the parents and of the
*    children
* ---------------------------------------------------------------------
tempfile parents kids
foreach who in par kid {
    clear
    tempfile sum
    forvalues y = ${`who'1}/${`who'2} {
        use pnr $y using "$data/$income`y'.dta", clear
        if `y' > ${`who'1} quietly append using `"`sum'"'
        quietly save `"`sum'"', replace
    }
    collapse (mean) inc = $y, by(pnr)
    if "`who'" == "par" save `"`parents'"'
    else save `"`kids'"'
}

* ---------------------------------------------------------------------
* 3. ONE ROW PER CHILD, with the mean income of mother and father
* ---------------------------------------------------------------------
use pnr koen foed_dag mor_id far_id using "$data/$people.dta", clear
generate int born = year(foed_dag)
keep if inrange(born, $born1, $born2) & mor_id != "" & far_id != ""
merge 1:1 pnr using `"`kids'"', keep(match) nogenerate
rename (pnr inc) (child inc_child)
foreach p in mor far {
    rename `p'_id pnr
    merge m:1 pnr using `"`parents'"', keep(master match) nogenerate
    rename (pnr inc) (`p'_id inc_`p')
}
keep if !missing(inc_child, inc_mor, inc_far)
quietly count
if r(N) < 10 * $bins st_stop Fewer than 10 children per dot. Take more years of birth or fewer bins.
generate double inc_par = inc_mor + inc_far

* Ranks inside the year of birth, so that age plays no part
foreach v in par child {
    bysort born: egen double r = rank(inc_`v')
    by born: egen long m = count(inc_`v')
    generate double rank_`v' = 100 * (r - 0.5) / m
    drop r m
}
generate byte group = cond(koen == 2, 1, 2) if inlist(koen, 1, 2)  // 1 daughters, 2 sons
egen long family = group(mor_id)

* ---------------------------------------------------------------------
* 4. SLOPES FROM ALL PERSONS, then the means of the bins
* ---------------------------------------------------------------------
forvalues g = 1/2 {
    quietly count if group == `g'
    if r(N) < 10 * $bins st_stop Fewer than 10 people per dot in group `g'. Take more years of birth or fewer bins.
    regress rank_child rank_par if group == `g', vce(cluster family)
    local a`g' = _b[_cons]
    local b`g' = _b[rank_par]
    local slope`g' = string(_b[rank_par], "%4.2f") + " (s.e. " + string(_se[rank_par], "%4.2f") + ")"
}
generate byte bin = .
forvalues g = 1/2 {
    xtile q = rank_par if group == `g', nquantiles($bins)
    replace bin = q if group == `g'
    drop q
}
drop if missing(bin)
collapse (mean) rank_child rank_par (count) n = rank_child, by(group bin)
st_cells n
list, noobs sepby(group)

* ---------------------------------------------------------------------
* 5. THE PICTURE
* ---------------------------------------------------------------------
twoway (function y = x, range(0 100) n(2) lcolor($ref) lwidth($wref))         ///
       (function y = `a1' + `b1' * x, range(0 100) n(2) lcolor($c1) lpattern($l1) lwidth($w)) ///
       (function y = `a2' + `b2' * x, range(0 100) n(2) lcolor($c2) lpattern($l2) lwidth($w)) ///
       (scatter rank_child rank_par if group == 1, msymbol($m1) mcolor($c1) msize($ms))  ///
       (scatter rank_child rank_par if group == 2, msymbol($m2) mcolor($c2) msize($ms)), ///
    text(92 86 "Same rank" "as the parents", placement(w) size($t2) color(gs6) justification(right)) ///
    xlabel(0(20)100, $xl) ylabel(0(20)100, $yl)                          ///
    xtitle("$xtitle", size($t1) color($ink)) ytitle("")                  ///
    subtitle("$ytitle", $sub) title("$title", $ttl)                      ///
    legend(order(4 "Daughters, slope `slope1'" 5 "Sons, slope `slope2'") rows(1) $leg) ///
    note("Dots: means of $bins equal groups. Children born $born1 to $born2." "$source", $nte) ///
    $look $size1
st_export binscatter
