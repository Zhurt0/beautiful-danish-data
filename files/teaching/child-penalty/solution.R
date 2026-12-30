# =====================================================================
# Exercise 1. The child penalty.  SOLUTION in R
# =====================================================================
# After: Kleven, Landais and Sogaard (2019), "Children and Gender
# Inequality: Evidence from Denmark", American Economic Journal: Applied
# Economics 11(4), pages 181-209. The method is on pages 187-188.
#
# The data are the sandbox: a MADE-UP population of 100,000 people, spread
# over Denmark's municipalities. The files have the shape of Danish
# register files, but no real person is in them.
# Nothing you find here is evidence about Denmark.
#
# This file does the same steps as solution.do and gives the same numbers,
# the answers to the two extra tasks (step 9) included.
# It needs base R only. If the package "haven" is installed it can read
# the Stata files; without it, point it to the folder with the CSV files.
#
# To run: set the folder in step 0, then  Rscript solution.R
# Without editing, the two folders can be given after the file name:
#     Rscript solution.R "folder with the data" "folder for results"
# =====================================================================

# ---------------------------------------------------------------------
# 0. SETUP. Change one line: the folder with the sandbox's files, those of
#    two downloads (population and income) put together. It can
#    be the Stata download (bef2007.dta ...) or the CSV download
#    (BEF200712.csv ...). The file looks which of the two is there.
# ---------------------------------------------------------------------
data <- "C:/data/datamark-stata"
out  <- "."            # results are saved here. "." is the current folder

options(width = 200)
args <- commandArgs(trailingOnly = TRUE)
if (length(args) >= 1) data <- args[1]
if (length(args) >= 2) out  <- args[2]

has_dta <- file.exists(file.path(data, "bef2007.dta"))
has_csv <- file.exists(file.path(data, "BEF200712.csv"))
if (has_dta && requireNamespace("haven", quietly = TRUE)) {
  kind <- "dta"
} else if (has_csv) {
  kind <- "csv"
} else {
  stop("No sandbox files found in ", data, ". Set the folder in step 0. ",
       "(For the Stata files the package haven must be installed.)")
}
cat("Reading the", kind, "files in", data, "\n")

# One register file of one year, with lower-case names as in the Stata
# files. In the CSV download the names are upper case and the file name
# ends in the month (12 = the status on 31 December).
read_register <- function(register, year, keep) {
  if (kind == "dta") {
    d <- haven::read_dta(file.path(data, sprintf("%s%d.dta", register, year)))
    d <- as.data.frame(haven::zap_label(haven::zap_formats(d[, keep])))
  } else {
    d <- read.csv(file.path(data, sprintf("%s%d12.csv", toupper(register), year)),
                  colClasses = c(PNR = "character", MOR_ID = "character",
                                 FAR_ID = "character"),
                  na.strings = character(0), stringsAsFactors = FALSE)
    names(d) <- tolower(names(d))
    d <- d[, keep]
  }
  d
}

# The label inside the Stata files says which version they are. The CSV
# files have no label, so there the number of people in the first file
# tells the two downloads apart.
datalabel <- ""
if (kind == "dta") {
  lab <- attr(haven::read_dta(file.path(data, "bef2007.dta"), n_max = 1), "label")
  if (!is.null(lab)) datalabel <- lab
} else {
  n0 <- length(readLines(file.path(data, "BEF200712.csv"))) - 1
  datalabel <- if (n0 == 100000) {
    "CSV, 100,000 people: sandbox 1.1, child penalty PLANTED"
  } else if (n0 == 10000) {
    "CSV, 10,000 people: sandbox quick, nothing planted"
  } else {
    paste("CSV,", n0, "people: not one of the two downloads")
  }
}
cat("Version:", datalabel, "\n")

