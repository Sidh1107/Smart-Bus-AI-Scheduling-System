import { useEffect, useState } from 'react';
import Navbar from './components/Navbar';
import Allocation from './pages/Allocation';
import Dashboard from './pages/Dashboard';
import { fetchHealth } from './services/api';

function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [backendHealthy, setBackendHealthy] = useState(null);

  useEffect(() => {
    fetchHealth()
      .then(() => setBackendHealthy(true))
      .catch(() => setBackendHealthy(false));
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      <Navbar
        activePage={activePage}
        onNavigate={setActivePage}
        backendHealthy={backendHealthy}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {activePage === 'dashboard' ? (
          <Dashboard onOpenSimulator={() => setActivePage('simulator')} />
        ) : (
          <Allocation onBackToDashboard={() => setActivePage('dashboard')} />
        )}
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 px-4 sm:px-6 lg:px-8 text-xs text-slate-500">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>
            SmartBus (PS04) · Deterministic Priority-Based Greedy Heuristic · Synthetic Dataset
          </span>
          <span>
            Model assumptions: One-direction peak demand · Theoretical avg wait = Headway / 2
          </span>
        </div>
      </footer>
    </div>
  );
}

export default App;
