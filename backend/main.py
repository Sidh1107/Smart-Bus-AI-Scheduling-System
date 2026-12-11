"""FastAPI entry point for SmartBus – Demand-Aware Bus Scheduling System."""

from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from data import DEFAULT_BUS_CAPACITY, get_buses, get_route_by_id, get_routes
from models import (
    AllocateRequest,
    AllocateResponse,
    BusRecord,
    BusesResponse,
    HealthResponse,
    RouteRecord,
    RoutesResponse,
)
from services.allocation import allocate_buses

app = FastAPI(
    title="SmartBus API",
    description="Demand-Aware Public Transport Route and Bus Scheduling System (PS04)",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return readable validation messages alongside standard FastAPI detail."""
    messages = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
        msg = err.get("msg", "Invalid input")
        messages.append(f"{loc}: {msg}" if loc else msg)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "message": " | ".join(messages),
            "detail": exc.errors(),
        },
    )


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    """Return service status and loaded dataset counts."""
    routes = get_routes()
    buses = get_buses()
    return HealthResponse(
        status="ok",
        service="SmartBus Backend",
        version="0.2.0",
        routes_count=len(routes),
        buses_count=len(buses),
    )


@app.get("/routes", response_model=RoutesResponse, tags=["Routes"])
def list_routes() -> RoutesResponse:
    """Return all configured synthetic routes, stops, distances, and cycle times."""
    raw_routes = get_routes()
    routes = [RouteRecord(**route) for route in raw_routes]
    return RoutesResponse(
        routes=routes,
        total_routes=len(routes),
        is_synthetic=True,
    )


@app.get("/routes/{route_id}", response_model=RouteRecord, tags=["Routes"])
def get_route(route_id: str) -> RouteRecord:
    """Return a single route by ID (e.g., R1)."""
    route = get_route_by_id(route_id)
    if route is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Route '{route_id}' was not found.",
        )
    return RouteRecord(**route)


@app.get("/buses", response_model=BusesResponse, tags=["Buses"])
def list_buses(
    available_only: bool = Query(
        default=False,
        description="When true, return only buses marked available.",
    ),
) -> BusesResponse:
    """Return fleet inventory and availability status."""
    all_buses = get_buses(available_only=False)
    filtered = get_buses(available_only=available_only)
    bus_records = [BusRecord(**bus) for bus in filtered]
    available_count = sum(1 for bus in all_buses if bus["available"])
    return BusesResponse(
        buses=bus_records,
        total_buses=len(all_buses),
        available_buses=available_count,
        default_capacity=DEFAULT_BUS_CAPACITY,
        is_synthetic=True,
    )


@app.post("/allocate", response_model=AllocateResponse, tags=["Allocation"])
def run_allocation(payload: AllocateRequest) -> AllocateResponse:
    """Allocate available buses across routes using the priority-based greedy heuristic."""
    enriched_routes = []
    for route in payload.routes:
        if not route.route_name:
            known = get_route_by_id(route.route_id)
            if known:
                route = route.model_copy(update={"route_name": known["route_name"]})
        enriched_routes.append(route)

    normalized_request = payload.model_copy(update={"routes": enriched_routes})
    return allocate_buses(normalized_request)
