#!/usr/bin/env Rscript
# calculator.R — CI Validator (R)
#
# Cross-language verification of the Cockcroft-Gault formula.
# This script is ONLY used in the CI/CD consistency test pipeline.
# It is NOT part of the production runtime.
#
# Usage:
#   Rscript calculator.R <age> <weight> <scr> <sex>
#
# Example:
#   Rscript calculator.R 55 70 1.0 M
#   → 95.5

#' Calculate creatinine clearance using the Cockcroft-Gault formula.
#'
#' @param age    Numeric. Patient age in years (0 < age < 120).
#' @param weight Numeric. Patient weight in kg (> 0).
#' @param scr    Numeric. Serum creatinine in mg/dL (> 0).
#' @param sex    Character. "M" or "F" (case-insensitive).
#' @return       Numeric. Estimated CrCl in mL/min (rounded to 2 dp).
calculate_crcl <- function(age, weight, scr, sex) {
  # Input validation
  if (!is.numeric(age)    || age <= 0 || age >= 120) stop("Age must be > 0 and < 120.")
  if (!is.numeric(weight) || weight <= 0)            stop("Weight must be positive.")
  if (!is.numeric(scr)    || scr <= 0)               stop("SCr must be positive.")
  if (!toupper(sex) %in% c("M", "F"))                stop("Sex must be 'M' or 'F'.")

  is_male   <- toupper(sex) == "M"
  base_crcl <- (140 - age) * weight / (72 * scr)
  crcl      <- if (is_male) base_crcl else base_crcl * 0.85

  return(round(crcl, 2))
}

# ── CLI entry point ──────────────────────────────────────────────────────────
args <- commandArgs(trailingOnly = TRUE)

if (length(args) != 4) {
  message("Usage: Rscript calculator.R <age> <weight> <scr> <sex>")
  quit(status = 1)
}

tryCatch({
  age    <- as.numeric(args[1])
  weight <- as.numeric(args[2])
  scr    <- as.numeric(args[3])
  sex    <- args[4]

  if (any(is.na(c(age, weight, scr)))) stop("age, weight and scr must be numeric.")

  result <- calculate_crcl(age, weight, scr, sex)
  cat(result, "\n")
}, error = function(e) {
  message("Error: ", conditionMessage(e))
  quit(status = 1)
})
