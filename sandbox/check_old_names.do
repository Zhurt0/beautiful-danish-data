* The first test of tools/datamark_old_names.do: it makes every file the program knows, in every shape and with every option, for check_old_names.py,
* check_old_names.R, check_old_names_sas.py and try_papers_code.do to look at. Written before the program was put here.
*   do check_old_names.do "<sandbox/tools>" "<folder of .dta files>" "<education tables as .dta>" "<empty work folder>"
* (inside Stata: on the command line Stata splits paths with spaces, so call it from a do-file.) At 10,000 people it writes about 1 GB.
version 16
args tools in edu work
set more off
foreach d in plain year options late {
    mkdir `"`work'/`d'"'
}
local old `"do `"`tools'/datamark_old_names.do"' `"`in'"'"'
* every file but bfl for all its years, yearly and stacked; bfl for two years
local but indh indk formue personer familie fam efamdata persondata idapall idapall5 uddany uddaupd _udd grund dode lpr_pop lpradm lpr_indlaeggelser_ lpr_diagnoser ///
    lprdiag lprdiagupd lprpop lpradmdiag ftdb_father ftdb_mother mfrmorfar bef udda idap idan idas ind indupd ras real pensform firm fire akm lpr_diag ///
    ejvk ejer formejer ejsa bol ftdb fida ofre kvindeboern fertilitet psykadm lpsyadm vars fui urte irte urtepers irtepers
`old' `"`work'/plain"' "`but'" "" "" both "" "" `"`edu'"'
`old' `"`work'/plain"' "bfl" 2010 2011 both "" "" `"`edu'"'
* the year inside the names; the file of BEF of 1 January
`old' `"`work'/year"' "indh indk uddany" 2008 2014 year year "" `"`edu'"'
`old' `"`work'/year"' "formue" "" "" year year
`old' `"`work'/year"' "personer familie" 2009 2010 stack "" jan1
* the names of the updated views, months as text, columns that code only drops by name
`old' `"`work'/options"' "idap ras udda" 2008 2012 both "" "" `"`edu'"' upd01 text
`old' `"`work'/options"' "bef kraf" 2010 2011 both "" "" "" "" "" "cprtype cprtjek version pnr"
* what the program must refuse; first the same call with values it knows, which must run
`old' `"`work'/options"' "bef" 2008 2008 year plain file "" upd01 text
foreach bad in `""nosuchfile" 2008 2009"' `""bef" 2008 2009 wide"' `""bef" 2008 2009 year long"' `""bef" 2008 2009 year plain feb1"' `""bef" 2008 2009 year plain file "" upd03"' `""bef" 2008 2009 year plain file "" "" roman"' {
    capture `old' `"`work'/options"' `bad'
    assert _rc == 198
}
capture do `"`tools'/datamark_old_names.do"' `"`in'"' `"`in'"' "bef" 2008 2008        // it must not write over Datamark's own files
assert _rc == 198
* nor when the same folder is written in another way, nor into a folder that is not there
foreach same in `"`in'/"' `"`in'/."' {
    capture do `"`tools'/datamark_old_names.do"' `"`in'"' `"`same'"' "bef" 2008 2008
    assert _rc == 198
}
capture `old' `"`work'/nosuchfolder"' "bef" 2008 2008
assert _rc == 601
* a call that makes nothing says so with an error: years that do not exist, the wrong way round, a wrong folder of education tables
foreach bad in `""ind" 2003 2005"' `""ind" 2011 2009"' `""ind" 2010 2010 year plain "" "`work'""' {
    capture `old' `"`work'/late"' `bad'
    assert _rc == 601
}
* stacks that begin late: an older column that is left out must not take today's longer name with it, and columns that ended are shown empty
`old' `"`work'/late"' "akm udda" 2014 2016 stack "" "" `"`edu'"'
quietly describe using `"`work'/late/akmv.dta"', varlist
local got `r(varlist)'
assert `: list posof "disco08_alle_indk_13" in got' & !`: list posof "disco08_alle_indk" in got'
quietly describe using `"`work'/late/uddav.dta"', varlist
local got `r(varlist)'
assert `: list posof "hfpria_n" in got'
* BEF of 1 January: from 2008, and 2026 when asked for
`old' `"`work'/late"' "bef" "" "" stack "" jan1
quietly use befsourceyear using `"`work'/late/befv.dta"', clear
quietly summarize befsourceyear
assert r(min) == 2008 & r(max) == 2025
* no education tables: the columns that need them are left out, nothing else changes
`old' `"`work'/options"' "uddany" 2010 2010
quietly describe using `"`work'/options/uddany2010.dta"', varlist
local got `r(varlist)'
assert !`: list posof "hfpria" in got' & `: list posof "hfudd" in got'
* nor in a stack that reaches the years in which the real columns are empty
`old' `"`work'/options"' "udda" 2014 2015 stack
* the year inside names that would become too long for Stata
`old' `"`work'/options"' "mfr" 2010 2010 year year "" "" "" "" "cprtype"
display as result "all files made"
