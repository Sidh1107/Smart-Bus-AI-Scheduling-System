# SmartBus Pitch, Demo & Judge Defense Guide (PS04)

## 1. Five-Slide Presentation Outline

### Slide 1 — Problem & Motivation (PS04)
- **Title:** SmartBus: Demand-Aware Bus Scheduling for Fixed Fleets
- **Key Points:**
  - Urban transit demand varies sharply by route and time of day (Morning commute vs Afternoon vs Evening peak).
  - Static equal-bus allocation leaves high-demand corridors overcrowded while low-demand routes run underutilized.
  - **Goal:** Dynamically allocate a limited fleet (`10` buses across `5` routes), quantify waiting times & overcrowding, and evaluate cost vs service trade-offs.

### Slide 2 — Mathematical Model & Clear Definitions
- **Title:** Consistent Transit Math Without Hidden Assumptions
- **Key Points:**
  - **One-Direction Peak Model:** Demand $D$ = passengers/hr in the modelled peak direction; one round trip in cycle time $T$ supplies $C \times (60/T)$ capacity/hr.
  - **Ideal Buses:** $\lceil D \cdot T / (60 \cdot C \cdot O) \rceil$ at target occupancy $O = 90\%$.
  - **Two Distinct Shortfall Metrics:**
    - *Target Capacity Deficit* (service quality gap vs 90% target)
    - *Physical Unmet Demand* (passengers exceeding 100% capacity)
  - **Theoretical Waiting Time:** $\text{Headway} / 2 = (T / B) / 2$ under uniform arrivals.

### Slide 3 — Core Allocation Engine
- **Title:** Explainable Priority-Based Greedy Allocation
- **Key Points:**
  - Deterministic two-phase heuristic (not a black-box ML model or slow solver):
    1. Give minimum service (`1` bus) to active routes ranked by one-bus pressure $D / H_1$.
    2. Iteratively add buses to the route with the highest current load factor $D / H$ until all routes meet target occupancy or fleet runs out.
  - Enforces strict fleet conservation, zero-demand protection, and unique bus IDs (`BUS-01`..`BUS-10`).

### Slide 4 — Cost-Aware Recommendations & Scenario Comparison
- **Title:** Separating Reality from Hypothetical Expansion
- **Key Points:**
  - Identifies under-served routes (`ideal_buses > allocated_buses`) and calculates additional round trips/hr, distance/hr, and simulated operating cost/hr.
  - Strictly flags recommendations as **hypothetical** (never pretends unprocured buses exist in the current fleet).
  - Side-by-side comparison: *Baseline vs Current Demand-Aware vs Hypothetical +Extra Buses*.

### Slide 5 — Live Architecture, Testing & Takeaways
- **Title:** Full-Stack Prototype Built & Verified
- **Key Points:**
  - **Stack:** FastAPI + Pydantic backend (single source of truth) + React + Vite + Tailwind + Recharts frontend.
  - **Verified:** `51` automated pytest unit & integration tests + `oxlint` + Vite production build.
  - **Offline-Ready:** Runs 100% locally with zero external API dependencies.

---

## 2. Three-Minute Live Demonstration Script

1. **0:00–0:30 (Dashboard Overview):** Open `http://127.0.0.1:5173`. Point out the **5 synthetic routes**, **10 buses**, and the **API Live** badge (all data served from FastAPI).
2. **0:30–0:55 (Afternoon Normal Baseline):** Click **Afternoon**. Show total demand `370` pax/hr, **9 / 10 buses allocated** (`BUS-10` stays on standby), **0 overcrowded routes**, and `14.0 min` theoretical average wait time. Explain that the algorithm stopped early because all routes met the `90%` target.
3. **0:55–1:25 (Morning Peak Pressure):** Click **Morning Peak**. Show total demand `554` pax/hr, **10 / 10 buses deployed**, **4 overcrowded routes**, `121.33 pax/hr` physical unmet demand, and `13.75 min` avg wait. Highlight `R1` (`180` pax/hr, `3` buses `BUS-01..BUS-03`, `150%` occupancy, `10 min` avg wait).
4. **1:25–2:00 (Interactive Surge Simulation):** Switch to **Allocation Simulator**, click **Demo Surge (R1 = 300)** (or type `300` in `R1` and click **Run Allocation**). Point out how FastAPI immediately reallocates `R1` from **3 → 4 buses** (`BUS-01..BUS-04`, wait time drops from `10.0` to `7.5 min`), pulling `1` bus from `R3` (`3 → 2` buses) because `R1` has higher load pressure.
5. **2:00–2:35 (Overcrowding, Unmet Demand & Hypothetical Cost):** Scroll to the **Overcrowding Alert** (`233.33` physical unmet pax/hr vs `272.4` target deficit) and **Hypothetical Additional-Trip Recommendations** (`+9` extra buses needed, `+9.43` trips/hr, `+214.5` km/hr, `7507.5 /hr` simulated operating cost at `35/km`).
6. **2:35–3:00 (Trade-Off Comparison):** Show the **Scenario Trade-Off Comparison** table & bar chart: moving from the current 10-bus fleet to the hypothetical `19`-bus expansion eliminates physical unmet demand (`233.33 → 0.0`) at an explicit simulated hourly cost (`7507.5 /hr`), clearly distinguishing current fleet reality from future fleet procurement.

