"""
GridGuardian Shared Data Contracts and Validation Schemas.

These schemas define the official boundary between all four roles:
- Member 1 (Data): Produces OutageObservation, WeatherObservation, FeatureRow, LabelRow
- Member 2 (ML): Consumes FeatureRow/LabelRow, produces ExplanationPayload, PredictionPayload
- Member 3 (Backend): Coordinates API serialization, ReplayState, and database storage
- Member 4 (Frontend): Consumes PredictionPayload, ExplanationPayload, and ReplayState
"""

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Dict, List, Optional
from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator


# ------------------------------------------------------------------------------
# 1. Base Identifiers and Controlled Vocabularies
# ------------------------------------------------------------------------------

# County FIPS must be an exact 5-character string with leading zeros preserved (e.g. "01001")
CountyFIPS = Annotated[str, StringConstraints(pattern=r"^\d{5}$", min_length=5, max_length=5)]


class QualityStatus(str, Enum):
    OK = "ok"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"


class PredictionStatus(str, Enum):
    ISSUED = "issued"
    ONGOING_EPISODE = "ongoing_episode"
    INELIGIBLE = "ineligible"
    UNAVAILABLE = "unavailable"
    NOT_YET_ISSUED = "not_yet_issued"


class RiskBand(str, Enum):
    LOW = "low"
    WATCH = "watch"
    HIGH = "high"


class ForecastMode(str, Enum):
    HISTORICAL_REPLAY = "historical_replay"
    SYNTHETIC_FIXTURE = "synthetic_fixture"
    EVALUATION = "evaluation"


class OutcomeStatus(str, Enum):
    PENDING = "pending"
    OBSERVED = "observed"
    UNKNOWN = "unknown"


# ------------------------------------------------------------------------------
# 2. Member 1 Contracts: Ingestion Observations, Features, and Labels
# ------------------------------------------------------------------------------

class OutageObservation(BaseModel):
    """
    Standardized county-level customer outage count snapshot.
    Sourced from public monitoring (e.g., EAGLE-I).
    """
    county_fips: CountyFIPS = Field(..., description="5-digit FIPS code with leading zero")
    event_time: datetime = Field(..., description="Timestamp of the observation in UTC")
    available_at: datetime = Field(..., description="When this observation realistically became available")
    customers_out: int = Field(..., ge=0, description="Reported customer outage count (non-negative)")
    quality_status: QualityStatus = Field(default=QualityStatus.OK, description="Source data quality indicator")
    source_id: str = Field(default="eagle_i_historical", description="Source identifier or dataset version")

    @field_validator("event_time", "available_at")
    @classmethod
    def validate_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("Timestamps must be timezone-aware (preferably UTC)")
        return v

    @model_validator(mode="after")
    def validate_chronology(self) -> "OutageObservation":
        if self.available_at < self.event_time:
            raise ValueError("available_at cannot precede event_time (no time travel)")
        return self


class WeatherObservation(BaseModel):
    """
    Standardized meteorological observation from weather stations (e.g., NOAA GHCNh).
    """
    station_id: str = Field(..., description="Identifier for meteorological station")
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    event_time: datetime = Field(..., description="Measurement timestamp in UTC")
    available_at: datetime = Field(..., description="Ingestion availability timestamp in UTC")
    variable: str = Field(..., description="Variable name e.g., wind_speed, gust, precipitation, surface_pressure, temperature")
    value: float = Field(..., description="Normalized measurement value in standard units (m/s, mm, hPa, Celsius)")
    unit: str = Field(..., description="Unit of measurement: m/s, mm, hPa, C")
    quality_status: QualityStatus = Field(default=QualityStatus.OK)

    @field_validator("event_time", "available_at")
    @classmethod
    def validate_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("Timestamps must be timezone-aware (preferably UTC)")
        return v


class FeatureRow(BaseModel):
    """
    Aligned feature row prepared at a specific issue_time for a specific county.
    Forecast horizon is strictly 3 hours ahead.
    """
    sample_id: str = Field(..., description="Unique deterministic identifier: e.g. fips_issue_time")
    county_fips: CountyFIPS
    issue_time: datetime = Field(..., description="Forecast issue time in UTC")
    horizon_hours: int = Field(default=3, description="Forecast horizon fixed to 3 hours")
    feature_schema_version: str = Field(default="v1.0")
    is_eligible: bool = Field(..., description="True if previous 6 hours observed below threshold")
    ineligibility_reason: Optional[str] = Field(default=None)

    # Local current context
    wind_speed: Optional[float] = None
    wind_gust: Optional[float] = None
    precipitation_1h: Optional[float] = None
    temperature: Optional[float] = None
    surface_pressure: Optional[float] = None

    # Local history (rolling aggregations over eligible window)
    wind_speed_max_3h: Optional[float] = None
    wind_gust_max_3h: Optional[float] = None
    precipitation_sum_3h: Optional[float] = None
    pressure_trend_3h: Optional[float] = None
    recent_outage_max_below_thresh: Optional[int] = None

    # Spatial context (geographic neighborhood aggregates)
    neighbor_wind_gust_max: Optional[float] = None
    neighbor_precip_sum_3h_mean: Optional[float] = None
    neighbor_pressure_trend_mean: Optional[float] = None

    # Data freshness & missingness indicators
    max_weather_age_minutes: Optional[float] = None
    missing_weather_flag: bool = Field(default=False)


