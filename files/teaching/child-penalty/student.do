* =====================================================================
* Exercise 1. The child penalty.  STUDENT FILE (you complete it)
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
* How to work: read the handout first. Then go through the steps below.
* Four steps are marked "YOUR TURN". Write the missing lines there.
* Run the file from the top each time (Ctrl+D on Windows, Shift+Cmd+D
* on a Mac, with nothing selected), so that every step finds what the
* steps before it made. The file stops with a message at the first
* step that is not finished or not right. Read the message: it says
* which step, and what to look at.
*
* While you work, the file leaves four working files (ex1_people.dta,
* ex1_links.dta, ex1_parents.dta, ex1_sample.dta) in your folder. It
* removes them when it runs to the end.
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

* (Two numbers kept for the check after your line. Nothing to do here.)
quietly {
    bysort parent (child_year): generate byte first = _n == 1
    count if first
    scalar chk_parents = r(N)
    summarize child_year if first, meanonly
    scalar chk_sum = r(sum)
    drop first
}

* 2c. YOUR TURN 1 (one line).
* The data now have one row per parent and child: parent, child_year.
* Make them one row per parent, with a new variable first_year that
* holds the EARLIEST child_year of that parent.
* Hint: help collapse. The statistic you need is (min). In collapse a
* new variable gets its name like this: (min) newname = oldname


capture confirm variable first_year
if _rc {
    display as error "Step 2 (YOUR TURN 1) is not finished: first_year is missing."
    display as error "It must be made with a name: (min) first_year = child_year"
    exit 111
}
capture confirm variable parent
if _rc {
    display as error "Step 2 (YOUR TURN 1): the variable parent is gone."
    display as error "The data must keep one row per parent. Did you write by(parent)?"
    exit 459
}
if _N != chk_parents {
    display as error "Step 2 (YOUR TURN 1): the data have " _N " rows, but there are " chk_parents " parents."
    display as error "There must be one row per parent."
    exit 459
}
quietly summarize first_year, meanonly
if r(sum) != chk_sum {
    display as error "Step 2 (YOUR TURN 1): first_year is not the earliest year of birth among each parent's children."
    display as error "The statistic you need is (min)."
    exit 459
}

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
* YOUR TURN 2 (four lines). Make these variables and keep the window:
*   t    event time: the year minus the year of the first birth
*   age  the parent's age: the year minus the parent's own year of birth
*        (hint: year(foed_dag) gives the year of a date)
*   keep only the rows with t from -5 to 10
*   tt   t plus 5. Stata's i. dummies cannot be negative, so we use
*        tt = 0, 1, ..., 15 in the regression. tt = 4 is the year
*        before the birth.




foreach v in t age tt {
    capture confirm variable `v'
    if _rc {
        display as error "Step 4 (YOUR TURN 2) is not finished: the variable `v' is missing."
        exit 111
    }
}
capture assert t == year - first_year
if _rc {
    display as error "Step 4 (YOUR TURN 2): t is not the year minus first_year."
    exit 459
}
capture assert inrange(t, -5, 10)
if _rc {
    display as error "Step 4 (YOUR TURN 2): some rows have t outside -5 to 10. Keep only the rows inside the window."
    exit 459
}
capture assert inrange(age, 10, 80)
if _rc {
    display as error "Step 4 (YOUR TURN 2): age is outside 10 to 80. Did you take year(foed_dag)?"
    exit 459
}
capture assert tt == t + 5
if _rc {
    display as error "Step 4 (YOUR TURN 2): tt is not t plus 5."
    exit 459
}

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

    * YOUR TURN 3 (one line). Write the regression for sex `s':
    *   outcome   loenmv_13
    *   dummies   for tt, with tt = 4 as the left-out group (hint: ib4.tt)
    *             for age, and for year (hint: i.age i.year)
    *   rows      only those with koen == `s'
    *   errors    robust (hint: the option vce(robust))
    * `s' is the loop's value: 2 in the first round, 1 in the second.
    * It starts with a backtick (the key left of 1 on most keyboards)
    * and ends with a straight quote. Type it exactly so.


    if "`e(cmd)'" != "regress" {
        display as error "Step 5 is not finished: write the regression (YOUR TURN 3)."
        exit 111
    }
    if "`e(depvar)'" != "loenmv_13" {
        display as error "Step 5 (YOUR TURN 3): the outcome must be loenmv_13, not `e(depvar)'."
        exit 459
    }
    quietly count if koen == `s'
    if e(N) != r(N) {
        display as error "Step 5 (YOUR TURN 3): the regression used " e(N) " rows, but sex `s' has " r(N) " rows."
        display as error "Did you write  if koen == \`s'  before the comma?"
        exit 459
    }
    capture assert _b[4.tt] == 0
    if _rc {
        display as error "Step 5 (YOUR TURN 3): event time -1 (tt = 4) is not the left-out group. Use ib4.tt, not i.tt."
        exit 459
    }
    local names : colnames e(b)
    if strpos("`names'", ".age") == 0 | strpos("`names'", ".year") == 0 {
        display as error "Step 5 (YOUR TURN 3): the age dummies or the year dummies are missing. Add i.age i.year."
        exit 459
    }
    if "`e(vce)'" == "ols" {
        display as error "Step 5 (YOUR TURN 3): the standard errors are not robust. Add the option vce(robust)."
        exit 459
    }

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

