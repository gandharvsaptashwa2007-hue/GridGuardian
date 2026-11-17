# Member 4 — Phase 1: Frontend Architecture & Foundation

## 1. What Was Built
- **React 18 + Vite + TypeScript Application Shell (`apps/web/`):**
  - Standalone SPA dashboard connected to FastAPI backend (`/api/v1`) via high-performance Vite reverse proxy.
  - Zero-runtime crash typed interface mirroring canonical Pydantic contracts (`CountyMetadata`, `PredictionPayload`, `ExplanationPayload`, `ReplayState`, `EvaluationMetrics`).
- **Resilient API Client (`src/api/client.ts`):**
  - Robust asynchronous client handling forecasts, live/replay controls, explanations, and model evaluation benchmarks.
  - Built-in graceful degradation / synthetic fixtures fallback allowing standalone inspection and emergency offline resilience.
- **Mission-Critical Design System (`src/index.css`):**
  - Ultra-modern control room aesthetic (ERCOT / NOAA operations center visual hierarchy).
  - Explicit 5-tier risk token system:
    - **Low Risk ($P < 0.15$):** Emerald `#10b981` (normal operations).
    - **Watch Risk ($0.15 \le P < 0.40$):** Amber `#f59e0b` (elevated squall activity).
    - **High Alert ($P \ge 0.40$):** Crimson `#ef4444` with subtle pulse animation (imminent episode onset).
    - **Ongoing Episode:** Electric Purple `#a855f7` (strict forecaster suppression).
    - **Unavailable / Degraded:** Slate `#64748b` (sensor or latency faults).

## 2. Why It Is Needed
Grid operations centers and disaster response coordinators cannot digest raw model weights or JSON logs under hurricane conditions. A high-fidelity, explainable, and calibrated visual interface bridges the gap between machine learning research and emergency staging decisions.

## 3. How It Works (Viva Defense Questions)
- **Q1: Why are ongoing outages represented in purple with no probability rather than 1.0 (100%)?**
  - *Answer:* In accordance with Research Formulation §3.2, predicting an outage when a county is already experiencing one is redundant and creates target leakage. Ground truth labels only evaluate *onset* from an operating state. Presenting 100% would deceive grid operators into believing an onset was predicted rather than acknowledging an already ongoing disaster.
- **Q2: How does the client guarantee type safety with the backend?**
  - *Answer:* TypeScript schemas in `src/types/index.ts` strictly enforce the same validation bounds as Pydantic in `src/gridguardian/contracts/schemas.py`, ensuring probabilities are strictly clamped to $[0.0, 1.0]$ when issued and `null` when ongoing.
