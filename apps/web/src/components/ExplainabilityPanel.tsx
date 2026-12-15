import React from 'react';
import { CountyMetadata, PredictionPayload, FeatureContribution } from '../types';

interface ExplainabilityPanelProps {
  county: CountyMetadata | null;
  forecast: PredictionPayload | null;
}

export const ExplainabilityPanel: React.FC<ExplainabilityPanelProps> = ({
  county,
  forecast,
}) => {
  if (!county) {
    return (
      <div className="glass-panel p-8 text-center text-slate-400">
        <p>Select a county on the map to inspect its explainability breakdown.</p>
      </div>
    );
  }

  const isOngoing = forecast?.prediction_status === 'ongoing_episode';
  const explanation = forecast?.explanation;
  const contributions: FeatureContribution[] = explanation?.top_contributions || [];

  const getGroupBadgeColor = (group: string) => {
    switch (group) {
      case 'neighborhood':
        return 'bg-purple-950/70 text-purple-300 border-purple-700/50';
      case 'wind':
        return 'bg-blue-950/70 text-blue-300 border-blue-700/50';
      case 'pressure_temp':
        return 'bg-amber-950/70 text-amber-300 border-amber-700/50';
      case 'history':
        return 'bg-rose-950/70 text-rose-300 border-rose-700/50';
      case 'precipitation':
        return 'bg-cyan-950/70 text-cyan-300 border-cyan-700/50';
      default:
        return 'bg-slate-800 text-slate-300 border-slate-700';
    }
  };

  const getGroupLabel = (group: string) => {
    switch (group) {
      case 'neighborhood': return 'Neighbor Context';
      case 'wind': return 'Local Wind';
      case 'pressure_temp': return 'Barometric';
      case 'history': return 'Sub-threshold';
      case 'precipitation': return 'Precipitation';
      default: return group;
    }
  };

  const maxAbsAttr = contributions.reduce(
    (acc, curr) => Math.max(acc, Math.abs(curr.attribution)),
    1.0
  );

  return (
    <div className="glass-panel p-3.5 sm:p-5 flex flex-col gap-3.5 sm:gap-4" data-tour="explainability-panel">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2.5 border-b border-white/[0.08] pb-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-lg sm:text-xl font-extrabold text-white">{county.name} County</h2>
            <span className="mono text-[11px] px-2 py-0.5 rounded bg-slate-800/80 text-slate-300 border border-slate-700">
              FIPS {county.fips}
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-slate-400 mt-1">
            <span>{county.customers.toLocaleString()} meters served</span>
            <span className="hidden sm:inline">•</span>
            <span className="mono text-slate-300">
              Window: {forecast ? `${forecast.issue_time.slice(11, 16)} → ${forecast.valid_until.slice(11, 16)} UTC` : 'N/A'}
            </span>
          </div>
        </div>

        {/* Risk Badge */}
        <div className="self-start flex-shrink-0">
          {isOngoing ? (
            <div className="px-3 py-1.5 rounded-lg badge-ongoing font-bold text-xs mono text-center">
              ONGOING BLACKOUT
              <div className="text-[10px] font-normal opacity-80">Forecaster Suppressed</div>
            </div>
          ) : forecast?.probability !== null && forecast?.probability !== undefined ? (
            <div className={`px-3.5 py-1.5 rounded-lg badge-${forecast.risk_band || 'low'} font-extrabold text-base mono text-center`}>
              {(forecast.probability * 100).toFixed(1)}%
              <div className="text-[9px] uppercase font-bold tracking-wider">
                {forecast.risk_band} Risk Band
              </div>
            </div>
          ) : (
            <div className="px-3 py-1.5 rounded-lg badge-unavailable text-xs mono">
              STATUS: {forecast?.prediction_status || 'UNKNOWN'}
            </div>
          )}
        </div>
      </div>

      {/* Meteorological Radar & Satellite Telemetry Card */}
      <div className="rounded-xl overflow-hidden border border-white/[0.08] bg-slate-900/60 relative">
        <div className="h-28 w-full relative overflow-hidden bg-slate-950">
          <img
            src="/assets/hurricane_beryl_radar.jpg"
            alt="NEXRAD KHGX Doppler Radar of Hurricane Beryl"
            className="w-full h-full object-cover opacity-85 hover:opacity-100 transition-opacity duration-300"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-slate-950 via-slate-950/20 to-transparent" />
          <div className="absolute top-2 left-2 flex items-center gap-1.5 px-2 py-0.5 rounded bg-slate-950/80 border border-white/10 text-[10px] text-slate-200 mono backdrop-blur-sm">
            <span className="w-1.5 h-1.5 rounded-full bg-rose-500 animate-pulse" />
            KHGX Doppler • Landfall Eyewall
          </div>
          <div className="absolute bottom-2 left-3 right-3 flex items-center justify-between text-[11px] mono text-slate-300">
            <span>Landfall: Matagorda / Freeport</span>
            <span className="text-amber-300 font-bold">Cat 1 (80mph)</span>
          </div>
        </div>
      </div>

      {/* Subtle, 1-Line Explainability Notice */}
      <div className="px-3 py-1.5 rounded-lg bg-sky-950/30 border border-sky-800/30 text-[11px] text-sky-300/90 flex items-center gap-2">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="flex-shrink-0">
          <circle cx="12" cy="12" r="10"></circle>
          <line x1="12" y1="16" x2="12" y2="12"></line>
          <line x1="12" y1="8" x2="12.01" y2="8"></line>
        </svg>
        <span>TreeSHAP reflects statistical model associations (log-odds), not physical causality.</span>
      </div>

      {/* Explainability Breakdown */}
      {isOngoing ? (
        <div className="p-5 bg-slate-900/60 rounded-xl border border-slate-800 text-center">
          <div className="w-10 h-10 rounded-full bg-purple-900/30 text-purple-400 flex items-center justify-center mx-auto mb-2">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M18.36 6.64a9 9 0 1 1-12.73 0"></path>
              <line x1="12" y1="2" x2="12" y2="12"></line>
            </svg>
          </div>
          <h3 className="font-bold text-white text-sm">Active Blackout Suppression Protocol</h3>
          <p className="text-xs text-slate-400 max-w-sm mx-auto mt-1 leading-relaxed">
            {forecast.status_reason || 'County currently operating under active sustained outage conditions. Onset probability estimation is strictly suppressed to prevent ongoing-outage target leakage.'}
          </p>
        </div>
      ) : contributions.length > 0 ? (
        <div className="flex flex-col gap-3">
          <div className="flex items-center justify-between text-xs">
            <h3 className="font-bold text-slate-200 text-xs flex items-center gap-1.5">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="18" y1="20" x2="18" y2="10"></line>
                <line x1="12" y1="20" x2="12" y2="4"></line>
                <line x1="6" y1="20" x2="6" y2="14"></line>
              </svg>
              TreeSHAP Feature Attributions (Log-Odds Impact)
            </h3>
            <span className="mono text-[11px] text-slate-400">
              Base E[f(x)]: {explanation?.base_value.toFixed(3)}
            </span>
          </div>

          {/* Waterfall Chart Bars */}
          <div className="flex flex-col gap-2">
            {contributions.map((item, idx) => {
              const isPositive = item.attribution >= 0;
              const widthPct = Math.min(100, (Math.abs(item.attribution) / maxAbsAttr) * 100);

              return (
                <div key={idx} className="p-2 rounded-lg bg-slate-900/80 border border-white/[0.05] flex flex-col gap-1">
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <div className="flex flex-wrap items-center gap-1.5 min-w-0">
                      <span className={`px-1.5 py-0.5 rounded text-[9px] font-semibold border flex-shrink-0 ${getGroupBadgeColor(item.feature_group)}`}>
                        {getGroupLabel(item.feature_group)}
                      </span>
                      <span className="font-medium text-slate-200 text-xs truncate">{item.display_name}</span>
                      {item.feature_value !== null && item.feature_value !== undefined && (
                        <span className="mono text-slate-400 text-[10px]">
                          ({item.feature_value > 0 && item.feature_group === 'neighborhood' ? `${item.feature_value} m/s` : item.feature_value})
                        </span>
                      )}
                    </div>
                    <span className={`mono font-bold text-xs flex-shrink-0 ${isPositive ? 'text-rose-400' : 'text-emerald-400'}`}>
                      {isPositive ? `+${item.attribution.toFixed(3)}` : item.attribution.toFixed(3)}
                    </span>
                  </div>

                  <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden relative">
                    <div
                      className={`h-full rounded-full ${isPositive ? 'bg-rose-500' : 'bg-emerald-500'}`}
                      style={{
                        width: `${widthPct}%`,
                        transition: 'width 0.3s ease-out',
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          {/* Clean Operational Staging Brief */}
          <div className="p-3 rounded-lg bg-slate-900/90 border border-white/[0.06] text-xs text-slate-300 leading-relaxed">
            <span className="font-bold text-slate-200">Operational Staging Brief: </span>
            {forecast && forecast.probability && forecast.probability >= 0.4 ? (
              <>
                <strong className="text-rose-400">High Outage Likelihood ({(forecast.probability * 100).toFixed(1)}%).</strong>{' '}
                Risk is elevated by neighboring coastal gusts and rapid barometric drops. Utility staging crews and mutual-aid teams are recommended for pre-positioning.
              </>
            ) : forecast && forecast.probability && forecast.probability >= 0.15 ? (
              <>
                <strong className="text-amber-400">Watch Status ({(forecast.probability * 100).toFixed(1)}%).</strong>{' '}
                Localized squall lines are elevating sub-threshold outage occurrences. Continual monitoring advised.
              </>
            ) : (
              <>
                <strong className="text-emerald-400">Low Risk ({(forecast?.probability ? (forecast.probability * 100).toFixed(1) : '<5')}%).</strong>{' '}
                Barometric trends and local wind speeds remain stable. Normal operational cadence maintained.
              </>
            )}
          </div>
        </div>
      ) : (
        <div className="p-4 text-center text-slate-500 text-xs">
          No feature attributions available for this forecast snapshot.
        </div>
      )}
    </div>
  );
};