---

## 3. Verified Backup Demonstration Data (Offline Reference)

All figures below were generated directly by `POST /simulate` (`C=40`, `O=0.90`, `cost_per_km=35.0`, `available_buses=10`):

### Scenario A: Normal Demand (`afternoon`)
- **Network Summary:** `370.0` total demand · `9 / 10` buses allocated (`BUS-10` unallocated) · `0` overcrowded · `0.0` physical unmet · `0.0` target deficit · `14.0 min` avg wait · `0` extra buses needed (`0.0 /hr` extra cost).
- **Route Breakdown:**
  - `R1`: `70` pax/hr → `2` buses (`BUS-01, BUS-02`), ideal `2`, `87.5%` occ, `15.0m` wait, `High Occupancy`
  - `R2`: `90` pax/hr → `2` buses (`BUS-03, BUS-04`), ideal `2`, `84.38%` occ, `11.25m` wait, `High Occupancy`
  - `R3`: `55` pax/hr → `2` buses (`BUS-05, BUS-06`), ideal `2`, `85.94%` occ, `18.75m` wait, `High Occupancy`
  - `R4`: `105` pax/hr → `2` buses (`BUS-07, BUS-08`), ideal `2`, `87.5%` occ, `10.0m` wait, `High Occupancy`
  - `R5`: `50` pax/hr → `1` bus (`BUS-09`), ideal `1`, `62.5%` occ, `15.0m` wait, `Normal`

### Scenario B: High-Demand Morning Peak (`morning`)
- **Network Summary:** `554.0` total demand · `10 / 10` buses allocated · `4` overcrowded · `121.33` physical unmet · `159.6` target deficit · `13.75 min` avg wait · `+5` hypothetical extra buses (`+118.5 km/hr`, `4147.5 /hr` simulated cost).
- **Route Breakdown:**
  - `R1`: `180` pax/hr → `3` buses (`BUS-01..BUS-03`), ideal `5`, `150.0%` occ, `10.0m` wait, `60.0` unmet, `Overcrowded`
  - `R2`: `144` pax/hr → `2` buses (`BUS-04, BUS-05`), ideal `3`, `135.0%` occ, `11.25m` wait, `37.33` unmet, `Overcrowded`
  - `R3`: `100` pax/hr → `3` buses (`BUS-06..BUS-08`), ideal `4`, `104.17%` occ, `12.5m` wait, `4.0` unmet, `Overcrowded`
  - `R4`: `80` pax/hr → `1` bus (`BUS-09`), ideal `2`, `133.33%` occ, `20.0m` wait, `20.0` unmet, `Overcrowded`
  - `R5`: `50` pax/hr → `1` bus (`BUS-10`), ideal `1`, `62.5%` occ, `15.0m` wait, `0.0` unmet, `Normal`

### Scenario C: Morning Surge (`R1 = 300`)
- **Network Summary:** `674.0` total demand · `10 / 10` buses allocated · `4` overcrowded · `233.33` physical unmet · `272.4` target deficit · `14.5 min` avg wait · `+9` hypothetical extra buses (`+214.5 km/hr`, `7507.5 /hr` simulated cost).
- **Shift vs Morning Baseline:** `R1` increases `3 → 4` buses (`BUS-01..BUS-04`, `187.5%` occ, `7.5m` wait); `R3` drops `3 → 2` buses (`BUS-07, BUS-08`).

---

## 4. Likely Judge Questions & Technical Answers

1. **Q: Why use a greedy heuristic instead of Integer Linear Programming (ILP) or Machine Learning?**
   - **A:** With 5 routes and 10 buses, a transparent greedy load-factor heuristic is deterministic, runs in microseconds with zero black-box weights or external solvers, and lets transit operators trace *why* each bus was assigned to a specific route. We explicitly document it as a heuristic, not a global optimizer.
2. **Q: Why did you separate Target Capacity Deficit from Physical Unmet Demand?**
   - **A:** At 90% target occupancy, a route at 95% load is uncomfortable (has a *target capacity deficit*) even though every passenger still physically fits on the bus (`0` *physical unmet demand*). Mixing them overstates stranded passengers.
3. **Q: Are your waiting times real-world predictions?**
   - **A:** No. `Headway / 2` is a classical *theoretical average waiting time* assuming uniform passenger arrivals and evenly spaced buses without traffic bunching. We label it explicitly as theoretical across both the UI and API.
4. **Q: How do you avoid mixing one-way demand with two-way capacity?**
   - **A:** Demand is strictly defined as passengers/hour in the modelled peak direction. Each bus completes one full round trip in `T` minutes, supplying one busload (`C`) in that peak direction per `T` minutes, so hourly capacity is $B \times C \times (60/T)$.
5. **Q: What happens when you have fewer buses than active routes (or 0 buses)?**
   - **A:** Phase 1 ranks active routes by one-bus pressure ($D / H_1$) and gives 1 bus to the highest-pressure routes first. Unserved routes with positive demand are marked `"No Service"` with `null` occupancy/headway/wait time—never dividing by zero.
