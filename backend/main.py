"""
main.py — CPDSS FastAPI Application Entry Point

Exposes:
    POST /calculate   — Cockcroft-Gault CrCl calculation with audit logging
    GET  /health      — Liveness/readiness probe for Docker & load-balancers
    GET  /docs        — Auto-generated Swagger UI (FastAPI built-in)
    GET  /redoc       — ReDoc API documentation (FastAPI built-in)
"""

import datetime
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from calculator import calculate_crcl, interpret_crcl
from database import init_db, close_db, log_calculation, check_db_health
from models import (
    CalculationRequest,
    CalculationResponse,
    CKDInterpretation,
    HealthResponse,
    ErrorResponse,
)

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


# ── Application lifecycle ─────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Connect to DB on startup; disconnect on shutdown."""
    await init_db()
    yield
    await close_db()


# ── App factory ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="Clinical Pharmacology Decision Support System",
    description=(
        "Cockcroft-Gault creatinine clearance (CrCl) calculator with "
        "input validation, CKD staging, and full audit logging.\n\n"
        "**Disclaimer:** For educational and research purposes only. "
        "Do not use for clinical decision-making without qualified physician verification."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Allow the Nginx frontend (same host, different port during dev)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Tighten to specific origins in production
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ── Exception handlers ────────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred.", "status": "error"},
    )


# ── Routes ────────────────────────────────────────────────────────────────────
@app.post(
    "/calculate",
    response_model=CalculationResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid clinical input"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    summary="Calculate CrCl (Cockcroft-Gault)",
    tags=["Pharmacology"],
)
async def calculate(request: CalculationRequest) -> CalculationResponse:
    """
    Estimate creatinine clearance using the **Cockcroft-Gault** formula.

    ### Formula
    ```
    CrCl = [(140 - age) × weight] / (72 × SCr)   [× 0.85 for female]
    ```

    ### Inputs
    | Field | Unit | Constraint |
    |-------|------|-----------|
    | age | years | 0 < age < 120 |
    | weight | kg | > 0 |
    | scr | mg/dL | > 0 |
    | sex | M / F | — |

    ### Returns
    CrCl in mL/min with CKD-stage interpretation.
    """
    try:
        crcl = calculate_crcl(
            age=request.age,
            weight=request.weight,
            scr=request.scr,
            sex=request.sex,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    interp = interpret_crcl(crcl)

    # Audit log — non-fatal if DB is unavailable
    await log_calculation(
        patient_id=request.patient_id,
        age=request.age,
        weight=request.weight,
        scr=request.scr,
        sex=request.sex,
        crcl=crcl,
        severity=interp["severity"],
    )

    logger.info(
        "CrCl calculated: %.2f mL/min (age=%.1f, wt=%.1f, scr=%.3f, sex=%s)",
        crcl,
        request.age,
        request.weight,
        request.scr,
        request.sex,
    )

    return CalculationResponse(
        crcl=crcl,
        interpretation=CKDInterpretation(**interp),
        formula="Cockcroft-Gault",
        timestamp=datetime.datetime.utcnow().isoformat(),
        status="success",
    )


@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    tags=["Infrastructure"],
)
async def health_check() -> HealthResponse:
    """
    Liveness / readiness probe.

    Returns HTTP 200 when the API is running. The `database` field
    indicates whether the audit-log DB is reachable (non-fatal if not).
    """
    db_status = await check_db_health()
    return HealthResponse(
        status="healthy",
        database=db_status,
        timestamp=datetime.datetime.utcnow().isoformat(),
    )
