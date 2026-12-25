# datamark_stack.R: one table per register out of the yearly Datamark files.
#   source("datamark_stack.R"); bef <- datamark_stack("<folder>", "bef")                  # reads bef2008.dta ... or BEF200812.csv ...
#   datamark_stack(folder, "bef", col = "befupdsourceyear", bef_date = "jan1")            # as older project views seem to carry it
# col = name of the year column (default aar, the name in DST's own example programs). The years come from the file names.
# Needs data.table, and haven for .dta. variables = the shipped variables.csv, needed for .csv (types). select = only these variables;
# a year that has none of them keeps its rows, with missing values.
# bef_date = "jan1" adds one to the year: BEF200812 is 31 December 2008, which StatBank publishes as 1 January 2009.
datamark_stack <- function(folder, register, col = "aar", years = NULL, bef_date = c("file", "jan1"),
                           format = c("dta", "csv"), variables = file.path(folder, "variables.csv"), select = NULL) {
  bef_date <- match.arg(bef_date); format <- match.arg(format); r <- tolower(register)
  pat <- if (format == "dta") paste0("^", r, "([0-9]{4})\\.dta$") else paste0("^", toupper(r), "([0-9]{4})([0-9]{2})?\\.csv$")
  f <- sort(list.files(folder, pattern = pat)); y <- as.integer(sub(pat, "\\1", f))
  if (!is.null(years)) { f <- f[y %in% years]; y <- y[y %in% years] }
  if (!length(f)) stop("no yearly file of ", register, " in ", folder)
  if (format == "csv") {
    v <- utils::read.csv(variables, colClasses = "character", encoding = "UTF-8"); v <- v[v$register == toupper(r), ]
    type <- setNames(c(text = "character", number = "numeric", date = "Date")[v$stored_as], v$variable)
  }
  one <- function(i) {
    p <- file.path(folder, f[i])
    if (format == "dta") {
      d <- data.table::as.data.table(haven::zap_formats(haven::zap_label(haven::read_dta(p))))
    } else {
      h <- names(data.table::fread(p, nrows = 0))
      d <- data.table::fread(p, colClasses = type[h], na.strings = "", encoding = "UTF-8")
      for (k in names(which(type[h] == "character"))) data.table::set(d, which(is.na(d[[k]])), k, "")
      data.table::setnames(d, tolower(names(d)))
    }
    n <- nrow(d); year <- y[i] + as.integer(r == "bef" && bef_date == "jan1")
    if (!is.null(select)) d <- d[, intersect(tolower(select), names(d)), with = FALSE]
    if (!ncol(d)) return(data.table::setnames(data.table::data.table(rep(year, n)), col))   # none of the selected variables is in this year: its rows stay, the values are missing
    if (col %in% names(d)) stop(f[i], " already has a column ", col)
    d[, (col) := year]
    d
  }
  out <- data.table::rbindlist(lapply(seq_along(f), one), use.names = TRUE, fill = TRUE)   # fill: some variables are not in every year
  if (!is.null(select) && ncol(out) == 1) stop("none of the variables ", paste(select, collapse = ", "), " is in the files of ", register, " asked for")
  data.table::setcolorder(out, c(setdiff(names(out), col), col))
  if ("pnr" %in% names(out)) data.table::setorderv(out, c("pnr", col)) else data.table::setorderv(out, col)
  out[]
}
