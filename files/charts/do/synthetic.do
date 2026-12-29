* =====================================================================
* synthetic.do   Treated unit against a weighted comparison
* =====================================================================
* ANSWERS   What would have happened to this one place without the
*           policy?
* EXAMPLE   Average wages in one municipality against a weighted average
*           of the others. Datamark has no municipal policy: the date is
*           a placebo, so the right answer is "nothing".
* DATA      One row per place and year, no year missing, one treated
*           place, many untreated ones, a long period before.
* REGISTERS BEF (municipality, age), IND (wages)
* METHOD    Weights of zero or more that add up to one, chosen so that
*           the weighted average follows the treated place before the
*           policy (synthetic control, on the outcome only). Computed in
*           Mata, which comes with Stata. The same is done for every
*           other place as if it had been treated.
* READ IT   Left: the two lines should lie together before the date. The
*           distance after it is the estimate. Right: is the treated place
*           outside the cloud of the untreated ones?
* CAREFUL   With few years before and many places a close fit comes
*           easily and proves little. Look at the right panel, and at who
*           gets weight (in the log). Take out places that the policy also
*           reached.
* RUN       do synthetic.do "folder with the .dta files" ["folder for the picture"]
*           with _style.do in the current folder
* COLOURS   As in Figure 5 of: Jardim, Ekaterina, Mark C. Long, Robert
*           Plotnick, Emma van Inwegen, Jacob Vigdor, and Hilary
*           Wething. 2022. "Minimum-Wage Increases and Low-Wage
*           Employment: Evidence from Seattle." American Economic
*           Journal: Economic Policy 14 (2): 263–314.
*           https://doi.org/10.1257/pol.20180578 Cite it if your
*           picture keeps them.
* OPTIONS   synth, a user command, also matches on other variables.
* =====================================================================
version 15
args data out
clear all
set more off

* ===================== CHANGE THESE LINES ============================
global data    `"`data'"'       // folder with the registers
global out     `"`out'"'        // folder for the picture, empty = here
global people  "bef"            // yearly files: pnr alder and the place
global income  "ind"            // yearly files: ind2008.dta ...
global place   "kom"            // the place, a number
global y       "loenmv_13"      // the outcome
global treated 851              // code of the treated place (851 Aalborg)
global tname   "Aalborg"        // its name on the picture
global leave   ""               // codes that may not be used as comparison
global first   2008
global start   2018             // first year with the policy
global last    2025
global agemin  25
global agemax  59
global minpop  40               // fewest people in a place in any year
global poor    3                // untreated places with an error before the date of more
                                // than this many times that of the treated one are not drawn
global title   "Wages in $tname around a placebo date"
global ytitle  "Average wages, `=$start - 1' = 100"
global sname   "Placebo, $start"  // the name of the date on the picture
global colours "35 31 32 | 66 65 154 | 239 59 47"
                                // the place, its comparison, the date
                                // as in Figure 5 of Jardim et al. (2022)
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
if $start - $first < 5 st_stop Fewer than five years before the policy. The weights would mean nothing.
if $last < $start st_stop No year after the policy.
forvalues y = $first/$last {
    st_file "$data/$people`y'.dta" pnr alder $place
    st_file "$data/$income`y'.dta" pnr $y
}