# ---------------------------------------------------------------------
# 1. THE PEOPLE. bef is the population register: one file per year, one
#    row per person who lives in the sandbox on 31 December.
#      pnr       the person's number (links all registers)
#      foed_dag  date of birth
#      koen      sex: 1 = man, 2 = woman
#      mor_id    the pnr of the person's mother ("" if unknown)
#      far_id    the pnr of the person's father ("" if unknown)
# ---------------------------------------------------------------------
people <- do.call(rbind, lapply(2007:2025, function(y)
  read_register("bef", y, c("pnr", "foed_dag", "koen", "mor_id", "far_id"))))
people <- people[!duplicated(people$pnr), ]
people$birth_year <- as.integer(format(as.Date(people$foed_dag), "%Y"))
cat("People:", nrow(people), "\n")

# ---------------------------------------------------------------------
# 2. THE FIRST CHILD. The link sits in the child's own row: mor_id and
#    far_id. A parent's first child is the child born earliest.
# ---------------------------------------------------------------------
links <- rbind(
  data.frame(parent = people$mor_id, child_year = people$birth_year),
  data.frame(parent = people$far_id, child_year = people$birth_year))
links <- links[!is.na(links$parent) & links$parent != "", ]
first <- aggregate(child_year ~ parent, data = links, FUN = min)
names(first) <- c("pnr", "first_year")

# Add the parent's own sex and year of birth. A parent who is in no bef
# file (who was not in the sandbox on any 31 December from 2007 to
# 2025) has none in the files and drops out here.
cat("Parents who are in no bef file (dropped):",
    sum(!first$pnr %in% people$pnr), "\n")
parents <- merge(first, people[, c("pnr", "koen", "birth_year")], by = "pnr")
cat("Parents by sex (1 = men, 2 = women):\n"); print(table(parents$koen))

# ---------------------------------------------------------------------
# 3. EARNINGS. ind is the income register: one file per year.
#      loenmv_13  wages before tax, in kroner, for the whole year
#    The year comes from the file name.
# ---------------------------------------------------------------------
ind <- do.call(rbind, lapply(2008:2025, function(y) {
  d <- read_register("ind", y, c("pnr", "loenmv_13"))
  d$year <- y
  d
}))
d <- merge(ind, parents, by = "pnr")

# ---------------------------------------------------------------------
# 4. EVENT TIME: years counted from the birth of the first child.
# ---------------------------------------------------------------------
d$t   <- d$year - d$first_year
d$age <- d$year - d$birth_year
d <- d[d$t >= -5 & d$t <= 10, ]
cat("Rows:", nrow(d), "\n")
cat("Parents at each event time (columns: 1 = men, 2 = women):\n")
print(table(d$t, d$koen))
cat("Parents in the sample (1 = men, 2 = women):\n")
print(table(d$koen[!duplicated(d$pnr)]))

# ---------------------------------------------------------------------
# 5. THE REGRESSION. Equation (1) of the paper (page 187), for women and
#    for men apart: earnings on event-time, age and year dummies. Event
#    time -1 is left out. Robust standard errors (page 190).
# ---------------------------------------------------------------------
event_times <- c(-5:-2, 0:10)            # the 15 dummies; -1 is left out
d$t_f <- relevel(factor(d$t), ref = "-1")

