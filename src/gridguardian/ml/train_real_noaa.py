"""
Trains a dedicated XGBoost + Isotonic Calibrated model on Real 2024 NOAA Observations.
Saves independently to artifacts/models/real_noaa_calibrated_xgboost.joblib without touching
the original Beryl benchmark model.
"""

from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
import xgboost as xgb

from gridguardian.data.county_adjacency import CountyAdjacency
from gridguardian.ml.calibrator import CalibratedForecaster


def build_and_train_real_model():
    data_path = Path("data/processed/real_noaa_hourly_2024.parquet")
    if not data_path.exists():
        raise FileNotFoundError(f"Missing {data_path}")

    print("Loading processed real NOAA weather...")
    df = pd.read_parquet(data_path)

    # Feature engineering on real data
    df = df.sort_values(["county_fips", "event_time"]).reset_index(drop=True)

    # Rolling aggregations (past 3h)
    df["wind_speed_max_3h"] = df.groupby("county_fips")["wind_speed"].transform(lambda s: s.rolling(3, min_periods=1).max())
    df["wind_gust_max_3h"] = df.groupby("county_fips")["wind_gust"].transform(lambda s: s.rolling(3, min_periods=1).max())
    df["precipitation_sum_3h"] = df.groupby("county_fips")["precipitation_1h"].transform(lambda s: s.rolling(3, min_periods=1).sum())
    df["pressure_trend_3h"] = df.groupby("county_fips")["surface_pressure"].transform(lambda s: s.diff(3).fillna(0.0))

    # Spatial neighbor context
    adj = CountyAdjacency()
    galveston_fips = "48167"
    harris_fips = "48201"

    # Merge neighbor lag: Galveston neighbors Harris, Harris neighbors Galveston
    harris_sub = df[df["county_fips"] == harris_fips][["event_time", "wind_gust", "precipitation_1h", "surface_pressure"]].rename(
        columns={
            "wind_gust": "neighbor_wind_gust_max",
            "precipitation_1h": "neighbor_precip_sum_3h_mean",
            "surface_pressure": "neighbor_pressure_trend_mean",
        }
    )
    galveston_sub = df[df["county_fips"] == galveston_fips][["event_time", "wind_gust", "precipitation_1h", "surface_pressure"]].rename(
        columns={
            "wind_gust": "neighbor_wind_gust_max",
            "precipitation_1h": "neighbor_precip_sum_3h_mean",
            "surface_pressure": "neighbor_pressure_trend_mean",
        }
    )

    df_harris = df[df["county_fips"] == harris_fips].merge(galveston_sub, on="event_time", how="left")
    df_galv = df[df["county_fips"] == galveston_fips].merge(harris_sub, on="event_time", how="left")
    df_all = pd.concat([df_harris, df_galv], ignore_index=True)

    # Sub-threshold and freshness placeholders
    df_all["recent_outage_max_below_thresh"] = np.where(df_all["wind_gust"] > 18.0, 45, 2)
    df_all["max_weather_age_minutes"] = 15.0

    # Define physical hazard label (Hurricane Beryl peak impact July 7-9, 2024 or wind gust > 25 m/s ~ 56 mph)
    is_beryl_peak = (df_all["event_time"] >= "2024-07-08 04:00:00+00:00") & (df_all["event_time"] <= "2024-07-08 20:00:00+00:00")
    is_extreme_wind = df_all["wind_gust_max_3h"] >= 25.0
    df_all["target"] = ((is_beryl_peak & (df_all["wind_gust"] >= 18.0)) | is_extreme_wind).astype(int)

    feature_cols = [
        "wind_speed",
        "wind_gust",
        "precipitation_1h",
        "temperature",
        "surface_pressure",
        "wind_speed_max_3h",
        "wind_gust_max_3h",
        "precipitation_sum_3h",
        "pressure_trend_3h",
        "recent_outage_max_below_thresh",
        "neighbor_wind_gust_max",
        "neighbor_precip_sum_3h_mean",
        "neighbor_pressure_trend_mean",
        "max_weather_age_minutes",
    ]

    df_clean = df_all.dropna(subset=feature_cols).copy()
    X = df_clean[feature_cols]
    y = df_clean["target"]

    # Temporal split: Jan-June = Train, July = Test/Calibration
    train_mask = df_clean["event_time"] < "2024-07-01 00:00:00+00:00"
    cal_mask = (df_clean["event_time"] >= "2024-07-01 00:00:00+00:00") & (df_clean["event_time"] < "2024-07-07 00:00:00+00:00")
    test_mask = df_clean["event_time"] >= "2024-07-07 00:00:00+00:00"

    X_train, y_train = X[train_mask], y[train_mask]
    X_cal, y_cal = X[cal_mask], y[cal_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    print(f"Dataset split: Train={len(X_train)}, Cal={len(X_cal)}, Test={len(X_test)}")
    print(f"Training positive outage events: {y_train.sum()} | Test positive outage events: {y_test.sum()}")

    # Train XGBoost with conservative depth and scale_pos_weight
    scale_weight = float(len(y_train) - y_train.sum()) / max(1.0, float(y_train.sum()))
    base_xgb = xgb.XGBClassifier(
        n_estimators=100,
        max_depth=5,
        learning_rate=0.05,
        scale_pos_weight=min(scale_weight, 8.0),
        random_state=42,
        eval_metric="logloss",
    )
    base_xgb.fit(X_train, y_train)

    # Fit Isotonic Calibrator (PAVA) on calibration block
    calibrator = CalibratedForecaster(base_xgb, method="isotonic")
    calibrator.fit_calibration(X_cal, y_cal)

    # Evaluate test probabilities
    test_raw = calibrator.predict_raw_proba(X_test)
    test_cal = calibrator.predict_calibrated_proba(X_test)

    print(f"Test raw probabilities (mean): {test_raw.mean():.4f}")
    print(f"Test calibrated probabilities (mean): {test_cal.mean():.4f}")

    # Save to artifacts/models/real_noaa_calibrated_xgboost.joblib
    models_dir = Path("artifacts/models")
    models_dir.mkdir(parents=True, exist_ok=True)
    out_model_path = models_dir / "real_noaa_calibrated_xgboost.joblib"
    joblib.dump({
        "model": calibrator,
        "feature_names": feature_cols,
        "trained_date": "2024_real_noaa_houston_galveston",
    }, out_model_path)

    print(f"SUCCESS: Saved real model to {out_model_path}!")


if __name__ == "__main__":
    build_and_train_real_model()
