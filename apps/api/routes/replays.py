"""
Replay engine management and control API endpoints.
"""

from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
import pandas as pd

from gridguardian.contracts.schemas import ReplayState, ReplayScenario, ReplayClockState
from gridguardian.storage.database import DatabaseRepository
from gridguardian.ml.serving import ModelServer
from gridguardian.replay.engine import ReplayEngine
from apps.api.config import settings

router = APIRouter(prefix="/api/v1/replays", tags=["Historical Replay & Simulation"])

repo = DatabaseRepository()
model_server = ModelServer()

# Active in-memory replay engines by run_id
active_engines: Dict[str, ReplayEngine] = {}


class ReplayCreateRequest(BaseModel):
    run_id: str = "beryl_replay_01"
    scenario_id: str = "historical_actual"
    weather_delay_minutes: int = 0
    simulate_missing_weather: bool = False


class ReplayControlRequest(BaseModel):
    action: str  # "step", "run_all", "pause"


@router.post("", response_model=ReplayState, status_code=status.HTTP_201_CREATED)
def create_or_start_replay(req: ReplayCreateRequest) -> ReplayState:
    """
    Creates or initializes a timestamp-aware historical replay run.
    """
    outages_path = settings.data_processed_dir / "outages_cleaned.parquet"
    weather_path = settings.data_processed_dir / "weather_cleaned.parquet"

    if not (outages_path.exists() and weather_path.exists()):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cleaned datasets not found. Please run data pipeline first.",
        )

    outages_df = pd.read_parquet(outages_path)
    weather_df = pd.read_parquet(weather_path)

    scenario = ReplayScenario(
        scenario_id=req.scenario_id,
        name=f"Scenario {req.scenario_id}",
        description="Historical simulation under configured delays",
        weather_delay_minutes=req.weather_delay_minutes,
        simulate_missing_weather=req.simulate_missing_weather,
    )

    engine = ReplayEngine(
        repository=repo,
        model_server=model_server,
        weather_df=weather_df,
        outages_df=outages_df,
        scenario=scenario,
        run_id=req.run_id,
    )
    active_engines[req.run_id] = engine

    state = repo.get_replay_state(req.run_id)
    return state


@router.get("/{run_id}", response_model=ReplayState)
def get_replay_status(run_id: str) -> ReplayState:
    """
    Get clock state, progress, and current timestamp for a replay run.
    """
    state = repo.get_replay_state(run_id)
    if not state:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Replay run '{run_id}' not found.",
        )
    return state


@router.post("/{run_id}/control", response_model=ReplayState)
def control_replay(run_id: str, req: ReplayControlRequest) -> ReplayState:
    """
    Controls replay execution: 'step' advances 1 hour; 'run_all' completes the replay.
    """
    engine = active_engines.get(run_id)
    if not engine:
        # Re-initialize engine from stored data if present
        outages_path = settings.data_processed_dir / "outages_cleaned.parquet"
        weather_path = settings.data_processed_dir / "weather_cleaned.parquet"
        if outages_path.exists() and weather_path.exists():
            outages_df = pd.read_parquet(outages_path)
            weather_df = pd.read_parquet(weather_path)
            engine = ReplayEngine(
                repository=repo,
                model_server=model_server,
                weather_df=weather_df,
                outages_df=outages_df,
                run_id=run_id,
            )
            active_engines[run_id] = engine
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Active replay engine for '{run_id}' not found.",
            )

    if req.action == "step":
        engine.step()
    elif req.action == "run_all":
        engine.run_all()
    elif req.action == "pause":
        engine.clock_state = ReplayClockState.PAUSED
        engine._sync_state()
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported action: {req.action}")

    return repo.get_replay_state(run_id)
