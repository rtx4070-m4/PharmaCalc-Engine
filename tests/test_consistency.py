"""
test_consistency.py — Polyglot Consistency Test Suite

Verifies that all five language implementations of the Cockcroft-Gault
formula produce identical results (within ±0.01 mL/min tolerance).

This script is the CI/CD gate. A failing test blocks the merge.

Requirements on the CI host:
    • python3   (production runtime — always available)
    • java / javac
    • dotnet
    • Rscript
    • ruby

Run:
    python3 tests/test_consistency.py
    # or via pytest:
    pytest tests/test_consistency.py -v
"""

import subprocess
import sys
import os
import json
from dataclasses import dataclass
from typing import Optional

# ── Test cases ────────────────────────────────────────────────────────────────
# Each tuple: (age, weight, scr, sex, expected_crcl)
# Expected values pre-computed from the Python reference implementation.

TEST_CASES = [
    # Normal CrCl — adult male
    (55.0, 70.0, 1.0, "M",  82.64),
    # Normal CrCl — adult female (0.85 multiplier)
    (55.0, 70.0, 1.0, "F",  70.24),
    # Elderly patient with elevated SCr
    (78.0, 65.0, 2.1, "M",  26.65),
    # Young adult, low SCr
    (28.0, 80.0, 0.8, "M", 155.56),
    # Obese, moderate SCr
    (62.0, 110.0, 1.4, "F",  72.35),
]

TOLERANCE = 0.01   # mL/min — maximum acceptable cross-language deviation

# ── Language runners ──────────────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class Language:
    name: str
    role: str       # "production" | "validator"
    available: bool = True


def _run(cmd: list, cwd: Optional[str] = None) -> str:
    """Run a command and return stripped stdout. Raises on non-zero exit."""
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=cwd or ROOT,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"exit code {result.returncode}")
    return result.stdout.strip()


def run_python(age, weight, scr, sex) -> float:
    """Python — the production source of truth."""
    # Import directly (same process) for reliability
    sys.path.insert(0, os.path.join(ROOT, "backend"))
    from calculator import calculate_crcl
    return calculate_crcl(age, weight, scr, sex)


def run_java(age, weight, scr, sex) -> float:
    java_dir = os.path.join(ROOT, "validators", "java")
    # Compile (idempotent — javac skips if .class is current)
    _run(["javac", "PharmacologyCalculator.java"], cwd=java_dir)
    out = _run(
        ["java", "-cp", ".", "PharmacologyCalculator",
         str(age), str(weight), str(scr), sex],
        cwd=java_dir,
    )
    return float(out)


def run_csharp(age, weight, scr, sex) -> float:
    cs_dir = os.path.join(ROOT, "validators", "csharp")
    out = _run(
        ["dotnet", "run", "--project", ".", "--",
         str(age), str(weight), str(scr), sex],
        cwd=cs_dir,
    )
    return float(out)


def run_r(age, weight, scr, sex) -> float:
    out = _run(
        ["Rscript",
         os.path.join(ROOT, "validators", "r", "calculator.R"),
         str(age), str(weight), str(scr), sex]
    )
    return float(out)


def run_ruby(age, weight, scr, sex) -> float:
    out = _run(
        ["ruby",
         os.path.join(ROOT, "validators", "ruby", "calculator.rb"),
         str(age), str(weight), str(scr), sex]
    )
    return float(out)


RUNNERS = {
    "python": run_python,
    "java":   run_java,
    "csharp": run_csharp,
    "r":      run_r,
    "ruby":   run_ruby,
}


# ── Test harness ──────────────────────────────────────────────────────────────

