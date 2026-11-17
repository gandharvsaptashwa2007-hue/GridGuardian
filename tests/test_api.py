"""
Integration tests for GridGuardian FastAPI endpoints.
"""

from fastapi.testclient import TestClient
from apps.api.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "GridGuardian" in data["app"]


def test_readiness_fixture_mode():
    response = client.get("/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["ready"] is True
    assert data["mode"] == "fixture_development"


def test_forecasts_endpoint():
    response = client.get("/api/v1/forecasts")
    assert response.status_code == 200
    forecasts = response.json()
    assert len(forecasts) >= 2
    # Ensure one issued and one ongoing
    statuses = [f["prediction_status"] for f in forecasts]
    assert "issued" in statuses
    assert "ongoing_episode" in statuses


def test_explanation_endpoint():
    # Valid prediction id
    response = client.get("/api/v1/forecasts/pred_48201_20240708T120000Z/explanation")
    assert response.status_code == 200
    data = response.json()
    assert data["scale"] == "log_odds"
    assert len(data["top_contributions"]) > 0

    # Nonexistent prediction id
    not_found_resp = client.get("/api/v1/forecasts/nonexistent_id/explanation")
    assert not_found_resp.status_code == 404


def test_counties_endpoint():
    response = client.get("/api/v1/counties")
    assert response.status_code == 200
    counties = response.json()
    assert len(counties) == 10
    assert any(c["fips"] == "48201" for c in counties)


def test_evaluation_endpoints():
    # 1. Metrics endpoint
    resp_metrics = client.get("/api/v1/evaluation/metrics")
    assert resp_metrics.status_code == 200
    metrics = resp_metrics.json()
    assert "candidate_calibrated_xgboost" in metrics
    assert "future_test" in metrics["candidate_calibrated_xgboost"]
    assert "brier_score" in metrics["candidate_calibrated_xgboost"]["future_test"]

    # 2. Stress benchmark endpoint
    resp_stress = client.get("/api/v1/evaluation/stress-benchmark")
    assert resp_stress.status_code == 200
    stress = resp_stress.json()
    assert "historical_actual" in stress
    assert "delayed_weather_120m" in stress
    assert stress["delayed_weather_120m"]["mean_lead_time_hours"] < stress["historical_actual"]["mean_lead_time_hours"]

