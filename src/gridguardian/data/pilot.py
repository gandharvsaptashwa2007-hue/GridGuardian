"""
Pilot Dataset Generator and Ingestion Pipeline for GridGuardian.

Generates reproducible pilot time series covering the 10 candidate Texas Gulf Coast counties
for the Hurricane Beryl severe-weather period (July 7–10, 2024).
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Any, Tuple
import numpy as np
import pandas as pd

from gridguardian.data.eagle_i import EagleIDataAdapter
from gridguardian.data.noaa_weather import NOAAWeatherAdapter
from gridguardian.data.county_adjacency import PILOT_ADJACENCY_MAP


def generate_pilot_raw_data(
    output_dir: Path,
    start_time: datetime = datetime(2024, 7, 7, 0, 0, tzinfo=timezone.utc),
    end_time: datetime = datetime(2024, 7, 10, 0, 0, tzinfo=timezone.utc),
    seed: int = 42,
) -> Tuple[Path, Path]:
    """
    Creates pilot raw CSV files for outages and weather with realistic meteorological
    dynamics (approaching hurricane eye with high winds, pressure drop, and resultant power outages).
    """
    np.random.seed(seed)
    output_dir.mkdir(parents=True, exist_ok=True)
    outages_raw_path = output_dir / "raw_pilot_outages.csv"
    weather_raw_path = output_dir / "raw_pilot_weather.csv"

    counties = list(PILOT_ADJACENCY_MAP.keys())

    # 1. Generate 15-minute outage observations
    outage_timestamps = pd.date_range(start=start_time, end=end_time, freq="15min", tz="UTC")
    outage_records = []

    # 1. Outer rainband squall on 2024-07-07 14:00 UTC (pre-landfall convective bands)
    squall_time = datetime(2024, 7, 7, 14, 0, tzinfo=timezone.utc)
    # 2. Main hurricane landfall on 2024-07-08 09:00 UTC near Matagorda (48321) / Brazoria (48039)
    landfall_time = datetime(2024, 7, 8, 9, 0, tzinfo=timezone.utc)

    for fips in counties:
        # Distance proxy to eye
        is_coastal = fips in ["48321", "48039", "48167", "48201"]
        base_outage = np.random.randint(5, 25)

        for ts in outage_timestamps:
            delta_hours = (ts.to_pydatetime() - landfall_time).total_seconds() / 3600.0
            delta_squall = (ts.to_pydatetime() - squall_time).total_seconds() / 3600.0

            # Outer rainband squall impact (train period)
            if abs(delta_squall) <= 1.2 and is_coastal:
                squall_outages = int(220 * np.exp(-0.5 * (delta_squall / 0.5) ** 2) * np.random.uniform(0.9, 1.2))
            else:
                squall_outages = 0

            # Main landfall storm impact curve
            if -6 <= delta_hours <= 12:
                intensity = np.exp(-0.5 * (delta_hours / 3.0) ** 2)
                peak_factor = 25000 if is_coastal else 8000
                storm_outages = int(intensity * peak_factor * np.random.uniform(0.8, 1.2))
            else:
                storm_outages = 0

            total_outage = max(0, base_outage + squall_outages + storm_outages)
            outage_records.append({
                "fips_code": fips,
                "run_start_time": ts.isoformat(),
                "customers_out": total_outage,
            })

    outages_df = pd.DataFrame(outage_records)
    outages_df.to_csv(outages_raw_path, index=False)

    # 2. Generate hourly weather observations
    weather_timestamps = pd.date_range(start=start_time, end=end_time, freq="1h", tz="UTC")
    weather_records = []

    for fips in counties:
        is_coastal = fips in ["48321", "48039", "48167", "48201"]
        base_temp = 28.0  # Celsius
        base_pressure = 1012.0  # hPa

        for ts in weather_timestamps:
            delta_hours = (ts.to_pydatetime() - landfall_time).total_seconds() / 3600.0
            delta_squall = (ts.to_pydatetime() - squall_time).total_seconds() / 3600.0

            # Outer squall weather boost
            if abs(delta_squall) <= 2.0 and is_coastal:
                sq_factor = np.exp(-0.5 * (delta_squall / 0.8) ** 2)
                sq_wind = 16.0 * sq_factor
                sq_rain = 28.0 * sq_factor
                sq_dp = 8.0 * sq_factor
            else:
                sq_wind = 0.0
                sq_rain = 0.0
                sq_dp = 0.0

            # Hurricane pressure trough and wind spike
            if -12 <= delta_hours <= 18:
                storm_profile = np.exp(-0.5 * (delta_hours / 4.0) ** 2)
                pressure_drop = storm_profile * (35.0 if is_coastal else 22.0)
                wind_gust = 10.0 + storm_profile * (32.0 if is_coastal else 24.0) + np.random.uniform(-1, 2)
                wind_speed = wind_gust * 0.65
                rain_1h = max(0.0, storm_profile * (45.0 if is_coastal else 25.0) + np.random.uniform(-3, 3))
            else:
                pressure_drop = 0.0
                wind_speed = np.random.uniform(3.0, 7.0)
                wind_gust = wind_speed * 1.4
                rain_1h = 0.0

            pressure = base_pressure - pressure_drop - sq_dp + np.random.uniform(-0.5, 0.5)
            wind_gust = wind_gust + sq_wind
            wind_speed = max(wind_speed, wind_gust * 0.65)
            rain_1h = max(rain_1h, sq_rain)
            temp = base_temp - (rain_1h * 0.1) + np.random.uniform(-0.3, 0.3)

            weather_records.append({
                "county_fips": fips,
                "station_id": f"K{fips[:4]}",
                "event_time": ts.isoformat(),
                "wind_speed": round(wind_speed, 2),
                "wind_gust": round(wind_gust, 2),
                "precipitation_1h": round(rain_1h, 2),
                "temperature": round(temp, 2),
                "surface_pressure": round(pressure, 2),
            })


    weather_df = pd.DataFrame(weather_records)
    weather_df.to_csv(weather_raw_path, index=False)

    return outages_raw_path, weather_raw_path


def run_pilot_pipeline(base_dir: Path, dry_run: bool = False) -> Dict[str, Any]:
    """
    Executes the Member 1 reproducible pilot ingestion and cleaning pipeline.
    """
    raw_dir = base_dir / "data" / "raw"
    processed_dir = base_dir / "data" / "processed"

    # Step 1: Ensure raw files exist (generate pilot benchmark if not present)
    if not (raw_dir / "raw_pilot_outages.csv").exists():
        generate_pilot_raw_data(raw_dir)

    # Step 2: Ingest & clean Outages
    outage_adapter = EagleIDataAdapter(raw_dir, processed_dir, delay_minutes=15)
    outage_summary = outage_adapter.ingest(dry_run=dry_run)

    # Step 3: Ingest & clean Weather
    weather_adapter = NOAAWeatherAdapter(raw_dir, processed_dir, delay_minutes=60)
    weather_summary = weather_adapter.ingest(dry_run=dry_run)

    features_summary = {}
    labels_summary = {}

    if not dry_run:
        from gridguardian.features.builder import FeatureBuilder
        from gridguardian.features.labels import LabelGenerator

        # Load cleaned data
        outages_df = pd.read_parquet(processed_dir / "outages_cleaned.parquet")
        weather_df = pd.read_parquet(processed_dir / "weather_cleaned.parquet")

        # Generate hourly issue times across storm window
        # Leaving 6h history buffer at start and 3h horizon buffer at end
        t_start = pd.to_datetime(outages_df["event_time"].min()) + timedelta(hours=6)
        t_end = pd.to_datetime(outages_df["event_time"].max()) - timedelta(hours=3)
        issue_times = pd.date_range(start=t_start, end=t_end, freq="1h", tz="UTC").to_pydatetime().tolist()

        counties = list(PILOT_ADJACENCY_MAP.keys())

        # Generate Features
        builder = FeatureBuilder()
        features_df = builder.build_features_dataframe(weather_df, outages_df, issue_times, counties)
        features_path = processed_dir / "pilot_features.parquet"
        features_df.to_parquet(features_path, index=False)

        # Generate Labels & Events
        generator = LabelGenerator(threshold=100)
        labels_df = generator.generate_labels_dataframe(outages_df, issue_times, counties)
        labels_path = processed_dir / "pilot_labels.parquet"
        labels_df.to_parquet(labels_path, index=False)

        events_df = generator.extract_event_table(outages_df)
        events_path = processed_dir / "pilot_events.parquet"
        events_df.to_parquet(events_path, index=False)

        # Generate Research Splits (Chronological & Geographic)
        from gridguardian.data.splits import SplitManager
        split_mgr = SplitManager()
        splits_df = split_mgr.assign_splits(features_df, labels_df)
        splits_path = processed_dir / "split_manifest.parquet"
        splits_df.to_parquet(splits_path, index=False)

        split_summary = split_mgr.compute_split_manifest_summary(splits_df)
        with open(processed_dir / "split_manifest.json", "w") as f:
            import json
            json.dump(split_summary, f, indent=2)

        features_summary = {
            "total_feature_rows": len(features_df),
            "eligible_rows": int(features_df["is_eligible"].sum()),
            "feature_columns": list(features_df.columns),
            "path": str(features_path),
        }
        labels_summary = {
            "total_label_rows": len(labels_df),
            "positive_events_in_labels": int((labels_df["target"] == 1).sum()),
            "negative_normal_rows": int((labels_df["target"] == 0).sum()),
            "ineligible_or_null_rows": int(labels_df["target"].isna().sum()),
            "independent_episodes_found": len(events_df),
            "path": str(labels_path),
        }

    return {
        "status": "success",
        "dry_run": dry_run,
        "outages": outage_summary,
        "weather": weather_summary,
        "features": features_summary,
        "labels": labels_summary,
        "splits": split_summary if not dry_run else {},
        "processed_dir": str(processed_dir),
    }


