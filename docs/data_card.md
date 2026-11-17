# GridGuardian Data Card

**Dataset Version:** 1.0  
**Domain:** Power Outage Risk Forecasting & Geospatial Weather Analytics  
**Date:** 2026-11-17  

---

## 1. Dataset Overview & Intended Use
GridGuardian datasets provide hourly-cadence historical feature vectors, binary outage onset labels, and research partition manifests for short-term (3-hour ahead) county-level power outage risk forecasting.

- **Primary Task:** Binary classification of power outage episode onset within the next 3 hours ($Y_t \in \{0, 1\}$).
- **Intended Use:** Training and evaluating calibrated, explainable ML models (XGBoost, Logistic Regression) under realistic data availability.
- **Prohibited Use:** Direct real-time operation of high-voltage transmission equipment or claims of proved physical component failure causation.

---

## 2. Data Sources & Provenance

| Source | Publisher | Resolution | Assumed Latency | Variables Extracted |
|---|---|---|---|---|
| **EAGLE-I** | US Dept of Energy / ORNL | 15-minute | +15 minutes | Customer outages by county FIPS |
| **NOAA GHCNh** | NOAA NCEI | Hourly | +60 minutes | Wind speed, peak gust, precipitation, air temperature, surface pressure |
| **Census TIGER** | US Census Bureau | Static | Immediate | County shared-border adjacency mapping |

---

## 3. Geographic & Temporal Boundaries

- **Pilot Region:** Texas Gulf Coast Corridor (10 Counties):
  - *Development Region (8 counties):* Harris (`48201`), Galveston (`48167`), Brazoria (`48039`), Fort Bend (`48157`), Montgomery (`48339`), Liberty (`48291`), Chambers (`48071`), Waller (`48473`).
  - *Held-out Geographic Test Region (2 counties):* Wharton (`48481`), Matagorda (`48321`).
- **Temporal Window:** July 7, 2024 00:00 UTC to July 10, 2024 00:00 UTC (Pre-landfall convective squalls through Hurricane Beryl landfall and recovery).

---

## 4. Research Partitions & Prevalence

| Split Partition | Time Interval (UTC) | Sample Count | Positives | Prevalence | Research Purpose |
|---|---|:---:|:---:|:---:|---|
| **Train** | `07-07 06:00` to `07-07 21:00` | 107 | 9 | 8.41% | Model fitting with class weighting |
| **Calibration** | `07-07 22:00` to `07-08 01:00` | 32 | 8 | 25.00% | Platt / Isotonic probability calibration at natural prevalence |
| **Policy Validation** | `07-08 02:00` | 8 | 8 | 100.0% | Alert threshold ($P^*$) tuning under false-alert budget |
| **Future Test** | `07-08 03:00` to `07-09 21:00` | 178 | 8 | 4.49% | Strictly temporal out-of-time evaluation |
| **Geographic Test** | `07-07 06:00` to `07-09 21:00` | 78 | 9 | 11.54% | Strictly spatial out-of-region transfer evaluation |
| **Excluded** | Active landfall / recovery | 237 | N/A | N/A | Excluded from onset scoring (ongoing episodes / washout) |

**Split Manifest SHA-256:** `9bcba10d0ad2cd6d5b4244ac44e8e70f80ad34c55c9d1f0e9790b38d15f9a559`

---

## 5. Known Limitations
1. **Reporting Latency:** EAGLE-I aggregates utility scrapers with variable refresh rates; a 15-minute operational lag is modeled as a lower bound.
2. **Observational Association vs. Causality:** A high wind gust feature attribution reflects predictive correlation, not proof that wind felled a specific conductor.
3. **Small County Disparities:** Absolute 100-customer thresholds represent different population fractions across counties (e.g., Harris County with 2M customers vs. Waller County with 26k customers). Sensitivity studies at $\theta \in \{50, 100, 250\}$ must be consulted.
