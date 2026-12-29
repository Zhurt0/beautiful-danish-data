* datamark_old_names.do (Stata 14 or later, no user-written command)
* Datamark's files under the names older code reads. old_columns.csv says for every column where it comes from, and whether that is
* documented by Statistics Denmark or guessed, and from what. Nothing is drawn: every value is copied, recoded or counted.
* Made by make_old_names.py (in the repository of Datamark): do not change this file by hand.
* None of the older file names is on Statistics Denmark's list of registers today. Use this to run old code here; write new code on today's names.
* Write to a folder of your own, never into Datamark's.
* No file is made for a year before 2008. A column that cannot be filled in a year is left out and named in the log; it is there but empty
* only where the real one is known to end (C_STATUS, C_TYPE and ARBGNR after 2007, DISCOALLE_INDK after 2009, and columns that DST's list ends before 2008).
*
*   do datamark_old_names.do "<folder with bef2008.dta ...>" "<folder to write to>" "<files>" "<first>" "<last>" "<shape>" "<columns>" "<date BEF>" "<education tables>" "<view>" "<months>" "<empty columns>"
*   do datamark_old_names.do "C:/datamark/stata" "C:/datamark/old" "indh indk uddany" 2009 2013
* files      any of: indh indk formue personer familie fam efamdata persondata idapall uddany _udd grund
*            dode lpr_pop lpradm lpr_indlaeggelser_ lpr_diagnoser lprdiag lprdiagupd lprpop lpradmdiag ftdb_father
*            ftdb_mother mfrmorfar ofre kvindeboern fertilitet psykadm lpsyadm fui urte urtepers irte irtepers idapall5 uddaupd indupd
*            and today's files with older column names added: bef udda idap idan idas ind ras bfl real pensform firm fire akm lpr_diag ejvk ejer formejer ejsa bol ftdb fida vars
* first last years in the names of Datamark's files; empty = the years in old_files.csv
* shape      year = indh2009.dta (default); stack = one file under the name of the papers' view (indhv, personer, famv), with <name>sourceyear, or
*            with aar as text where the view has aar; both
* columns    plain (default), or year: every column but pnr, recnum, lbnr and the *_id gets the year at its end (loenmv2009), as some deliveries have it; a name
*            that would be longer than 32 letters stays as it is
* date BEF   file: the year of the file of BEF (31 December). jan1: the file of 2009 is made from bef2008.dta, which is 1 January 2009.
*            For fam efamdata personer familie bef only; bef then begins with 2008, and 2026, from bef2025, is made when you ask for it. Default: jan1 for fam and efamdata, file for the others. andersen2024restat 0c_Familydata.sas:858-864,
*            crawley2023 and faccini2026 join FAM of year t+1 to the income of year t, and DST's list dates the last FAIN and FAFA, 2007, 31/12/2006
* education  folder with audd_klassifikation.dta and udd_klassifikation.dta (the education tables of 1.1); without it almpria, ekpria, hffsp, hfpria, hfpria_n, igfsp are left out
* view       upd, upd01 or upd02: the stack of one of today's files is called idapupd01v and its year column idapupd01sourceyear, as the updated
*            views of older projects; it then also has the columns that ended before 2008 (datamark_stack.do has the same names without them)
* months     number (default) or text: hfpria, almpria and ekpria as text without leading zeros, for code that turns them into numbers itself
* empty      columns to add, empty, to the files asked for: for code that only drops them by name ("cprtype cprtjek version bop_rfra bop_ajour").
*            Datamark does not have them and does not know what is in them. With this option any other yearly file of today (kraf, lmdb ...) can be named too
version 14
args in out files first last shape names befdate edu view months empty
if "`shape'" == "" local shape year
if "`names'" == "" local names plain
if "`months'" == "" local months number
local empty = lower("`empty'")
if !inlist("`shape'", "year", "stack", "both") | !inlist("`names'", "plain", "year") | !inlist("`befdate'", "", "file", "jan1") {
    display as error "shape: year, stack or both; columns: plain or year; date BEF: file or jan1"
    exit 198
}
if !inlist("`view'", "", "upd", "upd01", "upd02") | !inlist("`months'", "number", "text") {
    display as error "view: upd, upd01 or upd02; months: number or text"
    exit 198
}
local here `"`c(pwd)'"'                      // the same folder can be written in several ways (a slash at the end, a relative path): compare where they lead
foreach d in in out {
    capture quietly cd `"``d''"'
    if _rc {
        display as error `"there is no folder ``d''"'
        exit 601
    }
    local at_`d' `"`c(pwd)'"'
    quietly cd `"`here'"'
}
if lower(`"`at_in'"') == lower(`"`at_out'"') {
    display as error "write to a folder of your own: some of the files have the names of Datamark's own"
    exit 198
}
global DM_in `"`in'"'
global DM_edu `"`edu'"'
global DM_months `months'

capture program drop dm_family
program dm_family          // one row per family of BEF, with its children counted by age
    args y
    quietly use pnr familie_id familie_type plads alder antpersf antboernf kom using "$DM_in/bef`y'.dta", clear
    quietly generate byte kid = plads == 3
    quietly bysort familie_id: egen aldaeldst = max(cond(kid, alder, .))
    quietly by familie_id: egen aldyngst = min(cond(kid, alder, .))
    quietly by familie_id: egen old17 = max(cond(kid & alder < 18, alder, .))
    quietly by familie_id: egen young17 = min(cond(kid & alder < 18, alder, .))
    quietly by familie_id: egen kids17 = total(kid & alder < 18)
    quietly by familie_id: egen pers17 = total(!kid | alder < 18)
    local sum 0
    forvalues k = 0/24 {
        local kk = string(`k', "%02.0f")
        quietly by familie_id: egen antb`kk' = total(kid & alder == `k')
        local sum `sum' + antb`kk'
    }
    assert antboernf == `sum'            // the count by age is DST's own number of children
    tempfile partner
    preserve
    quietly keep if plads == 2
    keep familie_id pnr
    rename pnr papnr
    quietly save `"`partner'"'
    restore
    quietly keep if plads == 1
    rename pnr hovedperson
    isid familie_id
    quietly merge 1:1 familie_id using `"`partner'"', assert(master match) nogenerate
    drop plads alder kid
    sort familie_id
end

capture program drop dm_mainjob
program dm_mainjob         // one row per person: the main job of IDAN (types H, A, S, M)
    args y
    quietly use "$DM_in/idan`y'.dta" if inlist(type_2008, "H", "A", "S", "M"), clear
    quietly merge m:1 pnr using "$DM_in/idap`y'.dta", keepusing(psoc_status_kode) keep(match) nogenerate
    * DST: nobody is in more than one of H, A, S and M in a year. In Datamark about 600 of 100,000 people have H and S; the row that fits the primary status stays
    quietly generate byte wrong = (type_2008 != "H") != inlist(psoc_status_kode, 110, 112, 120)
    quietly bysort pnr (wrong lbnr type_2008): keep if _n == 1
    drop wrong psoc_status_kode
end

capture program drop dm_left
program dm_left            // brings columns of another file to the rows in memory, with a prefix
    args key file prefix vars
    tempfile t
    preserve
    quietly use `"`file'"', clear
    local have
    foreach v of local vars {
        capture confirm variable `v', exact
        if !_rc local have `have' `v'
    }
    keep `key' `have'
    foreach v of local have {
        rename `v' `prefix'`v'
    }
    quietly save `"`t'"'
    restore
    quietly merge m:1 `key' using `"`t'"', keep(master match) nogenerate
end

capture program drop dm_today
program dm_today           // a file of today that has no older names, copied as it is
    args file src
    quietly use "$DM_in/`file'`src'.dta", clear
end

capture program drop dm_text
program dm_text            // months as text, a missing value as an empty text
    args v
    if "$DM_months" == "text" {
        quietly tostring `v', replace
        quietly replace `v' = "" if `v' == "."
    }
end

capture program drop dm_void
program dm_void            // a column that is empty because the real one ended: c text, n number
    args type v
    if "`type'" == "c" | ("$DM_months" == "text" & inlist("`v'", "hfpria", "almpria", "ekpria")) quietly generate str1 `v' = ""
    else quietly generate byte `v' = .
end

