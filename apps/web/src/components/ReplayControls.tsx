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
  const progressPct = replayState && replayState.total_steps > 0
    ? Math.min(100, (replayState.current_step / replayState.total_steps) * 100)
    : 0;

  return (
    <div className="glass-panel p-5 flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        {/* Clock & Replay Time */}
        <div className="flex items-center gap-4">
          <div className="flex items-center justify-center w-10 h-10 rounded-xl bg-sky-950/60 border border-sky-800/60 text-sky-400">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="10"></circle>
              <polyline points="12 6 12 12 16 14"></polyline>
            </svg>
          </div>
          <div>
            <div className="text-[11px] uppercase tracking-wider text-slate-400 font-bold">
              Simulation Clock (UTC)
            </div>
            <div className="text-xl font-extrabold mono text-white">
              {replayState ? replayState.current_replay_time.replace('T', ' ').slice(0, 19) : '2024-07-08 12:00:00'}
            </div>
          </div>
        </div>

        {/* Scenario Selector (Research Gap G4) */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-slate-400">Scenario:</span>
          <select
            value={selectedScenario}
            onChange={(e) => onSelectScenario(e.target.value)}
            className="bg-slate-900 border border-slate-700 text-slate-200 text-xs rounded-lg px-3 py-2 font-medium focus:outline-none focus:border-sky-500"
          >
            <option value="historical_actual">Baseline (Real-Time Ingestion)</option>
            <option value="delayed_weather_120m">G4: Degraded Telemetry (+120m Delay)</option>
            <option value="missing_weather">G4: Sensor Blackout (Station Drop)</option>
          </select>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-2">
          {isRunning ? (
            <button onClick={onPause} className="btn-secondary text-xs">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                <rect x="6" y="4" width="4" height="16"></rect>
                <rect x="14" y="4" width="4" height="16"></rect>
              </svg>
              Pause
            </button>
          ) : (
            <button
              onClick={onStep}
              disabled={isCompleted}
              className="btn-primary text-xs"
              title="Advance replay clock by 1 hour"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <polygon points="5 3 19 12 5 21 5 3"></polygon>
              </svg>
              Step (+1 Hour)
            </button>
          )}

          <button
            onClick={onRunAll}
            disabled={isRunning || isCompleted}
            className="btn-secondary text-xs"
            title="Fast forward across entire landfall window"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <polygon points="13 19 22 12 13 5 13 19"></polygon>
              <polygon points="2 19 11 12 2 5 2 19"></polygon>
            </svg>
            Fast Forward All
          </button>

          <button
            onClick={onReset}
            className="btn-secondary text-xs text-slate-400 hover:text-white"
            title="Reset simulation to initial state"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path>
              <path d="M3 3v5h5"></path>
            </svg>
            Reset
          </button>
        </div>
      </div>

      {/* Scrub / Progress Bar */}
      <div className="flex flex-col gap-1.5 pt-2 border-t border-slate-800/80">
        <div className="flex items-center justify-between text-[11px] mono text-slate-400">
          <span>Start: {replayState?.start_time.slice(0, 16) || '2024-07-06 00:00'}</span>
          <span className="font-semibold text-sky-400">
            Step {replayState?.current_step || 1} of {replayState?.total_steps || 72} ({progressPct.toFixed(0)}%)
          </span>
          <span>Landfall / End: {replayState?.end_time.slice(0, 16) || '2024-07-09 00:00'}</span>
        </div>
        <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden relative">
          <div
            className="h-full rounded-full bg-gradient-to-r from-sky-500 to-blue-600"
            style={{ width: `${progressPct}%`, transition: 'width 0.3s ease' }}
          />
        </div>
      </div>
    </div>
  );
};
