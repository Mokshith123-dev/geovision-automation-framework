![GeoVision Automation Framework](docs/images/banner.png)

# GeoVision Automation Framework

[![CI](https://github.com/Mokshith123-dev/geovision-automation-framework/actions/workflows/ci.yml/badge.svg)](https://github.com/Mokshith123-dev/geovision-automation-framework/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-4479A1?logo=mysql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-CI-2088FF?logo=githubactions&logoColor=white)
![Tests](https://img.shields.io/badge/tests-53%20passing-brightgreen)

A Python geospatial automation-testing project: validate GeoJSON/KML
datasets, check map-related REST API payloads, compare map-tile/screenshot
images, and run a stored pass/fail test suite — all behind a FastAPI
backend. It is the main project in a portfolio monorepo that also contains
Excel-to-MySQL validation automation, a bank fraud / debit-card validation
service, an AI document-assistant learning demo, and a Node.js/Express
gateway.

> **Honest scope:** This is an original portfolio project built with sample
> data (public Hyderabad landmark coordinates) to demonstrate the skills
> behind geographical-domain automation testing. It does **not** use Google
> Earth APIs, and it contains no employer code, data, or screenshots.

## Highlights

| Result | Detail |
|---|---|
| ✅ **53 tests passing** | GeoVision 26 · Excel-MySQL 10 · Bank fraud 10 · AI assistant 5 · Express gateway 2 |
| 🗺️ **27/27 sample checks passed** | GeoVision sample suite: GeoJSON, KML, map-config, image-compare, distance/route/duplicate checks |
| 📍 **Interactive map dashboard** | Placemark map, pass-rate donut, run trend, validation panel and distance table at `/` |
| ⬇️ **Downloadable reports** | Per-run HTML and JSON report export endpoints |
| 🟢 **CI green** | GitHub Actions runs all Python + Node test suites on every push |
| 🐳 **Docker ready** | `docker compose up --build` runs the API with PostgreSQL |
| 📊 **Output reports** | Dashboard and validation/fraud report screenshots below (sample data) |

## Projects in this repository

| # | Project | What it does | Stack |
|---|---|---|---|
| 1 | **[GeoVision Automation Framework](.)** | Geospatial automation testing: GeoJSON/KML validation, map API checks, tile image comparison, OCR, stored test runs | Python, FastAPI, PostgreSQL/SQLite, Pillow |
| 2 | **[Excel-to-MySQL Data Validation Automation](excel-mysql-validation/)** | Reads Excel/CSV, validates rows against the database, uploads only valid rows with a row-level report | Pandas, openpyxl, FastAPI + Flask, MySQL/SQLite |
| 3 | **[Bank Fraud & Debit Card Validation Service](bank-fraud-validation/)** | Missing debit-card detail checks, explainable fraud scoring, ML anomaly score, queue/DLQ/idempotency, ledger integrity | Django + DRF, scikit-learn |
| 4 | **[AI Document Assistant](ai-assistant/)** *(learning demo)* | RAG-style Q&A over project docs with embeddings and vector search, answers with sources | TF-IDF embeddings, FastAPI |
| 5 | **[Express Gateway](gateway/)** | API gateway + notification queue in front of the services | Node.js, Express |

## Screenshots (sample data)

### GeoVision test-run dashboard
![GeoVision test-run dashboard](docs/images/dashboard.png)

### Architecture
![Architecture](docs/images/architecture.png)

### Excel-to-MySQL validation report
![Excel validation report](excel-mysql-validation/docs/images/validation-report.png)

### Bank fraud check report
![Bank fraud report](bank-fraud-validation/docs/images/fraud-report.png)

### AI document assistant (learning demo)
![AI assistant](ai-assistant/docs/images/ai-assistant.png)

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
- **Geospatial analytics** — Haversine placemark distances, LineString
  route length, duplicate placemark/coordinate detection, layer
  completeness, and coordinate-precision checks.
- **Interactive dashboard** — `GET /` serves a self-contained HTML/SVG
  dashboard: Hyderabad placemark map, pass-rate donut, run-trend chart,
  validation results, distance table, and one-click run/seed actions.
- **Test-run engine** — `POST /runs` executes the sample suite
  (27 checks), stores the run in SQLite (demo) or PostgreSQL, and serves
  run history and pass-rate stats (with trend) over REST.
- **Report export & demo seed** — downloadable HTML/JSON report per run,
  plus `POST /demo/seed` to create demo history by really executing the suite.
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

Open http://localhost:8000 for the interactive map dashboard and http://localhost:8000/docs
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
| GET | `/sample/landmarks` | Placemarks, distances, routes, validation |
| POST | `/distance` | Haversine distance between two positions |
| POST | `/demo/seed` | Seed demo runs by executing the suite |
| GET | `/runs/{id}/report.html` | Downloadable HTML test report |
| GET | `/runs/{id}/report.json` | Downloadable JSON test report |
| GET | `/stats` | Totals, pass rate, average and trend |

## Project structure

```
app/
  main.py                  FastAPI app factory and routes
  dashboard.py             Interactive HTML/SVG dashboard (map, charts)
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
    geo_math.py            Haversine distance, route length, duplicates, precision
    report.py              Downloadable HTML test report
samples/                   Sample GeoJSON/KML datasets and tile images
tests/                     pytest unit + API tests
excel-mysql-validation/    Second module (below)
docs/images/               Banner, architecture + report images (sample data)
Dockerfile, docker-compose.yml, .github/workflows/ci.yml
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests                                  # GeoVision: 26 tests
cd excel-mysql-validation && python -m pytest -q tests     # 10 tests
cd ../bank-fraud-validation && python -m pytest -q tests   # 10 tests
cd ../ai-assistant && python -m pytest -q tests            # 5 tests
cd ../gateway && npm test                                  # 2 tests
```

**Total: 53 tests passing**, also run in GitHub Actions CI on every push.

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

## Tech stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI, Django + DRF, Flask, Node.js, Express, REST APIs, microservices |
| Data | PostgreSQL, MySQL, SQLite, SQLAlchemy, Pandas, NumPy, openpyxl |
| Geospatial | GeoJSON, KML, bounding boxes, placemarks, layers, map tiles |
| AI / ML | scikit-learn, TF-IDF embeddings, vector search, NLP, OCR (pytesseract), computer vision (Pillow) |
| Engineering | Docker, docker-compose, GitHub Actions CI, pytest, node:test, `.env` configuration |
| Cloud (documented) | AWS ECS / RDS / S3 / CloudWatch deployment mapping in [`docs/AWS_DEPLOYMENT.md`](docs/AWS_DEPLOYMENT.md) |

## Author

**Venumadhavi Jarugulla** — Python Backend Developer, Hyderabad, India

- 💼 LinkedIn: [linkedin.com/in/venumadhavi-jarugulla-442001447](https://www.linkedin.com/in/venumadhavi-jarugulla-442001447/)
- 🐙 GitHub: [github.com/Mokshith123-dev](https://github.com/Mokshith123-dev)
- 🛠️ Skills: Django, Flask, FastAPI, REST APIs, PostgreSQL/MySQL, AWS, microservices, AI/ML automation (NLP, OCR, computer vision)

> Portfolio project with sample data only — no employer code or data.