estimate <- function(sex, d, cluster = FALSE) {
  s   <- d[d$koen == sex, ]
  fit <- lm(loenmv_13 ~ t_f + factor(age) + factor(year), data = s)

  # Robust standard errors, by the formula Stata uses for vce(robust):
  # (X'X)^-1  X' diag(e^2) X  (X'X)^-1  times  n / (n - k)
  # Clustered by person, as Stata's vce(cluster pnr): the rows of X * e
  # are first added up within each person, and the factor is
  # G / (G - 1) * (n - 1) / (n - k), with G the number of persons.
  ok  <- !is.na(coef(fit))               # dummies R had to leave out
  X   <- model.matrix(fit)[, ok, drop = FALSE]
  e   <- residuals(fit)
  n   <- nrow(X); k <- ncol(X)
  XXi <- solve(crossprod(X))
  if (cluster) {
    Xe <- rowsum(X * e, s$pnr)
    G  <- nrow(Xe)
    V  <- XXi %*% crossprod(Xe) %*% XXi * G / (G - 1) * (n - 1) / (n - k)
  } else {
    V  <- XXi %*% crossprod(X * e) %*% XXi * n / (n - k)
  }

  names_t <- paste0("t_f", event_times)
  alpha   <- coef(fit)[names_t]
  se      <- sqrt(diag(V)[names_t])

  # Predicted earnings without the child: the prediction minus the part
  # of the event-time dummy (page 188). Then the mean at each event time.
  a_row  <- ifelse(s$t == -1, 0, alpha[paste0("t_f", s$t)])
  ytilde <- tapply(fitted(fit) - a_row, s$t, mean)

  res <- data.frame(t = -5:10, n = as.vector(table(s$t)),
                    alpha = 0, se = 0, ytilde = as.vector(ytilde))
  res$alpha[res$t != -1] <- alpha
  res$se[res$t != -1]    <- se
  list(res = res, alpha = alpha, V = V[names_t, names_t], n = nrow(s))
}
w <- estimate(2, d)  # women
m <- estimate(1, d)  # men
cat("Rows in the regression: women", w$n, ", men", m$n, "\n")

# ---------------------------------------------------------------------
# 6. FROM KRONER TO PERCENT (page 188), and the child penalty, equation
#    (2): how far women fall behind men, as a percent of women's
#    predicted earnings without the child.
# ---------------------------------------------------------------------
percent <- function(r) {
  r$pct    <- 100 * r$alpha / r$ytilde
  r$pct_lo <- 100 * (r$alpha - 1.96 * r$se) / r$ytilde
  r$pct_hi <- 100 * (r$alpha + 1.96 * r$se) / r$ytilde
  r
}
make_table <- function(w, m) {
  rw <- percent(w$res)
  rm <- percent(m$res)
  tab <- data.frame(t = rw$t,
                    setNames(rw[, -1], paste0(names(rw)[-1], "_w")),
                    setNames(rm[, -1], paste0(names(rm)[-1], "_m")))
  tab$penalty    <- 100 * (tab$alpha_m - tab$alpha_w) / tab$ytilde_w
  tab$penalty_se <- 100 * sqrt(tab$se_m^2 + tab$se_w^2) / tab$ytilde_w
  tab$penalty_lo <- tab$penalty - 1.96 * tab$penalty_se
  tab$penalty_hi <- tab$penalty + 1.96 * tab$penalty_se
  tab
}
tab <- make_table(w, m)

# ---------------------------------------------------------------------
# 7. THE NUMBERS TO REPORT
# ---------------------------------------------------------------------
show <- c("t", "n_w", "pct_w", "pct_lo_w", "pct_hi_w",
          "n_m", "pct_m", "pct_lo_m", "pct_hi_m",
          "penalty", "penalty_lo", "penalty_hi")
print(round(tab[, show], 1), row.names = FALSE)

report <- function(tab) {
  for (k in c(0, 10)) for (g in c("w", "m")) {
    r <- tab[tab$t == k, ]
    cat(sprintf("  %s at event time %2d:             %6.1f  +/- %4.1f\n",
                if (g == "w") "mothers" else "fathers", k,
                r[[paste0("pct_", g)]],
                196 * r[[paste0("se_", g)]] / r[[paste0("ytilde_", g)]]))
  }
  r10 <- tab[tab$t == 10, ]
  cat(sprintf("  child penalty at event time 10:       %6.1f  +/- %4.1f\n",
              r10$penalty, 1.96 * r10$penalty_se))
}
cat("\nRESULTS (percent; +/- is half of the 95% band)\n")
report(tab)
# The average of event times 5 to 10 is steadier than one single year.
# (This average is our addition. The paper reports event time 10.)
late   <- paste0("t_f", 5:10)
weight <- 100 / (6 * tab$ytilde_w[tab$t >= 5])
p_avg  <- sum(weight * (m$alpha[late] - w$alpha[late]))
se_avg <- sqrt(drop(weight %*% (m$V[late, late] + w$V[late, late]) %*% weight))
cat(sprintf("  child penalty, average of 5 to 10:    %6.1f  +/- %4.1f\n",
            p_avg, 1.96 * se_avg))

