* =====================================================================
* _style.do   The common look of all chart templates.
* =====================================================================
* Every template runs this file first. Change a line width, a marker or
* the size of the picture here, and all charts follow. The colours of
* the groups stand in each template.
* Only commands that come with Stata. Stata 15 or later (the pale bands
* use see-through colours, "%20", which Stata 14 does not know).
* =====================================================================
version 15
set scheme s1color

* ---------------------------------------------------------------------
* 1. COLOURS of the groups stand in the template, in the line colours of
*    the block CHANGE THESE LINES: red green blue, 0 to 255, parted by |.
*    Each template takes them from one published chart of its type.
*    st_colours turns the line into $c1 $c2 ..., and into the same colours
*    pale for bands ($p1 ...) and at half strength for boxes and small
*    dots ($h1 ...). Never use colour alone: the marker or the line
*    pattern differs too, for a grey print and a colour-blind reader.
* ---------------------------------------------------------------------
capture program drop st_colours
program define st_colours
    local rest "$colours"
    local i 0
    while "`rest'" != "" {
        gettoken one rest : rest, parse("|")
        local one = trim("`one'")
        if "`one'" == "|" continue
        local ++i
        global c`i' `""`one'""'
        global p`i' `""`one'%20""'
        global h`i' `""`one'%50""'
    }
end
* Text, reference lines, grid
global ink  "gs3"
global ref  "gs9"
global grid "gs14"

* Marker shapes and line patterns, in the same order as the colours
global m1 "O"
global m2 "T"
global m3 "S"
global m4 "D"
global l1 "solid"
global l2 "dash"
global l3 "shortdash"
global l4 "longdash"

* ---------------------------------------------------------------------
* 2. LINE WIDTHS AND SIZES
* ---------------------------------------------------------------------
global w    "medthick"          // lines that carry the message
global wci  "medium"            // intervals
global wref "thin"              // zero line, event line, grid
global ms   "medium"            // markers
global t1   "medsmall"          // axis titles and names on the plot
global t2   "small"             // axis labels, notes

* ---------------------------------------------------------------------
* 3. OPTIONS TO PASTE INTO A GRAPH COMMAND
*      twoway (...), xlabel(..., $xl) ylabel(..., $yl) $look $size1
* ---------------------------------------------------------------------
global yl    "angle(0) labsize($t2) labcolor($ink) grid glcolor($grid) glwidth($wref) tlcolor($ref)"
global xl    "labsize($t2) labcolor($ink) nogrid tlcolor($ref)"
global look  "graphregion(color(white) margin(small)) plotregion(lstyle(none) margin(medsmall)) yscale(lcolor($ref)) xscale(lcolor($ref))"
global leg   "position(6) size($t1) color($ink) region(lstyle(none)) symxsize(8)"
global box   "justification(left) size($t2) color($ink) box fcolor(white) lcolor(white) margin(tiny)"
global size1 "xsize(6.5) ysize(4.2)"      // one plot, inches
global size2 "xsize(8.5) ysize(4.2)"      // two panels side by side
global ttl   "size(medlarge) color(black) position(11) span"
global sub   "size($t1) color($ink) position(11) span"   // the unit of y, written flat under the title
global strip "nobox size($t1) color($ink) position(11)"             // names of panels
global nte   "size($t2) color(gs6) span"

* Font. Works in a Stata with a window. In batch mode Stata keeps its
* own Helvetica, and the PDF names the font without holding it: some
* journals ask for fonts inside the file, so check before you hand in.
capture graph set window fontface "Arial"

* ---------------------------------------------------------------------
* 4. FIVE SMALL PROGRAMS
* ---------------------------------------------------------------------

* st_stop "text": stop with a message that says what to do
capture program drop st_stop
program define st_stop
    display as error `"STOPPED. `0'"'
    exit 459
end

* st_file "path" variables: is the file there, and are the variables
* in it? The first file also tells us if the data are Datamark's
* made-up people. If so, $source says it under every chart.
capture program drop st_file
program define st_file
    gettoken file vars : 0
    capture confirm file `"`file'"'
    if _rc {
        display as error `"STOPPED. This file is missing: `file'"'
        display as error "Check the folder you gave, and the years in the block CHANGE THESE LINES."
        exit 601
    }
    quietly describe using `"`file'"', varlist
    local have "`r(varlist)'"
    foreach v of local vars {
        local ok : list v in have
        if !`ok' {
            display as error `"STOPPED. The variable `v' is not in `file'"'
            display as error "Names are in small letters here. Change the name in the block CHANGE THESE LINES or in the file."
            exit 111
        }
    }
    if `"$source"' == "" {
        preserve
        quietly use in 1 using `"`file'"', clear
        local lab : data label
        restore
        if strpos(lower(`"`lab'"'), "made-up") {
            local lab = trim(substr(`"`lab'"', 1, strpos(`"`lab'"', ":") - 1))
            local lab = subinstr(`"`lab'"', ", made-up", "", 1)
            global source "Made-up data (`lab'). The shape is no finding."
        }
        else global source " "
    }
end

* st_educ: from the education code hfaudd to four groups. $levels is a
* table with one row per code and its level: H10 primary, H20 upper
* secondary, H30 vocational, H40 to H60 short, medium and bachelor,
* H70 master, H80 PhD. Real tables also know H15 and H35 (preparing and
* qualifying courses, here with school) and H90 (not stated, here
* missing). Datamark brings the table hfaudd_levels.dta. At Statistics
* Denmark put your project's own table there.
capture program drop st_educ
program define st_educ
    st_file "$data/$levels.dta" hfaudd level
    quietly merge m:1 hfaudd using "$data/$levels.dta", keep(master match) keepusing(level) nogenerate
    quietly generate byte educ = real(substr(level, 2, 2))
    quietly recode educ (10 15 20 35 = 1) (30 = 2) (40/60 = 3) (70 80 = 4) (else = .)
    capture label drop educ
    label define educ 1 "School only" 2 "Vocational" 3 "Short or medium higher" 4 "Master or PhD"
    label values educ educ
    drop level
end

* st_cells n: n holds the number of people behind each point. Points
* with fewer than $minn are taken out, and the log says how many.
capture program drop st_cells
program define st_cells
    args n
    quietly count if `n' < $minn
    if r(N) > 0 display as text "Taken out: " r(N) " points with fewer than $minn people."
    quietly drop if `n' < $minn
    quietly count
    if r(N) == 0 st_stop No point is left with $minn people or more.
    quietly summarize `n'
    display as text "Smallest number of people behind a point: " r(min)
end

* st_export name: the picture as PDF (for the paper) and PNG (for a page)
capture program drop st_export
program define st_export
    args name
    graph export `"$out/`name'.pdf"', replace
    capture noisily graph export `"$out/`name'.png"', width(1300) replace
    if _rc display as text "No PNG on this machine (Stata without a window cannot always make one). Use the PDF."
end
