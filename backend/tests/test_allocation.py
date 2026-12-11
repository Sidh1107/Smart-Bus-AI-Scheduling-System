"""Unit and API tests for the SmartBus core allocation engine (Part 3)."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from data import get_routes  # noqa: E402
from main import app  # noqa: E402
from models import AllocateRequest, RouteAllocationInput  # noqa: E402
from services.allocation import allocate_buses  # noqa: E402

client = TestClient(app)


def _dataset_routes_for_period(period: str):
    return [
        RouteAllocationInput(
            route_id=r["route_id"],
            route_name=r["route_name"],
            passenger_demand=r["demand_by_period"][period],
            cycle_time_minutes=r["cycle_time_minutes"],
            round_trip_distance_km=r["round_trip_distance_km"],
        )
        for r in get_routes()
    ]


def _overloaded_sample_routes():
    return [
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


def _assert_fleet_invariants(response, available_buses: int):
    assigned_all = []
    total_allocated = 0
    for route in response.routes:
        assert route.allocated_buses >= 0
        assert len(route.assigned_bus_ids) == route.allocated_buses
        total_allocated += route.allocated_buses
        assigned_all.extend(route.assigned_bus_ids)
        if route.estimated_waiting_time_minutes is not None:
            assert route.estimated_waiting_time_minutes >= 0

    assert total_allocated == response.summary.total_allocated_buses
    assert total_allocated <= available_buses
    assert len(set(assigned_all)) == len(assigned_all)
    assert set(assigned_all).isdisjoint(set(response.summary.unallocated_bus_ids))
    assert (
        len(assigned_all) + len(response.summary.unallocated_bus_ids)
        == available_buses
    )


def test_manually_verified_morning_allocation():
    req = AllocateRequest(
        available_buses=10,
        bus_capacity=40,
        target_occupancy=0.90,
        routes=_overloaded_sample_routes(),
    )
    res = allocate_buses(req)
    _assert_fleet_invariants(res, 10)

    by_id = {r.route_id: r for r in res.routes}
    assert by_id["R1"].allocated_buses == 3
    assert by_id["R1"].assigned_bus_ids == ["BUS-01", "BUS-02", "BUS-03"]
    assert by_id["R1"].ideal_buses_required == 5
    assert by_id["R1"].total_hourly_capacity == pytest.approx(120.0)
    assert by_id["R1"].target_service_capacity == pytest.approx(108.0)
    assert by_id["R1"].occupancy_percentage == pytest.approx(150.0)
    assert by_id["R1"].target_capacity_deficit == pytest.approx(72.0)
    assert by_id["R1"].physical_unmet_demand == pytest.approx(60.0)
    assert by_id["R1"].headway_minutes == pytest.approx(20.0)
    assert by_id["R1"].estimated_waiting_time_minutes == pytest.approx(10.0)
    assert by_id["R1"].overcrowding_status == "Overcrowded"
    assert by_id["R1"].additional_buses_required == 2

    assert by_id["R2"].allocated_buses == 2
    assert by_id["R2"].assigned_bus_ids == ["BUS-04", "BUS-05"]
    assert by_id["R2"].overcrowding_status == "Overcrowded"

    assert by_id["R3"].allocated_buses == 3
    assert by_id["R3"].assigned_bus_ids == ["BUS-06", "BUS-07", "BUS-08"]
    assert by_id["R3"].overcrowding_status == "Overcrowded"

    assert by_id["R4"].allocated_buses == 1
    assert by_id["R4"].assigned_bus_ids == ["BUS-09"]
    assert by_id["R4"].overcrowding_status == "Overcrowded"

    assert by_id["R5"].allocated_buses == 1
    assert by_id["R5"].assigned_bus_ids == ["BUS-10"]
    assert by_id["R5"].overcrowding_status == "Normal"
    assert by_id["R5"].additional_buses_required == 0

    assert res.summary.total_allocated_buses == 10
    assert res.summary.total_unallocated_buses == 0
    assert res.summary.overcrowded_routes_count == 4


def test_afternoon_stops_early_and_preserves_unallocated_bus():
    req = AllocateRequest(
        available_buses=10,
        bus_capacity=40,
        target_occupancy=0.90,
        routes=_dataset_routes_for_period("afternoon"),
    )
    res = allocate_buses(req)
    _assert_fleet_invariants(res, 10)

    by_id = {r.route_id: r for r in res.routes}
    assert by_id["R1"].allocated_buses == 1
    assert by_id["R2"].allocated_buses == 1
    assert by_id["R3"].allocated_buses == 1
    assert by_id["R4"].allocated_buses == 1
    assert by_id["R5"].allocated_buses == 1

    assert res.summary.total_allocated_buses == 5
    assert res.summary.total_unallocated_buses == 5
    assert res.summary.unallocated_bus_ids == [
        "BUS-06",
        "BUS-07",
        "BUS-08",
        "BUS-09",
        "BUS-10",
    ]
    assert res.summary.overcrowded_routes_count == 0


def test_insufficient_fleet_prioritizes_highest_pressure_routes():
    req = AllocateRequest(
        available_buses=2,
        bus_capacity=40,
        target_occupancy=0.90,
        routes=_dataset_routes_for_period("morning"),
    )
    res = allocate_buses(req)
    _assert_fleet_invariants(res, 2)

    by_id = {r.route_id: r for r in res.routes}
    # Morning 1-bus pressure: R2=0.78, R1=0.675, R4=0.3667, R3=0.2917, R5=0.125
    assert by_id["R2"].allocated_buses == 1
    assert by_id["R1"].allocated_buses == 1
    assert by_id["R3"].allocated_buses == 0
    assert by_id["R3"].occupancy_percentage is None
    assert by_id["R3"].headway_minutes is None
    assert by_id["R3"].estimated_waiting_time_minutes is None
    assert by_id["R3"].overcrowding_status == "No Service"
    assert by_id["R3"].physical_unmet_demand == pytest.approx(100.0)


def test_zero_available_buses_and_all_routes_inactive():
    req_zero_buses = AllocateRequest(
        available_buses=0,
        bus_capacity=40,
        target_occupancy=0.90,
        routes=_dataset_routes_for_period("morning"),
    )
    res_zero = allocate_buses(req_zero_buses)
    _assert_fleet_invariants(res_zero, 0)
    assert res_zero.summary.average_waiting_time_minutes is None
    assert all(r.overcrowding_status == "No Service" for r in res_zero.routes)

    inactive_routes = [
        RouteAllocationInput(
            route_id=f"R{i}",
            passenger_demand=0,
            cycle_time_minutes=60,
            round_trip_distance_km=20,
        )
        for i in range(1, 4)
    ]
    res_inactive = allocate_buses(
        AllocateRequest(available_buses=5, routes=inactive_routes)
    )
    _assert_fleet_invariants(res_inactive, 5)
    assert res_inactive.summary.total_allocated_buses == 0
    assert res_inactive.summary.total_unallocated_buses == 5
    assert res_inactive.summary.active_routes_count == 0
    assert all(r.overcrowding_status == "Normal" for r in res_inactive.routes)


def test_single_active_route_and_equal_priority_tie_breaking():
    routes = [
        RouteAllocationInput(
            route_id="R2",
            passenger_demand=80,
            cycle_time_minutes=60,
            round_trip_distance_km=10,
        ),
        RouteAllocationInput(
            route_id="R1",
            passenger_demand=80,
            cycle_time_minutes=60,
            round_trip_distance_km=10,
        ),
        RouteAllocationInput(
            route_id="R3",
            passenger_demand=0,
            cycle_time_minutes=60,
            round_trip_distance_km=10,
        ),
    ]
    # 3 buses for R1 (demand 80, ideal 3 at 0.90) & R2 (demand 80, ideal 3) -> R1 gets 2, R2 gets 1
    res = allocate_buses(
        AllocateRequest(
            available_buses=3,
            bus_capacity=40,
            target_occupancy=0.90,
            routes=routes,
            bus_ids=["EV-01", "EV-02", "EV-03"],
        )
    )
    _assert_fleet_invariants(res, 3)
    by_id = {r.route_id: r for r in res.routes}
    assert by_id["R1"].allocated_buses == 2
    assert by_id["R2"].allocated_buses == 1
    assert by_id["R3"].allocated_buses == 0
    assert set(by_id["R1"].assigned_bus_ids + by_id["R2"].assigned_bus_ids) == {
        "EV-01",
        "EV-02",
        "EV-03",
    }


def test_extreme_demand_and_determinism():
    routes = [
        RouteAllocationInput(
            route_id="R1",
            passenger_demand=5000,
            cycle_time_minutes=90,
            round_trip_distance_km=40,
        ),
        RouteAllocationInput(
            route_id="R2",
            passenger_demand=100,
            cycle_time_minutes=30,
            round_trip_distance_km=10,
        ),
    ]
    req = AllocateRequest(available_buses=10, bus_capacity=40, target_occupancy=1.0, routes=routes)
    res1 = allocate_buses(req)
    res2 = allocate_buses(req)
    assert res1.model_dump() == res2.model_dump()
    _assert_fleet_invariants(res1, 10)


def test_post_allocate_endpoint_integration():
    payload = {
        "available_buses": 10,
        "bus_capacity": 40,
        "target_occupancy": 0.90,
        "routes": [
            {
                "route_id": "R1",
                "passenger_demand": 180,
                "cycle_time_minutes": 60,
                "round_trip_distance_km": 24,
            },
            {
                "route_id": "R2",
                "passenger_demand": 72,
                "cycle_time_minutes": 60,
                "round_trip_distance_km": 18,
            },
        ],
    }
    res = client.post("/allocate", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["routes"][0]["route_name"] == "IIIT Dharwad Main Gate - Sattur BRTS - Shivaji Transit Hostel"
    assert data["routes"][0]["allocated_buses"] == 5
    assert data["routes"][1]["allocated_buses"] == 2
    assert data["summary"]["total_allocated_buses"] == 7
    assert data["summary"]["total_unallocated_buses"] == 3

    bad_res = client.post(
        "/allocate",
        json={**payload, "target_occupancy": 1.5},
    )
    assert bad_res.status_code == 422
