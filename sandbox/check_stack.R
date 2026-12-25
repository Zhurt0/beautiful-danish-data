# The cut-out test of tools/datamark_stack.R. Written before the tools were put here. Needs haven and data.table.
#   Rscript check_stack.R "<sandbox/tools>" "<folder of .dta files>" "<folder of the CSV files>" ["<registers>"]
# Every register is stacked, from the Stata files and from the CSV files; each yearly file is cut out again and must be the original
# (read by haven, without the stacking function): the same rows, variables and values, and only missing values in the variables that
# year does not have. The rows of the stack are the sum of the rows of the files.
suppressPackageStartupMessages(library(data.table))
a <- commandArgs(TRUE); source(file.path(a[1], "datamark_stack.R"))
regs <- if (length(a) > 3) strsplit(a[4], " ")[[1]] else c("bef", "udda", "ind", "idan", "idas", "idap", "akm", "ras", "bfl", "firm", "pensform", "real", "lmdb", "kran", "krsi", "kraf", "krko")
plain <- function(d) {                               # values only: no labels, no formats, numbers as double, dates as days
  d <- as.data.table(lapply(d, function(x) if (is.character(x)) as.character(x) else as.numeric(x)))
  if ("pnr" %in% names(d)) setorderv(d, "pnr")
  d
}
empty <- function(x) all(is.na(x) | x == "")
files <- 0
for (r in regs) {
  y <- as.integer(sub("^[a-z_]+", "", sub("\\.dta$", "", list.files(a[2], pattern = paste0("^", r, "[0-9]{4}\\.dta$")))))
  for (fmt in c("dta", "csv")) {
    s <- datamark_stack(if (fmt == "dta") a[2] else a[3], r, format = fmt)
    stopifnot(names(s)[ncol(s)] == "aar", setequal(unique(s$aar), y)); rows <- 0
    for (k in y) {
      o <- haven::read_dta(file.path(a[2], paste0(r, k, ".dta")))
      cls <- vapply(o, function(x) if (is.character(x)) "text" else if (inherits(x, "Date")) "date" else "number", "")
      o <- plain(o); m <- s[aar == k]; rows <- rows + nrow(o)
      stopifnot(nrow(m) == nrow(o), all(names(o) %in% names(m)))
      for (v in setdiff(names(m), c(names(o), "aar"))) if (!empty(m[[v]])) stop(r, k, ": ", v, " should be empty")
      m <- m[, names(o), with = FALSE]
      got <- vapply(m, function(x) if (is.character(x)) "text" else if (inherits(x, "Date")) "date" else "number", "")
      if (!identical(got, cls)) stop(r, k, " ", fmt, ": types ", paste(names(got)[got != cls], collapse = " "))
      e <- all.equal(plain(m), o, check.attributes = FALSE, tolerance = 0)
      if (!isTRUE(e)) stop(r, k, " ", fmt, ": ", paste(e, collapse = "; "))
      if (fmt == "dta") files <- files + 1
    }
    stopifnot(nrow(s) == rows)
    cat(sprintf("%s from %s: %d files, %s rows, every file cut out again is the original\n", r, fmt, length(y), format(rows, big.mark = ",")))
    rm(s); invisible(gc())
  }
}
cat(files, "yearly files\n")
s <- datamark_stack(a[2], "bef", col = "befupdsourceyear", years = 2010:2012, bef_date = "jan1")     # the options
stopifnot(identical(sort(unique(s$befupdsourceyear)), 2011:2013), names(s)[ncol(s)] == "befupdsourceyear")
s <- datamark_stack(a[2], "ind", years = 2010, select = c("PNR", "LOENMV_13")); stopifnot(identical(names(s), c("pnr", "loenmv_13", "aar")))
# select = only variables that one of the years does not have (QPENSNY ends in 2013): that year keeps all its rows, with missing values
rows <- vapply(2013:2014, function(k) nrow(haven::read_dta(file.path(a[2], paste0("ind", k, ".dta")), col_select = "pnr")), 0L)
for (fmt in c("dta", "csv")) for (sel in list("QPENSNY", c("PNR", "QPENSNY"))) {
  s <- datamark_stack(if (fmt == "dta") a[2] else a[3], "ind", years = 2013:2014, select = sel, format = fmt)
  stopifnot(identical(names(s), c(tolower(sel), "aar")), identical(as.integer(table(factor(s$aar, 2013:2014))), rows), all(is.na(s[aar == 2014]$qpensny)), !anyNA(s[aar == 2013]$qpensny))
}
stopifnot(inherits(try(datamark_stack(a[2], "ind", years = 2014, select = "QPENSNY"), silent = TRUE), "try-error"))      # in none of the files asked for
stopifnot(inherits(try(datamark_stack(a[2], "nothing"), silent = TRUE), "try-error"))
cat("all tests pass\n")
