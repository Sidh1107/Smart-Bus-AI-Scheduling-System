import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

function getOccupancyColor(occupancy) {
  if (occupancy === null || occupancy === undefined) return '#94a3b8';
  if (occupancy > 100) return '#e11d48';
  if (occupancy >= 80) return '#d97706';
  return '#10b981';
}

export default function AllocationChart({ allocationRoutes, targetOccupancy = 0.9 }) {
  const allocationData = (allocationRoutes || []).map((r) => ({
    route: r.route_id,
    allocated: r.allocated_buses,
    ideal: r.ideal_buses_required,
  }));

  const occupancyData = (allocationRoutes || []).map((r) => ({
    route: r.route_id,
    occupancy: r.occupancy_percentage ?? 0,
    hasService: r.occupancy_percentage !== null,
  }));

  const targetPct = Math.round(targetOccupancy * 100);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">
        <div className="mb-4">
          <h3 className="text-base font-semibold text-slate-900">
            Bus Allocation by Route (Allocated vs Ideal)
          </h3>
          <p className="text-xs text-slate-500">
            Actual fleet assignments compared against theoretical buses needed at {targetPct}%
            target occupancy
          </p>
        </div>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={allocationData} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="route" tick={{ fontSize: 12, fill: '#475569' }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#475569' }} />
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #e2e8f0',
                  fontSize: '12px',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Bar
                dataKey="allocated"
                name="Allocated Buses"
                fill="#2563eb"
                radius={[4, 4, 0, 0]}
              />
              <Bar
                dataKey="ideal"
                name="Ideal Buses Required"
                fill="#cbd5e1"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">
        <div className="mb-4">
          <h3 className="text-base font-semibold text-slate-900">Route Occupancy Comparison (%)</h3>
          <p className="text-xs text-slate-500">
            System load factor thresholds: &lt;80% Normal, 80–100% High Occupancy, &gt;100%
            Overcrowded
          </p>
        </div>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={occupancyData} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="route" tick={{ fontSize: 12, fill: '#475569' }} />
              <YAxis unit="%" tick={{ fontSize: 12, fill: '#475569' }} />
              <Tooltip
                formatter={(value, _name, item) =>
                  item?.payload?.hasService ? [`${value}%`, 'Occupancy'] : ['N/A', 'Occupancy']
                }
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #e2e8f0',
                  fontSize: '12px',
                }}
              />
              <ReferenceLine
                y={targetPct}
                stroke="#f59e0b"
                strokeDasharray="4 4"
                label={{ value: `Target ${targetPct}%`, position: 'insideTopRight', fontSize: 11, fill: '#b45309' }}
              />
              <ReferenceLine
                y={100}
                stroke="#e11d48"
                strokeDasharray="4 4"
                label={{ value: '100% Cap', position: 'insideBottomRight', fontSize: 11, fill: '#be123c' }}
              />
              <Bar dataKey="occupancy" name="Occupancy (%)" radius={[4, 4, 0, 0]}>
                {occupancyData.map((entry) => (
                  <Cell
                    key={entry.route}
                    fill={getOccupancyColor(entry.hasService ? entry.occupancy : null)}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
