"""
Integration and system tests for Member 3: Storage, Replay Engine, and Event Evaluator.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from gridguardian.contracts.schemas import (
    PredictionPayload,
    PredictionStatus,
    RiskBand,
    QualityStatus,
    ForecastMode,
    EventRecord,
)
from gridguardian.storage.database import DatabaseRepository
from gridguardian.ml.serving import ModelServer
from gridguardian.replay.engine import ReplayEngine
from gridguardian.evaluation.events import evaluate_event_detection
from apps.api.main import app

client = TestClient(app)


def test_database_idempotent_writes(tmp_path):
    """Saving the same (run, scenario, county, issue_time) forecast must update, not duplicate."""
    repo = DatabaseRepository(db_path=tmp_path / "test.db")
    now = datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc)
    future = now + timedelta(hours=3)

    pred1 = PredictionPayload(
        prediction_id="pred_test_01",
        run_id="run_a",
        scenario_id="scen_a",
        county_fips="48201",
        issue_time=now,
        valid_until=future,
        probability=0.45,
        risk_band=RiskBand.WATCH,
        prediction_status=PredictionStatus.ISSUED,
    )
    repo.save_prediction(pred1)

    preds_loaded = repo.get_predictions(run_id="run_a")
    assert len(preds_loaded) == 1
    assert preds_loaded[0].probability == 0.45

    # Update probability on same compound key
    pred2 = PredictionPayload(
        prediction_id="pred_test_01",
        run_id="run_a",
        scenario_id="scen_a",
        county_fips="48201",
        issue_time=now,
        valid_until=future,
        probability=0.75,
        risk_band=RiskBand.HIGH,
        prediction_status=PredictionStatus.ISSUED,
    )
    repo.save_prediction(pred2)

    # Must still be exactly 1 row, with updated probability
    preds_updated = repo.get_predictions(run_id="run_a")
    assert len(preds_updated) == 1
    assert preds_updated[0].probability == 0.75
    assert preds_updated[0].risk_band == RiskBand.HIGH


def test_canonical_event_evaluator():
    """Verify alert-to-episode matching, lead-time computation, and false alert accounting."""
    t_base = datetime(2024, 7, 8, 12, 0, tzinfo=timezone.utc)

    # 1 Ground truth episode in Harris County at 14:00 UTC
    events = [
        EventRecord(
            event_id="EVT_48201_001",
            county_fips="48201",
            threshold_crossing_time=t_base + timedelta(hours=2),  # 14:00
            confirmation_time=t_base + timedelta(hours=2, minutes=15),
            peak_customers_out=1500,
        )
    ]

    # Forecasts:
    # Alert 1: Issued at 12:00 UTC (valid until 15:00) -> Correct alert, lead time = 2.0h
    # Alert 2: Issued at 13:00 UTC in Galveston (48167) where no event happened -> False alert!
    predictions = [
        PredictionPayload(
            prediction_id="p1",
            run_id="test_run",
            scenario_id="actual",
            county_fips="48201",
            issue_time=t_base,
            valid_until=t_base + timedelta(hours=3),
            probability=0.65,
            risk_band=RiskBand.HIGH,
            prediction_status=PredictionStatus.ISSUED,
        ),
        PredictionPayload(
            prediction_id="p2",
            run_id="test_run",
            scenario_id="actual",
            county_fips="48167",
            issue_time=t_base + timedelta(hours=1),
            valid_until=t_base + timedelta(hours=4),
            probability=0.70,
            risk_band=RiskBand.HIGH,
            prediction_status=PredictionStatus.ISSUED,
        ),
    ]

    eval_results = evaluate_event_detection(predictions, events, alert_threshold=0.50)

    assert eval_results["total_ground_truth_events"] == 1
    assert eval_results["detected_events"] == 1
    assert eval_results["event_recall"] == 1.0
    assert eval_results["mean_lead_time_hours"] == 2.0
    assert eval_results["false_alerts_count"] == 1
    assert eval_results["total_alerts_issued"] == 2


def test_replay_api_lifecycle():
    """Verify Replay API creation, stepping, and forecast queries."""
    # Create a replay run
    create_resp = client.post(
        "/api/v1/replays",
        json={"run_id": "test_api_replay", "scenario_id": "historical_actual"},
    )
    assert create_resp.status_code == 201
    state = create_resp.json()
    assert state["run_id"] == "test_api_replay"
    assert state["clock_state"] == "initialized"

    # Step the clock forward 1 hour
    step_resp = client.post(
        "/api/v1/replays/test_api_replay/control",
        json={"action": "step"},
    )
    assert step_resp.status_code == 200
    stepped_state = step_resp.json()
    assert stepped_state["current_step"] == 1
    assert stepped_state["clock_state"] == "running"

    # Query forecasts as of current clock
    forecast_resp = client.get("/api/v1/forecasts?run_id=test_api_replay")
    assert forecast_resp.status_code == 200
    forecasts = forecast_resp.json()
    assert len(forecasts) > 0
