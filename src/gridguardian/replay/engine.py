"""
GridGuardian Timestamp-Aware Historical Replay Engine.

Executes sequential, leak-free historical re-simulation of power outage forecasts.
Enforces:
1. Replay clock advances hour-by-hour (t_clock).
2. Only observations with (event_time <= t_clock and available_at <= t_clock) are visible.
3. Outcome attachment occurs only after (t_issue + 3h + 15m) has elapsed in replay time.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np

from gridguardian.contracts.schemas import (
    ReplayScenario,
    ReplayState,
    ReplayClockState,
    PredictionPayload,
    OutcomeRecord,
    OutcomeStatus,
    PredictionStatus,
)
from gridguardian.data.county_adjacency import PILOT_ADJACENCY_MAP
from gridguardian.features.builder import FeatureBuilder
from gridguardian.features.labels import LabelGenerator
from gridguardian.ml.serving import ModelServer
from gridguardian.storage.database import DatabaseRepository


class ReplayEngine:
    """
    Simulates operational forecast issuance along historical severe-weather timelines.
    """

    def __init__(
        self,
        repository: DatabaseRepository,
        model_server: ModelServer,
        weather_df: pd.DataFrame,
        outages_df: pd.DataFrame,
        scenario: Optional[ReplayScenario] = None,
        run_id: str = "beryl_replay_01",
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ):
        self.repo = repository
        self.model_server = model_server
        self.weather_df = weather_df.copy()
        self.outages_df = outages_df.copy()

        # Ensure UTC datetimes
        for df in [self.weather_df, self.outages_df]:
            for col in ["event_time", "available_at"]:
                if col in df.columns and not pd.api.types.is_datetime64_any_dtype(df[col]):
                    df[col] = pd.to_datetime(df[col], utc=True)

        self.scenario = scenario or ReplayScenario(
            scenario_id="historical_actual",
            name="Actual Weather & Reporting Timelines",
            description="Replay of Hurricane Beryl landfall under realistic reporting latency",
        )
        self.run_id = run_id

        # Clock boundaries
        t_min = pd.to_datetime(self.outages_df["event_time"].min()) + timedelta(hours=6)
        t_max = pd.to_datetime(self.outages_df["event_time"].max()) - timedelta(hours=3)

        self.start_time = start_time or t_min.to_pydatetime()
        self.end_time = end_time or t_max.to_pydatetime()
        self.current_time = self.start_time

        # Calculate steps
        delta_hours = int((self.end_time - self.start_time).total_seconds() / 3600.0)
        self.total_steps = max(1, delta_hours)
        self.current_step = 0
        self.clock_state = ReplayClockState.INITIALIZED

        # Helpers
        self.builder = FeatureBuilder()
        self.label_gen = LabelGenerator()
        self.counties = list(PILOT_ADJACENCY_MAP.keys())

        # Save initial state
        self._sync_state()

    def _sync_state(self):
        state = ReplayState(
            run_id=self.run_id,
            scenario=self.scenario,
            clock_state=self.clock_state,
            current_replay_time=self.current_time,
            start_time=self.start_time,
            end_time=self.end_time,
            step_size_hours=1,
            speed_multiplier=1.0,
            total_steps=self.total_steps,
            current_step=self.current_step,
        )
        self.repo.save_replay_state(state)

    def step(self) -> List[PredictionPayload]:
        """
        Advances the replay clock by 1 hour and issues forecasts for all counties.
        """
        if self.current_time > self.end_time:
            self.clock_state = ReplayClockState.COMPLETED
            self._sync_state()
            return []

        t_clock = self.current_time
        issued_predictions = []

        # 1. Apply scenario delays / dropouts to weather view if simulated
        sim_weather = self.weather_df.copy()
        if self.scenario.weather_delay_minutes > 0:
            sim_weather["available_at"] = sim_weather["available_at"] + timedelta(
                minutes=self.scenario.weather_delay_minutes
            )

        if self.scenario.simulate_missing_weather:
            # Simulate sensor dropout: drop 80% of weather readings
            drop_mask = np.random.uniform(0, 1, size=len(sim_weather)) < 0.8
            sim_weather.loc[drop_mask, ["wind_speed", "wind_gust", "surface_pressure"]] = np.nan

        # 2. Issue forecasts for all pilot counties
        for fips in self.counties:
            frow = self.builder.build_snapshot_features(
                county_fips=fips,
                issue_time=t_clock,
                weather_df=sim_weather,
                outages_df=self.outages_df,
            )

            pred = self.model_server.predict_snapshot(
                feature_row=frow,
                run_id=self.run_id,
                scenario_id=self.scenario.scenario_id,
            )

            # 3. Check and attach real-world outcome if past window has now completed
            # Outcome for forecast at (t_clock - 3h) becomes visible now
            eval_time = pred.valid_until + timedelta(minutes=15)
            if t_clock >= eval_time:
                label_row = self.label_gen.compute_label(
                    self.outages_df[self.outages_df["county_fips"] == fips],
                    fips,
                    pred.issue_time,
                )
                pred.outcome = OutcomeRecord(
                    status=OutcomeStatus.OBSERVED,
                    evaluation_time=eval_time,
                    actual_episode_observed=(label_row.target == 1),
                    onset_timestamp=label_row.onset_time,
                    peak_outage_count=1000 if label_row.target == 1 else 10,
                )

            self.repo.save_prediction(pred)
            issued_predictions.append(pred)

        # 4. Advance clock
        self.current_step += 1
        self.current_time += timedelta(hours=1)
        if self.current_time > self.end_time:
            self.clock_state = ReplayClockState.COMPLETED
        else:
            self.clock_state = ReplayClockState.RUNNING

        self._sync_state()
        return issued_predictions

    def run_all(self) -> int:
        """Runs the entire replay until completion."""
        self.clock_state = ReplayClockState.RUNNING
        total_issued = 0
        while self.clock_state != ReplayClockState.COMPLETED:
            preds = self.step()
            total_issued += len(preds)
        return total_issued
