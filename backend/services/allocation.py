"""Core priority-based greedy bus allocation engine for SmartBus.

Algorithm summary:
This is a deterministic greedy heuristic (not a globally optimal mathematical
programming solver). It distributes a finite fleet in two phases:
1. Initial minimum service: Active routes (demand > 0) are ranked by their
   one-bus pressure score (Demand / One-Bus Hourly Capacity). If the fleet is
   large enough, every active route receives 1 bus; otherwise, the highest-
   priority routes receive 1 bus first (ties broken deterministically by route_id).
2. Iterative pressure relief: Remaining buses are assigned one at a time to the
   active route with the highest current load factor (Demand / Current Capacity)
   that has not yet met its target service capacity (H * O >= D).
"""

from typing import Dict, List

from models import (
    AllocateRequest,
    AllocateResponse,
    NetworkSummary,
    RouteAllocationInput,
    RouteAllocationResult,
)
from services.analytics import (
    CAPACITY_TOLERANCE,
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


def _build_bus_pool(request: AllocateRequest) -> List[str]:
    """Return the exact ordered list of available unique bus IDs."""
    if request.bus_ids is not None:
        return list(request.bus_ids[: request.available_buses])
    return [f"BUS-{i:02d}" for i in range(1, request.available_buses + 1)]


def _compute_route_result(
    route: RouteAllocationInput,
    allocated_buses: int,
    assigned_bus_ids: List[str],
    request: AllocateRequest,
) -> RouteAllocationResult:
    """Compute all transit performance metrics for a single allocated route."""
    total_capacity = calculate_total_hourly_capacity(
        allocated_buses, request.bus_capacity, route.cycle_time_minutes
    )
    target_capacity = calculate_target_service_capacity(
        total_capacity, request.target_occupancy
    )
    ideal_buses = calculate_ideal_buses_required(
        route.passenger_demand,
        route.cycle_time_minutes,
        request.bus_capacity,
        request.target_occupancy,
    )
    occupancy_pct = calculate_occupancy_percentage(
        route.passenger_demand, total_capacity
    )
    target_deficit = calculate_target_capacity_deficit(
        route.passenger_demand, target_capacity
    )
    physical_unmet = calculate_physical_unmet_demand(
        route.passenger_demand, total_capacity
    )
    headway = calculate_headway_minutes(route.cycle_time_minutes, allocated_buses)
    waiting_time = calculate_theoretical_waiting_time_minutes(headway)
    status = determine_overcrowding_status(
        route.passenger_demand, allocated_buses, total_capacity
    )
    additional_buses = max(0, ideal_buses - allocated_buses)

    return RouteAllocationResult(
        route_id=route.route_id,
        route_name=route.route_name or route.route_id,
        passenger_demand=round(route.passenger_demand, 2),
        cycle_time_minutes=round(route.cycle_time_minutes, 2),
        round_trip_distance_km=round(route.round_trip_distance_km, 2),
        bus_capacity=request.bus_capacity,
        available_fleet_count=request.available_buses,
        allocated_buses=allocated_buses,
        assigned_bus_ids=assigned_bus_ids,
        ideal_buses_required=ideal_buses,
        total_hourly_capacity=round(total_capacity, 2),
        target_service_capacity=round(target_capacity, 2),
        occupancy_percentage=(
            round(occupancy_pct, 2) if occupancy_pct is not None else None
        ),
        target_capacity_deficit=round(target_deficit, 2),
        physical_unmet_demand=round(physical_unmet, 2),
        headway_minutes=round(headway, 2) if headway is not None else None,
        estimated_waiting_time_minutes=(
            round(waiting_time, 2) if waiting_time is not None else None
        ),
        overcrowding_status=status,
        additional_buses_required=additional_buses,
    )


def allocate_buses(request: AllocateRequest) -> AllocateResponse:
    """Run the deterministic priority-based greedy allocation algorithm."""
    routes = request.routes
    allocated_counts: Dict[str, int] = {route.route_id: 0 for route in routes}
    remaining_buses = request.available_buses

    active_routes = [route for route in routes if route.passenger_demand > 0]

    # Phase 1: Initial minimum-service allocation ranked by one-bus pressure score.
    if remaining_buses > 0 and active_routes:
        prioritized_routes = sorted(
            active_routes,
            key=lambda r: (
                -(
                    r.passenger_demand
                    / calculate_one_bus_hourly_capacity(
                        request.bus_capacity, r.cycle_time_minutes
                    )
                ),
                r.route_id,
            ),
        )
        for route in prioritized_routes:
            if remaining_buses == 0:
                break
            allocated_counts[route.route_id] = 1
            remaining_buses -= 1

    # Phase 2: Iteratively assign remaining buses to the highest-load-factor route
    # that has not yet satisfied its target service capacity.
    while remaining_buses > 0 and active_routes:
        candidates: List[tuple[float, str]] = []
        for route in active_routes:
            count = allocated_counts[route.route_id]
            if count <= 0:
                continue
            current_capacity = calculate_total_hourly_capacity(
                count, request.bus_capacity, route.cycle_time_minutes
            )
            target_capacity = calculate_target_service_capacity(
                current_capacity, request.target_occupancy
            )
            if target_capacity + CAPACITY_TOLERANCE < route.passenger_demand:
                load_factor = route.passenger_demand / current_capacity
                candidates.append((-load_factor, route.route_id))

        if not candidates:
            break

        _, chosen_route_id = min(candidates)
        allocated_counts[chosen_route_id] += 1
        remaining_buses -= 1

    # Phase 3: Assign unique bus IDs from the available fleet pool.
    bus_pool = _build_bus_pool(request)
    cursor = 0
    route_results: List[RouteAllocationResult] = []
    unrounded_wait_times: List[float] = []
    unrounded_target_deficits: List[float] = []
    unrounded_physical_unmet: List[float] = []

    for route in routes:
        count = allocated_counts[route.route_id]
        assigned_ids = bus_pool[cursor : cursor + count]
        cursor += count

        result = _compute_route_result(route, count, assigned_ids, request)
        route_results.append(result)

        raw_cap = calculate_total_hourly_capacity(
            count, request.bus_capacity, route.cycle_time_minutes
        )
        raw_target_cap = calculate_target_service_capacity(
            raw_cap, request.target_occupancy
        )
        unrounded_target_deficits.append(
            calculate_target_capacity_deficit(route.passenger_demand, raw_target_cap)
        )
        unrounded_physical_unmet.append(
            calculate_physical_unmet_demand(route.passenger_demand, raw_cap)
        )
        raw_headway = calculate_headway_minutes(route.cycle_time_minutes, count)
        raw_wait = calculate_theoretical_waiting_time_minutes(raw_headway)
        if raw_wait is not None:
            unrounded_wait_times.append(raw_wait)

    unallocated_bus_ids = bus_pool[cursor:]
    total_allocated = sum(allocated_counts.values())
    avg_wait = (
        round(sum(unrounded_wait_times) / len(unrounded_wait_times), 2)
        if unrounded_wait_times
        else None
    )

    summary = NetworkSummary(
        total_passenger_demand=round(
            sum(route.passenger_demand for route in routes), 2
        ),
        total_available_buses=request.available_buses,
        total_allocated_buses=total_allocated,
        total_unallocated_buses=len(unallocated_bus_ids),
        unallocated_bus_ids=unallocated_bus_ids,
        active_routes_count=len(active_routes),
        overcrowded_routes_count=sum(
            1 for r in route_results if r.overcrowding_status == "Overcrowded"
        ),
        total_target_capacity_deficit=round(sum(unrounded_target_deficits), 2),
        total_physical_unmet_demand=round(sum(unrounded_physical_unmet), 2),
        average_waiting_time_minutes=avg_wait,
    )

    return AllocateResponse(
        target_occupancy=request.target_occupancy,
        bus_capacity=request.bus_capacity,
        routes=route_results,
        summary=summary,
    )
