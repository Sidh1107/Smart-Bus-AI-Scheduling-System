"""Cost-aware additional trip recommendations for SmartBus.

IMPORTANT DISTINCTION:
This module evaluates *hypothetical* additional buses beyond the currently
available fleet for routes that fail to meet their target service capacity.
Recommendations do NOT modify actual bus assignments and do NOT claim that
additional buses are currently available in the fleet.
"""

from typing import List, Tuple

from data import DEFAULT_COST_PER_KM
from models import (
    AllocateResponse,
    RecommendationSummary,
    TripRecommendation,
)
from services.analytics import (
    calculate_physical_unmet_demand,
    calculate_target_capacity_deficit,
    calculate_target_service_capacity,
    calculate_total_hourly_capacity,
    calculate_trips_per_hour,
)


def generate_recommendations(
    allocation: AllocateResponse,
    cost_per_km: float = DEFAULT_COST_PER_KM,
) -> Tuple[List[TripRecommendation], RecommendationSummary]:
    """Generate hypothetical additional-service recommendations and cost estimates."""
    if cost_per_km < 0:
        raise ValueError("cost_per_km must be zero or positive.")

    recommendations: List[TripRecommendation] = []
    raw_total_trips = 0.0
    raw_total_distance = 0.0
    raw_total_cost = 0.0
    total_additional_buses = 0

    for route in allocation.routes:
        additional_buses = max(0, route.ideal_buses_required - route.allocated_buses)
        if additional_buses == 0:
            continue

        trips_per_hour_per_bus = calculate_trips_per_hour(route.cycle_time_minutes)
        additional_trips = additional_buses * trips_per_hour_per_bus
        additional_distance = additional_trips * route.round_trip_distance_km
        estimated_cost = additional_distance * cost_per_km

        expected_buses = route.allocated_buses + additional_buses
        expected_capacity = calculate_total_hourly_capacity(
            expected_buses,
            allocation.bus_capacity,
            route.cycle_time_minutes,
        )
        expected_target_capacity = calculate_target_service_capacity(
            expected_capacity,
            allocation.target_occupancy,
        )
        expected_target_deficit = calculate_target_capacity_deficit(
            route.passenger_demand,
            expected_target_capacity,
        )
        expected_physical_unmet = calculate_physical_unmet_demand(
            route.passenger_demand,
            expected_capacity,
        )

        total_additional_buses += additional_buses
        raw_total_trips += additional_trips
        raw_total_distance += additional_distance
        raw_total_cost += estimated_cost

        recommendations.append(
            TripRecommendation(
                route_id=route.route_id,
                route_name=route.route_name,
                current_allocated_buses=route.allocated_buses,
                ideal_buses_required=route.ideal_buses_required,
                additional_buses_required=additional_buses,
                additional_round_trips_per_hour=round(additional_trips, 2),
                additional_distance_km_per_hour=round(additional_distance, 2),
                estimated_operating_cost_per_hour=round(estimated_cost, 2),
                current_hourly_capacity=route.total_hourly_capacity,
                expected_hourly_capacity=round(expected_capacity, 2),
                expected_target_capacity_deficit=round(expected_target_deficit, 2),
                expected_physical_unmet_demand=round(expected_physical_unmet, 2),
                is_hypothetical=True,
            )
        )

    summary = RecommendationSummary(
        routes_needing_additional_service=len(recommendations),
        total_additional_buses_required=total_additional_buses,
        total_additional_round_trips_per_hour=round(raw_total_trips, 2),
        total_additional_distance_km_per_hour=round(raw_total_distance, 2),
        cost_per_km=round(cost_per_km, 2),
        total_estimated_operating_cost_per_hour=round(raw_total_cost, 2),
    )
    return recommendations, summary
