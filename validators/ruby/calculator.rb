#!/usr/bin/env ruby
# calculator.rb — CI Validator (Ruby)
#
# Cross-language verification of the Cockcroft-Gault formula.
# This script is ONLY used in the CI/CD consistency test pipeline.
# It is NOT part of the production runtime.
#
# Usage:
#   ruby calculator.rb <age> <weight> <scr> <sex>
#
# Example:
#   ruby calculator.rb 55 70 1.0 M
#   → 95.5

# Cockcroft-Gault formula implementation
#
# @param age    [Float] Patient age in years (0 < age < 120)
# @param weight [Float] Patient weight in kg (positive)
# @param scr    [Float] Serum creatinine in mg/dL (positive)
# @param sex    [String] "M" or "F" (case-insensitive)
# @return       [Float] Estimated CrCl in mL/min, rounded to 2 dp
def calculate_crcl(age, weight, scr, sex)
  raise ArgumentError, "Age must be > 0 and < 120. Got: #{age}"     unless age.is_a?(Numeric)   && age > 0    && age < 120
  raise ArgumentError, "Weight must be positive. Got: #{weight}"    unless weight.is_a?(Numeric) && weight > 0
  raise ArgumentError, "SCr must be positive. Got: #{scr}"          unless scr.is_a?(Numeric)    && scr > 0
  raise ArgumentError, "Sex must be 'M' or 'F'. Got: #{sex}"        unless %w[M F].include?(sex.upcase)

  is_male   = sex.upcase == 'M'
  base_crcl = (140.0 - age) * weight / (72.0 * scr)
  crcl      = is_male ? base_crcl : base_crcl * 0.85

  (crcl * 100).round / 100.0
end

# ── CLI entry point ──────────────────────────────────────────────────────────
if ARGV.length != 4
  warn 'Usage: ruby calculator.rb <age> <weight> <scr> <sex>'
  exit 1
end

begin
  age    = Float(ARGV[0])
  weight = Float(ARGV[1])
  scr    = Float(ARGV[2])
  sex    = ARGV[3]

  result = calculate_crcl(age, weight, scr, sex)
  puts result
rescue ArgumentError => e
  warn "Error: #{e.message}"
  exit 1
end
