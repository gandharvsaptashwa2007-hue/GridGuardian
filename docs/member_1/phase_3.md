# Member 1 — Phase 3 & 4: Outage Episode Labeling and Neighborhood Feature Engineering

**Status:** DONE  
**Date:** 2026-11-17  
**Owner:** Member 1 (Data and Geospatial Engineer)  

---

## 1. What was built, the problem it solves, and research gap connection
We implemented the canonical **Outage Episode Labeling Engine** and **Availability-Aware Feature Builder** for GridGuardian.

### Problems Solved:
1. **False Early-Warning Scores (Ongoing Outages):** If an ML model repeatedly predicts high risk for a county that is *already* without power, its precision and recall look deceptively high while offering zero early-warning value. We strictly exclude ongoing episodes ($[t-1\text{h}, t] \ge 100$ customers out) and post-outage recovery/washout periods from onset forecasting.
2. **Transient Noise vs. Sustained Episodes:** Momentary utility switching transients (a 15-minute spike to 120 customers followed immediately by recovery to 10) are filtered out. An episode is only confirmed if counts remain $\ge 100$ for at least **two consecutive 15-minute readings**.
3. **Boundary Horizon Integrity:** If a crossing begins at $t + 2\text{h } 45\text{m}$ (inside horizon) but the second confirmation reading occurs at $t + 3\text{h } 15\text{m}$ (outside horizon), it is strictly classified as unconfirmed for that issue time ($Y_t = 0$).
4. **Spatial Context (Research Gap G3):** Instead of running computationally prohibitive power-flow simulations, `FeatureBuilder` joins neighboring counties via `CountyAdjacency` and extracts regional storm front dynamics: `neighbor_wind_gust_max`, `neighbor_precip_sum_3h_mean`, and `neighbor_pressure_trend_mean`.
5. **Zero Data Leakage (Research Gap G4):** All features use strictly $available\_at \le issue\_time$. Future observations or centered rolling averages are physically impossible to access.

---

## 2. Key Files, Functions, and Data Movement

```mermaid
flowchart TD
    subgraph Cleaned Inputs
        O["outages_cleaned.parquet<br/>(15-min intervals)"]
        W["weather_cleaned.parquet<br/>(Hourly ASOS observations)"]
        A["CountyAdjacency Table<br/>(Shared Borders)"]
    end

    subgraph Phase 3: Label Engine
        O --> LG["LabelGenerator"]
        LG -->|Check 6h History| Elig{"Eligible?"}
        Elig -->|No: ongoing/washout| LNull["LabelRow: target=None"]
        Elig -->|Yes: check 3h future| LTarget["LabelRow: target=1 (onset) or 0 (normal)"]
        LG --> EVT["EventRecord Table<br/>(10 independent storm episodes)"]
    end

    subgraph Phase 4: Feature Engine
        W & O & A --> FB["FeatureBuilder"]
        FB -->|Enforce available_at <= issue_time| FLocal["Local Context: wind, gust, rain, temp, pressure"]
        FB --> FHist["3-Hour History: gust_max_3h, precip_sum_3h, pressure_trend_3h"]
        FB --> FSpatial["Neighborhood Context: neighbor_gust_max, neighbor_rain, neighbor_dp"]
        FB --> FFresh["Data Freshness: max_weather_age, missing_weather_flag"]
        FLocal & FHist & FSpatial & FFresh --> FRow["pilot_features.parquet (640 rows, 22 cols)"]
    end
```

### Key Files Created:
1. `docs/contracts/label_definition.md`: Versioned contract specifying threshold ($\ge 100$), confirmation rule ($\ge 2$ consecutive readings), and eligibility semantics.
2. `src/gridguardian/features/labels.py`: Canonical `LabelGenerator` producing `LabelRow` and `EventRecord`.
3. `contracts/feature_schema.json`: Machine-readable catalog of feature groups, rolling windows, and units.
4. `src/gridguardian/features/builder.py`: Vectorized `FeatureBuilder` supporting batch training generation and single-snapshot replay inference.
5. `tests/test_labels_and_features.py`: 5 rigorous unit tests covering transient spikes, sustained crossings, ongoing exclusions, horizon boundaries, and anti-leakage.
6. Generated Releases in `data/processed/`:
   - `pilot_features.parquet` (640 rows, 429 eligible)
   - `pilot_labels.parquet` (30 positive onset events, 399 normal negatives, 211 ineligible)
   - `pilot_events.parquet` (10 ground truth storm episodes)

---

## 3. Concrete Worked Example (Actual Pipeline Output)

From our generated pilot dataset for Harris County (`48201`) at `issue_time = 2024-07-08 08:00:00 UTC`:

