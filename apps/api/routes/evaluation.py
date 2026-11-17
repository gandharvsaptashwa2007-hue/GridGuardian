"""
Research evaluation metrics and benchmark API endpoints.
"""

import json
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, status

from apps.api.config import settings

router = APIRouter(prefix="/api/v1/evaluation", tags=["Research Benchmarks & Evaluation"])


@router.get("/metrics", response_model=Dict[str, Any])
def get_evaluation_metrics() -> Dict[str, Any]:
    """
    Returns research evaluation metrics: Brier score, Average Precision, ECE,
    and reliability calibration curves for all baseline and proposed models.
    """
    metrics_path = settings.artifacts_dir / "evaluation_metrics.json"
    if not metrics_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation metrics artifact not found.",
        )
    with open(metrics_path, "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/stress-benchmark", response_model=Dict[str, Any])
def get_stress_benchmark() -> Dict[str, Any]:
    """
    Returns stress benchmark simulation results comparing normal operations,
    120-minute weather telemetry delays (G4), and sensor blackouts.
    """
    benchmark_path = settings.artifacts_dir / "stress_benchmark_report.json"
    if not benchmark_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stress benchmark artifact not found.",
        )
    with open(benchmark_path, "r", encoding="utf-8") as f:
        return json.load(f)
