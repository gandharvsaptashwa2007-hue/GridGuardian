"""
Explicitly synthetic test fixtures for GridGuardian contracts.

All objects in this file are marked with provenance="SYNTHETIC_FIXTURE"
and must NEVER be used for training claims or scientific paper results.
"""

from datetime import datetime, timezone
from gridguardian.contracts.schemas import (
    CountyFIPS,
    QualityStatus,
    PredictionStatus,
    RiskBand,
    ForecastMode,
    OutcomeStatus,
    OutageObservation,
    WeatherObservation,
    FeatureRow,
    LabelRow,
    FeatureContribution,
    ExplanationPayload,
    OutcomeRecord,
    PredictionPayload,
    ReplayScenario,
    ReplayState,
    ReplayClockState,
)

# Reference timestamp: 2024-07-08 12:00:00 UTC (Tropical Storm Beryl landfall era)
SYNTHETIC_TIME_UTC = datetime(2024, 7, 8, 12, 0, 0, tzinfo=timezone.utc)
SYNTHETIC_AVAILABLE_TIME_UTC = datetime(2024, 7, 8, 12, 15, 0, tzinfo=timezone.utc)
SYNTHETIC_VALID_UNTIL_UTC = datetime(2024, 7, 8, 15, 0, 0, tzinfo=timezone.utc)

# 1. Outage Observation Fixture
SYNTHETIC_OUTAGE_OBSERVATION = OutageObservation(
    county_fips="48201",  # Harris County, TX
    event_time=SYNTHETIC_TIME_UTC,
    available_at=SYNTHETIC_AVAILABLE_TIME_UTC,
    customers_out=45,
    quality_status=QualityStatus.OK,
    source_id="synthetic_fixture_test",
)

# 2. Weather Observation Fixture
SYNTHETIC_WEATHER_OBSERVATION = WeatherObservation(
    station_id="KHOU",
    latitude=29.6459,
    longitude=-95.2769,
    event_time=SYNTHETIC_TIME_UTC,
    available_at=SYNTHETIC_AVAILABLE_TIME_UTC,
    variable="wind_gust",
    value=28.5,  # 28.5 m/s (~64 mph)
    unit="m/s",
    quality_status=QualityStatus.OK,
)

# 3. Feature Row Fixture
SYNTHETIC_FEATURE_ROW = FeatureRow(
    sample_id="48201_20240708T120000Z",
    county_fips="48201",
    issue_time=SYNTHETIC_TIME_UTC,
    horizon_hours=3,
    feature_schema_version="v1.0",
    is_eligible=True,
    wind_speed=18.2,
    wind_gust=28.5,
    precipitation_1h=35.0,
    temperature=26.4,
    surface_pressure=994.2,
    wind_speed_max_3h=19.5,
    wind_gust_max_3h=29.0,
    precipitation_sum_3h=62.0,
    pressure_trend_3h=-6.4,
    recent_outage_max_below_thresh=45,
    neighbor_wind_gust_max=27.0,
    neighbor_precip_sum_3h_mean=55.0,
    neighbor_pressure_trend_mean=-5.8,
    max_weather_age_minutes=15.0,
    missing_weather_flag=False,
)

# 4. Label Row Fixture
SYNTHETIC_LABEL_ROW = LabelRow(
    sample_id="48201_20240708T120000Z",
    county_fips="48201",
    issue_time=SYNTHETIC_TIME_UTC,
    horizon_hours=3,
    target=1,
    onset_time=datetime(2024, 7, 8, 13, 15, 0, tzinfo=timezone.utc),
    confirmation_time=datetime(2024, 7, 8, 13, 30, 0, tzinfo=timezone.utc),
    label_status_reason="crossing_and_confirmed",
    label_definition_version="v1_threshold100_consec2",
)

