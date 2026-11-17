"""
Tests for Member 1 Phase 5 & 6: Research Splits and DatasetLoader.
"""

from pathlib import Path
import pandas as pd
import pytest

from gridguardian.data.splits import SplitManager, HELD_OUT_GEOGRAPHIC_COUNTIES, DEV_COUNTIES
from gridguardian.data.loader import DatasetLoader, CORE_PREDICTOR_FEATURES, NEIGHBORHOOD_FEATURES
from gridguardian.data.pilot import run_pilot_pipeline


@pytest.fixture(scope="module")
def prepared_pipeline_dir(tmp_path_factory):
    base_dir = tmp_path_factory.mktemp("split_test_data")
    run_pilot_pipeline(base_dir, dry_run=False)
    return base_dir


def test_split_disjointness_and_coverage(prepared_pipeline_dir):
    """
    Every sample must be assigned to exactly one split role.
    No sample may be duplicated or belong to multiple splits.
    """
    processed_dir = prepared_pipeline_dir / "data" / "processed"
    splits_df = pd.read_parquet(processed_dir / "split_manifest.parquet")

    # 1. Unique sample_ids
    assert splits_df["sample_id"].is_unique

    # 2. Roles present
    roles = set(splits_df["split_role"].unique())
    assert {"train", "calibration", "policy_validation", "future_test", "geographic_test", "excluded"}.issubset(roles)


def test_geographic_isolation(prepared_pipeline_dir):
    """
    Held-out geographic counties must NEVER appear in training, calibration, or policy validation.
    """
    processed_dir = prepared_pipeline_dir / "data" / "processed"
    splits_df = pd.read_parquet(processed_dir / "split_manifest.parquet")

    training_roles = ["train", "calibration", "policy_validation"]
    dev_split_samples = splits_df[splits_df["split_role"].isin(training_roles)]

    # None of the development split samples can be from held-out counties
    for held_out_fips in HELD_OUT_GEOGRAPHIC_COUNTIES:
        assert (dev_split_samples["county_fips"] == held_out_fips).sum() == 0

    # Geographic test split must ONLY contain held-out counties
    geo_test_samples = splits_df[splits_df["split_role"] == "geographic_test"]
    assert all(fips in HELD_OUT_GEOGRAPHIC_COUNTIES for fips in geo_test_samples["county_fips"])


def test_chronological_ordering(prepared_pipeline_dir):
    """
    Train partition must strictly precede calibration, which precedes policy, which precedes future_test.
    """
    processed_dir = prepared_pipeline_dir / "data" / "processed"
    splits_df = pd.read_parquet(processed_dir / "split_manifest.parquet")

    train_max = splits_df[splits_df["split_role"] == "train"]["issue_time"].max()
    cal_min = splits_df[splits_df["split_role"] == "calibration"]["issue_time"].min()
    cal_max = splits_df[splits_df["split_role"] == "calibration"]["issue_time"].max()
    pol_min = splits_df[splits_df["split_role"] == "policy_validation"]["issue_time"].min()
    pol_max = splits_df[splits_df["split_role"] == "policy_validation"]["issue_time"].max()
    test_min = splits_df[splits_df["split_role"] == "future_test"]["issue_time"].min()

    assert train_max <= cal_min
    assert cal_max <= pol_min
    assert pol_max <= test_min


def test_dataset_loader_interfaces(prepared_pipeline_dir):
    """
    DatasetLoader correctly loads X, y and handles feature ablations and test-label sealing.
    """
    processed_dir = prepared_pipeline_dir / "data" / "processed"
    loader = DatasetLoader(processed_dir)

    # 1. Load training data
    X_train, y_train, meta_train = loader.load_split("train", ablation_setting="all_features")
    assert len(X_train) == len(y_train) == len(meta_train)
    assert list(X_train.columns) == CORE_PREDICTOR_FEATURES

    # 2. Test ablation: local_only removes neighborhood features
    X_local, _, _ = loader.load_split("train", ablation_setting="local_only")
    assert len(X_local.columns) == len(CORE_PREDICTOR_FEATURES) - len(NEIGHBORHOOD_FEATURES)
    for nf in NEIGHBORHOOD_FEATURES:
        assert nf not in X_local.columns

    # 3. Test label sealing: requesting future_test without allow_test_labels must return y=None
    X_test, y_test, _ = loader.load_split("future_test", allow_test_labels=False)
    assert y_test is None
    assert len(X_test) > 0

    # 4. Unsealing test labels
    X_test_unsealed, y_test_unsealed, _ = loader.load_split("future_test", allow_test_labels=True)
    assert y_test_unsealed is not None
    assert len(y_test_unsealed) == len(X_test_unsealed)
