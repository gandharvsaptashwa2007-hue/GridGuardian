# GridGuardian: Master Viva Defense & Examiner Q&A Guide

**Project Title:** GridGuardian: Explainable and Calibrated Short-Term Power-Outage Risk Forecasting with Neighborhood Weather Context  
**Scope:** County-level, hourly issue cadence, 3-hour forecast horizon  
**Pilot Study Area:** 10 Texas Gulf Coast Counties during Hurricane Beryl (AL022024)

---

## 1. Core Problem Formulation & Architecture Defense

### Q1: What exact research problem does GridGuardian solve?
**Answer:**  
GridGuardian estimates the conditional probability that a county operating under normal electrical grid conditions will transition into a sustained power outage episode within the next 3 hours:
$$P(\text{Episode Start} \in (t_{\text{issue}}, t_{\text{issue}} + 3\text{h}] \mid \mathcal{H}_{\le t_{\text{issue}}})$$
where an outage episode is defined as **$\ge 100$ customers out for $\ge 30$ consecutive minutes** (two consecutive 15-minute readings in EAGLE-I).

---

### Q2: Why is the forecast horizon strictly 3 hours rather than 24 or 48 hours?
**Answer:**  
In severe convective weather and tropical cyclones, utility emergency response teams require a tactical staging window. A 24-hour forecast has high uncertainty and cannot guide mutual-aid staging or feeder switching. A 3-hour window provides actionable tactical lead time while meteorological telemetry (radar, surface wind gusts, barometric drop) retains strong deterministic physical signals.

---

### Q3: Why are counties with ongoing outages suppressed rather than given a probability of 1.0 (100%)?
**Answer:**  
In accordance with Research Formulation §3.2, predicting an outage when a county is already experiencing one introduces severe target leakage and deceives operators. The objective is to detect **onset from normal operations**. If a county has $>100$ customers out or insufficient pre-issue history ($<6$ hours), it is flagged as `ineligible` or `ongoing_episode` and the probability is set strictly to `null`.

---

## 2. Research Gaps Defense (G1 to G4)

### Gap G1: Predictive Explainability (TreeSHAP)

#### Q: How does TreeSHAP work, and what scale are attributions computed in?
**Answer:**  
TreeSHAP computes exact Shapley values by recursively evaluating conditional expectations through tree splits in $\mathcal{O}(TLD^2)$ time. Attributions are computed in **log-odds space** (margin score) rather than probability space because Shapley additive efficiency:
$$f(x) = \phi_0 + \sum_{i=1}^M \phi_i(x)$$
holds strictly linearly in margin log-odds. Transforming individual $\phi_i$ directly through the sigmoid function violates additivity.

#### Q: Does a positive SHAP attribution prove that high wind caused the outage?
**Answer:**  
**No.** We state explicitly in our system and documentation: *"SHAP reflects statistical model association, not physical causality."* Observational data cannot distinguish whether wind severed a distribution line or if an upstream transmission tower failed outside the county.

---

### Gap G2: Rare-Event Probability Calibration (Platt Sigmoid)

#### Q: Why can't you use raw probabilities directly from XGBoost?
**Answer:**  
XGBoost optimizes log-loss or weighted ranking, but its output probabilities under class imbalance ($\approx 4.5\%$ positive prevalence) are systematically miscalibrated—often over-forecasting rare extreme events or compressing scores toward zero.

#### Q: How does Platt Calibration work mathematically?
**Answer:**  
On a separate chronological calibration split $\mathcal{D}_{\text{cal}}$ (which precedes the test split in time), we fit a univariate logistic transformation:
$$P(Y=1 \mid f(x)) = \frac{1}{1 + \exp(A \cdot f(x) + B)}$$
Parameters $A$ and $B$ are optimized via maximum likelihood with strict out-of-fold separation.

#### Q: What is the Brier Score and how does it decompose?
**Answer:**  
The Brier Score measures mean squared error in probability space:
$$\text{BS} = \frac{1}{N} \sum_{i=1}^N (P_i - y_i)^2$$
Under Murphy's decomposition:
$$\text{BS} = \text{Reliability (Calibration Error)} - \text{Resolution} + \text{Uncertainty}$$
Platt calibration minimizes the Reliability penalty while preserving the model's discriminative Resolution.

