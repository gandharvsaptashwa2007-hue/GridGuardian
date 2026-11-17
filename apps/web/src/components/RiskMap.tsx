import React, { useState } from 'react';
import { CountyMetadata, PredictionPayload } from '../types';

interface RiskMapProps {
  counties: CountyMetadata[];
  forecasts: Record<string, PredictionPayload>;
  selectedFips: string;
  onSelectCounty: (fips: string) => void;
}

// Topological layout for the 10 Texas Gulf Coast counties in an SVG coordinate system (viewBox 0 0 760 520)
interface CountyGeoShape {
  fips: string;
  path: string;
  labelX: number;
  labelY: number;
}

const COUNTY_SHAPES: Record<string, CountyGeoShape> = {
  // Montgomery (North)
  '48339': {
    fips: '48339',
    path: 'M 280,30 L 440,30 L 440,130 L 280,130 Z',
    labelX: 360,
    labelY: 85,
  },
  // Waller (Northwest)
  '48473': {
    fips: '48473',
    path: 'M 190,100 L 270,100 L 270,210 L 190,210 Z',
    labelX: 230,
    labelY: 155,
  },
  // Harris (Center Metropolitan Hub)
  '48201': {
    fips: '48201',
    path: 'M 280,140 L 450,140 L 450,240 L 390,270 L 280,240 Z',
    labelX: 365,
    labelY: 195,
  },
  // Liberty (Northeast)
  '48291': {
    fips: '48291',
    path: 'M 460,50 L 590,50 L 590,180 L 460,180 Z',
    labelX: 525,
    labelY: 115,
  },
  // Chambers (East, Galveston Bay boundary)
  '48071': {
    fips: '48071',
    path: 'M 460,190 L 600,190 L 600,280 L 460,280 Z',
    labelX: 530,
    labelY: 235,
  },
  // Fort Bend (Southwest of Harris)
  '48157': {
    fips: '48157',
    path: 'M 180,220 L 270,220 L 270,320 L 180,320 Z',
    labelX: 225,
    labelY: 270,
  },
  // Galveston (Coastal Island and Mainland)
  '48167': {
    fips: '48167',
    path: 'M 400,290 L 520,290 L 560,360 L 440,360 Z',
    labelX: 470,
    labelY: 325,
  },
  // Brazoria (Coast South)
  '48039': {
    fips: '48039',
    path: 'M 280,280 L 390,280 L 430,410 L 280,410 Z',
    labelX: 345,
    labelY: 345,
  },
  // Wharton (Held-out Geographic Transfer West)
  '48481': {
    fips: '48481',
    path: 'M 70,240 L 170,240 L 170,360 L 70,360 Z',
    labelX: 120,
    labelY: 300,
  },
  // Matagorda (Held-out Geographic Transfer Coast)
  '48321': {
    fips: '48321',
    path: 'M 70,370 L 270,370 L 270,470 L 70,470 Z',
    labelX: 170,
    labelY: 420,
  },
};

