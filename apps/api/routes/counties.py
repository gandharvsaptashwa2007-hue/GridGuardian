"""
County metadata and geographic boundary endpoints.
"""

from typing import List, Dict, Any
from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/counties", tags=["Counties & Geospatial"])

# Pilot candidate counties (e.g. Texas Gulf Coast hurricane corridor)
PILOT_COUNTIES = [
    {"fips": "48201", "name": "Harris", "state": "TX", "lat": 29.857, "lon": -95.393, "customers": 2100000},
    {"fips": "48167", "name": "Galveston", "state": "TX", "lat": 29.383, "lon": -94.992, "customers": 165000},
    {"fips": "48039", "name": "Brazoria", "state": "TX", "lat": 29.170, "lon": -95.438, "customers": 185000},
    {"fips": "48157", "name": "Fort Bend", "state": "TX", "lat": 29.528, "lon": -95.770, "customers": 320000},
    {"fips": "48339", "name": "Montgomery", "state": "TX", "lat": 30.301, "lon": -95.500, "customers": 280000},
    {"fips": "48291", "name": "Liberty", "state": "TX", "lat": 30.150, "lon": -94.810, "customers": 45000},
    {"fips": "48071", "name": "Chambers", "state": "TX", "lat": 29.704, "lon": -94.678, "customers": 28000},
    {"fips": "48473", "name": "Waller", "state": "TX", "lat": 30.012, "lon": -95.987, "customers": 26000},
    {"fips": "48481", "name": "Wharton", "state": "TX", "lat": 29.280, "lon": -96.220, "customers": 22000},
    {"fips": "48321", "name": "Matagorda", "state": "TX", "lat": 28.780, "lon": -95.990, "customers": 21000},
]


@router.get("", response_model=List[Dict[str, Any]])
def list_counties() -> List[Dict[str, Any]]:
    """
    List pilot and covered counties with geographic and demographic metadata.
    """
    return PILOT_COUNTIES
