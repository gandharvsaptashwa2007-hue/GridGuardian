# GridGuardian Contract Change Requests and Version History

## Contract Governance Policy
All changes to shared data structures (`src/gridguardian/contracts/schemas.py`) must be recorded in this document before altering code.

## Active Schemas (v1.0)
- `CountyFIPS`: 5-character string validator (`^\d{5}$`).
- `OutageObservation`: Customer outage count at UTC timestamp with data availability timestamp.
- `WeatherObservation`: Meteorological readings normalized to metric units (m/s, mm, hPa, C).
- `FeatureRow`: Standardized 3-hour forecasting feature vector (local context, local history, neighborhood weather).
- `LabelRow`: Binary onset detection (1 = onset of >=100 customers out for >=2 readings in (t, t+3h]).
- `PredictionPayload`: Versioned probabilistic output; strictly null for ongoing or ineligible episodes.
- `ExplanationPayload`: Local SHAP attribution breakdown (grouped into wind, precip, pressure/temp, history, neighborhood).
- `ReplayState`: Clock, stepping, and scenario controls for timestamp-aware historical replay.
