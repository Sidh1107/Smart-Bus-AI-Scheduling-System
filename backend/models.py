"""Pydantic request, response, and domain schemas for SmartBus."""

import math
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, StrictInt, field_validator, model_validator

from data import DEFAULT_BUS_CAPACITY, DEFAULT_COST_PER_KM, DEFAULT_TARGET_OCCUPANCY

TimePeriod = Literal["morning", "afternoon", "evening"]
OvercrowdingStatus = Literal["Normal", "High Occupancy", "Overcrowded", "No Service"]


def _ensure_finite(value: float, field_name: str) -> float:
    """Reject NaN or infinite floating-point inputs."""
    if not math.isfinite(value):
        raise ValueError(f"{field_name} must be a finite number.")
    return value


class HealthResponse(BaseModel):
    """Health check response model."""

    status: str
    service: str
    version: str
    routes_count: int
    buses_count: int


class DemandByPeriod(BaseModel):
    """Hourly one-direction peak passenger demand across simulation periods."""

    morning: float = Field(..., ge=0, description="Morning demand (passengers/hour)")
    afternoon: float = Field(..., ge=0, description="Afternoon demand (passengers/hour)")
    evening: float = Field(..., ge=0, description="Evening demand (passengers/hour)")

    @field_validator("morning", "afternoon", "evening")
    @classmethod
    def validate_finite_demand(cls, v: float) -> float:
        return _ensure_finite(v, "demand")


class RouteRecord(BaseModel):
    """Full route definition including stops, distances, cycle time, and demand."""

    route_id: str = Field(..., min_length=1)
    route_name: str = Field(..., min_length=1)
    start_stop: str = Field(..., min_length=1)
    end_stop: str = Field(..., min_length=1)
    intermediate_stops: List[str] = Field(default_factory=list)
    all_stops: List[str] = Field(default_factory=list)
    one_way_distance_km: float = Field(..., ge=0)
    round_trip_distance_km: float = Field(..., ge=0)
    cycle_time_minutes: float = Field(..., gt=0)
    demand_by_period: DemandByPeriod

    @field_validator("one_way_distance_km", "round_trip_distance_km", "cycle_time_minutes")
    @classmethod
    def validate_finite_numbers(cls, v: float) -> float:
        return _ensure_finite(v, "route metric")


class RoutesResponse(BaseModel):
    """Response wrapper for GET /routes."""

    routes: List[RouteRecord]
    total_routes: int
    is_synthetic: bool = True


class BusRecord(BaseModel):
    """Bus fleet unit definition."""

    bus_id: str = Field(..., min_length=1)
    capacity: int = Field(..., gt=0)
    available: bool
    assigned_route: Optional[str] = None


class BusesResponse(BaseModel):
    """Response wrapper for GET /buses."""

    buses: List[BusRecord]
    total_buses: int
    available_buses: int
    default_capacity: int = DEFAULT_BUS_CAPACITY
    is_synthetic: bool = True


