* =====================================================================
* Exercise 1. The child penalty.  SOLUTION (complete version)
* =====================================================================
* After: Kleven, Landais and Sogaard (2019), "Children and Gender
* Inequality: Evidence from Denmark", American Economic Journal: Applied
* Economics 11(4), pages 181-209. The method is on pages 187-188.
*
* The data are the sandbox: a MADE-UP population of 100,000 people, spread
* over Denmark's municipalities. The files have the shape of Danish
* register files, but no real person is in them.
* Nothing you find here is evidence about Denmark.
*
* To run: set the folder in step 0 and run the whole file. To run it
* without editing, set the environment variables EX1_DATA (folder with
* the data) and EX1_OUT (folder for the results) before starting Stata.
*
* File and variable names are exactly those of the download. The same
* names are used in the real registers.
* =====================================================================

version 15
clear all
set more off
set linesize 120       // wide enough for the tables of step 7

* ---------------------------------------------------------------------
* 0. SETUP. Change one line: the folder with the sandbox's Stata files
*    (the .dta files of two downloads, population and income, put
*    together: bef2007.dta, ind2008.dta and so on).
* ---------------------------------------------------------------------
global data "C:/data/datamark-stata"
global out  "."        // results are saved here. "." is the current folder
if "`: environment EX1_DATA'" != "" global data "`: environment EX1_DATA'"
if "`: environment EX1_OUT'"  != "" global out  "`: environment EX1_OUT'"

capture confirm file "$data/bef2007.dta"
if _rc {
    display as error "bef2007.dta is not in $data. Set the folder in step 0."
    exit 601
}

* The files carry a label that says which version they are. We keep it
* for the note under the figure.
use "$data/bef2007.dta" in 1, clear
global datalabel : data label
display "$datalabel"

* ---------------------------------------------------------------------
* 1. THE PEOPLE. bef is the population register: one file per year, one
*    row per person who lives in the sandbox on 31 December. We stack all
*    years and keep one row per person.
*      pnr       the person's number (links all registers)
*      foed_dag  date of birth
*      koen      sex: 1 = man, 2 = woman
*      mor_id    the pnr of the person's mother ("" if unknown)
*      far_id    the pnr of the person's father ("" if unknown)
* ---------------------------------------------------------------------
clear
forvalues y = 2007/2025 {
    append using "$data/bef`y'.dta", keep(pnr foed_dag koen mor_id far_id)
}
bysort pnr: keep if _n == 1
count
save "$out/ex1_people.dta", replace

