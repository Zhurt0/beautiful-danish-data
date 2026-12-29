# uhdi_from_uh_varer.R: foreign trade in goods by year, as older code reads it, made from UH_VARER, which is by month.
# Statistics Denmark closed UHDI on 7 April 2025: its list has the files to 2009, and from 2010 the register is UH_VARER.
#   source("uhdi_from_uh_varer.R"); uhdi <- uhdi_from_uh_varer("<folder>", 2008:2021)      # reads uh_varer2010.dta ... or UH_VARER2010.csv ...
# One table over the years, with the year in aar (text): one row per firm, direction, good and country. 2008 and 2009 are UHDI as it is.
# Needs data.table, and haven for .dta. That the real UHDI and the real UH_VARER give the same sums is not verified.
uhdi_from_uh_varer <- function(folder, years = 2010:2021, format = c("dta", "csv")) {
  format <- match.arg(format)
  text <- c("CVRNR", "SENR", "IE", "VARE", "ENHEDSKODE", "LAND", "UHV_LAND", "STATISTIKKODE"); years <- sort(unique(years))
  one <- function(y) {
    name <- if (y < 2010) "UHDI" else "UH_VARER"
    f <- file.path(folder, if (format == "dta") paste0(tolower(name), y, ".dta") else paste0(name, y, ".csv"))
    if (!file.exists(f)) { message(basename(f), " is not in the folder, skipped"); return(NULL) }
    d <- if (format == "dta") data.table::as.data.table(haven::zap_formats(haven::zap_labels(haven::zap_label(haven::read_dta(f))))) else
      data.table::fread(f, colClasses = list(character = intersect(text, names(data.table::fread(f, nrows = 0)))), na.strings = NULL)
    data.table::setnames(d, tolower(names(d)))
    if (y >= 2010) {
      data.table::setnames(d, "uhv_land", "land")
      d <- d[, list(vrd = sum(as.numeric(vrd)), vgt = sum(as.numeric(vgt)), mgd = sum(as.numeric(mgd))), by = c("cvrnr", "senr", "ie", "vare", "enhedskode", "land", "statistikkode")]
    }
    for (v in c("vrd", "vgt", "mgd")) data.table::set(d, j = v, value = as.numeric(d[[v]]))
    d$aar <- as.character(y)
    data.table::setcolorder(d, c("cvrnr", "senr", "ie", "vare", "vrd", "vgt", "mgd", "enhedskode", "land", "statistikkode", "aar"))
    data.table::setkeyv(d, c("cvrnr", "ie", "vare", "land"))
    data.table::setattr(d, "sorted", NULL)
    d
  }
  d <- lapply(years, one)
  if (all(vapply(d, is.null, NA))) stop("no file for these years in ", folder)
  data.table::rbindlist(d)
}
