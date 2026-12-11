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

export default function DemandChart({ allocationRoutes, routesMeta, selectedPeriod }) {
  const demandVsCapacityData = (allocationRoutes || []).map((r) => ({
    route: r.route_id,
    name: r.route_name,
    demand: r.passenger_demand,
    capacity: r.total_hourly_capacity,
  }));

  const periodComparisonData = (routesMeta || []).map((r) => ({
    route: r.route_id,
    name: r.route_name,
    morning: r.demand_by_period?.morning ?? 0,
    afternoon: r.demand_by_period?.afternoon ?? 0,
    evening: r.demand_by_period?.evening ?? 0,
  }));

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">
        <div className="mb-4">
          <h3 className="text-base font-semibold text-slate-900">
            Passenger Demand vs Hourly Capacity
          </h3>
          <p className="text-xs text-slate-500 capitalize">
            {selectedPeriod} period (passengers/hour in modelled peak direction)
          </p>
        </div>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={demandVsCapacityData} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="route" tick={{ fontSize: 12, fill: '#475569' }} />
              <YAxis tick={{ fontSize: 12, fill: '#475569' }} />
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #e2e8f0',
                  fontSize: '12px',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Bar dataKey="demand" name="Demand (pax/hr)" fill="#2563eb" radius={[4, 4, 0, 0]} />
              <Bar
                dataKey="capacity"
                name="Allocated Capacity (pax/hr)"
                fill="#10b981"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">
        <div className="mb-4">
          <h3 className="text-base font-semibold text-slate-900">
            Demand Comparison Across Time Periods
          </h3>
          <p className="text-xs text-slate-500">
            Synthetic hourly demand patterns across Morning, Afternoon, and Evening
          </p>
        </div>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={periodComparisonData} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="route" tick={{ fontSize: 12, fill: '#475569' }} />
              <YAxis tick={{ fontSize: 12, fill: '#475569' }} />
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #e2e8f0',
                  fontSize: '12px',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Bar dataKey="morning" name="Morning" fill="#1d4ed8" radius={[4, 4, 0, 0]} />
              <Bar dataKey="afternoon" name="Afternoon" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              <Bar dataKey="evening" name="Evening" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
