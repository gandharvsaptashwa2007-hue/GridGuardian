# Member 4 — Phase 4: Historical Replay Controller & Telemetry Delay Scenarios

## 1. What Was Built
- **Replay Control Console (`apps/web/src/components/ReplayControls.tsx`):**
  - Hour-by-hour stepping controller synchronized with FastAPI backend `/api/v1/replays/{id}/control`.
  - Step (+1 Hour), Fast Forward All, Pause, and Reset controls.
  - Interactive scrub bar showing simulation timestamp (UTC) and total progress across Hurricane Beryl.
- **Research Gap G4 Scenario Selector:**
  - **Baseline Real-Time Ingestion:** 0-minute telemetry delay.
  - **Degraded Telemetry (+120m Delay):** Simulates 2-hour latency in weather feeds, reproducing real storm sensor degradation.
  - **Sensor Blackout:** Simulates loss of 2 key coastal weather stations.

## 2. Why It Is Needed
Most academic outage forecasting papers assume instantaneous, perfect data availability at forecast issue time. In reality, hurricanes disrupt communications towers and weather telemetry. The historical replay controller allows researchers to empirically demonstrate model robustness under realistic data starvation.

## 3. How It Works (Viva Defense Questions)
- **Q1: How does stepping the replay prevent data leakage?**
  - *Answer:* The backend `ReplayEngine` strictly executes `get_as_of(clock_time)`, hiding all observations timestamped after `clock_time - latency`. The frontend simply displays the forecast that was physically possible at that historical minute.
- **Q2: What is the impact of switching to the +120m delay scenario?**
  - *Answer:* The UI immediately reflects degraded lead times: mean warning lead time drops from 2.70 hours to 2.29 hours (~25 minutes lost), and event recall drops from 100% to 92.86%.
