import React from 'react';

interface NavbarProps {
  activeTab: 'operations' | 'research';
  onSelectTab: (tab: 'operations' | 'research') => void;
  backendOnline: boolean;
  activeScenarioName: string;
}

export const Navbar: React.FC<NavbarProps> = ({
  activeTab,
  onSelectTab,
  backendOnline,
  activeScenarioName,
}) => {
  return (
    <header className="border-b border-slate-800 bg-slate-950/80 backdrop-blur-md sticky top-0 z-50 px-6 py-3.5">
      <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
        {/* Logo & Title */}
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-sky-500 to-blue-600 flex items-center justify-center shadow-lg shadow-sky-500/20">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#ffffff" strokeWidth="2.5">
              <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z" />
            </svg>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-extrabold text-base tracking-tight text-white">GridGuardian</h1>
              <span className="mono text-[10px] px-2 py-0.5 rounded bg-sky-950 text-sky-400 border border-sky-800/80 font-bold">
                v1.0.0-PROD
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              Calibrated Short-Term Outage Risk Forecasting with Spatial Weather Context
            </p>
          </div>
        </div>

        {/* View Switcher Tabs */}
        <div className="flex items-center bg-slate-900/90 p-1 rounded-xl border border-slate-800">
          <button
            onClick={() => onSelectTab('operations')}
            className={`btn-tab ${activeTab === 'operations' ? 'active' : ''}`}
          >
            <span className="flex items-center gap-2">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <polygon points="1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6"></polygon>
              </svg>
              Operations & Replay Map
            </span>
          </button>
          <button
            onClick={() => onSelectTab('research')}
            className={`btn-tab ${activeTab === 'research' ? 'active' : ''}`}
          >
            <span className="flex items-center gap-2">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="18" y1="20" x2="18" y2="10"></line>
                <line x1="12" y1="20" x2="12" y2="4"></line>
                <line x1="6" y1="20" x2="6" y2="14"></line>
              </svg>
              Research & Evaluation Benchmarks
            </span>
          </button>
        </div>

        {/* Status Indicators */}
        <div className="flex items-center gap-3 text-xs mono">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800">
            <span
              className={`w-2 h-2 rounded-full ${
                backendOnline ? 'bg-emerald-500 shadow-sm shadow-emerald-500/50' : 'bg-rose-500'
              }`}
            />
            <span className="text-slate-300">
              {backendOnline ? 'FastAPI API Connected' : 'Offline Mode (Fixtures)'}
            </span>
          </div>
          <div className="hidden lg:flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-400">
            <span>Scenario:</span>
            <span className="text-sky-300 font-semibold">{activeScenarioName}</span>
          </div>
        </div>
      </div>
    </header>
  );
};
