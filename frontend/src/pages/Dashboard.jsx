import { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  Bus,
  Clock,
  Info,
  Map,
  RefreshCw,
  Sun,
  Sunset,
  Sunrise,
  Users,
  CheckCircle2,
} from 'lucide-react';
import AllocationChart from '../components/AllocationChart';
import DemandChart from '../components/DemandChart';
import RouteCard from '../components/RouteCard';
import RouteTable from '../components/RouteTable';
import StatCard from '../components/StatCard';
import {
  extractApiErrorMessage,
  fetchBuses,
  fetchRoutes,
  runSimulation,
} from '../services/api';

const TIME_PERIODS = [
  { id: 'morning', label: 'Morning Peak', icon: Sunrise },
  { id: 'afternoon', label: 'Afternoon', icon: Sun },
  { id: 'evening', label: 'Evening Peak', icon: Sunset },
];

export default function Dashboard({ onOpenSimulator }) {
  const [selectedPeriod, setSelectedPeriod] = useState('morning');
  const [refreshTick, setRefreshTick] = useState(0);
  const [routesMeta, setRoutesMeta] = useState([]);
  const [busesMeta, setBusesMeta] = useState(null);
  const [simulation, setSimulation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const [routesRes, busesRes, simRes] = await Promise.all([
          fetchRoutes(),
          fetchBuses(),
          runSimulation({ time_period: selectedPeriod }),
        ]);
        if (cancelled) return;
        setRoutesMeta(routesRes.routes || []);
        setBusesMeta(busesRes);
        setSimulation(simRes);
        setError('');
      } catch (err) {
        if (cancelled) return;
        setError(extractApiErrorMessage(err, 'Failed to load dashboard data from backend.'));
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [selectedPeriod, refreshTick]);

  function handleSelectPeriod(periodId) {
    if (periodId === selectedPeriod) return;
    setLoading(true);
    setError('');
    setSelectedPeriod(periodId);
  }

  function handleRefresh() {
    setLoading(true);
    setError('');
    setRefreshTick((t) => t + 1);
  }

  const routeMetaById = useMemo(() => {
    const map = {};
    for (const r of routesMeta) {
      map[r.route_id] = r;
    }
    return map;
  }, [routesMeta]);

  const summary = simulation?.allocation?.summary;
  const allocatedRoutes = simulation?.allocation?.routes || [];

  return (
    <div className="space-y-6">
      {/* Header & Time-Period Selector */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            Transit Operations Dashboard
          </h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Live backend allocation across 5 synthetic routes and {busesMeta?.total_buses ?? 10}{' '}
            buses. Select a time period to inspect demand and fleet pressure.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            className="inline-flex rounded-xl bg-white border border-slate-200 p-1 shadow-2xs"
            role="group"
            aria-label="Time period selector"
          >
            {TIME_PERIODS.map((period) => {
              const Icon = period.icon;
              const active = selectedPeriod === period.id;
              return (
                <button
                  key={period.id}
                  type="button"
                  onClick={() => handleSelectPeriod(period.id)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-medium transition-colors cursor-pointer ${
                    active
                      ? 'bg-blue-600 text-white'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{period.label}</span>
                </button>
              );
            })}
          </div>

          <button
            type="button"
            onClick={handleRefresh}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs sm:text-sm font-medium bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 disabled:opacity-50 cursor-pointer"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Synthetic Dataset Disclaimer */}
      <div className="rounded-xl bg-blue-50/70 border border-blue-200 px-4 py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-xs text-blue-900">
        <div className="flex items-start sm:items-center gap-2">
          <Info className="w-4 h-4 text-blue-600 shrink-0 mt-0.5 sm:mt-0" />
          <span>
            <strong>Synthetic Demonstration Model:</strong> Uses one-direction peak passenger demand
            and a deterministic priority-based greedy heuristic. Waiting times are theoretical
            averages (Headway / 2).
          </span>
        </div>
        {onOpenSimulator && (
          <button
            type="button"
            onClick={onOpenSimulator}
            className="text-blue-700 font-semibold hover:underline shrink-0 text-left sm:text-right cursor-pointer"
          >
            Open Simulator →
          </button>
        )}
      </div>

      {/* Error State */}
      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 p-4 flex items-center justify-between gap-4 text-sm text-rose-800">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={handleRefresh}
            className="px-3 py-1.5 rounded-lg bg-rose-600 text-white text-xs font-semibold hover:bg-rose-700 cursor-pointer"
          >
            Retry
          </button>
        </div>
      )}

      {/* Loading Skeleton */}
      {loading && !simulation ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div
              key={idx}
              className="h-28 rounded-xl bg-white border border-slate-200 animate-pulse p-4"
            />
          ))}
        </div>
      ) : (
        summary && (
          <>
            {/* KPI Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
              <StatCard
                title="Total Fleet"
                value={busesMeta?.total_buses ?? summary.total_available_buses}
                subtitle={`${busesMeta?.default_capacity ?? 40} seats / bus`}
                icon={Bus}
                tone="blue"
              />
              <StatCard
                title="Total Routes"
                value={routesMeta.length || allocatedRoutes.length}
                subtitle={`${summary.active_routes_count} active routes`}
                icon={Map}
                tone="slate"
              />
              <StatCard
                title="Total Demand"
                value={summary.total_passenger_demand}
                subtitle="passengers / hour"
                icon={Users}
                tone="blue"
              />
              <StatCard
                title="Allocated Buses"
                value={`${summary.total_allocated_buses} / ${summary.total_available_buses}`}
                subtitle={`${summary.total_unallocated_buses} unallocated`}
                icon={CheckCircle2}
                tone="emerald"
              />
              <StatCard
                title="Overcrowded"
                value={summary.overcrowded_routes_count}
                subtitle={
                  summary.overcrowded_routes_count > 0
                    ? `${summary.total_physical_unmet_demand} pax unmet`
                    : 'All routes within capacity'
                }
                icon={AlertTriangle}
                tone={summary.overcrowded_routes_count > 0 ? 'rose' : 'emerald'}
              />
              <StatCard
                title="Avg Wait Time"
                value={
                  summary.average_waiting_time_minutes !== null
                    ? `${summary.average_waiting_time_minutes} min`
                    : 'N/A'
                }
                subtitle="Theoretical (Headway / 2)"
                icon={Clock}
                tone="amber"
              />
            </div>

            {/* Visualizations */}
            <DemandChart
              allocationRoutes={allocatedRoutes}
              routesMeta={routesMeta}
              selectedPeriod={selectedPeriod}
            />

            <AllocationChart
              allocationRoutes={allocatedRoutes}
              targetOccupancy={simulation.allocation.target_occupancy}
            />

            {/* Route Table */}
            <RouteTable routes={allocatedRoutes} />

            {/* Route Cards with Stops & Bus IDs */}
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-semibold text-slate-900">
                  Route Stops & Assigned Fleet Units
                </h2>
                {summary.unallocated_bus_ids.length > 0 && (
                  <div className="text-xs text-slate-600">
                    Unallocated standby buses:{' '}
                    <span className="font-semibold text-emerald-700">
                      {summary.unallocated_bus_ids.join(', ')}
                    </span>
                  </div>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                {allocatedRoutes.map((route) => (
                  <RouteCard
                    key={route.route_id}
                    routeMeta={routeMetaById[route.route_id]}
                    allocation={route}
                  />
                ))}
              </div>
            </div>
          </>
        )
      )}
    </div>
  );
}
