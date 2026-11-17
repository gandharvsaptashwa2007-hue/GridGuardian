"""
Unit tests for GridGuardian shared contracts and schema validations.
"""

from datetime import datetime, timezone
import pytest
from pydantic import ValidationError

from gridguardian.contracts.schemas import (
    CountyFIPS,
    QualityStatus,
    PredictionStatus,
    RiskBand,
    OutageObservation,
    PredictionPayload,
)
from tests.fixtures.synthetic_fixtures import (
    SYNTHETIC_OUTAGE_OBSERVATION,
    SYNTHETIC_WEATHER_OBSERVATION,
    SYNTHETIC_FEATURE_ROW,
    SYNTHETIC_LABEL_ROW,
    SYNTHETIC_PREDICTION_ISSUED,
    SYNTHETIC_PREDICTION_ONGOING,
    SYNTHETIC_REPLAY_STATE,
)


def test_county_fips_validation():
    """FIPS must be exactly 5 digits, preserving leading zeroes."""
    # Valid 5-digit strings
    obs = OutageObservation(
        county_fips="01001",  # Autauga County, AL (leading zero preserved)
        event_time=datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc),
        available_at=datetime(2024, 1, 1, 0, 15, tzinfo=timezone.utc),
        customers_out=10,
    )
    assert obs.county_fips == "01001"

    # Invalid: less than 5 digits (e.g. integer 1001 converted without zero pad)
    with pytest.raises(ValidationError):
        OutageObservation(
            county_fips="1001",
            event_time=datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc),
            available_at=datetime(2024, 1, 1, 0, 15, tzinfo=timezone.utc),
            customers_out=10,
        )

    # Invalid: alphanumeric or symbols
    with pytest.raises(ValidationError):
        OutageObservation(
            county_fips="4820A",
            event_time=datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc),
            available_at=datetime(2024, 1, 1, 0, 15, tzinfo=timezone.utc),
            customers_out=10,
        )


def test_chronological_integrity():
    """Observations cannot have available_at before event_time (no time-travel)."""
    with pytest.raises(ValidationError, match="available_at cannot precede event_time"):
        OutageObservation(
            county_fips="48201",
            event_time=datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc),
            available_at=datetime(2024, 7, 8, 11, 45, tzinfo=timezone.utc),  # earlier than event!
            customers_out=50,
        )


def test_prediction_probability_contract():
    """
    Issued predictions require probability in [0.0, 1.0].
    Ongoing / ineligible episodes require probability to be None (never 0.0%).
    """
    now = datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc)
    future = datetime(2024, 7, 8, 15, 0, tzinfo=timezone.utc)

    # 1. Issued forecast without probability must fail
    with pytest.raises(ValidationError, match="probability must be provided"):
        PredictionPayload(
            prediction_id="p1",
            county_fips="48201",
            issue_time=now,
            valid_until=future,
            prediction_status=PredictionStatus.ISSUED,
            probability=None,
        )

    # 2. Probability exceeding 1.0 must fail
    with pytest.raises(ValidationError):
        PredictionPayload(
            prediction_id="p2",
            county_fips="48201",
            issue_time=now,
            valid_until=future,
            prediction_status=PredictionStatus.ISSUED,
            probability=1.05,
        )

    # 3. Ongoing episode with non-null probability must fail
    with pytest.raises(ValidationError, match="probability must be null"):
        PredictionPayload(
            prediction_id="p3",
            county_fips="48201",
            issue_time=now,
            valid_until=future,
            prediction_status=PredictionStatus.ONGOING_EPISODE,
            probability=0.0,  # ongoing is NOT 0.0% risk!
        )


def test_synthetic_fixtures_validity():
    """Ensure all synthetic fixtures pass full schema validation and serialization."""
    for fixture in [
        SYNTHETIC_OUTAGE_OBSERVATION,
        SYNTHETIC_WEATHER_OBSERVATION,
        SYNTHETIC_FEATURE_ROW,
        SYNTHETIC_LABEL_ROW,
        SYNTHETIC_PREDICTION_ISSUED,
        SYNTHETIC_PREDICTION_ONGOING,
        SYNTHETIC_REPLAY_STATE,
    ]:
        json_data = fixture.model_dump_json()
        assert len(json_data) > 0
        # Roundtrip check
        reconstructed = type(fixture).model_validate_json(json_data)
        assert reconstructed == fixture
