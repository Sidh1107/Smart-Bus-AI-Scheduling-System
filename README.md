# SmartBus – Demand-Aware Public Transport Route and Bus Scheduling System

**Problem Statement:** PS04 – Public Transport Route and Bus Scheduling (Transportation)

SmartBus is a demand-aware public transport scheduling prototype that allocates a limited fleet of buses across competing routes using a transparent, deterministic priority-based greedy heuristic, estimates theoretical passenger waiting times, detects overcrowded routes, and recommends cost-aware additional trips.

> **Synthetic Data Disclaimer:** All routes, stops, passenger demands, fleet counts (`5` routes, `10` buses), and operating cost assumptions in this project are **illustrative synthetic data** created for hackathon demonstration purposes, not real-world transit agency telemetry.

---

## System Architecture

```mermaid
flowchart LR
    UI["React + Vite + Tailwind UI<br/>(Dashboard & Simulator)"] -->|Axios HTTP JSON| API["FastAPI Server<br/>(backend/main.py)"]
    API --> VAL["Pydantic Validation<br/>(backend/models.py)"]
    API --> DATA["Synthetic Dataset<br/>(backend/data.py)"]
    API --> ALLOC["Greedy Allocation Engine<br/>(services/allocation.py)"]
    ALLOC --> ANALYTICS["Transit Analytics Formulas<br/>(services/analytics.py)"]
    API --> REC["Cost & Trip Recommendations<br/>(services/recommendations.py)"]
    REC --> ANALYTICS
```

### Folder Structure

```text
Smart-Bus-AI-Scheduling-System/
├── backend/
│   ├── main.py                      # FastAPI endpoints (/health, /routes, /buses, /allocate, /simulate)
│   ├── data.py                      # Deterministic synthetic dataset (5 routes, 10 buses)
│   ├── models.py                    # Pydantic request/response schemas & Section 5.10 validation
│   ├── requirements.txt             # Python dependencies
│   ├── services/
│   │   ├── __init__.py
│   │   ├── allocation.py            # Priority-based greedy allocation & unique bus ID assignment
│   │   ├── analytics.py             # Capacity, ideal buses, occupancy, deficit, headway & wait time
│   │   └── recommendations.py       # Hypothetical additional-trip & cost estimation engine
│   └── tests/
│       ├── test_api_part2.py        # Endpoint & Pydantic validation tests
│       ├── test_analytics.py        # Formula & boundary unit tests
│       ├── test_allocation.py       # Greedy algorithm, tie-breaking & fleet invariant tests
│       ├── test_recommendations.py  # Cost scaling, immutability & /simulate tests
│       └── test_integration_part7.py# End-to-end CORS, parameter sweeps & invariant tests
├── frontend/
│   └── src/
│       ├── components/              # Navbar, StatCard, StatusBadge, RouteCard, RouteTable, Charts
│       ├── pages/                   # Dashboard.jsx & Allocation.jsx (Simulator + Comparison)
│       ├── services/api.js          # Centralized Axios client
│       └── App.jsx
├── docs/
│   └── PRESENTATION.md              # 5-slide outline, 3-minute demo script, backup data & judge Q&A
├── .gitignore
└── README.md
```

---

## Mathematical Model & Assumptions

1. **One-Direction Peak Demand:** Passenger demand $D$ (passengers/hour) represents hourly demand travelling in the modelled peak direction of a route during an independent scheduling period (`morning`, `afternoon`, or `evening`).
2. **Bus Service Capacity:** For cycle time $T$ (minutes), bus capacity $C$, and $B$ allocated buses:
   - $\text{One-Bus Hourly Capacity} = C \times \frac{60}{T}$
   - $\text{Total Hourly Capacity } (H) = B \times C \times \frac{60}{T}$
3. **Ideal Buses Required (at target occupancy $O \in (0, 1]$):**
   $$\text{Ideal Buses} = \left\lceil \frac{D \times T}{60 \times C \times O} \right\rceil$$
   *(Computed with exact `Decimal` division so integer boundaries never drift due to floating-point rounding.)*
4. **System Occupancy / Load Factor:** $\text{Occupancy \%} = (D / H) \times 100$ (`<80%` Normal, `80–100%` High Occupancy, `>100%` Overcrowded; when $B=0$ and $D>0$, marked `No Service` with no division by zero).
5. **Separated Deficit Metrics:**
   - **Target Capacity Deficit:** $\max(0, D - H \cdot O)$ — service-quality shortfall relative to target occupancy.
   - **Physical Unmet Demand:** $\max(0, D - H)$ — demand exceeding full theoretical hourly capacity.
6. **Headway & Theoretical Average Waiting Time:**
   - $\text{Headway} = T / B$
   - $\text{Theoretical Avg Waiting Time} = \text{Headway} / 2$ (assumes uniform arrivals and regular headways).

---

## Allocation Algorithm (Deterministic Priority-Based Greedy Heuristic)

> **Transparency Note:** SmartBus uses a **deterministic greedy heuristic**, not a global integer linear programming solver. It guarantees reproducible, explainable assignments in sub-millisecond runtime.

1. **Phase 1 (Minimum Service Priority):** Active routes ($D > 0$) are scored by one-bus pressure $D / (C \cdot \frac{60}{T})$. If the fleet covers all active routes, each receives `1` bus; otherwise, highest-pressure routes receive `1` bus first (deterministic tie-break by `route_id`). Zero-demand routes consume `0` buses.
2. **Phase 2 (Iterative Pressure Relief):** Remaining buses are assigned one by one to the active route with the highest current load factor ($D / H$) that has not yet reached its target service capacity ($H \cdot O \ge D$). Stops early if all active routes meet their target.
3. **Phase 3 (Unique Bus ID Assignment):** Assigns unique IDs (`BUS-01`..`BUS-10` or custom `bus_ids`) with zero duplication across routes and reports surplus buses as standby/unallocated.

---

## API Endpoints

- `GET /health` — Service status and loaded dataset counts
- `GET /routes` / `GET /routes/{route_id}` — Route stops, distances, cycle times, and period demands
- `GET /buses` — Fleet inventory (`?available_only=true` optional)
- `POST /allocate` — Run deterministic bus allocation for custom fleet and route inputs
- `POST /simulate` — Run period simulation (`morning`, `afternoon`, `evening`) with optional demand overrides and hypothetical cost-aware trip recommendations

---

## Setup, Run & Test Commands

### Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

Run all `51` backend unit and integration tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend (React + Vite)

> Requires **Node.js (LTS)** and **npm** (use `npm.cmd` in Windows PowerShell if script execution policy blocks `npm.ps1`).

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Lint and build production bundle:

```powershell
cd frontend
npm.cmd run lint
npm.cmd run build
```

---

## Presentation & Demo Kit

See [docs/PRESENTATION.md](docs/PRESENTATION.md) for:
- 5-slide presentation outline
- 3-minute live demonstration script
- Verified backup demonstration data (Afternoon Normal vs Morning High-Demand vs R1 Surge)
- Likely judge questions and answers
