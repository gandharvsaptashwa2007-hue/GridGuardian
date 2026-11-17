# Member 4 — Phase 5: Research Evaluation & Model Benchmark Dashboard

## 1. What Was Built
- **Research Benchmark Suite (`apps/web/src/components/ResearchDashboard.tsx`):**
  - High-level metric cards: Average Precision (PR-AUC 0.2009), Platt Brier Score (0.0385), Expected Calibration Error (2.10%), Advance Warning Lead Time (2.70h).
  - Multi-split selector: Toggle between Out-of-Time Future Test (Landfall) and Held-out Geographic Transfer (Wharton/Matagorda).
  - Comparative benchmark table evaluating:
    1. Constant Prevalence Baseline
    2. Weighted Logistic Regression
    3. Ablation: Local Weather Only (No Spatial Context — Gap G3)
    4. Proposed: GridGuardian Full Calibrated XGBoost
  - Telemetry delay stress benchmark summary comparing 0m delay vs +120m delay vs sensor blackout.

## 2. Why It Is Needed
Rigorous scientific papers require comprehensive empirical benchmarks proving that the proposed system outperforms baselines across multiple independent evaluation axes. This dashboard provides academic defense reviewers with instant, transparent access to test split metrics.

## 3. How It Works (Viva Defense Questions)
- **Q1: Why is Average Precision (PR-AUC) prioritized over ROC-AUC?**
  - *Answer:* Power outage onsets are heavily class-imbalanced (prevalence ~4.5% to 11%). ROC-AUC gives a misleadingly optimistic score because true negatives vastly outnumber positives. Average Precision strictly focuses on precision and recall over positive onset events.
- **Q2: What is the empirical gain from adding neighborhood weather features?**
  - *Answer:* The ablation table demonstrates that adding neighborhood features (`neighbor_wind_gust_max`, `neighbor_pressure_trend_mean`) increased out-of-time Average Precision from 0.1740 to 0.2009 (+15.4%) and geographic transfer Average Precision from 0.3450 to 0.3956 (+14.6%).
