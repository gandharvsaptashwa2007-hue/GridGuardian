# Member 1 — Research Data Handoff

**Handoff Date:** 2026-11-17  
**From:** Member 1 (Data & Geospatial Engineer)  
**To:** Member 2 (ML, Calibration & Explainability Engineer) & Member 3 (Backend Engineer)  

---

## 1. Handoff Summary
Member 1 has completed all 6 phases of the data engineering, geospatial mapping, supervisory labeling, availability-aware feature engineering, and research split pipeline.

All datasets, schemas, and loaders are verified by **22 automated tests**.

---

## 2. Deliverables & Access Interfaces

### For Member 2 (Machine Learning Engineer):
Import the canonical dataset loader directly in Python:
```python
from gridguardian.data.loader import DatasetLoader

loader = DatasetLoader("data/processed")

# Load Training Partition
X_train, y_train, meta_train = loader.load_split("train", ablation_setting="all_features")

# Load Calibration Partition (at natural empirical prevalence)
X_cal, y_cal, meta_cal = loader.load_split("calibration", ablation_setting="all_features")

# Load Policy Validation Partition
X_pol, y_pol, meta_pol = loader.load_split("policy_validation", ablation_setting="all_features")

# Feature Ablations Supported:
# - 'all_features' (14 core features)
# - 'local_only' (11 features without neighborhood spatial context)
# - 'no_outage_history' (13 features without sub-threshold outage counts)
X_local, _, _ = loader.load_split("train", ablation_setting="local_only")
```

### For Member 3 (Backend & Historical Replay Engineer):
Use `FeatureBuilder` for single-snapshot inference during replay:
```python
from gridguardian.features.builder import FeatureBuilder

builder = FeatureBuilder()
feature_row = builder.build_snapshot_features(
    county_fips="48201",
    issue_time=current_replay_time,
    weather_df=cleaned_weather_df,
    outages_df=cleaned_outages_df,
)
```

---

## 3. Data Integrity & Verification Evidence
- **Total Feature Rows:** 640 across 10 pilot Texas counties
- **Supervisory Onset Labels:** 42 positive onset crossings ($Y=1$) across the storm timeline
- **Split Manifest SHA-256:** `9bcba10d0ad2cd6d5b4244ac44e8e70f80ad34c55c9d1f0e9790b38d15f9a559`
- **Full Test Suite:** 22 passed (`pytest tests/ -v`).

---

## 4. Member 1 Status
**ALL 6 PHASES COMPLETE.**  
Ready for Member 2 to begin **ML Baseline Models, Class-Weighted XGBoost, and Probability Calibration**!