def check_tool(name: str) -> bool:
    try:
        subprocess.run([name, "--version"], capture_output=True, timeout=5)
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def run_consistency_tests(skip_unavailable: bool = True):
    """
    Run all test cases across all languages and assert consistency.

    Args:
        skip_unavailable: If True, skip a language runner if the tool
                          is not installed (useful for local dev).
                          Set to False in CI to enforce all languages.
    """
    tools = {
        "java":   check_tool("java"),
        "csharp": check_tool("dotnet"),
        "r":      check_tool("Rscript"),
        "ruby":   check_tool("ruby"),
    }

    passed = 0
    failed = 0
    skipped = 0

    print("\n" + "=" * 60)
    print("  CPDSS Polyglot Consistency Test Suite")
    print("=" * 60)

    for age, weight, scr, sex, expected in TEST_CASES:
        print(f"\n  Input: age={age}, weight={weight}, scr={scr}, sex={sex}")
        print(f"  Expected: {expected:.2f} mL/min")

        results = {}

        for lang, runner in RUNNERS.items():
            if lang != "python" and not tools.get(lang, True):
                if skip_unavailable:
                    print(f"    [{lang:8s}]  SKIP  (tool not installed)")
                    skipped += 1
                    continue
                else:
                    print(f"    [{lang:8s}]  FAIL  (tool not installed — required in CI)")
                    failed += 1
                    continue

            try:
                result = runner(age, weight, scr, sex)
                delta  = abs(result - expected)
                ok     = delta <= TOLERANCE
                symbol = "PASS" if ok else "FAIL"
                print(f"    [{lang:8s}]  {symbol}  result={result:.2f}  Δ={delta:.4f}")
                results[lang] = result
                if ok:
                    passed += 1
                else:
                    failed += 1
            except Exception as exc:
                print(f"    [{lang:8s}]  ERROR  {exc}")
                failed += 1

        # Cross-language consistency check (all results must agree)
        if len(results) > 1:
            values = list(results.values())
            max_spread = max(values) - min(values)
            if max_spread > TOLERANCE:
                print(f"  ✗ Cross-language spread exceeds tolerance: {max_spread:.4f}")
                failed += 1
            else:
                print(f"  ✓ Cross-language spread: {max_spread:.4f}  (within tolerance)")

    print("\n" + "=" * 60)
    print(f"  Results: {passed} passed · {failed} failed · {skipped} skipped")
    print("=" * 60 + "\n")

    return failed == 0


if __name__ == "__main__":
    # In CI: pass --strict to fail on missing tools
    strict = "--strict" in sys.argv
    success = run_consistency_tests(skip_unavailable=not strict)
    sys.exit(0 if success else 1)


# ── pytest-compatible test functions ─────────────────────────────────────────
import pytest

@pytest.mark.parametrize("age,weight,scr,sex,expected", TEST_CASES)
def test_python_crcl(age, weight, scr, sex, expected):
    result = run_python(age, weight, scr, sex)
    assert abs(result - expected) <= TOLERANCE, (
        f"Python: expected {expected}, got {result}"
    )

@pytest.mark.parametrize("age,weight,scr,sex,expected", TEST_CASES)
@pytest.mark.skipif(not check_tool("java"), reason="Java not installed")
def test_java_crcl(age, weight, scr, sex, expected):
    result = run_java(age, weight, scr, sex)
    assert abs(result - expected) <= TOLERANCE, (
        f"Java: expected {expected}, got {result}"
    )

@pytest.mark.parametrize("age,weight,scr,sex,expected", TEST_CASES)
@pytest.mark.skipif(not check_tool("dotnet"), reason="dotnet not installed")
def test_csharp_crcl(age, weight, scr, sex, expected):
    result = run_csharp(age, weight, scr, sex)
    assert abs(result - expected) <= TOLERANCE, (
        f"C#: expected {expected}, got {result}"
    )

@pytest.mark.parametrize("age,weight,scr,sex,expected", TEST_CASES)
@pytest.mark.skipif(not check_tool("Rscript"), reason="R not installed")
def test_r_crcl(age, weight, scr, sex, expected):
    result = run_r(age, weight, scr, sex)
    assert abs(result - expected) <= TOLERANCE, (
        f"R: expected {expected}, got {result}"
    )

@pytest.mark.parametrize("age,weight,scr,sex,expected", TEST_CASES)
@pytest.mark.skipif(not check_tool("ruby"), reason="Ruby not installed")
def test_ruby_crcl(age, weight, scr, sex, expected):
    result = run_ruby(age, weight, scr, sex)
    assert abs(result - expected) <= TOLERANCE, (
        f"Ruby: expected {expected}, got {result}"
    )
