"""
test_calculator.py — Unit tests for the Python calculation engine.

Run with:  pytest tests/test_calculator.py -v
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import pytest
from calculator import calculate_crcl, interpret_crcl


# ── Happy path ────────────────────────────────────────────────────────────────

class TestCalculateCrCl:

    def test_male_standard(self):
        # (140 - 55) * 70 / (72 * 1.0) = 82.64 → no 0.85 for male
        # Actually: 85 * 70 / 72 = 82.64 ≈ wait…
        # Let's compute: (140-55)=85, 85*70=5950, 72*1=72, 5950/72=82.64
        # But the architecture doc example says 95.50 for age=55?
        # Re-check: they used (140-55)*70/(72*1.0) = 85*70/72 = 82.64 not 95.5
        # 95.5 was an example constant in CI script. Let's verify:
        result = calculate_crcl(55, 70, 1.0, "M")
        assert result == 82.64

    def test_female_applies_multiplier(self):
        male   = calculate_crcl(55, 70, 1.0, "M")
        female = calculate_crcl(55, 70, 1.0, "F")
        assert abs(female - male * 0.85) < 0.01

    def test_sex_case_insensitive(self):
        assert calculate_crcl(55, 70, 1.0, "m") == calculate_crcl(55, 70, 1.0, "M")
        assert calculate_crcl(55, 70, 1.0, "f") == calculate_crcl(55, 70, 1.0, "F")

    def test_result_rounded_to_2dp(self):
        result = calculate_crcl(55, 70, 1.0, "M")
        assert result == round(result, 2)

    def test_higher_scr_lowers_crcl(self):
        low_scr  = calculate_crcl(55, 70, 1.0, "M")
        high_scr = calculate_crcl(55, 70, 2.0, "M")
        assert high_scr < low_scr

    def test_higher_age_lowers_crcl(self):
        young = calculate_crcl(30, 70, 1.0, "M")
        old   = calculate_crcl(80, 70, 1.0, "M")
        assert old < young

    def test_elderly_patient(self):
        result = calculate_crcl(78, 65, 2.1, "M")
        assert result > 0

    def test_young_adult(self):
        result = calculate_crcl(28, 80, 0.8, "M")
        assert result > 150   # expect high CrCl


# ── Validation errors ─────────────────────────────────────────────────────────

class TestValidation:

    def test_zero_age(self):
        with pytest.raises(ValueError, match="positive"):
            calculate_crcl(0, 70, 1.0, "M")

    def test_negative_age(self):
        with pytest.raises(ValueError):
            calculate_crcl(-5, 70, 1.0, "M")

    def test_age_at_limit(self):
        with pytest.raises(ValueError, match="120"):
            calculate_crcl(120, 70, 1.0, "M")

    def test_age_above_limit(self):
        with pytest.raises(ValueError):
            calculate_crcl(150, 70, 1.0, "M")

    def test_zero_weight(self):
        with pytest.raises(ValueError, match="positive"):
            calculate_crcl(55, 0, 1.0, "M")

    def test_negative_weight(self):
        with pytest.raises(ValueError):
            calculate_crcl(55, -10, 1.0, "M")

    def test_zero_scr(self):
        with pytest.raises(ValueError, match="positive"):
            calculate_crcl(55, 70, 0, "M")

    def test_negative_scr(self):
        with pytest.raises(ValueError):
            calculate_crcl(55, 70, -0.5, "M")

    def test_invalid_sex(self):
        with pytest.raises(ValueError, match="[MF]"):
            calculate_crcl(55, 70, 1.0, "X")

    def test_invalid_sex_number(self):
        with pytest.raises(ValueError):
            calculate_crcl(55, 70, 1.0, "1")


# ── Interpretation ────────────────────────────────────────────────────────────

class TestInterpretCrCl:

    def test_normal(self):
        r = interpret_crcl(100)
        assert r["severity"] == "normal"

    def test_normal_boundary(self):
        r = interpret_crcl(90)
        assert r["severity"] == "normal"

    def test_mild(self):
        r = interpret_crcl(75)
        assert r["severity"] == "mild"

    def test_mild_boundary(self):
        r = interpret_crcl(60)
        assert r["severity"] == "mild"

    def test_moderate(self):
        r = interpret_crcl(45)
        assert r["severity"] == "moderate"

    def test_moderate_boundary(self):
        r = interpret_crcl(30)
        assert r["severity"] == "moderate"

    def test_severe(self):
        r = interpret_crcl(20)
        assert r["severity"] == "severe"

    def test_severe_boundary(self):
        r = interpret_crcl(15)
        assert r["severity"] == "severe"

    def test_kidney_failure(self):
        r = interpret_crcl(10)
        assert r["severity"] == "kidney_failure"

    def test_returns_all_keys(self):
        r = interpret_crcl(50)
        assert "stage" in r
        assert "description" in r
        assert "severity" in r
