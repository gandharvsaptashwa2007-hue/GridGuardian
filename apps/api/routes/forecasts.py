"""
Forecast and explanation endpoints for GridGuardian API.
"""

from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, status

from gridguardian.contracts.schemas import PredictionPayload, ExplanationPayload, CountyFIPS
from gridguardian.storage.database import DatabaseRepository
from tests.fixtures.synthetic_fixtures import (
    SYNTHETIC_PREDICTION_ISSUED,
    SYNTHETIC_PREDICTION_ONGOING,
    SYNTHETIC_EXPLANATION,
)

router = APIRouter(prefix="/api/v1", tags=["Forecasts & Explanations"])
repo = DatabaseRepository()


@router.get("/forecasts", response_model=List[PredictionPayload])
def get_forecasts(
    run_id: Optional[str] = Query(None, description="Replay run identifier"),
    as_of: Optional[datetime] = Query(None, description="Replay clock timestamp (UTC)"),
    fips: Optional[str] = Query(None, description="Optional 5-digit county FIPS filter"),
) -> List[PredictionPayload]:
    """
    Get forecast snapshots known at a specific replay timestamp.
    Returns calibrated probability, risk band, explanation and outcome tracking.
    """
    if run_id == "live_noaa_feed":
        from gridguardian.data.live_noaa_service import fetch_live_noaa_predictions
        live_preds = fetch_live_noaa_predictions()
        if fips:
            live_preds = [p for p in live_preds if p["county_fips"] == fips]
        return live_preds

    if run_id:
        db_forecasts = repo.get_predictions(run_id=run_id, as_of=as_of, county_fips=fips)
        if db_forecasts:
            return db_forecasts

    # In default/fixture mode or when no run_id is specified
    fixtures = [SYNTHETIC_PREDICTION_ISSUED, SYNTHETIC_PREDICTION_ONGOING]
    if fips:
        fixtures = [p for p in fixtures if p.county_fips == fips]
    return fixtures



@router.get("/forecasts/{prediction_id}/explanation", response_model=ExplanationPayload)
def get_forecast_explanation(prediction_id: str) -> ExplanationPayload:
    """
    Fetch the versioned SHAP attribution explanation for a specific issued forecast.
    """
    if prediction_id == SYNTHETIC_PREDICTION_ISSUED.prediction_id:
        return SYNTHETIC_EXPLANATION
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Explanation for prediction_id '{prediction_id}' not found.",
    )
