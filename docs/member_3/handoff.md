# Member 3 — Backend, MLOps and Replay Research Handoff

**Handoff Date:** 2026-11-17  
**From:** Member 3 (Backend, MLOps & Replay Engineer)  
**To:** Member 4 (Frontend & Visualization Engineer)  

---

## 1. Handoff Summary
Member 3 has completed all 6 phases:
- Shared OpenAPI contracts & Pydantic schemas
- Persistent SQLite/PostgreSQL forecast database
- Trusted live model server with calibrated probabilities and TreeSHAP attributions
- Timestamp-aware historical replay engine with step/run/pause controls
- Canonical event evaluator for episode recall and lead time
- Stress scenario benchmark evaluating data delay robustness (Research Gap G4)
- Containerized Docker & Docker Compose setup.

All components are verified by **30 passing automated tests**.

---

## 2. API Endpoints Available for Frontend (Member 4)

Base URL: `http://127.0.0.1:8000`

| Endpoint | Method | Purpose | Key Query/Body Parameters |
|---|---|---|---|
| `/health` | `GET` | API liveness status | None |
| `/ready` | `GET` | Model & data readiness probe | None |
| `/api/v1/counties` | `GET` | List pilot counties with metadata | None |
| `/api/v1/forecasts` | `GET` | Get forecast snapshot as of replay time | `run_id`, `as_of`, `fips` |
| `/api/v1/forecasts/{id}/explanation` | `GET` | Get TreeSHAP attributions for a prediction | `prediction_id` path param |
| `/api/v1/replays` | `POST` | Create a new historical replay run | `{"run_id": "...", "scenario_id": "..."}` |
| `/api/v1/replays/{id}` | `GET` | Poll replay clock state and step progress | `run_id` path param |
| `/api/v1/replays/{id}/control` | `POST` | Advance clock or pause execution | `{"action": "step"}` or `{"action": "run_all"}` |

---

## 3. Member 3 Status
**ALL 6 PHASES COMPLETE.**  
Ready for Member 4 to construct the **Frontend React Visualization Dashboard**!
