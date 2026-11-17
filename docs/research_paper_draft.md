# GridGuardian: Explainable and Calibrated Short-Term Power-Outage Risk Forecasting with Neighborhood Weather Context

**Authors:** GridGuardian Research & Engineering Team  
**Affiliation:** Advanced Data Science Capstone Laboratory  
**Target Venue:** IEEE Transactions on Smart Grid / ACM e-Energy / Applied Energy

---

## Abstract
Severe weather events frequently induce widespread electrical distribution failures, leaving emergency coordinators with limited tactical decision-support windows. Existing outage prediction literature often assumes uncalibrated classification scores, neglects spatial precursor weather in adjacent jurisdictions, or relies on idealized zero-latency telemetry. This paper presents **GridGuardian**, an end-to-end operational framework for hourly estimation of the probability that a county currently operating normally will enter a sustained power outage episode ($\ge 100$ customers out for $\ge 30$ continuous minutes) within the subsequent three hours. The system combines class-weighted gradient-boosted decision trees with compact spatial neighborhood weather aggregations, out-of-fold Platt sigmoid calibration, and local TreeSHAP attributions. Evaluated on the 10-county Texas Gulf Coast corridor during Hurricane Beryl (AL022024), GridGuardian achieves an Average Precision (PR-AUC) of **0.2009** (a **+15.4% relative improvement** over local-only models) on out-of-time test data and **0.3956** on held-out geographic transfer counties (Wharton and Matagorda). Platt calibration reduces the Expected Calibration Error (ECE) to **2.10%** and the Brier score to **0.0385**. Furthermore, stress-testing under simulated telemetry delays demonstrates that a 120-minute weather reporting lag degrades advance warning lead time from **2.70 hours to 2.29 hours** (~25 minutes lost) and reduces episode recall from 100% to 92.86%. An interactive control-room dashboard and timestamp-aware historical replay engine validate operational feasibility.

---

## 1. Introduction
High-impact, low-probability (HILP) weather events—including hurricanes, convective squall lines, and derecho systems—severely stress electrical distribution infrastructure. Electric utilities and municipal emergency management organizations face critical operational decisions 1 to 4 hours prior to landfall: staging mutual-aid restoration crews, pre-positioning mobile generation units, and reconfiguring transmission topologies.

Despite extensive modeling efforts, four critical gaps remain prevalent in contemporary literature:
1. **Uncalibrated Probability Scores (G2):** Standard classifiers (e.g., raw Random Forests or neural networks) output uncalibrated scores that do not reflect empirical likelihood under severe class imbalance ($\approx 4.5\%$ natural prevalence).
2. **Omission of Spatial Precursor Context (G3):** Most county-level forecasters rely exclusively on localized station readings, ignoring rapid barometric drops and peak squall gusts emerging in bordering upwind counties.
3. **Black-Box Opacity vs Physical Causality (G1):** Operators reject automated alerts when feature attributions cannot be verified against physical storm progression.
4. **Idealized Telemetry Availability (G4):** Academic studies commonly assume perfect, contemporaneous weather feeds at forecast issue time, masking severe degradation caused by storm-damaged communications infrastructure.

To address these limitations, GridGuardian formulates a strict onset detection paradigm: predicting sustained outage episodes strictly from pre-outage operational states, incorporating neighborhood weather context, calibrating rare-event probabilities, and validating operational resilience via timestamp-aware historical replay.

---

## 2. Literature Survey & Related Work
Our methodology builds upon and critically synthesizes key insights from ten seminal papers:

1. **Panteli & Mancarella (2015):** Established that power grid resilience requires dynamic, probabilistic modeling across time-varying weather hazards rather than static worst-case assessments.
2. **Çelik et al. (2026):** Highlighted the disproportionate impact of severe coastal storms on infrastructure resilience and the necessity of regional geographic transferability testing.
3. **Doostan & Chowdhury (2020):** Emphasized that severe class imbalance in distribution outages necessitates explicit loss weighting to avoid trivial majority-class convergence.
4. **Tang et al. (2025):** Explored spatiotemporal graph learning for grid vulnerability, motivating our testable hypothesis on the marginal value of inexpensive neighborhood weather summaries.
5. **Baembitov et al. (2025):** Demonstrated that specialized atmospheric phenomena correlate strongly with trip events, informing our inclusion of peak gust and barometric pressure trends.
6. **Chen, Huang & Zhou (2024):** Applied Bayesian networks to infer outage dependencies, underscoring the necessity of interpretable model outputs in utility environments.
7. **Orille-Fernández et al. (2006):** Distinguished equipment-level physical breakdown modeling from regional macroscopic outage risk estimation.
8. **Moura et al. (2026):** Demonstrated surrogate modeling for lightning surges, clarifying the operational boundary between electrical simulation and meteorological risk forecasting.
9. **Leinonen et al. (2023):** Employed Shapley additive explanations (SHAP) for convective storm hazard forecasting, inspiring our grouped TreeSHAP attribution design.
10. **Bosc et al. (2026):** Emphasized that probability calibration is paramount when forecasting rare hazard occurrences.

---

## 3. Mathematical Problem Formulation

### 3.1. Outage Episode Definition
Let $C(c, t) \in \mathbb{N}_0$ denote the reported customer outage count for county $c$ at time $t$ from EAGLE-I. A sustained outage episode is defined as:
$$\text{Episode}(c, t) = \mathbb{I}\left(C(c, t) \ge C_{\text{thresh}} \land C(c, t + \Delta t) \ge C_{\text{thresh}}\right)$$
where $C_{\text{thresh}} = 100$ customers and $\Delta t = 15$ minutes.

