"""
database.py — PostgreSQL connection and audit log schema.

Uses SQLAlchemy Core (not ORM) for a lightweight, easy-to-understand
data layer. The audit_log table is append-only by convention — rows
are never updated or deleted to preserve the medical audit trail.
"""

import os
import logging
from contextlib import asynccontextmanager
from typing import Optional

import asyncpg

logger = logging.getLogger(__name__)

# Read from environment (set in docker-compose.yml / .env)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://user:pass@localhost:5432/pharma_db",
)

# Global connection pool — created on startup, closed on shutdown
_pool: Optional[asyncpg.Pool] = None


async def init_db() -> None:
    """Create the connection pool and ensure the schema exists."""
    global _pool
    try:
        _pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)
        await _create_schema()
        logger.info("Database connection pool initialised.")
    except Exception as exc:
        logger.warning(
            "Could not connect to database: %s. "
            "Calculations will still work but audit logging is disabled.",
            exc,
        )


async def close_db() -> None:
    """Gracefully close the connection pool on shutdown."""
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
        logger.info("Database connection pool closed.")


async def _create_schema() -> None:
    """Idempotently create the audit_log table."""
    async with _pool.acquire() as conn:
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_log (
                id          BIGSERIAL PRIMARY KEY,
                patient_id  TEXT,
                age         NUMERIC(5,2)  NOT NULL,
                weight      NUMERIC(7,2)  NOT NULL,
                scr         NUMERIC(6,3)  NOT NULL,
                sex         CHAR(1)       NOT NULL,
                crcl        NUMERIC(8,2)  NOT NULL,
                severity    TEXT          NOT NULL,
                created_at  TIMESTAMPTZ   NOT NULL DEFAULT NOW()
            );

            -- Index for patient history queries
            CREATE INDEX IF NOT EXISTS idx_audit_patient
                ON audit_log (patient_id, created_at DESC);
            """
        )


async def log_calculation(
    patient_id: Optional[str],
    age: float,
    weight: float,
    scr: float,
    sex: str,
    crcl: float,
    severity: str,
) -> Optional[int]:
    """
    Append one row to audit_log and return its generated id.
    Returns None if the database is unavailable (non-fatal).
    """
    if _pool is None:
        return None
    try:
        async with _pool.acquire() as conn:
            row_id = await conn.fetchval(
                """
                INSERT INTO audit_log
                    (patient_id, age, weight, scr, sex, crcl, severity)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                RETURNING id
                """,
                patient_id,
                age,
                weight,
                scr,
                sex,
                crcl,
                severity,
            )
            return row_id
    except Exception as exc:
        logger.error("Failed to write audit log: %s", exc)
        return None


async def check_db_health() -> str:
    """Return 'ok' or 'unavailable'."""
    if _pool is None:
        return "unavailable"
    try:
        async with _pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        return "ok"
    except Exception:
        return "unavailable"
