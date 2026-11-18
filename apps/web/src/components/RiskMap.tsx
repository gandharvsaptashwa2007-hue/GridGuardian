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
    labelY: 98,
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
      return { fill: '#1e293b', stroke: '#475569', textFill: '#94a3b8' };
    }

    if (forecast.prediction_status === 'ongoing_episode') {
      return {
        fill: isSelected ? 'rgba(168, 85, 247, 0.45)' : 'rgba(168, 85, 247, 0.3)',
        stroke: '#a855f7',
        textFill: '#d8b4fe',
      };
    }

    if (forecast.prediction_status !== 'issued' || forecast.probability === null) {
      return { fill: '#1e293b', stroke: '#475569', textFill: '#94a3b8' };
    }

    switch (forecast.risk_band) {
      case 'high':
        return {
          fill: isSelected ? 'rgba(239, 68, 68, 0.55)' : 'rgba(239, 68, 68, 0.35)',
          stroke: '#ef4444',
          textFill: '#fca5a5',
        };
      case 'watch':
        return {
          fill: isSelected ? 'rgba(245, 158, 11, 0.5)' : 'rgba(245, 158, 11, 0.32)',
          stroke: '#f59e0b',
          textFill: '#fcd34d',
        };
      case 'low':
      default:
        return {
          fill: isSelected ? 'rgba(16, 185, 129, 0.45)' : 'rgba(16, 185, 129, 0.28)',
          stroke: '#10b981',
          textFill: '#86efac',
        };
    }
  };

  const hoveredCounty = hoveredFips ? counties.find((c) => c.fips === hoveredFips) : null;
  const hoveredForecast = hoveredFips ? forecasts[hoveredFips] : null;

  return (
    <div className="glass-panel p-5 flex flex-col gap-3 relative">
      {/* Streamlined, Uncluttered Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-white/[0.08]">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-bold text-white tracking-tight">
              Texas Gulf Coast Outage Risk Corridor
            </h2>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-sky-950/80 text-sky-400 border border-sky-800/50">
              3h Horizon
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            Click any county to inspect local TreeSHAP drivers and staging guidance
          </p>
        </div>

        {/* Clean, Non-Wrapping Horizontal Dot Legend */}
        <div className="flex items-center gap-3 text-xs font-mono bg-slate-900/90 px-3 py-1.5 rounded-lg border border-white/[0.08] flex-shrink-0">
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" /> &lt;15% Low
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500" /> 15–40% Watch
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500" /> &ge;40% High
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-purple-500" /> Active Outage
          </span>
        </div>
      </div>

      {/* Map Canvas with GIS Styling */}
      <div className="relative w-full flex items-center justify-center bg-[#070c18] rounded-xl p-3 border border-white/[0.08] overflow-hidden">
        <svg viewBox="0 0 740 500" className="w-full max-w-3xl h-auto select-none">
          <defs>
            {/* Water Gradient */}
            <linearGradient id="oceanGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#0a192f" stopOpacity="0.4" />
              <stop offset="100%" stopColor="#040d1a" stopOpacity="0.9" />
            </linearGradient>

            {/* Hurricane eye pulse marker */}
            <radialGradient id="stormGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#ef4444" stopOpacity="0.9" />
              <stop offset="60%" stopColor="#f59e0b" stopOpacity="0.4" />
              <stop offset="100%" stopColor="#000000" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Latitude & Longitude Reference Grid Lines */}
          <line x1="60" y1="120" x2="700" y2="120" stroke="rgba(255,255,255,0.04)" strokeDasharray="4 4" />
          <text x="690" y="115" fill="rgba(255,255,255,0.2)" fontSize="10" className="mono">30.0°N</text>

          <line x1="60" y1="280" x2="700" y2="280" stroke="rgba(255,255,255,0.04)" strokeDasharray="4 4" />
          <text x="690" y="275" fill="rgba(255,255,255,0.2)" fontSize="10" className="mono">29.0°N</text>

          <line x1="230" y1="40" x2="230" y2="470" stroke="rgba(255,255,255,0.04)" strokeDasharray="4 4" />
          <text x="235" y="485" fill="rgba(255,255,255,0.2)" fontSize="10" className="mono">96.0°W</text>

          <line x1="430" y1="40" x2="430" y2="470" stroke="rgba(255,255,255,0.04)" strokeDasharray="4 4" />
          <text x="435" y="485" fill="rgba(255,255,255,0.2)" fontSize="10" className="mono">95.0°W</text>

          {/* Gulf of Mexico Coastline & Bathymetry */}
          <path
            d="M 50,470 Q 180,460 250,440 T 400,370 T 520,330 T 700,260 L 700,500 L 50,500 Z"
            fill="url(#oceanGrad)"
            stroke="rgba(56, 189, 248, 0.3)"
            strokeWidth="1.5"
          />
          <text x="560" y="440" fill="rgba(56, 189, 248, 0.4)" fontSize="12" className="mono font-semibold tracking-widest">
            GULF OF MEXICO
          </text>

          {/* Hurricane Beryl Observed Landfall Track */}
          <path
            d="M 180,500 Q 230,470 245,435 T 330,360 T 430,210"
            fill="none"
            stroke="rgba(239, 68, 68, 0.6)"
            strokeWidth="2"
            strokeDasharray="6 4"
          />
          
          {/* Landfall Marker near Matagorda Bay */}
          <circle cx="245" cy="435" r="18" fill="url(#stormGlow)" />
          <circle cx="245" cy="435" r="4" fill="#ffffff" />
          <text x="255" y="450" fill="#fca5a5" fontSize="10" className="mono font-bold">
            Landfall: Cat 1 (80mph)
          </text>

          {/* Counties Shapes */}
          {counties.map((c) => {
            const shape = COUNTY_SHAPES[c.fips];
            if (!shape) return null;
            const isSelected = selectedFips === c.fips;
            const isHovered = hoveredFips === c.fips;
            const style = getCountyStyle(c.fips, isSelected);
            const forecast = forecasts[c.fips];

            return (
              <g
                key={c.fips}
                onClick={() => onSelectCounty(c.fips)}
                onMouseEnter={() => setHoveredFips(c.fips)}
                onMouseLeave={() => setHoveredFips(null)}
                className="cursor-pointer transition-all duration-150"
              >
                <path
                  d={shape.path}
                  fill={style.fill}
                  stroke={isSelected ? '#38bdf8' : isHovered ? '#ffffff' : style.stroke}
                  strokeWidth={isSelected ? '2.5' : isHovered ? '2' : '1.2'}
                  style={{
                    filter: isSelected ? 'drop-shadow(0 0 10px rgba(56, 189, 248, 0.5))' : undefined,
                  }}
                />
                {/* County Name */}
                <text
                  x={shape.labelX}
                  y={shape.labelY - 5}
                  textAnchor="middle"
                  fill="#ffffff"
                  fontSize="12"
                  fontWeight="600"
                  pointerEvents="none"
                >
                  {c.name}
                </text>
                {/* Outage Probability Badge */}
                <text
                  x={shape.labelX}
                  y={shape.labelY + 12}
                  textAnchor="middle"
                  fill={style.textFill}
                  fontSize="11"
                  className="mono font-bold"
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

        {/* Hover Tooltip */}
        {hoveredCounty && (
          <div className="absolute top-4 left-4 pointer-events-none glass-panel p-3 bg-slate-900/95 border border-white/20 rounded-lg shadow-2xl z-20 min-w-[220px]">
            <div className="flex items-center justify-between">
              <span className="font-bold text-sm text-white">{hoveredCounty.name} County</span>
              <span className="text-[10px] mono text-slate-400">FIPS {hoveredCounty.fips}</span>
            </div>
            <div className="text-[11px] text-slate-400 mt-0.5">
              Meter Count: {hoveredCounty.customers.toLocaleString()}
            </div>
            <div className="mt-2 pt-2 border-t border-slate-800 flex items-center justify-between text-xs">
              <span className="text-slate-300">Outage Risk:</span>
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
        <span>Click a county polygon to update TreeSHAP feature attributions on the right</span>
        <span className="mono">Projection: NAD83 Texas South Central (EPSG:2278)</span>
      </div>
    </div>
  );
};
