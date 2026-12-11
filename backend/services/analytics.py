"""Transit analytics and waiting-time formulas for SmartBus.

Mathematical model assumptions (one-direction peak model):
- Demand D is passengers/hour in the modelled peak direction.
- Each bus completes one full round trip in cycle time T (minutes),
  providing C * (60 / T) hourly capacity in the modelled direction.
- Waiting time = Headway / 2 is a theoretical average under uniform passenger
  arrivals and regular bus intervals, not a real-world prediction.
"""

from decimal import Decimal
from typing import Optional

from models import OvercrowdingStatus

CAPACITY_TOLERANCE = 1e-9


def calculate_trips_per_hour(cycle_time_minutes: float) -> float:
    """Return round trips completed per hour by one bus: 60 / T."""
    if cycle_time_minutes <= 0:
        raise ValueError("cycle_time_minutes must be positive.")
    return 60.0 / cycle_time_minutes


def calculate_one_bus_hourly_capacity(
    bus_capacity: int, cycle_time_minutes: float
) -> float:
    """Return hourly passenger capacity of one bus: C * (60 / T)."""
    if bus_capacity <= 0:
        raise ValueError("bus_capacity must be positive.")
    return bus_capacity * calculate_trips_per_hour(cycle_time_minutes)


def calculate_total_hourly_capacity(
    allocated_buses: int, bus_capacity: int, cycle_time_minutes: float
) -> float:
    """Return total hourly capacity H = B * C * (60 / T)."""
    if allocated_buses < 0:
        raise ValueError("allocated_buses must be non-negative.")
    if allocated_buses == 0:
        return 0.0
    return allocated_buses * calculate_one_bus_hourly_capacity(
        bus_capacity, cycle_time_minutes
    )


def calculate_target_service_capacity(
    total_hourly_capacity: float, target_occupancy: float
) -> float:
    """Return desired service capacity at target occupancy: H * O."""
    if not (0 < target_occupancy <= 1.0):
        raise ValueError("target_occupancy must be in (0, 1.0].")
    return total_hourly_capacity * target_occupancy


def calculate_ideal_buses_required(
    passenger_demand: float,
    cycle_time_minutes: float,
    bus_capacity: int,
    target_occupancy: float,
) -> int:
    """Return CEILING(D * T / (60 * C * O)) using exact Decimal division."""
    if passenger_demand < 0:
        raise ValueError("passenger_demand must be zero or positive.")
    if cycle_time_minutes <= 0:
        raise ValueError("cycle_time_minutes must be positive.")
    if bus_capacity <= 0:
        raise ValueError("bus_capacity must be positive.")
    if not (0 < target_occupancy <= 1.0):
        raise ValueError("target_occupancy must be in (0, 1.0].")

    if passenger_demand == 0:
        return 0

    numerator = Decimal(str(passenger_demand)) * Decimal(str(cycle_time_minutes))
    denominator = (
        Decimal(60) * Decimal(str(bus_capacity)) * Decimal(str(target_occupancy))
    )
    quotient, remainder = divmod(numerator, denominator)
    return int(quotient) + (1 if remainder > 0 else 0)


def calculate_occupancy_percentage(
    passenger_demand: float, total_hourly_capacity: float
) -> Optional[float]:
    """Return (D / H) * 100, or None when no capacity/buses are allocated."""
    if total_hourly_capacity <= 0:
        return None
    return (passenger_demand / total_hourly_capacity) * 100.0


def determine_overcrowding_status(
    passenger_demand: float,
    allocated_buses: int,
    total_hourly_capacity: float,
) -> OvercrowdingStatus:
    """Classify route status from occupancy thresholds (<80, 80-100, >100).

    When zero buses are allocated:
    - Positive demand is marked 'No Service' (avoiding division by zero).
    - Zero demand is marked 'Normal'.
    """
    if allocated_buses == 0 or total_hourly_capacity <= 0:
        return "No Service" if passenger_demand > 0 else "Normal"

    if passenger_demand > total_hourly_capacity + CAPACITY_TOLERANCE:
        return "Overcrowded"

    occupancy = (passenger_demand / total_hourly_capacity) * 100.0
    if occupancy >= 80.0 - CAPACITY_TOLERANCE:
        return "High Occupancy"
    return "Normal"


def calculate_target_capacity_deficit(
    passenger_demand: float, target_service_capacity: float
) -> float:
    """Return MAX(0, D - Target Service Capacity).

    Measures service-quality shortfall relative to target occupancy, not
    physically unserved passengers.
    """
    return max(0.0, passenger_demand - target_service_capacity)


def calculate_physical_unmet_demand(
    passenger_demand: float, total_hourly_capacity: float
) -> float:
    """Return MAX(0, D - Total Hourly Capacity)."""
    return max(0.0, passenger_demand - total_hourly_capacity)


def calculate_headway_minutes(
    cycle_time_minutes: float, allocated_buses: int
) -> Optional[float]:
    """Return headway T / B in minutes, or None if zero buses are allocated."""
    if cycle_time_minutes <= 0:
        raise ValueError("cycle_time_minutes must be positive.")
    if allocated_buses <= 0:
        return None
    return cycle_time_minutes / allocated_buses


def calculate_theoretical_waiting_time_minutes(
    headway_minutes: Optional[float],
) -> Optional[float]:
    """Return theoretical average waiting time = Headway / 2, or None."""
    if headway_minutes is None:
        return None
    return headway_minutes / 2.0