* ---------------------------------------------------------------------
* 2. ONE ROW PER PLACE AND YEAR
* ---------------------------------------------------------------------
tempfile all
forvalues y = $first/$last {
    use pnr alder $place using "$data/$people`y'.dta", clear
    keep if inrange(alder, $agemin, $agemax) & !missing($place)
    quietly merge 1:1 pnr using "$data/$income`y'.dta", keep(match) keepusing($y) nogenerate
    collapse (mean) y = $y (count) n = $y, by($place)
    generate int year = `y'
    if `y' > $first quietly append using `"`all'"'
    quietly save `"`all'"', replace
}
rename $place place
local T = $last - $first + 1
bysort place: egen long least = min(n)
by place: generate int years = _N
quietly count if place == $treated & years == `T'
if r(N) == 0 st_stop The treated place is missing in some year.
quietly count if place == $treated & least >= $minpop
if r(N) == 0 st_stop The treated place has fewer than $minpop people in some year.
keep if years == `T' & least >= $minpop
foreach p of global leave {
    drop if place == `p' & place != $treated
}
* every series is 100 in the last year before the policy
generate double b = y if year == $start - 1
bysort place: egen double base = max(b)
generate double index = 100 * y / base
quietly tabulate place
display as text "Places with at least $minpop people in every year: " r(r)
if r(r) < 11 st_stop Fewer than ten places to compare with. Lower "minpop" or use larger places.
keep place year index
reshape wide index, i(year) j(place)
sort year

* ---------------------------------------------------------------------
* 3. THE WEIGHTS. fw() looks for the weights w >= 0 with sum 1 that make
*    the squared distance between a and B*w smallest. Each round moves
*    weight from the worst place that has some to the best place.
* ---------------------------------------------------------------------
mata:
real colvector fw(real colvector a, real matrix B)
{
    real colvector w, r, g, up, down
    real scalar    i, k, m, s
    w = J(cols(B), 1, 1 / cols(B))
    r = B * w - a
    for (i = 1; i <= 20000; i++) {
        g    = cross(B, r)
        up   = g :+ (w :<= 0) * (-1e300)
        k    = order(g, 1)[1]
        m    = order(-up, 1)[1]
        if (g[m] - g[k] < 1e-9) break
        down = B[., k] - B[., m]
        s    = -cross(down, r) / cross(down, down)
        s    = min((s, w[m]))
        w[k] = w[k] + s
        w[m] = w[m] - s
        if (w[m] < 1e-14) w[m] = 0
        r    = r + s * down
    }
    return(w)
}
void all_places(string scalar treated)
{
    string rowvector v
    real matrix      Y, G
    real colvector   w, before, year
    real rowvector   o
    real scalar      j, k, t
    v      = st_varname(1..st_nvar())
    v      = select(v, strpos(v, "index") :== 1)
    Y      = st_data(., v)
    year   = st_data(., "year")
    before = year :< strtoreal(st_global("start"))
    G      = J(rows(Y), cols(Y), .)
    t      = selectindex(v :== "index" + treated)
    for (j = 1; j <= cols(Y); j++) {
        // the treated place never serves as comparison for the others
        o = selectindex(((1..cols(Y)) :!= j) :& ((1..cols(Y)) :!= t))
        w = fw(select(Y[., j], before), select(Y[., o], before))
        G[., j] = Y[., j] - Y[., o] * w
        if (j == t) {
            printf("{txt}Weights of 0.05 or more:\n")
            for (k = 1; k <= rows(w); k++) if (w[k] >= 0.05) printf("  place %s  %5.2f\n", substr(v[o[k]], 6, .), w[k])
        }
    }
    st_store(., st_addvar("double", subinstr(v, "index", "gap")), G)
}
all_places(st_global("treated"))
end

* ---------------------------------------------------------------------
* 4. HOW UNUSUAL IS THE TREATED PLACE? The size of the gaps after the
*    date over their size before it, against all other places.
* ---------------------------------------------------------------------
local rank 1
local all 0
quietly generate double sq = .
foreach j in $treated 0 {
    foreach v of varlist gap* {
        if (`j' == 0 & "`v'" == "gap$treated") | (`j' != 0 & "`v'" != "gap$treated") continue
        quietly replace sq = `v'^2
        quietly summarize sq if year < $start
        local pre = sqrt(r(mean))
        quietly summarize sq if year >= $start
        local post = sqrt(r(mean))
        local ++all
        if `j' != 0 {
            local pre0 = `pre'
            local ratio0 = `post' / `pre'
            quietly summarize `v' if year >= $start
            local gap0 = trim(string(r(mean), "%5.1f"))
            display as text "Treated place: error before " %6.3f `pre' ", after " %6.3f `post' ", average gap after `gap0'"
        }
        else {
            if `post' / `pre' >= `ratio0' local ++rank
            if `pre' <= $poor * `pre0' local cloud `cloud' `v'
        }
    }
}
local shown : word count `cloud'
display as text "Rank of the treated place: `rank' of `all'. Untreated places drawn: `shown'."
if `shown' == 0 st_stop No untreated place fits as well as this. Raise "poor".
generate double other = index$treated - gap$treated

* ---------------------------------------------------------------------
* 5. THE PICTURE. The date stands between the last year without and the
*    first year with the policy.
* ---------------------------------------------------------------------
local line = $start - 0.5
local tick = $last - 3 * floor(($last - $first) / 3)
quietly summarize index$treated
local high = r(max)
local axis xline(`line', lcolor($c3) lwidth($wref)) xlabel(`tick'(3)$last, $xl) ylabel(#6, $yl) xtitle("") ytitle("")
twoway (line other year, lcolor($c2) lpattern($l2) lwidth($w))           ///
       (line index$treated year, lcolor($c1) lpattern($l1) lwidth($w)),  ///
    `axis' text(`high' `line' "$sname", placement(w) size($t2) color($ink)) ///
    subtitle("$ytitle", $sub)                                            ///
    legend(order(2 "$tname" 1 "Weighted average of other places") rows(1) $leg) $look name(g1, replace) nodraw
local grey
foreach v of local cloud {
    local grey `grey' (line `v' year, lcolor(gs12) lwidth(thin))
}
local k = `shown' + 1
twoway `grey' (line gap$treated year, lcolor($c1) lwidth($w)),           ///
    `axis' yline(0, lcolor($ref) lwidth($wref))                          ///
    subtitle("Distance to the own weighted average, points", $sub)               ///
    legend(order(`k' "$tname" 1 "Other places, close fit before") rows(1) $leg) $look name(g2, replace) nodraw
graph combine g1 g2, rows(1) graphregion(color(white) margin(small)) iscale(*1.15) ///
    title("$title", $ttl)                                                ///
    note("Average gap from $start: `gap0'. Rank of the gap, after over before: `rank' of `all' places. Weights fitted on $first to `=$start - 1'." "$source", $nte) ///
    $size2
st_export synthetic