class LabelRow(BaseModel):
    """
    Supervised learning label row for outage onset detection.
    Target = 1 if county experiences an outage episode (>=100 customers out for >=2 consecutive
    15-minute readings) starting within (issue_time, issue_time + 3h].
    Target = 0 if county remains below threshold throughout window and future is sufficiently observed.
    Target = None if future data is incomplete or county was ineligible.
    """
    sample_id: str
    county_fips: CountyFIPS
    issue_time: datetime
    horizon_hours: int = 3
    target: Optional[int] = Field(default=None, ge=0, le=1)
    onset_time: Optional[datetime] = None
    confirmation_time: Optional[datetime] = None
    label_status_reason: str = Field(default="valid")
    label_definition_version: str = Field(default="v1_threshold100_consec2")


class EventRecord(BaseModel):
    """
    Canonical outage episode event metadata used by the shared event evaluator.
    """
    event_id: str
    county_fips: CountyFIPS
    threshold_crossing_time: datetime
    confirmation_time: datetime
    episode_end_time: Optional[datetime] = None
    peak_customers_out: int = Field(..., ge=0)
    region_id: Optional[str] = None


# ------------------------------------------------------------------------------
# 3. Member 2 Contracts: Predictions and Explainability
# ------------------------------------------------------------------------------

class FeatureContribution(BaseModel):
    """
    Single feature attribution score (e.g., TreeSHAP contribution).
    Note: SHAP reflects model association, not physical causality.
    """
    feature_name: str
    display_name: str
    feature_group: str = Field(..., description="wind | precipitation | pressure_temp | history | neighborhood")
    feature_value: Optional[float] = None
    attribution: float = Field(..., description="Signed contribution in log-odds or probability space")


class ExplanationPayload(BaseModel):
    """
    Versioned local explanation bundle for an issued forecast.
    """
    explanation_id: str
    target_model_version: str
    scale: str = Field(default="log_odds", description="Scale of attributions (log_odds or calibrated_prob)")
    base_value: float = Field(..., description="Expected value / baseline score of the model")
    top_contributions: List[FeatureContribution] = Field(default_factory=list)
    other_features_residual: float = Field(default=0.0, description="Summed contribution of omitted features")
    explanation_quality: QualityStatus = Field(default=QualityStatus.OK)


class OutcomeRecord(BaseModel):
    """
    Observed real-world outcome evaluated after the 3-hour forecast window elapsed.
    """
    status: OutcomeStatus = Field(default=OutcomeStatus.PENDING)
    evaluation_time: Optional[datetime] = None
    actual_episode_observed: Optional[bool] = None
    onset_timestamp: Optional[datetime] = None
    peak_outage_count: Optional[int] = None


class PredictionPayload(BaseModel):
    """
    Comprehensive forecast artifact returned by the model and served by API/Replay.
    """
    prediction_id: str
    run_id: str = Field(default="default_run")
    scenario_id: str = Field(default="historical_actual")
    county_fips: CountyFIPS
    issue_time: datetime
    valid_until: datetime
    horizon_hours: int = 3

    # Probabilistic forecast (calibrated probability strictly in [0.0, 1.0], or null)
    probability: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    risk_band: Optional[RiskBand] = None
    prediction_status: PredictionStatus
    data_quality: QualityStatus = QualityStatus.OK
    status_reason: str = Field(default="Normal forecast issuance")

    # Freshness
    latest_input_time: Optional[datetime] = None
    max_input_age_minutes: Optional[float] = None

    # Lineage and reproducibility
    model_version: str = Field(default="v1.0.0")
    feature_schema_version: str = Field(default="v1.0")
    policy_version: str = Field(default="policy_v1")
    mode: ForecastMode = ForecastMode.HISTORICAL_REPLAY

    # Associated sub-payloads
    explanation: Optional[ExplanationPayload] = None
    outcome: Optional[OutcomeRecord] = None

    @model_validator(mode="after")
    def validate_status_and_probability(self) -> "PredictionPayload":
        if self.prediction_status == PredictionStatus.ISSUED and self.probability is None:
            raise ValueError("When prediction_status is 'issued', probability must be provided.")
        if self.prediction_status != PredictionStatus.ISSUED and self.probability is not None:
            raise ValueError(f"When prediction_status is '{self.prediction_status}', probability must be null.")
        return self


# ------------------------------------------------------------------------------
# 4. Member 3 Contracts: Replay Engine and Evaluation Schemas
# ------------------------------------------------------------------------------

class ReplayClockState(str, Enum):
    INITIALIZED = "initialized"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"


class ReplayScenario(BaseModel):
    """
    Configuration for an execution or evaluation replay scenario.
    """
    scenario_id: str = Field(default="historical_actual")
    name: str
    description: str
    weather_delay_minutes: int = Field(default=0, ge=0)
    outage_delay_minutes: int = Field(default=0, ge=0)
    simulate_missing_weather: bool = Field(default=False)


class ReplayState(BaseModel):
    """
    Current execution state of the timestamp-aware historical replay engine.
    """
    run_id: str
    scenario: ReplayScenario
    clock_state: ReplayClockState = ReplayClockState.INITIALIZED
    current_replay_time: datetime
    start_time: datetime
    end_time: datetime
    step_size_hours: int = Field(default=1)
    speed_multiplier: float = Field(default=1.0, ge=0.1, le=100.0)
    total_steps: int = 0
    current_step: int = 0
    last_error: Optional[str] = None
