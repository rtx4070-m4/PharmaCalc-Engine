"""
calculator.py — Core Pharmacology Logic (no framework dependencies)

Implements the Cockcroft-Gault equation for creatinine clearance (CrCl).
This module is framework-agnostic so it can be unit-tested in isolation
and cross-verified against the polyglot validators.

Formula:
    CrCl (mL/min) = [(140 - age) × weight] / (72 × SCr)
    Multiply by 0.85 for female patients.
"""


def calculate_crcl(age: float, weight: float, scr: float, sex: str) -> float:
    """
    Calculate creatinine clearance using the Cockcroft-Gault formula.

    Args:
        age:    Patient age in years (1–119).
        weight: Patient weight in kg (must be positive).
        scr:    Serum creatinine in mg/dL (must be positive).
        sex:    Patient sex — 'M' / 'm' for male, 'F' / 'f' for female.

    Returns:
        Estimated CrCl in mL/min, rounded to 2 decimal places.

    Raises:
        ValueError: If any input is outside clinically plausible bounds.
    """
    # ── Input validation ──────────────────────────────────────────────────────
    if not isinstance(sex, str) or sex.upper() not in ("M", "F"):
        raise ValueError("Sex must be 'M' or 'F'.")
    if age <= 0:
        raise ValueError("Age must be a positive number.")
    if age >= 120:
        raise ValueError("Age exceeds realistic human limits (must be < 120).")
    if weight <= 0:
        raise ValueError("Weight must be a positive number.")
    if scr <= 0:
        raise ValueError("Serum creatinine must be a positive number.")

    # ── Cockcroft-Gault ───────────────────────────────────────────────────────
    is_male = sex.upper() == "M"
    base_crcl = (140 - age) * weight / (72 * scr)
    crcl = base_crcl if is_male else base_crcl * 0.85

    return round(crcl, 2)


def interpret_crcl(crcl: float) -> dict:
    """
    Classify CrCl result into a CKD stage.

    Returns a dict with keys: stage (str), description (str), severity (str).
    Severity is one of: normal | mild | moderate | severe | kidney_failure.
    """
    if crcl >= 90:
        return {
            "stage": "Normal / High",
            "description": "Kidney function is normal or above normal.",
            "severity": "normal",
        }
    elif crcl >= 60:
        return {
            "stage": "CKD Stage G2 — Mild",
            "description": "Mildly decreased kidney function.",
            "severity": "mild",
        }
    elif crcl >= 30:
        return {
            "stage": "CKD Stage G3 — Moderate",
            "description": "Moderately decreased kidney function. Dose adjustment may be required.",
            "severity": "moderate",
        }
    elif crcl >= 15:
        return {
            "stage": "CKD Stage G4 — Severe",
            "description": "Severely decreased kidney function. Specialist review recommended.",
            "severity": "severe",
        }
    else:
        return {
            "stage": "CKD Stage G5 — Kidney Failure",
            "description": "Kidney failure. Immediate specialist review required.",
            "severity": "kidney_failure",
        }
