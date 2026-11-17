"""
Tests for Member 1 Data Ingestion, Cleaning, and Geospatial Adjacency.
"""

from datetime import datetime, timezone
import pandas as pd
import numpy as np
import pytest

from gridguardian.data.eagle_i import EagleIDataAdapter
from gridguardian.data.noaa_weather import NOAAWeatherAdapter
from gridguardian.data.county_adjacency import CountyAdjacency
from gridguardian.data.pilot import run_pilot_pipeline


def test_eagle_i_adapter_cleaning(tmp_path):
    raw_dir = tmp_path / "raw"
    processed_dir = tmp_path / "processed"
    adapter = EagleIDataAdapter(raw_dir, processed_dir, delay_minutes=15)

    raw_df = pd.DataFrame({
        "fips": ["48201", "1001", "48201", "48167"],  # 1001 should become 01001
        "timestamp": [
            "2024-07-08T12:00:00Z",
            "2024-07-08T12:00:00Z",
            "2024-07-08T12:00:00Z",  # Duplicate time for 48201 with higher count
            "2024-07-08T12:00:00Z",
        ],
        "customers_out": [50, -5, 120, 25],  # -5 must be filtered; 120 must supersede 50
    })

    cleaned = adapter.clean(raw_df)

    # 1. Negative count dropped
    assert len(cleaned) == 2  # 48201 (deduped to 120) and 48167 (25)

    # 2. Leading zero preserved
    # Check that 48201 kept the highest count (120)
    harris = cleaned[cleaned["county_fips"] == "48201"].iloc[0]
    assert harris["customers_out"] == 120

    # 3. Availability delay added (+15 minutes)
    expected_available = datetime(2024, 7, 8, 12, 15, tzinfo=timezone.utc)
    assert harris["available_at"] == expected_available


def test_noaa_weather_adapter_cleaning(tmp_path):
    raw_dir = tmp_path / "raw"
    processed_dir = tmp_path / "processed"
    adapter = NOAAWeatherAdapter(raw_dir, processed_dir, delay_minutes=60)

    raw_df = pd.DataFrame({
        "county_fips": ["48201", "48201"],
        "event_time": ["2024-07-08T12:00:00Z", "2024-07-08T13:00:00Z"],
        "wind_speed": [15.2, -99.0],  # -99.0 is invalid sensor flag, must become NaN
        "wind_gust": [np.nan, 32.5],  # NaN gust must NOT become 0.0
        "precipitation_1h": [10.5, 0.0],
        "surface_pressure": [995.0, 700.0],  # 700 hPa is below physical surface limit (850)
    })

    cleaned = adapter.clean(raw_df)

    row1 = cleaned.iloc[0]
    row2 = cleaned.iloc[1]

    # Preserves NaN for wind_gust, does not convert to 0.0
    assert np.isnan(row1["wind_gust"])

    # Invalid -99.0 wind speed converted to NaN
    assert np.isnan(row2["wind_speed"])

    # Invalid 700 hPa pressure converted to NaN
    assert np.isnan(row2["surface_pressure"])

    # Availability delay (+60 min)
    assert row1["available_at"] == datetime(2024, 7, 8, 13, 0, tzinfo=timezone.utc)


def test_county_adjacency():
    adj = CountyAdjacency()

    # Harris County (48201) neighbors
    harris_neighbors = adj.get_neighbors("48201")
    assert "48167" in harris_neighbors  # Galveston
    assert "48157" in harris_neighbors  # Fort Bend
    assert "48039" in harris_neighbors  # Brazoria

    # Border check
    assert adj.is_neighbor("48201", "48167")
    # Non-adjacent check: Matagorda and Harris do not share a border
    assert not adj.is_neighbor("48201", "48321")


def test_pilot_pipeline_execution(tmp_path):
    summary = run_pilot_pipeline(tmp_path, dry_run=False)
    assert summary["status"] == "success"
    assert summary["outages"]["counties_covered"] == 10
    assert summary["weather"]["counties_covered"] == 10

    # Ensure files were written
    assert (tmp_path / "data" / "processed" / "outages_cleaned.parquet").exists()
    assert (tmp_path / "data" / "processed" / "weather_cleaned.parquet").exists()
