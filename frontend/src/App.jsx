import { useEffect, useState } from 'react';
import { Bus, CheckCircle2, AlertCircle, Server } from 'lucide-react';
import { fetchHealth } from './services/api';

function App() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchHealth()
      .then((data) => setHealth(data))
      .catch(() => setError('Backend not reachable at http://127.0.0.1:8000'));
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex items-center justify-center p-6">
      <div className="max-w-xl w-full bg-white rounded-2xl shadow-sm border border-slate-200 p-8 space-y-6">
        <div className="flex items-center gap-3">
          <div className="p-3 rounded-xl bg-blue-600 text-white">
            <Bus className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">SmartBus</h1>
            <p className="text-sm text-slate-500">
              Demand-Aware Public Transport Route & Bus Scheduling (PS04)
            </p>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 flex items-start gap-3">
          <Server className="w-5 h-5 text-slate-600 mt-0.5" />
          <div className="text-sm space-y-1 flex-1">
            <div className="font-medium text-slate-800">Backend Connection Status</div>
            {health ? (
              <div className="flex items-center gap-2 text-emerald-700">
                <CheckCircle2 className="w-4 h-4" />
                <span>
                  Connected ({health.service} v{health.version}) — {health.routes_count} routes,{' '}
                  {health.buses_count} buses loaded
                </span>
              </div>
            ) : error ? (
              <div className="flex items-center gap-2 text-amber-700">
                <AlertCircle className="w-4 h-4" />
                <span>{error}</span>
              </div>
            ) : (
              <div className="text-slate-500">Checking backend health...</div>
            )}
          </div>
        </div>

        <p className="text-xs text-slate-400">
          Part 1 setup verified: React, Vite, Tailwind CSS, Lucide Icons, and Axios are ready.
        </p>
      </div>
    </div>
  );
}

export default App;
