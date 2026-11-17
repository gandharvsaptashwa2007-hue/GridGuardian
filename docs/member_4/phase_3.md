# Member 4 — Phase 3: Faithful TreeSHAP Explainability & Operations Briefing

## 1. What Was Built
- **TreeSHAP Feature Attribution Visualizer (`apps/web/src/components/ExplainabilityPanel.tsx`):**
  - Waterfall attribution bar chart displaying local feature contributions to model log-odds.
  - Group categorization badges:
    - `[Neighborhood Context]`: `neighbor_wind_gust_max`, `neighbor_pressure_trend_mean`.
    - `[Barometric]`: `surface_pressure`, `pressure_trend_3h`.
    - `[Local Wind]`: `wind_speed`, `wind_gust`.
    - `[Sub-threshold History]`: `recent_outage_max_below_thresh`.
    - `[Precipitation]`: `precipitation_sum_3h`.
  - Color-coded signed attributions: Crimson bars indicate positive contributions increasing outage likelihood; emerald bars indicate stabilizing negative contributions.
- **Scientific Integrity Guardrail:**
  - Explicit prominent disclaimer: *"SHAP reflects statistical model association, not physical causality."*
- **Automated Operations Briefing:**
  - Plain-language narrative summary describing actionable risk drivers and emergency crew staging recommendations.

## 2. Why It Is Needed
Black-box machine learning models are routinely rejected by utility operations and municipal authorities because operators cannot verify whether an alert is triggered by physical storm conditions or statistical noise. Providing faithful TreeSHAP attributions with grouped neighborhood context builds operational trust.

## 3. How It Works (Viva Defense Questions)
- **Q1: What scale are TreeSHAP contributions shown in, and why?**
  - *Answer:* Attributions are computed in log-odds space because TreeSHAP additive efficiency holds linearly in log-odds ($f(x) = \phi_0 + \sum \phi_i$). Transforming individual feature contributions directly into probability space violates additivity.
- **Q2: What is the highest contributing feature during Hurricane Beryl eyewall approach?**
  - *Answer:* In coastal counties like Harris and Galveston, `neighbor_wind_gust_max` and `pressure_trend_3h` dominate, proving that spatial neighborhood conditions provide early warning before local winds exceed damaging thresholds.
