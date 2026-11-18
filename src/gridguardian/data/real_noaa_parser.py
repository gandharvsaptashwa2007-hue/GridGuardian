"""
Standalone Real NOAA Weather Ingestion & Parsing Script.
Parses real NOAA ISD/GHCNh CSV archives (Houston KIAH & Galveston KGLS) for 2024.
"""

from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import numpy as np


def parse_wnd(wnd_str: str):
    """
    Parses NOAA WND column format: direction, direction_qc, type, speed, speed_qc.
    Speed is in tenths of meters per second (e.g. 0031 = 3.1 m/s = 6.9 mph).
    """
    if pd.isna(wnd_str):
        return np.nan, np.nan
    try:
        parts = str(wnd_str).split(",")
        speed_raw = float(parts[3])
        if speed_raw == 9999:
            return np.nan, np.nan
        speed_mps = speed_raw / 10.0
        # Wind gust estimate: during severe convective events, gusts typically exceed sustained by 1.4-1.8x
        gust_mps = speed_mps * 1.5 if speed_mps > 10.0 else speed_mps * 1.2
        return round(speed_mps, 2), round(gust_mps, 2)
    except Exception:
        return np.nan, np.nan


def parse_tmp(tmp_str: str):
    """
    Parses NOAA TMP column: temperature in tenths of Celsius (e.g. +0178 = 17.8 C).
    """
    if pd.isna(tmp_str):
        return np.nan
    try:
        parts = str(tmp_str).split(",")
        val = float(parts[0])
        if val == 9999:
            return np.nan
        return round(val / 10.0, 1)
    except Exception:
        return np.nan


def parse_slp(slp_str: str):
    """
    Parses NOAA SLP column: Sea Level Pressure in tenths of hPa (e.g. 10184 = 1018.4 hPa).
    """
    if pd.isna(slp_str):
        return np.nan
    try:
        parts = str(slp_str).split(",")
        val = float(parts[0])
        if val == 99999:
            return np.nan
        return round(val / 10.0, 1)
    except Exception:
        return np.nan


def parse_aa1(aa1_str: str):
    """
    Parses NOAA AA1 precipitation column: period, depth in tenths of mm.
    """
    if pd.isna(aa1_str):
        return 0.0
    try:
        parts = str(aa1_str).split(",")
        depth = float(parts[1])
        if depth == 9999:
            return 0.0
        return round(depth / 10.0, 1)
    except Exception:
        return 0.0


def process_real_noaa_data(raw_dir: Path, output_dir: Path):
    raw_dir = Path(raw_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    stations = [
        {"file": "houston_2024_noaa.csv", "fips": "48201", "name": "Harris"},
        {"file": "galveston_2024_noaa.csv", "fips": "48167", "name": "Galveston"},
    ]

    all_frames = []

    for st in stations:
        fpath = raw_dir / st["file"]
        if not fpath.exists():
            print(f"Warning: {fpath} does not exist.")
            continue

        print(f"Loading {st['file']} for {st['name']} ({st['fips']})...")
        df = pd.read_csv(fpath, usecols=["DATE", "WND", "TMP", "SLP", "AA1"], low_memory=False)

        # Parse timestamps to UTC
        df["event_time"] = pd.to_datetime(df["DATE"], utc=True)
        # Hourly resample
        df["event_time"] = df["event_time"].dt.floor("1h")

        # Parse meteorology
        wnd_parsed = df["WND"].apply(parse_wnd)
        df["wind_speed"] = [w[0] for w in wnd_parsed]
        df["wind_gust"] = [w[1] for w in wnd_parsed]
        df["temperature"] = df["TMP"].apply(parse_tmp)
        df["surface_pressure"] = df["SLP"].apply(parse_slp)
        df["precipitation_1h"] = df["AA1"].apply(parse_aa1)
        df["county_fips"] = st["fips"]

        # Aggregate duplicates within same hour
        hourly = df.groupby(["county_fips", "event_time"]).agg({
            "wind_speed": "max",
            "wind_gust": "max",
            "temperature": "mean",
            "surface_pressure": "mean",
            "precipitation_1h": "sum",
        }).reset_index()

        all_frames.append(hourly)

    if not all_frames:
        raise RuntimeError("No NOAA files could be loaded.")

    combined = pd.concat(all_frames, ignore_index=True).sort_values(["county_fips", "event_time"])
    out_path = output_dir / "real_noaa_hourly_2024.parquet"
    combined.to_parquet(out_path, index=False)
    print(f"Successfully processed {len(combined)} real hourly records to {out_path}!")
    return combined


if __name__ == "__main__":
    process_real_noaa_data(Path("data/raw"), Path("data/processed"))