export const RiskMap: React.FC<RiskMapProps> = ({
  counties,
  forecasts,
  selectedFips,
  onSelectCounty,
}) => {
  const [hoveredFips, setHoveredFips] = useState<string | null>(null);

  const getCountyColor = (fips: string): { fill: string; stroke: string } => {
    const forecast = forecasts[fips];
    if (!forecast) {
      return { fill: 'rgba(100, 116, 139, 0.25)', stroke: '#64748b' };
    }

    if (forecast.prediction_status === 'ongoing_episode') {
      return { fill: 'rgba(168, 85, 247, 0.45)', stroke: '#a855f7' };
    }

    if (forecast.prediction_status !== 'issued' || forecast.probability === null) {
      return { fill: 'rgba(100, 116, 139, 0.3)', stroke: '#64748b' };
    }

    switch (forecast.risk_band) {
      case 'high':
        return { fill: 'rgba(239, 68, 68, 0.55)', stroke: '#ef4444' };
      case 'watch':
        return { fill: 'rgba(245, 158, 11, 0.5)', stroke: '#f59e0b' };
      case 'low':
      default:
        return { fill: 'rgba(16, 185, 129, 0.45)', stroke: '#10b981' };
    }
  };

  const hoveredCounty = hoveredFips ? counties.find(c => c.fips === hoveredFips) : null;
  const hoveredForecast = hoveredFips ? forecasts[hoveredFips] : null;

  return (
    <div className="glass-panel p-6 flex flex-col gap-4 relative">
      <div className="flex items-center justify-between pb-3 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-bold flex items-center gap-2 text-slate-100">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polygon points="1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6"></polygon>
              <line x1="8" y1="2" x2="8" y2="18"></line>
              <line x1="16" y1="6" x2="16" y2="22"></line>
            </svg>
            Texas Gulf Coast Outage Risk Map (3-Hour Horizon)
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Real-time calibrated outage onset probabilities across 10 corridor counties. Click a county to inspect local TreeSHAP attributions.
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs mono">
          <span className="flex items-center gap-1.5 px-2 py-1 rounded bg-slate-900/80 border border-slate-700">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500"></span> Low (&lt;15%)
          </span>
          <span className="flex items-center gap-1.5 px-2 py-1 rounded bg-slate-900/80 border border-slate-700">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500"></span> Watch (15-40%)
          </span>
          <span className="flex items-center gap-1.5 px-2 py-1 rounded bg-slate-900/80 border border-slate-700">
            <span className="w-2.5 h-2.5 rounded-full bg-red-500"></span> High (≥40%)
          </span>
          <span className="flex items-center gap-1.5 px-2 py-1 rounded bg-slate-900/80 border border-slate-700">
            <span className="w-2.5 h-2.5 rounded-full bg-purple-500"></span> Ongoing Outage
          </span>
        </div>
      </div>

      <div className="relative w-full flex items-center justify-center bg-slate-950/60 rounded-xl p-4 border border-slate-800/80">
        <svg viewBox="0 0 700 500" className="w-full max-w-3xl h-auto select-none">
          {/* Subtle coastline background hint */}
          <path
            d="M 50,480 Q 250,470 420,400 T 680,260"
            fill="none"
            stroke="rgba(56, 189, 248, 0.15)"
            strokeWidth="3"
            strokeDasharray="6 6"
          />
          <text x="560" y="440" fill="rgba(56, 189, 248, 0.3)" fontSize="12" className="mono" fontStyle="italic">
            Gulf of Mexico
          </text>

          {/* Counties */}
          {counties.map((c) => {
            const shape = COUNTY_SHAPES[c.fips];
            if (!shape) return null;
            const isSelected = selectedFips === c.fips;
            const isHovered = hoveredFips === c.fips;
            const colors = getCountyColor(c.fips);
            const forecast = forecasts[c.fips];

            return (
              <g
                key={c.fips}
                onClick={() => onSelectCounty(c.fips)}
                onMouseEnter={() => setHoveredFips(c.fips)}
                onMouseLeave={() => setHoveredFips(null)}
                className="cursor-pointer transition-all duration-200"
              >
                <path
                  d={shape.path}
                  fill={colors.fill}
                  stroke={isSelected ? '#38bdf8' : isHovered ? '#ffffff' : colors.stroke}
                  strokeWidth={isSelected ? '3.5' : isHovered ? '2.5' : '1.5'}
                  style={{
                    filter: isSelected ? 'drop-shadow(0 0 8px rgba(56, 189, 248, 0.6))' : undefined,
                    transition: 'all 0.15s ease',
                  }}
                />
                {/* County Label */}
                <text
                  x={shape.labelX}
                  y={shape.labelY - 6}
                  textAnchor="middle"
                  fill="#ffffff"
                  fontSize="12"
                  fontWeight="600"
                  pointerEvents="none"
                >
                  {c.name}
                </text>
                {/* Forecast value badge */}
                <text
                  x={shape.labelX}
                  y={shape.labelY + 12}
                  textAnchor="middle"
                  fill={
                    forecast?.prediction_status === 'ongoing_episode'
                      ? '#d8b4fe'
                      : forecast?.probability !== null && forecast?.probability !== undefined
                      ? '#ffffff'
                      : '#94a3b8'
                  }
                  fontSize="10"
                  className="mono"
                  fontWeight="700"
                  pointerEvents="none"
                >
                  {forecast?.prediction_status === 'ongoing_episode'
                    ? 'ONGOING'
                    : forecast?.probability !== null && forecast?.probability !== undefined
                    ? `${(forecast.probability * 100).toFixed(1)}%`
                    : 'N/A'}
                </text>
              </g>
            );
          })}
        </svg>

        {/* Hover Floating Tooltip */}
        {hoveredCounty && (
          <div className="absolute top-6 left-6 pointer-events-none glass-panel p-3 bg-slate-900/95 border border-slate-700 rounded-lg shadow-2xl z-20 min-w-[240px]">
            <div className="flex items-center justify-between">
              <span className="font-bold text-sm text-white">{hoveredCounty.name} County</span>
              <span className="text-[11px] mono text-slate-400">FIPS {hoveredCounty.fips}</span>
            </div>
            <div className="text-xs text-slate-400 mt-0.5">
              Customers Served: {hoveredCounty.customers.toLocaleString()}
            </div>
            <div className="mt-2 pt-2 border-t border-slate-800 flex items-center justify-between">
              <span className="text-xs text-slate-300">Outage Risk (3h):</span>
              {hoveredForecast?.prediction_status === 'ongoing_episode' ? (
                <span className="px-2 py-0.5 rounded text-[11px] font-bold badge-ongoing">
                  ONGOING OUTAGE
                </span>
              ) : hoveredForecast?.probability !== null && hoveredForecast?.probability !== undefined ? (
                <span className={`px-2 py-0.5 rounded text-[11px] font-bold mono badge-${hoveredForecast.risk_band || 'low'}`}>
                  {(hoveredForecast.probability * 100).toFixed(1)}% ({hoveredForecast.risk_band?.toUpperCase()})
                </span>
              ) : (
                <span className="text-xs mono text-slate-500">Unavailable</span>
              )}
            </div>
            {hoveredForecast && (
              <div className="mt-1 text-[11px] text-slate-400">
                Status: <span className="text-slate-300">{hoveredForecast.status_reason}</span>
              </div>
            )}
          </div>
        )}
      </div>

      <div className="flex items-center justify-between text-xs text-slate-400 pt-1">
        <span>Click any county to inspect local weather features & TreeSHAP contributions</span>
        <span className="mono">Projection: Gulf Coast Corridors TX (NAD83 Zone)</span>
      </div>
    </div>
  );
};
