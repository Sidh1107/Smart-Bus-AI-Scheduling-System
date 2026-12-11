"""Synthetic deterministic dataset for SmartBus – IIIT Dharwad & Hubballi-Dharwad BRTS (5 routes, 10 buses).

NOTE: Route names and bus stations represent IIIT Dharwad campus, transit hostel,
and Hubballi-Dharwad BRTS stops, while route metrics, passenger demand figures, and
bus records below remain illustrative synthetic data created for demonstration
purposes, not real-world transit agency telemetry.

Demand definition (one-direction peak model):
Each demand value represents passengers per hour travelling in the modelled
peak direction of the route during the selected independent time period
(morning, afternoon, or evening).
"""

from copy import deepcopy
from typing import Any, Dict, List, Optional

DEFAULT_BUS_CAPACITY: int = 40
DEFAULT_TARGET_OCCUPANCY: float = 0.90
DEFAULT_COST_PER_KM: float = 35.0  # Illustrative operating cost per km

VALID_TIME_PERIODS = ("morning", "afternoon", "evening")

ROUTES_DATA: List[Dict[str, Any]] = [
    {
        "route_id": "R1",
        "route_name": "IIIT Dharwad Main Gate - Sattur BRTS - Shivaji Transit Hostel",
        "start_stop": "IIIT Dharwad Main Gate",
        "end_stop": "Shivaji Transit Hostel",
        "intermediate_stops": [
            "Sattur BRTS",
        ],
        "one_way_distance_km": 2.1,
        "round_trip_distance_km": 4.2,
        "cycle_time_minutes": 9,
        "demand_by_period": {
            "morning": 180,
            "afternoon": 70,
            "evening": 150,
        },
    },
    {
        "route_id": "R2",
        "route_name": "IIIT Dharwad Main Gate - Lakamanahalli BRTS - Main Transit Hostel Stop",
        "start_stop": "IIIT Dharwad Main Gate",
        "end_stop": "Main Transit Hostel Stop",
        "intermediate_stops": [
            "Lakamanahalli BRTS",
        ],
        "one_way_distance_km": 3.25,
        "round_trip_distance_km": 6.5,
        "cycle_time_minutes": 13,
        "demand_by_period": {
            "morning": 144,
            "afternoon": 90,
            "evening": 160,
        },
    },
    {
        "route_id": "R3",
        "route_name": "Shivaji Transit Hostel - IIIT Dharwad Main Gate",
        "start_stop": "Shivaji Transit Hostel",
        "end_stop": "IIIT Dharwad Main Gate",
        "intermediate_stops": [],
        "one_way_distance_km": 2.0,
        "round_trip_distance_km": 4.0,
        "cycle_time_minutes": 7,
        "demand_by_period": {
            "morning": 100,
            "afternoon": 55,
            "evening": 85,
        },
    },
    {
        "route_id": "R4",
        "route_name": "Main Transit Hostel Stop - IIIT Dharwad Main Gate",
        "start_stop": "Main Transit Hostel Stop",
        "end_stop": "IIIT Dharwad Main Gate",
        "intermediate_stops": [],
        "one_way_distance_km": 3.2,
        "round_trip_distance_km": 6.4,
        "cycle_time_minutes": 11,
        "demand_by_period": {
            "morning": 80,
            "afternoon": 105,
            "evening": 170,
        },
    },
    {
        "route_id": "R5",
        "route_name": "Sattur Colony Road - IIIT Dharwad Main Gate",
        "start_stop": "Sattur Colony Road",
        "end_stop": "IIIT Dharwad Main Gate",
        "intermediate_stops": [],
        "one_way_distance_km": 3.25,
        "round_trip_distance_km": 6.5,
        "cycle_time_minutes": 6,
        "demand_by_period": {
            "morning": 50,
            "afternoon": 50,
            "evening": 70,
        },
    },
]

BUSES_DATA: List[Dict[str, Any]] = [
    {
        "bus_id": f"BUS-{i:02d}",
        "capacity": DEFAULT_BUS_CAPACITY,
        "available": True,
        "assigned_route": None,
    }
    for i in range(1, 11)
]


def get_routes() -> List[Dict[str, Any]]:
    """Return a deep copy of all synthetic route records with full stop sequences."""
    routes = deepcopy(ROUTES_DATA)
    for route in routes:
        route["all_stops"] = [
            route["start_stop"],
            *route["intermediate_stops"],
            route["end_stop"],
        ]
    return routes


def get_route_by_id(route_id: str) -> Optional[Dict[str, Any]]:
    """Return a single synthetic route record by ID, or None if not found."""
    normalized = route_id.strip().upper()
    for route in get_routes():
        if route["route_id"].upper() == normalized:
            return route
    return None


def get_buses(available_only: bool = False) -> List[Dict[str, Any]]:
    """Return a deep copy of the bus inventory, optionally filtered to available buses."""
    buses = deepcopy(BUSES_DATA)
    if available_only:
        return [bus for bus in buses if bus["available"]]
    return buses
