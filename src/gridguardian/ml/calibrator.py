"""
GridGuardian Probability Calibration and Alert Policy Module.

Implements:
1. Platt Sigmoid Calibration fitted on separate calibration partition (Research Gap G2).
2. Alert Policy threshold tuning under declared false-alert budget.
3. Categorical risk band assignment (low, watch, high).
"""

from typing import Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression

from gridguardian.contracts.schemas import RiskBand


class CalibratedForecaster:
    """
    Wraps an underlying classifier with a post-hoc probability calibrator
    fitted on an independent calibration block at natural prevalence.
    """

    def __init__(self, base_model: Any, method: str = "sigmoid"):
        self.base_model = base_model
        self.method = method  # 'sigmoid' (Platt) or 'isotonic'
        self.calibrator = None
        self.is_fitted = False

    def fit_base(self, X_train: pd.DataFrame, y_train: pd.Series) -> "CalibratedForecaster":
        """Fit the underlying base classifier on training data."""
        self.base_model.fit(X_train, y_train)
        return self

    def fit_calibration(self, X_cal: pd.DataFrame, y_cal: pd.Series) -> "CalibratedForecaster":
        """
        Fits post-hoc calibrator on separate calibration split.
        Must use natural class prevalence (NO oversampling).
        """
        raw_probs = self.base_model.predict_proba(X_cal)[:, 1]
        y_cal_arr = np.asarray(y_cal, dtype=int)

        if self.method == "sigmoid":
            # Platt scaling: fit univariate logistic regression on uncalibrated probabilities
            # Using log-odds transform of raw probability
            eps = 1e-6
            clipped_p = np.clip(raw_probs, eps, 1.0 - eps)
            logits = np.log(clipped_p / (1.0 - clipped_p)).reshape(-1, 1)

            lr = LogisticRegression(C=1.0, solver="lbfgs")
            lr.fit(logits, y_cal_arr)
            self.calibrator = lr
        elif self.method == "isotonic":
            iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
            iso.fit(raw_probs, y_cal_arr)
            self.calibrator = iso
        else:
            raise ValueError(f"Unknown calibration method: {self.method}")

        self.is_fitted = True
        return self

    def predict_raw_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Returns raw uncalibrated probabilities from base model."""
        return self.base_model.predict_proba(X)[:, 1]

    def predict_calibrated_proba(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predicts calibrated probability strictly in [0.0, 1.0].
        If not yet calibrated, falls back safely to raw probabilities.
        """
        raw_probs = self.predict_raw_proba(X)
        if not self.is_fitted or self.calibrator is None:
            return raw_probs

        if self.method == "sigmoid":
            eps = 1e-6
            clipped_p = np.clip(raw_probs, eps, 1.0 - eps)
            logits = np.log(clipped_p / (1.0 - clipped_p)).reshape(-1, 1)
            cal_probs = self.calibrator.predict_proba(logits)[:, 1]
        else:
            cal_probs = self.calibrator.predict(raw_probs)

        return np.clip(cal_probs, 0.0, 1.0)


class AlertPolicy:
    """
    Translates calibrated probabilities into operational decision alerts and risk bands.
    """

    def __init__(
        self,
        alert_threshold: float = 0.50,
        watch_threshold: float = 0.25,
        high_threshold: float = 0.60,
        policy_version: str = "policy_v1",
    ):
        self.alert_threshold = alert_threshold
        self.watch_threshold = watch_threshold
        self.high_threshold = high_threshold
        self.policy_version = policy_version

    def assign_risk_band(self, probability: Optional[float]) -> Optional[RiskBand]:
        """Maps probability to RiskBand enum or None."""
        if probability is None or np.isnan(probability):
            return None
        if probability >= self.high_threshold:
            return RiskBand.HIGH
        elif probability >= self.watch_threshold:
            return RiskBand.WATCH
        else:
            return RiskBand.LOW

    def tune_threshold_on_validation(
        self,
        y_val: np.ndarray,
        val_probs: np.ndarray,
        max_false_alert_rate: float = 0.15,
    ) -> float:
        """
        Selects optimal alert threshold meeting a false-alert budget on policy validation split.
        """
        best_thresh = 0.50
        best_recall = -1.0

        for candidate in np.linspace(0.1, 0.9, 81):
            preds = (val_probs >= candidate).astype(int)
            tn = np.sum((y_val == 0) & (preds == 0))
            fp = np.sum((y_val == 0) & (preds == 1))
            tp = np.sum((y_val == 1) & (preds == 1))
            fn = np.sum((y_val == 1) & (preds == 0))

            far = (fp / (fp + tn)) if (fp + tn) > 0 else 0.0
            rec = (tp / (tp + fn)) if (tp + fn) > 0 else 0.0

            if far <= max_false_alert_rate and rec > best_recall:
                best_recall = rec
                best_thresh = candidate

        self.alert_threshold = round(float(best_thresh), 3)
        return self.alert_threshold
