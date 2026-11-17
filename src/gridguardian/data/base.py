"""
Abstract Base Adapter for GridGuardian data sources.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, Optional
import pandas as pd


class BaseSourceAdapter(ABC):
    """
    Standard interface for ingesting, validating, and standardizing data sources.
    Every source must produce records adhering to the shared GridGuardian schemas.
    """

    def __init__(self, raw_dir: Path, processed_dir: Path, config: Optional[Dict[str, Any]] = None):
        self.raw_dir = Path(raw_dir)
        self.processed_dir = Path(processed_dir)
        self.config = config or {}

        # Ensure directories exist
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    def ingest(self, dry_run: bool = False) -> Dict[str, Any]:
        """
        Fetch or verify raw records. If dry_run is True, validates access/manifest without writing.
        """
        pass

    @abstractmethod
    def clean(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        """
        Deterministic cleaning, UTC normalization, unit standardizing, and deduplication.
        """
        pass

    @abstractmethod
    def save_processed(self, cleaned_df: pd.DataFrame, partition_cols: Optional[list] = None) -> Path:
        """
        Persist cleaned dataset to partitioned Parquet files.
        """
        pass
