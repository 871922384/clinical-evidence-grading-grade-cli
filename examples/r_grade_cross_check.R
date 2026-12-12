#!/usr/bin/env Rscript
# Independent formula verification for clinical-evidence-grading-grade-cli.
#
# Usage (from the repository root):
#   Rscript examples/r_grade_cross_check.R
#
# Only base R is used. The script re-implements the GRADE absolute-risk
# conversion, the Altman (1998) NNT interval, the Optimal Information Size and
# the certainty score from the same synthetic CSV that the Python package
# reads, then prints machine-readable lines. The Python test suite parses this
# output and requires agreement to 1e-9.
#
# All data are 100% synthetic teaching data. No patient records.

args <- commandArgs(trailingOnly = FALSE)
file_arg <- grep("^--file=", args, value = TRUE)
script_dir <- if (length(file_arg)) dirname(sub("^--file=", "", file_arg[1])) else "examples"
root <- normalizePath(file.path(script_dir, ".."), mustWork = FALSE)
csv_path <- file.path(root, "data", "grade_sof_demo.csv")
if (!file.exists(csv_path)) {
  stop("Run this script from the repository root; missing ", csv_path)
}

dat <- read.csv(csv_path, comment.char = "#", stringsAsFactors = FALSE)
num <- function(x) suppressWarnings(as.numeric(x))
round1000 <- function(x) ifelse(x >= 0, floor(x * 1000 + 0.5), -floor(-x * 1000 + 0.5))

risk_int <- function(measure, acr, e) {
  value <- if (measure == "RR") {
    acr * e
  } else if (measure == "OR") {
    odds <- (acr / (1 - acr)) * e
    odds / (1 + odds)
  } else if (measure == "HR") {
    1 - (1 - acr)^e
  } else {
    NA_real_
  }
  min(1, max(0, value))
}

nnt_block <- function(ard, lo, hi) {
  out <- list(kind = "null", value = NA_real_, lo = NA_real_, hi = NA_real_, text = "not estimable")
  if (is.na(ard) || ard == 0) return(out)
  if (!is.na(lo) && !is.na(hi) && lo < 0 && hi > 0) {
    out$kind <- "both"
    out$value <- NA_real_
    out$lo <- 1 / abs(lo)
    out$hi <- 1 / hi
    out$text <- sprintf("NNTB %.0f to Inf to NNTH %.0f", out$lo, out$hi)
    return(out)
  }
  if (ard < 0) {
    out$kind <- "benefit"
    out$value <- 1 / abs(ard)
    if (!is.na(lo) && !is.na(hi) && lo < 0 && hi < 0) {
      out$lo <- 1 / abs(lo)
      out$hi <- 1 / abs(hi)
    }
    out$text <- sprintf("NNTB %.0f", out$value)
    return(out)
  }
  out$kind <- "harm"
  out$value <- 1 / ard
  if (!is.na(lo) && !is.na(hi) && lo > 0 && hi > 0) {
    out$lo <- 1 / hi
    out$hi <- 1 / lo
  }
  out$text <- sprintf("NNTH %.0f", out$value)
  out
}

cat("# base R formula cross-check\n")

for (i in seq_len(nrow(dat))) {
  measure <- dat$measure[i]
  acr <- num(dat$acr[i])
  effect <- num(dat$effect[i])
  lo <- num(dat$ci_low[i])
  hi <- num(dat$ci_high[i])
  if (measure %in% c("RR", "OR", "HR")) {
    r <- risk_int(measure, acr, effect)
    r_lo <- risk_int(measure, acr, lo)
    r_hi <- risk_int(measure, acr, hi)
    ard <- r - acr
    ard_lo <- r_lo - acr
    ard_hi <- r_hi - acr
    nnt <- nnt_block(ard, ard_lo, ard_hi)
    cat(sprintf(
      "OUTCOME|%s|%s|%.17g|%.17g|%.17g|%.17g|%d|%d|%d|%s|%s|%s|%s\n",
      dat$id[i], measure, r, r_lo, r_hi, ard,
      round1000(ard), round1000(ard_lo), round1000(ard_hi),
      ifelse(is.na(nnt$value), "NA", sprintf("%.17g", nnt$value)),
      nnt$kind,
      ifelse(is.na(nnt$lo), "NA", sprintf("%.17g", nnt$lo)),
      ifelse(is.na(nnt$hi), "NA", sprintf("%.17g", nnt$hi))
    ))
  }

  domains <- c("risk_of_bias", "inconsistency", "indirectness", "imprecision", "publication_bias")
  ups <- c("large_effect", "dose_response", "plausible_confounding")
  down_vec <- sapply(domains, function(d) num(dat[[d]][i]))
  down <- sum(down_vec)
  up <- sum(sapply(ups, function(d) num(dat[[d]][i])))
  start <- if (dat$design[i] == "rct") 4 else 2
  allowed <- dat$design[i] == "observational" && all(down_vec < 2)
  raw <- start - down + if (allowed) up else 0
  score <- max(1, min(4, raw))
  cat(sprintf("GRADE|%s|%d|%d|%d|%d\n", dat$id[i], start, down, up, score))
}

for (i in seq_len(nrow(dat))) {
  p1 <- num(dat$ois_p1[i])
  p2 <- num(dat$ois_p2[i])
  if (!is.na(p1) && !is.na(p2)) {
    alpha <- 0.05
    power <- 0.80
    z_a <- qnorm(1 - alpha / 2)
    z_b <- qnorm(power)
    n <- (z_a + z_b)^2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p1 - p2)^2
    cat(sprintf("OIS|%s|%.17g|%.17g|%.17g|%.17g|%.17g\n", dat$id[i], p1, p2, n, 2 * n, z_b))
  }
}

cat(sprintf("R_VERSION|%s\n", getRversion()))