class RouteAllocationInput(BaseModel):
    """Validated per-route input passed to allocation and simulation endpoints."""

    route_id: str = Field(..., min_length=1, description="Unique route identifier")
    route_name: Optional[str] = Field(default=None, description="Optional route display name")
    passenger_demand: float = Field(..., ge=0, description="Demand in passengers/hour")
    cycle_time_minutes: float = Field(..., gt=0, description="Round-trip cycle time in minutes")
    round_trip_distance_km: float = Field(..., ge=0, description="Round-trip distance in km")

    @field_validator("route_id")
    @classmethod
    def validate_route_id(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("route_id cannot be blank.")
        return cleaned

    @field_validator("passenger_demand", "cycle_time_minutes", "round_trip_distance_km")
    @classmethod
    def validate_finite_fields(cls, v: float) -> float:
        return _ensure_finite(v, "route parameter")


class AllocateRequest(BaseModel):
    """Request body for POST /allocate."""

    available_buses: StrictInt = Field(
        default=10,
        ge=0,
        description="Total available buses in the fleet (non-negative integer)",
    )
    bus_capacity: StrictInt = Field(
        default=DEFAULT_BUS_CAPACITY,
        gt=0,
        description="Passenger capacity per bus (positive integer)",
    )
    target_occupancy: float = Field(
        default=DEFAULT_TARGET_OCCUPANCY,
        gt=0,
        le=1.0,
        description="Target load factor in (0, 1.0], e.g. 0.90 for 90%",
    )
    routes: List[RouteAllocationInput] = Field(..., min_length=1)
    cost_per_km: float = Field(
        default=DEFAULT_COST_PER_KM,
        ge=0,
        description="Simulated operating cost per km",
    )
    bus_ids: Optional[List[str]] = Field(
        default=None,
        description="Optional explicit inventory of unique available bus IDs",
    )

    @field_validator("target_occupancy", "cost_per_km")
    @classmethod
    def validate_finite_floats(cls, v: float) -> float:
        return _ensure_finite(v, "fleet parameter")

    @model_validator(mode="after")
    def validate_uniqueness_and_inventory(self) -> "AllocateRequest":
        seen_routes = set()
        for route in self.routes:
            if route.route_id in seen_routes:
                raise ValueError(f"Duplicate route_id detected: '{route.route_id}'.")
            seen_routes.add(route.route_id)

        if self.bus_ids is not None:
            cleaned_ids = [bid.strip() for bid in self.bus_ids]
            if any(not bid for bid in cleaned_ids):
                raise ValueError("bus_ids cannot contain empty or blank values.")
            if len(set(cleaned_ids)) != len(cleaned_ids):
                raise ValueError("bus_ids must not contain duplicate bus IDs.")
            if len(cleaned_ids) < self.available_buses:
                raise ValueError(
                    f"Provided bus_ids count ({len(cleaned_ids)}) is smaller than "
                    f"available_buses ({self.available_buses})."
                )
            self.bus_ids = cleaned_ids
        return self


class SimulateRequest(BaseModel):
    """Request body for POST /simulate."""

    time_period: TimePeriod = Field(default="morning")
    available_buses: StrictInt = Field(default=10, ge=0)
    bus_capacity: StrictInt = Field(default=DEFAULT_BUS_CAPACITY, gt=0)
    target_occupancy: float = Field(default=DEFAULT_TARGET_OCCUPANCY, gt=0, le=1.0)
    cost_per_km: float = Field(default=DEFAULT_COST_PER_KM, ge=0)
    demand_overrides: Dict[str, float] = Field(
        default_factory=dict,
        description="Optional mapping of route_id -> overridden demand (passengers/hour)",
    )
    routes: Optional[List[RouteAllocationInput]] = Field(
        default=None,
        description="Optional custom routes list overriding the default dataset",
    )
    bus_ids: Optional[List[str]] = Field(default=None)

    @field_validator("target_occupancy", "cost_per_km")
    @classmethod
    def validate_finite_sim_floats(cls, v: float) -> float:
        return _ensure_finite(v, "simulation parameter")

    @field_validator("demand_overrides")
    @classmethod
    def validate_demand_overrides(cls, overrides: Dict[str, float]) -> Dict[str, float]:
        for route_id, demand in overrides.items():
            if not route_id.strip():
                raise ValueError("demand_overrides keys cannot be blank.")
            _ensure_finite(demand, f"demand_overrides[{route_id}]")
            if demand < 0:
                raise ValueError(
                    f"Passenger demand for route '{route_id}' must be zero or positive."
                )
        return overrides

    @model_validator(mode="after")
    def validate_custom_routes_and_buses(self) -> "SimulateRequest":
        if self.routes is not None:
            if len(self.routes) == 0:
                raise ValueError("routes cannot be an empty list when provided.")
            seen = set()
            for r in self.routes:
                if r.route_id in seen:
                    raise ValueError(f"Duplicate route_id detected: '{r.route_id}'.")
                seen.add(r.route_id)

        if self.bus_ids is not None:
            cleaned_ids = [bid.strip() for bid in self.bus_ids]
            if any(not bid for bid in cleaned_ids):
                raise ValueError("bus_ids cannot contain empty or blank values.")
            if len(set(cleaned_ids)) != len(cleaned_ids):
                raise ValueError("bus_ids must not contain duplicate bus IDs.")
            if len(cleaned_ids) < self.available_buses:
                raise ValueError(
                    f"Provided bus_ids count ({len(cleaned_ids)}) is smaller than "
                    f"available_buses ({self.available_buses})."
                )
            self.bus_ids = cleaned_ids
        return self


class RouteAllocationResult(BaseModel):
    """Calculated allocation and transit performance metrics for a single route."""

    route_id: str
    route_name: str
    passenger_demand: float
    cycle_time_minutes: float
    round_trip_distance_km: float
    bus_capacity: int
    available_fleet_count: int
    allocated_buses: int
    assigned_bus_ids: List[str]
    ideal_buses_required: int
    total_hourly_capacity: float
    target_service_capacity: float
    occupancy_percentage: Optional[float] = None
    target_capacity_deficit: float
    physical_unmet_demand: float
    headway_minutes: Optional[float] = None
    estimated_waiting_time_minutes: Optional[float] = None
    overcrowding_status: OvercrowdingStatus
    additional_buses_required: int


class NetworkSummary(BaseModel):
    """Network-wide aggregated statistics for an allocation run."""

    total_passenger_demand: float
    total_available_buses: int
    total_allocated_buses: int
    total_unallocated_buses: int
    unallocated_bus_ids: List[str]
    active_routes_count: int
    overcrowded_routes_count: int
    total_target_capacity_deficit: float
    total_physical_unmet_demand: float
    average_waiting_time_minutes: Optional[float] = None


class AllocateResponse(BaseModel):
    """Response model for POST /allocate (populated in Part 3)."""

    algorithm_type: str = "deterministic_priority_greedy_heuristic"
    target_occupancy: float
    bus_capacity: int
    routes: List[RouteAllocationResult]
    summary: NetworkSummary


class TripRecommendation(BaseModel):
    """Hypothetical additional-service recommendation for an under-served route."""

    route_id: str
    route_name: str
    current_allocated_buses: int
    ideal_buses_required: int
    additional_buses_required: int
    additional_round_trips_per_hour: float
    additional_distance_km_per_hour: float
    estimated_operating_cost_per_hour: float
    current_hourly_capacity: float
    expected_hourly_capacity: float
    expected_target_capacity_deficit: float
    expected_physical_unmet_demand: float
    is_hypothetical: bool = True


class RecommendationSummary(BaseModel):
    """Aggregated hypothetical recommendation totals."""

    routes_needing_additional_service: int
    total_additional_buses_required: int
    total_additional_round_trips_per_hour: float
    total_additional_distance_km_per_hour: float
    cost_per_km: float
    total_estimated_operating_cost_per_hour: float
    note: str = (
        "Simulated hourly estimate for hypothetical additional buses beyond the current fleet."
    )


class SimulateResponse(BaseModel):
    """Response model for POST /simulate (populated in Part 4)."""

    time_period: TimePeriod
    allocation: AllocateResponse
    recommendations: List[TripRecommendation]
    recommendation_summary: RecommendationSummary
