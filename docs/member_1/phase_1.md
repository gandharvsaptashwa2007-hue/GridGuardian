# Member 1 — Phase 1 & 2: Data Ingestion, Source Adapters, and Geospatial Mapping

**Status:** DONE  
**Date:** 2026-11-17  
**Owner:** Member 1 (Data and Geospatial Engineer)  

---

## 1. What was built, the problem it solves, and research gap connection
We implemented the robust, reproducible ingestion, cleaning, and geographic alignment engine for GridGuardian.

### The Problem Solved:
Real-world power outage and meteorological telemetry datasets are messy, asynchronous, and prone to retrospective data leakage:
1. **Time Inconsistency:** Weather observations are recorded hourly, while public outage records (EAGLE-I) are recorded every 15 minutes.
2. **Data Leakage (Time-Travel):** In standard ML pipelines, engineers mistakenly use observations timestamped at 12:00 PM as if they were immediately available at 12:00 PM. In reality, NOAA archives take ~60 minutes to ingest, and outage aggregations take ~15 minutes.
3. **Sensor Missingness vs. Physical Zeros:** Converting a missing wind gust reading (`NaN`) to `0.0 m/s` injects false calm weather signals into the classifier.
4. **FIPS Degradation:** Loading county FIPS codes as integers strips leading zeros (`01001` becomes `1001`), destroying geographic shapefile joins.

### Research Gap Connection:
- **Research Gap G3 (Geographic Context):** Implemented `CountyAdjacency` mapping based on US Census Bureau boundaries, enabling neighboring county weather aggregation without requiring proprietary power-grid simulations.
- **Research Gap G4 (Realistic Availability):** Enforced `available_at = event_time + delay` on every observation to guarantee historical replay validity.

---

## 2. Key Files, Functions, and Data Movement

```mermaid
flowchart TD
    subgraph Raw Data Ingestion
        R1["raw_pilot_outages.csv<br/>(15-min intervals)"] --> E["EagleIDataAdapter.clean()"]
        R2["raw_pilot_weather.csv<br/>(Hourly ASOS readings)"] --> W["NOAAWeatherAdapter.clean()"]
    end

    subgraph Cleaning & Alignment
        E -->|Zero-pad FIPS, enforce non-negative, dedup| P1["outages_cleaned.parquet<br/>(available_at = event_time + 15m)"]
        W -->|Preserve NaNs, normalize m/s, mm, hPa| P2["weather_cleaned.parquet<br/>(available_at = event_time + 60m)"]
    end

    subgraph Geospatial Adjacency
        C["US Census Adjacency"] --> ADJ["CountyAdjacency.get_neighbors()"]
    end

    P1 & P2 & ADJ --> Phase3["Member 1 Phase 3 & 4:<br/>Labeling & Neighborhood Feature Engine"]
```

### Files Created:
1. `src/gridguardian/data/base.py`: Abstract `BaseSourceAdapter` enforcing standardized `ingest`, `clean`, and `save_processed`.
2. `src/gridguardian/data/eagle_i.py`: Outage adapter parsing 15-minute observations and computing realistic +15m availability timestamps.
3. `src/gridguardian/data/noaa_weather.py`: Weather adapter normalizing metric units (m/s, mm, hPa, °C) and enforcing strict physical bounds.
4. `src/gridguardian/data/county_adjacency.py`: US Census Bureau county border adjacency lookup table for our 10 pilot counties.
5. `src/gridguardian/data/pilot.py` & `src/gridguardian/data/cli.py`: Reproducible pilot dataset generator covering Hurricane Beryl severe-weather timeline (July 7–10, 2024).
6. `data/manifests/source_manifest.json` & `data/manifests/data_dictionary.md`: Full metadata documentation with checksums and physical units.
7. `tests/test_data_pipeline.py`: Comprehensive automated tests.

---

## 3. Concrete Worked Example (Actual Pipeline Output)

When executing `python -m gridguardian.data.cli --pilot`, the pipeline ingests and cleans real records:

