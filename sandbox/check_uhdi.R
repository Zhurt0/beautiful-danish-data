# check_uhdi.R: do uhdi_from_uh_varer.do and uhdi_from_uh_varer.R give the same table, and does it add up to UH_VARER?
#   inside Stata first:   do sandbox/tools/uhdi_from_uh_varer.do "<folder of .dta files>" "<empty work folder>" 2008 2021 stack
#   Rscript sandbox/check_uhdi.R sandbox/tools "<folder of .dta files>" "<folder of CSV files>" "<that work folder>"
a <- commandArgs(TRUE)
suppressMessages(library(data.table))
source(file.path(a[1], "uhdi_from_uh_varer.R"))
r <- uhdi_from_uh_varer(a[2], 2008:2021); v <- uhdi_from_uh_varer(a[3], 2008:2021, format = "csv")
s <- as.data.table(haven::zap_formats(haven::zap_label(haven::read_dta(file.path(a[4], "uhdi.dta")))))
key <- c("aar", "cvrnr", "ie", "vare", "land")
for (d in list(r, v, s)) { setcolorder(d, names(r)); setkeyv(d, key); setattr(d, "sorted", NULL) }
stopifnot(anyDuplicated(r, by = key) == 0, nrow(r) == nrow(s), nrow(r) == nrow(v), r$statistikkode == "A",
          identical(uhdi_from_uh_varer(a[2], c(2011, 2010, 2010)), uhdi_from_uh_varer(a[2], 2010:2011)))      # a year named twice is there once
stopifnot(inherits(try(uhdi_from_uh_varer(a[2], 2030), silent = TRUE), "try-error"))
for (n in names(r)) for (d in list(v, s)) stopifnot(identical(is.na(r[[n]]), is.na(d[[n]])), all(r[[n]] == d[[n]], na.rm = TRUE))
for (y in 2010:2021) {
  m <- fread(file.path(a[3], paste0("UH_VARER", y, ".csv")))
  one <- r[aar == as.character(y)]
  stopifnot(sum(as.numeric(m$VRD)) == sum(one$vrd), sum(as.numeric(m$VGT)) == sum(one$vgt), sum(as.numeric(m$MGD), na.rm = TRUE) == sum(one$mgd, na.rm = TRUE),
            nrow(unique(m[, list(CVRNR, IE, VARE, UHV_LAND)])) == nrow(one), all(is.na(one$mgd) == (one$enhedskode == "0")))
  y1 <- as.data.table(haven::read_dta(file.path(a[4], paste0("uhdi", y, ".dta"))))
  stopifnot(nrow(y1) == nrow(one), identical(names(y1), c("cvrnr", "senr", "ie", "vare", "vrd", "vgt", "mgd", "enhedskode", "land", "statistikkode")))
}
cat("uhdi: Stata, R from .dta and R from .csv give the same", nrow(r), "rows, 2008 to 2021, and they add up to UH_VARER\n")
