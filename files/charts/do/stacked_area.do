* =====================================================================
* stacked_area.do   Stacked areas
* =====================================================================
* ANSWERS   What is a total made of, and how does the mix change?
* EXAMPLE   What people live from at each age: work, education, benefits,
*           pension.
* DATA      One row per person and year, a state that every person has,
*           and a running variable: age or year.
* REGISTERS AKM (main status in the year), BEF (age)
* METHOD    Shares at each age, added up from the bottom. No model.
* READ IT   The thickness of a layer is its share. Only the lowest layer
*           stands on a flat base, so put the most important one there.
* CAREFUL   To follow one middle layer closely, draw lines instead. By
*           age this compares different people in the same years, not the
*           life of one generation. The layer "Pension" also holds
*           disability and early retirement pension (codes 321 to 323),
*           not old-age pension alone.
* RUN       do stacked_area.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 3 of: Brouillette, Jean-Félix, Charles I.
*           Jones, and Peter J. Klenow. 2025. "Race and Economic
*           Well-Being in the United States." American Economic Review:
*           Insights 7 (4): 429–446.
*           https://doi.org/10.1257/aeri.20240467 Cite it if your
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
global status  "akm"            // yearly files: pnr and the state
global people  "bef"            // yearly files: pnr alder
global state   "socio13"        // the state, grouped in section 2
global x       "alder"          // what runs on x: alder, or year
global first   2018             // years to use
global last    2022
global agemin  16
global agemax  85
global name1   "Work"           // the layers, from the bottom
global name2   "Education"
global name3   "Benefits"
global name4   "Pension"
global name5   "Other"
global tick    10               // distance between the labels on x
global minn    5                // smallest number of people in a layer
global title   "Main status by age, $first to $last"
global ytitle  "Percent of all people of that age"
global xtitle  "Age"
global colours "180 210 123 | 80 189 146 | 76 191 190 | 56 131 186 | 137 72 144"
                                // layers from the bottom
                                // as in Figure 3 of Brouillette et al. (2025)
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
if !inlist("$x", "alder", "year") st_stop The variable on x must be alder or year.
forvalues y = $first/$last {
    st_file "$data/$status`y'.dta" pnr $state
    st_file "$data/$people`y'.dta" pnr alder
}

* ---------------------------------------------------------------------
* 2. PEOPLE IN EACH STATE. Every person is in one layer, once.
* ---------------------------------------------------------------------
tempfile all
forvalues y = $first/$last {
    use pnr alder using "$data/$people`y'.dta", clear
    keep if inrange(alder, $agemin, $agemax)
    quietly merge 1:1 pnr using "$data/$status`y'.dta", keep(master match) keepusing($state) nogenerate
    generate int year = `y'
    if `y' > $first quietly append using `"`all'"'
    quietly save `"`all'"', replace
}
* The codes of socio13: 110 to 139 self-employed and employees, 310 in
* education, 210 unemployed, 220 sickness or leave, 330 cash benefits,
* 321 to 323 disability, old-age and early retirement pension
generate byte layer = 5
replace layer = 1 if inrange($state, 110, 139)
replace layer = 2 if $state == 310
replace layer = 3 if inlist($state, 210, 220, 330)
replace layer = 4 if inrange($state, 321, 323)
tabulate $state layer, missing
rename $x xvar
contract xvar layer, freq(n)
fillin xvar layer
replace n = 0 if _fillin
drop _fillin

* A layer with a few people only goes to the largest layer of that age,
* so that no thin layer shows fewer than $minn people
quietly count if n > 0 & n < $minn
display as text "Layers with fewer than $minn people, added to the largest layer: " r(N)
generate long small = cond(n < $minn, n, 0)
bysort xvar: egen long moved = total(small)
replace n = 0 if n < $minn
bysort xvar (n): replace n = n + moved if _n == _N
bysort xvar: egen long total = total(n)
quietly summarize total
display as text "Smallest number of people at one point of x: " r(min)
if r(min) < 20 st_stop Fewer than 20 people at one point of x. Take more years or a narrower range.
drop small moved

* ---------------------------------------------------------------------
* 3. RUNNING SUMS
* ---------------------------------------------------------------------
generate double share = 100 * n / total
bysort xvar (layer): generate double top = sum(share)
generate double base = top - share
quietly summarize xvar
if r(max) - r(min) < 4 st_stop Fewer than five points on x. Use bars.
local x0 = r(min)
local x1 = r(max)

* A name stands where its layer is thick over the whole length of the
* word. A layer that is thin everywhere has its name in the note.
local ink1   "black"                                // names on the layers
local ink2   "black"
local ink3   "black"
local ink4   "white"
local ink5   "white"
local names
local thin
local half = 0.06 * (`x1' - `x0')                    // half the length of a word
forvalues g = 1/5 {
    local best 0
    forvalues m = `=ceil(`x0' + `half')'/`=floor(`x1' - `half')' {
        quietly summarize base if layer == `g' & abs(xvar - `m') <= `half'
        local under = r(max)
        quietly summarize top if layer == `g' & abs(xvar - `m') <= `half'
        if r(min) - `under' > `best' {
            local best = r(min) - `under'
            local mid = (r(min) + `under') / 2
            local at `m'
        }
    }
    if `best' >= 5 local names `"`names' text(`mid' `at' "${name`g'}", size($t1) color(`ink`g''))"'
    else local thin "`thin' ${name`g'} (layer `g' from the bottom)."
}
if "`thin'" != "" local thin "Thin layers without a name:`thin'"

* ---------------------------------------------------------------------
* 4. THE PICTURE. A thin dark line parts the layers, so that they stay
*    apart in a grey print.
* ---------------------------------------------------------------------
local layers
forvalues g = 1/5 {
    local layers `layers' (rarea base top xvar if layer == `g', fcolor(${c`g'}) fintensity(100) lcolor($ink) lwidth(vthin))
}
local from = $tick * ceil(`x0' / $tick)
twoway `layers', `names'                                                 ///
    xlabel(`from'($tick)`x1', $xl) ylabel(0(25)100, $yl)                 ///
    xscale(range(`x0' `x1')) xtitle("$xtitle", size($t1) color($ink)) ytitle("") ///
    title("$title", $ttl) subtitle("$ytitle", $sub) legend(off)          ///
    note("`thin'" "$source", $nte) $look $size1
st_export stacked_area
