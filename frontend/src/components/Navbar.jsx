import { Bus, LayoutDashboard, SlidersHorizontal, Activity } from 'lucide-react';

export default function Navbar({ activePage, onNavigate, backendHealthy }) {
  const navItems = [
    { id: 'dashboard', label: 'Operations Dashboard', icon: LayoutDashboard },
    { id: 'simulator', label: 'Allocation Simulator', icon: SlidersHorizontal },
  ];

  return (
    <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-blue-600 text-white flex items-center justify-center shadow-xs">
            <Bus className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-bold text-slate-900 tracking-tight text-lg">SmartBus</span>
              <span className="hidden sm:inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium bg-blue-50 text-blue-700 border border-blue-200">
                PS04
              </span>
            </div>
            <p className="hidden md:block text-xs text-slate-500">
              Demand-Aware Public Transport Scheduling
            </p>
          </div>
        </div>

        <nav className="flex items-center gap-1 sm:gap-2" aria-label="Main navigation">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activePage === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onNavigate(item.id)}
                className={`inline-flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors cursor-pointer ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-xs'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="hidden sm:flex items-center gap-2 text-xs font-medium px-2.5 py-1 rounded-full border border-slate-200 bg-slate-50">
          <Activity
            className={`w-3.5 h-3.5 ${
              backendHealthy === true
                ? 'text-emerald-600'
                : backendHealthy === false
                  ? 'text-rose-600'
                  : 'text-slate-400'
            }`}
          />
          <span className="text-slate-700">
            {backendHealthy === true
              ? 'API Live'
              : backendHealthy === false
                ? 'API Offline'
                : 'Connecting'}
          </span>
        </div>
      </div>
    </header>
  );
}
