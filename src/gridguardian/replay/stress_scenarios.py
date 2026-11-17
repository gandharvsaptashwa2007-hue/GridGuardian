"""
Member 3 Phase 5: Data-Delay Robustness and Stress Testing Runner.

Compares operational forecast quality across 3 availability scenarios:
1. 'historical_actual': standard historical reporting latency
2. 'delayed_weather_120m': simulated 2-hour sensor/pipeline delay
3. 'missing_weather': simulated 80% sensor dropout / communication failure
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Dict, Any, List
import pandas as pd

from gridguardian.contracts.schemas import ReplayScenario, EventRecord
from gridguardian.storage.database import DatabaseRepository
from gridguardian.ml.serving import ModelServer
from gridguardian.replay.engine import ReplayEngine
from gridguardian.evaluation.events import evaluate_event_detection


def run_stress_testing_benchmark(
    processed_dir: Path,
    artifacts_dir: Path,
) -> Dict[str, Any]:
    """
    Executes stress test replays and measures degradation in event recall and lead times.
    """
    outages_df = pd.read_parquet(processed_dir / "outages_cleaned.parquet")
    weather_df = pd.read_parquet(processed_dir / "weather_cleaned.parquet")
    events_df = pd.read_parquet(processed_dir / "pilot_events.parquet")

    # Reconstruct EventRecords
    ground_truth_events = [
        EventRecord.model_validate(row) for row in events_df.to_dict(orient="records")
    ]

    model_server = ModelServer()
    scenarios = [
        ReplayScenario(
            scenario_id="historical_actual",
            name="Normal Reporting Timelines",
            description="Baseline historical availability delays (+15m outage, +60m weather)",
            weather_delay_minutes=0,
            simulate_missing_weather=False,
        ),
        ReplayScenario(
            scenario_id="delayed_weather_120m",
            name="Degraded Telemetry (+120m Delay)",
            description="Weather observations delayed by an additional 2 hours",
            weather_delay_minutes=120,
            simulate_missing_weather=False,
        ),
        ReplayScenario(
            scenario_id="missing_weather",
            name="Sensor Communication Blackout",
            description="80% of meteorological observations missing/dropped",
            weather_delay_minutes=0,
            simulate_missing_weather=True,
        ),
    ]

    benchmark_summary = {}

    for scen in scenarios:
        run_id = f"stress_{scen.scenario_id}"
        db_path = artifacts_dir / f"{run_id}.db"
        if db_path.exists():
            db_path.unlink()

        repo = DatabaseRepository(db_path=db_path)
        engine = ReplayEngine(
            repository=repo,
            model_server=model_server,
            weather_df=weather_df,
            outages_df=outages_df,
            scenario=scen,
            run_id=run_id,
        )

        # Run replay
        total_forecasts = engine.run_all()
        predictions = repo.get_predictions(run_id=run_id)

        # Evaluate against ground truth events
        eval_metrics = evaluate_event_detection(predictions, ground_truth_events, alert_threshold=0.10)
        benchmark_summary[scen.scenario_id] = {
            "scenario_name": scen.name,
            "total_forecasts_issued": total_forecasts,
            "event_recall": eval_metrics["event_recall"],
            "mean_lead_time_hours": eval_metrics["mean_lead_time_hours"],
            "false_alert_rate": eval_metrics["false_alert_rate"],
            "false_alerts_per_100_county_days": eval_metrics["false_alerts_per_100_county_days"],
        }

    # Save benchmark report
    report_path = artifacts_dir / "stress_benchmark_report.json"
    with open(report_path, "w") as f:
        json.dump(benchmark_summary, f, indent=2)

    return benchmark_summary
