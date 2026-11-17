"""
GridGuardian Outage Episode Labeling and Forecast Eligibility Engine.

Implements the official label contract:
- 100 customer threshold
- 2 consecutive 15-minute readings required for confirmation
- (issue_time, issue_time + 3h] forecast horizon
- Explicit 6-hour history eligibility check
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np

from gridguardian.contracts.schemas import LabelRow, EventRecord


class LabelGenerator:
    """
    Computes supervisory labels, event records, and forecast eligibility states.
    """

    def __init__(
        self,
        threshold: int = 100,
        consecutive_readings: int = 2,
        horizon_hours: int = 3,
        lookback_hours: int = 6,
        version_id: str = "v1_threshold100_consec2",
    ):
        self.threshold = threshold
        self.consecutive_readings = consecutive_readings
        self.horizon_hours = horizon_hours
        self.lookback_hours = lookback_hours
        self.version_id = version_id

    def evaluate_eligibility(
        self,
        county_outages: pd.DataFrame,
        issue_time: datetime,
    ) -> Tuple[bool, str]:
        """
        Determines if a county is eligible for onset forecasting at issue_time.
        Uses ONLY observations available at issue_time (available_at <= issue_time).

        Eligibility rules:
        1. No above-threshold reading in past 1 hour -> Otherwise ONGOING_EPISODE.
        2. No above-threshold episode exit in past 6 hours -> Otherwise WASHOUT_RECOVERY.
        3. Sufficient observations in past 6 hours (at least 80% of expected 24 readings).
        """
        # Filter available history
        history_start = issue_time - timedelta(hours=self.lookback_hours)
        avail = county_outages[
            (county_outages["event_time"] >= history_start)
            & (county_outages["event_time"] <= issue_time)
            & (county_outages["available_at"] <= issue_time)
        ]

        # Expected readings: 6 hours * 4 readings/hour = 24
        expected_readings = self.lookback_hours * 4
        if len(avail) < (expected_readings * 0.8):
            return False, "insufficient_history"

        # Check recent 1 hour for ongoing threshold crossing
        recent_1h = avail[avail["event_time"] >= (issue_time - timedelta(hours=1))]
        if (recent_1h["customers_out"] >= self.threshold).any():
            return False, "ongoing_episode"

        # Check full lookback for any above-threshold reading (washout protection)
        if (avail["customers_out"] >= self.threshold).any():
            return False, "washout_recovery"

        return True, "eligible"

    def compute_label(
        self,
        county_outages: pd.DataFrame,
        county_fips: str,
        issue_time: datetime,
    ) -> LabelRow:
        """
        Computes the target label for a single (county, issue_time) sample.
        Target is 1 if an outage episode starts and is confirmed inside (issue_time, issue_time + horizon_hours].
        Target is 0 if county remains below threshold throughout window.
        Target is None if future data is incomplete or county was ineligible.
        """
        sample_id = f"{county_fips}_{issue_time.strftime('%Y%m%dT%H%M%SZ')}"
        horizon_end = issue_time + timedelta(hours=self.horizon_hours)

        # 1. Check operational eligibility at issue_time
        is_eligible, inelig_reason = self.evaluate_eligibility(county_outages, issue_time)
        if not is_eligible:
            return LabelRow(
                sample_id=sample_id,
                county_fips=county_fips,
                issue_time=issue_time,
                horizon_hours=self.horizon_hours,
                target=None,
                label_status_reason=inelig_reason,
                label_definition_version=self.version_id,
            )

        # 2. Inspect ground truth in future horizon window (t, t + horizon_hours]
        future = county_outages[
            (county_outages["event_time"] > issue_time)
            & (county_outages["event_time"] <= horizon_end)
        ].sort_values("event_time")

        # Expected 12 readings in 3-hour window
        expected_future = self.horizon_hours * 4
        if len(future) < (expected_future * 0.8):
            return LabelRow(
                sample_id=sample_id,
                county_fips=county_fips,
                issue_time=issue_time,
                horizon_hours=self.horizon_hours,
                target=None,
                label_status_reason="insufficient_future_coverage",
                label_definition_version=self.version_id,
            )

        # 3. Detect sustained threshold crossing (>= self.consecutive_readings)
        is_above = (future["customers_out"] >= self.threshold).to_numpy()
        future_times = future["event_time"].to_list()

        # Check for consecutive True values
        for i in range(len(is_above) - self.consecutive_readings + 1):
            if all(is_above[i : i + self.consecutive_readings]):
                onset_time = future_times[i]
                confirm_time = future_times[i + self.consecutive_readings - 1]

                # Must be confirmed inside horizon
                if confirm_time <= horizon_end:
                    return LabelRow(
                        sample_id=sample_id,
                        county_fips=county_fips,
                        issue_time=issue_time,
                        horizon_hours=self.horizon_hours,
                        target=1,
                        onset_time=onset_time,
                        confirmation_time=confirm_time,
                        label_status_reason="crossing_and_confirmed",
                        label_definition_version=self.version_id,
                    )

        # No sustained crossing detected and future coverage is adequate -> Target 0
        return LabelRow(
            sample_id=sample_id,
            county_fips=county_fips,
            issue_time=issue_time,
            horizon_hours=self.horizon_hours,
            target=0,
            label_status_reason="below_threshold_normal",
            label_definition_version=self.version_id,
        )

    def generate_labels_dataframe(
        self,
        cleaned_outages_df: pd.DataFrame,
        issue_times: List[datetime],
        counties: Optional[List[str]] = None,
    ) -> pd.DataFrame:
        """
        Batch generation of LabelRow records across multiple counties and issue times.
        """
        df = cleaned_outages_df.copy()
        if "event_time" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["event_time"]):
            df["event_time"] = pd.to_datetime(df["event_time"], utc=True)
        if "available_at" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["available_at"]):
            df["available_at"] = pd.to_datetime(df["available_at"], utc=True)

        target_counties = counties or df["county_fips"].unique().tolist()
        label_records = []

        for fips in target_counties:
            county_data = df[df["county_fips"] == fips]
            for it in issue_times:
                label_row = self.compute_label(county_data, fips, it)
                label_records.append(label_row.model_dump())

        return pd.DataFrame(label_records)

    def extract_event_table(self, cleaned_outages_df: pd.DataFrame) -> pd.DataFrame:
        """
        Extracts independent outage episodes across all counties for event evaluation.
        """
        df = cleaned_outages_df.sort_values(by=["county_fips", "event_time"]).copy()
        events = []
        event_counter = 1

        for fips, group in df.groupby("county_fips"):
            group = group.reset_index(drop=True)
            is_above = (group["customers_out"] >= self.threshold).to_numpy()
            times = group["event_time"].to_list()
            counts = group["customers_out"].to_list()

            in_episode = False
            onset_idx = None
            peak_val = 0

            for i in range(len(is_above) - self.consecutive_readings + 1):
                if not in_episode:
                    # Check onset: consecutive readings >= threshold
                    if all(is_above[i : i + self.consecutive_readings]):
                        in_episode = True
                        onset_idx = i
                        confirm_idx = i + self.consecutive_readings - 1
                        peak_val = max(counts[i : i + self.consecutive_readings])
                else:
                    # Currently in episode, track peak
                    peak_val = max(peak_val, counts[i])
                    # Episode ends if count drops below threshold for 2 consecutive readings
                    if not is_above[i] and not is_above[i + 1]:
                        events.append(
                            EventRecord(
                                event_id=f"EVT_{fips}_{event_counter:04d}",
                                county_fips=fips,
                                threshold_crossing_time=times[onset_idx],
                                confirmation_time=times[confirm_idx],
                                episode_end_time=times[i],
                                peak_customers_out=peak_val,
                            ).model_dump()
                        )
                        event_counter += 1
                        in_episode = False

            # If episode was still ongoing at dataset boundary
            if in_episode:
                events.append(
                    EventRecord(
                        event_id=f"EVT_{fips}_{event_counter:04d}",
                        county_fips=fips,
                        threshold_crossing_time=times[onset_idx],
                        confirmation_time=times[confirm_idx],
                        episode_end_time=None,
                        peak_customers_out=peak_val,
                    ).model_dump()
                )
                event_counter += 1

        return pd.DataFrame(events)
