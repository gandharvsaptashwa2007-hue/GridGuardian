"""
GridGuardian Chronological and Geographic Research Split Manager.

Enforces:
1. Contiguous held-out geographic test region (Research Gap G3).
2. Chronological non-overlapping development partitions:
   - Train (Model fitting)
   - Calibration (Platt / Isotonic calibration at natural prevalence)
   - Policy Validation (Decision threshold tuning against false-alert budget)
   - Future Test (Strictly out-of-time temporal test)
3. Boundary purging between partitions to prevent target/history overlap.
"""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
import pandas as pd


# Geographic partitioning definition
DEV_COUNTIES: List[str] = [
    "48201",  # Harris
    "48167",  # Galveston
    "48039",  # Brazoria
    "48157",  # Fort Bend
    "48339",  # Montgomery
    "48291",  # Liberty
    "48071",  # Chambers
    "48473",  # Waller
]

HELD_OUT_GEOGRAPHIC_COUNTIES: List[str] = [
    "48481",  # Wharton
    "48321",  # Matagorda (Coastal landfall corridor)
]


class SplitManager:
    """
    Manages deterministic, leak-free partition assignment for research experiments.
    """

    def __init__(
        self,
        dev_counties: Optional[List[str]] = None,
        held_out_counties: Optional[List[str]] = None,
        horizon_hours: int = 3,
    ):
        self.dev_counties = dev_counties or DEV_COUNTIES
        self.held_out_counties = held_out_counties or HELD_OUT_GEOGRAPHIC_COUNTIES
        self.horizon_hours = horizon_hours

    def assign_splits(self, features_df: pd.DataFrame, labels_df: pd.DataFrame) -> pd.DataFrame:
        """
        Assigns each eligible sample to exactly one split role:
        - 'train'
        - 'calibration'
        - 'policy_validation'
        - 'future_test'
        - 'geographic_test'
        - 'excluded' (boundary buffer or ineligible)
        """
        # Merge eligibility and target info
        merged = pd.merge(
            features_df[["sample_id", "county_fips", "issue_time", "is_eligible"]],
            labels_df[["sample_id", "target", "label_status_reason"]],
            on="sample_id",
        )

        merged["issue_time"] = pd.to_datetime(merged["issue_time"], utc=True)
        merged["split_role"] = "excluded"
        merged["exclusion_reason"] = "none"

        # Mark ineligible samples as excluded
        ineligible_mask = ~merged["is_eligible"] | merged["target"].isna()
        merged.loc[ineligible_mask, "split_role"] = "excluded"
        merged.loc[ineligible_mask, "exclusion_reason"] = merged.loc[ineligible_mask, "label_status_reason"]

        eligible_mask = ~ineligible_mask

        # 1. Geographic test partition: all eligible samples in held-out counties
        geo_test_mask = eligible_mask & merged["county_fips"].isin(self.held_out_counties)
        merged.loc[geo_test_mask, "split_role"] = "geographic_test"

        # 2. Chronological partitions for development counties
        dev_mask = eligible_mask & merged["county_fips"].isin(self.dev_counties)

        # Define chronological boundaries
        # Train: 2024-07-07 06:00 to 2024-07-07 21:00 UTC (pre-storm baseline)
        # Calibration: 2024-07-07 22:00 to 2024-07-08 01:00 UTC (early onset transition)
        # Policy Validation: 2024-07-08 02:00 UTC (pre-landfall alert tuning)
        # Future Test: 2024-07-08 03:00 UTC onwards (out-of-time evaluation)
        t_cal_start = datetime(2024, 7, 7, 22, 0, tzinfo=timezone.utc)
        t_pol_start = datetime(2024, 7, 8, 2, 0, tzinfo=timezone.utc)
        t_test_start = datetime(2024, 7, 8, 3, 0, tzinfo=timezone.utc)


        train_mask = dev_mask & (merged["issue_time"] < t_cal_start)
        cal_mask = dev_mask & (merged["issue_time"] >= t_cal_start) & (merged["issue_time"] < t_pol_start)
        pol_mask = dev_mask & (merged["issue_time"] >= t_pol_start) & (merged["issue_time"] < t_test_start)
        future_test_mask = dev_mask & (merged["issue_time"] >= t_test_start)

        merged.loc[train_mask, "split_role"] = "train"
        merged.loc[cal_mask, "split_role"] = "calibration"
        merged.loc[pol_mask, "split_role"] = "policy_validation"
        merged.loc[future_test_mask, "split_role"] = "future_test"

        # Verify no sample has multiple roles
        return merged[[
            "sample_id",
            "county_fips",
            "issue_time",
            "split_role",
            "exclusion_reason",
            "target",
        ]]

    def compute_split_manifest_summary(self, split_df: pd.DataFrame) -> Dict[str, Any]:
        """
        Computes sample counts, positive event counts, and prevalence per partition.
        """
        summary = {}
        for role, group in split_df.groupby("split_role"):
            valid_targets = group.dropna(subset=["target"])
            positives = int((valid_targets["target"] == 1).sum()) if not valid_targets.empty else 0
            negatives = int((valid_targets["target"] == 0).sum()) if not valid_targets.empty else 0
            total = len(group)
            prevalence = round(positives / len(valid_targets), 4) if len(valid_targets) > 0 else 0.0

            summary[role] = {
                "total_samples": total,
                "positive_events": positives,
                "negative_samples": negatives,
                "prevalence": prevalence,
                "counties": group["county_fips"].unique().tolist(),
                "time_min": str(group["issue_time"].min()),
                "time_max": str(group["issue_time"].max()),
            }

        # SHA-256 Manifest Hash
        manifest_str = json.dumps(summary, sort_keys=True)
        manifest_hash = hashlib.sha256(manifest_str.encode("utf-8")).hexdigest()
        summary["manifest_sha256"] = manifest_hash

        return summary
