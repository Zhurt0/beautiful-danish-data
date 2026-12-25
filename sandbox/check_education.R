# The education tables in R, merged with the UDDA files. Written before the tables were made. Needs haven and data.table.
#   Rscript check_education.R "<folder of the tables>" "<folder with udda2008.dta ...>" ["<another build's folder>"]
# Every qualification of every year must find its row in every table, in the CSV and in the Stata files (3379 and 6033 are
# younger than the version of 2018, 6033 is younger than that of 2024).
suppressPackageStartupMessages(library(data.table))
a <- commandArgs(TRUE); tables <- a[1]; builds <- a[-1]
codes <- integer(0)
for (b in builds) for (y in 2008:2025) {
  d <- haven::read_dta(file.path(b, sprintf("udda%d.dta", y)), col_select = c("hfaudd", "almaudd", "erhaudd"))
  codes <- union(codes, na.omit(as.integer(unlist(lapply(d, unique)))))
}
codes <- sort(codes); cat(length(codes), "different qualifications in the UDDA files\n"); stopifnot(length(codes) > 30)
young <- function(f) if (grepl("audd2018_", f)) c(3379L, 6033L) else if (grepl("audd2024_", f)) 6033L else integer(0)
n <- 0
for (fmt in c("csv", "stata")) {
  files <- list.files(file.path(tables, fmt), pattern = "^[nc]_(isced_)?audd")
  files <- files[!grepl("_l[2-9]l[2-9]_", files)]
  for (f in files) {
    p <- file.path(tables, fmt, f); col <- toupper(sub("^._", "", sub("\\.[a-z]+$", "", f))); text <- substr(f, 1, 1) == "c"
    t <- if (fmt == "stata") as.data.table(haven::read_dta(p)) else
      fread(p, colClasses = setNames(c(if (text) "character" else "integer", "character"), c("start", col)), na.strings = NULL, encoding = "UTF-8")
    stopifnot(identical(names(t), c("start", col)), is.character(t[[col]]), if (text) is.character(t$start) else is.numeric(t$start), !anyDuplicated(t$start))
    key <- data.table(start = if (text) sprintf("%04d", codes) else codes)
    m <- merge(key, t, by = "start", all.x = TRUE)
    lost <- as.integer(m$start[is.na(m[[col]])])
    if (!setequal(lost, intersect(codes, young(f)))) stop(f, ": no row for ", paste(lost, collapse = " "))
    if (any(!is.na(m[[col]]) & m[[col]] == "")) stop(f, ": a row without a value")
    n <- n + 1
  }
}
cat(n, "tables keyed by the qualification: every one has a row for every code\n"); stopifnot(n >= 120)
for (b in builds) for (y in c(2008, 2015, 2025)) {
  d <- as.data.table(haven::read_dta(file.path(b, sprintf("udda%d.dta", y)), col_select = c("pnr", "hfaudd")))
  l <- as.data.table(haven::read_dta(file.path(b, "hfaudd_levels.dta")))
  k <- as.data.table(haven::read_dta(file.path(tables, "stata", "audd_klassifikation.dta")))
  m <- merge(merge(d, k, by.x = "hfaudd", by.y = "AUDD"), l, by = "hfaudd")
  stopifnot(nrow(m) == nrow(d), all(m$PRIA > 0), all(paste0("H", substr(m$HOVEDOMRAADE_DETALJERET, 1, 2)) == m$level), all(m$ATEXT == m$title), all(nchar(m$AFSP1E) == 8))
  cat(sprintf("udda%d: %d rows, months, main area, title and older code found for all\n", y, nrow(d)))
}
k <- fread(file.path(tables, "csv", "audd_klassifikation.csv"), colClasses = c(AFSP1E = "character"), encoding = "UTF-8")
stopifnot(nrow(k) == 5656, !anyDuplicated(k$AUDD), identical(sort(k$AUDD[k$MARK == 1]), c(1199L, 3080L, 3248L, 3304L, 3342L, 3379L, 6033L)))
cat("all tests pass\n")