capture program drop dm_table
program dm_table           // months or 8-digit code from an education table: dm_table <column with the code> <new column> <table> <column of the table>
    args code new table what
    tempfile t
    preserve
    quietly use "$DM_edu/`table'_klassifikation.dta", clear
    if "`what'" == "AFSP1E" {                // seven codes younger than the table have a code set by hand: no official 8-digit code
        quietly replace AFSP1E = "" if MARK == 1
    }
    keep `=upper("`table'")' `what'
    order `=upper("`table'")' `what'
    rename (*) (dm_code `new')
    quietly destring `new', replace
    quietly save `"`t'"'
    restore
    quietly generate dm_code = `code'
    quietly merge m:1 dm_code using `"`t'"', keep(master match) nogenerate
    drop dm_code
end

capture program drop dm_indh
program dm_indh
    args y src
    quietly use "$DM_in/ind`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    dm_left pnr "$DM_in/akm`src'.dta" jk_ "disco08_alle_indk_13"
    dm_left pnr "$DM_in/bef`src'.dta" jb_ "foed_dag"
    if inrange(`y', 2010, 2013) {
        quietly clonevar disco08_alle_indk = jk_disco08_alle_indk_13
        label variable disco08_alle_indk "AKM.DISCO08_ALLE_INDK_13"
        global DM_got $DM_got disco08_alle_indk
    }
    quietly clonevar koejd_ny05 = ejendomsvurdering
    label variable koejd_ny05 "IND.EJENDOMSVURDERING"
    global DM_got $DM_got koejd_ny05
    if inrange(`y', 2010, 2013) {
        quietly clonevar discok = jk_disco08_alle_indk_13
        label variable discok "AKM.DISCO08_ALLE_INDK_13"
        global DM_got $DM_got discok
    }
    quietly clonevar fodtdato = jb_foed_dag
    label variable fodtdato "BEF.FOED_DAG"
    global DM_got $DM_got fodtdato
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_indk
program dm_indk
    args y src
    quietly use "$DM_in/ind`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    dm_left pnr "$DM_in/akm`src'.dta" jk_ "disco08_alle_indk_13"
    dm_left pnr "$DM_in/bef`src'.dta" jb_ "foed_dag"
    if inrange(`y', 2010, 2013) {
        quietly clonevar disco08_alle_indk = jk_disco08_alle_indk_13
        label variable disco08_alle_indk "AKM.DISCO08_ALLE_INDK_13"
        global DM_got $DM_got disco08_alle_indk
    }
    quietly clonevar koejd_ny05 = ejendomsvurdering
    label variable koejd_ny05 "IND.EJENDOMSVURDERING"
    global DM_got $DM_got koejd_ny05
    if inrange(`y', 2010, 2013) {
        quietly clonevar discok = jk_disco08_alle_indk_13
        label variable discok "AKM.DISCO08_ALLE_INDK_13"
        global DM_got $DM_got discok
    }
    quietly clonevar fodtdato = jb_foed_dag
    label variable fodtdato "BEF.FOED_DAG"
    global DM_got $DM_got fodtdato
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_formue
program dm_formue
    args y src
    quietly use "$DM_in/ind`src'.dta", clear
    global DM_got
    global DM_got $DM_got pnr
    global DM_got $DM_got bankakt
    global DM_got $DM_got kursakt
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_personer
program dm_personer
    args y src
    quietly use "$DM_in/bef`src'.dta", clear
    global DM_got
    global DM_got $DM_got pnr
    quietly generate str4 aar = "`y'"
    label variable aar "year of the file, as text"
    global DM_got $DM_got aar
    global DM_got $DM_got koen
    global DM_got $DM_got alder
    global DM_got $DM_got foed_dag
    global DM_got $DM_got civst
    global DM_got $DM_got civ_vfra
    global DM_got $DM_got kom
    global DM_got $DM_got reg
    global DM_got $DM_got statsb
    global DM_got $DM_got ie_type
    global DM_got $DM_got opr_land
    global DM_got $DM_got familie_id
    global DM_got $DM_got familie_type
    global DM_got $DM_got plads
    quietly clonevar familie_nr = familie_id
    label variable familie_nr "BEF.FAMILIE_ID"
    global DM_got $DM_got familie_nr
    quietly clonevar faelle_nr = e_faelle_id
    label variable faelle_nr "BEF.E_FAELLE_ID"
    global DM_got $DM_got faelle_nr
    quietly clonevar aegte_nr = aegte_id
    label variable aegte_nr "BEF.AEGTE_ID"
    global DM_got $DM_got aegte_nr
    quietly clonevar mor_nr = mor_id
    label variable mor_nr "BEF.MOR_ID"
    global DM_got $DM_got mor_nr
    quietly clonevar far_nr = far_id
    label variable far_nr "BEF.FAR_ID"
    global DM_got $DM_got far_nr
    quietly clonevar bkom = kom
    label variable bkom "BEF.KOM"
    global DM_got $DM_got bkom
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_familie
program dm_familie
    args y src
    dm_family `src'
    global DM_got
    quietly generate str4 aar = "`y'"
    label variable aar "year of the file, as text"
    global DM_got $DM_got aar
    global DM_got $DM_got familie_id
    quietly clonevar familie_nr = familie_id
    label variable familie_nr "BEF.FAMILIE_ID (of the family)"
    global DM_got $DM_got familie_nr
    global DM_got $DM_got hovedperson
    global DM_got $DM_got papnr
    global DM_got $DM_got antboernf
    global DM_got $DM_got antpersf
    global DM_got $DM_got aldaeldst
    global DM_got $DM_got aldyngst
    quietly clonevar c_antboernf = kids17
    label variable c_antboernf "counted from BEF: KIDS17"
    global DM_got $DM_got c_antboernf
    quietly clonevar c_antpersf = pers17
    label variable c_antpersf "counted from BEF: PERS17"
    global DM_got $DM_got c_antpersf
    quietly clonevar c_aldaeldst = old17
    label variable c_aldaeldst "counted from BEF: OLD17"
    global DM_got $DM_got c_aldaeldst
    quietly clonevar c_aldyngst = young17
    label variable c_aldyngst "counted from BEF: YOUNG17"
    global DM_got $DM_got c_aldyngst
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_fam
program dm_fam
    args y src
    dm_family `src'
    global DM_got
    global DM_got $DM_got familie_id
    global DM_got $DM_got familie_type
    global DM_got $DM_got antboernf
    global DM_got $DM_got antpersf
    global DM_got $DM_got kom
    global DM_got $DM_got hovedperson
    global DM_got $DM_got papnr
    if inrange(`y', 2008, 2015) | inrange(`y', 2018, 2018) {
        global DM_got $DM_got aldaeldst
    }
    if inrange(`y', 2008, 2015) | inrange(`y', 2018, 2018) {
        global DM_got $DM_got aldyngst
    }
    if inrange(`y', 2016, 2017) {
        quietly clonevar aldaldbf = aldaeldst
        label variable aldaldbf "counted from BEF: ALDAELDST"
        global DM_got $DM_got aldaldbf
    }
    if inrange(`y', 2016, 2017) {
        quietly clonevar aldyngbf = aldyngst
        label variable aldyngbf "counted from BEF: ALDYNGST"
        global DM_got $DM_got aldyngbf
    }
    global DM_got $DM_got antb00
    global DM_got $DM_got antb01
    global DM_got $DM_got antb02
    global DM_got $DM_got antb03
    global DM_got $DM_got antb04
    global DM_got $DM_got antb05
    global DM_got $DM_got antb06
    global DM_got $DM_got antb07
    global DM_got $DM_got antb08
    global DM_got $DM_got antb09
    global DM_got $DM_got antb10
    global DM_got $DM_got antb11
    global DM_got $DM_got antb12
    global DM_got $DM_got antb13
    global DM_got $DM_got antb14
    global DM_got $DM_got antb15
    global DM_got $DM_got antb16
    global DM_got $DM_got antb17
    global DM_got $DM_got antb18
    global DM_got $DM_got antb19
    global DM_got $DM_got antb20
    global DM_got $DM_got antb21
    global DM_got $DM_got antb22
    global DM_got $DM_got antb23
    global DM_got $DM_got antb24
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_efamdata
program dm_efamdata
    args y src
    quietly use "$DM_in/bef`src'.dta", clear
    global DM_got
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    tempfile bef
    preserve
    dm_family `src'
    quietly save `"`bef'"'
    restore
    dm_left familie_id "`bef'" jf_ "antb00 antb01 antb02 antb03 antb04 antb05 antb06 antb07 antb08 antb09 antb10 antb11 antb12 antb13 antb14 antb15 antb16 antb17"
    global DM_got $DM_got pnr
    global DM_got $DM_got familie_id
    global DM_got $DM_got plads
    global DM_got $DM_got familie_type
    quietly clonevar efalle = e_faelle_id
    label variable efalle "BEF.E_FAELLE_ID"
    global DM_got $DM_got efalle
    quietly clonevar antb00 = jf_antb00
    label variable antb00 "counted from BEF: ANTB00"
    global DM_got $DM_got antb00
    quietly clonevar antb01 = jf_antb01
    label variable antb01 "counted from BEF: ANTB01"
    global DM_got $DM_got antb01
    quietly clonevar antb02 = jf_antb02
    label variable antb02 "counted from BEF: ANTB02"
    global DM_got $DM_got antb02
    quietly clonevar antb03 = jf_antb03
    label variable antb03 "counted from BEF: ANTB03"
    global DM_got $DM_got antb03
    quietly clonevar antb04 = jf_antb04
    label variable antb04 "counted from BEF: ANTB04"
    global DM_got $DM_got antb04
    quietly clonevar antb05 = jf_antb05
    label variable antb05 "counted from BEF: ANTB05"
    global DM_got $DM_got antb05
    quietly clonevar antb06 = jf_antb06
    label variable antb06 "counted from BEF: ANTB06"
    global DM_got $DM_got antb06
    quietly clonevar antb07 = jf_antb07
    label variable antb07 "counted from BEF: ANTB07"
    global DM_got $DM_got antb07
    quietly clonevar antb08 = jf_antb08
    label variable antb08 "counted from BEF: ANTB08"
    global DM_got $DM_got antb08
    quietly clonevar antb09 = jf_antb09
    label variable antb09 "counted from BEF: ANTB09"
    global DM_got $DM_got antb09
    quietly clonevar antb10 = jf_antb10
    label variable antb10 "counted from BEF: ANTB10"
    global DM_got $DM_got antb10
    quietly clonevar antb11 = jf_antb11
    label variable antb11 "counted from BEF: ANTB11"
    global DM_got $DM_got antb11
    quietly clonevar antb12 = jf_antb12
    label variable antb12 "counted from BEF: ANTB12"
    global DM_got $DM_got antb12
    quietly clonevar antb13 = jf_antb13
    label variable antb13 "counted from BEF: ANTB13"
    global DM_got $DM_got antb13
    quietly clonevar antb14 = jf_antb14
    label variable antb14 "counted from BEF: ANTB14"
    global DM_got $DM_got antb14
    quietly clonevar antb15 = jf_antb15
    label variable antb15 "counted from BEF: ANTB15"
    global DM_got $DM_got antb15
    quietly clonevar antb16 = jf_antb16
    label variable antb16 "counted from BEF: ANTB16"
    global DM_got $DM_got antb16
    quietly clonevar antb17 = jf_antb17
    label variable antb17 "counted from BEF: ANTB17"
    global DM_got $DM_got antb17
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_persondata
program dm_persondata
    args y src
    quietly use "$DM_in/idap`src'.dta", clear
    global DM_got
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    dm_left pnr "$DM_in/bef`src'.dta" jb_ "alder koen civst foed_dag kom ie_type"
    global DM_got $DM_got pnr
    global DM_got $DM_got erhver
    global DM_got $DM_got erhver79
    quietly clonevar arledgr = arledgr_netto
    label variable arledgr "IDAP.ARLEDGR_NETTO"
    global DM_got $DM_got arledgr
    quietly clonevar lonind = samlet_smalt_loen_beloeb
    label variable lonind "IDAP.SAMLET_SMALT_LOEN_BELOEB"
    global DM_got $DM_got lonind
    quietly clonevar alder = jb_alder
    label variable alder "BEF.ALDER"
    global DM_got $DM_got alder
    quietly clonevar koen = jb_koen
    label variable koen "BEF.KOEN"
    global DM_got $DM_got koen
    quietly clonevar civst = jb_civst
    label variable civst "BEF.CIVST"
    global DM_got $DM_got civst
    quietly clonevar fodtdato = jb_foed_dag
    label variable fodtdato "BEF.FOED_DAG"
    global DM_got $DM_got fodtdato
    quietly clonevar bkom = jb_kom
    label variable bkom "BEF.KOM"
    global DM_got $DM_got bkom
    quietly clonevar ietype = jb_ie_type
    label variable ietype "BEF.IE_TYPE"
    global DM_got $DM_got ietype
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_idapall
program dm_idapall
    args y src
    quietly use "$DM_in/idap`src'.dta", clear
    global DM_got
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    tempfile idan
    preserve
    dm_mainjob `src'
    quietly save `"`idan'"'
    restore
    dm_left pnr "$DM_in/bef`src'.dta" jb_ "koen alder foed_dag kom ie_type opr_land aegte_id"
    dm_left pnr "$DM_in/udda`src'.dta" ju_ "hfaudd hf_vfra udd ig_vfra iginstnr almaudd erhaudd"
    dm_left pnr "`idan'" jn_ "type_2008 smalt_loen_beloeb smal_timeloen atp_beloeb cvrnr lbnr"
    dm_left pnr "$DM_in/akm`src'.dta" jk_ "disco08_alle_indk_13"
    dm_left pnr "$DM_in/ind`src'.dta" ji_ "loenmv erhvervsindk_gl"
    if `y' <= 2023 {
        rename jn_lbnr lbnr
        dm_left lbnr "$DM_in/idas`src'.dta" js_ "kom"
        rename lbnr jn_lbnr
    }
    global DM_got $DM_got pnr
    quietly generate str4 aar = "`y'"
    label variable aar "year of the file, as text"
    global DM_got $DM_got aar
    quietly clonevar koen = jb_koen
    label variable koen "BEF.KOEN"
    global DM_got $DM_got koen
    quietly clonevar alder = jb_alder
    label variable alder "BEF.ALDER"
    global DM_got $DM_got alder
    quietly clonevar foed_dag = jb_foed_dag
    label variable foed_dag "BEF.FOED_DAG"
    global DM_got $DM_got foed_dag
    quietly clonevar kom = jb_kom
    label variable kom "BEF.KOM"
    global DM_got $DM_got kom
    quietly clonevar ie_type = jb_ie_type
    label variable ie_type "BEF.IE_TYPE"
    global DM_got $DM_got ie_type
    quietly clonevar opr_land = jb_opr_land
    label variable opr_land "BEF.OPR_LAND"
    global DM_got $DM_got opr_land
    quietly clonevar aegte_nr = jb_aegte_id
    label variable aegte_nr "BEF.AEGTE_ID"
    global DM_got $DM_got aegte_nr
    quietly clonevar hfaudd = ju_hfaudd
    label variable hfaudd "UDDA.HFAUDD"
    global DM_got $DM_got hfaudd
    quietly clonevar hf_vfra = ju_hf_vfra
    label variable hf_vfra "UDDA.HF_VFRA"
    global DM_got $DM_got hf_vfra
    quietly clonevar udd = ju_udd
    label variable udd "UDDA.UDD"
    global DM_got $DM_got udd
    quietly clonevar ig_vfra = ju_ig_vfra
    label variable ig_vfra "UDDA.IG_VFRA"
    global DM_got $DM_got ig_vfra
    quietly clonevar iginstnr = ju_iginstnr
    label variable iginstnr "UDDA.IGINSTNR"
    global DM_got $DM_got iginstnr
    quietly clonevar almaudd = ju_almaudd
    label variable almaudd "UDDA.ALMAUDD"
    global DM_got $DM_got almaudd
    quietly clonevar erhaudd = ju_erhaudd
    label variable erhaudd "UDDA.ERHAUDD"
    global DM_got $DM_got erhaudd
    if `"$DM_edu"' != "" {
        dm_table ju_hfaudd hfpria audd PRIA_2015
        if `y' <= 2011 quietly replace hfpria = hfpria - 12 if hfpria > 0 & !missing(hfpria)
        dm_text hfpria
        label variable hfpria "months of UDDA.HFAUDD"
        global DM_got $DM_got hfpria
    }
    quietly clonevar type = jn_type_2008
    label variable type "IDAN.TYPE_2008 (main job)"
    global DM_got $DM_got type
    quietly clonevar joblon = jn_smalt_loen_beloeb
    label variable joblon "IDAN.SMALT_LOEN_BELOEB (main job)"
    global DM_got $DM_got joblon
    quietly clonevar timelon = jn_smal_timeloen
    label variable timelon "IDAN.SMAL_TIMELOEN (main job)"
    global DM_got $DM_got timelon
    quietly clonevar jobatp = jn_atp_beloeb
    label variable jobatp "IDAN.ATP_BELOEB (main job)"
    global DM_got $DM_got jobatp
    quietly clonevar cvrnr = jn_cvrnr
    label variable cvrnr "IDAN.CVRNR (main job)"
    global DM_got $DM_got cvrnr
    quietly clonevar lbnr = jn_lbnr
    label variable lbnr "IDAN.LBNR (main job)"
    global DM_got $DM_got lbnr
    quietly clonevar akom = js_kom
    label variable akom "IDAS.KOM (main job)"
    global DM_got $DM_got akom
    global DM_got $DM_got erhver
    global DM_got $DM_got erhver79
    global DM_got $DM_got atpxx
    quietly clonevar arledgr = arledgr_netto
    label variable arledgr "IDAP.ARLEDGR_NETTO"
    global DM_got $DM_got arledgr
    quietly clonevar lonind = samlet_smalt_loen_beloeb
    label variable lonind "IDAP.SAMLET_SMALT_LOEN_BELOEB"
    global DM_got $DM_got lonind
    quietly recode psoc_status_kode (110=12) (112=11) (120=20) (131=31) (132=32) (133=34) (134=35) (135=36) (136=37) (200=40) (311=45) (312=57) (313=46) (314=52) ///
        (315=41) (316=42) (317=43) (318=95) (319=97) (320=49) (411=93) (412=50) (413=56) (414=92) (415=94) (511=91) (512=96) (513=90) (nonmissing=.), generate(pstill)
    label variable pstill "recoded from IDAP.PSOC_STATUS_KODE"
    global DM_got $DM_got pstill
    if inrange(`y', 2010, 2013) {
        quietly clonevar disco08_alle_indk = jk_disco08_alle_indk_13
        label variable disco08_alle_indk "AKM.DISCO08_ALLE_INDK_13"
        global DM_got $DM_got disco08_alle_indk
    }
    quietly clonevar loenmv = ji_loenmv
    label variable loenmv "IND.LOENMV"
    global DM_got $DM_got loenmv
    quietly clonevar erhvervsindk_gl = ji_erhvervsindk_gl
    label variable erhvervsindk_gl "IND.ERHVERVSINDK_GL"
    global DM_got $DM_got erhvervsindk_gl
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_uddany
program dm_uddany
    args y src
    quietly use "$DM_in/udda`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    if (inrange(`y', 2008, 2014)) & `"$DM_edu"' != "" {
        dm_table hfaudd hfpria audd PRIA_2015
        if `y' <= 2011 quietly replace hfpria = hfpria - 12 if hfpria > 0 & !missing(hfpria)
        dm_text hfpria
        label variable hfpria "months of UDDA.HFAUDD"
        global DM_got $DM_got hfpria
    }
    if (inrange(`y', 2008, 2014)) & `"$DM_edu"' != "" {
        dm_table hfaudd hffsp audd AFSP1E
        label variable hffsp "8-digit code of UDDA.HFAUDD"
        global DM_got $DM_got hffsp
    }
    if (inrange(`y', 2008, 2015)) & `"$DM_edu"' != "" {
        dm_table udd igfsp udd FSP1E
        label variable igfsp "8-digit code of UDDA.UDD"
        global DM_got $DM_got igfsp
    }
    quietly clonevar hfudd = hfaudd
    label variable hfudd "UDDA.HFAUDD"
    global DM_got $DM_got hfudd
    quietly clonevar almudd = almaudd
    label variable almudd "UDDA.ALMAUDD"
    global DM_got $DM_got almudd
    quietly clonevar ekudd = erhaudd
    label variable ekudd "UDDA.ERHAUDD"
    global DM_got $DM_got ekudd
    quietly clonevar igudd = udd
    label variable igudd "UDDA.UDD"
    global DM_got $DM_got igudd
    quietly clonevar igins = iginstnr
    label variable igins "UDDA.IGINSTNR"
    global DM_got $DM_got igins
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_x_udd
program dm_x_udd
    args y src
    quietly use "$DM_in/udda`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate str4 aar = "`y'"
    label variable aar "year of the file, as text"
    global DM_got $DM_got aar
    quietly clonevar igudd = udd
    label variable igudd "UDDA.UDD"
    global DM_got $DM_got igudd
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_grund
program dm_grund
    args y src
    quietly use "$DM_in/bef`src'.dta", clear
    global DM_got
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    dm_left pnr "$DM_in/udda`src'.dta" ju_ "hfaudd"
    dm_left pnr "$DM_in/idap`src'.dta" jp_ "psoc_status_kode erhver erhver79 atpxx"
    dm_left pnr "$DM_in/ind`src'.dta" ji_ "brutto aktieindk kursakt pantakt oblakt bankakt bankgaeld oblgaeld pantgaeld koejd perindkialt erhvervsindk_gl overforsindk formueindk_ny qeftlon loenmv"
    global DM_got $DM_got pnr
    global DM_got $DM_got koen
    global DM_got $DM_got alder
    global DM_got $DM_got civst
    global DM_got $DM_got civ_vfra
    global DM_got $DM_got aegte_id
    global DM_got $DM_got antboernf
    global DM_got $DM_got antboernh
    quietly clonevar FOED_DAG = foed_dag
    label variable FOED_DAG "BEF.FOED_DAG"
    global DM_got $DM_got FOED_DAG
    quietly clonevar efalle = e_faelle_id
    label variable efalle "BEF.E_FAELLE_ID"
    global DM_got $DM_got efalle
    quietly clonevar hfaudd = ju_hfaudd
    label variable hfaudd "UDDA.HFAUDD"
    global DM_got $DM_got hfaudd
    quietly recode jp_psoc_status_kode (110=12) (112=11) (120=20) (131=31) (132=32) (133=34) (134=35) (135=36) (136=37) (200=40) (311=45) (312=57) (313=46) (314=52) ///
        (315=41) (316=42) (317=43) (318=95) (319=97) (320=49) (411=93) (412=50) (413=56) (414=92) (415=94) (511=91) (512=96) (513=90) (nonmissing=.), generate(pstill)
    label variable pstill "recoded from IDAP.PSOC_STATUS_KODE"
    global DM_got $DM_got pstill
    quietly clonevar erhver = jp_erhver
    label variable erhver "IDAP.ERHVER"
    global DM_got $DM_got erhver
    quietly clonevar erhver79 = jp_erhver79
    label variable erhver79 "IDAP.ERHVER79"
    global DM_got $DM_got erhver79
    quietly clonevar atpxx = jp_atpxx
    label variable atpxx "IDAP.ATPXX"
    global DM_got $DM_got atpxx
    quietly clonevar brutto = ji_brutto
    label variable brutto "IND.BRUTTO"
    global DM_got $DM_got brutto
    quietly clonevar aktieindk = ji_aktieindk
    label variable aktieindk "IND.AKTIEINDK"
    global DM_got $DM_got aktieindk
    quietly clonevar kursakt = ji_kursakt
    label variable kursakt "IND.KURSAKT"
    global DM_got $DM_got kursakt
    quietly clonevar pantakt = ji_pantakt
    label variable pantakt "IND.PANTAKT"
    global DM_got $DM_got pantakt
    quietly clonevar oblakt = ji_oblakt
    label variable oblakt "IND.OBLAKT"
    global DM_got $DM_got oblakt
    quietly clonevar bankakt = ji_bankakt
    label variable bankakt "IND.BANKAKT"
    global DM_got $DM_got bankakt
    quietly clonevar bankgaeld = ji_bankgaeld
    label variable bankgaeld "IND.BANKGAELD"
    global DM_got $DM_got bankgaeld
    quietly clonevar oblgaeld = ji_oblgaeld
    label variable oblgaeld "IND.OBLGAELD"
    global DM_got $DM_got oblgaeld
    quietly clonevar pantgaeld = ji_pantgaeld
    label variable pantgaeld "IND.PANTGAELD"
    global DM_got $DM_got pantgaeld
    quietly clonevar koejd = ji_koejd
    label variable koejd "IND.KOEJD"
    global DM_got $DM_got koejd
    quietly clonevar perindkialt = ji_perindkialt
    label variable perindkialt "IND.PERINDKIALT"
    global DM_got $DM_got perindkialt
    quietly clonevar erhvervsindk_gl = ji_erhvervsindk_gl
    label variable erhvervsindk_gl "IND.ERHVERVSINDK_GL"
    global DM_got $DM_got erhvervsindk_gl
    quietly clonevar overforsindk = ji_overforsindk
    label variable overforsindk "IND.OVERFORSINDK"
    global DM_got $DM_got overforsindk
    quietly clonevar formueindk_ny = ji_formueindk_ny
    label variable formueindk_ny "IND.FORMUEINDK_NY"
    global DM_got $DM_got formueindk_ny
    quietly clonevar qeftlon = ji_qeftlon
    label variable qeftlon "IND.QEFTLON"
    global DM_got $DM_got qeftlon
    quietly clonevar loenmv = ji_loenmv
    label variable loenmv "IND.LOENMV"
    global DM_got $DM_got loenmv
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_dode
program dm_dode
    args y src
    quietly use "$DM_in/dod`src'.dta", clear
    global DM_got
    quietly keep if year(doddato) <= `y'
    global DM_got $DM_got pnr
    global DM_got $DM_got doddato
    quietly clonevar dodsdato = doddato
    label variable dodsdato "DOD.DODDATO"
    global DM_got $DM_got dodsdato
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_lpr_pop
program dm_lpr_pop
    args y src
    quietly use "$DM_in/lpr_adm`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar inddto = d_inddto
    label variable inddto "LPR_ADM.D_INDDTO"
    global DM_got $DM_got inddto
    quietly clonevar uddto = d_uddto
    label variable uddto "LPR_ADM.D_UDDTO"
    global DM_got $DM_got uddto
    quietly clonevar pattype = c_pattype
    label variable pattype "LPR_ADM.C_PATTYPE"
    global DM_got $DM_got pattype
    quietly clonevar sengdage = v_sengdage
    label variable sengdage "LPR_ADM.V_SENGDAGE"
    global DM_got $DM_got sengdage
    quietly clonevar indm = c_indm
    label variable indm "LPR_ADM.C_INDM"
    global DM_got $DM_got indm
    quietly clonevar udm = c_udm
    label variable udm "LPR_ADM.C_UDM"
    global DM_got $DM_got udm
    quietly clonevar kontaars = c_kontaars
    label variable kontaars "LPR_ADM.C_KONTAARS"
    global DM_got $DM_got kontaars
    quietly clonevar adiag = c_adiag
    label variable adiag "LPR_ADM.C_ADIAG"
    global DM_got $DM_got adiag
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_lpradm
program dm_lpradm
    args y src
    quietly use "$DM_in/lpr_adm`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar inddto = d_inddto
    label variable inddto "LPR_ADM.D_INDDTO"
    global DM_got $DM_got inddto
    quietly clonevar uddto = d_uddto
    label variable uddto "LPR_ADM.D_UDDTO"
    global DM_got $DM_got uddto
    quietly clonevar pattype = c_pattype
    label variable pattype "LPR_ADM.C_PATTYPE"
    global DM_got $DM_got pattype
    quietly clonevar sengdage = v_sengdage
    label variable sengdage "LPR_ADM.V_SENGDAGE"
    global DM_got $DM_got sengdage
    quietly clonevar indm = c_indm
    label variable indm "LPR_ADM.C_INDM"
    global DM_got $DM_got indm
    quietly clonevar udm = c_udm
    label variable udm "LPR_ADM.C_UDM"
    global DM_got $DM_got udm
    quietly clonevar kontaars = c_kontaars
    label variable kontaars "LPR_ADM.C_KONTAARS"
    global DM_got $DM_got kontaars
    quietly clonevar adiag = c_adiag
    label variable adiag "LPR_ADM.C_ADIAG"
    global DM_got $DM_got adiag
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_lpr_indlaeggelser_
program dm_lpr_indlaeggelser_
    args y src
    quietly use "$DM_in/lpr_adm`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar inddto = d_inddto
    label variable inddto "LPR_ADM.D_INDDTO"
    global DM_got $DM_got inddto
    quietly clonevar uddto = d_uddto
    label variable uddto "LPR_ADM.D_UDDTO"
    global DM_got $DM_got uddto
    quietly clonevar pattype = c_pattype
    label variable pattype "LPR_ADM.C_PATTYPE"
    global DM_got $DM_got pattype
    quietly clonevar sengdage = v_sengdage
    label variable sengdage "LPR_ADM.V_SENGDAGE"
    global DM_got $DM_got sengdage
    quietly clonevar indm = c_indm
    label variable indm "LPR_ADM.C_INDM"
    global DM_got $DM_got indm
    quietly clonevar udm = c_udm
    label variable udm "LPR_ADM.C_UDM"
    global DM_got $DM_got udm
    quietly clonevar kontaars = c_kontaars
    label variable kontaars "LPR_ADM.C_KONTAARS"
    global DM_got $DM_got kontaars
    quietly clonevar adiag = c_adiag
    label variable adiag "LPR_ADM.C_ADIAG"
    global DM_got $DM_got adiag
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_lpr_diagnoser
program dm_lpr_diagnoser
    args y src
    quietly use "$DM_in/lpr_diag`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar diag = c_diag
    label variable diag "LPR_DIAG.C_DIAG"
    global DM_got $DM_got diag
    quietly clonevar diagtype = c_diagtype
    label variable diagtype "LPR_DIAG.C_DIAGTYPE"
    global DM_got $DM_got diagtype
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_lprdiag
program dm_lprdiag
    args y src
    quietly use "$DM_in/lpr_diag`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar diag = c_diag
    label variable diag "LPR_DIAG.C_DIAG"
    global DM_got $DM_got diag
    quietly clonevar diagtype = c_diagtype
    label variable diagtype "LPR_DIAG.C_DIAGTYPE"
    global DM_got $DM_got diagtype
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_lprdiagupd
program dm_lprdiagupd
    args y src
    quietly use "$DM_in/lpr_diag`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_lprpop
program dm_lprpop
    args y src
    quietly use "$DM_in/lpr_adm`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar inddto = d_inddto
    label variable inddto "LPR_ADM.D_INDDTO"
    global DM_got $DM_got inddto
    quietly clonevar uddto = d_uddto
    label variable uddto "LPR_ADM.D_UDDTO"
    global DM_got $DM_got uddto
    quietly clonevar pattype = c_pattype
    label variable pattype "LPR_ADM.C_PATTYPE"
    global DM_got $DM_got pattype
    quietly clonevar sengdage = v_sengdage
    label variable sengdage "LPR_ADM.V_SENGDAGE"
    global DM_got $DM_got sengdage
    quietly clonevar indm = c_indm
    label variable indm "LPR_ADM.C_INDM"
    global DM_got $DM_got indm
    quietly clonevar udm = c_udm
    label variable udm "LPR_ADM.C_UDM"
    global DM_got $DM_got udm
    quietly clonevar kontaars = c_kontaars
    label variable kontaars "LPR_ADM.C_KONTAARS"
    global DM_got $DM_got kontaars
    quietly clonevar adiag = c_adiag
    label variable adiag "LPR_ADM.C_ADIAG"
    global DM_got $DM_got adiag
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_lpradmdiag
program dm_lpradmdiag
    args y src
    quietly use "$DM_in/lpr_diag`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    dm_left recnum "$DM_in/lpr_adm`src'.dta" jm_ "pnr c_pattype d_inddto d_uddto c_adiag"
    quietly clonevar pnr = jm_pnr
    label variable pnr "LPR_ADM.PNR"
    global DM_got $DM_got pnr
    quietly clonevar c_pattype = jm_c_pattype
    label variable c_pattype "LPR_ADM.C_PATTYPE"
    global DM_got $DM_got c_pattype
    quietly clonevar d_inddto = jm_d_inddto
    label variable d_inddto "LPR_ADM.D_INDDTO"
    global DM_got $DM_got d_inddto
    quietly clonevar d_uddto = jm_d_uddto
    label variable d_uddto "LPR_ADM.D_UDDTO"
    global DM_got $DM_got d_uddto
    quietly clonevar c_adiag = jm_c_adiag
    label variable c_adiag "LPR_ADM.C_ADIAG"
    global DM_got $DM_got c_adiag
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_ftdb_father
program dm_ftdb_father
    args y src
    quietly use "$DM_in/ftbarn`src'.dta", clear
    global DM_got
    quietly clonevar pnrf = far1
    label variable pnrf "FTBARN.FAR1"
    global DM_got $DM_got pnrf
    quietly clonevar pnrm = mor1
    label variable pnrm "FTBARN.MOR1"
    global DM_got $DM_got pnrm
    quietly clonevar pnrb = pnr
    label variable pnrb "FTBARN.PNR"
    global DM_got $DM_got pnrb
    global DM_got $DM_got koen
    global DM_got $DM_got foed_dag
    quietly drop if pnrf == ""
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_ftdb_mother
program dm_ftdb_mother
    args y src
    quietly use "$DM_in/ftbarn`src'.dta", clear
    global DM_got
    quietly clonevar pnrf = far1
    label variable pnrf "FTBARN.FAR1"
    global DM_got $DM_got pnrf
    quietly clonevar pnrm = mor1
    label variable pnrm "FTBARN.MOR1"
    global DM_got $DM_got pnrm
    quietly clonevar pnrb = pnr
    label variable pnrb "FTBARN.PNR"
    global DM_got $DM_got pnrb
    global DM_got $DM_got koen
    global DM_got $DM_got foed_dag
    quietly drop if pnrm == ""
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_mfrmorfar
program dm_mfrmorfar
    args y src
    quietly use "$DM_in/ftbarn`src'.dta", clear
    global DM_got
    global DM_got $DM_got pnr
    quietly clonevar pnrf = far1
    label variable pnrf "FTBARN.FAR1"
    global DM_got $DM_got pnrf
    quietly clonevar pnrm = mor1
    label variable pnrm "FTBARN.MOR1"
    global DM_got $DM_got pnrm
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_bef
program dm_bef
    args y src
    quietly use "$DM_in/bef`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar efalle = e_faelle_id
    label variable efalle "BEF.E_FAELLE_ID"
    global DM_got $DM_got efalle
    quietly clonevar pnrm = mor_id
    label variable pnrm "BEF.MOR_ID"
    global DM_got $DM_got pnrm
    quietly clonevar pnrf = far_id
    label variable pnrf "BEF.FAR_ID"
    global DM_got $DM_got pnrf
    quietly clonevar foeddato = foed_dag
    label variable foeddato "BEF.FOED_DAG"
    global DM_got $DM_got foeddato
    quietly clonevar aegte_nr = aegte_id
    label variable aegte_nr "BEF.AEGTE_ID"
    global DM_got $DM_got aegte_nr
    quietly clonevar mor_nr = mor_id
    label variable mor_nr "BEF.MOR_ID"
    global DM_got $DM_got mor_nr
    quietly clonevar far_nr = far_id
    label variable far_nr "BEF.FAR_ID"
    global DM_got $DM_got far_nr
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_udda
program dm_udda
    args y src
    quietly use "$DM_in/udda`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    if (inrange(`y', 2008, 2014)) & `"$DM_edu"' != "" {
        dm_table hfaudd hfpria audd PRIA_2015
        if `y' <= 2011 quietly replace hfpria = hfpria - 12 if hfpria > 0 & !missing(hfpria)
        dm_text hfpria
        label variable hfpria "months of UDDA.HFAUDD"
        global DM_got $DM_got hfpria
    }
    if (inrange(`y', 2009, 2009)) & `"$DM_edu"' != "" {
        dm_table hfaudd hfpria_n audd PRIA_2015
        if `y' <= 2011 quietly replace hfpria_n = hfpria_n - 12 if hfpria_n > 0 & !missing(hfpria_n)
        label variable hfpria_n "months of UDDA.HFAUDD"
        global DM_got $DM_got hfpria_n
    }
    if (inrange(`y', 2008, 2014)) & `"$DM_edu"' != "" {
        dm_table almaudd almpria audd PRIA_2015
        if `y' <= 2011 quietly replace almpria = almpria - 12 if almpria > 0 & !missing(almpria)
        dm_text almpria
        label variable almpria "months of UDDA.ALMAUDD"
        global DM_got $DM_got almpria
    }
    if (inrange(`y', 2008, 2014)) & `"$DM_edu"' != "" {
        dm_table erhaudd ekpria audd PRIA_2015
        if `y' <= 2011 quietly replace ekpria = ekpria - 12 if ekpria > 0 & !missing(ekpria)
        dm_text ekpria
        label variable ekpria "months of UDDA.ERHAUDD"
        global DM_got $DM_got ekpria
    }
    quietly clonevar udd_n = udd
    label variable udd_n "UDDA.UDD"
    global DM_got $DM_got udd_n
    if (inrange(`y', 2008, 2014)) & `"$DM_edu"' != "" {
        dm_table hfaudd hffsp audd AFSP1E
        label variable hffsp "8-digit code of UDDA.HFAUDD"
        global DM_got $DM_got hffsp
    }
    if (inrange(`y', 2008, 2015)) & `"$DM_edu"' != "" {
        dm_table udd igfsp udd FSP1E
        label variable igfsp "8-digit code of UDDA.UDD"
        global DM_got $DM_got igfsp
    }
    if inrange(`y', 2008, 2009) {
        quietly clonevar hfudd = hfaudd
        label variable hfudd "UDDA.HFAUDD"
        global DM_got $DM_got hfudd
    }
    if inrange(`y', 2008, 2009) {
        quietly clonevar almudd = almaudd
        label variable almudd "UDDA.ALMAUDD"
        global DM_got $DM_got almudd
    }
    if inrange(`y', 2008, 2009) {
        quietly clonevar ekudd = erhaudd
        label variable ekudd "UDDA.ERHAUDD"
        global DM_got $DM_got ekudd
    }
    if inrange(`y', 2008, 2009) {
        quietly clonevar igudd = udd
        label variable igudd "UDDA.UDD"
        global DM_got $DM_got igudd
    }
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_idap
program dm_idap
    args y src
    quietly use "$DM_in/idap`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    if inrange(`y', 2008, 2022) {
        quietly clonevar atp_aar = atpxx
        label variable atp_aar "IDAP.ATPXX"
        global DM_got $DM_got atp_aar
    }
    if inrange(`y', 2008, 2022) {
        quietly clonevar atpaar = atpxx
        label variable atpaar "IDAP.ATPXX"
        global DM_got $DM_got atpaar
    }
    quietly clonevar erhverv_akk = erhver
    label variable erhverv_akk "IDAP.ERHVER"
    global DM_got $DM_got erhverv_akk
    quietly clonevar erhverv_1979 = erhver79
    label variable erhverv_1979 "IDAP.ERHVER79"
    global DM_got $DM_got erhverv_1979
    quietly clonevar atp_beloeb_satsb = atpxx
    label variable atp_beloeb_satsb "IDAP.ATPXX"
    global DM_got $DM_got atp_beloeb_satsb
    quietly clonevar job_p_socio_kode = psoc_status_kode
    label variable job_p_socio_kode "IDAP.PSOC_STATUS_KODE"
    global DM_got $DM_got job_p_socio_kode
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_idan
program dm_idan
    args y src
    quietly use "$DM_in/idan`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    if `y' <= 2023 {
        dm_left lbnr "$DM_in/idas`src'.dta" js1_ "kom"
    }
    quietly clonevar type = type_2008
    label variable type "IDAN.TYPE_2008"
    global DM_got $DM_got type
    quietly clonevar ansdage = ansdage_2008
    label variable ansdage "IDAN.ANSDAGE_2008"
    global DM_got $DM_got ansdage
    quietly clonevar job_type = type_2008
    label variable job_type "IDAN.TYPE_2008"
    global DM_got $DM_got job_type
    quietly clonevar job_cvrnr = cvrnr
    label variable job_cvrnr "IDAN.CVRNR"
    global DM_got $DM_got job_cvrnr
    quietly clonevar job_loen_beloeb_smal = smalt_loen_beloeb
    label variable job_loen_beloeb_smal "IDAN.SMALT_LOEN_BELOEB"
    global DM_got $DM_got job_loen_beloeb_smal
    quietly clonevar job_time_loen_smal = smal_timeloen
    label variable job_time_loen_smal "IDAN.SMAL_TIMELOEN"
    global DM_got $DM_got job_time_loen_smal
    quietly clonevar job_time_loen_bred = bred_timeloen
    label variable job_time_loen_bred "IDAN.BRED_TIMELOEN"
    global DM_got $DM_got job_time_loen_bred
    quietly clonevar job_atp_beloeb_satsb = atp_beloeb
    label variable job_atp_beloeb_satsb "IDAN.ATP_BELOEB"
    global DM_got $DM_got job_atp_beloeb_satsb
    if inrange(`y', 2008, 2023) {
        quietly clonevar job_kom_kode = js1_kom
        label variable job_kom_kode "IDAS.KOM"
        global DM_got $DM_got job_kom_kode
    }
    quietly clonevar job_branche_db07 = arb_hoved_bra_db07
    label variable job_branche_db07 "IDAN.ARB_HOVED_BRA_DB07"
    global DM_got $DM_got job_branche_db07
    quietly clonevar job_disco_kode = disco_kode
    label variable job_disco_kode "IDAN.DISCO_KODE"
    global DM_got $DM_got job_disco_kode
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_idas
program dm_idas
    args y src
    quietly use "$DM_in/idas`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar arb_branche_db07 = arb_hoved_bra_db07
    label variable arb_branche_db07 "IDAS.ARB_HOVED_BRA_DB07"
    global DM_got $DM_got arb_branche_db07
    quietly clonevar branche07 = arb_hoved_bra_db07
    label variable branche07 "IDAS.ARB_HOVED_BRA_DB07"
    global DM_got $DM_got branche07
    quietly clonevar arb_kom_kode = kom
    label variable arb_kom_kode "IDAS.KOM"
    global DM_got $DM_got arb_kom_kode
    quietly clonevar arb_ansat_antal_nov = antnov
    label variable arb_ansat_antal_nov "IDAS.ANTNOV"
    global DM_got $DM_got arb_ansat_antal_nov
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_ind
program dm_ind
    args y src
    quietly use "$DM_in/ind`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar koejd_ny05 = ejendomsvurdering
    label variable koejd_ny05 "IND.EJENDOMSVURDERING"
    global DM_got $DM_got koejd_ny05
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_ras
program dm_ras
    args y src
    quietly use "$DM_in/ras`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar heltid_deltid_32_kode = heltid_32_kode
    label variable heltid_deltid_32_kode "RAS.HELTID_32_KODE"
    global DM_got $DM_got heltid_deltid_32_kode
    quietly clonevar job_socio_kode = soc_status_kode
    label variable job_socio_kode "RAS.SOC_STATUS_KODE"
    global DM_got $DM_got job_socio_kode
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_bfl
program dm_bfl
    args y src
    quietly use "$DM_in/bfl`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar start_dato = ajo_job_start_dato
    label variable start_dato "BFL.AJO_JOB_START_DATO"
    global DM_got $DM_got start_dato
    quietly clonevar slut_dato = ajo_job_slut_dato
    label variable slut_dato "BFL.AJO_JOB_SLUT_DATO"
    global DM_got $DM_got slut_dato
    quietly clonevar job_cvrnr = ajo_cvr_nr_fra_prod_job
    label variable job_cvrnr "BFL.AJO_CVR_NR_FRA_PROD_JOB"
    global DM_got $DM_got job_cvrnr
    quietly clonevar job_kom_kode = ajo_arb_komkode
    label variable job_kom_kode "BFL.AJO_ARB_KOMKODE"
    global DM_got $DM_got job_kom_kode
    quietly clonevar job_branche_db07 = ajo_branche07
    label variable job_branche_db07 "BFL.AJO_BRANCHE07"
    global DM_got $DM_got job_branche_db07
    quietly clonevar job_loen_beloeb_smal = ajo_smalt_loenbeloeb
    label variable job_loen_beloeb_smal "BFL.AJO_SMALT_LOENBELOEB"
    global DM_got $DM_got job_loen_beloeb_smal
    quietly clonevar job_loen_beloeb_bred = ajo_bredt_loenbeloeb
    label variable job_loen_beloeb_bred "BFL.AJO_BREDT_LOENBELOEB"
    global DM_got $DM_got job_loen_beloeb_bred
    quietly clonevar job_loen_timer = ajo_loentimer
    label variable job_loen_timer "BFL.AJO_LOENTIMER"
    global DM_got $DM_got job_loen_timer
    quietly clonevar job_indberettede_loentimer = ajo_indberettede_loentimer
    label variable job_indberettede_loentimer "BFL.AJO_INDBERETTEDE_LOENTIMER"
    global DM_got $DM_got job_indberettede_loentimer
    quietly clonevar job_fuldtid_beskaeftiget = ajo_fuldtid_beskaeftiget
    label variable job_fuldtid_beskaeftiget "BFL.AJO_FULDTID_BESKAEFTIGET"
    global DM_got $DM_got job_fuldtid_beskaeftiget
    quietly clonevar job_disco_kode = vmo_disco_kode
    label variable job_disco_kode "BFL.VMO_DISCO_KODE"
    global DM_got $DM_got job_disco_kode
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_real
program dm_real
    args y src
    quietly use "$DM_in/real`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    if inrange(`y', 2019, 2021) {
        quietly clonevar laannr2018 = laannr
        label variable laannr2018 "REAL.LAANNR"
        global DM_got $DM_got laannr2018
    }
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_pensform
program dm_pensform
    args y src
    quietly use "$DM_in/pensform`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar kontraktnr = pf_ktraknr_dst
    label variable kontraktnr "PENSFORM.PF_KTRAKNR_DST"
    global DM_got $DM_got kontraktnr
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_firm
program dm_firm
    args y src
    quietly use "$DM_in/firm`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar oms_firm = gf_oms
    label variable oms_firm "FIRM.GF_OMS"
    global DM_got $DM_got oms_firm
    quietly clonevar at_firm = gf_at
    label variable at_firm "FIRM.GF_AT"
    global DM_got $DM_got at_firm
    quietly clonevar egul_firm = gf_egul
    label variable egul_firm "FIRM.GF_EGUL"
    global DM_got $DM_got egul_firm
    quietly clonevar ainv_firm = gf_ainv
    label variable ainv_firm "FIRM.GF_AINV"
    global DM_got $DM_got ainv_firm
    quietly clonevar rfep_firm = gf_rfep
    label variable rfep_firm "FIRM.GF_RFEP"
    global DM_got $DM_got rfep_firm
    quietly clonevar cvr_ansat_nov_antal = gf_ansatte
    label variable cvr_ansat_nov_antal "FIRM.GF_ANSATTE"
    global DM_got $DM_got cvr_ansat_nov_antal
    quietly clonevar cvr_branche_db07 = gf_branche
    label variable cvr_branche_db07 "FIRM.GF_BRANCHE"
    global DM_got $DM_got cvr_branche_db07
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_fire
program dm_fire
    args y src
    quietly use "$DM_in/fire`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    if inrange(`y', 2009, 2021) {
        quietly clonevar cvrnr = hoved_cvr_nr
        label variable cvrnr "FIRE.HOVED_CVR_NR"
        global DM_got $DM_got cvrnr
    }
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_akm
program dm_akm
    args y src
    quietly use "$DM_in/akm`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    if inrange(`y', 2010, 2013) {
        quietly clonevar disco08_alle_indk = disco08_alle_indk_13
        label variable disco08_alle_indk "AKM.DISCO08_ALLE_INDK_13"
        global DM_got $DM_got disco08_alle_indk
    }
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_lpr_diag
program dm_lpr_diag
    args y src
    quietly use "$DM_in/lpr_diag`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar diag = c_diag
    label variable diag "LPR_DIAG.C_DIAG"
    global DM_got $DM_got diag
    quietly clonevar diagtype = c_diagtype
    label variable diagtype "LPR_DIAG.C_DIAGTYPE"
    global DM_got $DM_got diagtype
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_ejvk
program dm_ejvk
    args y src
    quietly use "$DM_in/ejvk`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar ejdnr = ejendomsnummer
    label variable ejdnr "EJVK.EJENDOMSNUMMER"
    global DM_got $DM_got ejdnr
    quietly clonevar komnr = kom
    label variable komnr "EJVK.KOM"
    global DM_got $DM_got komnr
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_ejer
program dm_ejer
    args y src
    quietly use "$DM_in/ejer`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar ejdnr = ejendomsnummer
    label variable ejdnr "EJER.EJENDOMSNUMMER"
    global DM_got $DM_got ejdnr
    quietly clonevar komnr = kom
    label variable komnr "EJER.KOM"
    global DM_got $DM_got komnr
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_formejer
program dm_formejer
    args y src
    quietly use "$DM_in/formejer`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar ejdnr = ejendomsnummer
    label variable ejdnr "FORMEJER.EJENDOMSNUMMER"
    global DM_got $DM_got ejdnr
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_ejsa
program dm_ejsa
    args y src
    quietly use "$DM_in/ejsa`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar ejdnr = ejendomsnummer
    label variable ejdnr "EJSA.EJENDOMSNUMMER"
    global DM_got $DM_got ejdnr
    quietly clonevar kom = kom_kd
    label variable kom "EJSA.KOM_KD"
    global DM_got $DM_got kom
    quietly clonevar kdato = kont_omregn_dato
    label variable kdato "EJSA.KONT_OMREGN_DATO"
    global DM_got $DM_got kdato
    quietly clonevar skdato = skoede_dato
    label variable skdato "EJSA.SKOEDE_DATO"
    global DM_got $DM_got skdato
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_bol
program dm_bol
    args y src
    quietly use "$DM_in/bol`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar ejdnr = ejendomsnummer
    label variable ejdnr "BOL.EJENDOMSNUMMER"
    global DM_got $DM_got ejdnr
    quietly clonevar ejerlejnr = ejerlejlighedsnummer
    label variable ejerlejnr "BOL.EJERLEJLIGHEDSNUMMER"
    global DM_got $DM_got ejerlejnr
    quietly clonevar boligtyp = boligtype
    label variable boligtyp "BOL.BOLIGTYPE"
    global DM_got $DM_got boligtyp
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_ftdb
program dm_ftdb
    args y src
    quietly use "$DM_in/ftdb`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar pnr = pnrb
    label variable pnr "FTDB.PNRB"
    global DM_got $DM_got pnr
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_fida
program dm_fida
    args y src
    quietly use "$DM_in/fida`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar jurnr = cvrnr
    label variable jurnr "FIDA.CVRNR"
    global DM_got $DM_got jurnr
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_ofre
program dm_ofre
    args y src
    quietly use "$DM_in/krof`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_kvindeboern
program dm_kvindeboern
    args y src
    quietly use "$DM_in/ftdb`src'.dta", clear
    global DM_got
    quietly clonevar pnr = pnrm
    label variable pnr "FTDB.PNRM"
    global DM_got $DM_got pnr
    global DM_got $DM_got fodtdato
    global DM_got $DM_got kqn
    global DM_got $DM_got mdoed
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_fertilitet
program dm_fertilitet
    args y src
    quietly use "$DM_in/ftdb`src'.dta", clear
    global DM_got
    global DM_got $DM_got pnrb
    global DM_got $DM_got pnrm
    global DM_got $DM_got pnrf
    global DM_got $DM_got fodtdato
    global DM_got $DM_got kqn
    global DM_got $DM_got mdoed
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_psykadm
program dm_psykadm
    args y src
    quietly use "$DM_in/psyk_adm`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_lpsyadm
program dm_lpsyadm
    args y src
    quietly use "$DM_in/psyk_adm`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_vars
program dm_vars
    args y src
    quietly use "$DM_in/vars`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate str4 aar = "`y'"
    label variable aar "year of the file, as text"
    global DM_got $DM_got aar
    quietly clonevar vare_nr = varenr
    label variable vare_nr "VARS.VARENR"
    global DM_got $DM_got vare_nr
    quietly clonevar rapport_id = fag_nr
    label variable rapport_id "VARS.FAG_NR"
    global DM_got $DM_got rapport_id
    quietly clonevar jurnr = cvrnr
    label variable jurnr "VARS.CVRNR"
    global DM_got $DM_got jurnr
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_fui
program dm_fui
    args y src
    local reg = cond(`y' <= 2008, "fui", "fui_forsk")
    quietly use "$DM_in/`reg'`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    if inrange(`y', 2009, 2024) {
        quietly generate double k_total = 0
        if inrange(`y', 2009, 2014) foreach v in k_dk_er_konc k_dk_er_andre k_dk_hl k_dk_gts k_dk_off_forskinst k_dk_andre k_u_er_konc k_u_er_andre k_u_off k_dk_kons_virk k_u_er_kons_virk {
            quietly replace k_total = k_total + `v' if `v' > 0 & !missing(`v')
        }
        if inrange(`y', 2015, 2018) foreach v in k_dk_gts k_egen_konc k_hl k_andre_er_kons k_andre {
            quietly replace k_total = k_total + `v' if `v' > 0 & !missing(`v')
        }
        if inrange(`y', 2019, 2099) foreach v in k_dk_er_konc k_dk_er_andre k_dk_hl k_dk_gts k_dk_off_forskinst k_dk_andre k_u_er_konc k_u_er_andre k_u_off k_dk_kons_virk k_u_er_kons_virk {
            quietly replace k_total = k_total + `v' if `v' > 0 & !missing(`v')
        }
        label variable k_total "FUI_FORSK: K_ columns added up, without -9999"
        global DM_got $DM_got k_total
    }
    if inrange(`y', 2008, 2008) {
        quietly generate double u_total = 0
        if inrange(`y', 2008, 2008) foreach v in u_lon u_oevdrift u_anlaeg u_app {
            quietly replace u_total = u_total + `v' if `v' > 0 & !missing(`v')
        }
        label variable u_total "FUI_FORSK: U_ columns added up, without -9999"
        global DM_got $DM_got u_total
    }
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_urte
program dm_urte
    args y src
    quietly use "$DM_in/raw_urte_pers`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate int year = `y'
    label variable year "year of the file, as a number"
    global DM_got $DM_got year
    if inrange(`y', 2020, 2025) {
        quietly generate int indk_aar = `y'
        label variable indk_aar "year of the file, as a number"
        global DM_got $DM_got indk_aar
    }
    quietly clonevar kto_final = kto_nr
    label variable kto_final "RAW_URTE_PERS.KTO_NR"
    global DM_got $DM_got kto_final
    quietly clonevar ejerstatu_kod = ejerstatus_kod
    label variable ejerstatu_kod "RAW_URTE_PERS.EJERSTATUS_KOD"
    global DM_got $DM_got ejerstatu_kod
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_urtepers
program dm_urtepers
    args y src
    quietly use "$DM_in/raw_urte_pers`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate int year = `y'
    label variable year "year of the file, as a number"
    global DM_got $DM_got year
    if inrange(`y', 2020, 2025) {
        quietly generate int indk_aar = `y'
        label variable indk_aar "year of the file, as a number"
        global DM_got $DM_got indk_aar
    }
    quietly clonevar kto_final = kto_nr
    label variable kto_final "RAW_URTE_PERS.KTO_NR"
    global DM_got $DM_got kto_final
    quietly clonevar ejerstatu_kod = ejerstatus_kod
    label variable ejerstatu_kod "RAW_URTE_PERS.EJERSTATUS_KOD"
    global DM_got $DM_got ejerstatu_kod
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_irte
program dm_irte
    args y src
    quietly use "$DM_in/raw_irte_pers`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate int year = `y'
    label variable year "year of the file, as a number"
    global DM_got $DM_got year
    if inrange(`y', 2020, 2025) {
        quietly generate int indk_aar = `y'
        label variable indk_aar "year of the file, as a number"
        global DM_got $DM_got indk_aar
    }
    quietly clonevar kto_final = kto_nr
    label variable kto_final "RAW_IRTE_PERS.KTO_NR"
    global DM_got $DM_got kto_final
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_irtepers
program dm_irtepers
    args y src
    quietly use "$DM_in/raw_irte_pers`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate int year = `y'
    label variable year "year of the file, as a number"
    global DM_got $DM_got year
    if inrange(`y', 2020, 2025) {
        quietly generate int indk_aar = `y'
        label variable indk_aar "year of the file, as a number"
        global DM_got $DM_got indk_aar
    }
    quietly clonevar kto_final = kto_nr
    label variable kto_final "RAW_IRTE_PERS.KTO_NR"
    global DM_got $DM_got kto_final
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_idapall5
program dm_idapall5
    args y src
    quietly use "$DM_in/idap`src'.dta", clear
    global DM_got
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    tempfile idan
    preserve
    dm_mainjob `src'
    quietly save `"`idan'"'
    restore
    dm_left pnr "$DM_in/bef`src'.dta" jb_ "koen alder foed_dag kom ie_type opr_land aegte_id"
    dm_left pnr "$DM_in/udda`src'.dta" ju_ "hfaudd hf_vfra udd ig_vfra iginstnr almaudd erhaudd"
    dm_left pnr "`idan'" jn_ "type_2008 smalt_loen_beloeb smal_timeloen atp_beloeb cvrnr lbnr"
    dm_left pnr "$DM_in/akm`src'.dta" jk_ "disco08_alle_indk_13"
    dm_left pnr "$DM_in/ind`src'.dta" ji_ "loenmv erhvervsindk_gl"
    if `y' <= 2023 {
        rename jn_lbnr lbnr
        dm_left lbnr "$DM_in/idas`src'.dta" js_ "kom"
        rename lbnr jn_lbnr
    }
    global DM_got $DM_got pnr
    quietly generate str4 aar = "`y'"
    label variable aar "year of the file, as text"
    global DM_got $DM_got aar
    quietly clonevar koen = jb_koen
    label variable koen "BEF.KOEN"
    global DM_got $DM_got koen
    quietly clonevar alder = jb_alder
    label variable alder "BEF.ALDER"
    global DM_got $DM_got alder
    quietly clonevar foed_dag = jb_foed_dag
    label variable foed_dag "BEF.FOED_DAG"
    global DM_got $DM_got foed_dag
    quietly clonevar kom = jb_kom
    label variable kom "BEF.KOM"
    global DM_got $DM_got kom
    quietly clonevar ie_type = jb_ie_type
    label variable ie_type "BEF.IE_TYPE"
    global DM_got $DM_got ie_type
    quietly clonevar opr_land = jb_opr_land
    label variable opr_land "BEF.OPR_LAND"
    global DM_got $DM_got opr_land
    quietly clonevar aegte_nr = jb_aegte_id
    label variable aegte_nr "BEF.AEGTE_ID"
    global DM_got $DM_got aegte_nr
    quietly clonevar hfaudd = ju_hfaudd
    label variable hfaudd "UDDA.HFAUDD"
    global DM_got $DM_got hfaudd
    quietly clonevar hf_vfra = ju_hf_vfra
    label variable hf_vfra "UDDA.HF_VFRA"
    global DM_got $DM_got hf_vfra
    quietly clonevar udd = ju_udd
    label variable udd "UDDA.UDD"
    global DM_got $DM_got udd
    quietly clonevar ig_vfra = ju_ig_vfra
    label variable ig_vfra "UDDA.IG_VFRA"
    global DM_got $DM_got ig_vfra
    quietly clonevar iginstnr = ju_iginstnr
    label variable iginstnr "UDDA.IGINSTNR"
    global DM_got $DM_got iginstnr
    quietly clonevar almaudd = ju_almaudd
    label variable almaudd "UDDA.ALMAUDD"
    global DM_got $DM_got almaudd
    quietly clonevar erhaudd = ju_erhaudd
    label variable erhaudd "UDDA.ERHAUDD"
    global DM_got $DM_got erhaudd
    if `"$DM_edu"' != "" {
        dm_table ju_hfaudd hfpria audd PRIA_2015
        if `y' <= 2011 quietly replace hfpria = hfpria - 12 if hfpria > 0 & !missing(hfpria)
        dm_text hfpria
        label variable hfpria "months of UDDA.HFAUDD"
        global DM_got $DM_got hfpria
    }
    quietly clonevar type = jn_type_2008
    label variable type "IDAN.TYPE_2008 (main job)"
    global DM_got $DM_got type
    quietly clonevar joblon = jn_smalt_loen_beloeb
    label variable joblon "IDAN.SMALT_LOEN_BELOEB (main job)"
    global DM_got $DM_got joblon
    quietly clonevar timelon = jn_smal_timeloen
    label variable timelon "IDAN.SMAL_TIMELOEN (main job)"
    global DM_got $DM_got timelon
    quietly clonevar jobatp = jn_atp_beloeb
    label variable jobatp "IDAN.ATP_BELOEB (main job)"
    global DM_got $DM_got jobatp
    quietly clonevar cvrnr = jn_cvrnr
    label variable cvrnr "IDAN.CVRNR (main job)"
    global DM_got $DM_got cvrnr
    quietly clonevar lbnr = jn_lbnr
    label variable lbnr "IDAN.LBNR (main job)"
    global DM_got $DM_got lbnr
    quietly clonevar akom = js_kom
    label variable akom "IDAS.KOM (main job)"
    global DM_got $DM_got akom
    global DM_got $DM_got erhver
    global DM_got $DM_got erhver79
    global DM_got $DM_got atpxx
    quietly clonevar arledgr = arledgr_netto
    label variable arledgr "IDAP.ARLEDGR_NETTO"
    global DM_got $DM_got arledgr
    quietly clonevar lonind = samlet_smalt_loen_beloeb
    label variable lonind "IDAP.SAMLET_SMALT_LOEN_BELOEB"
    global DM_got $DM_got lonind
    quietly recode psoc_status_kode (110=12) (112=11) (120=20) (131=31) (132=32) (133=34) (134=35) (135=36) (136=37) (200=40) (311=45) (312=57) (313=46) (314=52) ///
        (315=41) (316=42) (317=43) (318=95) (319=97) (320=49) (411=93) (412=50) (413=56) (414=92) (415=94) (511=91) (512=96) (513=90) (nonmissing=.), generate(pstill)
    label variable pstill "recoded from IDAP.PSOC_STATUS_KODE"
    global DM_got $DM_got pstill
    if inrange(`y', 2010, 2013) {
        quietly clonevar disco08_alle_indk = jk_disco08_alle_indk_13
        label variable disco08_alle_indk "AKM.DISCO08_ALLE_INDK_13"
        global DM_got $DM_got disco08_alle_indk
    }
    quietly clonevar loenmv = ji_loenmv
    label variable loenmv "IND.LOENMV"
    global DM_got $DM_got loenmv
    quietly clonevar erhvervsindk_gl = ji_erhvervsindk_gl
    label variable erhvervsindk_gl "IND.ERHVERVSINDK_GL"
    global DM_got $DM_got erhvervsindk_gl
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_uddaupd
program dm_uddaupd
    args y src
    quietly use "$DM_in/udda`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly generate long dm_row = _n          // merge moves the rows; they go back at the end
    if (inrange(`y', 2008, 2014)) & `"$DM_edu"' != "" {
        dm_table hfaudd hfpria audd PRIA_2015
        if `y' <= 2011 quietly replace hfpria = hfpria - 12 if hfpria > 0 & !missing(hfpria)
        dm_text hfpria
        label variable hfpria "months of UDDA.HFAUDD"
        global DM_got $DM_got hfpria
    }
    if (inrange(`y', 2009, 2009)) & `"$DM_edu"' != "" {
        dm_table hfaudd hfpria_n audd PRIA_2015
        if `y' <= 2011 quietly replace hfpria_n = hfpria_n - 12 if hfpria_n > 0 & !missing(hfpria_n)
        label variable hfpria_n "months of UDDA.HFAUDD"
        global DM_got $DM_got hfpria_n
    }
    if (inrange(`y', 2008, 2014)) & `"$DM_edu"' != "" {
        dm_table almaudd almpria audd PRIA_2015
        if `y' <= 2011 quietly replace almpria = almpria - 12 if almpria > 0 & !missing(almpria)
        dm_text almpria
        label variable almpria "months of UDDA.ALMAUDD"
        global DM_got $DM_got almpria
    }
    if (inrange(`y', 2008, 2014)) & `"$DM_edu"' != "" {
        dm_table erhaudd ekpria audd PRIA_2015
        if `y' <= 2011 quietly replace ekpria = ekpria - 12 if ekpria > 0 & !missing(ekpria)
        dm_text ekpria
        label variable ekpria "months of UDDA.ERHAUDD"
        global DM_got $DM_got ekpria
    }
    quietly clonevar udd_n = udd
    label variable udd_n "UDDA.UDD"
    global DM_got $DM_got udd_n
    if (inrange(`y', 2008, 2014)) & `"$DM_edu"' != "" {
        dm_table hfaudd hffsp audd AFSP1E
        label variable hffsp "8-digit code of UDDA.HFAUDD"
        global DM_got $DM_got hffsp
    }
    if (inrange(`y', 2008, 2015)) & `"$DM_edu"' != "" {
        dm_table udd igfsp udd FSP1E
        label variable igfsp "8-digit code of UDDA.UDD"
        global DM_got $DM_got igfsp
    }
    if inrange(`y', 2008, 2009) {
        quietly clonevar hfudd = hfaudd
        label variable hfudd "UDDA.HFAUDD"
        global DM_got $DM_got hfudd
    }
    if inrange(`y', 2008, 2009) {
        quietly clonevar almudd = almaudd
        label variable almudd "UDDA.ALMAUDD"
        global DM_got $DM_got almudd
    }
    if inrange(`y', 2008, 2009) {
        quietly clonevar ekudd = erhaudd
        label variable ekudd "UDDA.ERHAUDD"
        global DM_got $DM_got ekudd
    }
    if inrange(`y', 2008, 2009) {
        quietly clonevar igudd = udd
        label variable igudd "UDDA.UDD"
        global DM_got $DM_got igudd
    }
    sort dm_row
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

capture program drop dm_indupd
program dm_indupd
    args y src
    quietly use "$DM_in/ind`src'.dta", clear
    quietly ds
    global DM_got `r(varlist)'
    quietly clonevar koejd_ny05 = ejendomsvurdering
    label variable koejd_ny05 "IND.EJENDOMSVURDERING"
    global DM_got $DM_got koejd_ny05
    local got $DM_got
    local got : list uniq got
    keep `got'
    order `got'
end

* years, names of the stacks, columns known to be empty (type:name:first:last) and columns nobody can fill (name:first:last)
local y0_indh 2008
local y1_indh 2013
local view_indh indhv
local aar_indh 0
local void_indh c:disco08_alle_indk:2008:2009 c:discoalle_indk:2010:2013
local none_indh discoalle_indk:2008:2009 discok:2008:2009
local y0_indk 2008
local y1_indk 2013
local view_indk indkv
local aar_indk 0
local void_indk c:disco08_alle_indk:2008:2009 c:discoalle_indk:2010:2013
local none_indk discoalle_indk:2008:2009 discok:2008:2009
local y0_formue 2008
local y1_formue 2008
local view_formue formue
local aar_formue 0
local void_formue 
local none_formue 
local y0_personer 2008
local y1_personer 2018
local view_personer personer
local aar_personer 1
local void_personer n:c_status:2008:2018 n:c_type:2008:2018
local none_personer 
local y0_familie 2008
local y1_familie 2018
local view_familie familie
local aar_familie 1
local void_familie 
local none_familie 
local y0_fam 2008
local y1_fam 2018
local view_fam famv
local aar_fam 0
local void_fam n:aldaeldst:2016:2017 n:aldyngst:2016:2017 n:aldaldbf:2008:2015 n:aldaldbf:2018:2018 n:aldyngbf:2008:2015 n:aldyngbf:2018:2018
local none_fam 
local y0_efamdata 2008
local y1_efamdata 2010
local view_efamdata efamdata
local aar_efamdata 0
local void_efamdata 
local none_efamdata 
local y0_persondata 2008
local y1_persondata 2010
local view_persondata persondata
local aar_persondata 0
local void_persondata 
local none_persondata 
local y0_idapall 2008
local y1_idapall 2013
local view_idapall idapall
local aar_idapall 1
local void_idapall c:arbgnr:2008:2013 c:disco08_alle_indk:2008:2009 c:discoalle_indk:2010:2013
local none_idapall discoalle_indk:2008:2009
local y0_uddany 2008
local y1_uddany 2016
local view_uddany uddanyv
local aar_uddany 0
local void_uddany n:hfpria:2015:2016 n:hffsp:2015:2016
local none_uddany igfsp:2016:2016
local y0__udd 2008
local y1__udd 2017
local view__udd _udd
local aar__udd 1
local void__udd 
local none__udd 
local y0_grund 2008
local y1_grund 2013
local view_grund grund
local aar_grund 0
local void_grund 
local none_grund 
local y0_dode 2011
local y1_dode 2011
local view_dode dode2011
local aar_dode 0
local void_dode 
local none_dode 
local y0_lpr_pop 2008
local y1_lpr_pop 2018
local view_lpr_pop lpr_popv
local aar_lpr_pop 0
local void_lpr_pop 
local none_lpr_pop 
local y0_lpradm 2008
local y1_lpradm 2018
local view_lpradm lpradmv
local aar_lpradm 0
local void_lpradm 
local none_lpradm 
local y0_lpr_indlaeggelser_ 2008
local y1_lpr_indlaeggelser_ 2018
local view_lpr_indlaeggelser_ lpr_indlaeggelser_
local aar_lpr_indlaeggelser_ 0
local void_lpr_indlaeggelser_ 
local none_lpr_indlaeggelser_ 
local y0_lpr_diagnoser 2008
local y1_lpr_diagnoser 2018
local view_lpr_diagnoser lpr_diagnoser
local aar_lpr_diagnoser 0
local void_lpr_diagnoser 
local none_lpr_diagnoser 
local y0_lprdiag 2008
local y1_lprdiag 2018
local view_lprdiag lprdiagv
local aar_lprdiag 0
local void_lprdiag 
local none_lprdiag 
local y0_lprdiagupd 2008
local y1_lprdiagupd 2018
local view_lprdiagupd lprdiagupdv
local aar_lprdiagupd 0
local void_lprdiagupd c:c_diagmod:2008:2018
local none_lprdiagupd 
local y0_lprpop 2008
local y1_lprpop 2018
local view_lprpop lprpopv
local aar_lprpop 0
local void_lprpop 
local none_lprpop 
local y0_lpradmdiag 2008
local y1_lpradmdiag 2018
local view_lpradmdiag lpradmdiag
local aar_lpradmdiag 0
local void_lpradmdiag 
local none_lpradmdiag 
local y0_ftdb_father 2025
local y1_ftdb_father 2025
local view_ftdb_father ftdb_father
local aar_ftdb_father 0
local void_ftdb_father 
local none_ftdb_father 
local y0_ftdb_mother 2025
local y1_ftdb_mother 2025
local view_ftdb_mother ftdb_mother
local aar_ftdb_mother 0
local void_ftdb_mother 
local none_ftdb_mother 
local y0_mfrmorfar 2025
local y1_mfrmorfar 2025
local view_mfrmorfar mfrmorfar
local aar_mfrmorfar 0
local void_mfrmorfar 
local none_mfrmorfar 
local y0_bef 2007
local y1_bef 2025
local view_bef befv
local aar_bef 0
local void_bef n:van_vtil:2007:2025
local none_bef 
local y0_udda 2008
local y1_udda 2025
local view_udda uddav
local aar_udda 0
local void_udda n:hfpria:2015:2025 n:hfpria_n:2008:2008 n:hfpria_n:2010:2025 n:almpria:2015:2025 n:ekpria:2015:2025 n:hffsp:2015:2025
local none_udda igfsp:2016:2025 hfudd:2010:2025 almudd:2010:2025 ekudd:2010:2025 igudd:2010:2025
local y0_idap 2008
local y1_idap 2024
local view_idap idapv
local aar_idap 0
local void_idap c:pstill:2008:2024 n:arledgr:2008:2024 n:lonind:2008:2024 n:slon:2008:2024 c:sstill:2008:2024
local none_idap atp_aar:2023:2024 atpaar:2023:2024
local y0_idan 2008
local y1_idan 2024
local view_idan idanv
local aar_idan 0
local void_idan n:joblon:2008:2024 n:timelon:2008:2024 n:jobatp:2008:2024 c:persbrc:2008:2024 c:persbrc07:2008:2024 c:tilknyt:2008:2024 c:jobkat:2008:2024 c:still:2008:2024 c:tlonkval:2008:2024 n:arbled:2008:2024 c:arbstk:2008:2024 c:arbgnr:2008:2024
local none_idan job_kom_kode:2024:2024
local y0_idas 2008
local y1_idas 2023
local view_idas idasv
local aar_idas 0
local void_idas c:branche1:2008:2023 c:branche03:2008:2023
local none_idas 
local y0_ind 2008
local y1_ind 2025
local view_ind indv
local aar_ind 0
local void_ind n:qaktivf:2008:2025 n:qpassiv:2008:2025 n:form:2008:2025 n:overg:2008:2025 n:amtssk:2008:2025 n:delpens:2008:2025 n:kont_gl:2008:2025 n:ovskejd:2008:2025 n:st6pct:2008:2025 n:st12pct:2008:2025 n:st22pct:2008:2025
local none_ind 
local y0_ras 2008
local y1_ras 2024
local view_ras rasv
local aar_ras 0
local void_ras n:socstil_kode:2008:2024 n:novprio:2008:2024 c:heltid_deltid_kode:2008:2024 c:arbgnr:2008:2024 n:branche_kode:2008:2024 c:disco_ras_kode:2008:2024 n:loenblb:2008:2024 c:funktion_kode:2008:2024 n:ansfra:2008:2024 n:anstil:2008:2024 c:akasse_ras:2008:2024 c:forskat_ras:2008:2024 c:dskod:2008:2024 c:arbrance:2008:2024 n:arbstil:2008:2024 n:nyarb:2008:2024
local none_ras 
local y0_bfl 2008
local y1_bfl 2025
local view_bfl bflv
local aar_bfl 0
local void_bfl 
local none_bfl 
local y0_real 2012
local y1_real 2025
local view_real realv
local aar_real 0
local void_real 
local none_real laannr2018:2012:2018 laannr2018:2022:2025
local y0_pensform 2014
local y1_pensform 2025
local view_pensform pensformv
local aar_pensform 0
local void_pensform 
local none_pensform 
local y0_firm 2008
local y1_firm 2022
local view_firm firmv
local aar_firm 0
local void_firm c:gf_branche_93:2008:2022 n:start_dato:2008:2022 n:ophoer_dato:2008:2022
local none_firm 
local y0_fire 2008
local y1_fire 2021
local view_fire firev
local aar_fire 0
local void_fire 
local none_fire 
local y0_akm 2008
local y1_akm 2025
local view_akm akmv
local aar_akm 0
local void_akm c:disco08_alle_indk:2008:2009 c:discoalle_indk:2010:2025 c:disco_alle_indk_13:2010:2025 n:socio:2008:2025 n:socio_gl:2008:2025 n:nystgr:2008:2025 n:branche_77:2008:2025
local none_akm disco08_alle_indk:2014:2025 discoalle_indk:2008:2009 disco_alle_indk_13:2008:2009
local y0_lpr_diag 2008
local y1_lpr_diag 2018
local view_lpr_diag lpr_diagv
local aar_lpr_diag 0
local void_lpr_diag c:c_diagmod:2008:2018
local none_lpr_diag 
local y0_ejvk 2008
local y1_ejvk 2023
local view_ejvk ejvkv
local aar_ejvk 0
local void_ejvk 
local none_ejvk 
local y0_ejer 2008
local y1_ejer 2023
local view_ejer ejerv
local aar_ejer 0
local void_ejer 
local none_ejer 
local y0_formejer 2008
local y1_formejer 2025
local view_formejer formejerv
local aar_formejer 0
local void_formejer 
local none_formejer 
local y0_ejsa 2024
local y1_ejsa 2024
local view_ejsa ejsav
local aar_ejsa 0
local void_ejsa 
local none_ejsa 
local y0_bol 2008
local y1_bol 2008
local view_bol bolv
local aar_bol 0
local void_bol 
local none_bol 
local y0_ftdb 2012
local y1_ftdb 2012
local view_ftdb ftdbv
local aar_ftdb 0
local void_ftdb 
local none_ftdb 
local y0_fida 2008
local y1_fida 2024
local view_fida fidav
local aar_fida 0
local void_fida 
local none_fida 
local y0_ofre 2008
local y1_ofre 2025
local view_ofre ofre
local aar_ofre 0
local void_ofre 
local none_ofre 
local y0_kvindeboern 2012
local y1_kvindeboern 2012
local view_kvindeboern kvindeboern
local aar_kvindeboern 0
local void_kvindeboern 
local none_kvindeboern 
local y0_fertilitet 2012
local y1_fertilitet 2012
local view_fertilitet fertilitet
local aar_fertilitet 0
local void_fertilitet 
local none_fertilitet 
local y0_psykadm 2019
local y1_psykadm 2019
local view_psykadm psykadm
local aar_psykadm 0
local void_psykadm 
local none_psykadm 
local y0_lpsyadm 2019
local y1_lpsyadm 2019
local view_lpsyadm lpsyadm
local aar_lpsyadm 0
local void_lpsyadm 
local none_lpsyadm 
local y0_vars 2008
local y1_vars 2024
local view_vars varsv
local aar_vars 1
local void_vars 
local none_vars 
local y0_fui 2008
local y1_fui 2024
local view_fui fui
local aar_fui 0
local void_fui n:k_u_forskinst:2008:2024
local none_fui 
local y0_urte 2008
local y1_urte 2025
local view_urte urtev
local aar_urte 0
local void_urte 
local none_urte 
local y0_urtepers 2008
local y1_urtepers 2025
local view_urtepers urtepersv
local aar_urtepers 0
local void_urtepers 
local none_urtepers 
local y0_irte 2008
local y1_irte 2025
local view_irte irtev
local aar_irte 0
local void_irte 
local none_irte 
local y0_irtepers 2008
local y1_irtepers 2025
local view_irtepers irtepersv
local aar_irtepers 0
local void_irtepers 
local none_irtepers 
local y0_idapall5 2008
local y1_idapall5 2013
local view_idapall5 idapall5
local aar_idapall5 1
local void_idapall5 c:arbgnr:2008:2013 c:disco08_alle_indk:2008:2009 c:discoalle_indk:2010:2013
local none_idapall5 discoalle_indk:2008:2009
local y0_uddaupd 2008
local y1_uddaupd 2025
local view_uddaupd uddaupdv
local aar_uddaupd 0
local void_uddaupd n:hfpria:2015:2025 n:hfpria_n:2008:2008 n:hfpria_n:2010:2025 n:almpria:2015:2025 n:ekpria:2015:2025 n:hffsp:2015:2025
local none_uddaupd igfsp:2016:2025 hfudd:2010:2025 almudd:2010:2025 ekudd:2010:2025 igudd:2010:2025
local y0_indupd 2008
local y1_indupd 2025
local view_indupd indupdv
local aar_indupd 0
local void_indupd n:qaktivf:2008:2025 n:qpassiv:2008:2025 n:form:2008:2025 n:overg:2008:2025 n:amtssk:2008:2025 n:delpens:2008:2025 n:kont_gl:2008:2025 n:ovskejd:2008:2025 n:st6pct:2008:2025 n:st12pct:2008:2025 n:st22pct:2008:2025
local none_indupd 
local all indh indk formue personer familie fam efamdata persondata idapall uddany _udd grund dode lpr_pop lpradm lpr_indlaeggelser_ lpr_diagnoser lprdiag lprdiagupd lprpop lpradmdiag ftdb_father ftdb_mother mfrmorfar bef udda idap idan idas ind ras bfl real pensform firm fire akm lpr_diag ejvk ejer formejer ejsa bol ftdb fida ofre kvindeboern fertilitet psykadm lpsyadm vars fui urte urtepers irte irtepers idapall5 uddaupd indupd
local today bef udda idap idan idas ind ras bfl real pensform firm fire akm lpr_diag ejvk ejer formejer ejsa bol ftdb fida vars
local asked `"`files'"'
if "`files'" == "" local files `all'
if `"`edu'"' != "" {
    foreach t in audd udd {
        capture confirm file `"`edu'/`t'_klassifikation.dta"'
        if _rc {
            display as error `"`t'_klassifikation.dta is not in `edu'"'
            exit 601
        }
    }
}
foreach f of local files {
    if !`: list f in all' {
        if "`empty'" == "" {
            display as error "`f': not one of `all'"
            exit 198
        }
        local y0_`f' 2007
        local y1_`f' 2025
        local aar_`f' 0
        local today `today' `f'
    }
    local stem `f'
    if "`view'" != "" & `: list f in today' local stem `f'`view'
    if "`view'" != "" & !`: list f in today' display as text "`f': has its own name, the view `view' is not used"
    local stack = cond(`: list f in today', "`stem'v", "`view_`f''")
    local one = inlist("`f'", "dode", "ftdb_father", "ftdb_mother", "mfrmorfar")          // one file for all years
    local a = cond("`first'" == "" | `one', `y0_`f'', max(real("0`first'"), `y0_`f''))
    local z = cond("`last'" == "" | `one', `y1_`f'', real("0`last'"))
    if "`first'" != "" & real("0`first'") < `a' & !`one' display as text "`f': begins with `a'; no earlier year is made"
    if `z' > `y1_`f'' display as text "`f': no evidence that this file goes past `y1_`f''; made because you asked for it"
    local jan = ("`befdate'" == "jan1" & inlist("`f'", "fam", "efamdata", "personer", "familie", "bef")) | ("`befdate'" == "" & inlist("`f'", "fam", "efamdata"))
    if inlist("`f'", "idapall", "idan", "idapall5") display as text "`f': the older type had a value 3, the most important job outside November. It is gone from 2008: such jobs are E, and code that looks for 3 finds nobody"
    if inlist("`f'", "fam", "efamdata", "personer", "familie", "bef") display as text "`f': the year is that of " cond(`jan', "1 January: `f'2009 is made from bef2008", "31 December: `f'2009 is made from bef2009")
    if `"`edu'"' == "" {                        // without the education tables their columns are left out of a stack too, and not shown empty
        local keep
        foreach e of local void_`f' {
            tokenize "`e'", parse(":")
            if inlist("`3'", "almpria", "ekpria", "hffsp", "hfpria", "hfpria_n", "igfsp") display as text "`f': no `3', because no folder with the education tables was named"
            else local keep `keep' `e'
        }
        local void_`f' `keep'
    }
    local rows 0
    local done
    local drop
    foreach u of local none_`f' {
        tokenize "`u'", parse(":")
        if `3' <= `z' & `5' >= `a' {
            local drop `drop' `1'
            display as text "`f': no `1' in `3' to `5': Datamark cannot fill it"
        }
    }
    forvalues y = `a'/`z' {
        local src = `y' - `jan'
        if "`f'" == "dode" local src 2025
        if `: list f in all' capture noisily dm_`=cond("`f'" == "_udd", "x_udd", "`f'")' `y' `src'
        else                 capture noisily dm_today `f' `src'
        if _rc == 601 {
            display as text "`f'`y': a file it is made from is not in the folder, skipped"
            continue
        }
        if _rc exit _rc
        if `aar_`f'' {                          // views show their empty columns in every year
            foreach e of local void_`f' {
                tokenize "`e'", parse(":")
                if inrange(`y', `5', `7') dm_void `1' `3'
            }
        }
        foreach e of local empty {
            capture confirm new variable `e'
            if _rc display as text "`f'`y': `e' is in the file, so it is not emptied"
            else   quietly generate str1 `e' = ""
        }
        quietly compress
        if `one' {
            quietly save `"`out'/`stack'.dta"', replace
            display as text "`stack'.dta: " as result _N as text " rows, " as result c(k) as text " variables"
            local made `made' `f'
            continue
        }
        local rows = `rows' + _N
        local made `made' `f'
        if "`shape'" != "year" {
            tempfile s`y'
            preserve
            if !`aar_`f'' quietly generate int `stem'sourceyear = `y'
            quietly save `"`s`y''"'
            restore
            local done `done' `y'
        }
        if "`shape'" != "stack" {
            if "`names'" == "year" {
                foreach v of varlist _all {
                    if inlist(lower("`v'"), "pnr", "recnum", "lbnr") | substr(lower("`v'"), -3, 3) == "_id" continue
                    if strlen("`v'`y'") > 32 display as text "`f'`y': `v' keeps its name, because with the year it has more than the 32 letters Stata allows"
                    else rename `v' `v'`y'
                }
            }
            quietly save `"`out'/`f'`y'.dta"', replace
            display as text "`f'`y'.dta: " as result _N as text " rows, " as result c(k) as text " variables"
        }
    }
    if "`done'" != "" {
        gettoken one more : done
        quietly use `"`s`one''"', clear
        foreach y of local more {
            quietly append using `"`s`y''"'
        }
        assert _N == `rows'
        foreach v of local drop {                 // filled in some of the years only: out, so that no year looks empty by our doing
            capture confirm variable `v', exact    // exact: a shorter name must not take a longer one with it
            if !_rc drop `v'
        }
        foreach e of local void_`f' {
            tokenize "`e'", parse(":")
            capture confirm variable `3', exact
            if _rc & `5' <= `z' & `7' >= `a' & !`: list 3 in drop' dm_void `1' `3'
        }
        quietly compress
        quietly save `"`out'/`stack'.dta"', replace
        display as text "`stack'.dta: " as result _N as text " rows, " as result c(k) as text " variables, files `done'"
    }
}
local none : list files - made
if "`none'" != "" & (`"`asked'"' != "" | "`made'" == "") {
    display as error "nothing was made for `none'. A file of that name in the folder is an older one"
    exit 601
}
