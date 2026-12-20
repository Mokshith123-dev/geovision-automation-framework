"""Pydantic request/response schemas (the public API contract)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class CheckResult(BaseModel):
    name: str
    passed: bool
    detail: str = ""


class ValidationReport(BaseModel):
    valid: bool
    checks: list[CheckResult]
    summary: dict[str, Any] = Field(default_factory=dict)


class ImageCompareResult(BaseModel):
    same_size: bool
    similarity_percent: float
    mean_absolute_difference: float
    passed: bool
    threshold_percent: float


class RunRequest(BaseModel):
    name: str = "Sample geospatial suite"


class TestRunOut(BaseModel):
    id: str
    name: str
    status: str
    total: int
    passed: int
    failed: int
    results: list[CheckResult]
    created_at: datetime


class TestRunSummary(BaseModel):
    id: str
    name: str
    status: str
    total: int
    passed: int
    failed: int
    created_at: datetime


class StatsOut(BaseModel):
    total_runs: int
    passed_runs: int
    failed_runs: int
    total_checks: int
    passed_checks: int
    pass_rate_percent: float
    average_checks_per_run: float = 0.0
    last_run_at: datetime | None = None
    trend: list[dict[str, Any]] = Field(default_factory=list)


class DistanceRequest(BaseModel):
    from_coordinates: list[float] = Field(..., min_length=2, max_length=2)
    to_coordinates: list[float] = Field(..., min_length=2, max_length=2)


class DistanceOut(BaseModel):
    distance_km: float
    method: str = "haversine"


class HealthOut(BaseModel):
    status: str
    app: str
    version: str
