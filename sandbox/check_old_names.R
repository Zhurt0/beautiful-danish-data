# The R version of tools/datamark_old_names must give what the Stata version gives: the same rows, columns and values. Written before the program was put here.
#   Rscript check_old_names.R <sandbox/tools> <folder of .dta files> <education tables as .dta> <the work folder of check_old_names.do>
suppressPackageStartupMessages({library(data.table); library(haven)})
a <- commandArgs(TRUE); tools <- a[1]; folder <- a[2]; edu <- a[3]; work <- a[4]
source(file.path(tools, "datamark_old_names.R"))
rd <- function(p) as.data.table(zap_formats(zap_label(read_dta(p))))
plain <- function(x) { attributes(x) <- if (inherits(x, "Date")) list(class = "Date") else NULL; x }
compared <- 0L
same <- function(r, s, what) {
  if (nrow(r) != nrow(s) || !setequal(names(r), names(s)) || anyDuplicated(names(r)))
    stop(what, ": ", nrow(r), " and ", nrow(s), " rows; only in one: ", paste(c(setdiff(names(r), names(s)), setdiff(names(s), names(r))), collapse = " "))
  for (v in names(s)) {
    x <- plain(r[[v]]); y <- plain(s[[v]])
    if (is.character(x) != is.character(y)) stop(what, ".", v, ": text in one, a number in the other")
    ok <- if (is.character(x)) x == y else (is.na(x) & is.na(y)) | (!is.na(x) & !is.na(y) & abs(as.numeric(x) - as.numeric(y)) <= 1e-6 * pmax(1, abs(as.numeric(y))))
    if (!all(ok %in% TRUE)) stop(what, ".", v, ": ", sum(!(ok %in% TRUE)), " values differ")
  }
  compared <<- compared + 1L
}
t <- fread(file.path(tools, "old_files.csv"), encoding = "UTF-8")
one <- c(dode = 2011, ftdb_father = 2025, ftdb_mother = 2025, mfrmorfar = 2025)
for (i in seq_len(nrow(t))) {
  f <- t$older_file[i]; y <- c(t$first_year[i], t$last_year[i])
  if (f %in% names(one)) { same(datamark_old(folder, f), rd(file.path(work, "plain", paste0(t$view_or_stack[i], ".dta"))), f); next }
  if (f == "bfl") y <- 2010:2011
  for (z in unique(c(y[1], if (2010 %between% y) 2010, if (2016 %between% y) 2016, y[2]))) {
    r <- suppressMessages(datamark_old(folder, f, z, education = edu, one_year = TRUE))[[1]]
    same(r, rd(file.path(work, "plain", paste0(f, z, ".dta"))), paste0(f, z))
  }
  if (f %in% c("indh", "personer", "familie", "fam", "idapall", "uddany", "idap", "ras", "firm", "fire", "akm", "lprdiagupd", "udda", "vars", "fui", "urtepers", "irtepers"))
    same(suppressMessages(datamark_old(folder, f, education = edu)), rd(file.path(work, "plain", paste0(t$view_or_stack[i], ".dta"))), paste(f, "stacked"))
}
# the options
for (z in c(2009, 2013)) same(datamark_old(folder, "uddany", z, education = edu, one_year = TRUE, columns = "year")[[1]], rd(file.path(work, "year", paste0("uddany", z, ".dta"))), paste0("uddany", z, ", the year in the names"))
same(datamark_old(folder, "personer", 2009:2010, bef_date = "jan1"), rd(file.path(work, "year", "personer.dta")), "personer of 1 January")
same(suppressMessages(datamark_old(folder, "idap", 2008:2012, view = "upd01")), rd(file.path(work, "options", "idapupd01v.dta")), "idapupd01v")
same(datamark_old(folder, "udda", 2012, education = edu, one_year = TRUE, months = "text")[[1]], rd(file.path(work, "options", "udda2012.dta")), "udda2012, months as text")
same(suppressMessages(datamark_old(folder, "bef", 2010, one_year = TRUE, empty = c("cprtype", "cprtjek", "version", "pnr")))[[1]], rd(file.path(work, "options", "bef2010.dta")), "bef2010 with empty columns")
same(suppressMessages(datamark_old(folder, "kraf", 2010, one_year = TRUE, empty = c("cprtype", "cprtjek", "version", "pnr")))[[1]], rd(file.path(work, "options", "kraf2010.dta")), "kraf2010 with empty columns")
same(suppressMessages(datamark_old(folder, "akm", c(2016, 2014, 2015, 2015), education = edu)), rd(file.path(work, "late", "akmv.dta")), "akm from 2014, with a year named twice")
same(suppressMessages(datamark_old(folder, "udda", 2014:2016, education = edu)), rd(file.path(work, "late", "uddav.dta")), "udda from 2014")
same(datamark_old(folder, "bef", bef_date = "jan1"), rd(file.path(work, "late", "befv.dta")), "bef of 1 January, all years")
without <- suppressMessages(datamark_old(folder, "udda", 2014:2015))
same(without, rd(file.path(work, "options", "uddav.dta")), "udda 2014 and 2015 without the education tables")
same(suppressMessages(datamark_old(folder, "mfr", 2010, one_year = TRUE, columns = "year", empty = "cprtype"))[[1]], rd(file.path(work, "options", "mfr2010.dta")), "mfr2010 with the year inside the names")
for (bad in list(quote(datamark_old(folder, "nosuchfile", 2010)), quote(datamark_old(folder, "bef", 2010, months = "roman")), quote(datamark_old(folder, "bef", 2010, view = "upd03")), quote(datamark_old(folder, "ind", 2003:2005)), quote(datamark_old(folder, "uddany", 2010, education = work))))
  stopifnot(inherits(try(eval(bad), silent = TRUE), "try-error"))
cat("R and Stata give the same:", compared, "tables\n")
