"""
EAGLE-I Power Outage Historical Data Adapter.
"""

from datetime import timedelta
from pathlib import Path
from typing import Dict, Any, Optional
import pandas as pd

from gridguardian.data.base import BaseSourceAdapter


class EagleIDataAdapter(BaseSourceAdapter):
    """
    Adapter for processing historical 15-minute county-level power outage observations.
    """

    def __init__(
        self,
        raw_dir: Path,
        processed_dir: Path,
        delay_minutes: int = 15,
        config: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(raw_dir, processed_dir, config)
        self.delay_minutes = delay_minutes
        self.output_parquet_path = self.processed_dir / "outages_cleaned.parquet"

    def clean(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        """
        Cleans and normalizes raw EAGLE-I outage observations:
        1. Formats county_fips as 5-character zero-padded string.
        2. Normalizes timestamps to timezone-aware UTC.
        3. Computes realistic availability timestamp: available_at = event_time + delay.
        4. Drops or flags negative customer counts.
        5. Deduplicates (county_fips, event_time) deterministically by taking max customers_out.
        """
        df = raw_df.copy()

        # Rename standard columns if needed
        col_map = {
            "fips_code": "county_fips",
            "fips": "county_fips",
            "FIPS": "county_fips",
            "run_start_time": "event_time",
            "timestamp": "event_time",
            "record_time": "event_time",
            "customers_out": "customers_out",
            "CustomersOut": "customers_out",
        }
        df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})

        # Ensure required columns
        for col in ["county_fips", "event_time", "customers_out"]:
            if col not in df.columns:
                raise ValueError(f"Missing required column '{col}' in raw outage data.")

        # 1. Normalize FIPS (5 digits, zero-padded)
        df["county_fips"] = df["county_fips"].astype(str).str.extract(r"(\d+)")[0]
        df["county_fips"] = df["county_fips"].str.zfill(5)
        # Drop rows with invalid FIPS length
        df = df[df["county_fips"].str.len() == 5].copy()

        # 2. Timezone conversion to UTC
        df["event_time"] = pd.to_datetime(df["event_time"], utc=True)

        # 3. Derive realistic availability timestamp
        df["available_at"] = df["event_time"] + timedelta(minutes=self.delay_minutes)

        # 4. Filter non-negative customer counts
        df["customers_out"] = pd.to_numeric(df["customers_out"], errors="coerce")
        df = df.dropna(subset=["customers_out"])
        df = df[df["customers_out"] >= 0]
        df["customers_out"] = df["customers_out"].astype(int)

        # 5. Deterministic deduplication
        # If multiple readings exist for the same county and time, retain the maximum outage count
        df = df.sort_values(by=["county_fips", "event_time", "customers_out"])
        df = df.drop_duplicates(subset=["county_fips", "event_time"], keep="last")

        # Add metadata flags
        df["quality_status"] = "ok"
        df["source_id"] = "eagle_i_historical"
        df["delay_assumed_minutes"] = self.delay_minutes

        return df.sort_values(by=["county_fips", "event_time"]).reset_index(drop=True)

    def ingest(self, dry_run: bool = False, file_pattern: str = "*outage*") -> Dict[str, Any]:
        """
        Ingest raw files or return manifest information.
        """
        raw_files = list(self.raw_dir.glob(f"{file_pattern}.csv")) + list(self.raw_dir.glob(f"{file_pattern}.parquet"))
        if not raw_files:
            # Fallback if no specific outage keyword in name
            raw_files = [f for f in list(self.raw_dir.glob("*.csv")) + list(self.raw_dir.glob("*.parquet")) if "weather" not in f.name.lower()]

        if dry_run or not raw_files:
            return {
                "source": "EAGLE-I",
                "raw_files_found": len(raw_files),
                "assumed_delay_minutes": self.delay_minutes,
                "status": "dry_run" if dry_run else "no_files_found",
            }

        dfs = []
        for file in raw_files:
            if file.suffix == ".parquet":
                dfs.append(pd.read_parquet(file))
            elif file.suffix == ".csv":
                dfs.append(pd.read_csv(file))

        combined = pd.concat(dfs, ignore_index=True)
        cleaned = self.clean(combined)
        self.save_processed(cleaned)

        return {
            "source": "EAGLE-I",
            "raw_rows": len(combined),
            "cleaned_rows": len(cleaned),
            "counties_covered": cleaned["county_fips"].nunique(),
            "time_min": str(cleaned["event_time"].min()),
            "time_max": str(cleaned["event_time"].max()),
        }

    def save_processed(self, cleaned_df: pd.DataFrame, partition_cols: Optional[list] = None) -> Path:
        """
        Persist cleaned dataset to Parquet.
        """
        cleaned_df.to_parquet(self.output_parquet_path, index=False, engine="pyarrow")
        return self.output_parquet_path
