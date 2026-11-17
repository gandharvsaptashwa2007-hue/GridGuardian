"""
Health and readiness endpoints for GridGuardian API.
"""

from typing import Dict, Any
from fastapi import APIRouter, Response, status
from apps.api.config import settings

router = APIRouter(tags=["System Health & Readiness"])


@router.get("/health", status_code=status.HTTP_200_OK)
def get_health() -> Dict[str, Any]:
    """
    Liveness probe: confirms the API process is alive and receiving requests.
    """
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
    }


@router.get("/ready")
def get_readiness(response: Response) -> Dict[str, Any]:
    """
    Readiness probe: states honestly whether model artifacts, calibrators,
    and data pipelines are ready to serve live inferences.
    Does NOT pretend success when dependencies are missing.
    """
    # Check if real model artifact exists in artifacts_dir
    model_joblib = settings.artifacts_dir / "models" / "xgb_calibrated_v1.0.0.joblib"
    model_json = settings.artifacts_dir / "models" / "xgb_calibrated_v1.0.0.json"
    data_path = settings.data_processed_dir / "pilot_features.parquet"

    model_ready = model_joblib.exists() or model_json.exists()
    data_ready = data_path.exists()


    # In development fixture mode, report readiness with an explicit fixture badge
    if settings.replay_fixture_mode:
        return {
            "ready": True,
            "mode": "fixture_development",
            "message": "Serving verified synthetic fixtures for API contracts & frontend development.",
            "components": {
                "real_model_loaded": model_ready,
                "real_processed_data_loaded": data_ready,
                "fixture_mode_active": True,
            },
        }

    # In production/evaluation mode, return HTTP 503 if artifacts are absent
    if not (model_ready and data_ready):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "ready": False,
            "mode": "production_evaluation",
            "message": "Service not ready: real trained model or processed dataset release missing.",
            "components": {
                "real_model_loaded": model_ready,
                "real_processed_data_loaded": data_ready,
                "missing_files": [
                    str(p) for p in [model_path, data_path] if not p.exists()
                ],
            },
        }

    return {
        "ready": True,
        "mode": "production_evaluation",
        "message": "Model and data artifacts successfully loaded.",
        "components": {
            "real_model_loaded": True,
            "real_processed_data_loaded": True,
        },
    }
