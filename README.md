# Clinical Pharmacology Decision Support System (CPDSS)

A production-grade web application that calculates creatinine clearance (CrCl) using the **Cockcroft-Gault formula**, with CKD staging, full audit logging, and cross-language CI/CD verification across Python, Java, C#, R, and Ruby.

---

## Quick Start

```bash
# 1. Clone / unzip the project
cd pharmacology-system

# 2. Copy environment config
cp .env.example .env

# 3. Build and start all services
docker-compose up --build

# 4. Open the UI
open http://localhost

# 5. Browse the API docs
open http://localhost:8000/docs
```

That's it. The entire stack (Nginx + FastAPI + PostgreSQL) starts with one command.

---

## Architecture

```
Browser  →  Nginx (port 80)  →  FastAPI (port 8000)  →  PostgreSQL (port 5432)
                  ↑                      ↑
            Serves index.html      Calculation engine
            Proxies /api/ →        Audit logging
```

| Service    | Technology        | Role                                    |
|------------|-------------------|-----------------------------------------|
| `frontend` | Nginx + HTML/JS   | UI, reverse-proxy for `/api/`           |
| `backend`  | FastAPI + Python  | Validation, Cockcroft-Gault, audit log  |
| `db`       | PostgreSQL 16     | Immutable audit trail                   |

### Polyglot Validators (CI only)

The `validators/` directory contains equivalent implementations in Java, C#, R, and Ruby. These are **not** run in production — they exist solely to verify formula consistency in CI:

```
validators/
├── java/    PharmacologyCalculator.java
├── csharp/  PharmacologyCalculator.cs
├── r/       calculator.R
└── ruby/    calculator.rb
```

The CI gate (`tests/test_consistency.py`) runs all five languages against the same fixed inputs and asserts results agree within ±0.01 mL/min.

---

## Formula

**Cockcroft-Gault:**

```
CrCl (mL/min) = [(140 − age) × weight] / (72 × SCr)
                × 0.85  (for female patients)
```

| Parameter | Unit   | Valid range      |
|-----------|--------|------------------|
| age       | years  | 0 < age < 120    |
| weight    | kg     | > 0              |
| scr       | mg/dL  | > 0              |
| sex       | M / F  | —                |

### CKD Staging

| CrCl (mL/min) | Stage              | Severity        |
|---------------|--------------------|-----------------|
| ≥ 90          | Normal / High      | normal          |
| 60 – 89       | CKD G2 — Mild      | mild            |
| 30 – 59       | CKD G3 — Moderate  | moderate        |
| 15 – 29       | CKD G4 — Severe    | severe          |
| < 15          | CKD G5 — Failure   | kidney_failure  |

---

## Project Structure

```
pharmacology-system/
├── docker-compose.yml          # Full-stack orchestration
├── .env.example                # Environment variable template
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── calculator.py           # Core formula logic (no framework deps)
│   ├── models.py               # Pydantic request/response models
│   ├── database.py             # asyncpg connection pool + audit schema
│   └── main.py                 # FastAPI application
│
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf              # Reverse-proxy config
│   └── index.html              # Single-page UI (dark mode, responsive)
│
├── validators/                 # Cross-language CI verification only
│   ├── java/   PharmacologyCalculator.java
│   ├── csharp/ PharmacologyCalculator.cs + .csproj
│   ├── r/      calculator.R
│   └── ruby/   calculator.rb
│
└── tests/
    ├── test_calculator.py      # Unit tests (pytest)
    └── test_consistency.py     # Polyglot consistency tests
```

---

## API Reference

### `POST /calculate`

```json
// Request
{
  "patient_id": "PT-00123",   // optional
  "age":        55,
  "weight":     70.0,
  "scr":        1.0,
  "sex":        "M"
}

// Response 200
{
  "crcl":   82.64,
  "interpretation": {
    "stage":       "Normal / High",
    "description": "Kidney function is normal or above normal.",
    "severity":    "normal"
  },
  "formula":   "Cockcroft-Gault",
  "timestamp": "2024-01-15T10:30:00.000000",
  "status":    "success"
}

// Response 400 (invalid input)
{
  "detail": "Age exceeds realistic human limits (must be < 120).",
  "status": "error"
}
```

### `GET /health`

```json
{
  "status":    "healthy",
  "database":  "ok",
  "timestamp": "2024-01-15T10:30:00.000000"
}
```

Full interactive docs available at `http://localhost:8000/docs`.

---

## Running Tests

### Unit tests (Python only — no extra tools needed)

```bash
cd backend
pip install fastapi uvicorn pydantic asyncpg pytest
pytest ../tests/test_calculator.py -v
```

### Polyglot consistency tests

Requires Java, .NET 8, R, and Ruby to be installed:

```bash
# Permissive mode — skips unavailable languages
python3 tests/test_consistency.py

# Strict mode — fails if any language tool is missing (for CI)
python3 tests/test_consistency.py --strict

# Via pytest
pytest tests/test_consistency.py -v
```

### Inside Docker (no local tooling needed)

```bash
docker-compose exec backend pytest /app/../tests/test_calculator.py -v
```

---

## Development (without Docker)

```bash
# Terminal 1 — start PostgreSQL
docker run -e POSTGRES_PASSWORD=changeme -e POSTGRES_DB=pharma_db \
           -e POSTGRES_USER=user -p 5432:5432 postgres:16-alpine

# Terminal 2 — start backend
cd backend
pip install -r requirements.txt
DATABASE_URL=postgresql://user:changeme@localhost:5432/pharma_db \
  uvicorn main:app --reload --port 8000

# Terminal 3 — serve frontend
cd frontend
python3 -m http.server 3000
# Note: /api/ proxy won't work this way; use http://localhost:8000/docs instead
```

---

## CI/CD Pipeline (example GitHub Actions)

```yaml
# .github/workflows/ci.yml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - uses: actions/setup-java@v4
        with: { java-version: '21', distribution: 'temurin' }
      - uses: actions/setup-dotnet@v4
        with: { dotnet-version: '8.0.x' }
      - run: sudo apt-get install -y r-base ruby
      - run: pip install -r backend/requirements.txt pytest
      - run: pytest tests/ -v
      # Polyglot gate — fails build on formula drift
      - run: python3 tests/test_consistency.py --strict

  docker:
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v4
      - run: docker-compose up --build -d
      - run: sleep 10 && curl -f http://localhost/api/health
      - run: docker-compose down
```

---

## Clinical Safety

1. **Input bounds** — the backend rejects values outside clinical reality (age ≥ 120, non-positive weights, zero creatinine) before any formula evaluation. Invalid requests return HTTP 400.

2. **Audit logging** — every calculation is appended to PostgreSQL with the full input set, result, severity, and UTC timestamp. The table is append-only.

3. **Stateless API** — no session state is held between requests, enabling horizontal scaling and eliminating patient data cross-contamination.

4. **Polyglot CI gate** — formula changes must produce consistent output across all five languages before merging. Any cross-language drift fails the build.

5. **UI disclaimer** — the frontend prominently displays: *"For educational and research purposes only. Do not use for clinical decision-making without qualified physician verification."*

---

## License

MIT — see LICENSE file.

> **Medical disclaimer:** This software is provided for educational and research purposes only. It does not constitute medical advice. Always consult a qualified healthcare professional for clinical decisions.
