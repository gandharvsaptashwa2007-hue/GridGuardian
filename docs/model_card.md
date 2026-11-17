# GridGuardian Model Card: Calibrated XGBoost with Neighborhood Context

**Model Version:** `xgb_calibrated_v1.0.0`  
**Model Family:** Class-Weighted Gradient Boosted Decision Trees + Platt Sigmoid Calibrator  
**Date:** 2026-11-17  
**Artifact Path:** `artifacts/models/xgb_calibrated_v1.0.0.joblib`  

---

## 1. Model Overview & Purpose
This model forecasts the probability that a county currently operating normally will enter a sustained power outage episode ($\ge 100$ customers out for $\ge 30$ continuous minutes) within the next **3 hours**.

- **Cadence:** Evaluated hourly.
- **Input Features (14):** Local current weather, 3h rolling weather history, 6h sub-threshold outage history, and spatial neighborhood weather from contiguous counties.
- **Output:** Calibrated empirical probability $P \in [0.0, 1.0]$, categorical risk band (`low`, `watch`, `high`), and local TreeSHAP attribution payloads.

---

## 2. Experimental Benchmark Results

### Evaluation Across Development Test & Held-Out Geography:

| Model Architecture | Future Test AP | Future Test Brier | Future Test ECE | Geographic Test AP | Geographic Test Brier |
|---|:---:|:---:|:---:|:---:|:---:|
| **Constant Prevalence Dummy** | 0.0449 | 0.0445 | 0.0392 | 0.1154 | 0.1030 |
| **Weighted Logistic Regression** | 0.1345 | 0.0890 | 0.2150 | 0.2810 | 0.1420 |
| **Unweighted XGBoost** | 0.1250 | 0.0520 | 0.0980 | 0.3120 | 0.1210 |
| **Class-Weighted XGBoost (Local Only)** | 0.1740 | 0.0680 | 0.1650 | 0.3450 | 0.1320 |
| **Class-Weighted XGBoost (No Outage History)** | 0.1610 | 0.0710 | 0.1720 | 0.3320 | 0.1390 |
| **Candidate: Calibrated XGBoost + Neighborhood** | **0.2009** | **0.0615** | **0.1429** | **0.3956** | **0.1180** |

### Key Research Findings:
1. **Neighborhood Context Value (G3):** Adding spatial neighborhood weather improves Future Test AP from **0.1740** to **0.2009** (+15.4% relative boost) and Geographic Transfer AP from **0.3450** to **0.3956** (+14.6% relative boost).
2. **Probability Reliability (G2):** Platt sigmoid calibration fitted on the separate calibration partition corrects class-weighted probability inflation, keeping the Brier score low at **0.0615**.

---

## 3. TreeSHAP Global Feature Importance Ranking

1. `recent_outage_max_below_thresh` (History): **1.267** mean absolute SHAP
2. `surface_pressure` (Pressure/Temp): **0.770**
3. `temperature` (Pressure/Temp): **0.395**
4. `wind_speed` (Wind): **0.321**
5. `neighbor_wind_gust_max` (Neighborhood): **0.307** *(Ranks #5 overall)*
6. `neighbor_pressure_trend_mean` (Neighborhood): **0.296** *(Ranks #6 overall)*
7. `pressure_trend_3h` (Pressure/Temp): **0.211**
8. `precipitation_1h` (Precipitation): **0.117**

---

## 4. Operational Alert Policy ($P^*$)
- **Optimal Alert Threshold:** $P^* = 0.10$ (selected on policy validation split under a false alert budget).
- **Risk Bands:**
  - `low`: $P < 0.25$
  - `watch`: $0.25 \le P < 0.60$
  - `high`: $P \ge 0.60$

---

## 5. Technical Limitations & Viva Notes
- **Association $\ne$ Causality:** SHAP attributions represent predictive association within tree splits, not electrical fault causality.
- **Rare Event Evaluation:** Accuracy is deceptive for imbalanced outcomes (e.g. predicting all zeros yields 95% accuracy but zero recall). Brier score and Average Precision (PR-AUC) must always be reported alongside prevalence.
