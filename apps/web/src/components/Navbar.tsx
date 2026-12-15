import React from 'react';

interface NavbarProps {
  activeTab: 'operations' | 'research';
  onSelectTab: (tab: 'operations' | 'research') => void;
  onStartTour: () => void;
  dataSourceMode: 'beryl_replay' | 'live_noaa';
  onToggleMode: (mode: 'beryl_replay' | 'live_noaa') => void;
  isMuted?: boolean;
  onToggleMute?: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  activeTab,
  onSelectTab,
  onStartTour,
  dataSourceMode,
  onToggleMode,
  isMuted = false,
  onToggleMute,
}) => {
  return (
    <header className="border-b border-white/[0.08] bg-slate-950/90 backdrop-blur-md sticky top-0 z-50 px-3 sm:px-6 py-2.5 sm:py-3">
      <div className="max-w-7xl mx-auto flex flex-col lg:flex-row lg:items-center justify-between gap-2.5 lg:gap-4">
        {/* Top Row on Mobile: Brand + Compact Utility Actions */}
        <div className="flex items-center justify-between gap-2 min-w-0">
          {/* Brand Logo & Title */}
          <div className="flex items-center gap-2.5 sm:gap-3 min-w-0">
            {/* Custom Crafted Geometric Grid Shield Brandmark */}
            <div className="relative flex-shrink-0">
              <svg width="32" height="32" className="sm:w-9 sm:h-9" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">
                <defs>
                  <linearGradient id="shieldGrad" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">
                    <stop stopColor="#0ea5e9" />
                    <stop offset="1" stopColor="#10b981" />
                  </linearGradient>
                  <linearGradient id="pulseGrad" x1="12" y1="10" x2="28" y2="30" gradientUnits="userSpaceOnUse">
                    <stop stopColor="#38bdf8" />
                    <stop offset="1" stopColor="#34d399" />
                  </linearGradient>
                </defs>
                <polygon
                  points="20,2 36,11 36,29 20,38 4,29 4,11"
                  fill="#0b1324"
                  stroke="url(#shieldGrad)"
                  strokeWidth="2"
                  strokeLinejoin="round"
                />
                <line x1="20" y1="8" x2="20" y2="32" stroke="#1e293b" strokeWidth="1.2" />
                <line x1="8" y1="15" x2="32" y2="25" stroke="#1e293b" strokeWidth="1.2" />
                <line x1="8" y1="25" x2="32" y2="15" stroke="#1e293b" strokeWidth="1.2" />
                <path
                  d="M21 9L15 20H21L19 31L27 18H20.5L23 9H21Z"
                  fill="url(#pulseGrad)"
                />
                <circle cx="20" cy="8" r="1.8" fill="#38bdf8" />
                <circle cx="32" cy="15" r="1.8" fill="#38bdf8" />
                <circle cx="32" cy="25" r="1.8" fill="#10b981" />
                <circle cx="20" cy="32" r="1.8" fill="#10b981" />
                <circle cx="8" cy="25" r="1.8" fill="#38bdf8" />
                <circle cx="8" cy="15" r="1.8" fill="#10b981" />
              </svg>
            </div>

            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="font-extrabold text-base sm:text-lg tracking-tight text-white font-sans truncate">
                  GRID<span className="bg-gradient-to-r from-sky-400 to-emerald-400 bg-clip-text text-transparent">GUARDIAN</span>
                </span>
                <span className="hidden sm:inline-block text-[10px] tracking-wider uppercase font-semibold text-slate-400 px-2 py-0.5 rounded-full bg-slate-900 border border-slate-800 whitespace-nowrap">
                  Gulf Coast Corridor
                </span>
              </div>
              <p className="hidden sm:block text-[11px] text-slate-400 leading-tight truncate">
                Calibrated Short-Term Outage Forecasting with Spatial Weather Context
              </p>
            </div>
          </div>

          {/* Mobile Quick Tour + Mute Pills */}
          <div className="flex lg:hidden items-center gap-1.5 flex-shrink-0">
            <button
              onClick={onStartTour}
              className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-gradient-to-r from-sky-500/15 to-emerald-500/15 text-sky-300 border border-sky-500/35 text-xs font-semibold"
              title="Start Interactive Walkthrough Tour"
            >
              <span className="text-amber-400">✦</span>
              <span>Tour</span>
            </button>
            {onToggleMute && (
              <button
                onClick={onToggleMute}
                className={`flex items-center gap-1 px-2.5 py-1.5 rounded-lg border text-xs font-semibold ${
                  isMuted
                    ? 'bg-slate-900/80 text-slate-400 border-slate-700'
                    : 'bg-emerald-950/40 text-emerald-400 border-emerald-500/40'
                }`}
                title={isMuted ? 'Alarms Muted (Click to Unmute)' : 'Alarms Active (Click to Mute)'}
              >
                <span>{isMuted ? '🔇' : '🔊'}</span>
              </button>
            )}
          </div>
        </div>

        {/* View Switcher Tabs & Controls (Stacks cleanly on mobile) */}
        <div className="flex flex-wrap items-center justify-between lg:justify-end gap-2 sm:gap-2.5 text-xs">
          {/* View Switcher Tabs */}
          <div className="flex items-center flex-1 sm:flex-initial bg-slate-900/90 p-1 rounded-xl border border-white/[0.08]" data-tour="nav-tabs">
            <button
              onClick={() => onSelectTab('operations')}
              className={`flex-1 sm:flex-initial px-3 sm:px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap ${
                activeTab === 'operations'
                  ? 'bg-sky-500/20 text-sky-300 border border-sky-500/30 shadow-sm shadow-sky-500/10'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Operations Map
            </button>
            <button
              onClick={() => onSelectTab('research')}
              className={`flex-1 sm:flex-initial px-3 sm:px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap ${
                activeTab === 'research'
                  ? 'bg-sky-500/20 text-sky-300 border border-sky-500/30 shadow-sm shadow-sky-500/10'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Benchmarks
            </button>
          </div>

          {/* Single-Click Mode Switcher Button */}
          <button
            onClick={() => onToggleMode(dataSourceMode === 'beryl_replay' ? 'live_noaa' : 'beryl_replay')}
            className={`flex items-center justify-center gap-1.5 sm:gap-2 px-2.5 sm:px-3 py-1.5 rounded-xl text-[11px] sm:text-xs font-bold border transition-all shadow-sm whitespace-nowrap ${
              dataSourceMode === 'live_noaa'
                ? 'bg-rose-950/80 text-rose-300 border-rose-600/70 shadow-[0_0_15px_rgba(244,63,94,0.3)] animate-pulse'
                : 'bg-slate-900 hover:bg-slate-800 text-sky-300 border-sky-500/30'
            }`}
            title="Toggle between Hurricane Beryl Historical Disaster Replay and Live Real-Time NOAA Telemetry"
          >
            <span className={`w-2 h-2 rounded-full flex-shrink-0 ${dataSourceMode === 'live_noaa' ? 'bg-rose-500 animate-ping' : 'bg-emerald-400 animate-pulse'}`} />
            <span>
              {dataSourceMode === 'live_noaa' ? '📡 LIVE NOAA' : '🌀 Beryl Replay'}
            </span>
          </button>

          {/* Desktop Guided Tour Trigger Button */}
          <button
            onClick={onStartTour}
            className="hidden lg:flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gradient-to-r from-sky-500/15 to-emerald-500/15 hover:from-sky-500/25 hover:to-emerald-500/25 text-sky-300 border border-sky-500/35 font-semibold transition-all shadow-sm"
            title="Start Interactive Walkthrough Tour"
          >
            <span className="text-amber-400">✦</span>
            <span>Tour</span>
          </button>

          {/* Desktop Sound Alarm Toggle Button */}
          {onToggleMute && (
            <button
              onClick={onToggleMute}
              className={`hidden lg:flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border font-semibold transition-all ${
                isMuted
                  ? 'bg-slate-900/80 text-slate-500 border-slate-700 hover:text-slate-300'
                  : 'bg-emerald-950/40 text-emerald-400 border-emerald-500/40 hover:bg-emerald-900/40'
              }`}
              title={isMuted ? 'Alarms Muted (Click to Unmute)' : 'Alarms Active (Click to Mute)'}
            >
              {isMuted ? (
                <>
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <line x1="1" y1="1" x2="23" y2="23" />
                    <path d="M9 9v3a3 3 0 0 0 5.12 2.12M15 9.34V4a3 3 0 0 0-5.94-.6" />
                    <path d="M17 16.95A7 7 0 0 1 5 12v-2m14 0v2a7 7 0 0 1-.11 1.23" />
                  </svg>
                  <span>Muted</span>
                </>
              ) : (
                <>
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                    <path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07" />
                  </svg>
                  <span>Alarm On</span>
                </>
              )}
            </button>
          )}

          {/* Sound Alarm Quick Test Buttons */}
          <div className="hidden xl:flex items-center gap-1 border-l border-slate-800 pl-2">
            <button
              onClick={() => {
                if (typeof window !== 'undefined') {
                  const event = new CustomEvent('gridguardian:test_alarm', { detail: { type: 'soft' } });
                  window.dispatchEvent(event);
                }
              }}
              className="px-2 py-1 rounded bg-amber-950/40 hover:bg-amber-900/60 text-amber-300 border border-amber-600/30 text-[11px] font-medium transition-all"
              title="Test Soft Alarm (Yellow Watch)"
            >
              🔔 Test Soft
            </button>
            <button
              onClick={() => {
                if (typeof window !== 'undefined') {
                  const event = new CustomEvent('gridguardian:test_alarm', { detail: { type: 'serious' } });
                  window.dispatchEvent(event);
                }
              }}
              className="px-2 py-1 rounded bg-rose-950/50 hover:bg-rose-900/70 text-rose-300 border border-rose-600/40 text-[11px] font-medium transition-all"
              title="Test Serious Alarm (Red Critical)"
            >
              🚨 Test Serious
            </button>
          </div>

          <a
            href="/video.html"
            target="_blank"
            rel="noopener noreferrer"
            className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-300 border border-white/[0.08] font-semibold transition-all"
          >
            <span>▶</span>
            <span>Video</span>
          </a>
          <a
            href="/pitch.html"
            target="_blank"
            rel="noopener noreferrer"
            className="hidden md:flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-300 border border-white/[0.08] font-semibold transition-all"
          >
            <span>📊</span>
            <span>Deck</span>
          </a>
        </div>
      </div>
    </header>
  );
};
