import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Bus,
  CheckCircle2,
  Coins,
  Flame,
  Info,
  Play,
  RotateCcw,
  SlidersHorizontal,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import RouteTable from '../components/RouteTable';
import StatCard from '../components/StatCard';
import {
  extractApiErrorMessage,
  fetchRoutes,
  runAllocation,
  runSimulation,
} from '../services/api';

const PERIOD_OPTIONS = [
  { id: 'morning', label: 'Morning Peak' },
  { id: 'afternoon', label: 'Afternoon' },
  { id: 'evening', label: 'Evening Peak' },
];

function buildDemandMap(routesMeta, period) {
  const map = {};
  for (const r of routesMeta) {
    map[r.route_id] = String(r.demand_by_period?.[period] ?? 0);
  }
  return map;
}

export default function Allocation() {
  const [routesMeta, setRoutesMeta] = useState([]);
  const [timePeriod, setTimePeriod] = useState('morning');
  const [availableBuses, setAvailableBuses] = useState('10');
  const [busCapacity, setBusCapacity] = useState('40');
  const [targetOccupancyPct, setTargetOccupancyPct] = useState('90');
  const [costPerKm, setCostPerKm] = useState('35');
  const [demandInputs, setDemandInputs] = useState({});

  const [baselineSim, setBaselineSim] = useState(null);
  const [currentSim, setCurrentSim] = useState(null);
  const [expandedAlloc, setExpandedAlloc] = useState(null);

  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  async function executeSimulation({
    period,
    fleetCount,
    capacity,
    occupancyRatio,
    costRate,
    overrides,
    metaList,
    updateBaseline = false,
  }) {
    const simRes = await runSimulation({
      time_period: period,
      available_buses: fleetCount,
      bus_capacity: capacity,
      target_occupancy: occupancyRatio,
      cost_per_km: costRate,
      demand_overrides: overrides,
    });

    const addBuses = simRes.recommendation_summary?.total_additional_buses_required || 0;
    let expanded = null;
    if (addBuses > 0 && metaList.length > 0) {
      const routeInputs = metaList.map((r) => ({
        route_id: r.route_id,
        route_name: r.route_name,
        passenger_demand: overrides[r.route_id] ?? r.demand_by_period?.[period] ?? 0,
        cycle_time_minutes: r.cycle_time_minutes,
        round_trip_distance_km: r.round_trip_distance_km,
      }));
      expanded = await runAllocation({
        available_buses: fleetCount + addBuses,
        bus_capacity: capacity,
        target_occupancy: occupancyRatio,
        cost_per_km: costRate,
        routes: routeInputs,
      });
    }

    if (updateBaseline) {
      setBaselineSim(simRes);
    }
    setCurrentSim(simRes);
    setExpandedAlloc(expanded);
    return simRes;
  }

  useEffect(() => {
    let cancelled = false;

    async function init() {
      try {
        const routesRes = await fetchRoutes();
        const list = routesRes.routes || [];
        const initialDemands = buildDemandMap(list, 'morning');
        const numericOverrides = {};
        for (const r of list) {
          numericOverrides[r.route_id] = r.demand_by_period?.morning ?? 0;
        }
        const simRes = await runSimulation({
          time_period: 'morning',
          available_buses: 10,
          bus_capacity: 40,
          target_occupancy: 0.9,
          cost_per_km: 35,
          demand_overrides: numericOverrides,
        });

        const addBuses = simRes.recommendation_summary?.total_additional_buses_required || 0;
        let expanded = null;
        if (addBuses > 0 && list.length > 0) {
          expanded = await runAllocation({
            available_buses: 10 + addBuses,
            bus_capacity: 40,
            target_occupancy: 0.9,
            cost_per_km: 35,
            routes: list.map((r) => ({
              route_id: r.route_id,
              route_name: r.route_name,
              passenger_demand: numericOverrides[r.route_id],
              cycle_time_minutes: r.cycle_time_minutes,
              round_trip_distance_km: r.round_trip_distance_km,
            })),
          });
        }

        if (cancelled) return;
        setRoutesMeta(list);
        setDemandInputs(initialDemands);
        setBaselineSim(simRes);
        setCurrentSim(simRes);
        setExpandedAlloc(expanded);
      } catch (err) {
        if (cancelled) return;
        setError(extractApiErrorMessage(err, 'Failed to initialize Allocation Simulator.'));
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    init();
    return () => {
      cancelled = true;
    };
  }, []);

  function validateInputs(customDemands = demandInputs) {
    if (String(availableBuses).trim() === '') {
      return 'Available fleet cannot be empty.';
    }
    const fleet = Number(availableBuses);
    if (!Number.isInteger(fleet) || fleet < 0) {
      return 'Available fleet must be a whole number (0 or greater).';
    }
    if (String(busCapacity).trim() === '') {
      return 'Bus capacity cannot be empty.';
    }
    const cap = Number(busCapacity);
    if (!Number.isInteger(cap) || cap <= 0) {
      return 'Bus capacity must be a positive whole number.';
    }
    if (String(targetOccupancyPct).trim() === '') {
      return 'Target occupancy cannot be empty.';
    }
    const occPct = Number(targetOccupancyPct);
    if (!Number.isFinite(occPct) || occPct <= 0 || occPct > 100) {
      return 'Target occupancy must be greater than 0% and at most 100%.';
    }
    if (String(costPerKm).trim() === '') {
      return 'Cost per kilometre cannot be empty.';
    }
    const rate = Number(costPerKm);
    if (!Number.isFinite(rate) || rate < 0) {
      return 'Cost per kilometre must be zero or positive.';
    }
    const overrides = {};
    for (const r of routesMeta) {
      const rawDemand = customDemands[r.route_id];
      if (rawDemand === undefined || String(rawDemand).trim() === '') {
        return `Demand for ${r.route_id} cannot be empty.`;
      }
      const val = Number(rawDemand);
      if (!Number.isFinite(val) || val < 0) {
        return `Demand for ${r.route_id} must be zero or positive.`;
      }
      overrides[r.route_id] = val;
    }
    return { fleet, cap, occRatio: occPct / 100, rate, overrides };
  }

  async function handleRunSimulation(e) {
    if (e) e.preventDefault();
    setError('');
    setSuccessMsg('');

    const validated = validateInputs();
    if (typeof validated === 'string') {
      setError(validated);
      return;
    }

    setRunning(true);
    try {
      await executeSimulation({
        period: timePeriod,
        fleetCount: validated.fleet,
        capacity: validated.cap,
        occupancyRatio: validated.occRatio,
        costRate: validated.rate,
        overrides: validated.overrides,
        metaList: routesMeta,
        updateBaseline: false,
      });
      setSuccessMsg(
        `Allocation recalculated by FastAPI for ${timePeriod} (${validated.fleet} buses, ${validated.cap} capacity, ${Math.round(validated.occRatio * 100)}% target).`,
      );
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Simulation failed on backend.'));
    } finally {
      setRunning(false);
    }
  }

  async function handlePeriodSwitch(nextPeriod) {
    setTimePeriod(nextPeriod);
    setError('');
    setSuccessMsg('');
    const nextDemands = buildDemandMap(routesMeta, nextPeriod);
    setDemandInputs(nextDemands);

    const overrides = {};
    for (const r of routesMeta) {
      overrides[r.route_id] = r.demand_by_period?.[nextPeriod] ?? 0;
    }

    setRunning(true);
    try {
      await executeSimulation({
        period: nextPeriod,
        fleetCount: 10,
        capacity: 40,
        occupancyRatio: 0.9,
        costRate:
          String(costPerKm).trim() !== '' && Number(costPerKm) >= 0 ? Number(costPerKm) : 35,
        overrides,
        metaList: routesMeta,
        updateBaseline: true,
      });
      setAvailableBuses('10');
      setBusCapacity('40');
      setTargetOccupancyPct('90');
      setSuccessMsg(`Loaded ${nextPeriod} default demand scenario and reset baseline.`);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to load selected period.'));
    } finally {
      setRunning(false);
    }
  }

  async function handleSurgePreset() {
    if (routesMeta.length === 0) return;
    const surged = { ...demandInputs, R1: '300' };
    setDemandInputs(surged);
    setError('');
    setSuccessMsg('');

    const validated = validateInputs(surged);
    if (typeof validated === 'string') {
      setError(validated);
      return;
    }

    setRunning(true);
    try {
      await executeSimulation({
        period: timePeriod,
        fleetCount: validated.fleet,
        capacity: validated.cap,
        occupancyRatio: validated.occRatio,
        costRate: validated.rate,
        overrides: validated.overrides,
        metaList: routesMeta,
        updateBaseline: false,
      });
      setSuccessMsg('Simulated High-Demand Surge on R1 (300 pax/hr). Compare results below!');
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to run surge preset.'));
    } finally {
      setRunning(false);
    }
  }

  const alloc = currentSim?.allocation;
  const summary = alloc?.summary;
  const recommendations = currentSim?.recommendations || [];
  const recSummary = currentSim?.recommendation_summary;

  const overcrowdedOrUnserved = (alloc?.routes || []).filter(
    (r) => r.overcrowding_status === 'Overcrowded' || r.overcrowding_status === 'No Service',
  );

  const comparisonRows = [];
  if (baselineSim?.allocation?.summary) {
    const bSum = baselineSim.allocation.summary;
    comparisonRows.push({
      scenario: `Default ${baselineSim.time_period} Baseline`,
      busesUsed: bSum.total_allocated_buses,
      avgWait: bSum.average_waiting_time_minutes,
      overcrowded: bSum.overcrowded_routes_count,
      physicalUnmet: bSum.total_physical_unmet_demand,
      targetDeficit: bSum.total_target_capacity_deficit,
      extraCost: 0,
    });
  }
  if (summary) {
    comparisonRows.push({
      scenario: 'Current Demand-Aware Fleet',
      busesUsed: summary.total_allocated_buses,
      avgWait: summary.average_waiting_time_minutes,
      overcrowded: summary.overcrowded_routes_count,
      physicalUnmet: summary.total_physical_unmet_demand,
      targetDeficit: summary.total_target_capacity_deficit,
      extraCost: 0,
    });
  }
  if (expandedAlloc?.summary && recSummary) {
    const eSum = expandedAlloc.summary;
    comparisonRows.push({
      scenario: 'Hypothetical +Additional Buses',
      busesUsed: eSum.total_allocated_buses,
      avgWait: eSum.average_waiting_time_minutes,
      overcrowded: eSum.overcrowded_routes_count,
      physicalUnmet: eSum.total_physical_unmet_demand,
      targetDeficit: eSum.total_target_capacity_deficit,
      extraCost: recSummary.total_estimated_operating_cost_per_hour,
    });
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            Interactive Allocation Simulator
          </h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Adjust passenger demand, fleet size, bus capacity, target occupancy, and cost assumptions
            to recalculate schedules via FastAPI.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleSurgePreset}
            disabled={loading || running}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs sm:text-sm font-medium bg-amber-50 text-amber-800 border border-amber-200 hover:bg-amber-100 disabled:opacity-50 cursor-pointer"
          >
            <Flame className="w-4 h-4 text-amber-600" />
            <span>Demo Surge (R1 = 300)</span>
          </button>

          <button
            type="button"
            onClick={() => handlePeriodSwitch(timePeriod)}
            disabled={loading || running}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs sm:text-sm font-medium bg-white text-slate-700 border border-slate-200 hover:bg-slate-50 disabled:opacity-50 cursor-pointer"
          >
            <RotateCcw className="w-4 h-4" />
            <span>Reset Defaults</span>
          </button>
        </div>
      </div>

      {/* Simulation Controls Form */}
      <form
        onSubmit={handleRunSimulation}
        className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-6"
      >
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 pb-4 border-b border-slate-100">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="w-5 h-5 text-blue-600" />
            <h2 className="text-base font-semibold text-slate-900">Scenario & Fleet Controls</h2>
          </div>

          <div className="inline-flex rounded-xl bg-slate-100 p-1 self-start">
            {PERIOD_OPTIONS.map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => handlePeriodSwitch(opt.id)}
                disabled={loading || running}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors cursor-pointer ${
                  timePeriod === opt.id
                    ? 'bg-white text-blue-700 shadow-2xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {/* Fleet & Policy Inputs */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <label className="block space-y-1">
            <span className="text-xs font-semibold text-slate-700">Available Fleet (buses)</span>
            <input
              type="number"
              min="0"
              step="1"
              value={availableBuses}
              onChange={(e) => setAvailableBuses(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </label>

          <label className="block space-y-1">
            <span className="text-xs font-semibold text-slate-700">Bus Capacity (pax/bus)</span>
            <input
              type="number"
              min="1"
              step="1"
              value={busCapacity}
              onChange={(e) => setBusCapacity(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </label>

          <label className="block space-y-1">
            <span className="text-xs font-semibold text-slate-700">
              Target Occupancy (1–100%)
            </span>
            <input
              type="number"
              min="1"
              max="100"
              step="1"
              value={targetOccupancyPct}
              onChange={(e) => setTargetOccupancyPct(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </label>

          <label className="block space-y-1">
            <span className="text-xs font-semibold text-slate-700">
              Assumed Cost per km (simulated)
            </span>
            <input
              type="number"
              min="0"
              step="0.5"
              value={costPerKm}
              onChange={(e) => setCostPerKm(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </label>
        </div>

        {/* Editable Route Demands */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Route Passenger Demand (passengers / hour in peak direction)
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-3">
            {routesMeta.map((route) => {
              const val = demandInputs[route.route_id] ?? '0';
              return (
                <div
                  key={route.route_id}
                  className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 space-y-2"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-blue-600">{route.route_id}</span>
                      <span className="text-[11px] text-slate-500">
                        {route.cycle_time_minutes}m · {route.round_trip_distance_km}km
                      </span>
                    </div>
                    <p className="text-xs font-medium text-slate-800 truncate" title={route.route_name}>
                      {route.route_name}
                    </p>
                  </div>

                  <input
                    type="number"
                    min="0"
                    step="1"
                    aria-label={`${route.route_id} demand`}
                    value={val}
                    onChange={(e) =>
                      setDemandInputs((prev) => ({
                        ...prev,
                        [route.route_id]: e.target.value,
                      }))
                    }
                    className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />

                  <input
                    type="range"
                    min="0"
                    max="400"
                    step="5"
                    aria-label={`${route.route_id} demand slider`}
                    value={Math.min(400, Math.max(0, Number(val) || 0))}
                    onChange={(e) =>
                      setDemandInputs((prev) => ({
                        ...prev,
                        [route.route_id]: e.target.value,
                      }))
                    }
                    className="w-full accent-blue-600 cursor-pointer"
                  />
                </div>
              );
            })}
          </div>
        </div>

        {/* Submit & Feedback */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pt-2">
          <div className="text-xs text-slate-500">
            Calculations run live on FastAPI using the deterministic priority-based greedy heuristic.
          </div>
          <button
            type="submit"
            disabled={loading || running}
            className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-blue-600 text-white text-sm font-semibold hover:bg-blue-700 disabled:opacity-50 shadow-xs cursor-pointer"
          >
            <Play className="w-4 h-4" />
            <span>{running ? 'Running Allocation...' : 'Run Allocation'}</span>
          </button>
        </div>
      </form>

      {/* Error & Success Messages */}
      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 p-4 flex items-center gap-3 text-sm text-rose-800">
          <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {successMsg && !error && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 flex items-center gap-2.5 text-sm text-emerald-800">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Results Section */}
      {loading && !currentSim ? (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
          Loading initial simulation from backend...
        </div>
      ) : (
        summary && (
          <>
            {/* Overcrowding / Unserved Alert */}
            {overcrowdedOrUnserved.length > 0 && (
              <div className="rounded-xl bg-rose-50 border border-rose-200 p-4 space-y-1.5 text-sm text-rose-900">
                <div className="flex items-center gap-2 font-semibold">
                  <AlertTriangle className="w-4 h-4 text-rose-600" />
                  <span>
                    Capacity Pressure Alert: {overcrowdedOrUnserved.length} route(s) overcrowded or
                    unserved
                  </span>
                </div>
                <p className="text-xs text-rose-800">
                  Affected routes:{' '}
                  {overcrowdedOrUnserved
                    .map(
                      (r) =>
                        `${r.route_id} (${r.overcrowding_status}, ${r.physical_unmet_demand} physical unmet pax/hr)`,
                    )
                    .join(' · ')}
                </p>
              </div>
            )}

            {/* KPI Summary Row */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard
                title="Allocated / Fleet"
                value={`${summary.total_allocated_buses} / ${summary.total_available_buses}`}
                subtitle={
                  summary.unallocated_bus_ids.length > 0
                    ? `Standby: ${summary.unallocated_bus_ids.join(', ')}`
                    : 'Full fleet deployed'
                }
                icon={Bus}
                tone="blue"
              />
              <StatCard
                title="Physical Unmet Demand"
                value={`${summary.total_physical_unmet_demand} pax/hr`}
                subtitle={`Target deficit: ${summary.total_target_capacity_deficit} pax/hr`}
                icon={AlertTriangle}
                tone={summary.total_physical_unmet_demand > 0 ? 'rose' : 'emerald'}
              />
              <StatCard
                title="Avg Theoretical Wait"
                value={
                  summary.average_waiting_time_minutes !== null
                    ? `${summary.average_waiting_time_minutes} min`
                    : 'N/A'
                }
                subtitle="Mean of Headway / 2 across active routes"
                icon={TrendingUp}
                tone="amber"
              />
              <StatCard
                title="Extra Buses Needed"
                value={recSummary?.total_additional_buses_required ?? 0}
                subtitle={`Hypothetical cost: ${recSummary?.total_estimated_operating_cost_per_hour ?? 0} /hr`}
                icon={Coins}
                tone={recSummary?.total_additional_buses_required > 0 ? 'amber' : 'emerald'}
              />
            </div>

            {/* Route Allocation Table (Actual Fleet) */}
            <RouteTable routes={alloc.routes} />

            {/* Cost-Aware Additional Trip Recommendations */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold text-slate-900">
                    Hypothetical Additional-Trip Recommendations
                  </h2>
                  <p className="text-xs text-slate-500">
                    These are simulated hourly estimates assuming extra buses were procured beyond
                    the current {summary.total_available_buses}-bus fleet.
                  </p>
                </div>
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200 self-start">
                  Hypothetical · Not Current Fleet
                </span>
              </div>

              {recommendations.length === 0 ? (
                <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-4 text-sm text-emerald-800 flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                  <span>
                    All active routes satisfy the configured target occupancy threshold. No
                    additional trips are required.
                  </span>
                </div>
              ) : (
                <>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse text-sm">
                      <thead>
                        <tr className="bg-slate-50 border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                          <th className="py-2.5 px-3 font-semibold">Route</th>
                          <th className="py-2.5 px-3 font-semibold text-right">
                            Current → Ideal
                          </th>
                          <th className="py-2.5 px-3 font-semibold text-right">
                            +Extra Buses
                          </th>
                          <th className="py-2.5 px-3 font-semibold text-right">
                            +Trips / hr
                          </th>
                          <th className="py-2.5 px-3 font-semibold text-right">
                            +Distance (km/hr)
                          </th>
                          <th className="py-2.5 px-3 font-semibold text-right">
                            Sim. Cost / hr
                          </th>
                          <th className="py-2.5 px-3 font-semibold text-right">
                            Capacity Improvement
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {recommendations.map((rec) => (
                          <tr key={rec.route_id} className="hover:bg-slate-50/70">
                            <td className="py-2.5 px-3 font-medium text-slate-900">
                              {rec.route_id} — {rec.route_name}
                            </td>
                            <td className="py-2.5 px-3 text-right tabular-nums text-slate-700">
                              {rec.current_allocated_buses} → {rec.ideal_buses_required}
                            </td>
                            <td className="py-2.5 px-3 text-right font-semibold text-amber-700 tabular-nums">
                              +{rec.additional_buses_required}
                            </td>
                            <td className="py-2.5 px-3 text-right tabular-nums text-slate-700">
                              +{rec.additional_round_trips_per_hour}
                            </td>
                            <td className="py-2.5 px-3 text-right tabular-nums text-slate-700">
                              +{rec.additional_distance_km_per_hour}
                            </td>
                            <td className="py-2.5 px-3 text-right font-semibold text-slate-900 tabular-nums">
                              {rec.estimated_operating_cost_per_hour}
                            </td>
                            <td className="py-2.5 px-3 text-right tabular-nums text-emerald-700 font-medium">
                              {rec.current_hourly_capacity} → {rec.expected_hourly_capacity} pax/hr
                              <span className="block text-[11px] text-slate-500 font-normal">
                                Expected unmet: {rec.expected_physical_unmet_demand}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <div className="rounded-xl bg-slate-50 border border-slate-200 px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-700">
                    <div>
                      <strong>Total Hypothetical Expansion:</strong> +
                      {recSummary.total_additional_buses_required} buses · +
                      {recSummary.total_additional_round_trips_per_hour} trips/hr · +
                      {recSummary.total_additional_distance_km_per_hour} km/hr
                    </div>
                    <div className="font-semibold text-slate-900">
                      Simulated Operating Cost: {recSummary.total_estimated_operating_cost_per_hour}{' '}
                      / hr (@ {recSummary.cost_per_km} per km)
                    </div>
                  </div>
                </>
              )}
            </div>

            {/* Interactive Before-and-After Scenario Comparison */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-5">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold text-slate-900">
                    Scenario Trade-Off Comparison (Service vs Cost)
                  </h2>
                  <p className="text-xs text-slate-500">
                    Compares the default period baseline, your current demand-aware simulation, and
                    the hypothetical expanded-fleet scenario (all metrics computed by FastAPI).
                  </p>
                </div>
                <span className="inline-flex items-center gap-1 text-xs text-blue-700 font-medium">
                  <Info className="w-3.5 h-3.5" />
                  <span>Baseline vs Current vs Hypothetical</span>
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-sm">
                  <thead>
                    <tr className="bg-slate-50 border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                      <th className="py-2.5 px-3 font-semibold">Scenario</th>
                      <th className="py-2.5 px-3 font-semibold text-right">Buses Used</th>
                      <th className="py-2.5 px-3 font-semibold text-right">Avg Wait (min)</th>
                      <th className="py-2.5 px-3 font-semibold text-right">Overcrowded Routes</th>
                      <th className="py-2.5 px-3 font-semibold text-right">Physical Unmet</th>
                      <th className="py-2.5 px-3 font-semibold text-right">Target Deficit</th>
                      <th className="py-2.5 px-3 font-semibold text-right">
                        Extra Cost / hr (Sim.)
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {comparisonRows.map((row) => (
                      <tr key={row.scenario} className="hover:bg-slate-50/60">
                        <td className="py-2.5 px-3 font-semibold text-slate-900 flex items-center gap-1.5">
                          <ArrowRight className="w-3.5 h-3.5 text-blue-600 shrink-0" />
                          <span>{row.scenario}</span>
                        </td>
                        <td className="py-2.5 px-3 text-right tabular-nums">{row.busesUsed}</td>
                        <td className="py-2.5 px-3 text-right tabular-nums">
                          {row.avgWait !== null ? row.avgWait : 'N/A'}
                        </td>
                        <td className="py-2.5 px-3 text-right tabular-nums">{row.overcrowded}</td>
                        <td className="py-2.5 px-3 text-right tabular-nums">{row.physicalUnmet}</td>
                        <td className="py-2.5 px-3 text-right tabular-nums">{row.targetDeficit}</td>
                        <td className="py-2.5 px-3 text-right font-semibold tabular-nums">
                          {row.extraCost}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={comparisonRows.map((r) => ({
                      scenario: r.scenario,
                      physicalUnmet: r.physicalUnmet,
                      targetDeficit: r.targetDeficit,
                      avgWait: r.avgWait ?? 0,
                    }))}
                    margin={{ top: 8, right: 12, left: 0, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="scenario" tick={{ fontSize: 11, fill: '#475569' }} />
                    <YAxis tick={{ fontSize: 12, fill: '#475569' }} />
                    <Tooltip
                      contentStyle={{
                        borderRadius: '8px',
                        border: '1px solid #e2e8f0',
                        fontSize: '12px',
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: '12px' }} />
                    <Bar
                      dataKey="physicalUnmet"
                      name="Physical Unmet Demand (pax/hr)"
                      fill="#e11d48"
                      radius={[4, 4, 0, 0]}
                    />
                    <Bar
                      dataKey="targetDeficit"
                      name="Target Capacity Deficit (pax/hr)"
                      fill="#f59e0b"
                      radius={[4, 4, 0, 0]}
                    />
                    <Bar
                      dataKey="avgWait"
                      name="Avg Wait Time (min)"
                      fill="#2563eb"
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </>
        )
      )}
    </div>
  );
}
