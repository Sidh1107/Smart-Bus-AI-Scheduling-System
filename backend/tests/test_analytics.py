"""Unit tests for SmartBus transit analytics formulas (Part 3)."""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from services.analytics import (  # noqa: E402
    calculate_headway_minutes,
    calculate_ideal_buses_required,
    calculate_occupancy_percentage,
    calculate_one_bus_hourly_capacity,
    calculate_physical_unmet_demand,
    calculate_target_capacity_deficit,
    calculate_target_service_capacity,
    calculate_theoretical_waiting_time_minutes,
    calculate_total_hourly_capacity,
    determine_overcrowding_status,
)


def test_textbook_ideal_buses_example():
    # Section 5.4: D=180, T=60, C=40, O=0.90 => CEILING(5) = 5
    assert calculate_ideal_buses_required(180, 60, 40, 0.90) == 5
    assert calculate_ideal_buses_required(181, 60, 40, 0.90) == 6
    # Exact multiple with Decimal precision (must not round up to 4 due to float drift)
    assert calculate_ideal_buses_required(108, 60, 40, 0.90) == 3
    assert calculate_ideal_buses_required(0, 60, 40, 0.90) == 0


def test_capacity_and_wait_time_formulas():
    assert calculate_one_bus_hourly_capacity(40, 60) == pytest.approx(40.0)
    assert calculate_one_bus_hourly_capacity(40, 30) == pytest.approx(80.0)
    assert calculate_total_hourly_capacity(3, 40, 60) == pytest.approx(120.0)
    assert calculate_total_hourly_capacity(0, 40, 60) == pytest.approx(0.0)

    headway = calculate_headway_minutes(60, 3)
    assert headway == pytest.approx(20.0)
    assert calculate_theoretical_waiting_time_minutes(headway) == pytest.approx(10.0)

    assert calculate_headway_minutes(60, 0) is None
    assert calculate_theoretical_waiting_time_minutes(None) is None


def test_target_deficit_vs_physical_unmet_demand():
    # 3 buses * 40 * (60/60) = 120 hourly cap; target (90%) = 108; demand = 115
    total_cap = calculate_total_hourly_capacity(3, 40, 60)
    target_cap = calculate_target_service_capacity(total_cap, 0.90)
    assert total_cap == pytest.approx(120.0)
    assert target_cap == pytest.approx(108.0)

    # Service quality shortfall is 7, while physical unmet demand is 0
    assert calculate_target_capacity_deficit(115, target_cap) == pytest.approx(7.0)
    assert calculate_physical_unmet_demand(115, total_cap) == pytest.approx(0.0)
    assert determine_overcrowding_status(115, 3, total_cap) == "High Occupancy"


def test_occupancy_thresholds_and_zero_bus_handling():
    assert calculate_occupancy_percentage(100, 0.0) is None
    assert determine_overcrowding_status(100, 0, 0.0) == "No Service"
    assert determine_overcrowding_status(0, 0, 0.0) == "Normal"

    assert determine_overcrowding_status(79, 1, 100.0) == "Normal"
    assert determine_overcrowding_status(80, 1, 100.0) == "High Occupancy"
    assert determine_overcrowding_status(100, 1, 100.0) == "High Occupancy"
    assert determine_overcrowding_status(101, 1, 100.0) == "Overcrowded"


@pytest.mark.parametrize(
    "fn,args",
    [
        (calculate_ideal_buses_required, (-1, 60, 40, 0.9)),
        (calculate_ideal_buses_required, (100, 0, 40, 0.9)),
        (calculate_ideal_buses_required, (100, 60, 0, 0.9)),
        (calculate_ideal_buses_required, (100, 60, 40, 0.0)),
        (calculate_ideal_buses_required, (100, 60, 40, 1.1)),
        (calculate_headway_minutes, (0, 2)),
    ],
)
def test_analytics_rejects_invalid_inputs(fn, args):
    with pytest.raises(ValueError):
        fn(*args)
