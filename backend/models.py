"""
models.py — Pydantic data models for the CPDSS API.

All input validation happens here at the API boundary via Pydantic.
Invalid requests are rejected with clear error messages before they
reach the calculation engine.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
import datetime


# ── Request ───────────────────────────────────────────────────────────────────

class CalculationRequest(BaseModel):
    patient_id: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Optional opaque patient identifier for audit logging. Never store PII directly.",
    )
    age: float = Field(
        ...,
        gt=0,
        lt=120,
        description="Patient age in years.",
        examples=[55],
    )
    weight: float = Field(
        ...,
        gt=0,
        lt=500,
        description="Patient weight in kilograms.",
        examples=[70.0],
    )
    scr: float = Field(
        ...,
        gt=0,
        lt=50,
        description="Serum creatinine in mg/dL.",
        examples=[1.0],
    )
    sex: str = Field(
        ...,
        description="Patient biological sex: 'M' for male, 'F' for female.",
        examples=["M"],
    )

    @field_validator("sex")
    @classmethod
    def validate_sex(cls, v: str) -> str:
        if v.upper() not in ("M", "F"):
            raise ValueError("Sex must be 'M' (male) or 'F' (female).")
        return v.upper()

    model_config = {
        "json_schema_extra": {
            "example": {
                "patient_id": "PT-00123",
                "age": 55,
                "weight": 70.0,
                "scr": 1.0,
                "sex": "M",
            }
        }
    }


# ── Response ──────────────────────────────────────────────────────────────────

class CKDInterpretation(BaseModel):
    stage: str
    description: str
    severity: str  # normal | mild | moderate | severe | kidney_failure


class CalculationResponse(BaseModel):
    crcl: float = Field(..., description="Creatinine clearance in mL/min.")
    interpretation: CKDInterpretation
    formula: str = Field(
        default="Cockcroft-Gault",
        description="Formula used for the calculation.",
    )
    timestamp: str = Field(..., description="ISO-8601 UTC timestamp of calculation.")
    status: str = Field(default="success")

    model_config = {
        "json_schema_extra": {
            "example": {
                "crcl": 95.50,
                "interpretation": {
                    "stage": "Normal / High",
                    "description": "Kidney function is normal or above normal.",
                    "severity": "normal",
                },
                "formula": "Cockcroft-Gault",
                "timestamp": "2024-01-15T10:30:00.000000",
                "status": "success",
            }
        }
    }


class HealthResponse(BaseModel):
    status: str
    database: str
    timestamp: str


class ErrorResponse(BaseModel):
    detail: str
    status: str = "error"
