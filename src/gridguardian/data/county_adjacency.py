"""
US Census County Adjacency and Spatial Graph Mapping.

Builds deterministic neighbor lookups based on shared geographic borders.
This enables Research Gap G3: Inexpensive spatial context without full grid simulations.
"""

from typing import Dict, List, Set


# Standard geographic neighbor adjacency for Texas Gulf Coast Pilot Region
# Based on US Census Bureau County Adjacency File
PILOT_ADJACENCY_MAP: Dict[str, List[str]] = {
    # 48201: Harris (Houston)
    "48201": ["48157", "48167", "48039", "48339", "48291", "48071", "48473"],
    # 48167: Galveston
    "48167": ["48201", "48039", "48071"],
    # 48039: Brazoria
    "48039": ["48201", "48167", "48157", "48481", "48321"],
    # 48157: Fort Bend
    "48157": ["48201", "48039", "48473", "48481"],
    # 48339: Montgomery
    "48339": ["48201", "48291", "48473"],
    # 48291: Liberty
    "48291": ["48201", "48339", "48071"],
    # 48071: Chambers
    "48071": ["48201", "48167", "48291"],
    # 48473: Waller
    "48473": ["48201", "48157", "48339"],
    # 48481: Wharton
    "48481": ["48157", "48039", "48321"],
    # 48321: Matagorda
    "48321": ["48039", "48481"],
}


class CountyAdjacency:
    """
    Manages adjacency relationships between US counties for spatial context feature engineering.
    """

    def __init__(self, adjacency_map: Dict[str, List[str]] = None):
        self.adjacency_map = adjacency_map or PILOT_ADJACENCY_MAP

    def get_neighbors(self, fips: str) -> List[str]:
        """
        Return list of neighboring county FIPS codes with shared borders.
        """
        fips_str = str(fips).zfill(5)
        return self.adjacency_map.get(fips_str, [])

    def is_neighbor(self, fips_a: str, fips_b: str) -> bool:
        """
        Check if two counties share a border.
        """
        fips_a_str = str(fips_a).zfill(5)
        fips_b_str = str(fips_b).zfill(5)
        return fips_b_str in self.adjacency_map.get(fips_a_str, [])

    def get_all_counties(self) -> List[str]:
        """
        Return all counties covered in the adjacency graph.
        """
        return list(self.adjacency_map.keys())
