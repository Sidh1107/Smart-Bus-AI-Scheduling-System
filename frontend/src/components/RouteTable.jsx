import StatusBadge from './StatusBadge';

export default function RouteTable({ routes }) {
  if (!routes || routes.length === 0) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
        No route allocation data available.
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Route-Wise Service Summary</h2>
          <p className="text-xs text-slate-500">
            Waiting time is theoretical average (Headway / 2). Target deficit and physical unmet
            demand are reported separately.
          </p>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse text-sm">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
              <th className="py-3 px-4 font-semibold">Route</th>
              <th className="py-3 px-4 font-semibold text-right">Demand (pax/hr)</th>
              <th className="py-3 px-4 font-semibold text-right">Allocated / Ideal</th>
              <th className="py-3 px-4 font-semibold">Assigned Bus IDs</th>
              <th className="py-3 px-4 font-semibold text-right">Occupancy</th>
              <th className="py-3 px-4 font-semibold text-right">Avg Wait (min)</th>
              <th className="py-3 px-4 font-semibold text-right">Physical Unmet</th>
              <th className="py-3 px-4 font-semibold text-right">Target Deficit</th>
              <th className="py-3 px-4 font-semibold">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {routes.map((r) => (
              <tr key={r.route_id} className="hover:bg-slate-50/80 transition-colors">
                <td className="py-3 px-4">
                  <div className="font-semibold text-slate-900">
                    {r.route_id} — {r.route_name}
                  </div>
                  <div className="text-xs text-slate-500">
                    Cycle {r.cycle_time_minutes}m · Cap {r.total_hourly_capacity} pax/hr
                  </div>
                </td>
                <td className="py-3 px-4 text-right font-medium text-slate-800 tabular-nums">
                  {r.passenger_demand}
                </td>
                <td className="py-3 px-4 text-right tabular-nums">
                  <span className="font-semibold text-slate-900">{r.allocated_buses}</span>
                  <span className="text-slate-400"> / {r.ideal_buses_required}</span>
                </td>
                <td className="py-3 px-4">
                  <div className="flex flex-wrap gap-1 max-w-48">
                    {r.assigned_bus_ids.length > 0 ? (
                      r.assigned_bus_ids.map((id) => (
                        <span
                          key={id}
                          className="px-1.5 py-0.5 rounded text-[11px] font-medium bg-blue-50 text-blue-700 border border-blue-200"
                        >
                          {id}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-slate-400 italic">None</span>
                    )}
                  </div>
                </td>
                <td className="py-3 px-4 text-right font-medium tabular-nums">
                  {r.occupancy_percentage !== null ? (
                    <span
                      className={
                        r.occupancy_percentage > 100
                          ? 'text-rose-600 font-semibold'
                          : r.occupancy_percentage >= 80
                            ? 'text-amber-600 font-semibold'
                            : 'text-emerald-700'
                      }
                    >
                      {r.occupancy_percentage}%
                    </span>
                  ) : (
                    <span className="text-slate-400">N/A</span>
                  )}
                </td>
                <td className="py-3 px-4 text-right text-slate-700 tabular-nums">
                  {r.estimated_waiting_time_minutes !== null
                    ? `${r.estimated_waiting_time_minutes}`
                    : 'N/A'}
                </td>
                <td className="py-3 px-4 text-right tabular-nums">
                  <span
                    className={
                      r.physical_unmet_demand > 0
                        ? 'text-rose-600 font-semibold'
                        : 'text-slate-600'
                    }
                  >
                    {r.physical_unmet_demand}
                  </span>
                </td>
                <td className="py-3 px-4 text-right text-slate-600 tabular-nums">
                  {r.target_capacity_deficit}
                </td>
                <td className="py-3 px-4">
                  <StatusBadge status={r.overcrowding_status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
