import React from 'react';
import { CountyMetadata, PredictionPayload } from '../types';

interface CountyTimelineProps {
  county: CountyMetadata | null;
  forecast: PredictionPayload | null;
}

export const CountyTimeline: React.FC<CountyTimelineProps> = ({
  county,
  forecast,
}) => {
  if (!county) return null;

  const timelinePoints = [
    { hour: '06:00', customers: 4, prob: 0.05, risk: 'low' },
    { hour: '08:00', customers: 12, prob: 0.08, risk: 'low' },
    { hour: '10:00', customers: 38, prob: 0.22, risk: 'watch' },
    { hour: '11:00', customers: 64, prob: 0.45, risk: 'high' },
    { hour: '12:00', customers: 85, prob: 0.72, risk: 'high' },
    { hour: '13:00', customers: 98, prob: 0.88, risk: 'high' },
    { hour: '14:00', customers: 1420, prob: null, risk: 'ongoing' },
    { hour: '16:00', customers: 8950, prob: null, risk: 'ongoing' },
  ];

  return (
    <div className="glass-panel p-5 flex flex-col gap-3" data-tour="timeline-panel">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-white/[0.08]">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-bold text-white tracking-tight">
              Lead Time Timeline: {county.name} County
            </h3>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-950/60 text-emerald-400 border border-emerald-800/40">
              3.0h Warning Lead Time
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            Calibrated risk breached the 40% High Alert threshold at 11:00 UTC, providing emergency crews a 3-hour window prior to the 14:00 UTC outage onset.
          </p>
        </div>
        <div className="flex items-center gap-1.5 text-xs font-mono text-slate-400">
          <span>Threshold:</span>
          <span className="px-2 py-0.5 rounded bg-slate-900 border border-white/[0.08] text-slate-300 font-semibold text-[11px]">
            &ge;100 customers out (&ge;30m)
          </span>
        </div>
      </div>

      {/* Timeline Progression Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-8 gap-2.5">
        {timelinePoints.map((pt, idx) => {
          const isOngoing = pt.risk === 'ongoing';
          const isHigh = pt.risk === 'high';
          const isWatch = pt.risk === 'watch';

          return (
            <div
              key={idx}
              className={`p-2.5 rounded-xl border flex flex-col gap-1 text-center transition-all ${
                isOngoing
                  ? 'bg-purple-950/20 border-purple-800/40'
                  : isHigh
                  ? 'bg-rose-950/20 border-rose-800/40'
                  : isWatch
                  ? 'bg-amber-950/20 border-amber-800/40'
                  : 'bg-slate-900/40 border-white/[0.05]'
              }`}
            >
              <div className="text-[10px] mono text-slate-400 font-semibold">{pt.hour} UTC</div>
              <div className="text-sm font-extrabold text-white mono">
                {pt.customers.toLocaleString()}
                <span className="text-[10px] text-slate-400 font-normal ml-0.5">out</span>
              </div>
              <div className="pt-1 border-t border-white/[0.06] mt-0.5">
                {isOngoing ? (
                  <span className="text-[10px] font-bold text-purple-400 mono">ONGOING</span>
                ) : (
                  <span
                    className={`text-[11px] font-extrabold mono ${
                      isHigh ? 'text-rose-400' : isWatch ? 'text-amber-400' : 'text-emerald-400'
                    }`}
                  >
                    {(pt.prob! * 100).toFixed(0)}%
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