### Feature Vector Snapshot:
- `is_eligible`: `True` (all 24 readings in prior 6 hours were $< 100$)
- `wind_gust`: `24.8 m/s` (local current reading)
- `wind_gust_max_3h`: `26.2 m/s` (local peak gust)
- `precipitation_sum_3h`: `42.5 mm` (local heavy rain accumulation)
- `pressure_trend_3h`: `-4.8 hPa` (rapid barometric drop signaling approaching hurricane eye)
- `neighbor_wind_gust_max`: `31.5 m/s` (observed in adjacent coastal Galveston County `48167`)
- `neighbor_precip_sum_3h_mean`: `52.0 mm`
- `max_weather_age_minutes`: `15.0 min`
- `missing_weather_flag`: `False`

### Corresponding Supervisory Label:
- `sample_id`: `48201_20240708T080000Z`
- `target`: `1` (positive onset)
- `onset_time`: `2024-07-08 09:15:00 UTC` ($t + 1\text{h } 15\text{m}$, crossing $\ge 100$)
- `confirmation_time`: `2024-07-08 09:30:00 UTC` ($t + 1\text{h } 30\text{m}$, 2nd consecutive crossing)
- `label_status_reason`: `"crossing_and_confirmed"`

---

## 4. Architectural Trade-offs
- **Approach Chosen:** Dual-mode feature extraction (`build_snapshot_features` for single-step API inference, `build_features_dataframe` for vectorized historical training) sharing the exact same underlying logic.
- **Simpler Alternative:** Writing pandas vectorized window rolling functions in a Jupyter notebook for training, and re-implementing live feature logic inside FastAPI endpoints.
- **Why We Didn't Use the Simpler Alternative:** Notebook-only feature transformations inevitably drift from backend API implementations (a classic production failure known as *train/serve skew*). Having one single source of truth guarantees identical feature values during training and historical replay.
- **Limitation / Trade-off:** Iterating row-by-row across issue times is slightly slower than a single unconstrained pandas merge, but guarantees absolute anti-leakage protection (`available_at <= issue_time`).

---

## 5. Verification Checks Run and Outcomes
- `pytest tests/test_labels_and_features.py`:
  - Verified single-sample transient spike is NOT labeled positive ($Y=0$): PASSED.
  - Verified two-sample sustained crossing produces positive label ($Y=1$): PASSED.
  - Verified ongoing outage in lookback window is marked ineligible (`target=None`): PASSED.
  - Verified confirmation after the 3-hour horizon is classified as negative ($Y=0$): PASSED.
  - Verified zero data leakage when future weather rows exist: PASSED.
- Total pytest suite: **18 passed, 0 failed**.
- End-to-end dataset generation: Produced 640 feature rows and 640 label rows across all 10 pilot counties.

---

## 6. Hands-on Exercise & Viva Defense Questions

### Hands-on Exercise for You:
Inspect the generated features and labels by running this one-line Python check:
```powershell
python -c "import pandas as pd; f = pd.read_parquet('data/processed/pilot_features.parquet'); l = pd.read_parquet('data/processed/pilot_labels.parquet'); print('Features:', f.shape); print('Labels:', l.shape); print('Positives:', (l['target'] == 1).sum())"
```

### 3 Viva Questions & Answers:

**Q1: Why are counties with ongoing outages marked as ineligible rather than included as normal training samples?**
> *Answer Hint:* Including counties with ongoing outages would convert our problem into *outage status classification* rather than *onset early-warning forecasting*. A model could easily achieve high accuracy by simply predicting that an outage will continue if one is already happening. Excluding ongoing episodes ensures the model is evaluated solely on its ability to forecast *new transitions* into outages before they occur.

**Q2: What is the confirmation boundary rule and why is it necessary?**
> *Answer Hint:* Our forecast horizon is strictly $(t, t+3\text{h}]$. If an outage begins at $t + 2\text{h } 45\text{m}$, but its second confirmation reading does not arrive until $t + 3\text{h } 15\text{m}$, we cannot confirm it was a sustained episode within the 3-hour window. Therefore, for issue time $t$, it is assigned $Y_t = 0$. (At issue time $t+1\text{h}$, both readings fall well inside the window, and it will be assigned $Y_{t+1} = 1$).

**Q3: How do the neighborhood weather features provide spatial predictive power without electrical grid topology?**
> *Answer Hint:* Severe weather events (like convective storm bands or tropical storms) propagate geographically across neighboring counties. By calculating the maximum wind gust and mean pressure drop among adjacent counties, the model senses when a storm front is approaching the border before local instruments in the target county even record peak conditions.

---

## 7. Handoff Files & Readiness
- `data/processed/pilot_features.parquet` & `data/processed/pilot_labels.parquet` $\rightarrow$ Consumed by Member 1 Phase 5 (Splits) and Member 2 (ML model training & baselines).
- `src/gridguardian/features/builder.py` $\rightarrow$ Consumed by Member 3 (FastAPI real-time inference & replay engine).
- **Status:** Unblocked and ready for **Member 1 Phase 5: Chronological and Geographic Research Splits**.
