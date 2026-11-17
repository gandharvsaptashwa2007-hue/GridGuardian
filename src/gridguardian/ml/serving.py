"""
GridGuardian Live Model Serving Adapter.

Loads trusted local model bundles and executes schema-validated inference.
Integrates:
- Pre-fitted Platt Sigmoid Calibrator
- Decision Alert Policy & Risk Bands
- TreeSHAP Local Attributions
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Any, Optional
import joblib
import pandas as pd
import numpy as np

from gridguardian.contracts.schemas import (
    FeatureRow,
    PredictionPayload,
    PredictionStatus,
    RiskBand,
    QualityStatus,
    ForecastMode,
)
from gridguardian.ml.explainability import ModelExplainer


class ModelServer:
    """
    Manages trusted model loading, schema verification, and live snapshot prediction.
    """

    def __init__(self, model_bundle_path: Optional[Path] = None):
        self.bundle_path = Path(model_bundle_path or "artifacts/models/xgb_calibrated_v1.0.0.joblib")
        self.bundle: Optional[Dict[str, Any]] = None
        self.explainer: Optional[ModelExplainer] = None
        self.is_ready = False

        if self.bundle_path.exists():
            self.load_bundle()

    def load_bundle(self) -> bool:
        """Loads and verifies the frozen model bundle."""
        if not self.bundle_path.exists():
            return False

        self.bundle = joblib.load(self.bundle_path)
        base_xgb = self.bundle["calibrator"].base_model
        self.explainer = ModelExplainer(base_xgb, model_version=self.bundle["model_version"])
        self.is_ready = True
        return True

    def predict_snapshot(
        self,
        feature_row: FeatureRow,
        run_id: str = "default_run",
        scenario_id: str = "historical_actual",
    ) -> PredictionPayload:
        """
        Executes inference for a single county feature snapshot.
        Enforces:
        - If is_eligible is False and reason is ongoing_episode, prediction_status is ONGOING_EPISODE, probability is None.
        - If is_eligible is False and reason is washout_recovery, prediction_status is INELIGIBLE, probability is None.
        - If missing_weather_flag is True, flags data_quality as DEGRADED or UNAVAILABLE.
        """
        issue_time = feature_row.issue_time
        valid_until = issue_time + timedelta(hours=feature_row.horizon_hours)
        pred_id = f"pred_{feature_row.sample_id}"

        # 1. Handle ineligibility
        if not feature_row.is_eligible:
            reason = feature_row.ineligibility_reason or "ineligible"
            status = PredictionStatus.ONGOING_EPISODE if reason == "ongoing_episode" else PredictionStatus.INELIGIBLE

            return PredictionPayload(
                prediction_id=pred_id,
                run_id=run_id,
                scenario_id=scenario_id,
                county_fips=feature_row.county_fips,
                issue_time=issue_time,
                valid_until=valid_until,
                horizon_hours=feature_row.horizon_hours,
                probability=None,
                risk_band=None,
                prediction_status=status,
                data_quality=QualityStatus.OK,
                status_reason=f"County is ineligible for onset forecasting: {reason}",
                model_version=self.bundle["model_version"] if self.bundle else "v1.0.0",
                feature_schema_version=feature_row.feature_schema_version,
                policy_version=self.bundle["policy"].policy_version if self.bundle else "policy_v1",
                mode=ForecastMode.HISTORICAL_REPLAY,
            )

        # 2. Extract ordered feature vector as float64 DataFrame
        feature_cols = self.bundle["features"]
        row_dict = feature_row.model_dump()
        feature_vals = {}
        for col in feature_cols:
            val = row_dict.get(col)
            feature_vals[col] = float(val) if val is not None and not pd.isna(val) else np.nan

        feature_df = pd.DataFrame([feature_vals], dtype=float)


        # 3. Predict calibrated probability
        calibrator = self.bundle["calibrator"]
        policy = self.bundle["policy"]
        prob = float(calibrator.predict_calibrated_proba(feature_df)[0])
        risk_band = policy.assign_risk_band(prob)

        # 4. Compute TreeSHAP explanation
        explanation = None
        if self.explainer:
            explanation = self.explainer.explain_snapshot(feature_df, feature_row.sample_id, top_k=4)

        # 5. Determine input quality
        data_quality = QualityStatus.DEGRADED if feature_row.missing_weather_flag else QualityStatus.OK

        return PredictionPayload(
            prediction_id=pred_id,
            run_id=run_id,
            scenario_id=scenario_id,
            county_fips=feature_row.county_fips,
            issue_time=issue_time,
            valid_until=valid_until,
            horizon_hours=feature_row.horizon_hours,
            probability=round(prob, 4),
            risk_band=risk_band,
            prediction_status=PredictionStatus.ISSUED,
            data_quality=data_quality,
            status_reason="Forecast issued successfully under calibrated policy.",
            latest_input_time=issue_time - timedelta(minutes=feature_row.max_weather_age_minutes or 0),
            max_input_age_minutes=feature_row.max_weather_age_minutes,
            model_version=self.bundle["model_version"],
            feature_schema_version=feature_row.feature_schema_version,
            policy_version=policy.policy_version,
            mode=ForecastMode.HISTORICAL_REPLAY,
            explanation=explanation,
        )
