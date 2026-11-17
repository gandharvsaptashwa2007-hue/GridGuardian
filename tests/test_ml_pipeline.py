"""
Unit and integration tests for Member 2 ML, Calibration, and Explainability.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import joblib

from gridguardian.evaluation.probability import compute_probability_metrics, compute_prevalence_baseline
from gridguardian.ml.models import WeightedLogisticRegression, OutageXGBoost
from gridguardian.ml.calibrator import CalibratedForecaster, AlertPolicy
from gridguardian.ml.explainability import ModelExplainer
from gridguardian.contracts.schemas import ExplanationPayload, RiskBand


def test_brier_score_and_ece_computation():
    """
    Verify hand-calculated Brier score and ECE behavior.
    If true targets are [1, 0, 1, 0] and predictions are [0.9, 0.1, 0.8, 0.2]:
    Brier = ((0.9-1)^2 + (0.1-0)^2 + (0.8-1)^2 + (0.2-0)^2) / 4
          = (0.01 + 0.01 + 0.04 + 0.04) / 4 = 0.10 / 4 = 0.025.
    """
    y_true = np.array([1, 0, 1, 0])
    y_prob = np.array([0.9, 0.1, 0.8, 0.2])

    metrics = compute_probability_metrics(y_true, y_prob, threshold=0.5, n_bins=5)
    assert abs(metrics["brier_score"] - 0.025) < 1e-3
    assert metrics["average_precision"] == 1.0
    assert metrics["ece"] is not None
    assert metrics["confusion"]["tp"] == 2
    assert metrics["confusion"]["fp"] == 0


def test_calibrated_forecaster_sigmoid():
    """Verify Platt scaling calibrator fits and bounds outputs in [0.0, 1.0]."""
    np.random.seed(42)
    X_train = pd.DataFrame({"feat1": np.random.randn(50), "feat2": np.random.randn(50)})
    y_train = pd.Series(np.random.choice([0, 1], size=50, p=[0.8, 0.2]))

    X_cal = pd.DataFrame({"feat1": np.random.randn(20), "feat2": np.random.randn(20)})
    y_cal = pd.Series(np.random.choice([0, 1], size=20, p=[0.8, 0.2]))

    base_xgb = OutageXGBoost(weighted=True, n_estimators=10)
    calibrator = CalibratedForecaster(base_xgb, method="sigmoid")

    # Fit base and calibrator
    calibrator.fit_base(X_train, y_train)
    calibrator.fit_calibration(X_cal, y_cal)

    preds = calibrator.predict_calibrated_proba(X_cal)
    assert len(preds) == 20
    assert (preds >= 0.0).all() and (preds <= 1.0).all()


def test_alert_policy_risk_bands():
    """Verify AlertPolicy maps probabilities to RiskBand enums."""
    policy = AlertPolicy(watch_threshold=0.25, high_threshold=0.60)

    assert policy.assign_risk_band(0.10) == RiskBand.LOW
    assert policy.assign_risk_band(0.35) == RiskBand.WATCH
    assert policy.assign_risk_band(0.75) == RiskBand.HIGH
    assert policy.assign_risk_band(None) is None


def test_treeshap_explanation_generation():
    """Verify TreeSHAP generates schema-compliant ExplanationPayload."""
    np.random.seed(42)
    cols = ["wind_speed", "wind_gust", "surface_pressure", "neighbor_wind_gust_max"]
    X = pd.DataFrame(np.random.uniform(10, 50, size=(30, 4)), columns=cols)
    y = pd.Series(np.random.choice([0, 1], size=30, p=[0.7, 0.3]))

    xgb = OutageXGBoost(weighted=True, n_estimators=15)
    xgb.fit(X, y)

    explainer = ModelExplainer(xgb)
    payload = explainer.explain_snapshot(X.iloc[[0]], sample_id="test_sample_01", top_k=2)

    assert isinstance(payload, ExplanationPayload)
    assert payload.scale == "log_odds"
    assert len(payload.top_contributions) == 2
    assert payload.top_contributions[0].feature_group in ["wind", "pressure_temp", "neighborhood"]


def test_trained_model_bundle_serving():
    """Verify the saved joblib model bundle can be loaded and predict live snapshots."""
    bundle_path = Path("artifacts/models/xgb_calibrated_v1.0.0.joblib")
    if not bundle_path.exists():
        pytest.skip("Model bundle not yet generated.")

    bundle = joblib.load(bundle_path)
    assert "calibrator" in bundle
    assert "policy" in bundle
    assert "features" in bundle

    calibrator = bundle["calibrator"]
    policy = bundle["policy"]

    # Create dummy 1-row feature DataFrame with correct feature names
    dummy_input = pd.DataFrame([{f: 10.0 for f in bundle["features"]}])
    prob = float(calibrator.predict_calibrated_proba(dummy_input)[0])

    assert 0.0 <= prob <= 1.0
    band = policy.assign_risk_band(prob)
    assert band in [RiskBand.LOW, RiskBand.WATCH, RiskBand.HIGH]
