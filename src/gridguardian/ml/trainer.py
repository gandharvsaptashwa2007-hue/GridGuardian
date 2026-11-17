"""
GridGuardian End-to-End Machine Learning Experiment and Training Pipeline.

Coordinates:
1. Baseline model training (Logistic Regression, Unweighted XGBoost)
2. Controlled ablations (local-only vs neighborhood context)
3. Platt Sigmoid Calibration on calibration partition
4. Policy validation threshold tuning
5. TreeSHAP attribution and stability computation
6. Model bundle packaging for FastAPI inference
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Dict, Any, Tuple
import joblib
import pandas as pd
import numpy as np

from gridguardian.data.loader import DatasetLoader
from gridguardian.evaluation.probability import compute_probability_metrics, compute_prevalence_baseline
from gridguardian.ml.models import WeightedLogisticRegression, OutageXGBoost
from gridguardian.ml.calibrator import CalibratedForecaster, AlertPolicy
from gridguardian.ml.explainability import ModelExplainer


class ExperimentRunner:
    """
    Executes reproducible ML training, calibration, ablations, and packaging.
    """

    def __init__(self, data_processed_dir: Path, artifacts_dir: Path):
        self.data_dir = Path(data_processed_dir)
        self.artifacts_dir = Path(artifacts_dir)
        self.loader = DatasetLoader(self.data_dir)

        # Artifact directories
        self.models_dir = self.artifacts_dir / "models"
        self.explanations_dir = self.artifacts_dir / "explanations"
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.explanations_dir.mkdir(parents=True, exist_ok=True)

    def run_all_experiments(self) -> Dict[str, Any]:
        """
        Runs full research benchmark comparing:
        - Baseline 1: Constant Prevalence Dummy
        - Baseline 2: Weighted Logistic Regression (all features)
        - Baseline 3: Unweighted XGBoost (all features)
        - Ablation 1: Class-Weighted XGBoost (local_only: without neighborhood context)
        - Ablation 2: Class-Weighted XGBoost (no_outage_history: pure weather)
        - Candidate Model: Class-Weighted XGBoost (all_features: with neighborhood context)
        """
        # 1. Load Data Partitions
        X_train, y_train, _ = self.loader.load_split("train", ablation_setting="all_features")
        X_cal, y_cal, _ = self.loader.load_split("calibration", ablation_setting="all_features")
        X_pol, y_pol, _ = self.loader.load_split("policy_validation", ablation_setting="all_features")
        X_test, y_test, _ = self.loader.load_split("future_test", ablation_setting="all_features", allow_test_labels=True)
        X_geo, y_geo, _ = self.loader.load_split("geographic_test", ablation_setting="all_features", allow_test_labels=True)

        results = {}

        # ----------------------------------------------------------------------
        # Baseline 1: Constant Prevalence
        # ----------------------------------------------------------------------
        results["baseline_constant_prevalence"] = {
            "future_test": compute_prevalence_baseline(y_train, y_test),
            "geographic_test": compute_prevalence_baseline(y_train, y_geo),
        }

        # ----------------------------------------------------------------------
        # Baseline 2: Weighted Logistic Regression
        # ----------------------------------------------------------------------
        lr_model = WeightedLogisticRegression()
        lr_model.fit(X_train, y_train)
        lr_test_p = lr_model.predict_proba(X_test)[:, 1]
        lr_geo_p = lr_model.predict_proba(X_geo)[:, 1]
        results["baseline_weighted_logreg"] = {
            "future_test": compute_probability_metrics(y_test, lr_test_p),
            "geographic_test": compute_probability_metrics(y_geo, lr_geo_p),
        }

        # ----------------------------------------------------------------------
        # Baseline 3: Unweighted XGBoost
        # ----------------------------------------------------------------------
        unweighted_xgb = OutageXGBoost(weighted=False)
        unweighted_xgb.fit(X_train, y_train)
        uw_test_p = unweighted_xgb.predict_proba(X_test)[:, 1]
        uw_geo_p = unweighted_xgb.predict_proba(X_geo)[:, 1]
        results["baseline_unweighted_xgboost"] = {
            "future_test": compute_probability_metrics(y_test, uw_test_p),
            "geographic_test": compute_probability_metrics(y_geo, uw_geo_p),
        }

        # ----------------------------------------------------------------------
        # Ablation 1: Class-Weighted XGBoost (Local Only - No Spatial Context)
        # ----------------------------------------------------------------------
        X_tr_loc, _, _ = self.loader.load_split("train", ablation_setting="local_only")
        X_te_loc, _, _ = self.loader.load_split("future_test", ablation_setting="local_only", allow_test_labels=True)
        X_ge_loc, _, _ = self.loader.load_split("geographic_test", ablation_setting="local_only", allow_test_labels=True)

        xgb_loc = OutageXGBoost(weighted=True)
        xgb_loc.fit(X_tr_loc, y_train)
        loc_test_p = xgb_loc.predict_proba(X_te_loc)[:, 1]
        loc_geo_p = xgb_loc.predict_proba(X_ge_loc)[:, 1]
        results["ablation_local_only_xgboost"] = {
            "future_test": compute_probability_metrics(y_test, loc_test_p),
            "geographic_test": compute_probability_metrics(y_geo, loc_geo_p),
        }

        # ----------------------------------------------------------------------
        # Ablation 2: Class-Weighted XGBoost (No Outage History - Pure Weather)
        # ----------------------------------------------------------------------
        X_tr_no_out, _, _ = self.loader.load_split("train", ablation_setting="no_outage_history")
        X_te_no_out, _, _ = self.loader.load_split("future_test", ablation_setting="no_outage_history", allow_test_labels=True)
        X_ge_no_out, _, _ = self.loader.load_split("geographic_test", ablation_setting="no_outage_history", allow_test_labels=True)

        xgb_no_out = OutageXGBoost(weighted=True)
        xgb_no_out.fit(X_tr_no_out, y_train)
        no_out_test_p = xgb_no_out.predict_proba(X_te_no_out)[:, 1]
        no_out_geo_p = xgb_no_out.predict_proba(X_ge_no_out)[:, 1]
        results["ablation_no_outage_history_xgboost"] = {
            "future_test": compute_probability_metrics(y_test, no_out_test_p),
            "geographic_test": compute_probability_metrics(y_geo, no_out_geo_p),
        }

        # ----------------------------------------------------------------------
        # Core Candidate: Class-Weighted XGBoost + Neighborhood + Platt Calibration
        # ----------------------------------------------------------------------
        candidate_xgb = OutageXGBoost(weighted=True)
        calibrator = CalibratedForecaster(candidate_xgb, method="sigmoid")

        # Step A: Fit base XGBoost on train
        calibrator.fit_base(X_train, y_train)

        # Step B: Fit Platt calibrator on independent calibration partition
        calibrator.fit_calibration(X_cal, y_cal)

        # Step C: Tune Alert Policy on policy validation partition
        policy = AlertPolicy()
        val_probs = calibrator.predict_calibrated_proba(X_pol)
        best_threshold = policy.tune_threshold_on_validation(np.asarray(y_pol), val_probs, max_false_alert_rate=0.15)

        # Step D: Test evaluations
        cand_test_raw = calibrator.predict_raw_proba(X_test)
        cand_test_cal = calibrator.predict_calibrated_proba(X_test)
        cand_geo_raw = calibrator.predict_raw_proba(X_geo)
        cand_geo_cal = calibrator.predict_calibrated_proba(X_geo)

        results["candidate_uncalibrated_xgboost"] = {
            "future_test": compute_probability_metrics(y_test, cand_test_raw, threshold=best_threshold),
            "geographic_test": compute_probability_metrics(y_geo, cand_geo_raw, threshold=best_threshold),
        }

        results["candidate_calibrated_xgboost"] = {
            "future_test": compute_probability_metrics(y_test, cand_test_cal, threshold=best_threshold),
            "geographic_test": compute_probability_metrics(y_geo, cand_geo_cal, threshold=best_threshold),
            "policy": {
                "alert_threshold": best_threshold,
                "watch_threshold": policy.watch_threshold,
                "high_threshold": policy.high_threshold,
            },
        }

        # ----------------------------------------------------------------------
        # TreeSHAP Global Importance and Explanation Engine
        # ----------------------------------------------------------------------
        explainer = ModelExplainer(candidate_xgb)
        global_imp = explainer.compute_global_importance(X_train)
        results["global_feature_importance"] = global_imp.to_dict(orient="records")

        # ----------------------------------------------------------------------
        # Serialize Model Bundle for API Serving
        # ----------------------------------------------------------------------
        bundle_path = self.models_dir / "xgb_calibrated_v1.0.0.joblib"
        bundle_payload = {
            "model_version": "xgb_calibrated_v1.0.0",
            "feature_schema_version": "v1.0",
            "features": list(X_train.columns),
            "calibrator": calibrator,
            "policy": policy,
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "manifest_hash": "9bcba10d0ad2cd6d5b4244ac44e8e70f80ad34c55c9d1f0e9790b38d15f9a559",
        }
        joblib.dump(bundle_payload, bundle_path)

        # Save machine-readable evaluation report
        metrics_json_path = self.artifacts_dir / "evaluation_metrics.json"
        with open(metrics_json_path, "w") as f:
            json.dump(results, f, indent=2)

        return {
            "status": "success",
            "bundle_saved": str(bundle_path),
            "metrics_saved": str(metrics_json_path),
            "candidate_future_test_ap": results["candidate_calibrated_xgboost"]["future_test"]["average_precision"],
            "candidate_future_test_brier": results["candidate_calibrated_xgboost"]["future_test"]["brier_score"],
            "candidate_future_test_ece": results["candidate_calibrated_xgboost"]["future_test"]["ece"],
            "candidate_geo_test_ap": results["candidate_calibrated_xgboost"]["geographic_test"]["average_precision"],
            "tuned_alert_threshold": best_threshold,
        }
