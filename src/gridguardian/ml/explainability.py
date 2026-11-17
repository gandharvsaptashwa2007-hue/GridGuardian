"""
GridGuardian TreeSHAP Explainability and Attribution Module.

Computes local and global Shapley values using TreeSHAP:
- Reflects model predictive associations (does NOT claim physical causation).
- Groups features into intuitive physical categories:
  - wind (local wind and gusts)
  - precipitation (rain accumulations)
  - pressure_temp (barometric drop and temperature)
  - history (sub-threshold local outage history)
  - neighborhood (spatial weather from adjacent counties)
"""

from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd
import shap

from gridguardian.contracts.schemas import (
    FeatureContribution,
    ExplanationPayload,
    QualityStatus,
)


FEATURE_DISPLAY_NAMES: Dict[str, str] = {
    "wind_speed": "Local Sustained Wind",
    "wind_gust": "Local Wind Gust",
    "precipitation_1h": "Local Hourly Rainfall",
    "temperature": "Ambient Air Temperature",
    "surface_pressure": "Surface Barometric Pressure",
    "wind_speed_max_3h": "Local 3h Max Wind Speed",
    "wind_gust_max_3h": "Local 3h Peak Gust",
    "precipitation_sum_3h": "Local 3h Rain Accumulation",
    "pressure_trend_3h": "Local 3h Pressure Trend",
    "recent_outage_max_below_thresh": "Recent Sub-Threshold Outages",
    "neighbor_wind_gust_max": "Neighbor County Peak Gust",
    "neighbor_precip_sum_3h_mean": "Neighbor County 3h Mean Rain",
    "neighbor_pressure_trend_mean": "Neighbor County Mean Pressure Drop",
    "max_weather_age_minutes": "Weather Data Observation Age",
}

FEATURE_GROUP_MAPPING: Dict[str, str] = {
    "wind_speed": "wind",
    "wind_gust": "wind",
    "precipitation_1h": "precipitation",
    "temperature": "pressure_temp",
    "surface_pressure": "pressure_temp",
    "wind_speed_max_3h": "wind",
    "wind_gust_max_3h": "wind",
    "precipitation_sum_3h": "precipitation",
    "pressure_trend_3h": "pressure_temp",
    "recent_outage_max_below_thresh": "history",
    "neighbor_wind_gust_max": "neighborhood",
    "neighbor_precip_sum_3h_mean": "neighborhood",
    "neighbor_pressure_trend_mean": "neighborhood",
    "max_weather_age_minutes": "freshness",
}


class ModelExplainer:
    """
    Computes local and global TreeSHAP explanations for XGBoost models.
    """

    def __init__(self, xgb_model: Any, model_version: str = "xgb_calibrated_v1.0.0"):
        self.xgb_model = xgb_model
        self.model_version = model_version
        # Initialize shap TreeExplainer on underlying booster
        raw_booster = getattr(xgb_model, "model", xgb_model)
        self.explainer = shap.TreeExplainer(raw_booster)

    def explain_snapshot(
        self,
        feature_row_df: pd.DataFrame,
        sample_id: str,
        top_k: int = 4,
    ) -> ExplanationPayload:
        """
        Produces local ExplanationPayload for a single forecast sample.
        """
        shap_values = self.explainer.shap_values(feature_row_df)

        # Handle 1D or 2D shap values
        if isinstance(shap_values, list):
            sv = shap_values[1][0] if len(shap_values) > 1 else shap_values[0][0]
        elif len(shap_values.shape) == 2:
            sv = shap_values[0]
        else:
            sv = shap_values

        base_val = float(self.explainer.expected_value if not isinstance(self.explainer.expected_value, (list, np.ndarray)) else self.explainer.expected_value[0])

        feature_cols = feature_row_df.columns.tolist()
        contributions = []

        for idx, col in enumerate(feature_cols):
            val = float(feature_row_df.iloc[0][col]) if pd.notna(feature_row_df.iloc[0][col]) else None
            attr = float(sv[idx])
            contributions.append({
                "feature_name": col,
                "display_name": FEATURE_DISPLAY_NAMES.get(col, col),
                "feature_group": FEATURE_GROUP_MAPPING.get(col, "other"),
                "feature_value": val,
                "attribution": round(attr, 4),
                "abs_attr": abs(attr),
            })

        # Sort by absolute attribution
        contributions.sort(key=lambda x: x["abs_attr"], reverse=True)
        top = contributions[:top_k]
        residual = sum(c["attribution"] for c in contributions[top_k:])

        top_contrib_objects = [
            FeatureContribution(
                feature_name=c["feature_name"],
                display_name=c["display_name"],
                feature_group=c["feature_group"],
                feature_value=c["feature_value"],
                attribution=c["attribution"],
            )
            for c in top
        ]

        return ExplanationPayload(
            explanation_id=f"exp_{sample_id}",
            target_model_version=self.model_version,
            scale="log_odds",
            base_value=round(base_val, 4),
            top_contributions=top_contrib_objects,
            other_features_residual=round(float(residual), 4),
            explanation_quality=QualityStatus.OK,
        )

    def compute_global_importance(self, X: pd.DataFrame) -> pd.DataFrame:
        """
        Computes mean absolute SHAP value per feature across dataset X.
        """
        shap_vals = self.explainer.shap_values(X)
        if isinstance(shap_vals, list):
            vals = shap_vals[1] if len(shap_vals) > 1 else shap_vals[0]
        else:
            vals = shap_vals

        mean_abs = np.mean(np.abs(vals), axis=0)
        imp_df = pd.DataFrame({
            "feature_name": X.columns,
            "feature_group": [FEATURE_GROUP_MAPPING.get(f, "other") for f in X.columns],
            "mean_abs_shap": np.round(mean_abs, 4),
        }).sort_values(by="mean_abs_shap", ascending=False).reset_index(drop=True)

        return imp_df
