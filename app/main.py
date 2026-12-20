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
from fastapi.responses import HTMLResponse, JSONResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .database import Base, make_engine, make_session_factory
from .models import TestRun
from .dashboard import render_dashboard
from .schemas import (
    DistanceOut,
    DistanceRequest,
    HealthOut,
    ImageCompareResult,
    RunRequest,
    StatsOut,
    TestRunOut,
    TestRunSummary,
    ValidationReport,
)
from .services.api_checks import SAMPLE_MAP_CONFIG, validate_map_config
from .services.geo_math import haversine_km
from .services.geojson_validator import validate_geojson
from .services.report import render_run_report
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

    def _landmarks() -> dict:
        data = json.loads((SAMPLES_DIR / "hyderabad_landmarks.geojson").read_text(encoding="utf-8"))
        report = validate_geojson(data)
        routes = []
        for feature in data.get("features", []):
            geom = feature.get("geometry") or {}
            if geom.get("type") == "LineString":
                routes.append({"name": (feature.get("properties") or {}).get("name"),
                               "coordinates": geom.get("coordinates")})
        summary = dict(report["summary"])
        summary["routes_with_coordinates"] = routes
        return {"validation": report, "summary": summary}

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def dashboard(db: Session = Depends(get_db)) -> str:
        runs = db.scalars(select(TestRun).order_by(TestRun.created_at.desc()).limit(10)).all()
        data = _landmarks()
        return render_dashboard(settings.app_name, runs, data["summary"], data["validation"])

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

    @app.get("/sample/landmarks", tags=["samples"])
    def sample_landmarks() -> dict:
        """Sample Hyderabad placemarks with distances, routes and validation."""
        data = _landmarks()
        return {"placemarks": data["summary"]["named_points"],
                "distances_km": data["summary"]["distances_km"],
                "routes": data["summary"]["routes"],
                "bbox": data["summary"]["bbox"],
                "validation": data["validation"]}

    @app.post("/distance", response_model=DistanceOut, tags=["validation"])
    def distance(request: DistanceRequest) -> DistanceOut:
        """Haversine distance between two [longitude, latitude] positions."""
        for coords in (request.from_coordinates, request.to_coordinates):
            if not (-180 <= coords[0] <= 180 and -90 <= coords[1] <= 90):
                raise HTTPException(status_code=422, detail="Coordinates out of range.")
        return DistanceOut(distance_km=round(
            haversine_km(request.from_coordinates, request.to_coordinates), 3))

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

    def _execute_and_store(name: str, db: Session) -> TestRun:
        results = run_sample_suite()
        passed = sum(1 for r in results if r["passed"])
        run = TestRun(
            name=name,
            status="passed" if passed == len(results) else "failed",
            total=len(results), passed=passed, failed=len(results) - passed,
        )
        run.results = results
        db.add(run)
        db.commit()
        db.refresh(run)
        return run

    @app.post("/runs", response_model=TestRunOut, status_code=201, tags=["runs"])
    def create_run(request: RunRequest = Body(default=RunRequest()),
                   db: Session = Depends(get_db)) -> TestRunOut:
        return _run_out(_execute_and_store(request.name, db))

    @app.post("/demo/seed", status_code=201, tags=["runs"])
    def seed_demo_runs(count: int = Query(default=5, ge=1, le=10),
                       db: Session = Depends(get_db)) -> dict:
        """Seed demo history by actually executing the sample suite `count` times."""
        runs = [_execute_and_store(f"Demo seed run {i + 1}", db) for i in range(count)]
        return {"seeded_runs": len(runs),
                "run_ids": [r.id for r in runs],
                "checks_per_run": runs[0].total if runs else 0,
                "note": "Each seeded run really executed the sample suite."}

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

    @app.get("/runs/{run_id}/report.html", tags=["runs"])
    def run_report_html(run_id: str, db: Session = Depends(get_db)) -> Response:
        run = db.get(TestRun, run_id)
        if run is None:
            raise HTTPException(status_code=404, detail="Test run not found.")
        return Response(content=render_run_report(run), media_type="text/html",
                        headers={"Content-Disposition":
                                 f'attachment; filename="geovision-report-{run.id}.html"'})

    @app.get("/runs/{run_id}/report.json", tags=["runs"])
    def run_report_json(run_id: str, db: Session = Depends(get_db)) -> JSONResponse:
        run = db.get(TestRun, run_id)
        if run is None:
            raise HTTPException(status_code=404, detail="Test run not found.")
        payload = _run_out(run).model_dump(mode="json")
        payload["pass_rate_percent"] = round(100 * run.passed / run.total, 2) if run.total else 0.0
        return JSONResponse(content=payload,
                            headers={"Content-Disposition":
                                     f'attachment; filename="geovision-report-{run.id}.json"'})

    @app.get("/stats", response_model=StatsOut, tags=["system"])
    def stats(db: Session = Depends(get_db)) -> StatsOut:
        runs = db.scalars(select(TestRun).order_by(TestRun.created_at.desc())).all()
        total_checks = sum(r.total for r in runs)
        passed_checks = sum(r.passed for r in runs)
        trend = [{
            "run_id": r.id, "name": r.name, "status": r.status,
            "passed": r.passed, "total": r.total,
            "pass_rate_percent": round(100.0 * r.passed / r.total, 2) if r.total else 0.0,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        } for r in reversed(runs[:10])]
        return StatsOut(
            total_runs=len(runs),
            passed_runs=sum(1 for r in runs if r.status == "passed"),
            failed_runs=sum(1 for r in runs if r.status == "failed"),
            total_checks=total_checks,
            passed_checks=passed_checks,
            pass_rate_percent=round(100.0 * passed_checks / total_checks, 2) if total_checks else 0.0,
            average_checks_per_run=round(total_checks / len(runs), 2) if runs else 0.0,
            last_run_at=runs[0].created_at if runs else None,
            trend=trend,
        )

    return app


app = create_app()
