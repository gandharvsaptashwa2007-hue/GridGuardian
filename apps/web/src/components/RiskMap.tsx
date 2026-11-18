import React, { useState } from 'react';
import { CountyMetadata, PredictionPayload } from '../types';

interface RiskMapProps {
  counties: CountyMetadata[];
  forecasts: Record<string, PredictionPayload>;
  selectedFips: string;
  onSelectCounty: (fips: string) => void;
}

interface CountyGeoShape {
  fips: string;
  path: string;
  labelX: number;
  labelY: number;
}

const COUNTY_SHAPES: Record<string, CountyGeoShape> = {
  // Montgomery (North - Conroe / Woodlands)
  '48339': {
    fips: '48339',
    path: 'M 345,50 L 500,50 L 500,150 L 345,150 Z',
    labelX: 422,
    labelY: 96,
  },
  // Waller (Northwest)
  '48473': {
    fips: '48473',
    path: 'M 230,110 L 340,110 L 340,225 L 230,225 Z',
    labelX: 285,
    labelY: 165,
  },
  // Harris (Center Metropolitan Hub - Houston)
  '48201': {
    fips: '48201',
    path: 'M 345,155 L 515,155 L 515,260 L 380,260 L 380,230 L 345,230 Z',
    labelX: 430,
    labelY: 205,
  },
  // Liberty (Northeast)
  '48291': {
    fips: '48291',
    path: 'M 520,70 L 660,70 L 660,195 L 520,195 Z',
    labelX: 590,
    labelY: 130,
  },
  // Chambers (East - Galveston Bay upper shoreline)
  '48071': {
    fips: '48071',
    path: 'M 520,200 L 660,200 L 625,295 L 520,295 Z',
    labelX: 585,
    labelY: 245,
  },
  // Fort Bend (Southwest of Harris - Sugar Land)
  '48157': {
    fips: '48157',
    path: 'M 230,230 L 375,230 L 375,325 L 230,325 Z',
    labelX: 302,
    labelY: 275,
  },
  // Galveston (Coastal Barrier Island and Bay)
  '48167': {
    fips: '48167',
    path: 'M 395,265 L 515,265 L 565,335 L 440,360 Z',
    labelX: 468,
    labelY: 308,
  },
  // Brazoria (Central Coast - Freeport / Angleton)
  '48039': {
    fips: '48039',
    path: 'M 250,330 L 390,330 L 435,420 L 250,420 Z',
    labelX: 335,
    labelY: 372,
  },
  // Wharton (Held-out Geographic Transfer West)
  '48481': {
    fips: '48481',
    path: 'M 85,245 L 225,245 L 225,360 L 85,360 Z',
    labelX: 155,
    labelY: 300,
  },
  // Matagorda (Held-out Transfer Landfall County)
  '48321': {
    fips: '48321',
    path: 'M 85,365 L 245,365 L 245,455 L 85,455 Z',
    labelX: 165,
    labelY: 410,
  },
};

