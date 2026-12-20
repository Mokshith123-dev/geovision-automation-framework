"""GeoVision Automation Framework — FastAPI application.

A geospatial automation-testing backend: validate GeoJSON/KML datasets
(coordinates, bounding boxes, placemarks, layers), check map-related REST
API payloads, compare map-tile/screenshot images, and execute a sample
test suite whose pass/fail runs are stored and reported over REST.

All bundled data is original sample data with public coordinates. This
project does not use Google Earth APIs or any employer code or data.
"""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Body, Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .database import Base, make_engine, make_session_factory
from .models import TestRun
from .schemas import (
    HealthOut,
    ImageCompareResult,
    RunRequest,
    StatsOut,
    TestRunOut,
    TestRunSummary,
    ValidationReport,
)
from .services.api_checks import SAMPLE_MAP_CONFIG, validate_map_config
from .services.geojson_validator import validate_geojson
from .services.image_compare import compare_images, extract_image_text
from .services.kml_validator import validate_kml
from .services.runner import SAMPLES_DIR, run_sample_suite

VERSION = "1.0.0"


def _run_out(run: TestRun) -> TestRunOut:
    return TestRunOut(
        id=run.id, name=run.name, status=run.status, total=run.total,
        passed=run.passed, failed=run.failed, results=run.results,
        created_at=run.created_at,
    )


def _run_summary(run: TestRun) -> TestRunSummary:
    return TestRunSummary(
        id=run.id, name=run.name, status=run.status, total=run.total,
        passed=run.passed, failed=run.failed, created_at=run.created_at,
    )


def create_app(database_url: str | None = None, settings: Settings | None = None) -> FastAPI:
    """Application factory — tests pass a temporary database URL."""
    settings = settings or get_settings()
    engine = make_engine(database_url or settings.database_url)
    session_factory = make_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        Base.metadata.create_all(bind=engine)
        yield

    app = FastAPI(
        title=settings.app_name,
        version=VERSION,
        description=(
            "Geospatial automation testing: GeoJSON/KML validation, map API "
            "payload checks, tile image comparison, and stored test runs."
        ),
        lifespan=lifespan,
    )
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.settings = settings

    def get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def dashboard(db: Session = Depends(get_db)) -> str:
        runs = db.scalars(select(TestRun).order_by(TestRun.created_at.desc()).limit(10)).all()
        total_checks = sum(r.total for r in runs)
        passed_checks = sum(r.passed for r in runs)
        rows = "".join(
            f"<tr><td>{r.name}</td><td><span class='badge {r.status}'>{r.status}</span></td>"
            f"<td>{r.passed}/{r.total} checks passed</td>"
            f"<td>{r.created_at.strftime('%Y-%m-%d %H:%M UTC') if r.created_at else ''}</td></tr>"
            for r in runs
        ) or "<tr><td colspan='4'>No runs yet — POST to /runs to execute the sample suite.</td></tr>"
        return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{settings.app_name}</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:880px;padding:0 1rem;color:#17202a}}