* YOUR TURN 4 (three lines here, and two more a little further down).
* Make these variables:
*   pct     the percent effect, by the formula above. After the
*           collapse, ytilde already is the mean predicted earnings
*           without the child at that event time, and alpha and se
*           are the coefficient and its standard error.
*   pct_lo  the lower end of the 95% band: the same formula with
*           (alpha - 1.96 * se) in place of alpha
*   pct_hi  the upper end: with (alpha + 1.96 * se)



foreach v in pct pct_lo pct_hi {
    capture confirm variable `v'
    if _rc {
        display as error "Step 6 (YOUR TURN 4) is not finished: the variable `v' is missing."
        exit 111
    }
}
capture assert reldif(pct, 100 * alpha / ytilde) < 1e-5
if _rc {
    display as error "Step 6 (YOUR TURN 4): pct is not 100 * alpha / ytilde."
    exit 459
}
capture assert pct_lo <= pct & pct <= pct_hi & reldif(pct_hi - pct_lo, 392 * se / ytilde) < 1e-5
if _rc {
    display as error "Step 6 (YOUR TURN 4): pct_lo or pct_hi is not right."
    display as error "They are the formula of pct with (alpha - 1.96 * se) and (alpha + 1.96 * se) in place of alpha."
    exit 459
}

* Put women and men side by side: one row per event time.
* After this, names end in _w for women and _m for men.
generate sex = cond(koen == 2, "_w", "_m")
drop koen
reshape wide alpha se ytilde n pct pct_lo pct_hi, i(t) j(sex) string

* The child penalty, equation (2) of the paper (page 188): how far women
* fall behind men, as a percent of women's predicted earnings without
* the child.
* YOUR TURN 4, continued (two lines). Make these variables:
*   penalty     100 * (men's coefficient - women's coefficient)
*               / women's predicted earnings without the child
*   penalty_se  its standard error. The two regressions use different
*               people, so the variance of the difference is the sum
*               of the two variances:
*               100 * sqrt(se_m^2 + se_w^2) / ytilde_w


foreach v in penalty penalty_se {
    capture confirm variable `v'
    if _rc {
        display as error "Step 6 (YOUR TURN 4, continued) is not finished: the variable `v' is missing."
        exit 111
    }
}
capture assert reldif(penalty, 100 * (alpha_m - alpha_w) / ytilde_w) < 1e-5
if _rc {
    display as error "Step 6 (YOUR TURN 4, continued): penalty is not 100 * (alpha_m - alpha_w) / ytilde_w."
    display as error "Check the order (men minus women) and the divisor (women's)."
    exit 459
}
capture assert reldif(penalty_se, 100 * sqrt(se_m^2 + se_w^2) / ytilde_w) < 1e-5
if _rc {
    display as error "Step 6 (YOUR TURN 4, continued): penalty_se is not 100 * sqrt(se_m^2 + se_w^2) / ytilde_w."
    exit 459
}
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
graph export "$out/ex1_figure.png", replace width(1600)

order t n_w alpha_w se_w ytilde_w pct_w pct_lo_w pct_hi_w ///
        n_m alpha_m se_m ytilde_m pct_m pct_lo_m pct_hi_m ///
        penalty penalty_se penalty_lo penalty_hi
format alpha* se* ytilde* pct* penalty* %18.0g
export delimited using "$out/ex1_coefficients.csv", replace

* ---------------------------------------------------------------------
* Clean up the working files
* ---------------------------------------------------------------------
foreach f in people links parents sample {
    capture erase "$out/ex1_`f'.dta"
}
