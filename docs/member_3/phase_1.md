# Member 3 — Phase 1: Shared Contracts and API Foundation

**Status:** DONE  
**Date:** 2026-11-17  
**Owner:** Member 3 (Backend, MLOps, and Replay Engineer)  

---

## 1. What was built, the problem it solves, and research gap connection
We established the architectural foundation and shared data contracts for the entire GridGuardian system. 

In a distributed 4-member machine learning project, the most common failure mode is **silent schema divergence**—for example, Member 1 encoding county FIPS as an integer (`1001` instead of `"01001"`), Member 2 producing uncalibrated probability numbers or formatted percentage strings (`"78%"`), Member 3 writing API routes that assume different dictionary keys, and Member 4 displaying `0%` risk when data is actually missing or when an outage is already ongoing.

To solve this, we formalized strict Pydantic data schemas in `src/gridguardian/contracts/schemas.py`, established honest system endpoints (`/health` and `/ready`), built verified synthetic test fixtures, and launched the FastAPI core service.

This connects directly to:
- **Research Gap G2 (Reliable Probabilities):** Enforcing that probabilities are float numbers in $[0.0, 1.0]$ and strictly null for ongoing episodes or ineligible counties.
- **Research Gap G4 (Realistic Data Availability):** Enforcing explicit `event_time` and `available_at` fields on every observation to prevent retrospective data leakage (no time travel).

---

## 2. Important Files and Data Flow

```mermaid
flowchart LR
    A["Raw Data Sources"] --> M1["Member 1: Data Engine<br/>OutageObservation<br/>WeatherObservation"]
    M1 --> Feat["FeatureRow & LabelRow<br/>(3h Horizon, UTC)"]
    Feat --> M2["Member 2: ML Engine<br/>XGBoost + Calibrator"]
    M2 --> Pred["PredictionPayload &<br/>ExplanationPayload"]
    Pred --> M3["Member 3: FastAPI Backend<br/>/api/v1/forecasts"]
    M3 --> M4["Member 4: React UI<br/>Map & Replay Dashboard"]
```

### Key Files Created:
1. `src/gridguardian/contracts/schemas.py`: Canonical Pydantic schemas shared across all members.
2. `tests/fixtures/synthetic_fixtures.py`: Explicitly marked synthetic test fixtures with realistic Hurricane Beryl landfall era values.
3. `apps/api/main.py`: FastAPI application entry point with CORS and route mounting.
4. `apps/api/routes/health.py`: Liveness (`/health`) and honest readiness (`/ready`) probes.
5. `apps/api/routes/forecasts.py`: Forecast query and SHAP explanation endpoints.
6. `apps/api/routes/counties.py`: Pilot county metadata and coordinates endpoint.
7. `tests/test_contracts.py` & `tests/test_api.py`: Automated pytest suites.

---

## 3. Concrete Worked Example (Actual Phase Output)

Here is a verified prediction response from `GET /api/v1/forecasts/pred_48201_20240708T120000Z/explanation`:
```json
{
  "explanation_id": "exp_48201_20240708T120000Z",
  "target_model_version": "xgb_calibrated_v1.0.0",
  "scale": "log_odds",
  "base_value": -2.45,
  "top_contributions": [
    {
      "feature_name": "wind_gust_max_3h",
      "display_name": "Local Peak Wind Gust (3h)",
      "feature_group": "wind",
      "feature_value": 29.0,
      "attribution": 1.85
    },
    {
      "feature_name": "neighbor_wind_gust_max",
      "display_name": "Neighbor County Peak Gust",
      "feature_group": "neighborhood",
      "feature_value": 27.0,
      "attribution": 0.92
    },
    {
      "feature_name": "pressure_trend_3h",
      "display_name": "Surface Pressure Drop (3h)",
      "feature_group": "pressure_temp",
      "feature_value": -6.4,
      "attribution": 0.74
    }
  ],
  "other_features_residual": 0.15,
  "explanation_quality": "ok"
}
```

Notice:
- `base_value = -2.45` is in log-odds space ($\sigma(-2.45) \approx 0.079$, matching the base event prevalence of ~8%).
- Peak wind gust and neighbor gust push the risk higher (+1.85 and +0.92 log-odds), leading to an overall calibrated probability of 0.78.

---

## 4. Architectural Trade-offs
- **Approach Chosen:** Pydantic v2 data models with custom field validators and strict type coercion.
- **Simpler Alternative:** Plain Python dictionaries or dataclasses.
- **Why We Didn't Use the Simpler Alternative:** Dictionaries silently accept invalid FIPS integers like `1001` instead of `"01001"`, allow negative outage counts, and do not validate that `available_at >= event_time`. Pydantic raises immediate, helpful validation errors at runtime.
- **Limitation / Trade-off:** Pydantic adds slight validation overhead per object compared to raw tuples, but in batch processing, Member 1 uses Arrow/Parquet vectorized tables, while Pydantic handles API boundaries and inter-service serialization.

---

## 5. Verification Checks Run and Outcomes
Ran unit and integration tests via `pytest`:
- `tests/test_contracts.py`: Validated FIPS regex, chronological integrity, and probability constraints.
- `tests/test_api.py`: Validated `/health`, `/ready`, `/api/v1/forecasts`, `/api/v1/counties`.
- All checks PASSED.

---

## 6. Hands-on Exercise & Viva Defense Questions

### Hands-on Exercise for You:
Run the test suite in your terminal to see the contract validation pass:
```powershell
python -m pytest tests/ -v
```

### 3 Viva Questions & Answers:

**Q1: What is the technical difference between the `/health` and `/ready` endpoints in our architecture?**
> *Answer Hint:* `/health` is a liveness probe confirming the server process is alive and responding to network requests. `/ready` is a dependency probe checking whether required machine learning bundles (`.json` / `.joblib`) and processed datasets exist on disk. A system can be healthy (running) without being ready (missing model weights).

**Q2: Why must the probability field be `None` (null) rather than `0.0` when a county has an ongoing outage?**
> *Answer Hint:* An ongoing outage is NOT a zero-risk scenario; it is an existing outage event. The model's task is *onset forecasting* (predicting whether a currently normal county will *enter* an outage in the next 3 hours). Reporting `0.0%` would mislead emergency operators into thinking the county is safe, while it is actually already without power.

**Q3: Why is county FIPS strictly typed as a 5-digit string with a regex pattern rather than an integer?**
> *Answer Hint:* US FIPS codes are hierarchical strings where the first 2 digits represent the state and the last 3 represent the county. Many states have leading zeros (e.g., Alabama is `01`, so Autauga County is `01001`). If stored as an integer, `01001` becomes `1001` (4 digits), breaking geospatial joins with Census shapefiles.

---

## 7. Handoff Files & Readiness
- `src/gridguardian/contracts/schemas.py` $\rightarrow$ Consumed by Member 1 (data), Member 2 (ML), Member 3 (API), Member 4 (frontend).
- `tests/fixtures/synthetic_fixtures.py` $\rightarrow$ Consumed by Member 4 (frontend mocking) and Member 3 (test suite).
- **Readiness:** Checkpoint A Foundation is fully operational and unblocked.