* ---------------------------------------------------------------------
* 2. THE FIRST CHILD. There is no file of births. The link sits in the
*    child's own row: mor_id and far_id. So we turn the list of people
*    into a list of (parent, child's year of birth), once through the
*    mother and once through the father. A parent's first child is the
*    child with the earliest year of birth.
* ---------------------------------------------------------------------
* 2a. One row per child and mother
use "$out/ex1_people.dta", clear
generate child_year = year(foed_dag)
keep mor_id child_year
rename mor_id parent
save "$out/ex1_links.dta", replace

* 2b. The same through the father, put under the mothers' rows
use "$out/ex1_people.dta", clear
generate child_year = year(foed_dag)
keep far_id child_year
rename far_id parent
append using "$out/ex1_links.dta"
drop if parent == ""

* 2c. One row per parent: the earliest year of birth among the children
collapse (min) first_year = child_year, by(parent)

* 2d. Add the parent's own sex and date of birth. Many people in
*     the sandbox have a mother or a father who is in no bef file: someone
*     who was not there on any 31 December from 2007 to 2025.
*     Such a parent has no sex, no date of birth and no income in the
*     files, and drops out here. We count them before we drop them.
rename parent pnr
merge 1:1 pnr using "$out/ex1_people.dta", keep(master match) ///
    keepusing(koen foed_dag)
quietly count if _merge == 1
display "Parents who are in no bef file (dropped): " r(N)
keep if _merge == 3
drop _merge
label variable first_year "Year of birth of the first child"
label define ex1_koen 1 "1 man" 2 "2 woman"
label values koen ex1_koen
tabulate koen
tabulate first_year koen if first_year >= 2008
save "$out/ex1_parents.dta", replace

* ---------------------------------------------------------------------
* 3. EARNINGS. ind is the income register: one file per year, one row
*    per person aged 15 or more.
*      loenmv_13  wages before tax, in kroner, for the whole year. In
*                 the sandbox a year with leave after a birth has lower
*                 wages. Public transfers are another variable of ind
*                 (off_overforsel_13); they are not part of loenmv_13.
*    The year is not a variable in the files. It is in the file name,
*    so we add it while we stack. Then we keep the parents.
* ---------------------------------------------------------------------
clear
generate int year = .
forvalues y = 2008/2025 {
    append using "$data/ind`y'.dta", keep(pnr loenmv_13)
    replace year = `y' if year == .
}
merge m:1 pnr using "$out/ex1_parents.dta", keep(match) nogenerate

* ---------------------------------------------------------------------
* 4. EVENT TIME. Event time counts years from the birth of the first
*    child: 0 is the year of the birth, -1 the year before, 10 is ten
*    years after (paper, page 187).
* ---------------------------------------------------------------------
generate t   = year - first_year
generate age = year - year(foed_dag)
keep if inrange(t, -5, 10)
* Stata's i. dummies cannot be negative, so the regression uses t + 5.
* tt = 4 is event time -1, the year before the birth.
generate tt  = t + 5

* A look at the sample: the rows, the rows at each event time, and the
* parents by sex (egen tag marks one row of each parent).
count
tabulate t koen
egen byte one = tag(pnr)
tabulate koen if one
drop one
save "$out/ex1_sample.dta", replace

* ---------------------------------------------------------------------
* 5. THE REGRESSION. Equation (1) of the paper (page 187), run for women
*    and for men apart:
*        earnings = event-time dummies + age dummies + year dummies
*    The dummy of event time -1 is left out, so every coefficient is a
*    difference from the year before the birth (page 188).
*    Earnings are in kroner, not in logs, so people with zero earnings
*    stay in (page 188). Standard errors are robust (page 190).
* ---------------------------------------------------------------------
generate double alpha  = .      // the event-time coefficient, in kroner
generate double se     = .      // its standard error
generate double ytilde = .      // predicted earnings WITHOUT the child

foreach s in 2 1 {              // 2 = women first, then 1 = men
    display _newline "===== koen = `s' ====="

    regress loenmv_13 ib4.tt i.age i.year if koen == `s', vce(robust)

    * Copy the 16 coefficients into the data, each to its event time.
    * The left-out year gets 0.
    quietly forvalues k = 0/15 {
        replace alpha = _b[`k'.tt]  if koen == `s' & tt == `k'
        replace se    = _se[`k'.tt] if koen == `s' & tt == `k'
    }

    * Predicted earnings without the child: the prediction of the
    * regression minus the part that belongs to the event-time dummy.
    * What is left is the part explained by age and year (page 188).
    quietly predict double yhat if e(sample)
    quietly replace ytilde = yhat - alpha if koen == `s'
    drop yhat

    * For step 7: the average of event times 5 to 10 (tt = 10 to 15),
    * each coefficient divided by the women's predicted earnings at that
    * event time. lincom gives the standard error of such a sum.
    * The six weights w10 to w15 are made in the women's round and used
    * again in the men's round: equation (2) divides the men's
    * coefficients by the WOMEN's predicted earnings too. That is why
    * women come first in the loop.
    if `s' == 2 {
        forvalues k = 10/15 {
            summarize ytilde if koen == 2 & tt == `k', meanonly
            local w`k' = 100 / (6 * r(mean))
        }
    }
    quietly lincom `w10'*10.tt + `w11'*11.tt + `w12'*12.tt + `w13'*13.tt ///
         + `w14'*14.tt + `w15'*15.tt
    scalar avg`s'   = r(estimate)
    scalar avgse`s' = r(se)
}

* ---------------------------------------------------------------------
* 6. FROM KRONER TO PERCENT. One row per sex and event time, then the
*    paper's formula (page 188):
*        percent = 100 * coefficient / mean predicted earnings without
*                  the child, at that event time
* ---------------------------------------------------------------------
collapse (mean) alpha se ytilde (count) n = loenmv_13, by(koen t)

generate double pct    = 100 * alpha / ytilde
generate double pct_lo = 100 * (alpha - 1.96 * se) / ytilde
generate double pct_hi = 100 * (alpha + 1.96 * se) / ytilde

* Put women and men side by side: one row per event time.
* After this, names end in _w for women and _m for men.
generate sex = cond(koen == 2, "_w", "_m")
drop koen
reshape wide alpha se ytilde n pct pct_lo pct_hi, i(t) j(sex) string

* The child penalty, equation (2) of the paper (page 188): how far women
* fall behind men, as a percent of women's predicted earnings without
* the child.
generate double penalty    = 100 * (alpha_m - alpha_w) / ytilde_w
generate double penalty_se = 100 * sqrt(se_m^2 + se_w^2) / ytilde_w
generate double penalty_lo = penalty - 1.96 * penalty_se
generate double penalty_hi = penalty + 1.96 * penalty_se

* ---------------------------------------------------------------------
* 7. THE NUMBERS TO REPORT
* ---------------------------------------------------------------------
format pct* penalty* %7.1f
format alpha* se* ytilde* %10.0f
list t n_w pct_w pct_lo_w pct_hi_w n_m pct_m pct_lo_m pct_hi_m, ///
    noobs separator(0)
list t penalty penalty_lo penalty_hi, noobs separator(0)

display _newline "RESULTS (percent; +/- is half of the 95% band)"
foreach k in 0 10 {
    foreach g in w m {
        local who = cond("`g'" == "w", "mothers", "fathers")
        summarize pct_`g' if t == `k', meanonly
        local p = r(mean)
        summarize se_`g' if t == `k', meanonly
        local h = r(mean)
        summarize ytilde_`g' if t == `k', meanonly
        local h = 196 * `h' / r(mean)
        display "  `who' at event time " %2.0f `k' ":             " ///
            %6.1f `p' "  +/- " %4.1f `h'
    }
}
summarize penalty if t == 10, meanonly
local p10 = r(mean)
summarize penalty_se if t == 10, meanonly
local h10 = 1.96 * r(mean)
display "  child penalty at event time 10:       " %6.1f `p10' ///
    "  +/- " %4.1f `h10'
* The average of event times 5 to 10 is steadier than one single year.
* (This average is our addition. The paper reports event time 10.)
local pavg = avg1 - avg2
local havg = 1.96 * sqrt(avgse1^2 + avgse2^2)
display "  child penalty, average of 5 to 10:    " %6.1f `pavg' ///
    "  +/- " %4.1f `havg'

* ---------------------------------------------------------------------
* 8. THE FIGURE AND THE TABLE
* ---------------------------------------------------------------------
twoway (rarea pct_lo_w pct_hi_w t, color("200 60 60%25") lwidth(none))  ///
       (rarea pct_lo_m pct_hi_m t, color("40 90 160%25") lwidth(none))  ///
       (connected pct_w t, lcolor("200 60 60") mcolor("200 60 60")      ///
            msymbol(O))                                                 ///
       (connected pct_m t, lcolor("40 90 160") mcolor("40 90 160")      ///
            msymbol(T)),                                                ///
    xline(-0.5, lpattern(dash) lcolor(gs8)) yline(0, lcolor(gs8))       ///
    xlabel(-5(1)10) ylabel(, angle(0) format(%9.0f))                    ///
    xtitle("Years since the birth of the first child")                  ///
    ytitle("Effect on earnings, % of predicted earnings")              ///
    legend(order(3 "Mothers" 4 "Fathers") rows(1) position(6))          ///
    title("Earnings around the first child")                            ///
    note("Shaded: 95% bands, robust standard errors."                   ///
         "Made-up data, not evidence about Denmark. Files:"                  ///
         "$datalabel")
graph export "$out/ex1_figure_stata.png", replace width(1600)

order t n_w alpha_w se_w ytilde_w pct_w pct_lo_w pct_hi_w ///
        n_m alpha_m se_m ytilde_m pct_m pct_lo_m pct_hi_m ///
        penalty penalty_se penalty_lo penalty_hi
format alpha* se* ytilde* pct* penalty* %18.0g
export delimited using "$out/ex1_coefficients_stata.csv", replace

* ---------------------------------------------------------------------
* 9. THE ANSWERS TO THE TWO EXTRA TASKS (handout, section 9)
*    (a) standard errors clustered by person: they allow the years of
*        one person to be related. The main run keeps robust errors, as
*        the paper does (page 190).
*    (b) the paper's balanced sample: only parents with earnings in all
*        16 years from -5 to 10 (page 187). It is not the main sample
*        here: with files from 2008 to 2025 it holds births of three
*        years only (2013, 2014 and 2015), so event time, age and
*        calendar year can hardly be told apart.
*    Each prints the same numbers as step 7, by the same formulas.
* ---------------------------------------------------------------------
capture program drop ex1_extra
program define ex1_extra
    args vce
    quietly foreach s in 2 1 {
        regress loenmv_13 ib4.tt i.age i.year if koen == `s', vce(`vce')
        scalar n`s' = e(N)
        tempvar yhat
        predict double `yhat' if e(sample)
        foreach k in 5 15 {
            summarize `yhat' if koen == `s' & tt == `k', meanonly
            scalar a`s'_`k' = _b[`k'.tt]
            scalar s`s'_`k' = _se[`k'.tt]
            scalar y`s'_`k' = r(mean) - _b[`k'.tt]
        }
        drop `yhat'
    }
    display "  rows: women " n2 ", men " n1
    foreach k in 5 15 {
        foreach s in 2 1 {
            local who = cond(`s' == 2, "mothers", "fathers")
            display "  `who' at event time " %2.0f `k' - 5 ":             " ///
                %6.1f 100 * a`s'_`k' / y`s'_`k' "  +/- "                    ///
                %4.1f 196 * s`s'_`k' / y`s'_`k'
        }
    }
    display "  child penalty at event time 10:       "                     ///
        %6.1f 100 * (a1_15 - a2_15) / y2_15 "  +/- "                        ///
        %4.1f 196 * sqrt(s1_15^2 + s2_15^2) / y2_15
end

use "$out/ex1_sample.dta", clear
display _newline "(a) all parent-years, errors clustered by person"
ex1_extra "cluster pnr"

bysort pnr: keep if _N == 16
egen byte one = tag(pnr)
display _newline "(b) balanced sample, robust errors. Parents by sex, and by year of the first birth:"
tabulate koen if one
tabulate first_year if one
ex1_extra "robust"

* ---------------------------------------------------------------------
* Clean up the working files
* ---------------------------------------------------------------------
foreach f in people links parents sample {
    capture erase "$out/ex1_`f'.dta"
}
