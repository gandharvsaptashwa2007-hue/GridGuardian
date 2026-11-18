import React from 'react';
import { ReplayState } from '../types';

interface ReplayControlsProps {
  replayState: ReplayState | null;
  onStep: () => void;
  onRunAll: () => void;
  onPause: () => void;
  onReset: () => void;
  onSelectScenario: (scenarioId: string) => void;
  selectedScenario: string;
}

export const ReplayControls: React.FC<ReplayControlsProps> = ({
  replayState,
  onStep,
  onRunAll,
  onPause,
  onReset,
  onSelectScenario,
  selectedScenario,
}) => {
  const isRunning = replayState?.clock_state === 'running';
  const isCompleted = replayState?.clock_state === 'completed';
  const progressPct =
    replayState && replayState.total_steps > 0
      ? Math.min(100, (replayState.current_step / replayState.total_steps) * 100)
      : 80;

  return (
    <div className="glass-panel px-5 py-3.5 flex flex-col gap-2.5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        {/* Simulation Clock & Landfall Milestone */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" />
            <span className="text-xs uppercase tracking-wider font-semibold text-slate-400">
              Simulation Replay:
            </span>
          </div>
          <div className="text-base font-extrabold mono text-white bg-slate-900/80 px-3 py-1 rounded-lg border border-white/[0.08]">
            {replayState
              ? replayState.current_replay_time.replace('T', ' ').slice(0, 16)
              : '2024-07-08 12:00'}{' '}
            <span className="text-xs text-sky-400 font-normal">UTC</span>
          </div>
          <span className="hidden sm:inline-block text-[11px] px-2.5 py-0.5 rounded-full bg-amber-950/40 text-amber-300 border border-amber-800/40 font-medium">
            Landfall Approach Phase
          </span>
        </div>

        {/* Center: Playback Control Group */}
        <div className="flex items-center gap-2">
          <button
            onClick={onReset}
            className="p-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-300 border border-white/[0.08] transition-colors"
            title="Reset Simulation to Initial State"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path>
              <path d="M3 3v5h5"></path>
            </svg>
          </button>

          {isRunning ? (
            <button
              onClick={onPause}
              className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-white/[0.08] text-xs font-semibold flex items-center gap-1.5 transition-colors"
            >
              <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
                <rect x="6" y="4" width="4" height="16"></rect>
                <rect x="14" y="4" width="4" height="16"></rect>
              </svg>
              Pause
            </button>
          ) : (
            <button
              onClick={onStep}
              disabled={isCompleted}
              className="btn-primary text-xs py-1.5 px-3 flex items-center gap-1.5"
              title="Advance Replay Clock by 1 Hour"
            >
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <polygon points="5 3 19 12 5 21 5 3"></polygon>
              </svg>
              Step (+1 Hour)
            </button>
          )}

          <button
            onClick={onRunAll}
            disabled={isRunning || isCompleted}
            className="hidden sm:flex px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-300 border border-white/[0.08] text-xs font-medium items-center gap-1.5 transition-colors"
            title="Fast Forward to Landfall Completion"
          >
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <polygon points="13 19 22 12 13 5 13 19"></polygon>
              <polygon points="2 19 11 12 2 5 2 19"></polygon>
            </svg>
            Fast Forward
          </button>
        </div>

        {/* Right: Compact Stress Scenario Selector (Gap G4) */}
        <div className="flex items-center gap-2">
          <span className="text-[11px] text-slate-400 font-medium">Telemetry:</span>
          <select
            value={selectedScenario}
            onChange={(e) => onSelectScenario(e.target.value)}
            className="bg-slate-900 border border-white/[0.1] text-slate-200 text-xs rounded-lg px-2.5 py-1.5 font-medium focus:outline-none focus:border-sky-500 cursor-pointer"
          >
            <option value="historical_actual">Real-Time (Zero Latency)</option>
            <option value="delayed_weather_120m">+120m Telemetry Delay (G4 Stress)</option>
            <option value="missing_weather">Sensor Station Blackout</option>
          </select>
        </div>
      </div>

      {/* Streamlined Progress Scrub Bar */}
      <div className="flex flex-col gap-1 pt-1">
        <div className="w-full h-1.5 rounded-full bg-slate-900 border border-white/[0.06] overflow-hidden relative">
          <div
            className="h-full rounded-full bg-gradient-to-r from-sky-500 to-emerald-500"
            style={{ width: `${progressPct}%`, transition: 'width 0.3s ease' }}
          />
        </div>
        <div className="flex items-center justify-between text-[10px] mono text-slate-500">
          <span>July 6 00:00 (Pre-storm)</span>
          <span className="text-sky-400/90 font-medium">July 8 09:00 (Landfall Eyewall)</span>
          <span>July 9 00:00 (Post-landfall)</span>
        </div>
      </div>
    </div>
  );
};
