"""
Canonical Dataset Loader for Member 2 (ML) and Member 3 (Backend/Replay).

Provides clean extraction of feature matrices (X) and supervisory targets (y)
with support for feature group ablations and test-label access protection.
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np

# Canonical predictor feature columns in exact fixed order
CORE_PREDICTOR_FEATURES: List[str] = [
    # Local current weather
    "wind_speed",
    "wind_gust",
    "precipitation_1h",
    "temperature",
    "surface_pressure",
    # Local weather history
    "wind_speed_max_3h",
    "wind_gust_max_3h",
    "precipitation_sum_3h",
    "pressure_trend_3h",
    # Local outage history
    "recent_outage_max_below_thresh",
    # Neighborhood spatial weather
    "neighbor_wind_gust_max",
    "neighbor_precip_sum_3h_mean",
    "neighbor_pressure_trend_mean",
    # Freshness
    "max_weather_age_minutes",
]

NEIGHBORHOOD_FEATURES: List[str] = [
    "neighbor_wind_gust_max",
    "neighbor_precip_sum_3h_mean",
    "neighbor_pressure_trend_mean",
]

OUTAGE_HISTORY_FEATURES: List[str] = [
    "recent_outage_max_below_thresh",
]


class DatasetLoader:
    """
    Standard interface for loading split matrices and applying experimental ablations.
    """

    def __init__(self, data_processed_dir: Path):
        self.data_dir = Path(data_processed_dir)
        self.features_path = self.data_dir / "pilot_features.parquet"
        self.labels_path = self.data_dir / "pilot_labels.parquet"
        self.splits_path = self.data_dir / "split_manifest.parquet"

        self._features_df: Optional[pd.DataFrame] = None
        self._labels_df: Optional[pd.DataFrame] = None
        self._splits_df: Optional[pd.DataFrame] = None

    def _ensure_loaded(self):
        if self._features_df is None:
            if not self.features_path.exists():
                raise FileNotFoundError(f"Missing feature release at {self.features_path}")
            self._features_df = pd.read_parquet(self.features_path)

        if self._labels_df is None:
            if not self.labels_path.exists():
                raise FileNotFoundError(f"Missing label release at {self.labels_path}")
            self._labels_df = pd.read_parquet(self.labels_path)

        if self._splits_df is None:
            if not self.splits_path.exists():
                raise FileNotFoundError(f"Missing split manifest at {self.splits_path}")
            self._splits_df = pd.read_parquet(self.splits_path)

    def get_feature_names(self, ablation_setting: str = "all_features") -> List[str]:
        """
        Returns list of feature names for a given ablation configuration.
        """
        if ablation_setting == "all_features":
            return list(CORE_PREDICTOR_FEATURES)
        elif ablation_setting == "local_only":
            # Remove neighborhood spatial features
            return [f for f in CORE_PREDICTOR_FEATURES if f not in NEIGHBORHOOD_FEATURES]
        elif ablation_setting == "no_outage_history":
            # Remove sub-threshold outage counts
            return [f for f in CORE_PREDICTOR_FEATURES if f not in OUTAGE_HISTORY_FEATURES]
        else:
            raise ValueError(f"Unknown ablation setting: {ablation_setting}")

    def load_split(
        self,
        split_role: str,
        ablation_setting: str = "all_features",
        allow_test_labels: bool = False,
    ) -> Tuple[pd.DataFrame, Optional[pd.Series], pd.DataFrame]:
        """
        Loads feature matrix X, target series y, and sample metadata for a partition.

        Args:
            split_role: 'train', 'calibration', 'policy_validation', 'future_test', or 'geographic_test'.
            ablation_setting: 'all_features', 'local_only', or 'no_outage_history'.
            allow_test_labels: Must be True to retrieve ground truth targets for test splits.

        Returns:
            X: Feature DataFrame of shape (n_samples, n_features)
            y: Target Series of shape (n_samples,), or None if test labels are sealed
            metadata: Sample metadata DataFrame (sample_id, county_fips, issue_time)
        """
        self._ensure_loaded()

        valid_roles = ["train", "calibration", "policy_validation", "future_test", "geographic_test"]
        if split_role not in valid_roles:
            raise ValueError(f"Invalid split_role '{split_role}'. Must be one of {valid_roles}")

        # Filter split
        split_samples = self._splits_df[self._splits_df["split_role"] == split_role]
        if split_samples.empty:
            raise ValueError(f"No samples found for split role '{split_role}'.")

        # Merge with features and labels
        merged = pd.merge(split_samples, self._features_df, on="sample_id", suffixes=("", "_feat"))

        feature_cols = self.get_feature_names(ablation_setting)
        X = merged[feature_cols].copy()
        metadata = merged[["sample_id", "county_fips", "issue_time"]].copy()

        # Target handling & label sealing
        is_test_split = split_role in ["future_test", "geographic_test"]
        if is_test_split and not allow_test_labels:
            y = None
        else:
            y = merged["target"].astype(int).copy()

        return X, y, metadata