h1{{margin-bottom:.25rem}} .sub{{color:#5d6d7e;margin-top:0}}
.cards{{display:flex;gap:.75rem;flex-wrap:wrap;margin:1.25rem 0}}
.card{{background:#eaf4ec;border:1px solid #c8e2cd;border-radius:12px;padding:.9rem 1.2rem;text-align:center;min-width:110px}}
.num{{font-size:1.7rem;font-weight:700;color:#1e6b34}}
table{{width:100%;border-collapse:collapse}} th,td{{text-align:left;padding:.55rem .6rem;border-bottom:1px solid #e5e8e8}}
.badge{{color:#fff;border-radius:999px;padding:.15rem .6rem;font-size:.85rem}}
.badge.passed{{background:#1e6b34}} .badge.failed{{background:#b03a2e}}
code{{background:#f4f6f7;padding:.1rem .35rem;border-radius:6px}}
</style></head><body>
<h1>{settings.app_name}</h1>
<p class="sub">Geospatial automation testing with sample data: GeoJSON/KML validation,
map API checks, tile image comparison. API docs at <a href="/docs">/docs</a>.</p>
<div class="cards">
<div class="card"><div class="num">{len(runs)}</div><div>recent runs</div></div>
<div class="card"><div class="num">{passed_checks}/{total_checks}</div><div>checks passed</div></div>
</div>
<h2>Recent test runs</h2>
<table><tr><th>Run</th><th>Status</th><th>Result</th><th>When</th></tr>{rows}</table>
<p>Try it: <code>curl -X POST http://localhost:8000/runs -H "Content-Type: application/json" -d '{{}}'</code></p>
</body></html>"""

    @app.get("/health", response_model=HealthOut, tags=["system"])
    def health() -> HealthOut:
        return HealthOut(status="ok", app=settings.app_name, version=VERSION)

    @app.get("/sample/map-config", tags=["samples"])
    def sample_map_config() -> dict:
        """Sample map-config payload (the local endpoint the API check validates)."""
        return SAMPLE_MAP_CONFIG

    @app.get("/sample/datasets", tags=["samples"])
    def sample_datasets() -> dict:
        return {
            "datasets": sorted(p.name for p in SAMPLES_DIR.iterdir() if p.is_file()),
            "note": "Original sample data with public coordinates.",
        }

    @app.post("/validate/geojson", response_model=ValidationReport, tags=["validation"])
    def validate_geojson_endpoint(payload: Any = Body(...)) -> ValidationReport:
        return ValidationReport(**validate_geojson(payload))

    @app.post("/validate/kml", response_model=ValidationReport, tags=["validation"])
    async def validate_kml_endpoint(file: UploadFile = File(...)) -> ValidationReport:
        data = await file.read()
        if not data:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        if len(data) > settings.max_upload_bytes:
            raise HTTPException(status_code=413, detail="File exceeds the upload size limit.")
        return ValidationReport(**validate_kml(data.decode("utf-8", errors="ignore")))

    @app.post("/validate/map-config", response_model=ValidationReport, tags=["validation"])
    def validate_map_config_endpoint(payload: Any = Body(...)) -> ValidationReport:
        return ValidationReport(**validate_map_config(payload))

    @app.post("/compare-images", response_model=ImageCompareResult, tags=["validation"])
    async def compare_images_endpoint(
        baseline: UploadFile = File(...),
        candidate: UploadFile = File(...),
        threshold_percent: float = Query(default=95.0, ge=0, le=100),
    ) -> ImageCompareResult:
        base_data, cand_data = await baseline.read(), await candidate.read()
        if not base_data or not cand_data:
            raise HTTPException(status_code=400, detail="Both images are required.")
        try:
            result = compare_images(base_data, cand_data, threshold_percent)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Could not read images: {exc}") from exc
        return ImageCompareResult(**result)

    @app.post("/ocr", tags=["validation"])
    async def ocr_endpoint(file: UploadFile = File(...)) -> dict:
        """Optional OCR of map labels; reports cleanly when Tesseract is absent."""
        data = await file.read()
        if not data:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        text, method = extract_image_text(data)
        return {"text": text, "method": method}

    @app.post("/runs", response_model=TestRunOut, status_code=201, tags=["runs"])
    def create_run(request: RunRequest = Body(default=RunRequest()),
                   db: Session = Depends(get_db)) -> TestRunOut:
        results = run_sample_suite()
        passed = sum(1 for r in results if r["passed"])
        run = TestRun(
            name=request.name,
            status="passed" if passed == len(results) else "failed",
            total=len(results),
            passed=passed,
            failed=len(results) - passed,
        )
        run.results = results
        db.add(run)
        db.commit()
        db.refresh(run)
        return _run_out(run)

    @app.get("/runs", response_model=list[TestRunSummary], tags=["runs"])
    def list_runs(limit: int = Query(default=50, ge=1, le=200),
                  db: Session = Depends(get_db)) -> list[TestRunSummary]:
        runs = db.scalars(
            select(TestRun).order_by(TestRun.created_at.desc()).limit(limit)
        ).all()
        return [_run_summary(r) for r in runs]

    @app.get("/runs/{run_id}", response_model=TestRunOut, tags=["runs"])
    def get_run(run_id: str, db: Session = Depends(get_db)) -> TestRunOut:
        run = db.get(TestRun, run_id)
        if run is None:
            raise HTTPException(status_code=404, detail="Test run not found.")
        return _run_out(run)

    @app.get("/stats", response_model=StatsOut, tags=["system"])
    def stats(db: Session = Depends(get_db)) -> StatsOut:
        runs = db.scalars(select(TestRun)).all()
        total_checks = sum(r.total for r in runs)
        passed_checks = sum(r.passed for r in runs)
        return StatsOut(
            total_runs=len(runs),
            passed_runs=sum(1 for r in runs if r.status == "passed"),
            failed_runs=sum(1 for r in runs if r.status == "failed"),
            total_checks=total_checks,
            passed_checks=passed_checks,
            pass_rate_percent=round(100.0 * passed_checks / total_checks, 2) if total_checks else 0.0,
        )

    return app


app = create_app()
