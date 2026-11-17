"""
Unit and boundary tests for Member 1 Phase 3 (Labels) and Phase 4 (Features).
"""

from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np
import pytest

from gridguardian.features.labels import LabelGenerator
from gridguardian.features.builder import FeatureBuilder
from gridguardian.data.county_adjacency import CountyAdjacency


@pytest.fixture
def sample_timestamps():
    # Issue time is 12:00 UTC; generate from 05:00 UTC (7 hours prior) to 17:00 UTC (5 hours future)
    base = datetime(2024, 7, 8, 5, 0, tzinfo=timezone.utc)
    return [base + timedelta(minutes=15 * i) for i in range(50)]



def test_transient_spike_is_not_positive(sample_timestamps):
    """
    A single 15-minute spike >= 100 followed immediately by < 100
    is NOT a sustained episode and must produce Target = 0.
    """
    gen = LabelGenerator(threshold=100, consecutive_readings=2)
    t_issue = datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc)

    # Create 6h history (all 0) + future
    data = []
    for ts in sample_timestamps:
        count = 0
        # Single spike at t_issue + 30 min
        if ts == t_issue + timedelta(minutes=30):
            count = 150  # Above threshold
        data.append({
            "county_fips": "48201",
            "event_time": ts,
            "available_at": ts + timedelta(minutes=15),
            "customers_out": count,
        })
    df = pd.DataFrame(data)

    label_row = gen.compute_label(df, "48201", t_issue)
    assert label_row.target == 0
    assert label_row.label_status_reason == "below_threshold_normal"


def test_sustained_two_sample_crossing_is_positive(sample_timestamps):
    """
    Two consecutive readings >= 100 inside horizon produce Target = 1.
    """
    gen = LabelGenerator(threshold=100, consecutive_readings=2)
    t_issue = datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc)

    data = []
    for ts in sample_timestamps:
        count = 0
        # Sustained crossing at t_issue + 30 min and t_issue + 45 min
        if ts in [t_issue + timedelta(minutes=30), t_issue + timedelta(minutes=45)]:
            count = 120
        data.append({
            "county_fips": "48201",
            "event_time": ts,
            "available_at": ts + timedelta(minutes=15),
            "customers_out": count,
        })
    df = pd.DataFrame(data)

    label_row = gen.compute_label(df, "48201", t_issue)
    assert label_row.target == 1
    assert label_row.label_status_reason == "crossing_and_confirmed"
    assert label_row.onset_time == t_issue + timedelta(minutes=30)
    assert label_row.confirmation_time == t_issue + timedelta(minutes=45)


def test_ongoing_outage_evaluates_as_ineligible(sample_timestamps):
    """
    If a county is already experiencing an outage in the lookback window,
    it is INELIGIBLE for onset prediction, and target must be None.
    """
    gen = LabelGenerator(threshold=100, consecutive_readings=2)
    t_issue = datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc)

    data = []
    for ts in sample_timestamps:
        count = 0
        # Outage already active in lookback window (t_issue - 15 min)
        if ts == t_issue - timedelta(minutes=15):
            count = 250
        data.append({
            "county_fips": "48201",
            "event_time": ts,
            "available_at": ts + timedelta(minutes=15),
            "customers_out": count,
        })
    df = pd.DataFrame(data)

    label_row = gen.compute_label(df, "48201", t_issue)
    assert label_row.target is None
    assert label_row.label_status_reason == "ongoing_episode"


def test_confirmation_after_horizon_boundary_is_not_positive(sample_timestamps):
    """
    If onset starts at t+2h45m (inside horizon) but the 2nd confirmation
    reading occurs at t+3h15m (after horizon), it is NOT confirmed inside horizon.
    """
    gen = LabelGenerator(threshold=100, consecutive_readings=2)
    t_issue = datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc)
    horizon_end = t_issue + timedelta(hours=3)

    data = []
    for ts in sample_timestamps:
        count = 0
        # 1st reading at t+2h45m (inside)
        # 2nd reading at t+3h15m (outside horizon!)
        if ts in [t_issue + timedelta(minutes=165), t_issue + timedelta(minutes=195)]:
            count = 150
        data.append({
            "county_fips": "48201",
            "event_time": ts,
            "available_at": ts + timedelta(minutes=15),
            "customers_out": count,
        })
    df = pd.DataFrame(data)

    label_row = gen.compute_label(df, "48201", t_issue)
    # Not confirmed within horizon
    assert label_row.target == 0



def test_feature_builder_anti_leakage_and_neighborhood():
    """
    FeatureBuilder must strictly ignore observations where available_at > issue_time.
    Must correctly aggregate neighborhood weather.
    """
    builder = FeatureBuilder()
    issue_time = datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc)

    # Weather dataset with past, current, and FUTURE observations
    weather_data = [
        # Local Harris County (48201) past reading
        {
            "county_fips": "48201",
            "event_time": datetime(2024, 7, 8, 11, 0, tzinfo=timezone.utc),
            "available_at": datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc),
            "wind_speed": 12.0,
            "wind_gust": 20.0,
            "precipitation_1h": 15.0,
            "temperature": 27.0,
            "surface_pressure": 1005.0,
        },
        # Local Harris County FUTURE reading (should NOT be used!)
        {
            "county_fips": "48201",
            "event_time": datetime(2024, 7, 8, 13, 0, tzinfo=timezone.utc),
            "available_at": datetime(2024, 7, 8, 14, 0, tzinfo=timezone.utc),
            "wind_speed": 45.0,
            "wind_gust": 60.0,
            "precipitation_1h": 80.0,
            "temperature": 23.0,
            "surface_pressure": 970.0,
        },
        # Neighbor Galveston County (48167) reading available at issue_time
        {
            "county_fips": "48167",
            "event_time": datetime(2024, 7, 8, 11, 0, tzinfo=timezone.utc),
            "available_at": datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc),
            "wind_speed": 18.0,
            "wind_gust": 28.0,
            "precipitation_1h": 25.0,
            "temperature": 26.0,
            "surface_pressure": 1002.0,
        },
    ]
    weather_df = pd.DataFrame(weather_data)

    # Clean empty outage history
    outages_df = pd.DataFrame([
        {
            "county_fips": "48201",
            "event_time": datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc) - timedelta(minutes=15 * i),
            "available_at": datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc),
            "customers_out": 10,
        }
        for i in range(25)
    ])

    frow = builder.build_snapshot_features("48201", issue_time, weather_df, outages_df)

    # 1. Verify anti-leakage: wind_gust must be 20.0, NOT the future 60.0
    assert frow.wind_gust == 20.0
    assert frow.surface_pressure == 1005.0

    # 2. Verify neighborhood context: Galveston (48167) is a neighbor of Harris (48201)
    assert frow.neighbor_wind_gust_max == 28.0
