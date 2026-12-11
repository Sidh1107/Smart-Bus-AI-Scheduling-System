"""Unit and API tests for SmartBus cost-aware recommendations and /simulate (Part 4)."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402
from models import AllocateRequest, RouteAllocationInput  # noqa: E402
from services.allocation import allocate_buses  # noqa: E402
from services.recommendations import generate_recommendations  # noqa: E402

client = TestClient(app)


def _morning_allocation():
    routes = [
        RouteAllocationInput(
            route_id="R1",
            route_name="Sample Route 1",
            passenger_demand=180,
            cycle_time_minutes=60,
            round_trip_distance_km=24.0,
        ),
        RouteAllocationInput(
            route_id="R2",
            route_name="Sample Route 2",
            passenger_demand=144,
            cycle_time_minutes=45,
            round_trip_distance_km=18.0,
        ),
        RouteAllocationInput(
            route_id="R3",
            route_name="Sample Route 3",
            passenger_demand=100,
            cycle_time_minutes=75,
            round_trip_distance_km=30.0,
        ),
        RouteAllocationInput(
            route_id="R4",
            route_name="Sample Route 4",
            passenger_demand=80,
            cycle_time_minutes=40,
            round_trip_distance_km=15.0,
        ),
        RouteAllocationInput(
            route_id="R5",
            route_name="Sample Route 5",
            passenger_demand=50,
            cycle_time_minutes=30,
            round_trip_distance_km=20.0,
        ),
    ]
    return allocate_buses(
        AllocateRequest(available_buses=10, bus_capacity=40, target_occupancy=0.90, routes=routes)
    )


def test_morning_recommendations_match_manual_calculations():
    allocation = _morning_allocation()
    snapshot_before = allocation.model_dump()

    recs, summary = generate_recommendations(allocation, cost_per_km=35.0)

    # Recommendations must never mutate actual fleet assignments
    assert allocation.model_dump() == snapshot_before

    # R5 already satisfies target capacity, so only R1..R4 are recommended
    rec_by_id = {r.route_id: r for r in recs}
    assert set(rec_by_id.keys()) == {"R1", "R2", "R3", "R4"}

    r1 = rec_by_id["R1"]
    assert r1.current_allocated_buses == 3
    assert r1.ideal_buses_required == 5
    assert r1.additional_buses_required == 2
    assert r1.additional_round_trips_per_hour == pytest.approx(2.0)
    assert r1.additional_distance_km_per_hour == pytest.approx(48.0)
    assert r1.estimated_operating_cost_per_hour == pytest.approx(1680.0)
    assert r1.current_hourly_capacity == pytest.approx(120.0)
    assert r1.expected_hourly_capacity == pytest.approx(200.0)
    assert r1.expected_target_capacity_deficit == pytest.approx(0.0)
    assert r1.expected_physical_unmet_demand == pytest.approx(0.0)
    assert r1.is_hypothetical is True

    r2 = rec_by_id["R2"]
    assert r2.additional_buses_required == 1
    assert r2.additional_round_trips_per_hour == pytest.approx(1.33)
    assert r2.additional_distance_km_per_hour == pytest.approx(24.0)
    assert r2.estimated_operating_cost_per_hour == pytest.approx(840.0)

    r3 = rec_by_id["R3"]
    assert r3.additional_buses_required == 1
    assert r3.additional_round_trips_per_hour == pytest.approx(0.8)
    assert r3.additional_distance_km_per_hour == pytest.approx(24.0)
    assert r3.estimated_operating_cost_per_hour == pytest.approx(840.0)

    r4 = rec_by_id["R4"]
    assert r4.additional_buses_required == 1
    assert r4.additional_round_trips_per_hour == pytest.approx(1.5)
    assert r4.additional_distance_km_per_hour == pytest.approx(22.5)
    assert r4.estimated_operating_cost_per_hour == pytest.approx(787.5)

    assert summary.routes_needing_additional_service == 4
    assert summary.total_additional_buses_required == 5
    assert summary.total_additional_distance_km_per_hour == pytest.approx(118.5)
    assert summary.total_estimated_operating_cost_per_hour == pytest.approx(4147.5)


def test_afternoon_scenario_produces_zero_recommendations():
    res = client.post("/simulate", json={"time_period": "afternoon"})
    assert res.status_code == 200
    data = res.json()
    assert data["time_period"] == "afternoon"
    assert data["allocation"]["summary"]["total_allocated_buses"] == 5
    assert data["allocation"]["summary"]["total_unallocated_buses"] == 5
    assert data["recommendations"] == []
    assert data["recommendation_summary"]["total_additional_buses_required"] == 0
    assert data["recommendation_summary"]["total_estimated_operating_cost_per_hour"] == 0.0


def test_simulate_evening_and_cost_scaling_and_overrides():
    res_base = client.post(
        "/simulate",
        json={
            "time_period": "evening",
            "available_buses": 4,
            "demand_overrides": {"R2": 500},
            "cost_per_km": 20.0,
        },
    )
    assert res_base.status_code == 200
    base_data = res_base.json()
    assert base_data["allocation"]["summary"]["total_allocated_buses"] == 4
    assert base_data["recommendation_summary"]["routes_needing_additional_service"] > 0

    res_double_cost = client.post(
        "/simulate",
        json={
            "time_period": "evening",
            "available_buses": 4,
            "demand_overrides": {"R2": 500},
            "cost_per_km": 40.0,
        },
    )
    assert res_double_cost.status_code == 200
    double_data = res_double_cost.json()
    assert double_data["allocation"] == base_data["allocation"]
    assert double_data["recommendation_summary"]["total_estimated_operating_cost_per_hour"] == pytest.approx(
        base_data["recommendation_summary"]["total_estimated_operating_cost_per_hour"] * 2.0
    )

    res_override = client.post(
        "/simulate",
        json={
            "time_period": "afternoon",
            "demand_overrides": {"R1": 300},
            "cost_per_km": 0.0,
        },
    )
    assert res_override.status_code == 200
    override_data = res_override.json()
    r1_alloc = next(r for r in override_data["allocation"]["routes"] if r["route_id"] == "R1")
    assert r1_alloc["passenger_demand"] == 300
    assert override_data["recommendation_summary"]["total_estimated_operating_cost_per_hour"] == 0.0


def test_recommendations_and_simulate_validation():
    allocation = _morning_allocation()
    with pytest.raises(ValueError):
        generate_recommendations(allocation, cost_per_km=-1.0)

    bad_override = client.post(
        "/simulate",
        json={"time_period": "morning", "demand_overrides": {"R99": 100}},
    )
    assert bad_override.status_code == 422

    bad_cost = client.post(
        "/simulate",
        json={"time_period": "morning", "cost_per_km": -10},
    )
    assert bad_cost.status_code == 422
