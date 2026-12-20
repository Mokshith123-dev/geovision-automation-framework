# GeoVision Automation Framework

A Python geospatial automation-testing project: validate GeoJSON/KML
datasets, check map-related REST API payloads, compare map-tile/screenshot
images, and run a stored pass/fail test suite — all behind a FastAPI
backend.

> **Honest scope:** This is an original portfolio project built with sample
> data (public Hyderabad landmark coordinates) to demonstrate the skills
> behind geographical-domain automation testing. It does **not** use Google
> Earth APIs, and it contains no employer code, data, or screenshots.

![Architecture](docs/images/architecture.png)

![Test-run report (sample data)](docs/images/dashboard.png)

## What it does

- **GeoJSON validation** — structure, geometry types, coordinate ranges
  (longitude −180…180, latitude −90…90), computed vs declared bounding box,
  named placemarks, and layers.
- **KML validation** — well-formed XML, placemarks, and
  `longitude,latitude` coordinate parsing/range checks.
- **Map API payload checks** — centre/zoom ranges, unique layer ids, and
  tile URL template placeholders (`{z}/{x}/{y}`), validated against a
  sample local endpoint (`GET /sample/map-config`).
- **Tile/screenshot comparison** — pixel-level similarity percentage with
  Pillow (visual-regression basics), plus optional OCR of map labels via
  pytesseract/Tesseract when available, with a clean fallback.
- **Test-run engine** — `POST /runs` executes the sample suite
  (22 checks), stores the run in SQLite (demo) or PostgreSQL, and serves
  run history and pass-rate stats over REST.
- **Second module:** [`excel-mysql-validation/`](excel-mysql-validation/) —
  Excel-to-MySQL Data Validation Automation (see below).

## What this demonstrates

- Python backend development with **FastAPI**, Pydantic schemas, and
  SQLAlchemy (SQLite default, PostgreSQL via `DATABASE_URL`).
- **Automation testing** design: small, named, explainable checks with
  pass/fail reports instead of one opaque boolean.
- **Geographical domain** knowledge: GeoJSON/KML formats, coordinate
  systems and ranges, bounding boxes, placemarks, layers, map tiles.
- **Computer-vision basics**: image difference/similarity for visual
  regression, optional OCR.
- Engineering hygiene: modular services, unit + API tests, Docker,
  docker-compose with PostgreSQL, GitHub Actions CI, `.env.example`.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000 for the dashboard and http://localhost:8000/docs
for interactive API docs.

### Docker (API + PostgreSQL)

```bash
docker compose up --build
```

## API examples

```bash
# Health
curl http://localhost:8000/health

# Validate a GeoJSON dataset
curl -X POST http://localhost:8000/validate/geojson \
  -H "Content-Type: application/json" \
  --data-binary @samples/hyderabad_landmarks.geojson

# Validate a KML file
curl -X POST http://localhost:8000/validate/kml \
  -F "file=@samples/hyderabad_landmarks.kml"

# Compare two map-tile images
curl -X POST http://localhost:8000/compare-images \
  -F "baseline=@samples/sample_tile_baseline.png" \
  -F "candidate=@samples/sample_tile_changed.png"

# Run the sample test suite and store the result
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" -d '{"name": "Sample geospatial suite"}'

# Run history and stats
curl http://localhost:8000/runs
curl http://localhost:8000/stats
```

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Dashboard (recent runs) |
| GET | `/health` | Health check |
| GET | `/sample/map-config` | Sample map-config payload |
| GET | `/sample/datasets` | List bundled sample datasets |
| POST | `/validate/geojson` | Validate a GeoJSON body |
| POST | `/validate/kml` | Validate an uploaded KML file |
| POST | `/validate/map-config` | Validate a map-config payload |
| POST | `/compare-images` | Similarity of two tile/screenshot images |
| POST | `/ocr` | Optional OCR of map labels |
| POST | `/runs` | Execute sample suite, store run |
| GET | `/runs`, `/runs/{id}` | Run history / detail |
| GET | `/stats` | Totals and pass rate |

## Project structure