# 5. Explanation Payload Fixture
SYNTHETIC_EXPLANATION = ExplanationPayload(
    explanation_id="exp_48201_20240708T120000Z",
    target_model_version="xgb_calibrated_v1.0.0",
    scale="log_odds",
    base_value=-2.45,
    top_contributions=[
        FeatureContribution(
            feature_name="wind_gust_max_3h",
            display_name="Local Peak Wind Gust (3h)",
            feature_group="wind",
            feature_value=29.0,
            attribution=+1.85,
        ),
        FeatureContribution(
            feature_name="neighbor_wind_gust_max",
            display_name="Neighbor County Peak Gust",
            feature_group="neighborhood",
            feature_value=27.0,
            attribution=+0.92,
        ),
        FeatureContribution(
            feature_name="pressure_trend_3h",
            display_name="Surface Pressure Drop (3h)",
            feature_group="pressure_temp",
            feature_value=-6.4,
            attribution=+0.74,
        ),
    ],
    other_features_residual=+0.15,
    explanation_quality=QualityStatus.OK,
)

# 6. Issued Prediction Payload Fixture
SYNTHETIC_PREDICTION_ISSUED = PredictionPayload(
    prediction_id="pred_48201_20240708T120000Z",
    run_id="historical_replay_beryl_2024",
    scenario_id="historical_actual",
    county_fips="48201",
    issue_time=SYNTHETIC_TIME_UTC,
    valid_until=SYNTHETIC_VALID_UNTIL_UTC,
    horizon_hours=3,
    probability=0.78,
    risk_band=RiskBand.HIGH,
    prediction_status=PredictionStatus.ISSUED,
    data_quality=QualityStatus.OK,
    status_reason="Severe wind gusts and rapid pressure drop across county and neighbors",
    latest_input_time=SYNTHETIC_AVAILABLE_TIME_UTC,
    max_input_age_minutes=15.0,
    model_version="xgb_calibrated_v1.0.0",
    feature_schema_version="v1.0",
    policy_version="policy_v1",
    mode=ForecastMode.SYNTHETIC_FIXTURE,
    explanation=SYNTHETIC_EXPLANATION,
    outcome=OutcomeRecord(
        status=OutcomeStatus.OBSERVED,
        evaluation_time=SYNTHETIC_VALID_UNTIL_UTC,
        actual_episode_observed=True,
        onset_timestamp=datetime(2024, 7, 8, 13, 15, 0, tzinfo=timezone.utc),
        peak_outage_count=184000,
    ),
)

# 7. Ongoing Episode Payload Fixture (probability must be null, not 0.0%)
SYNTHETIC_PREDICTION_ONGOING = PredictionPayload(
    prediction_id="pred_48201_20240708T140000Z",
    run_id="historical_replay_beryl_2024",
    scenario_id="historical_actual",
    county_fips="48201",
    issue_time=datetime(2024, 7, 8, 14, 0, 0, tzinfo=timezone.utc),
    valid_until=datetime(2024, 7, 8, 17, 0, 0, tzinfo=timezone.utc),
    horizon_hours=3,
    probability=None,
    risk_band=None,
    prediction_status=PredictionStatus.ONGOING_EPISODE,
    data_quality=QualityStatus.OK,
    status_reason="County is currently experiencing an ongoing outage episode (>100 customers out)",
    mode=ForecastMode.SYNTHETIC_FIXTURE,
)

# 8. Replay State Fixture
SYNTHETIC_REPLAY_STATE = ReplayState(
    run_id="beryl_case_study_01",
    scenario=ReplayScenario(
        scenario_id="historical_actual",
        name="Actual Weather & Reporting Timelines",
        description="Replay of Hurricane Beryl landfall using real historical availability timestamps",
    ),
    clock_state=ReplayClockState.RUNNING,
    current_replay_time=SYNTHETIC_TIME_UTC,
    start_time=datetime(2024, 7, 8, 0, 0, 0, tzinfo=timezone.utc),
    end_time=datetime(2024, 7, 9, 0, 0, 0, tzinfo=timezone.utc),
    step_size_hours=1,
    speed_multiplier=1.0,
    total_steps=24,
    current_step=12,
)
