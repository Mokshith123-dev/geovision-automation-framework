# Showcase text — copy-ready

Two original portfolio projects in one repository. Both use sample data
only; neither contains employer code or data, and neither claims to use
Google Earth APIs.

---

## 1. GeoVision Automation Framework (main project)

### Resume project bullets

**GeoVision Automation Framework** — Python, FastAPI, SQLAlchemy, Pillow,
PostgreSQL/SQLite, Docker, GitHub Actions
- Built a geospatial automation-testing backend that validates GeoJSON/KML
  datasets — coordinate ranges, bounding boxes, placemarks and layers —
  with named pass/fail checks and stored test-run reports.
- Implemented map-tile/screenshot image comparison (pixel similarity with
  Pillow, optional OCR) for visual-regression style checks, and validation
  of map-related REST API payloads (centre, zoom, layers, tile templates).
- Exposed REST APIs for validation, test runs and pass-rate stats;
  containerised with Docker/docker-compose (PostgreSQL) and covered by
  pytest unit/API tests running in GitHub Actions CI.

### LinkedIn project description

GeoVision Automation Framework — a Python/FastAPI portfolio project for
geospatial automation testing, inspired by my geographical-domain
automation testing experience. It validates GeoJSON/KML datasets
(coordinates, bounding boxes, placemarks, layers), checks map API payloads,
compares map-tile images for visual changes, and stores pass/fail test runs
in PostgreSQL/SQLite with REST reporting. Built with sample data only;
Docker, pytest and GitHub Actions CI included.

### Naukri project description

GeoVision Automation Framework (Python, FastAPI, PostgreSQL, Docker):
geospatial automation testing backend validating GeoJSON/KML data,
map API responses and tile images, with stored test-run reports and CI.

### 30-second spoken explanation (recruiter calls)

"In my Virtusa role I worked in the geographical domain, on Google Earth
automation testing, so I built a portfolio project in the same area called
GeoVision. It is a Python and FastAPI framework that validates geospatial
data — GeoJSON and KML files, coordinates, bounding boxes, placemarks and
layers — checks map API responses, and compares map-tile images to detect
visual changes. Every check gives a pass or fail with a reason, runs are
stored in the database, and I have Docker, tests and CI for it. It uses
only sample data, so I can show the full code on GitHub."

---

## 2. Excel-to-MySQL Data Validation Automation (smaller module)

### Resume project bullets

**Excel-to-MySQL Data Validation Automation** — Python, Pandas, openpyxl,
SQLAlchemy, FastAPI
- Automated the spreadsheet-to-database workflow: read Excel/CSV sheets,
  validate rows against the database (duplicates, missing fields, data
  types/formats, values already present), and upload only validated rows
  with a row-level error report.
- Provided both a CLI and FastAPI endpoints over one validation module;
  SQLite for demo, MySQL via `DATABASE_URL`, with pytest coverage.

### LinkedIn project description

Excel-to-MySQL Data Validation Automation — a small Python module based on
data-operations work from my SIDGS DIGISOL role, where ticket data from
Excel sheets had to be validated against MySQL before upload. It reads
Excel/CSV with Pandas, checks duplicates, missing fields, formats and
existing records, reports invalid rows with reasons, and uploads only valid
rows. CLI + FastAPI, sample data only.

### Naukri project description

Excel-to-MySQL Validation Automation (Python, Pandas, MySQL): validates
Excel/CSV rows against the database and uploads only valid rows, with a
row-level validation report.

### 30-second spoken explanation (recruiter calls)

"At SIDGS DIGISOL, one part of my work was tickets where data from an Excel
sheet had to be added to MySQL. I had to check the sheet, validate it
against the existing MySQL data, and only then upload it. I made a small
automation demo of that: Pandas reads the Excel or CSV file, it checks
duplicates, missing fields, formats and rows already in the database, gives
a report with reasons for invalid rows, and uploads only the valid rows.
There is a command-line version and a FastAPI version, with sample data."

---

## Publishing checklist (needs Venumadhavi's decision)

- GitHub username and repository name (suggested: `geovision-automation-framework`)
- Whether to publish as one repo (both projects, as structured now) — recommended
- After publishing, add the GitHub URL to resume/LinkedIn/Naukri project sections

---

## 3. Bank Fraud & Debit Card Validation Service

### Resume project bullets

**Bank Fraud & Debit Card Validation Service** — Python, Django, Django
REST Framework, scikit-learn, PostgreSQL/MySQL
- Built a fraud-checking service validating transactions for missing debit
  card details, invalid formats and duplicates, with explainable
  rules-based fraud scoring (amount, velocity, hour, country, device) and
  an optional scikit-learn IsolationForest anomaly score.
- Demonstrated async processing patterns — queue with retries, dead-letter
  queue and idempotency keys — and wallet/ledger integrity checks
  (double-entry balance, hash-chain tamper detection), with pytest coverage.

### LinkedIn / Naukri description

Bank Fraud & Debit Card Validation Service (Django REST, scikit-learn):
validates transactions for missing debit card details and fraud signals,
with queue/DLQ/idempotency and ledger integrity checks. Sample data only.

### 30-second spoken explanation

"At ADP I worked on bank fraud checking, like records with missing debit
card details. I built a demo service in Django REST that validates
transactions — missing card details, invalid formats, duplicates — and
scores fraud risk with clear rules, like high amount, many transactions in
one hour, unusual time or different country, plus a small machine-learning
anomaly model. It also shows queue, dead-letter queue and idempotency, and
ledger balance checking. Sample data only, so I can show the code."

---

## 4. AI Document Assistant (learning demo) + Express gateway

- **AI assistant:** TF-IDF embeddings + vector search Q&A over the project
  docs — the retrieval half of RAG, running locally with no API key.
  GenAI/LLM/RAG/LangChain are my learning focus; this demonstrates the
  concepts honestly, not production GenAI experience.
- **Express gateway:** Node.js/Express API gateway with a notification
  queue in front of the Python services, with node:test coverage.

### Spoken explanation (AI learning)

"Generative AI is my current learning focus. I built a small RAG-style
demo: documents are split into chunks, embedded with TF-IDF, and searched
by vector similarity, so answers come from retrieved sources. The next
step is connecting an LLM through LangChain to rephrase the retrieved
context. I am learning this area and can explain the architecture."

## Skills coverage

Full matrix in the repo README: every resume skill mapped to the module
demonstrating it, with AI learning skills separated from production
experience skills. ClickHouse is an optional docker-compose profile and
AWS (ECS/S3/RDS/CloudWatch) is documented deployment mapping — neither is
claimed as deployed.
