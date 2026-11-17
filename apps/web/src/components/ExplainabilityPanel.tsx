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

  // Group colors
  const getGroupBadgeColor = (group: string) => {
    switch (group) {
      case 'neighborhood':
        return 'bg-purple-900/40 text-purple-300 border-purple-700/60';
      case 'wind':
        return 'bg-blue-900/40 text-blue-300 border-blue-700/60';
      case 'pressure_temp':
        return 'bg-amber-900/40 text-amber-300 border-amber-700/60';
      case 'history':
        return 'bg-rose-900/40 text-rose-300 border-rose-700/60';
      case 'precipitation':
        return 'bg-cyan-900/40 text-cyan-300 border-cyan-700/60';
      default:
        return 'bg-slate-800 text-slate-300 border-slate-700';
    }
  };

  const getGroupLabel = (group: string) => {
    switch (group) {
      case 'neighborhood': return 'Neighborhood';
      case 'wind': return 'Local Wind';
      case 'pressure_temp': return 'Barometric';
      case 'history': return 'Sub-thresh History';
      case 'precipitation': return 'Precipitation';
      default: return group;
    }
  };

  // Find max absolute attribution for bar scaling
  const maxAbsAttr = contributions.reduce(
    (acc, curr) => Math.max(acc, Math.abs(curr.attribution)),
    1.0
  );

  return (
    <div className="glass-panel p-6 flex flex-col gap-6">
      {/* Header */}
      <div className="flex items-start justify-between border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-2xl font-extrabold text-white">{county.name} County</h2>
            <span className="mono text-xs px-2.5 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
              FIPS {county.fips}
            </span>
            <span className="text-xs text-slate-400">
              {county.customers.toLocaleString()} meters
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Valid Window: <span className="mono text-slate-300">{forecast ? `${forecast.issue_time.slice(0, 16)} → ${forecast.valid_until.slice(0, 16)} UTC` : 'N/A'}</span>
          </p>
        </div>

        <div>
          {isOngoing ? (
            <div className="px-3 py-1.5 rounded-lg badge-ongoing font-bold text-sm mono text-center">
              ONGOING EPISODE
              <div className="text-[10px] font-normal opacity-80">Forecaster Suppressed</div>
            </div>
          ) : forecast?.probability !== null && forecast?.probability !== undefined ? (
            <div className={`px-4 py-1.5 rounded-lg badge-${forecast.risk_band || 'low'} font-extrabold text-lg mono text-center`}>
              {(forecast.probability * 100).toFixed(1)}%
              <div className="text-[10px] uppercase font-bold tracking-wider">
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

      {/* Scientific Notice */}
      <div className="p-3 rounded-lg bg-sky-950/40 border border-sky-800/40 flex items-start gap-3 text-xs text-sky-200">
        <svg className="w-4 h-4 text-sky-400 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <circle cx="12" cy="12" r="10"></circle>
          <line x1="12" y1="16" x2="12" y2="12"></line>
          <line x1="12" y1="8" x2="12.01" y2="8"></line>
        </svg>
        <div>
          <span className="font-semibold text-sky-300">Methodology & Explainability Notice:</span>{' '}
          Local SHAP attributions reflect statistical gradient associations in the calibrated gradient-boosted tree model, not physical causality. Ground truth outage labels follow the strict definition (≥100 customers out for ≥30 min).
        </div>
      </div>

      {/* Explainability Breakdown */}
      {isOngoing ? (
        <div className="p-6 bg-slate-900/60 rounded-xl border border-slate-800 text-center">
          <div className="w-12 h-12 rounded-full bg-purple-900/30 text-purple-400 flex items-center justify-center mx-auto mb-3">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M18.36 6.64a9 9 0 1 1-12.73 0"></path>
              <line x1="12" y1="2" x2="12" y2="12"></line>
            </svg>
          </div>
          <h3 className="font-bold text-white text-base">Active Episode Suppression Protocol</h3>
          <p className="text-xs text-slate-400 max-w-md mx-auto mt-1 leading-relaxed">
            {forecast.status_reason || 'County currently operating under active sustained outage conditions. In accordance with Research Formulation §3.2, onset probability estimation is strictly suppressed to prevent ongoing-outage leakage.'}
          </p>
        </div>
      ) : contributions.length > 0 ? (
        <div className="flex flex-col gap-4">
          <div className="flex items-center justify-between text-xs">
            <h3 className="font-bold text-slate-200 text-sm flex items-center gap-2">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="18" y1="20" x2="18" y2="10"></line>
                <line x1="12" y1="20" x2="12" y2="4"></line>
                <line x1="6" y1="20" x2="6" y2="14"></line>
              </svg>
              TreeSHAP Feature Attributions (Log-Odds Impact)
            </h3>
            <span className="mono text-slate-400">
              Base Log-Odds E[f(x)]: {explanation?.base_value.toFixed(3)}
            </span>
          </div>

          {/* Waterfall Chart Bars */}
          <div className="flex flex-col gap-2.5">
            {contributions.map((item, idx) => {
              const isPositive = item.attribution >= 0;
              const widthPct = Math.min(100, (Math.abs(item.attribution) / maxAbsAttr) * 100);

              return (
                <div key={idx} className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800/80 flex flex-col gap-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${getGroupBadgeColor(item.feature_group)}`}>
                        {getGroupLabel(item.feature_group)}
                      </span>
                      <span className="font-medium text-slate-200">{item.display_name}</span>
                      {item.feature_value !== null && item.feature_value !== undefined && (
                        <span className="mono text-slate-400 text-[11px]">
                          ({item.feature_value > 0 && item.feature_group === 'neighborhood' ? `${item.feature_value} m/s` : item.feature_value})
                        </span>
                      )}
                    </div>
                    <span className={`mono font-bold text-xs ${isPositive ? 'text-rose-400' : 'text-emerald-400'}`}>
                      {isPositive ? `+${item.attribution.toFixed(3)}` : item.attribution.toFixed(3)}
                    </span>
                  </div>

                  {/* Horizontal Bar */}
                  <div className="w-full h-2 rounded bg-slate-800 overflow-hidden relative">
                    <div
                      className={`h-full rounded ${isPositive ? 'bg-rose-500' : 'bg-emerald-500'}`}
                      style={{
                        width: `${widthPct}%`,
                        transition: 'width 0.4s ease-out',
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          {/* Operational Briefing Box */}
          <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col gap-2">
            <h4 className="text-xs uppercase font-bold text-slate-400 tracking-wider flex items-center gap-1.5">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                <polyline points="14 2 14 8 20 8"></polyline>
              </svg>
              Automated Operations Briefing
            </h4>
            <p className="text-xs text-slate-300 leading-relaxed">
              {forecast && forecast.probability && forecast.probability >= 0.4 ? (
                <>
                  <strong className="text-rose-400 font-semibold">{county.name} County is at HIGH RISK ({(forecast.probability * 100).toFixed(1)}%).</strong>{' '}
                  Major elevated pressure is driven by regional gusts in adjacent coastal corridors and rapid barometric drops. Utility staging crews and mutual aid teams are recommended for pre-positioning.
                </>
              ) : forecast && forecast.probability && forecast.probability >= 0.15 ? (
                <>
                  <strong className="text-amber-400 font-semibold">{county.name} County is in WATCH STATUS ({(forecast.probability * 100).toFixed(1)}%).</strong>{' '}
                  Localized squall lines and early feeder bands are elevating sub-threshold outage occurrences. Continual monitoring advised.
                </>
              ) : (
                <>
                  <strong className="text-emerald-400 font-semibold">{county.name} County remains at LOW RISK ({(forecast?.probability ? (forecast.probability * 100).toFixed(1) : '<5')}%).</strong>{' '}
                  Barometric trends and local wind speeds remain stable. Normal operational cadence maintained.
                </>
              )}
            </p>
          </div>
        </div>
      ) : (
        <div className="p-6 text-center text-slate-500 text-xs">
          No feature attributions available for this forecast snapshot.
        </div>
      )}
    </div>
  );
};
