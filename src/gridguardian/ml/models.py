"""
GridGuardian Model Architectures and Baselines.

Implements:
1. Weighted Logistic Regression baseline (with leakage-free imputer/scaler)
2. Unweighted XGBoost baseline
3. Class-Weighted XGBoost (core model for rare outage onset forecasting)
"""

from typing import Dict, Any, Optional
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier


class WeightedLogisticRegression(BaseEstimator, ClassifierMixin):
    """
    Standardized, imputed, class-weighted Logistic Regression baseline.
    Fits imputer and scaler strictly on training data.
    """

    def __init__(self, c_param: float = 1.0, random_state: int = 42):
        self.c_param = c_param
        self.random_state = random_state
        self.pipeline: Optional[Pipeline] = None

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "WeightedLogisticRegression":
        self.pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "clf",
                LogisticRegression(
                    C=self.c_param,
                    class_weight="balanced",
                    random_state=self.random_state,
                    max_iter=1000,
                ),
            ),
        ])
        self.pipeline.fit(X, y)
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return self.pipeline.predict_proba(X)

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return self.pipeline.predict(X)


class OutageXGBoost(BaseEstimator, ClassifierMixin):
    """
    Class-weighted or unweighted XGBoost model with native missing value handling.
    """

    def __init__(
        self,
        weighted: bool = True,
        n_estimators: int = 80,
        max_depth: int = 3,
        learning_rate: float = 0.05,
        subsample: float = 0.8,
        colsample_bytree: float = 0.8,
        random_state: int = 42,
    ):
        self.weighted = weighted
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.subsample = subsample
        self.colsample_bytree = colsample_bytree
        self.random_state = random_state
        self.model: Optional[XGBClassifier] = None

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "OutageXGBoost":
        y_arr = np.asarray(y, dtype=int)
        n_pos = np.sum(y_arr)
        n_neg = len(y_arr) - n_pos

        # Calculate imbalance weight
        scale_pos = (n_neg / n_pos) if (self.weighted and n_pos > 0) else 1.0

        self.model = XGBClassifier(
            n_estimators=self.n_estimators,
            max_depth=self.max_depth,
            learning_rate=self.learning_rate,
            subsample=self.subsample,
            colsample_bytree=self.colsample_bytree,
            scale_pos_weight=scale_pos,
            random_state=self.random_state,
            eval_metric="logloss",
        )
        self.model.fit(X, y_arr)
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return self.model.predict_proba(X)

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return self.model.predict(X)