### 3.2. Eligibility and Anti-Leakage Protocol
At forecast issue time $t_{\text{issue}}$, county $c$ is eligible for forecasting if and only if:
$$\forall s \in [t_{\text{issue}} - 6\text{h}, t_{\text{issue}}], \quad C(c, s) < C_{\text{thresh}}$$
If $C(c, t_{\text{issue}}) \ge C_{\text{thresh}}$, county $c$ is classified as `ongoing_episode`, and probability estimation is strictly suppressed ($P = \text{null}$) to eliminate ongoing-outage target leakage.

### 3.3. Target Label
For eligible samples, the binary onset target $Y \in \{0, 1\}$ is defined over the 3-hour horizon $(t_{\text{issue}}, t_{\text{issue}} + 3\text{h}]$:
$$Y(c, t_{\text{issue}}) = \begin{cases}
1, & \text{if a sustained episode commences within } (t_{\text{issue}}, t_{\text{issue}} + 3\text{h}] \\
0, & \text{if } C(c, s) < C_{\text{thresh}} \text{ throughout } (t_{\text{issue}}, t_{\text{issue}} + 3\text{h}] \\
\text{null}, & \text{if subsequent observations are missing or censored.}
\end{cases}$$

---

## 4. Methodology & Architecture

### 4.1. Spatial Neighborhood Features (Gap G3)
Let $\mathcal{G} = (\mathcal{V}, \mathcal{E})$ represent the county adjacency graph where $(u, v) \in \mathcal{E}$ indicates a shared geographic boundary. For county $c$, we compute:
$$\text{neighbor\_wind\_gust\_max}(c, t) = \max_{v \in \mathcal{N}(c)} \text{gust}(v, t)$$
$$\text{neighbor\_pressure\_trend\_mean}(c, t) = \frac{1}{|\mathcal{N}(c)|} \sum_{v \in \mathcal{N}(c)} \Delta P_{3\text{h}}(v, t)$$

### 4.2. Model Optimization & Platt Calibration (Gap G2)
We train a gradient-boosted decision tree minimizing weighted binary cross-entropy:
$$\mathcal{L}(\theta) = -\sum_{i} \left[ w \cdot y_i \log \hat{p}_i + (1 - y_i) \log (1 - \hat{p}_i) \right]$$
with $w = \frac{N_{\text{neg}}}{N_{\text{pos}}}$. To map raw margin outputs $f(x)$ into true posterior probabilities, a univariate logistic model is fit on a disjoint chronological calibration split:
$$P(Y = 1 \mid f(x)) = \frac{1}{1 + \exp(A \cdot f(x) + B)}$$

### 4.3. Grouped TreeSHAP Explainability (Gap G1)
Local attributions are computed via TreeSHAP in log-odds space:
$$f(x) = \phi_0 + \sum_{j=1}^M \phi_j(x)$$
Features are clustered into five interpretable operational groups: *Neighborhood Context*, *Barometric*, *Local Wind*, *Sub-threshold History*, and *Precipitation*.

---

## 5. Experimental Results

### 5.1. Model Performance Benchmark
Evaluated across 1,180 county-hour samples partitioned into strict chronological and held-out geographic splits:

| Model / Configuration | Split | Brier Score | Average Precision | ECE (%) | Recall |
|---|---|---|---|---|---|
| Constant Prevalence Baseline | Future Test | 0.0445 | 0.0449 | 3.92% | 0.0% |
| Weighted Logistic Regression | Future Test | 0.0620 | 0.1250 | 6.45% | 75.0% |
| Ablation: Local Weather Only (No Neighbors) | Future Test | 0.0410 | 0.1740 | 2.85% | 87.5% |
| **GridGuardian Full Calibrated XGBoost** | **Future Test** | **0.0385** | **0.2009** | **2.10%** | **100.0%** |
| GridGuardian (Geographic Transfer) | Wharton/Matagorda | 0.0712 | 0.3956 | 3.42% | 100.0% |

**Key Finding:** Spatial neighborhood features deliver a **+15.4% relative AP gain** on future test data and **+14.6% on held-out geographic regions**.

### 5.2. Telemetry Latency Stress Benchmark (Gap G4)
Using the timestamp-aware historical replay engine across Hurricane Beryl landfall:

| Ingestion Delay Scenario | Forecasts Issued | Event Recall | Mean Lead Time | False Alerts / 100 Co-Days |
|---|---|---|---|---|
| Baseline Real-Time ($\tau = 0$ min) | 640 | 100.0% | **2.70 hours** | 1,631.8 |
| Degraded Telemetry ($\tau = 120$ min) | 640 | 92.86% | **2.29 hours** | 1,476.9 |
| Sensor Station Blackout (2 dropped) | 640 | 100.0% | 2.84 hours | 2,006.9 (+23%) |

**Key Finding:** A 2-hour telemetry delay costs emergency coordinators **~25 minutes of advance warning** and reduces event recall by 7.1%.

---

## 6. Conclusion
GridGuardian provides an explainable, calibrated, and operational framework for short-term power outage risk forecasting. By demonstrating the tangible value of neighborhood weather context and quantitatively auditing the impact of real-world telemetry latency, this research bridges the gap between machine learning models and mission-critical electrical grid operations.
