# SmartBus – Demand-Aware Public Transport Route and Bus Scheduling System

**Problem Statement:** PS04 – Public Transport Route and Bus Scheduling (Transportation)

SmartBus is a demand-aware public transport scheduling prototype designed to allocate a limited fleet of buses across competing routes using a transparent, deterministic priority-based greedy algorithm, estimate theoretical passenger waiting times, detect overcrowded routes, and recommend cost-aware additional trips.

> **Disclaimer:** All route definitions, passenger demand numbers, bus counts, and operating cost assumptions in this repository are **synthetic illustrative data** created for hackathon demonstration purposes.

---

## Project Architecture

```text
Smart-Bus-AI-Scheduling-System/
├── backend/
│   ├── main.py                  # FastAPI application entry point and API routes
│   ├── data.py                  # Synthetic dataset (5 routes, 10 buses)
│   ├── models.py                # Pydantic request/response schemas
│   ├── requirements.txt         # Python dependencies
│   ├── services/
│   │   ├── __init__.py
│   │   ├── allocation.py        # Core priority-based greedy bus allocation engine
│   │   ├── analytics.py         # Capacity, occupancy, headway & wait-time formulas
│   │   └── recommendations.py   # Hypothetical additional-trip & cost engine
│   └── tests/
│       ├── test_allocation.py
│       ├── test_analytics.py
│       └── test_recommendations.py
├── frontend/                    # React + Vite + Tailwind CSS dashboard (requires Node.js)
├── .gitignore
└── README.md
```

---

## Team File Ownership (4–6 Members)

To avoid merge conflicts during the 8-hour hackathon:

- **Member 1 (Backend APIs & Data):** `backend/main.py`, `backend/data.py`, `backend/models.py`
- **Member 2 (Allocation Engine):** `backend/services/allocation.py`, `backend/tests/test_allocation.py`
- **Member 3 (Analytics & Recommendations):** `backend/services/analytics.py`, `backend/services/recommendations.py`, `backend/tests/test_analytics.py`, `backend/tests/test_recommendations.py`
- **Member 4 (Dashboard UI):** `frontend/src/pages/Dashboard.jsx`, `frontend/src/components/*`
- **Member 5 (Simulator & API Integration):** `frontend/src/pages/Allocation.jsx`, `frontend/src/services/api.js`
- **Member 6 (Integration, Testing & Pitch):** End-to-end verification, `README.md`, demo scenarios, presentation slides

---

## Setup & Running Locally

### 1. Backend (FastAPI + Python)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Verify backend health at: `http://127.0.0.1:8000/health` (or interactive API docs at `http://127.0.0.1:8000/docs`).

### 2. Frontend (React + Vite)

> Requires **Node.js (LTS)** and **npm**. On Windows PowerShell, if `npm` fails due to execution policy restrictions, use `npm.cmd` instead.

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