#### Q: Why is Expected Calibration Error (ECE) alone deceptive for rare events?
**Answer:**  
When prevalence is 4%, a trivial zero-skill model predicting $P = 0.04$ everywhere achieves an ECE near 0%, despite having zero discriminative capability. Therefore, ECE must always be paired with **Average Precision (PR-AUC)** and **Brier Score**.

---

### Gap G3: Spatial Neighborhood Weather Context

#### Q: How is neighborhood context modeled without heavy graph neural networks?
**Answer:**  
We construct an adjacency graph $\mathcal{G} = (\mathcal{V}, \mathcal{E})$ from shared county borders. For each county $c$, we compute compact spatial aggregates over its neighbors $\mathcal{N}(c)$:
1. `neighbor_wind_gust_max`: Peak wind gust observed across all bordering counties in the past hour.
2. `neighbor_pressure_trend_mean`: Mean 3-hour barometric pressure change across neighbors.

#### Q: What were the measured performance improvements from Gap G3?
**Answer:**  
- **Out-of-Time Future Test:** Average Precision increased from **0.1740 to 0.2009 (+15.4% relative gain)** over the local-only ablation.
- **Held-out Geographic Transfer (Wharton/Matagorda):** Average Precision increased from **0.3450 to 0.3956 (+14.6% relative gain)**.

---

### Gap G4: Ingestion Latency & Data Starvation Benchmark

#### Q: How did you test realistic telemetry delays?
**Answer:**  
We built a timestamp-aware `ReplayEngine` that advances time hour-by-hour and enforces $t_{\text{available}} \le t_{\text{clock}} - \tau_{\text{delay}}$. We executed three controlled scenarios across Hurricane Beryl:
1. **Baseline Real-Time ($\tau = 0$ min):** Mean advance lead time = **2.70 hours**, Event Recall = **100%**.
2. **Degraded Telemetry ($\tau = 120$ min):** Mean advance lead time dropped to **2.29 hours** (~25 minutes of advance warning lost), and Event Recall dropped to **92.86%**.
3. **Sensor Blackout (2 stations dropped):** False alerts increased by **+23.0%**.

---

## 3. Individual Member Defense Q&A

### Member 1: Data & Geospatial Engineering
- **Q: How did you prevent future lookahead leakage in feature engineering?**  
  *A:* Every observation has `event_time` and `available_at`. All rolling aggregations strictly use $[t_{\text{issue}} - 6\text{h}, t_{\text{issue}}]$. Test split labels are isolated and sealed in Parquet manifests with SHA-256 hashes (`9bcba10d...`).
- **Q: Why Parquet instead of CSV or SQLite for feature storage?**  
  *A:* Parquet provides columnar compression, dictionary encoding, and strict schema preservation for 64-bit timestamps and nullable floats.

### Member 2: ML, Calibration & Explainability
- **Q: Why Weighted XGBoost instead of SMOTE?**  
  *A:* SMOTE synthesizes artificial samples by interpolating between nearest neighbors in feature space. In spatiotemporal time-series, this creates physically impossible weather combinations (e.g., 960 hPa pressure with 0 m/s wind). Class weighting (`scale_pos_weight`) penalizes false negatives on real physical observations.
- **Q: How did you validate regional transfer?**  
  *A:* Wharton (`48481`) and Matagorda (`48321`) were completely held out from training and calibration. The model was evaluated on these counties zero-shot, achieving 0.3956 AP.

### Member 3: Backend, MLOps & Replay
- **Q: How do you match issued forecasts to ground truth events?**  
  *A:* In `src/gridguardian/evaluation/events.py`, we implemented a bipartite matching algorithm. An issued alert at $t$ is linked to an event crossing threshold at $t_{\text{cross}}$ if $t < t_{\text{cross}} \le t + 3\text{h}$. Lead time is calculated as $t_{\text{cross}} - t$.
- **Q: How is database idempotency ensured in SQLite?**  
  *A:* The `predictions` table has a compound unique constraint on `(run_id, scenario_id, county_fips, issue_time)`. Inserting identical forecasts updates existing records rather than duplicating rows.

### Member 4: Frontend & Research Visualization
- **Q: How does the frontend handle backend disconnects?**  
  *A:* In `apps/web/src/api/client.ts`, all fetch functions implement graceful try-catch fallback to verified synthetic fixtures, ensuring full presentation resilience.
- **Q: How is the vector choropleth map rendered?**  
  *A:* Using high-performance SVG path geometry representing the 10 Texas Gulf Coast county boundaries with reactive CSS fill bindings and sub-millisecond DOM update performance.
