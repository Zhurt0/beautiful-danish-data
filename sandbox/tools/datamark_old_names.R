# datamark_old_names.R: Datamark's files under the names older code reads. old_columns.csv says for every column where it comes from, and whether that is
# documented by Statistics Denmark or guessed, and from what. Nothing is drawn: every value is copied, recoded or counted.
# Made by make_old_names.py (in the repository of Datamark): do not change this file by hand.
# None of the older file names is on Statistics Denmark's list of registers today. Use this to run old code here; write new code on today's names.
# Write to a folder of your own, never into Datamark's.
# No file is made for a year before 2008. A column that cannot be filled in a year is left out and named in the log; it is there but empty
# only where the real one is known to end (C_STATUS, C_TYPE and ARBGNR after 2007, DISCOALLE_INDK after 2009, and columns that DST's list ends before 2008).
#   source("datamark_old_names.R")
#   indh <- datamark_old("<folder with bef2008.dta ...>", "indh", 2009:2013, education = "<folder with audd_klassifikation.dta>")
#   all years in one table with the year column of the papers' view (indhsourceyear, or aar as text). Needs data.table and haven.
#   one_year = TRUE gives a list of tables, one per year, without that column. bef_date = "jan1", view = "upd01", months = "text" and
#   empty = c("cprtype", "cprtjek"): as the options of the Stata version, explained there. columns = "year" (loenmv2009) needs one_year = TRUE.
# files: indh indk formue personer familie fam efamdata persondata idapall uddany _udd grund dode lpr_pop lpradm lpr_indlaeggelser_ lpr_diagnoser lprdiag lprdiagupd lprpop lpradmdiag ftdb_father ftdb_mother mfrmorfar bef udda idap idan idas ind ras bfl real pensform firm fire akm lpr_diag ejvk ejer formejer ejsa bol ftdb fida ofre kvindeboern fertilitet psykadm lpsyadm vars fui urte urtepers irte irtepers idapall5 uddaupd indupd
datamark_old <- function(folder, file, years = NULL, education = NULL, bef_date = NULL, one_year = FALSE,
                         columns = c("plain", "year"), view = c("", "upd", "upd01", "upd02"), months = c("number", "text"), empty = NULL) {
  columns <- match.arg(columns); view <- match.arg(view); months <- match.arg(months); empty <- tolower(empty)
  if (columns == "year" && !one_year) stop('columns = "year" needs one_year = TRUE')
  if (!is.null(education) && !file.exists(file.path(education, "audd_klassifikation.dta"))) stop("audd_klassifikation.dta is not in ", education)
  if (is.null(bef_date)) bef_date <- if (file %in% c("fam", "efamdata")) "jan1" else "file"
  stopifnot(bef_date %in% c("file", "jan1"))
  rd <- function(reg, y, vars = NULL) {
    d <- data.table::as.data.table(haven::zap_formats(haven::zap_label(haven::read_dta(file.path(folder, paste0(reg, y, ".dta"))))))
    if (is.null(vars)) d else d[, intersect(vars, names(d)), with = FALSE]
  }
  left <- function(x, y, by, by_y = by) { i <- match(x[[by]], y[[by_y]]); y[i] }
  table_ <- function(code, table, what) {                         # a column of an education table, by code
    e <- haven::read_dta(file.path(education, paste0(table, "_klassifikation.dta"))); v <- as.numeric(e[[what]]); if (what == "AFSP1E") v[as.numeric(e$MARK) %in% 1] <- NA; v[match(code, e[[toupper(table)]])] }
  schooling <- function(code, y) { m <- table_(code, "audd", "PRIA_2015"); if (y <= 2011) ifelse(!is.na(m) & m > 0, m - 12, m) else m }
  as_asked <- function(m) if (months == "text") ifelse(is.na(m), "", as.character(m)) else m
  pstill <- function(x) c(12, 11, 20, 31, 32, 34, 35, 36, 37, 40, 45, 57, 46, 52, 41, 42, 43, 95, 97, 49, 93, 50, 56, 92, 94, 91, 96, 90)[match(x, c(110, 112, 120, 131, 132, 133, 134, 135, 136, 200, 311, 312, 313, 314, 315, 316, 317, 318, 319, 320, 411, 412, 413, 414, 415, 511, 512, 513))]
  add_up <- function(d, columns) rowSums(sapply(columns, function(v) pmax(as.numeric(d[[v]]), 0, na.rm = TRUE)))          # without -9999, not asked
  family <- function(y) {                                         # one row per family of BEF, children counted by age
    b <- rd("bef", y, c("pnr", "familie_id", "familie_type", "plads", "alder", "antpersf", "antboernf", "kom"))
    h <- b[b$plads == 1]; p <- b[b$plads == 2]; k <- b[b$plads == 3]; stopifnot(!anyDuplicated(h$familie_id), !anyDuplicated(p$familie_id))
    f <- data.table::data.table(familie_id = h$familie_id, familie_type = h$familie_type, antpersf = h$antpersf, antboernf = h$antboernf, kom = h$kom,
                                hovedperson = h$pnr, papnr = p$pnr[match(h$familie_id, p$familie_id)])
    f$papnr[is.na(f$papnr)] <- ""
    by_age <- function(z, fun) { if (!nrow(z)) return(rep(NA_real_, nrow(f))); a <- tapply(z$alder, z$familie_id, fun); as.numeric(a[match(f$familie_id, as.numeric(names(a)))]) }
    n0 <- function(x) ifelse(is.na(x), 0, x)
    y17 <- k[k$alder < 18]
    f$aldaeldst <- by_age(k, max); f$aldyngst <- by_age(k, min); f$old17 <- by_age(y17, max); f$young17 <- by_age(y17, min)
    f$kids17 <- n0(by_age(y17, length)); f$pers17 <- 1 + (f$papnr != "") + f$kids17
    for (a in 0:24) f[[sprintf("antb%02d", a)]] <- n0(by_age(k[k$alder == a], length))
    f <- f[order(f$familie_id)]
    stopifnot(rowSums(as.data.frame(f)[, sprintf("antb%02d", 0:24)]) == f$antboernf)
    f
  }
  mainjob <- function(y) {                                        # one row per person: types H, A, S, M; of two, the one that fits the primary status
    n <- rd("idan", y); n <- n[n$type_2008 %in% c("H", "A", "S", "M")]; p <- rd("idap", y, c("pnr", "psoc_status_kode"))
    wrong <- (n$type_2008 != "H") != (p$psoc_status_kode[match(n$pnr, p$pnr)] %in% c(110, 112, 120))
    n <- n[order(n$pnr, wrong, n$lbnr, n$type_2008)]; n[!duplicated(n$pnr)]
  }
  make <- list()
  make[["indh"]] <- function(y, src) {
    x <- rd("ind", src)
    jk <- left(x, rd("akm", src), "pnr")
    jb <- left(x, rd("bef", src), "pnr")
    o <- data.table::copy(x)
    if ((y >= 2010 && y <= 2013)) o$disco08_alle_indk <- jk$disco08_alle_indk_13
    o$koejd_ny05 <- x$ejendomsvurdering
    if ((y >= 2010 && y <= 2013)) o$discok <- jk$disco08_alle_indk_13
    o$fodtdato <- jb$foed_dag
    o
  }
  make[["indk"]] <- function(y, src) {
    x <- rd("ind", src)
    jk <- left(x, rd("akm", src), "pnr")
    jb <- left(x, rd("bef", src), "pnr")
    o <- data.table::copy(x)
    if ((y >= 2010 && y <= 2013)) o$disco08_alle_indk <- jk$disco08_alle_indk_13
    o$koejd_ny05 <- x$ejendomsvurdering
    if ((y >= 2010 && y <= 2013)) o$discok <- jk$disco08_alle_indk_13
    o$fodtdato <- jb$foed_dag
    o
  }
  make[["formue"]] <- function(y, src) {
    x <- rd("ind", src)
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnr <- x$pnr
    o$bankakt <- x$bankakt
    o$kursakt <- x$kursakt
    o$.n <- NULL
    o
  }
  make[["personer"]] <- function(y, src) {
    x <- rd("bef", src)
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnr <- x$pnr
    o$aar <- as.character(y)
    o$koen <- x$koen
    o$alder <- x$alder
    o$foed_dag <- x$foed_dag
    o$civst <- x$civst
    o$civ_vfra <- x$civ_vfra
    o$kom <- x$kom
    o$reg <- x$reg
    o$statsb <- x$statsb
    o$ie_type <- x$ie_type
    o$opr_land <- x$opr_land
    o$familie_id <- x$familie_id
    o$familie_type <- x$familie_type
    o$plads <- x$plads
    o$familie_nr <- x$familie_id
    o$faelle_nr <- x$e_faelle_id
    o$aegte_nr <- x$aegte_id
    o$mor_nr <- x$mor_id
    o$far_nr <- x$far_id
    o$bkom <- x$kom
    o$.n <- NULL
    o
  }
  make[["familie"]] <- function(y, src) {
    x <- family(src)
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$aar <- as.character(y)
    o$familie_id <- x$familie_id
    o$familie_nr <- x$familie_id
    o$hovedperson <- x$hovedperson
    o$papnr <- x$papnr
    o$antboernf <- x$antboernf
    o$antpersf <- x$antpersf
    o$aldaeldst <- x$aldaeldst
    o$aldyngst <- x$aldyngst
    o$c_antboernf <- x$kids17
    o$c_antpersf <- x$pers17
    o$c_aldaeldst <- x$old17
    o$c_aldyngst <- x$young17
    o$.n <- NULL
    o
  }
  make[["fam"]] <- function(y, src) {
    x <- family(src)
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$familie_id <- x$familie_id
    o$familie_type <- x$familie_type
    o$antboernf <- x$antboernf
    o$antpersf <- x$antpersf
    o$kom <- x$kom
    o$hovedperson <- x$hovedperson
    o$papnr <- x$papnr
    if ((y >= 2008 && y <= 2015) || (y >= 2018 && y <= 2018)) o$aldaeldst <- x$aldaeldst
    if ((y >= 2008 && y <= 2015) || (y >= 2018 && y <= 2018)) o$aldyngst <- x$aldyngst
    if ((y >= 2016 && y <= 2017)) o$aldaldbf <- x$aldaeldst
    if ((y >= 2016 && y <= 2017)) o$aldyngbf <- x$aldyngst
    o$antb00 <- x$antb00
    o$antb01 <- x$antb01
    o$antb02 <- x$antb02
    o$antb03 <- x$antb03
    o$antb04 <- x$antb04
    o$antb05 <- x$antb05
    o$antb06 <- x$antb06
    o$antb07 <- x$antb07
    o$antb08 <- x$antb08
    o$antb09 <- x$antb09
    o$antb10 <- x$antb10
    o$antb11 <- x$antb11
    o$antb12 <- x$antb12
    o$antb13 <- x$antb13
    o$antb14 <- x$antb14
    o$antb15 <- x$antb15
    o$antb16 <- x$antb16
    o$antb17 <- x$antb17
    o$antb18 <- x$antb18
    o$antb19 <- x$antb19
    o$antb20 <- x$antb20
    o$antb21 <- x$antb21
    o$antb22 <- x$antb22
    o$antb23 <- x$antb23
    o$antb24 <- x$antb24
    o$.n <- NULL
    o
  }
  make[["efamdata"]] <- function(y, src) {
    x <- rd("bef", src)
    jf <- left(x, family(src), "familie_id")
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnr <- x$pnr
    o$familie_id <- x$familie_id
    o$plads <- x$plads
    o$familie_type <- x$familie_type
    o$efalle <- x$e_faelle_id
    o$antb00 <- jf$antb00
    o$antb01 <- jf$antb01
    o$antb02 <- jf$antb02
    o$antb03 <- jf$antb03
    o$antb04 <- jf$antb04
    o$antb05 <- jf$antb05
    o$antb06 <- jf$antb06
    o$antb07 <- jf$antb07
    o$antb08 <- jf$antb08
    o$antb09 <- jf$antb09
    o$antb10 <- jf$antb10
    o$antb11 <- jf$antb11
    o$antb12 <- jf$antb12
    o$antb13 <- jf$antb13
    o$antb14 <- jf$antb14
    o$antb15 <- jf$antb15
    o$antb16 <- jf$antb16
    o$antb17 <- jf$antb17
    o$.n <- NULL
    o
  }
  make[["persondata"]] <- function(y, src) {
    x <- rd("idap", src)
    jb <- left(x, rd("bef", src), "pnr")
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnr <- x$pnr
    o$erhver <- x$erhver
    o$erhver79 <- x$erhver79
    o$arledgr <- x$arledgr_netto
    o$lonind <- x$samlet_smalt_loen_beloeb
    o$alder <- jb$alder
    o$koen <- jb$koen
    o$civst <- jb$civst
    o$fodtdato <- jb$foed_dag
    o$bkom <- jb$kom
    o$ietype <- jb$ie_type
    o$.n <- NULL
    o
  }
  make[["idapall"]] <- function(y, src) {
    x <- rd("idap", src)
    jb <- left(x, rd("bef", src), "pnr")
    ju <- left(x, rd("udda", src), "pnr")
    jn <- left(x, mainjob(src), "pnr")
    jk <- left(x, rd("akm", src), "pnr")
    ji <- left(x, rd("ind", src), "pnr")
    js <- if (y <= 2023) left(jn, rd("idas", src), "lbnr") else list()
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnr <- x$pnr
    o$aar <- as.character(y)
    o$koen <- jb$koen
    o$alder <- jb$alder
    o$foed_dag <- jb$foed_dag
    o$kom <- jb$kom
    o$ie_type <- jb$ie_type
    o$opr_land <- jb$opr_land
    o$aegte_nr <- (function(z) ifelse(is.na(z), "", z))(jb$aegte_id)
    o$hfaudd <- ju$hfaudd
    o$hf_vfra <- ju$hf_vfra
    o$udd <- ju$udd
    o$ig_vfra <- ju$ig_vfra
    o$iginstnr <- (function(z) ifelse(is.na(z), "", z))(ju$iginstnr)
    o$almaudd <- ju$almaudd
    o$erhaudd <- ju$erhaudd
    if (!is.null(education)) o$hfpria <- as_asked(schooling(ju$hfaudd, y))
    o$type <- (function(z) ifelse(is.na(z), "", z))(jn$type_2008)
    o$joblon <- jn$smalt_loen_beloeb
    o$timelon <- jn$smal_timeloen
    o$jobatp <- jn$atp_beloeb
    o$cvrnr <- (function(z) ifelse(is.na(z), "", z))(jn$cvrnr)
    o$lbnr <- (function(z) ifelse(is.na(z), "", z))(jn$lbnr)
    o$akom <- js$kom
    o$erhver <- x$erhver
    o$erhver79 <- x$erhver79
    o$atpxx <- x$atpxx
    o$arledgr <- x$arledgr_netto
    o$lonind <- x$samlet_smalt_loen_beloeb
    o$pstill <- pstill(x$psoc_status_kode)
    if ((y >= 2010 && y <= 2013)) o$disco08_alle_indk <- jk$disco08_alle_indk_13
    o$loenmv <- ji$loenmv
    o$erhvervsindk_gl <- ji$erhvervsindk_gl
    o$.n <- NULL
    o
  }
  make[["uddany"]] <- function(y, src) {
    x <- rd("udda", src)
    o <- data.table::copy(x)
    if (((y >= 2008 && y <= 2014)) && !is.null(education)) o$hfpria <- as_asked(schooling(x$hfaudd, y))
    if (((y >= 2008 && y <= 2014)) && !is.null(education)) o$hffsp <- table_(x$hfaudd, "audd", "AFSP1E")
    if (((y >= 2008 && y <= 2015)) && !is.null(education)) o$igfsp <- table_(x$udd, "udd", "FSP1E")
    o$hfudd <- x$hfaudd
    o$almudd <- x$almaudd
    o$ekudd <- x$erhaudd
    o$igudd <- x$udd
    o$igins <- x$iginstnr
    o
  }
  make[["_udd"]] <- function(y, src) {
    x <- rd("udda", src)
    o <- data.table::copy(x)
    o$aar <- as.character(y)
    o$igudd <- x$udd
    o
  }
  make[["grund"]] <- function(y, src) {
    x <- rd("bef", src)
    ju <- left(x, rd("udda", src), "pnr")
    jp <- left(x, rd("idap", src), "pnr")
    ji <- left(x, rd("ind", src), "pnr")
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnr <- x$pnr
    o$koen <- x$koen
    o$alder <- x$alder
    o$civst <- x$civst
    o$civ_vfra <- x$civ_vfra
    o$aegte_id <- x$aegte_id
    o$antboernf <- x$antboernf
    o$antboernh <- x$antboernh
    o$FOED_DAG <- x$foed_dag
    o$efalle <- x$e_faelle_id
    o$hfaudd <- ju$hfaudd
    o$pstill <- pstill(jp$psoc_status_kode)
    o$erhver <- jp$erhver
    o$erhver79 <- jp$erhver79
    o$atpxx <- jp$atpxx
    o$brutto <- ji$brutto
    o$aktieindk <- ji$aktieindk
    o$kursakt <- ji$kursakt
    o$pantakt <- ji$pantakt
    o$oblakt <- ji$oblakt
    o$bankakt <- ji$bankakt
    o$bankgaeld <- ji$bankgaeld
    o$oblgaeld <- ji$oblgaeld
    o$pantgaeld <- ji$pantgaeld
    o$koejd <- ji$koejd
    o$perindkialt <- ji$perindkialt
    o$erhvervsindk_gl <- ji$erhvervsindk_gl
    o$overforsindk <- ji$overforsindk
    o$formueindk_ny <- ji$formueindk_ny
    o$qeftlon <- ji$qeftlon
    o$loenmv <- ji$loenmv
    o$.n <- NULL
    o
  }
  make[["dode"]] <- function(y, src) {
    x <- rd("dod", src)
    x <- x[as.integer(format(x$doddato, "%Y")) <= y]
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnr <- x$pnr
    o$doddato <- x$doddato
    o$dodsdato <- x$doddato
    o$.n <- NULL
    o
  }
  make[["lpr_pop"]] <- function(y, src) {
    x <- rd("lpr_adm", src)
    o <- data.table::copy(x)
    o$inddto <- x$d_inddto
    o$uddto <- x$d_uddto
    o$pattype <- x$c_pattype
    o$sengdage <- x$v_sengdage
    o$indm <- x$c_indm
    o$udm <- x$c_udm
    o$kontaars <- x$c_kontaars
    o$adiag <- x$c_adiag
    o
  }
  make[["lpradm"]] <- function(y, src) {
    x <- rd("lpr_adm", src)
    o <- data.table::copy(x)
    o$inddto <- x$d_inddto
    o$uddto <- x$d_uddto
    o$pattype <- x$c_pattype
    o$sengdage <- x$v_sengdage
    o$indm <- x$c_indm
    o$udm <- x$c_udm
    o$kontaars <- x$c_kontaars
    o$adiag <- x$c_adiag
    o
  }
  make[["lpr_indlaeggelser_"]] <- function(y, src) {
    x <- rd("lpr_adm", src)
    o <- data.table::copy(x)
    o$inddto <- x$d_inddto
    o$uddto <- x$d_uddto
    o$pattype <- x$c_pattype
    o$sengdage <- x$v_sengdage
    o$indm <- x$c_indm
    o$udm <- x$c_udm
    o$kontaars <- x$c_kontaars
    o$adiag <- x$c_adiag
    o
  }
  make[["lpr_diagnoser"]] <- function(y, src) {
    x <- rd("lpr_diag", src)
    o <- data.table::copy(x)
    o$diag <- x$c_diag
    o$diagtype <- x$c_diagtype
    o
  }
  make[["lprdiag"]] <- function(y, src) {
    x <- rd("lpr_diag", src)
    o <- data.table::copy(x)
    o$diag <- x$c_diag
    o$diagtype <- x$c_diagtype
    o
  }
  make[["lprdiagupd"]] <- function(y, src) {
    x <- rd("lpr_diag", src)
    o <- data.table::copy(x)
    o
  }
  make[["lprpop"]] <- function(y, src) {
    x <- rd("lpr_adm", src)
    o <- data.table::copy(x)
    o$inddto <- x$d_inddto
    o$uddto <- x$d_uddto
    o$pattype <- x$c_pattype
    o$sengdage <- x$v_sengdage
    o$indm <- x$c_indm
    o$udm <- x$c_udm
    o$kontaars <- x$c_kontaars
    o$adiag <- x$c_adiag
    o
  }
  make[["lpradmdiag"]] <- function(y, src) {
    x <- rd("lpr_diag", src)
    jm <- left(x, rd("lpr_adm", src), "recnum")
    o <- data.table::copy(x)
    o$pnr <- (function(z) ifelse(is.na(z), "", z))(jm$pnr)
    o$c_pattype <- (function(z) ifelse(is.na(z), "", z))(jm$c_pattype)
    o$d_inddto <- jm$d_inddto
    o$d_uddto <- jm$d_uddto
    o$c_adiag <- (function(z) ifelse(is.na(z), "", z))(jm$c_adiag)
    o
  }
  make[["ftdb_father"]] <- function(y, src) {
    x <- rd("ftbarn", src)
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnrf <- x$far1
    o$pnrm <- x$mor1
    o$pnrb <- x$pnr
    o$koen <- x$koen
    o$foed_dag <- x$foed_dag
    o$.n <- NULL
    o <- o[o$pnrf != ""]
    o
  }
  make[["ftdb_mother"]] <- function(y, src) {
    x <- rd("ftbarn", src)
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnrf <- x$far1
    o$pnrm <- x$mor1
    o$pnrb <- x$pnr
    o$koen <- x$koen
    o$foed_dag <- x$foed_dag
    o$.n <- NULL
    o <- o[o$pnrm != ""]
    o
  }
  make[["mfrmorfar"]] <- function(y, src) {
    x <- rd("ftbarn", src)
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnr <- x$pnr
    o$pnrf <- x$far1
    o$pnrm <- x$mor1
    o$.n <- NULL
    o
  }
  make[["bef"]] <- function(y, src) {
    x <- rd("bef", src)
    o <- data.table::copy(x)
    o$efalle <- x$e_faelle_id
    o$pnrm <- x$mor_id
    o$pnrf <- x$far_id
    o$foeddato <- x$foed_dag
    o$aegte_nr <- x$aegte_id
    o$mor_nr <- x$mor_id
    o$far_nr <- x$far_id
    o
  }
  make[["udda"]] <- function(y, src) {
    x <- rd("udda", src)
    o <- data.table::copy(x)
    if (((y >= 2008 && y <= 2014)) && !is.null(education)) o$hfpria <- as_asked(schooling(x$hfaudd, y))
    if (((y >= 2009 && y <= 2009)) && !is.null(education)) o$hfpria_n <- schooling(x$hfaudd, y)
    if (((y >= 2008 && y <= 2014)) && !is.null(education)) o$almpria <- as_asked(schooling(x$almaudd, y))
    if (((y >= 2008 && y <= 2014)) && !is.null(education)) o$ekpria <- as_asked(schooling(x$erhaudd, y))
    o$udd_n <- x$udd
    if (((y >= 2008 && y <= 2014)) && !is.null(education)) o$hffsp <- table_(x$hfaudd, "audd", "AFSP1E")
    if (((y >= 2008 && y <= 2015)) && !is.null(education)) o$igfsp <- table_(x$udd, "udd", "FSP1E")
    if ((y >= 2008 && y <= 2009)) o$hfudd <- x$hfaudd
    if ((y >= 2008 && y <= 2009)) o$almudd <- x$almaudd
    if ((y >= 2008 && y <= 2009)) o$ekudd <- x$erhaudd
    if ((y >= 2008 && y <= 2009)) o$igudd <- x$udd
    o
  }
  make[["idap"]] <- function(y, src) {
    x <- rd("idap", src)
    o <- data.table::copy(x)
    if ((y >= 2008 && y <= 2022)) o$atp_aar <- x$atpxx
    if ((y >= 2008 && y <= 2022)) o$atpaar <- x$atpxx
    o$erhverv_akk <- x$erhver
    o$erhverv_1979 <- x$erhver79
    o$atp_beloeb_satsb <- x$atpxx
    o$job_p_socio_kode <- x$psoc_status_kode
    o
  }
  make[["idan"]] <- function(y, src) {
    x <- rd("idan", src)
    js1 <- if (y <= 2023) left(x, rd("idas", src), "lbnr") else list()
    o <- data.table::copy(x)
    o$type <- x$type_2008
    o$ansdage <- x$ansdage_2008
    o$job_type <- x$type_2008
    o$job_cvrnr <- x$cvrnr
    o$job_loen_beloeb_smal <- x$smalt_loen_beloeb
    o$job_time_loen_smal <- x$smal_timeloen
    o$job_time_loen_bred <- x$bred_timeloen
    o$job_atp_beloeb_satsb <- x$atp_beloeb
    if ((y >= 2008 && y <= 2023)) o$job_kom_kode <- js1$kom
    o$job_branche_db07 <- x$arb_hoved_bra_db07
    o$job_disco_kode <- x$disco_kode
    o
  }
  make[["idas"]] <- function(y, src) {
    x <- rd("idas", src)
    o <- data.table::copy(x)
    o$arb_branche_db07 <- x$arb_hoved_bra_db07
    o$branche07 <- x$arb_hoved_bra_db07
    o$arb_kom_kode <- x$kom
    o$arb_ansat_antal_nov <- x$antnov
    o
  }
  make[["ind"]] <- function(y, src) {
    x <- rd("ind", src)
    o <- data.table::copy(x)
    o$koejd_ny05 <- x$ejendomsvurdering
    o
  }
  make[["ras"]] <- function(y, src) {
    x <- rd("ras", src)
    o <- data.table::copy(x)
    o$heltid_deltid_32_kode <- x$heltid_32_kode
    o$job_socio_kode <- x$soc_status_kode
    o
  }
  make[["bfl"]] <- function(y, src) {
    x <- rd("bfl", src)
    o <- data.table::copy(x)
    o$start_dato <- x$ajo_job_start_dato
    o$slut_dato <- x$ajo_job_slut_dato
    o$job_cvrnr <- x$ajo_cvr_nr_fra_prod_job
    o$job_kom_kode <- x$ajo_arb_komkode
    o$job_branche_db07 <- x$ajo_branche07
    o$job_loen_beloeb_smal <- x$ajo_smalt_loenbeloeb
    o$job_loen_beloeb_bred <- x$ajo_bredt_loenbeloeb
    o$job_loen_timer <- x$ajo_loentimer
    o$job_indberettede_loentimer <- x$ajo_indberettede_loentimer
    o$job_fuldtid_beskaeftiget <- x$ajo_fuldtid_beskaeftiget
    o$job_disco_kode <- x$vmo_disco_kode
    o
  }
  make[["real"]] <- function(y, src) {
    x <- rd("real", src)
    o <- data.table::copy(x)
    if ((y >= 2019 && y <= 2021)) o$laannr2018 <- x$laannr
    o
  }
  make[["pensform"]] <- function(y, src) {
    x <- rd("pensform", src)
    o <- data.table::copy(x)
    o$kontraktnr <- x$pf_ktraknr_dst
    o
  }
  make[["firm"]] <- function(y, src) {
    x <- rd("firm", src)
    o <- data.table::copy(x)
    o$oms_firm <- x$gf_oms
    o$at_firm <- x$gf_at
    o$egul_firm <- x$gf_egul
    o$ainv_firm <- x$gf_ainv
    o$rfep_firm <- x$gf_rfep
    o$cvr_ansat_nov_antal <- x$gf_ansatte
    o$cvr_branche_db07 <- x$gf_branche
    o
  }
  make[["fire"]] <- function(y, src) {
    x <- rd("fire", src)
    o <- data.table::copy(x)
    if ((y >= 2009 && y <= 2021)) o$cvrnr <- x$hoved_cvr_nr
    o
  }
  make[["akm"]] <- function(y, src) {
    x <- rd("akm", src)
    o <- data.table::copy(x)
    if ((y >= 2010 && y <= 2013)) o$disco08_alle_indk <- x$disco08_alle_indk_13
    o
  }
  make[["lpr_diag"]] <- function(y, src) {
    x <- rd("lpr_diag", src)
    o <- data.table::copy(x)
    o$diag <- x$c_diag
    o$diagtype <- x$c_diagtype
    o
  }
  make[["ejvk"]] <- function(y, src) {
    x <- rd("ejvk", src)
    o <- data.table::copy(x)
    o$ejdnr <- x$ejendomsnummer
    o$komnr <- x$kom
    o
  }
  make[["ejer"]] <- function(y, src) {
    x <- rd("ejer", src)
    o <- data.table::copy(x)
    o$ejdnr <- x$ejendomsnummer
    o$komnr <- x$kom
    o
  }
  make[["formejer"]] <- function(y, src) {
    x <- rd("formejer", src)
    o <- data.table::copy(x)
    o$ejdnr <- x$ejendomsnummer
    o
  }
  make[["ejsa"]] <- function(y, src) {
    x <- rd("ejsa", src)
    o <- data.table::copy(x)
    o$ejdnr <- x$ejendomsnummer
    o$kom <- x$kom_kd
    o$kdato <- x$kont_omregn_dato
    o$skdato <- x$skoede_dato
    o
  }
  make[["bol"]] <- function(y, src) {
    x <- rd("bol", src)
    o <- data.table::copy(x)
    o$ejdnr <- x$ejendomsnummer
    o$ejerlejnr <- x$ejerlejlighedsnummer
    o$boligtyp <- x$boligtype
    o
  }
  make[["ftdb"]] <- function(y, src) {
    x <- rd("ftdb", src)
    o <- data.table::copy(x)
    o$pnr <- x$pnrb
    o
  }
  make[["fida"]] <- function(y, src) {
    x <- rd("fida", src)
    o <- data.table::copy(x)
    o$jurnr <- x$cvrnr
    o
  }
  make[["ofre"]] <- function(y, src) {
    x <- rd("krof", src)
    o <- data.table::copy(x)
    o
  }
  make[["kvindeboern"]] <- function(y, src) {
    x <- rd("ftdb", src)
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnr <- x$pnrm
    o$fodtdato <- x$fodtdato
    o$kqn <- x$kqn
    o$mdoed <- x$mdoed
    o$.n <- NULL
    o
  }
  make[["fertilitet"]] <- function(y, src) {
    x <- rd("ftdb", src)
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnrb <- x$pnrb
    o$pnrm <- x$pnrm
    o$pnrf <- x$pnrf
    o$fodtdato <- x$fodtdato
    o$kqn <- x$kqn
    o$mdoed <- x$mdoed
    o$.n <- NULL
    o
  }
  make[["psykadm"]] <- function(y, src) {
    x <- rd("psyk_adm", src)
    o <- data.table::copy(x)
    o
  }
  make[["lpsyadm"]] <- function(y, src) {
    x <- rd("psyk_adm", src)
    o <- data.table::copy(x)
    o
  }
  make[["vars"]] <- function(y, src) {
    x <- rd("vars", src)
    o <- data.table::copy(x)
    o$aar <- as.character(y)
    o$vare_nr <- x$varenr
    o$rapport_id <- x$fag_nr
    o$jurnr <- x$cvrnr
    o
  }
  make[["fui"]] <- function(y, src) {
    x <- rd(if (y <= 2008) "fui" else "fui_forsk", src)
    o <- data.table::copy(x)
    if ((y >= 2009 && y <= 2024)) o$k_total <- add_up(x, if (y >= 2009 && y <= 2014) c("k_dk_er_konc", "k_dk_er_andre", "k_dk_hl", "k_dk_gts", "k_dk_off_forskinst", "k_dk_andre", "k_u_er_konc", "k_u_er_andre", "k_u_off", "k_dk_kons_virk", "k_u_er_kons_virk") else if (y >= 2015 && y <= 2018) c("k_dk_gts", "k_egen_konc", "k_hl", "k_andre_er_kons", "k_andre") else if (y >= 2019 && y <= 2099) c("k_dk_er_konc", "k_dk_er_andre", "k_dk_hl", "k_dk_gts", "k_dk_off_forskinst", "k_dk_andre", "k_u_er_konc", "k_u_er_andre", "k_u_off", "k_dk_kons_virk", "k_u_er_kons_virk"))
    if ((y >= 2008 && y <= 2008)) o$u_total <- add_up(x, c("u_lon", "u_oevdrift", "u_anlaeg", "u_app"))
    o
  }
  make[["urte"]] <- function(y, src) {
    x <- rd("raw_urte_pers", src)
    o <- data.table::copy(x)
    o$year <- as.integer(y)
    if ((y >= 2020 && y <= 2025)) o$indk_aar <- as.integer(y)
    o$kto_final <- x$kto_nr
    o$ejerstatu_kod <- x$ejerstatus_kod
    o
  }
  make[["urtepers"]] <- function(y, src) {
    x <- rd("raw_urte_pers", src)
    o <- data.table::copy(x)
    o$year <- as.integer(y)
    if ((y >= 2020 && y <= 2025)) o$indk_aar <- as.integer(y)
    o$kto_final <- x$kto_nr
    o$ejerstatu_kod <- x$ejerstatus_kod
    o
  }
  make[["irte"]] <- function(y, src) {
    x <- rd("raw_irte_pers", src)
    o <- data.table::copy(x)
    o$year <- as.integer(y)
    if ((y >= 2020 && y <= 2025)) o$indk_aar <- as.integer(y)
    o$kto_final <- x$kto_nr
    o
  }
  make[["irtepers"]] <- function(y, src) {
    x <- rd("raw_irte_pers", src)
    o <- data.table::copy(x)
    o$year <- as.integer(y)
    if ((y >= 2020 && y <= 2025)) o$indk_aar <- as.integer(y)
    o$kto_final <- x$kto_nr
    o
  }
  make[["idapall5"]] <- function(y, src) {
    x <- rd("idap", src)
    jb <- left(x, rd("bef", src), "pnr")
    ju <- left(x, rd("udda", src), "pnr")
    jn <- left(x, mainjob(src), "pnr")
    jk <- left(x, rd("akm", src), "pnr")
    ji <- left(x, rd("ind", src), "pnr")
    js <- if (y <= 2023) left(jn, rd("idas", src), "lbnr") else list()
    o <- data.table::data.table(.n = seq_len(nrow(x)))
    o$pnr <- x$pnr
    o$aar <- as.character(y)
    o$koen <- jb$koen
    o$alder <- jb$alder
    o$foed_dag <- jb$foed_dag
    o$kom <- jb$kom
    o$ie_type <- jb$ie_type
    o$opr_land <- jb$opr_land
    o$aegte_nr <- (function(z) ifelse(is.na(z), "", z))(jb$aegte_id)
    o$hfaudd <- ju$hfaudd
    o$hf_vfra <- ju$hf_vfra
    o$udd <- ju$udd
    o$ig_vfra <- ju$ig_vfra
    o$iginstnr <- (function(z) ifelse(is.na(z), "", z))(ju$iginstnr)
    o$almaudd <- ju$almaudd
    o$erhaudd <- ju$erhaudd
    if (!is.null(education)) o$hfpria <- as_asked(schooling(ju$hfaudd, y))
    o$type <- (function(z) ifelse(is.na(z), "", z))(jn$type_2008)
    o$joblon <- jn$smalt_loen_beloeb
    o$timelon <- jn$smal_timeloen
    o$jobatp <- jn$atp_beloeb
    o$cvrnr <- (function(z) ifelse(is.na(z), "", z))(jn$cvrnr)
    o$lbnr <- (function(z) ifelse(is.na(z), "", z))(jn$lbnr)
    o$akom <- js$kom
    o$erhver <- x$erhver
    o$erhver79 <- x$erhver79
    o$atpxx <- x$atpxx
    o$arledgr <- x$arledgr_netto
    o$lonind <- x$samlet_smalt_loen_beloeb
    o$pstill <- pstill(x$psoc_status_kode)
    if ((y >= 2010 && y <= 2013)) o$disco08_alle_indk <- jk$disco08_alle_indk_13
    o$loenmv <- ji$loenmv
    o$erhvervsindk_gl <- ji$erhvervsindk_gl
    o$.n <- NULL
    o
  }
  make[["uddaupd"]] <- function(y, src) {
    x <- rd("udda", src)
    o <- data.table::copy(x)
    if (((y >= 2008 && y <= 2014)) && !is.null(education)) o$hfpria <- as_asked(schooling(x$hfaudd, y))
    if (((y >= 2009 && y <= 2009)) && !is.null(education)) o$hfpria_n <- schooling(x$hfaudd, y)
    if (((y >= 2008 && y <= 2014)) && !is.null(education)) o$almpria <- as_asked(schooling(x$almaudd, y))
    if (((y >= 2008 && y <= 2014)) && !is.null(education)) o$ekpria <- as_asked(schooling(x$erhaudd, y))
    o$udd_n <- x$udd
    if (((y >= 2008 && y <= 2014)) && !is.null(education)) o$hffsp <- table_(x$hfaudd, "audd", "AFSP1E")
    if (((y >= 2008 && y <= 2015)) && !is.null(education)) o$igfsp <- table_(x$udd, "udd", "FSP1E")
    if ((y >= 2008 && y <= 2009)) o$hfudd <- x$hfaudd
    if ((y >= 2008 && y <= 2009)) o$almudd <- x$almaudd
    if ((y >= 2008 && y <= 2009)) o$ekudd <- x$erhaudd
    if ((y >= 2008 && y <= 2009)) o$igudd <- x$udd
    o
  }
  make[["indupd"]] <- function(y, src) {
    x <- rd("ind", src)
    o <- data.table::copy(x)
    o$koejd_ny05 <- x$ejendomsvurdering
    o
  }
  first_last <- list("indh" = c(2008, 2013), "indk" = c(2008, 2013), "formue" = c(2008, 2008), "personer" = c(2008, 2018), "familie" = c(2008, 2018), "fam" = c(2008, 2018), "efamdata" = c(2008, 2010), "persondata" = c(2008, 2010), "idapall" = c(2008, 2013), "uddany" = c(2008, 2016), "_udd" = c(2008, 2017), "grund" = c(2008, 2013), "dode" = c(2011, 2011), "lpr_pop" = c(2008, 2018), "lpradm" = c(2008, 2018), "lpr_indlaeggelser_" = c(2008, 2018), "lpr_diagnoser" = c(2008, 2018), "lprdiag" = c(2008, 2018), "lprdiagupd" = c(2008, 2018), "lprpop" = c(2008, 2018), "lpradmdiag" = c(2008, 2018), "ftdb_father" = c(2025, 2025), "ftdb_mother" = c(2025, 2025), "mfrmorfar" = c(2025, 2025), "bef" = c(2007, 2025), "udda" = c(2008, 2025), "idap" = c(2008, 2024), "idan" = c(2008, 2024), "idas" = c(2008, 2023), "ind" = c(2008, 2025), "ras" = c(2008, 2024), "bfl" = c(2008, 2025), "real" = c(2012, 2025), "pensform" = c(2014, 2025), "firm" = c(2008, 2022), "fire" = c(2008, 2021), "akm" = c(2008, 2025), "lpr_diag" = c(2008, 2018), "ejvk" = c(2008, 2023), "ejer" = c(2008, 2023), "formejer" = c(2008, 2025), "ejsa" = c(2024, 2024), "bol" = c(2008, 2008), "ftdb" = c(2012, 2012), "fida" = c(2008, 2024), "ofre" = c(2008, 2025), "kvindeboern" = c(2012, 2012), "fertilitet" = c(2012, 2012), "psykadm" = c(2019, 2019), "lpsyadm" = c(2019, 2019), "vars" = c(2008, 2024), "fui" = c(2008, 2024), "urte" = c(2008, 2025), "urtepers" = c(2008, 2025), "irte" = c(2008, 2025), "irtepers" = c(2008, 2025), "idapall5" = c(2008, 2013), "uddaupd" = c(2008, 2025), "indupd" = c(2008, 2025))
  has_aar <- c("personer", "familie", "idapall", "_udd", "vars", "idapall5")
  one_file <- c("dode", "ftdb_father", "ftdb_mother", "mfrmorfar")
  void <- utils::read.table(header = TRUE, stringsAsFactors = FALSE, text = "file col type a b
    indh disco08_alle_indk c 2008 2009
    indh discoalle_indk c 2010 2013
    indk disco08_alle_indk c 2008 2009
    indk discoalle_indk c 2010 2013
    personer c_status n 2008 2018
    personer c_type n 2008 2018
    fam aldaeldst n 2016 2017
    fam aldyngst n 2016 2017
    fam aldaldbf n 2008 2015
    fam aldaldbf n 2018 2018
    fam aldyngbf n 2008 2015
    fam aldyngbf n 2018 2018
    idapall arbgnr c 2008 2013
    idapall disco08_alle_indk c 2008 2009
    idapall discoalle_indk c 2010 2013
    uddany hfpria n 2015 2016
    uddany hffsp n 2015 2016
    lprdiagupd c_diagmod c 2008 2018
    bef van_vtil n 2007 2025
    udda hfpria n 2015 2025
    udda hfpria_n n 2008 2008
    udda hfpria_n n 2010 2025
    udda almpria n 2015 2025
    udda ekpria n 2015 2025
    udda hffsp n 2015 2025
    idap pstill c 2008 2024
    idap arledgr n 2008 2024
    idap lonind n 2008 2024
    idap slon n 2008 2024
    idap sstill c 2008 2024
    idan joblon n 2008 2024
    idan timelon n 2008 2024
    idan jobatp n 2008 2024
    idan persbrc c 2008 2024
    idan persbrc07 c 2008 2024
    idan tilknyt c 2008 2024
    idan jobkat c 2008 2024
    idan still c 2008 2024
    idan tlonkval c 2008 2024
    idan arbled n 2008 2024
    idan arbstk c 2008 2024
    idan arbgnr c 2008 2024
    idas branche1 c 2008 2023
    idas branche03 c 2008 2023
    ind qaktivf n 2008 2025
    ind qpassiv n 2008 2025
    ind form n 2008 2025
    ind overg n 2008 2025
    ind amtssk n 2008 2025
    ind delpens n 2008 2025
    ind kont_gl n 2008 2025
    ind ovskejd n 2008 2025
    ind st6pct n 2008 2025
    ind st12pct n 2008 2025
    ind st22pct n 2008 2025
    ras socstil_kode n 2008 2024
    ras novprio n 2008 2024
    ras heltid_deltid_kode c 2008 2024
    ras arbgnr c 2008 2024
    ras branche_kode n 2008 2024
    ras disco_ras_kode c 2008 2024
    ras loenblb n 2008 2024
    ras funktion_kode c 2008 2024
    ras ansfra n 2008 2024
    ras anstil n 2008 2024
    ras akasse_ras c 2008 2024
    ras forskat_ras c 2008 2024
    ras dskod c 2008 2024
    ras arbrance c 2008 2024
    ras arbstil n 2008 2024
    ras nyarb n 2008 2024
    firm gf_branche_93 c 2008 2022
    firm start_dato n 2008 2022
    firm ophoer_dato n 2008 2022
    akm disco08_alle_indk c 2008 2009
    akm discoalle_indk c 2010 2025
    akm disco_alle_indk_13 c 2010 2025
    akm socio n 2008 2025
    akm socio_gl n 2008 2025
    akm nystgr n 2008 2025
    akm branche_77 n 2008 2025
    lpr_diag c_diagmod c 2008 2018
    fui k_u_forskinst n 2008 2024
    idapall5 arbgnr c 2008 2013
    idapall5 disco08_alle_indk c 2008 2009
    idapall5 discoalle_indk c 2010 2013
    uddaupd hfpria n 2015 2025
    uddaupd hfpria_n n 2008 2008
    uddaupd hfpria_n n 2010 2025
    uddaupd almpria n 2015 2025
    uddaupd ekpria n 2015 2025
    uddaupd hffsp n 2015 2025
    indupd qaktivf n 2008 2025
    indupd qpassiv n 2008 2025
    indupd form n 2008 2025
    indupd overg n 2008 2025
    indupd amtssk n 2008 2025
    indupd delpens n 2008 2025
    indupd kont_gl n 2008 2025
    indupd ovskejd n 2008 2025
    indupd st6pct n 2008 2025
    indupd st12pct n 2008 2025
    indupd st22pct n 2008 2025")
  none <- utils::read.table(header = TRUE, stringsAsFactors = FALSE, text = "file col type a b
    indh discoalle_indk - 2008 2009
    indh discok - 2008 2009
    indk discoalle_indk - 2008 2009
    indk discok - 2008 2009
    idapall discoalle_indk - 2008 2009
    uddany igfsp - 2016 2016
    udda igfsp - 2016 2025
    udda hfudd - 2010 2025
    udda almudd - 2010 2025
    udda ekudd - 2010 2025
    udda igudd - 2010 2025
    idap atp_aar - 2023 2024
    idap atpaar - 2023 2024
    idan job_kom_kode - 2024 2024
    real laannr2018 - 2012 2018
    real laannr2018 - 2022 2025
    akm disco08_alle_indk - 2014 2025
    akm discoalle_indk - 2008 2009
    akm disco_alle_indk_13 - 2008 2009
    idapall5 discoalle_indk - 2008 2009
    uddaupd igfsp - 2016 2025
    uddaupd hfudd - 2010 2025
    uddaupd almudd - 2010 2025
    uddaupd ekudd - 2010 2025
    uddaupd igudd - 2010 2025")
  if (is.null(education)) {                                          # without the education tables their columns are left out of a stack too, and not shown empty
    gone <- void$file == file & void$col %in% c("almpria", "ekpria", "hffsp", "hfpria", "hfpria_n", "igfsp")
    if (any(gone)) message(file, ": no ", paste(unique(void$col[gone]), collapse = " "), ", because no folder with the education tables was named")
    void <- void[!gone, ]
  }
  today <- file %in% c("bef", "udda", "idap", "idan", "idas", "ind", "ras", "bfl", "real", "pensform", "firm", "fire", "akm", "lpr_diag", "ejvk", "ejer", "formejer", "ejsa", "bol", "ftdb", "fida", "vars")
  if (!file %in% names(make)) {
    if (!length(empty)) stop(file, ": not one of ", paste(names(make), collapse = " "))
    today <- TRUE; make[[file]] <- function(y, src) rd(file, src)
    on_disk <- as.integer(substr(list.files(folder, paste0("^", file, "[0-9]{4}[.]dta$")), nchar(file) + 1, nchar(file) + 4))
    if (!length(on_disk)) stop(file, ": no such file in ", folder)
    first_last[[file]] <- range(on_disk)                                                     # a file of today without older names, as it is
  }
  void_of <- function(y) void[void$file == file & void$a <= max(y) & void$b >= min(y), ]
  add_void <- function(d, v) {                                     # columns that are empty because the real ones ended
    for (i in which(!v$col %in% names(d))) d[[v$col[i]]] <- rep(if (v$type[i] == "c" || (months == "text" && v$col[i] %in% c("hfpria", "almpria", "ekpria"))) "" else NA_real_, nrow(d))
    d
  }
  add_empty <- function(d) { for (v in empty) if (v %in% names(d)) message(file, ": ", v, " is in the file, so it is not emptied") else d[[v]] <- rep("", nrow(d)); d }
  span <- first_last[[file]]
  if (file %in% one_file) return(add_empty(make[[file]](span[1], if (file == "dode") 2025 else span[1])))
  jan <- as.integer(bef_date == "jan1" && file %in% c("fam", "efamdata", "personer", "familie", "bef"))
  years <- if (is.null(years)) max(span[1], 2007 + jan):span[2] else {                          # BEF begins with bef2007
    if (any(years < span[1])) message(file, ": begins with ", span[1], "; no earlier year is made")
    sort(unique(years[years >= span[1]])) }
  if (!length(years)) stop(file, ": none of these years can be made")
  if (max(years) > span[2]) message(file, ": no evidence that this file goes past ", span[2], "; made because you asked for it")
  if (file %in% c("idapall", "idan", "idapall5")) message(file, ": the older type had a value 3, the most important job outside November. It is gone from 2008: such jobs are E, and code that looks for 3 finds nobody")
  out <- lapply(years, function(y) { d <- make[[file]](y, y - jan); if (file %in% has_aar) d <- add_void(d, void_of(y)); add_empty(d) }); names(out) <- years
  n <- none[none$file == file & none$a <= max(years) & none$b >= min(years), ]
  if (nrow(n)) message(file, ": left out, because Datamark cannot fill every year: ", paste0(n$col, " (", n$a, "-", n$b, ")", collapse = ", "))
  if (one_year && columns == "year") for (y in names(out)) { v <- names(out[[y]]); k <- !tolower(v) %in% c("pnr", "recnum", "lbnr") & !grepl("_id$", tolower(v)) & nchar(paste0(v, y)) <= 32; names(out[[y]])[k] <- paste0(v[k], y) }
  if (one_year) return(out)
  if (view != "" && !today) message(file, ": has its own name, the view ", view, " is not used")
  if (!file %in% has_aar) for (y in names(out)) out[[y]][[paste0(file, if (today) view, "sourceyear")]] <- as.integer(y)
  out <- data.table::rbindlist(out, use.names = TRUE, fill = TRUE)
  for (v in names(out)) if (is.character(out[[v]])) data.table::set(out, which(is.na(out[[v]])), v, "")      # a missing text is an empty one, as in Stata
  for (v in intersect(n$col, names(out))) out[[v]] <- NULL
  v <- void_of(years)
  out <- add_void(out, v[!v$col %in% n$col, ])
  out[]
}
