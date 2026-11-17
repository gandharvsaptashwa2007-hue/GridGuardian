"""
GridGuardian Availability-Aware Feature Builder.

Constructs unified FeatureRow vectors containing:
1. Local current weather context
2. Local weather history (1h, 3h rolling summaries)
3. Local outage history (below-threshold count)
4. Spatial neighborhood weather context (from adjacent counties)
5. Observation freshness and missingness flags

Training and API inference use the EXACT same feature logic.
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
import pandas as pd
import numpy as np

from gridguardian.contracts.schemas import FeatureRow, CountyFIPS
from gridguardian.data.county_adjacency import CountyAdjacency
from gridguardian.features.labels import LabelGenerator


class FeatureBuilder:
    """
    Computes availability-aware tabular features for 3-hour power-outage onset forecasting.
    """

    def __init__(
        self,
        adjacency: Optional[CountyAdjacency] = None,
        label_generator: Optional[LabelGenerator] = None,
        schema_version: str = "v1.0",
    ):
        self.adjacency = adjacency or CountyAdjacency()
        self.label_generator = label_generator or LabelGenerator()
        self.schema_version = schema_version

    def build_snapshot_features(
        self,
        county_fips: str,
        issue_time: datetime,
        weather_df: pd.DataFrame,
        outages_df: pd.DataFrame,
    ) -> FeatureRow:
        """
        Builds a single FeatureRow for (county, issue_time) using ONLY information
        available at or before issue_time (available_at <= issue_time).
        """
        fips = str(county_fips).zfill(5)
        sample_id = f"{fips}_{issue_time.strftime('%Y%m%dT%H%M%SZ')}"

        # 1. Operational Eligibility check
        county_outages = outages_df[outages_df["county_fips"] == fips]
        is_eligible, inelig_reason = self.label_generator.evaluate_eligibility(county_outages, issue_time)

        # 2. Filter available local weather
        local_weather = weather_df[
            (weather_df["county_fips"] == fips)
            & (weather_df["event_time"] <= issue_time)
            & (weather_df["available_at"] <= issue_time)
        ].sort_values("event_time")

        # 3. Local current weather & freshness
        wind_speed = None
        wind_gust = None
        precipitation_1h = None
        temperature = None
        surface_pressure = None
        max_weather_age_minutes = None
        missing_weather_flag = True

        if not local_weather.empty:
            latest_row = local_weather.iloc[-1]
            latest_event_time = latest_row["event_time"]
            age_seconds = (issue_time - latest_event_time).total_seconds()
            max_weather_age_minutes = round(age_seconds / 60.0, 1)

            # If weather reading is less than 3 hours old, consider available
            if age_seconds <= 10800:
                missing_weather_flag = False
                wind_speed = float(latest_row["wind_speed"]) if pd.notna(latest_row.get("wind_speed")) else None
                wind_gust = float(latest_row["wind_gust"]) if pd.notna(latest_row.get("wind_gust")) else None
                precipitation_1h = float(latest_row["precipitation_1h"]) if pd.notna(latest_row.get("precipitation_1h")) else None
                temperature = float(latest_row["temperature"]) if pd.notna(latest_row.get("temperature")) else None
                surface_pressure = float(latest_row["surface_pressure"]) if pd.notna(latest_row.get("surface_pressure")) else None

        # 4. Local 3-hour history aggregations
        history_3h_start = issue_time - timedelta(hours=3)
        weather_3h = local_weather[local_weather["event_time"] >= history_3h_start]

        wind_speed_max_3h = None
        wind_gust_max_3h = None
        precipitation_sum_3h = None
        pressure_trend_3h = None

        if not weather_3h.empty:
            if weather_3h["wind_speed"].notna().any():
                wind_speed_max_3h = round(float(weather_3h["wind_speed"].max()), 2)
            if weather_3h["wind_gust"].notna().any():
                wind_gust_max_3h = round(float(weather_3h["wind_gust"].max()), 2)
            if weather_3h["precipitation_1h"].notna().any():
                precipitation_sum_3h = round(float(weather_3h["precipitation_1h"].sum()), 2)

            # Pressure trend: change over past 3 hours (P_latest - P_earliest)
            valid_p = weather_3h.dropna(subset=["surface_pressure"])
            if len(valid_p) >= 2:
                p_early = valid_p.iloc[0]["surface_pressure"]
                p_late = valid_p.iloc[-1]["surface_pressure"]
                pressure_trend_3h = round(float(p_late - p_early), 2)

        # 5. Local sub-threshold outage history
        history_6h_start = issue_time - timedelta(hours=6)
        avail_outages = county_outages[
            (county_outages["event_time"] >= history_6h_start)
            & (county_outages["event_time"] <= issue_time)
            & (county_outages["available_at"] <= issue_time)
        ]
        recent_outage_max = None
        if not avail_outages.empty:
            recent_outage_max = int(avail_outages["customers_out"].max())

        # 6. Neighborhood spatial weather context (Research Gap G3)
        neighbors = self.adjacency.get_neighbors(fips)
        neighbor_wind_gust_max = None
        neighbor_precip_sum_3h_mean = None
        neighbor_pressure_trend_mean = None

        if neighbors:
            neighbor_weather = weather_df[
                (weather_df["county_fips"].isin(neighbors))
                & (weather_df["event_time"] <= issue_time)
                & (weather_df["event_time"] >= history_3h_start)
                & (weather_df["available_at"] <= issue_time)
            ]

            if not neighbor_weather.empty:
                if neighbor_weather["wind_gust"].notna().any():
                    neighbor_wind_gust_max = round(float(neighbor_weather["wind_gust"].max()), 2)

                # Mean 3h rain across reporting neighbors
                n_rains = []
                n_ptrends = []
                for n_fips in neighbors:
                    n_sub = neighbor_weather[neighbor_weather["county_fips"] == n_fips]
                    if not n_sub.empty:
                        if n_sub["precipitation_1h"].notna().any():
                            n_rains.append(n_sub["precipitation_1h"].sum())
                        valid_np = n_sub.dropna(subset=["surface_pressure"])
                        if len(valid_np) >= 2:
                            n_ptrends.append(valid_np.iloc[-1]["surface_pressure"] - valid_np.iloc[0]["surface_pressure"])

                if n_rains:
                    neighbor_precip_sum_3h_mean = round(float(np.mean(n_rains)), 2)
                if n_ptrends:
                    neighbor_pressure_trend_mean = round(float(np.mean(n_ptrends)), 2)

        return FeatureRow(
            sample_id=sample_id,
            county_fips=fips,
            issue_time=issue_time,
            horizon_hours=3,
            feature_schema_version=self.schema_version,
            is_eligible=is_eligible,
            ineligibility_reason=inelig_reason,
            wind_speed=wind_speed,
            wind_gust=wind_gust,
            precipitation_1h=precipitation_1h,
            temperature=temperature,
            surface_pressure=surface_pressure,
            wind_speed_max_3h=wind_speed_max_3h,
            wind_gust_max_3h=wind_gust_max_3h,
            precipitation_sum_3h=precipitation_sum_3h,
            pressure_trend_3h=pressure_trend_3h,
            recent_outage_max_below_thresh=recent_outage_max,
            neighbor_wind_gust_max=neighbor_wind_gust_max,
            neighbor_precip_sum_3h_mean=neighbor_precip_sum_3h_mean,
            neighbor_pressure_trend_mean=neighbor_pressure_trend_mean,
            max_weather_age_minutes=max_weather_age_minutes,
            missing_weather_flag=missing_weather_flag,
        )

    def build_features_dataframe(
        self,
        weather_df: pd.DataFrame,
        outages_df: pd.DataFrame,
        issue_times: List[datetime],
        counties: Optional[List[str]] = None,
    ) -> pd.DataFrame:
        """
        Batch-builds feature matrix for training, evaluation, and backtesting.
        """
        # Ensure UTC datetimes
        w_df = weather_df.copy()
        o_df = outages_df.copy()

        for df in [w_df, o_df]:
            for col in ["event_time", "available_at"]:
                if col in df.columns and not pd.api.types.is_datetime64_any_dtype(df[col]):
                    df[col] = pd.to_datetime(df[col], utc=True)

        target_counties = counties or w_df["county_fips"].unique().tolist()
        feature_rows = []

        for it in issue_times:
            for fips in target_counties:
                frow = self.build_snapshot_features(fips, it, w_df, o_df)
                feature_rows.append(frow.model_dump())

        return pd.DataFrame(feature_rows)
