"""API and Pydantic validation tests for Part 2 (routes, buses, schemas)."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402
from models import AllocateRequest, RouteAllocationInput, SimulateRequest  # noqa: E402

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["routes_count"] == 5
    assert payload["buses_count"] == 10


def test_get_routes_returns_five_synthetic_routes():
    response = client.get("/routes")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_routes"] == 5
    assert payload["is_synthetic"] is True
    assert len(payload["routes"]) == 5

    first = payload["routes"][0]
    assert first["route_id"] == "R1"
    assert first["all_stops"][0] == first["start_stop"]
    assert first["all_stops"][-1] == first["end_stop"]
    assert first["cycle_time_minutes"] > 0
    assert first["round_trip_distance_km"] == first["one_way_distance_km"] * 2
    assert set(first["demand_by_period"].keys()) == {"morning", "afternoon", "evening"}


def test_get_single_route_found_and_not_found():
    res_ok = client.get("/routes/r1")
    assert res_ok.status_code == 200
    assert res_ok.json()["route_id"] == "R1"

    res_missing = client.get("/routes/R99")
    assert res_missing.status_code == 404


def test_get_buses_returns_ten_unique_buses():
    response = client.get("/buses")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_buses"] == 10
    assert payload["available_buses"] == 10
    assert payload["default_capacity"] == 40
    assert payload["is_synthetic"] is True

    bus_ids = [b["bus_id"] for b in payload["buses"]]
    assert len(set(bus_ids)) == 10
    assert bus_ids[0] == "BUS-01"
    assert bus_ids[-1] == "BUS-10"


def test_get_buses_available_only_query():
    response = client.get("/buses?available_only=true")
    assert response.status_code == 200
    assert len(response.json()["buses"]) == 10


def _sample_route(**overrides):
    base = {
        "route_id": "R1",
        "route_name": "Sample Route",
        "passenger_demand": 120,
        "cycle_time_minutes": 60,
        "round_trip_distance_km": 20.0,
    }
    base.update(overrides)
    return base


def test_allocate_request_valid_boundaries():
    req = AllocateRequest(
        available_buses=0,
        bus_capacity=1,
        target_occupancy=1.0,
        cost_per_km=0.0,
        routes=[RouteAllocationInput(**_sample_route(passenger_demand=0, round_trip_distance_km=0))],
    )
    assert req.available_buses == 0
    assert req.target_occupancy == 1.0


@pytest.mark.parametrize(
    "field,value",
    [
        ("passenger_demand", -1),
        ("cycle_time_minutes", 0),
        ("cycle_time_minutes", -15),
        ("round_trip_distance_km", -0.5),
    ],
)
def test_route_input_rejects_invalid_values(field, value):
    with pytest.raises(ValidationError):
        RouteAllocationInput(**_sample_route(**{field: value}))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"available_buses": -1},
        {"available_buses": 2.5},
        {"bus_capacity": 0},
        {"bus_capacity": -40},
        {"target_occupancy": 0.0},
        {"target_occupancy": -0.2},
        {"target_occupancy": 1.05},
        {"cost_per_km": -5.0},
    ],
)
def test_allocate_request_rejects_invalid_fleet_params(kwargs):
    with pytest.raises(ValidationError):
        AllocateRequest(routes=[RouteAllocationInput(**_sample_route())], **kwargs)


def test_allocate_request_rejects_duplicate_routes_and_invalid_bus_ids():
    with pytest.raises(ValidationError):
        AllocateRequest(
            routes=[
                RouteAllocationInput(**_sample_route(route_id="R1")),
                RouteAllocationInput(**_sample_route(route_id="R1")),
            ]
        )

    with pytest.raises(ValidationError):
        AllocateRequest(
            available_buses=2,
            routes=[RouteAllocationInput(**_sample_route())],
            bus_ids=["BUS-01", "BUS-01"],
        )

    with pytest.raises(ValidationError):
        AllocateRequest(
            available_buses=3,
            routes=[RouteAllocationInput(**_sample_route())],
            bus_ids=["BUS-01", "BUS-02"],
        )


def test_simulate_request_validation():
    sim = SimulateRequest(time_period="evening", demand_overrides={"R1": 220})
    assert sim.time_period == "evening"

    with pytest.raises(ValidationError):
        SimulateRequest(time_period="midnight")

    with pytest.raises(ValidationError):
        SimulateRequest(demand_overrides={"R1": -10})
