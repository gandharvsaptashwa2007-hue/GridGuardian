"""
GridGuardian Forecast and Replay Storage Repository.

Provides persistent SQLite storage for:
- Forecast predictions (PredictionPayload)
- Replay run states (ReplayState)
- Ground-truth observed outcomes
- Ground-truth event records (EventRecord)

Enforces idempotent writes using a compound primary key:
(run_id, scenario_id, county_fips, issue_time)
"""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from typing import Dict, List, Optional, Any
import pandas as pd

from gridguardian.contracts.schemas import (
    PredictionPayload,
    ReplayState,
    EventRecord,
    OutcomeRecord,
    PredictionStatus,
    RiskBand,
)


class DatabaseRepository:
    """
    Lightweight, robust SQLite repository for forecast serving and historical replay runs.
    """

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = Path(db_path or "data/gridguardian.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_tables()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_tables(self):
        """Create database tables with strict idempotency constraints."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 1. Predictions Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    prediction_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    scenario_id TEXT NOT NULL,
                    county_fips TEXT NOT NULL,
                    issue_time TEXT NOT NULL,
                    valid_until TEXT NOT NULL,
                    horizon_hours INTEGER NOT NULL,
                    probability REAL,
                    risk_band TEXT,
                    prediction_status TEXT NOT NULL,
                    data_quality TEXT NOT NULL,
                    status_reason TEXT,
                    latest_input_time TEXT,
                    max_input_age_minutes REAL,
                    model_version TEXT NOT NULL,
                    feature_schema_version TEXT NOT NULL,
                    policy_version TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    explanation_json TEXT,
                    outcome_json TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(run_id, scenario_id, county_fips, issue_time)
                );
            """)

            # 2. Replay Runs Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS replay_runs (
                    run_id TEXT PRIMARY KEY,
                    scenario_json TEXT NOT NULL,
                    clock_state TEXT NOT NULL,
                    current_replay_time TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    step_size_hours INTEGER NOT NULL,
                    speed_multiplier REAL NOT NULL,
                    total_steps INTEGER NOT NULL,
                    current_step INTEGER NOT NULL,
                    last_error TEXT,
                    updated_at TEXT NOT NULL
                );
            """)

            # 3. Ground Truth Events Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ground_truth_events (
                    event_id TEXT PRIMARY KEY,
                    county_fips TEXT NOT NULL,
                    threshold_crossing_time TEXT NOT NULL,
                    confirmation_time TEXT NOT NULL,
                    episode_end_time TEXT,
                    peak_customers_out INTEGER NOT NULL,
                    region_id TEXT
                );
            """)
            conn.commit()

    def save_prediction(self, pred: PredictionPayload) -> bool:
        """
        Persists a forecast prediction.
        Idempotent: updates existing prediction if (run, scenario, county, issue_time) matches.
        """
        explanation_str = pred.explanation.model_dump_json() if pred.explanation else None
        outcome_str = pred.outcome.model_dump_json() if pred.outcome else None

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO predictions (
                    prediction_id, run_id, scenario_id, county_fips, issue_time,
                    valid_until, horizon_hours, probability, risk_band, prediction_status,
                    data_quality, status_reason, latest_input_time, max_input_age_minutes,
                    model_version, feature_schema_version, policy_version, mode,
                    explanation_json, outcome_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id, scenario_id, county_fips, issue_time) DO UPDATE SET
                    probability = excluded.probability,
                    risk_band = excluded.risk_band,
                    prediction_status = excluded.prediction_status,
                    data_quality = excluded.data_quality,
                    status_reason = excluded.status_reason,
                    explanation_json = excluded.explanation_json,
                    outcome_json = excluded.outcome_json;
            """, (
                pred.prediction_id,
                pred.run_id,
                pred.scenario_id,
                pred.county_fips,
                pred.issue_time.isoformat(),
                pred.valid_until.isoformat(),
                pred.horizon_hours,
                pred.probability,
                pred.risk_band.value if pred.risk_band else None,
                pred.prediction_status.value,
                pred.data_quality.value,
                pred.status_reason,
                pred.latest_input_time.isoformat() if pred.latest_input_time else None,
                pred.max_input_age_minutes,
                pred.model_version,
                pred.feature_schema_version,
                pred.policy_version,
                pred.mode.value,
                explanation_str,
                outcome_str,
                datetime.now(timezone.utc).isoformat(),
            ))
            conn.commit()
        return True

    def get_predictions(
        self,
        run_id: Optional[str] = None,
        as_of: Optional[datetime] = None,
        county_fips: Optional[str] = None,
    ) -> List[PredictionPayload]:
        """
        Retrieves predictions, optionally filtered by run, county, and as_of replay timestamp.
        """
        query = "SELECT * FROM predictions WHERE 1=1"
        params = []

        if run_id:
            query += " AND run_id = ?"
            params.append(run_id)

        if county_fips:
            query += " AND county_fips = ?"
            params.append(county_fips)

        if as_of:
            # Only return forecasts issued at or before as_of timestamp
            query += " AND issue_time <= ?"
            params.append(as_of.isoformat())

        query += " ORDER BY issue_time DESC, county_fips ASC"

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()

        results = []
        for r in rows:
            data = dict(r)
            if data["explanation_json"]:
                data["explanation"] = json.loads(data["explanation_json"])
            if data["outcome_json"]:
                data["outcome"] = json.loads(data["outcome_json"])

            data["issue_time"] = datetime.fromisoformat(data["issue_time"])
            data["valid_until"] = datetime.fromisoformat(data["valid_until"])
            if data["latest_input_time"]:
                data["latest_input_time"] = datetime.fromisoformat(data["latest_input_time"])

            results.append(PredictionPayload.model_validate(data))

        return results

    def save_replay_state(self, state: ReplayState) -> bool:
        """Saves current state of replay clock and execution."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO replay_runs (
                    run_id, scenario_json, clock_state, current_replay_time,
                    start_time, end_time, step_size_hours, speed_multiplier,
                    total_steps, current_step, last_error, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    clock_state = excluded.clock_state,
                    current_replay_time = excluded.current_replay_time,
                    current_step = excluded.current_step,
                    last_error = excluded.last_error,
                    updated_at = excluded.updated_at;
            """, (
                state.run_id,
                state.scenario.model_dump_json(),
                state.clock_state.value,
                state.current_replay_time.isoformat(),
                state.start_time.isoformat(),
                state.end_time.isoformat(),
                state.step_size_hours,
                state.speed_multiplier,
                state.total_steps,
                state.current_step,
                state.last_error,
                datetime.now(timezone.utc).isoformat(),
            ))
            conn.commit()
        return True

    def get_replay_state(self, run_id: str) -> Optional[ReplayState]:
        """Loads persistent replay state by run_id."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM replay_runs WHERE run_id = ?", (run_id,))
            row = cursor.fetchone()

        if not row:
            return None

        data = dict(row)
        data["scenario"] = json.loads(data["scenario_json"])
        data["current_replay_time"] = datetime.fromisoformat(data["current_replay_time"])
        data["start_time"] = datetime.fromisoformat(data["start_time"])
        data["end_time"] = datetime.fromisoformat(data["end_time"])

        return ReplayState.model_validate(data)
