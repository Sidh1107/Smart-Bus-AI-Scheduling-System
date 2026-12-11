import { Bus, Clock, MapPin, Route as RouteIcon } from 'lucide-react';
import StatusBadge from './StatusBadge';

export default function RouteCard({ routeMeta, allocation }) {
  const stops = routeMeta?.all_stops || [];

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-2xs flex flex-col justify-between gap-4">
      <div className="space-y-3">
        <div className="flex items-start justify-between gap-2">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-blue-600">
              {allocation.route_id}
            </span>
            <h3 className="text-sm font-semibold text-slate-900 leading-snug">
              {allocation.route_name}
            </h3>
          </div>
          <StatusBadge status={allocation.overcrowding_status} />
        </div>

        <div className="grid grid-cols-3 gap-2 text-xs bg-slate-50 rounded-lg p-2.5 border border-slate-100">
          <div>
            <span className="text-slate-500 block">Demand</span>
            <span className="font-semibold text-slate-900 tabular-nums">
              {allocation.passenger_demand} /hr
            </span>
          </div>
          <div>
            <span className="text-slate-500 block">Cycle Time</span>
            <span className="font-semibold text-slate-900 tabular-nums">
              {allocation.cycle_time_minutes} min
            </span>
          </div>
          <div>
            <span className="text-slate-500 block">Round Trip</span>
            <span className="font-semibold text-slate-900 tabular-nums">
              {allocation.round_trip_distance_km} km
            </span>
          </div>
        </div>

        {stops.length > 0 && (
          <div className="space-y-1.5">
            <div className="flex items-center gap-1.5 text-xs font-medium text-slate-600">
              <MapPin className="w-3.5 h-3.5 text-slate-400" />
              <span>Stops ({stops.length})</span>
            </div>
            <div className="flex flex-wrap items-center gap-1 text-[11px] text-slate-600">
              {stops.map((stop, idx) => (
                <span key={stop} className="inline-flex items-center gap-1">
                  <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700">{stop}</span>
                  {idx < stops.length - 1 && <span className="text-slate-300">→</span>}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="pt-3 border-t border-slate-100 space-y-2">
        <div className="flex items-center justify-between text-xs text-slate-600">
          <span className="inline-flex items-center gap-1">
            <Bus className="w-3.5 h-3.5 text-blue-600" />
            Assigned Buses ({allocation.allocated_buses} / {allocation.ideal_buses_required} ideal)
          </span>
          <span className="inline-flex items-center gap-1 text-slate-500">
            <Clock className="w-3.5 h-3.5" />
            {allocation.estimated_waiting_time_minutes !== null
              ? `${allocation.estimated_waiting_time_minutes}m wait`
              : 'No service'}
          </span>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {allocation.assigned_bus_ids.length > 0 ? (
            allocation.assigned_bus_ids.map((busId) => (
              <span
                key={busId}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium bg-blue-50 text-blue-700 border border-blue-200"
              >
                <RouteIcon className="w-3 h-3" />
                {busId}
              </span>
            ))
          ) : (
            <span className="text-xs italic text-slate-400">No buses assigned</span>
          )}
        </div>
      </div>
    </div>
  );
}
