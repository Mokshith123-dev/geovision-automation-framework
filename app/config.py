"""Application settings loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str = "GeoVision Automation Framework"
    # SQLite keeps the demo zero-setup. PostgreSQL example:
    # DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/geovision
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./geovision.db")
    max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))


def get_settings() -> Settings:
    return Settings()
