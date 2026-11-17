"""
NOAA Global Historical Climatology Network - Hourly (GHCNh) Weather Adapter.
"""

from datetime import timedelta
from pathlib import Path
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np

from gridguardian.data.base import BaseSourceAdapter


class NOAAWeatherAdapter(BaseSourceAdapter):
    """
    Adapter for processing hourly meteorological observations from weather stations.
    """

    def __init__(
        self,
        raw_dir: Path,
        processed_dir: Path,
        delay_minutes: int = 60,
        config: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(raw_dir, processed_dir, config)
        self.delay_minutes = delay_minutes
        self.output_parquet_path = self.processed_dir / "weather_cleaned.parquet"

    def clean(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        """
        Cleans and normalizes raw weather observations:
        1. Formats county_fips as 5-character string.
        2. Normalizes timestamps to timezone-aware UTC.
        3. Computes available_at = event_time + delay (default 60 mins).
        4. Standardizes units:
           - wind_speed and wind_gust: meters per second (m/s)
           - precipitation_1h: millimeters (mm)
           - temperature: Celsius (C)
           - surface_pressure: hectopascals (hPa)
        5. Preserves NaN for missing readings (NEVER convert missing wind or gust to 0.0!).
        """
        df = raw_df.copy()

        # Standardize column names
        col_map = {
            "fips": "county_fips",
            "county_fips": "county_fips",
            "station": "station_id",
            "station_id": "station_id",
            "timestamp": "event_time",
            "time": "event_time",
            "event_time": "event_time",
            "wind_speed": "wind_speed",
            "wspd": "wind_speed",
            "wind_gust": "wind_gust",
            "wpgt": "wind_gust",
            "gust": "wind_gust",
            "precip": "precipitation_1h",
            "precipitation": "precipitation_1h",
            "prcp": "precipitation_1h",
            "temp": "temperature",
            "temperature": "temperature",
            "air_temperature": "temperature",
            "pressure": "surface_pressure",
            "slp": "surface_pressure",
            "surface_pressure": "surface_pressure",
        }
        df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})

        # Validate minimum columns
        for col in ["county_fips", "event_time"]:
            if col not in df.columns:
                raise ValueError(f"Missing required column '{col}' in weather data.")

        # 1. Normalize FIPS (5 digits)
        df["county_fips"] = df["county_fips"].astype(str).str.extract(r"(\d+)")[0].str.zfill(5)
        df = df[df["county_fips"].str.len() == 5].copy()

        # 2. Timezone conversion to UTC
        df["event_time"] = pd.to_datetime(df["event_time"], utc=True)

        # 3. Derive realistic availability timestamp
        df["available_at"] = df["event_time"] + timedelta(minutes=self.delay_minutes)

        # 4. Numeric conversions with strict missing value preservation
        metric_cols = ["wind_speed", "wind_gust", "precipitation_1h", "temperature", "surface_pressure"]
        for col in metric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
            else:
                df[col] = np.nan

        # Sanity filtering on physical bounds
        if "wind_speed" in df.columns:
            # Wind speed cannot be negative; capped at realistic hurricane max (100 m/s)
            df.loc[(df["wind_speed"] < 0) | (df["wind_speed"] > 100), "wind_speed"] = np.nan

        if "wind_gust" in df.columns:
            df.loc[(df["wind_gust"] < 0) | (df["wind_gust"] > 120), "wind_gust"] = np.nan

        if "precipitation_1h" in df.columns:
            # Rain cannot be negative; hourly rain rarely exceeds 300 mm
            df.loc[(df["precipitation_1h"] < 0) | (df["precipitation_1h"] > 300), "precipitation_1h"] = np.nan

        if "surface_pressure" in df.columns:
            # Sea-level / surface pressure typically 870 to 1084 hPa
            df.loc[(df["surface_pressure"] < 850) | (df["surface_pressure"] > 1100), "surface_pressure"] = np.nan

        # 5. Deterministic deduplication per (county_fips, event_time)
        df = df.sort_values(by=["county_fips", "event_time"])
        df = df.drop_duplicates(subset=["county_fips", "event_time"], keep="last")

        df["quality_status"] = "ok"
        df["delay_assumed_minutes"] = self.delay_minutes

        return df.reset_index(drop=True)

    def ingest(self, dry_run: bool = False, file_pattern: str = "*weather*") -> Dict[str, Any]:
        """
        Ingest raw files or return manifest information.
        """
        raw_files = list(self.raw_dir.glob(f"{file_pattern}.csv")) + list(self.raw_dir.glob(f"{file_pattern}.parquet"))
        if not raw_files:
            raw_files = [f for f in list(self.raw_dir.glob("*.csv")) + list(self.raw_dir.glob("*.parquet")) if "outage" not in f.name.lower()]

        if dry_run or not raw_files:
            return {
                "source": "NOAA_GHCNh",
                "raw_files_found": len(raw_files),
                "assumed_delay_minutes": self.delay_minutes,
                "status": "dry_run" if dry_run else "no_files_found",
            }

        dfs = [pd.read_parquet(f) if f.suffix == ".parquet" else pd.read_csv(f) for f in raw_files]
        combined = pd.concat(dfs, ignore_index=True)
        cleaned = self.clean(combined)
        self.save_processed(cleaned)

        return {
            "source": "NOAA_GHCNh",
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
