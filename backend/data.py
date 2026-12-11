"""Synthetic deterministic dataset for SmartBus (5 routes, 10 buses).

NOTE: All route metrics, passenger demand figures, and bus records below are
illustrative synthetic data created for hackathon demonstration purposes,
not real-world transit agency telemetry.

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
        "route_name": "Central Station - Tech Park Express",
        "start_stop": "Central Station",
        "end_stop": "Tech Park",
        "intermediate_stops": [
            "City Square",
            "University Gate",
            "Innovation Hub",
        ],
        "one_way_distance_km": 12.0,
        "round_trip_distance_km": 24.0,
        "cycle_time_minutes": 60,
        "demand_by_period": {
            "morning": 180,
            "afternoon": 70,
            "evening": 150,
        },
    },
    {
        "route_id": "R2",
        "route_name": "Market Square - University Loop",
        "start_stop": "Market Square",
        "end_stop": "University Campus",
        "intermediate_stops": [
            "Civic Hospital",
            "Museum Road",
            "Library Junction",
        ],
        "one_way_distance_km": 9.0,
        "round_trip_distance_km": 18.0,
        "cycle_time_minutes": 45,
        "demand_by_period": {
            "morning": 144,
            "afternoon": 90,
            "evening": 160,
        },
    },
    {
        "route_id": "R3",
        "route_name": "North Terminal - Industrial Belt",
        "start_stop": "North Terminal",
        "end_stop": "Industrial Belt",
        "intermediate_stops": [
            "Freight Depot",
            "Steelworks",
            "Warehouse District",
        ],
        "one_way_distance_km": 15.0,
        "round_trip_distance_km": 30.0,
        "cycle_time_minutes": 75,
        "demand_by_period": {
            "morning": 100,
            "afternoon": 55,
            "evening": 85,
        },
    },
    {
        "route_id": "R4",
        "route_name": "East Suburb - Downtown Mall",
        "start_stop": "East Suburb",
        "end_stop": "Downtown Mall",
        "intermediate_stops": [
            "Green Park",
            "High Street",
            "Old Town",
        ],
        "one_way_distance_km": 7.5,
        "round_trip_distance_km": 15.0,
        "cycle_time_minutes": 40,
        "demand_by_period": {
            "morning": 80,
            "afternoon": 105,
            "evening": 170,
        },
    },
    {
        "route_id": "R5",
        "route_name": "Harbour View - Airport Shuttle",
        "start_stop": "Harbour View",
        "end_stop": "Airport Terminal",
        "intermediate_stops": [
            "Convention Center",
            "Hotel Zone",
        ],
        "one_way_distance_km": 10.0,
        "round_trip_distance_km": 20.0,
        "cycle_time_minutes": 30,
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