```
app/
  main.py                  FastAPI app factory, routes, dashboard
  config.py                Environment-based settings
  database.py              SQLAlchemy engine/session (SQLite/PostgreSQL)
  models.py                TestRun model
  schemas.py               Pydantic API schemas
  services/
    geojson_validator.py   GeoJSON checks (coords, bbox, placemarks, layers)
    kml_validator.py       KML placemark/coordinate checks
    api_checks.py          Map-config payload checks + sample payload
    image_compare.py       Pillow similarity + optional OCR
    runner.py              Sample-suite execution engine
samples/                   Sample GeoJSON/KML datasets and tile images
tests/                     pytest unit + API tests
excel-mysql-validation/    Second module (below)
docs/images/               Architecture + report images (sample data)
Dockerfile, docker-compose.yml, .github/workflows/ci.yml
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests
cd excel-mysql-validation && python -m pytest -q tests
```

## Second module: Excel-to-MySQL Data Validation Automation

[`excel-mysql-validation/`](excel-mysql-validation/) is a smaller companion
project in the same repository: it reads an Excel/CSV sheet with
Pandas/openpyxl, validates rows against a database (SQLite demo, MySQL via
`DATABASE_URL`) — duplicates, missing fields, data types/formats, values
already present — produces a validation report, and uploads only validated
rows. It has its own README, CLI, FastAPI endpoints, samples, and tests.

## Portfolio monorepo modules

| Module | Based on | Stack |
|---|---|---|
| GeoVision Automation Framework (root) | Virtusa — geographical domain, Google Earth automation testing | FastAPI, GeoJSON/KML, Pillow image compare/OCR, PostgreSQL/SQLite |
| [`excel-mysql-validation/`](excel-mysql-validation/) | SIDGS DIGISOL — Excel sheet validation against MySQL before upload | Pandas, openpyxl, SQLAlchemy, FastAPI + Flask, MySQL/SQLite |
| [`bank-fraud-validation/`](bank-fraud-validation/) | ADP — bank fraud checking, missing debit card details | Django + DRF, rules + scikit-learn, queue/DLQ/idempotency, ledger checks |
| [`ai-assistant/`](ai-assistant/) | AI learning focus (GenAI/LLM/RAG) | TF-IDF embeddings, vector search, FastAPI — learning demo |
| [`gateway/`](gateway/) | Node.js/Express experience | Express API gateway + notification queue |

## Skills coverage matrix

Production-experience skills (from resume) and where each is demonstrated:

| Skill | Demonstrated in |
|---|---|
| Python | All modules |
| Django, Django REST APIs | `bank-fraud-validation/` (Django + DRF endpoints) |
| Flask | `excel-mysql-validation/excel_validation/flask_app.py` |
| FastAPI | GeoVision root app, Excel validation API, AI assistant API |
| Node.js, Express.js | `gateway/` (API gateway + notifications, node:test) |
| RESTful APIs, microservices | Five services with separate APIs; gateway in front |
| SQL, MySQL | Excel validation (MySQL via `DATABASE_URL`, SQLite demo) |
| PostgreSQL, AWS RDS | GeoVision `DATABASE_URL` + docker-compose PostgreSQL; RDS mapping in `docs/AWS_DEPLOYMENT.md` |
| ClickHouse | Optional docker-compose analytics profile (config/demo only) |
| Pandas, NumPy, data ingestion | Excel validation (Pandas/openpyxl); NumPy in fraud ML + image work |
| Async/event-driven, message queues, DLQ, idempotency | `bank-fraud-validation/fraud/queueing.py` (in-memory demo, labelled) |
| Wallet & ledger, transaction integrity | `bank-fraud-validation/fraud/ledger.py` (balance + hash chain) |
| AWS ECS/S3/CloudWatch | Documented mapping in `docs/AWS_DEPLOYMENT.md` (not deployed) |
| Git, CI/CD, GitHub Actions | `.github/workflows/ci.yml` runs all Python + Node tests |
| Debugging, testing, performance | pytest suites per module; explainable check reports |
| Machine learning | Fraud IsolationForest (scikit-learn), TF-IDF retrieval |
| NLP | TF-IDF text retrieval in `ai-assistant/` |
| Computer vision, image recognition, shape detection | Tile image comparison + colour-region shape detection (`app/services/image_compare.py`) |
| OCR | Optional pytesseract/Tesseract endpoint with clean fallback |

AI learning demo (learning focus, **not** production experience):

| Learning skill | Demonstrated in |
|---|---|
| Generative AI, LLMs, prompt engineering | `ai-assistant/` design + optional OpenAI integration point (env var) |
| RAG, embeddings, vector databases | TF-IDF embeddings + in-memory vector search with sources |
| LangChain | Documented integration point in `ai-assistant/` (not required to run) |
