import { SlidersHorizontal } from 'lucide-react';

export default function Allocation({ onBackToDashboard }) {
  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center max-w-2xl mx-auto space-y-4">
      <div className="w-12 h-12 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center mx-auto">
        <SlidersHorizontal className="w-6 h-6" />
      </div>
      <h1 className="text-xl font-bold text-slate-900">
        Interactive Allocation Simulator (Part 6)
      </h1>
      <p className="text-sm text-slate-600">
        Interactive demand editing, fleet configuration controls, cost-aware trip recommendations,
        and before-and-after scenario comparison will be implemented in Part 6.
      </p>
      {onBackToDashboard && (
        <button
          type="button"
          onClick={onBackToDashboard}
          className="inline-flex items-center px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 cursor-pointer"
        >
          Back to Operations Dashboard
        </button>
      )}
    </div>
  );
}
