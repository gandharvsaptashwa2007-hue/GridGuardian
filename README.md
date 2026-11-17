# GridGuardian 🛡️⚡

**Explainable and Calibrated Short-Term Power-Outage Risk Forecasting with Neighborhood Weather Context**

[![Tests](https://img.shields.io/badge/tests-9%20passed-brightgreen.svg)]()
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)]()
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688.svg)]()
[![License](https://img.shields.io/badge/license-MIT-green.svg)]()

---

## 📌 Executive Summary

Every hour, **GridGuardian** estimates the probability that a county currently below an outage threshold will enter a sustained outage episode within the next **three hours**.

The system pairs:
- **Class-Weighted XGBoost** and baseline models for rare-event imbalance.
- **Local & Geographic Neighborhood Weather Context** (capturing storm front progression across county boundaries).
- **Separate Probability Calibration** (Platt / Isotonic calibration to ensure probabilities reflect true empirical risk).
- **TreeSHAP Feature Attributions** (interpretable predictive factors without claiming physical causation).
- **Timestamp-Aware Historical Replay** under realistic communication latency and missingness scenarios.

---

## 🏛️ Architecture & Role Structure

| Role | Domain | Primary Code Directories |
|---|---|---|
| **Member 1** | Data & Geospatial Engineering | `src/gridguardian/data/`, `src/gridguardian/features/` |
| **Member 2** | ML, Calibration & Explainability | `src/gridguardian/ml/`, `src/gridguardian/evaluation/probability.py` |
| **Member 3** | Backend, MLOps & Historical Replay | `apps/api/`, `src/gridguardian/replay/`, `src/gridguardian/evaluation/events.py` |
| **Member 4** | Frontend & Research Visualization | `apps/web/` |

---

## 🚀 Quickstart

### 1. Installation
Clone the repository and install dependencies:
```bash
git clone https://github.com/gandharvsaptashwa2007-hue/GridGuardian.git
cd GridGuardian
pip install -r requirements.txt
```

### 2. Run Tests
Validate shared contracts and API endpoints:
```bash
python -m pytest tests/ -v
```

### 3. Launch FastAPI Development Server
```bash
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000 --reload
```
- Interactive API Documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Liveness Probe: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
- Readiness Probe: [http://127.0.0.1:8000/ready](http://127.0.0.1:8000/ready)

---

## 📄 Documentation
- Detailed implementation notes for each member are maintained under `docs/member_1/` through `docs/member_4/`.
- Phase 1 Foundation notes: [`docs/member_3/phase_1.md`](docs/member_3/phase_1.md).