export const RiskMap: React.FC<RiskMapProps> = ({
  counties,
  forecasts,
  selectedFips,
  onSelectCounty,
}) => {
  const [hoveredFips, setHoveredFips] = useState<string | null>(null);

  const getCountyStyle = (fips: string, isSelected: boolean) => {
    const forecast = forecasts[fips];
    if (!forecast) {
      return {
        fill: '#131b2e',
        stroke: '#334155',
        textFill: '#94a3b8',
        badgeBg: '#1e293b',
        badgeBorder: '#475569',
      };
    }

    if (forecast.prediction_status === 'ongoing_episode') {
      return {
        fill: isSelected ? 'rgba(168, 85, 247, 0.45)' : 'rgba(168, 85, 247, 0.25)',
        stroke: '#c084fc',
        textFill: '#e9d5ff',
        badgeBg: 'rgba(88, 28, 135, 0.7)',
        badgeBorder: '#9333ea',
      };
    }

    if (forecast.prediction_status !== 'issued' || forecast.probability === null) {
      return {
        fill: '#131b2e',
        stroke: '#334155',
        textFill: '#94a3b8',
        badgeBg: '#1e293b',
        badgeBorder: '#475569',
      };
    }

    switch (forecast.risk_band) {
      case 'high':
        return {
          fill: isSelected ? 'rgba(239, 68, 68, 0.55)' : 'rgba(239, 68, 68, 0.32)',
          stroke: '#f87171',
          textFill: '#fecaca',
          badgeBg: 'rgba(153, 27, 27, 0.75)',
          badgeBorder: '#ef4444',
        };
      case 'watch':
        return {
          fill: isSelected ? 'rgba(245, 158, 11, 0.5)' : 'rgba(245, 158, 11, 0.28)',
          stroke: '#fbbf24',
          textFill: '#fef3c7',
          badgeBg: 'rgba(146, 64, 14, 0.75)',
          badgeBorder: '#f59e0b',
        };
      case 'low':
      default:
        return {
          fill: isSelected ? 'rgba(16, 185, 129, 0.45)' : 'rgba(16, 185, 129, 0.22)',
          stroke: '#34d399',
          textFill: '#d1fae5',
          badgeBg: 'rgba(6, 95, 70, 0.75)',
          badgeBorder: '#10b981',
        };
    }
  };

  const hoveredCounty = hoveredFips ? counties.find((c) => c.fips === hoveredFips) : null;
  const hoveredForecast = hoveredFips ? forecasts[hoveredFips] : null;

  return (
    <div className="glass-panel p-5 flex flex-col gap-3 relative" data-tour="risk-map">
      {/* Streamlined, Uncluttered Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-white/[0.08]">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-bold text-white tracking-tight flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-sky-400 animate-pulse" />
              Texas Gulf Coast Outage Risk Map
            </h2>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-sky-950/80 text-sky-400 border border-sky-800/50">
              3h Horizon
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            Interactive county topology. Click any county to view TreeSHAP risk factors.
          </p>
        </div>

        {/* Clean, Non-Wrapping Horizontal Dot Legend */}
        <div className="flex items-center gap-3 text-xs font-mono bg-slate-900/90 px-3 py-1.5 rounded-lg border border-white/[0.08] flex-shrink-0">
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" /> &lt;15% Low
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500 shadow-[0_0_8px_rgba(245,158,11,0.5)]" /> 15–40% Watch
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500 shadow-[0_0_8px_rgba(239,68,68,0.5)]" /> &ge;40% High
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-purple-500 shadow-[0_0_8px_rgba(168,85,247,0.5)]" /> Outage Active
          </span>
        </div>
      </div>

      {/* Map Canvas with GIS Radar Grid Styling */}
      <div className="relative w-full flex items-center justify-center bg-gradient-to-b from-[#060b17] via-[#081022] to-[#040814] rounded-xl p-3 border border-white/[0.08] overflow-hidden shadow-inner">
        <svg viewBox="0 0 740 500" className="w-full max-w-3xl h-auto select-none">
          <defs>
            {/* Water Gradient */}
            <linearGradient id="oceanGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#08203e" stopOpacity="0.5" />
              <stop offset="50%" stopColor="#051429" stopOpacity="0.85" />
              <stop offset="100%" stopColor="#020914" stopOpacity="0.95" />
            </linearGradient>

            {/* Shoreline Glow Filter */}
            <filter id="coastalGlow" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feComposite in="SourceGraphic" in2="blur" operator="over" />
            </filter>

            {/* Hurricane eye pulse marker */}
            <radialGradient id="stormGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#ef4444" stopOpacity="0.95" />
              <stop offset="40%" stopColor="#f59e0b" stopOpacity="0.6" />
              <stop offset="100%" stopColor="#ef4444" stopOpacity="0" />
            </radialGradient>

            {/* High-Risk County Alert Pulse */}
            <radialGradient id="highRiskAura" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#ef4444" stopOpacity="0.4" />
              <stop offset="100%" stopColor="#ef4444" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Background Technical Grid Mesh */}
          <pattern id="radarGrid" width="40" height="40" patternUnits="userSpaceOnUse">
            <line x1="0" y1="0" x2="40" y2="0" stroke="rgba(56, 189, 248, 0.04)" strokeWidth="1" />
            <line x1="0" y1="0" x2="0" y2="40" stroke="rgba(56, 189, 248, 0.04)" strokeWidth="1" />
          </pattern>
          <rect width="740" height="500" fill="url(#radarGrid)" />

          {/* Radar Concentric Distance Rings from Landfall Point (245, 435) */}
          <circle cx="245" cy="435" r="120" fill="none" stroke="rgba(56, 189, 248, 0.06)" strokeWidth="1" strokeDasharray="3 3" />
          <circle cx="245" cy="435" r="240" fill="none" stroke="rgba(56, 189, 248, 0.05)" strokeWidth="1" strokeDasharray="3 3" />
          <circle cx="245" cy="435" r="360" fill="none" stroke="rgba(56, 189, 248, 0.03)" strokeWidth="1" strokeDasharray="3 3" />
          <text x="365" y="445" fill="rgba(56, 189, 248, 0.3)" fontSize="9" className="mono">50 mi</text>
          <text x="485" y="445" fill="rgba(56, 189, 248, 0.25)" fontSize="9" className="mono">100 mi</text>

          {/* Latitude & Longitude Reference Grid Lines */}
          <line x1="60" y1="120" x2="700" y2="120" stroke="rgba(255,255,255,0.06)" strokeDasharray="4 4" />
          <text x="690" y="115" fill="rgba(255,255,255,0.3)" fontSize="10" className="mono">30.0°N</text>

          <line x1="60" y1="280" x2="700" y2="280" stroke="rgba(255,255,255,0.06)" strokeDasharray="4 4" />
          <text x="690" y="275" fill="rgba(255,255,255,0.3)" fontSize="10" className="mono">29.0°N</text>

          <line x1="230" y1="40" x2="230" y2="470" stroke="rgba(255,255,255,0.06)" strokeDasharray="4 4" />
          <text x="235" y="485" fill="rgba(255,255,255,0.3)" fontSize="10" className="mono">96.0°W</text>

          <line x1="430" y1="40" x2="430" y2="470" stroke="rgba(255,255,255,0.06)" strokeDasharray="4 4" />
          <text x="435" y="485" fill="rgba(255,255,255,0.3)" fontSize="10" className="mono">95.0°W</text>

          {/* Gulf of Mexico Coastline & Bathymetry */}
          <path
            d="M 50,470 Q 180,460 250,440 T 400,370 T 520,330 T 700,260 L 700,500 L 50,500 Z"
            fill="url(#oceanGrad)"
            stroke="rgba(56, 189, 248, 0.45)"
            strokeWidth="2"
            filter="url(#coastalGlow)"
          />
          <text x="560" y="440" fill="rgba(56, 189, 248, 0.55)" fontSize="12" className="mono font-bold tracking-widest">
            GULF OF MEXICO
          </text>

          {/* Hurricane Beryl Observed Landfall Track */}
          <path
            d="M 180,500 Q 230,470 245,435 T 330,360 T 430,210"
            fill="none"
            stroke="rgba(239, 68, 68, 0.75)"
            strokeWidth="2.5"
            strokeDasharray="6 4"
          />
          
          {/* Animated Landfall Center near Matagorda Bay */}
          <circle cx="245" cy="435" r="28" fill="url(#stormGlow)" className="animate-pulse" />
          <circle cx="245" cy="435" r="14" fill="none" stroke="#ef4444" strokeWidth="1.5" />
          <circle cx="245" cy="435" r="4" fill="#ffffff" />
          <g transform="translate(255, 435)">
            <rect x="0" y="5" width="135" height="18" rx="4" fill="rgba(15, 23, 42, 0.85)" stroke="#ef4444" strokeWidth="0.8" />
            <text x="6" y="18" fill="#fca5a5" fontSize="10" className="mono font-bold">
              Landfall: Cat 1 (80mph)
            </text>
          </g>

          {/* Compass Rose / North Indicator */}
          <g transform="translate(680, 50)" className="opacity-70 pointer-events-none">
            <circle cx="0" cy="0" r="16" fill="rgba(15, 23, 42, 0.6)" stroke="rgba(255,255,255,0.2)" strokeWidth="1" />
            <polygon points="0,-12 4,0 0,-3 -4,0" fill="#38bdf8" />
            <polygon points="0,12 4,0 0,3 -4,0" fill="#64748b" />
            <text x="0" y="-15" textAnchor="middle" fill="#38bdf8" fontSize="9" className="mono font-bold">N</text>
          </g>

          {/* Counties Shapes */}
          {counties.map((c) => {
            const shape = COUNTY_SHAPES[c.fips];
            if (!shape) return null;
            const isSelected = selectedFips === c.fips;
            const isHovered = hoveredFips === c.fips;
            const style = getCountyStyle(c.fips, isSelected);
            const forecast = forecasts[c.fips];
            const isHigh = forecast?.risk_band === 'high';

            return (
              <g
                key={c.fips}
                onClick={() => onSelectCounty(c.fips)}
                onMouseEnter={() => setHoveredFips(c.fips)}
                onMouseLeave={() => setHoveredFips(null)}
                className="cursor-pointer transition-all duration-200"
              >
                {/* High-Risk County Ambient Glow */}
                {isHigh && (
                  <circle
                    cx={shape.labelX}
                    cy={shape.labelY}
                    r="45"
                    fill="url(#highRiskAura)"
                    pointerEvents="none"
                  />
                )}

                {/* County Polygon Boundary */}
                <path
                  d={shape.path}
                  fill={style.fill}
                  stroke={isSelected ? '#38bdf8' : isHovered ? '#ffffff' : style.stroke}
                  strokeWidth={isSelected ? '2.5' : isHovered ? '2' : '1.2'}
                  style={{
                    filter: isSelected
                      ? 'drop-shadow(0 0 12px rgba(56, 189, 248, 0.65))'
                      : isHovered
                      ? 'drop-shadow(0 0 8px rgba(255, 255, 255, 0.3))'
                      : undefined,
                    transition: 'all 0.2s ease',
                  }}
                />

                {/* County Name Label */}
                <text
                  x={shape.labelX}
                  y={shape.labelY - 6}
                  textAnchor="middle"
                  fill="#ffffff"
                  fontSize="12"
                  fontWeight="700"
                  letterSpacing="0.02em"
                  pointerEvents="none"
                  style={{ textShadow: '0 1px 4px rgba(0,0,0,0.8)' }}
                >
                  {c.name}
                </text>

                {/* Outage Probability Pill Badge */}
                <g transform={`translate(${shape.labelX - 32}, ${shape.labelY + 2})`}>
                  <rect
                    width="64"
                    height="16"
                    rx="8"
                    fill={style.badgeBg}
                    stroke={style.badgeBorder}
                    strokeWidth="0.8"
                    pointerEvents="none"
                  />
                  <text
                    x="32"
                    y="11.5"
                    textAnchor="middle"
                    fill={style.textFill}
                    fontSize="10"
                    className="mono font-bold"
                    pointerEvents="none"
                  >
                    {forecast?.prediction_status === 'ongoing_episode'
                      ? 'ACTIVE'
                      : forecast?.probability !== null && forecast?.probability !== undefined
                      ? `${(forecast.probability * 100).toFixed(1)}%`
                      : 'N/A'}
                  </text>
                </g>
              </g>
            );
          })}
        </svg>

        {/* Hover Tooltip Box */}
        {hoveredCounty && (
          <div className="absolute top-4 left-4 pointer-events-none glass-panel p-3.5 bg-slate-900/95 border border-sky-500/40 rounded-xl shadow-2xl z-20 min-w-[230px] backdrop-blur-md">
            <div className="flex items-center justify-between">
              <span className="font-extrabold text-sm text-white">{hoveredCounty.name} County</span>
              <span className="text-[10px] mono text-sky-400 bg-sky-950/80 px-1.5 py-0.5 rounded border border-sky-800/60">
                FIPS {hoveredCounty.fips}
              </span>
            </div>
            <div className="text-[11px] text-slate-300 mt-1">
              Active Meters: <span className="font-semibold text-white">{hoveredCounty.customers.toLocaleString()}</span>
            </div>
            <div className="mt-2 pt-2 border-t border-slate-800 flex items-center justify-between text-xs">
              <span className="text-slate-400">Predicted Outage Risk:</span>
              {hoveredForecast?.prediction_status === 'ongoing_episode' ? (
                <span className="px-2 py-0.5 rounded text-[10px] font-bold badge-ongoing">
                  ONGOING OUTAGE
                </span>
              ) : hoveredForecast?.probability !== null && hoveredForecast?.probability !== undefined ? (
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold mono badge-${hoveredForecast.risk_band || 'low'}`}>
                  {(hoveredForecast.probability * 100).toFixed(1)}% ({hoveredForecast.risk_band?.toUpperCase()})
                </span>
              ) : (
                <span className="text-slate-500 mono">N/A</span>
              )}
            </div>
          </div>
        )}
      </div>

      <div className="flex items-center justify-between text-[11px] text-slate-400 pt-1">
        <span>Click a county polygon to update TreeSHAP feature attributions</span>
        <span className="mono">Projection: NAD83 Texas South Central (EPSG:2278)</span>
      </div>
    </div>
  );
};