### Outage Record Transformation:
```text
Raw Input:
fips_code: 48201 (Harris County)
run_start_time: 2024-07-08T09:00:00Z
customers_out: 24500

Cleaned Parquet Output:
county_fips: "48201" (string)
event_time: 2024-07-08 09:00:00+00:00 (UTC)
available_at: 2024-07-08 09:15:00+00:00 (UTC, +15m delay enforced)
customers_out: 24500
quality_status: "ok"
```

### Weather Record Transformation:
```text
Raw Input:
county_fips: 48201
event_time: 2024-07-08T08:00:00Z
wind_speed: 21.4 m/s
wind_gust: 34.2 m/s
precipitation_1h: 38.0 mm
surface_pressure: 982.5 hPa

Cleaned Parquet Output:
county_fips: "48201"
event_time: 2024-07-08 08:00:00+00:00 (UTC)
available_at: 2024-07-08 09:00:00+00:00 (UTC, +60m delay enforced)
wind_gust: 34.2 (m/s preserved, bounds checked)
surface_pressure: 982.5 (hPa)
```

---

## 4. Architectural Trade-offs
- **Approach Chosen:** Partitioned Apache Parquet files using PyArrow with columnar encoding and deterministic deduplication.
- **Simpler Alternative:** Dumping raw joined tables into single giant CSV files.
- **Why We Didn't Use the Simpler Alternative:** A national outage dataset has over 50 million rows. CSVs cause Out-Of-Memory (OOM) crashes, do not store timezone data natively, and read 10x slower than Parquet.
- **Limitation / Trade-off:** Parquet is a binary format that cannot be edited in a simple text editor, but it provides instant columnar scans and strong typing.

---

## 5. Verification Checks Run and Outcomes
- `pytest tests/test_data_pipeline.py`:
  - Verified FIPS zero-padding and negative count filtering: PASSED.
  - Verified preservation of `NaN` for missing wind gust: PASSED.
  - Verified county adjacency relationships: PASSED.
  - Verified end-to-end pilot pipeline execution: PASSED.
- CLI verification: `python -m gridguardian.data.cli --pilot` produced 2,890 cleaned outage rows and 730 cleaned weather rows across all 10 counties.
- Total pytest suite: **13 passed**.

---

## 6. Hands-on Exercise & Viva Defense Questions

### Hands-on Exercise for You:
Run the data pipeline CLI in your terminal:
```powershell
python -m gridguardian.data.cli --pilot
```
Inspect the generated files in `data/processed/`.

### 3 Viva Questions & Answers:

**Q1: Why is an explicit `available_at` timestamp recorded separately from `event_time`?**
> *Answer Hint:* `event_time` is when the physical phenomenon occurred in nature (e.g. 12:00 PM), whereas `available_at` is when that data was realistically received, ingested, and available to the forecasting model (e.g. 1:00 PM for hourly weather). Without `available_at`, any backtest or replay commits retrospective data leakage (using future data to predict the past).

**Q2: Why must missing wind gust be stored as `NaN` rather than imputed to `0.0` during data cleaning?**
> *Answer Hint:* A missing gust measurement usually indicates sensor absence or communication dropout, not zero wind. If imputed to `0.0 m/s`, the ML model will learn that severe dropouts mean calm weather, causing false negatives during severe storms. Imputation must only be handled at the ML pipeline stage using training-data-derived policies.

**Q3: How does the county adjacency table support the core research goal of GridGuardian?**
> *Answer Hint:* Power grids are regional, and weather systems (such as hurricane squalls or derecho fronts) travel across geographic borders. By mapping neighboring counties, we compute spatial context features (such as peak gust in neighboring counties) without needing expensive or proprietary electrical grid topology models.

---

## 7. Handoff Files & Readiness
- `data/processed/outages_cleaned.parquet` & `data/processed/weather_cleaned.parquet`: Ready for Member 1 Phase 3 (label generation) and Phase 4 (feature engineering).
- `src/gridguardian/data/county_adjacency.py`: Consumed by neighborhood feature aggregator.
- **Status:** Unblocked and ready for Phase 3 & 4.
