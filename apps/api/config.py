"""
API and system configuration loaded from environment variables.
"""

import os
from pathlib import Path
from pydantic import BaseModel


class Settings(BaseModel):
    # App
    app_name: str = "GridGuardian API"
    app_version: str = "0.1.0"
    environment: str = os.getenv("GRIDGUARDIAN_ENV", "development")
    debug: bool = os.getenv("API_DEBUG", "true").lower() == "true"
    host: str = os.getenv("API_HOST", "127.0.0.1")
    port: int = int(os.getenv("API_PORT", "8000"))

    # Project directories
    base_dir: Path = Path(__file__).resolve().parent.parent.parent
    data_raw_dir: Path = base_dir / os.getenv("DATA_RAW_DIR", "data/raw")
    data_processed_dir: Path = base_dir / os.getenv("DATA_PROCESSED_DIR", "data/processed")
    artifacts_dir: Path = base_dir / os.getenv("ARTIFACTS_DIR", "artifacts")

    # Replay & Fixture mode
    replay_fixture_mode: bool = os.getenv("REPLAY_FIXTURE_MODE", "true").lower() == "true"


settings = Settings()
