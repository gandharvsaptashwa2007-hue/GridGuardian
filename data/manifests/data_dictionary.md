# GridGuardian Data Dictionary

This document defines the schema, data types, physical units, valid ranges, and missingness semantics for all cleaned observation records produced by Member 1.

---

## 1. Outage Observations (`outages_cleaned.parquet`)

| Column Name | Type | Physical Unit | Valid Range | Nullable | Description |
|---|---|---|---|---|---|
| `county_fips` | `string` | N/A | 5-digit regex (`^\d{5}$`) | No | Zero-padded US County FIPS code (e.g., `48201` for Harris County, TX). |
| `event_time` | `timestamp[us, tz=UTC]` | ISO-8601 UTC | Historical | No | Scheduled 15-minute observation timestamp. |
| `available_at` | `timestamp[us, tz=UTC]` | ISO-8601 UTC | `available_at >= event_time` | No | Timestamp when observation was available for inference (assumes +15 min delay). |
| `customers_out` | `int64` | Customer accounts | $\ge 0$ | No | Number of electricity customer accounts reported without power. |
| `quality_status` | `string` | Categorical | `ok`, `degraded`, `unavailable` | No | Source data quality assessment flag. |
| `source_id` | `string` | Identifier | N/A | No | Provenance identifier (`eagle_i_historical`). |

---

## 2. Weather Observations (`weather_cleaned.parquet`)

| Column Name | Type | Physical Unit | Valid Range | Nullable | Description |
|---|---|---|---|---|---|
| `county_fips` | `string` | N/A | 5-digit string | No | County FIPS identifier associated with the reporting weather station. |
| `station_id` | `string` | ICAO / WBAN | N/A | Yes | Meteorological station code (e.g. `KHOU` for Houston Hobby). |
| `event_time` | `timestamp[us, tz=UTC]` | ISO-8601 UTC | Historical | No | Measurement timestamp. |
| `available_at` | `timestamp[us, tz=UTC]` | ISO-8601 UTC | `available_at >= event_time` | No | Ingestion availability timestamp (assumes +60 min delay for NOAA archive processing). |
| `wind_speed` | `float64` | Meters per second (m/s) | $[0.0, 100.0]$ | Yes | Mean sustained wind speed over measurement interval. |
| `wind_gust` | `float64` | Meters per second (m/s) | $[0.0, 120.0]$ | Yes | Peak instantaneous wind gust. Missing gust is preserved as `NaN` (never 0). |
| `precipitation_1h` | `float64` | Millimeters (mm) | $[0.0, 300.0]$ | Yes | Liquid precipitation accumulated over the previous 1 hour. |
| `temperature` | `float64` | Degrees Celsius (°C) | $[-50.0, 60.0]$ | Yes | Dry-bulb ambient air temperature. |
| `surface_pressure`| `float64` | Hectopascals (hPa) | $[850.0, 1100.0]$ | Yes | Barometric surface / sea-level pressure. |
| `quality_status` | `string` | Categorical | `ok`, `degraded`, `unavailable` | No | Data quality indicator flag. |

---

## 3. Important Missingness Semantics
- **Missing Sensor $\neq$ Zero Value:** If an anemometer fails or a station does not record wind gust, the value is stored as `NaN` / `null`. Converting missing gust to `0.0 m/s` would introduce false calm weather signals into the ML model.
- **Explicit Zero Rain:** A recorded `0.0 mm` precipitation observation means rain gauge reported zero precipitation, which is mathematically and physically distinct from an absent report.