# ---------------------------------------------------------------------
# 8. THE FIGURE AND THE TABLE
# ---------------------------------------------------------------------
red  <- rgb(200, 60, 60, maxColorValue = 255)
blue <- rgb(40, 90, 160, maxColorValue = 255)
png(file.path(out, "ex1_figure_r.png"), width = 1600, height = 1100, res = 200)
par(mar = c(6.5, 4.5, 2.5, 1))
plot(NA, xlim = c(-5, 10),
     ylim = range(tab$pct_lo_w, tab$pct_hi_w, tab$pct_lo_m, tab$pct_hi_m),
     xlab = "Years since the birth of the first child",
     ylab = "Effect on earnings, % of predicted earnings",
     main = "Earnings around the first child", xaxt = "n", las = 1)
axis(1, at = -5:10)
polygon(c(tab$t, rev(tab$t)), c(tab$pct_lo_w, rev(tab$pct_hi_w)),
        col = adjustcolor(red, 0.25), border = NA)
polygon(c(tab$t, rev(tab$t)), c(tab$pct_lo_m, rev(tab$pct_hi_m)),
        col = adjustcolor(blue, 0.25), border = NA)
abline(h = 0, col = "grey50")
abline(v = -0.5, lty = 2, col = "grey50")
lines(tab$t, tab$pct_w, type = "b", pch = 16, col = red)
lines(tab$t, tab$pct_m, type = "b", pch = 17, col = blue)
legend("bottomright", c("Mothers", "Fathers"), col = c(red, blue),
       pch = c(16, 17), lty = 1, bty = "n")
mtext("Shaded: 95% bands, robust standard errors.", side = 1, line = 4.2,
      adj = 0, cex = 0.7)
mtext(paste("Made-up data, not evidence about Denmark. Files:", datalabel),
      side = 1, line = 5.1, adj = 0, cex = 0.7)
invisible(dev.off())

write.csv(tab, file.path(out, "ex1_coefficients_r.csv"), row.names = FALSE)
cat("Saved ex1_figure_r.png and ex1_coefficients_r.csv in", out, "\n")

# ---------------------------------------------------------------------
# 9. THE ANSWERS TO THE TWO EXTRA TASKS (handout, section 9)
#    (a) standard errors clustered by person: they allow the years of
#        one person to be related. The main run keeps robust errors, as
#        the paper does (page 190).
#    (b) the paper's balanced sample: only parents with earnings in all
#        16 years from -5 to 10 (page 187). It is not the main sample
#        here: with files from 2008 to 2025 it holds births of three
#        years only (2013, 2014 and 2015), so event time, age and
#        calendar year can hardly be told apart.
#    Each prints the same numbers as step 7, by the same formulas.
# ---------------------------------------------------------------------
cat("\n(a) all parent-years, errors clustered by person\n")
wc <- estimate(2, d, cluster = TRUE)
mc <- estimate(1, d, cluster = TRUE)
cat("  rows: women", wc$n, ", men", mc$n, "\n")
report(make_table(wc, mc))

b  <- d[d$pnr %in% names(which(table(d$pnr) == 16)), ]
b1 <- b[!duplicated(b$pnr), ]
cat("\n(b) balanced sample, robust errors. Parents by sex, and by year of the first birth:\n")
print(table(b1$koen)); print(table(b1$first_year))
wb <- estimate(2, b)
mb <- estimate(1, b)
cat("  rows: women", wb$n, ", men", mb$n, "\n")
report(make_table(wb, mb))
