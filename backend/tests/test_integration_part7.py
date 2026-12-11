"""Comprehensive end-to-end integration tests for Part 7 (all endpoints & invariants)."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402

client = TestClient(app)


def _verify_all_invariants(sim_data, expected_available_buses: int):
    alloc = sim_data["allocation"]
    summary = alloc["summary"]
    target_occ = alloc["target_occupancy"]
    bus_cap = alloc["bus_capacity"]

    assert summary["total_available_buses"] == expected_available_buses
    assert summary["total_allocated_buses"] <= summary["total_available_buses"]

    assigned_ids = []
    total_alloc = 0
    total_demand = 0.0
    total_target_deficit = 0.0
    total_physical_unmet = 0.0
    wait_times = []
    overcrowded_count = 0

    for r in alloc["routes"]:
        assert r["passenger_demand"] >= 0
        assert r["cycle_time_minutes"] > 0
        assert r["bus_capacity"] == bus_cap
        assert isinstance(r["allocated_buses"], int) and r["allocated_buses"] >= 0
        assert len(r["assigned_bus_ids"]) == r["allocated_buses"]

        assigned_ids.extend(r["assigned_bus_ids"])
        total_alloc += r["allocated_buses"]
        total_demand += r["passenger_demand"]

        expected_cap = r["allocated_buses"] * bus_cap * (60.0 / r["cycle_time_minutes"])
        assert r["total_hourly_capacity"] == pytest.approx(expected_cap, abs=0.02)

        expected_target_cap = expected_cap * target_occ
        assert r["target_service_capacity"] == pytest.approx(expected_target_cap, abs=0.02)

        expected_target_def = max(0.0, r["passenger_demand"] - expected_target_cap)
        expected_phys_unmet = max(0.0, r["passenger_demand"] - expected_cap)
        assert r["target_capacity_deficit"] == pytest.approx(expected_target_def, abs=0.02)
        assert r["physical_unmet_demand"] == pytest.approx(expected_phys_unmet, abs=0.02)

        total_target_deficit += expected_target_def
        total_physical_unmet += expected_phys_unmet

        if r["allocated_buses"] == 0:
            assert r["occupancy_percentage"] is None
            assert r["headway_minutes"] is None
            assert r["estimated_waiting_time_minutes"] is None
        else:
            expected_occ = (r["passenger_demand"] / expected_cap) * 100.0
            expected_headway = r["cycle_time_minutes"] / r["allocated_buses"]
            expected_wait = expected_headway / 2.0
            assert r["occupancy_percentage"] == pytest.approx(expected_occ, abs=0.02)
            assert r["headway_minutes"] == pytest.approx(expected_headway, abs=0.02)
            assert r["estimated_waiting_time_minutes"] == pytest.approx(expected_wait, abs=0.02)
            assert r["estimated_waiting_time_minutes"] >= 0
            wait_times.append(expected_wait)

        if r["overcrowding_status"] == "Overcrowded":
            overcrowded_count += 1

    # No duplicate bus IDs and unallocated pool stays disjoint and consistent
    assert len(set(assigned_ids)) == len(assigned_ids)
    unallocated = summary["unallocated_bus_ids"]
    assert set(assigned_ids).isdisjoint(set(unallocated))
    assert len(assigned_ids) + len(unallocated) == expected_available_buses
    assert summary["total_allocated_buses"] == total_alloc
    assert summary["total_unallocated_buses"] == len(unallocated)
    assert summary["total_passenger_demand"] == pytest.approx(total_demand, abs=0.02)
    assert summary["overcrowded_routes_count"] == overcrowded_count
    assert summary["total_target_capacity_deficit"] == pytest.approx(total_target_deficit, abs=0.05)
    assert summary["total_physical_unmet_demand"] == pytest.approx(total_physical_unmet, abs=0.05)

    if wait_times:
        assert summary["average_waiting_time_minutes"] == pytest.approx(
            sum(wait_times) / len(wait_times), abs=0.02
        )
    else:
        assert summary["average_waiting_time_minutes"] is None

    # Recommendations must stay purely hypothetical and never exceed ideal shortfall
    rec_sum = 0
    for rec in sim_data["recommendations"]:
        assert rec["is_hypothetical"] is True
        assert rec["additional_buses_required"] == (
            rec["ideal_buses_required"] - rec["current_allocated_buses"]
        )
        assert rec["additional_buses_required"] > 0
        rec_sum += rec["additional_buses_required"]
    assert sim_data["recommendation_summary"]["total_additional_buses_required"] == rec_sum


def test_cors_headers_for_local_vite_origins():
    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        res = client.options(
            "/simulate",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
            },
        )
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == origin


def test_dashboard_routes_buses_and_simulate_consistency():
    routes_res = client.get("/routes").json()
    buses_res = client.get("/buses").json()

    for period in ("morning", "afternoon", "evening"):
        sim_res = client.post("/simulate", json={"time_period": period})
        assert sim_res.status_code == 200
        sim_data = sim_res.json()
        _verify_all_invariants(sim_data, buses_res["available_buses"])

        # Verify /simulate matches calling /allocate directly with /routes data
        direct_payload = {
            "available_buses": buses_res["available_buses"],
            "bus_capacity": buses_res["default_capacity"],
            "target_occupancy": 0.90,
            "routes": [
                {
                    "route_id": r["route_id"],
                    "route_name": r["route_name"],
                    "passenger_demand": r["demand_by_period"][period],
                    "cycle_time_minutes": r["cycle_time_minutes"],
                    "round_trip_distance_km": r["round_trip_distance_km"],
                }
                for r in routes_res["routes"]
            ],
        }
        alloc_res = client.post("/allocate", json=direct_payload)
        assert alloc_res.status_code == 200
        assert alloc_res.json() == sim_data["allocation"]


def test_parameter_sweeps_demand_fleet_capacity_occupancy_cost():
    # 1. Zero-demand route mixed with active routes
    res_zero_route = client.post(
        "/simulate",
        json={
            "time_period": "morning",
            "demand_overrides": {"R5": 0, "R4": 0},
        },
    )
    assert res_zero_route.status_code == 200
    d_zero = res_zero_route.json()
    _verify_all_invariants(d_zero, 10)
    by_id = {r["route_id"]: r for r in d_zero["allocation"]["routes"]}
    assert by_id["R4"]["allocated_buses"] == 0
    assert by_id["R5"]["allocated_buses"] == 0

    # 2. All routes inactive
    res_all_inactive = client.post(
        "/simulate",
        json={
            "time_period": "morning",
            "demand_overrides": {"R1": 0, "R2": 0, "R3": 0, "R4": 0, "R5": 0},
        },
    )
    assert res_all_inactive.status_code == 200
    d_inactive = res_all_inactive.json()
    _verify_all_invariants(d_inactive, 10)
    assert d_inactive["allocation"]["summary"]["total_allocated_buses"] == 0
    assert d_inactive["allocation"]["summary"]["total_unallocated_buses"] == 10
    assert d_inactive["recommendations"] == []

    # 3. Insufficient fleet (3 buses) & ample fleet (20 buses)
    for fleet_size in (0, 3, 20):
        res_fleet = client.post(
            "/simulate",
            json={"time_period": "morning", "available_buses": fleet_size},
        )
        assert res_fleet.status_code == 200
        _verify_all_invariants(res_fleet.json(), fleet_size)

    # 4. Changing bus capacity (10 vs 80) on a constrained fleet
    res_small_cap = client.post(
        "/simulate",
        json={"time_period": "morning", "available_buses": 5, "bus_capacity": 10},
    )
    res_large_cap = client.post(
        "/simulate",
        json={"time_period": "morning", "available_buses": 5, "bus_capacity": 80},
    )
    assert res_small_cap.status_code == 200
    assert res_large_cap.status_code == 200
    _verify_all_invariants(res_small_cap.json(), 5)
    _verify_all_invariants(res_large_cap.json(), 5)
    assert (
        res_large_cap.json()["allocation"]["summary"]["total_physical_unmet_demand"]
        < res_small_cap.json()["allocation"]["summary"]["total_physical_unmet_demand"]
    )

    # 5. Target occupancy boundaries (0.01 and 1.0)
    for occ in (0.01, 0.5, 1.0):
        res_occ = client.post("/simulate", json={"time_period": "morning", "target_occupancy": occ})
        assert res_occ.status_code == 200
        _verify_all_invariants(res_occ.json(), 10)


@pytest.mark.parametrize(
    "endpoint,payload",
    [
        (
            "/allocate",
            {
                "available_buses": -1,
                "bus_capacity": 40,
                "target_occupancy": 0.9,
                "routes": [
                    {
                        "route_id": "R1",
                        "passenger_demand": 100,
                        "cycle_time_minutes": 60,
                        "round_trip_distance_km": 20,
                    }
                ],
            },
        ),
        (
            "/allocate",
            {
                "available_buses": 5,
                "bus_capacity": 40,
                "target_occupancy": 0.9,
                "routes": [
                    {
                        "route_id": "R1",
                        "passenger_demand": 100,
                        "cycle_time_minutes": 0,
                        "round_trip_distance_km": 20,
                    }
                ],
            },
        ),
        (
            "/allocate",
            {
                "available_buses": 5,
                "bus_capacity": 40,
                "target_occupancy": 0.9,
                "routes": [
                    {
                        "route_id": "R1",
                        "passenger_demand": -5,
                        "cycle_time_minutes": 60,
                        "round_trip_distance_km": 20,
                    }
                ],
            },
        ),
        (
            "/simulate",
            {"time_period": "morning", "target_occupancy": 0.0},
        ),
        (
            "/simulate",
            {"time_period": "morning", "target_occupancy": 1.01},
        ),
        (
            "/simulate",
            {"time_period": "morning", "bus_capacity": 0},
        ),
        (
            "/simulate",
            {"time_period": "morning", "cost_per_km": -1},
        ),
    ],
)
def test_invalid_inputs_return_422_with_readable_message(endpoint, payload):
    res = client.post(endpoint, json=payload)
    assert res.status_code == 422
    body = res.json()
    assert "message" in body and len(body["message"]) > 0
