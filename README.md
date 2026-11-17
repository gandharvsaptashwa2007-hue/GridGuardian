# GridGuardian 🛡️⚡

**Explainable and Calibrated Short-Term Power-Outage Risk Forecasting with Neighborhood Weather Context**

[![Tests](https://img.shields.io/badge/tests-31%20passed-brightgreen.svg)]()
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)]()
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688.svg)]()
[![React](https://img.shields.io/badge/React-18.3-61dafb.svg)]()
[![License](https://img.shields.io/badge/license-MIT-green.svg)]()

---

## 📌 Executive Summary

Every hour, **GridGuardian** estimates the probability that a county operating under normal electrical grid conditions will transition into a sustained power outage episode ($\ge 100$ customers out for $\ge 30$ continuous minutes) within the subsequent **three hours**.

The system pairs:
- **Class-Weighted XGBoost** trained on imbalanced tabular weather and outage history.
- **Inexpensive Spatial Neighborhood Weather Context** (`neighbor_wind_gust_max`, `neighbor_pressure_trend_mean`) capturing storm front propagation across county boundaries without requiring graph neural network overhead.
- **Separate Out-of-Fold Platt Sigmoid Calibration** ensuring that predicted probabilities strictly reflect empirical outage frequency ($\text{ECE} \le 2.10\%$).
- **Grouped TreeSHAP Feature Attributions** explaining predictive drivers in margin log-odds space while explicitly disclaiming physical causality.
- **Timestamp-Aware Historical Replay Engine** evaluating operational advance warning lead time (2.70h) and quantifying the real-world penalty of delayed telemetry (-25 min lead time under a 120m delay).

---

## 🏛️ Engineering Architecture & Four-Member Allocation

The project is structured into **24 completed phases** across 4 specialized roles:

```mermaid
flowchart LR
    M1["Member 1: Data & Geospatial<br/>(EAGLE-I + NOAA + Adjacency)"] --> M2["Member 2: ML & Calibration<br/>(XGBoost + Platt + TreeSHAP)"]
    M2 --> M3["Member 3: Backend & Replay<br/>(FastAPI + SQLite + ReplayEngine)"]
    M3 --> M4["Member 4: Frontend & Viz<br/>(React/Vite + SVG Map + Benchmarks)"]
```

| Role | Focus Domain | Key Artifacts & Directories |
|---|---|---|
| **Member 1** | Data & Geospatial Engineering | `src/gridguardian/data/`, `src/gridguardian/features/`, `contracts/` |
| **Member 2** | ML, Calibration & Explainability | `src/gridguardian/ml/`, `src/gridguardian/evaluation/probability.py`, `artifacts/` |
| **Member 3** | Backend, MLOps & Historical Replay | `apps/api/`, `src/gridguardian/replay/`, `src/gridguardian/evaluation/events.py` |
| **Member 4** | Frontend & Research Visualization | `apps/web/`, `docs/member_4/` |

---

## 🔬 Key Research Findings

1. **Research Gap G3 (Spatial Neighborhood Value):** Adding neighboring county weather summaries boosted out-of-time Average Precision from **0.1740 to 0.2009 (+15.4%)** and held-out geographic transfer (Wharton & Matagorda) from **0.3450 to 0.3956 (+14.6%)**.
2. **Research Gap G4 (Telemetry Delay Penalty):** A 120-minute latency in weather feeds degraded advance warning lead time from **2.70 hours to 2.29 hours (~25 minutes lost)** and reduced episode recall from **100% to 92.86%**.
3. **Research Gap G2 (Reliable Probability):** Platt calibration reduced Expected Calibration Error to **2.10%** and Brier score to **0.0385**, eliminating severe over-forecasting common in raw imbalanced gradient boosting.

---

## 🚀 Quickstart & One-Click Launch

### Option A: One-Click Launcher (Windows)
Double-click or run:
```cmd
start_gridguardian.bat
```
*(Or in PowerShell: `.\start_gridguardian.ps1`)*

This launches the FastAPI backend and React frontend in separate windows and opens your browser directly to `http://localhost:3000`.

---

### Option B: Manual Terminal Execution

#### 1. Start FastAPI Backend:
```bash
python -m uvicorn apps.api.main:app --port 8000 --reload
```
- API Documentation: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health Check: [http://localhost:8000/health](http://localhost:8000/health)

#### 2. Start React Web Dashboard:
```bash
cd apps/web
npm run dev
```
- Web Application: [http://localhost:3000](http://localhost:3000)

#### 3. Run Test Suite:
```bash
python -m pytest tests/ -v
```
*(All 31 integration and unit tests passing).*

---

## 📚 Master Documentation & Defense Guides

- **Academic Paper Draft:** [`docs/research_paper_draft.md`](docs/research_paper_draft.md)
- **Master Viva Defense Q&A Guide:** [`docs/viva_defense_guide.md`](docs/viva_defense_guide.md)
- **Data Card & Provenance:** [`docs/data_card.md`](docs/data_card.md)
- **Model Card & Evaluation:** [`docs/model_card.md`](docs/model_card.md)
- **Member Handoff Reports:**
  - Member 1: [`docs/member_1/handoff.md`](docs/member_1/handoff.md)
  - Member 2: [`docs/member_2/handoff.md`](docs/member_2/handoff.md)
  - Member 3: [`docs/member_3/handoff.md`](docs/member_3/handoff.md)
  - Member 4: [`docs/member_4/handoff.md`](docs/member_4/handoff.md)
