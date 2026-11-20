import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { CountyMetadata, PredictionPayload } from '../types';

interface RiskMapProps {
  counties: CountyMetadata[];
  forecasts: Record<string, PredictionPayload>;
  selectedFips: string;
  onSelectCounty: (fips: string) => void;
  dataSourceMode?: 'beryl_replay' | 'live_noaa';
}

// Elevation and geographic metadata per Texas Gulf Coast County
export const COUNTY_GEOGRAPHY: Record<
  string,
  { elevationFt: number; terrain: string; coastal: boolean; bounds: [[number, number], [number, number]] }
> = {
  // Harris (Houston)
  '48201': {
    elevationFt: 43,
    terrain: 'Alluvial coastal plain & urban sprawl',
    coastal: false,
    bounds: [[29.50, -95.85], [30.15, -94.95]],
  },
  // Galveston
  '48167': {
    elevationFt: 7,
    terrain: 'Barrier island, coastal marsh & bay',
    coastal: true,
    bounds: [[29.10, -95.25], [29.60, -94.65]],
  },
  // Brazoria (Landfall corridor)
  '48039': {
    elevationFt: 25,
    terrain: 'Coastal prairie & river delta basin',
    coastal: true,
    bounds: [[28.85, -95.85], [29.45, -95.10]],
  },
  // Fort Bend
  '48157': {
    elevationFt: 82,
    terrain: 'Brazos River terrace & prairie',
    coastal: false,
    bounds: [[29.25, -96.10], [29.80, -95.45]],
  },
  // Montgomery (Woodlands / Conroe)
  '48339': {
    elevationFt: 260,
    terrain: 'Piney Woods upland hills',
    coastal: false,
    bounds: [[30.05, -95.85], [30.55, -95.15]],
  },
  // Liberty
  '48291': {
    elevationFt: 45,
    terrain: 'Trinity River bottomlands & pine flatwoods',
    coastal: false,
    bounds: [[29.85, -95.15], [30.50, -94.50]],
  },
  // Chambers
  '48071': {
    elevationFt: 15,
    terrain: 'Trinity Bay marsh & coastal flats',
    coastal: true,
    bounds: [[29.45, -94.95], [29.95, -94.35]],
  },
  // Waller
  '48473': {
    elevationFt: 215,
    terrain: 'Rolling blackland prairie & Brazos terrace',
    coastal: false,
    bounds: [[29.80, -96.20], [30.25, -95.75]],
  },
  // Wharton (Held-out transfer)
  '48481': {
    elevationFt: 110,
    terrain: 'Colorado River plain & agricultural prairie',
    coastal: false,
    bounds: [[29.05, -96.55], [29.55, -95.90]],
  },
  // Matagorda (Beryl Landfall Center)
  '48321': {
    elevationFt: 12,
    terrain: 'Matagorda Bay shoreline & delta salt marsh',
    coastal: true,
    bounds: [[28.50, -96.35], [29.10, -95.65]],
  },
};

export const RiskMap: React.FC<RiskMapProps> = ({
  counties,
  forecasts,
  selectedFips,
  onSelectCounty,
  dataSourceMode = 'beryl_replay',
}) => {
  const [mapViewMode, setMapViewMode] = useState<'osm' | 'svg'>('osm');
  const [tileTheme, setTileTheme] = useState<'dark' | 'topo'>('dark');
  const [hoveredFips, setHoveredFips] = useState<string | null>(null);

  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const geoLayerGroupRef = useRef<L.LayerGroup | null>(null);

  // Helper to get color codes based on probability & state
  const getRiskColors = (fips: string, isSelected: boolean) => {
    const f = forecasts[fips];
    if (!f) {
      return { fill: '#1e293b', stroke: '#475569', color: 'slate', text: 'Low' };
    }
    if (f.prediction_status === 'ongoing_episode') {
      return {
        fill: isSelected ? '#a855f7' : '#9333ea',
        stroke: '#d8b4fe',
        color: 'purple',
        text: 'Blackout Active',
      };
    }
    const p = f.probability ?? 0;
    if (p >= 0.40) {
      return {
        fill: isSelected ? '#ef4444' : '#dc2626',
        stroke: '#fca5a5',
        color: 'rose',
        text: `${(p * 100).toFixed(0)}% High`,
      };
    }
    if (p >= 0.15) {
      return {
        fill: isSelected ? '#f59e0b' : '#d97706',
        stroke: '#fde68a',
        color: 'amber',
        text: `${(p * 100).toFixed(0)}% Watch`,
      };
    }
    return {
      fill: isSelected ? '#10b981' : '#059669',
      stroke: '#a7f3d0',
      color: 'emerald',
      text: `${(p * 100).toFixed(0)}% Low`,
    };
  };

  // Initialize and update Leaflet Map
  useEffect(() => {
    if (mapViewMode !== 'osm' || !mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      // Free OpenStreetMap CartoDB Dark Matter / Topo tiles
      const map = L.map(mapContainerRef.current, {
        center: [29.55, -95.45], // Texas Gulf Coast center
        zoom: 8.4,
        minZoom: 7,
        maxZoom: 13,
        zoomControl: true,
        attributionControl: false,
      });

      mapInstanceRef.current = map;
      geoLayerGroupRef.current = L.layerGroup().addTo(map);

      // Attribution small in bottom right
      L.control
        .attribution({ position: 'bottomright', prefix: false })
        .addAttribution('© <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a> | CartoDB')
        .addTo(map);
    }

    const map = mapInstanceRef.current;
    if (!map) return;

    // Tile Layer: CartoDB Dark Matter or OpenTopoMap (both completely free & keyless)
    map.eachLayer((layer) => {
      if (layer instanceof L.TileLayer) {
        map.removeLayer(layer);
      }
    });

    const tileUrl =
      tileTheme === 'topo'
        ? 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png'
        : 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png';

    L.tileLayer(tileUrl, {
      subdomains: 'abcd',
      maxZoom: 19,
    }).addTo(map);

    // Refresh County Polygons & Markers
    if (geoLayerGroupRef.current) {
      geoLayerGroupRef.current.clearLayers();

      counties.forEach((c) => {
        const geo = COUNTY_GEOGRAPHY[c.fips];
        const isSelected = c.fips === selectedFips;
        const style = getRiskColors(c.fips, isSelected);
        const forecast = forecasts[c.fips];

        if (geo) {
          // Render County Boundary Rectangle / Bounding Box
          const bounds: L.LatLngBoundsExpression = geo.bounds;
          const rect = L.rectangle(bounds, {
            color: style.stroke,
            weight: isSelected ? 3 : 1.5,
            fillColor: style.fill,
            fillOpacity: isSelected ? 0.45 : 0.25,
            dashArray: isSelected ? undefined : '4, 4',
          });

          rect.on('click', () => {
            onSelectCounty(c.fips);
          });

          rect.on('mouseover', () => {
            setHoveredFips(c.fips);
            rect.setStyle({ fillOpacity: 0.55, weight: 3 });
          });

          rect.on('mouseout', () => {
            setHoveredFips(null);
            rect.setStyle({ fillOpacity: isSelected ? 0.45 : 0.25, weight: isSelected ? 3 : 1.5 });
          });

          geoLayerGroupRef.current?.addLayer(rect);
        }

        // Custom HTML Marker showing County Name, Elevation & Outage Probability
        const markerHtml = `
          <div style="
            background: rgba(7, 11, 20, 0.88);
            border: 1px solid ${style.stroke};
            border-radius: 8px;
            padding: 4px 8px;
            color: #f1f5f9;
            font-family: ui-monospace, monospace;
            font-size: 11px;
            cursor: pointer;
            box-shadow: 0 4px 12px rgba(0,0,0,0.6);
            white-space: nowrap;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 1px;
            transform: translate(-50%, -50%);
            ${isSelected ? 'ring: 2px solid #38bdf8; outline: 2px solid #38bdf8;' : ''}
          ">
            <div style="font-weight: 700; color: #fff;">${c.name}</div>
            <div style="font-size: 9px; color: #94a3b8;">${geo ? `${geo.elevationFt} ft alt` : ''} • ${c.lat.toFixed(2)}°N</div>
            <div style="font-size: 10px; font-weight: 800; color: ${style.stroke}; margin-top: 1px;">
              ${style.text}
            </div>
          </div>
        `;

        const icon = L.divIcon({
          html: markerHtml,
          className: 'custom-map-pill',
          iconSize: [110, 48],
          iconAnchor: [55, 24],
        });

        const marker = L.marker([c.lat, c.lon], { icon });
        marker.on('click', () => onSelectCounty(c.fips));
        geoLayerGroupRef.current?.addLayer(marker);
      });

      // Add Hurricane Beryl Landfall Eye Indicator if in Beryl mode
      if (dataSourceMode === 'beryl_replay') {
        const eyeMarkerHtml = `
          <div style="position: relative; width: 32px; height: 32px; display: flex; align-items: center; justify-content: center;">
            <div style="position: absolute; width: 32px; height: 32px; border-radius: 50%; background: rgba(239, 68, 68, 0.4); animation: ping 1.5s cubic-bezier(0, 0, 0.2, 1) infinite;"></div>
            <div style="position: absolute; width: 18px; height: 18px; border-radius: 50%; background: #ef4444; border: 2px solid #fff; box-shadow: 0 0 10px #ef4444;"></div>
            <span style="position: absolute; top: -16px; font-size: 9px; font-family: monospace; font-weight: 800; color: #f87171; white-space: nowrap; background: rgba(0,0,0,0.7); padding: 1px 4px; border-radius: 4px;">
              LANDFALL EYE (Cat 1)
            </span>
          </div>
        `;
        const eyeIcon = L.divIcon({
          html: eyeMarkerHtml,
          className: 'eye-indicator',
          iconSize: [32, 32],
          iconAnchor: [16, 16],
        });
        const eyeMarker = L.marker([28.70, -95.95], { icon: eyeIcon });
        geoLayerGroupRef.current?.addLayer(eyeMarker);
      }
    }
  }, [mapViewMode, tileTheme, counties, forecasts, selectedFips, dataSourceMode, onSelectCounty]);

  const selectedCounty = counties.find((c) => c.fips === selectedFips) || counties[0];
  const selectedGeo = COUNTY_GEOGRAPHY[selectedFips] || { elevationFt: 43, terrain: 'Coastal Plain', coastal: false };
  const selectedForecast = forecasts[selectedFips];

  return (
    <div className="glass-panel p-5 flex flex-col gap-3 relative" data-tour="risk-map">
      {/* Map Header with GIS Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-white/[0.08]">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-bold text-white tracking-tight flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-sky-400 animate-pulse" />
              Texas Gulf Coast GIS Risk Map
            </h2>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-sky-950/80 text-sky-400 border border-sky-800/50">
              OpenStreetMap + Topo Engine
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            Geographic topography, live coordinates & elevation. Click any county boundary to inspect risk attribution.
          </p>
        </div>

        {/* View Toggle & Theme Selector */}
        <div className="flex items-center gap-2 flex-shrink-0">
          <div className="flex items-center bg-slate-900/90 rounded-lg p-0.5 border border-white/[0.08] text-xs">
            <button
              onClick={() => setMapViewMode('osm')}
              className={`px-2.5 py-1 rounded font-semibold transition-all ${
                mapViewMode === 'osm' ? 'bg-sky-500/20 text-sky-300 border border-sky-500/40' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              🗺️ GIS Map API
            </button>
            <button
              onClick={() => setMapViewMode('svg')}
              className={`px-2.5 py-1 rounded font-semibold transition-all ${
                mapViewMode === 'svg' ? 'bg-sky-500/20 text-sky-300 border border-sky-500/40' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              📐 Tactical Grid
            </button>
          </div>

          {mapViewMode === 'osm' && (
            <button
              onClick={() => setTileTheme(tileTheme === 'dark' ? 'topo' : 'dark')}
              className="px-2.5 py-1 rounded-lg text-xs font-mono font-medium border bg-slate-900/90 hover:bg-slate-800 text-slate-300 border-white/[0.08] transition-all"
              title="Toggle between Dark Satellite Matter and OpenTopoMap Elevation Contours"
            >
              {tileTheme === 'dark' ? '🏔️ Topo View' : '🌑 Dark View'}
            </button>
          )}
        </div>
      </div>

      {/* Main Map Container */}
      <div className="relative w-full rounded-xl overflow-hidden border border-white/[0.08] shadow-inner bg-slate-950 min-h-[460px] flex items-center justify-center">
        {mapViewMode === 'osm' ? (
          <div ref={mapContainerRef} className="w-full h-[460px] z-10" />
        ) : (
          /* SVG Tactical Radar Fallback View */
          <div className="w-full flex items-center justify-center p-3">
            <svg viewBox="0 0 740 500" className="w-full max-w-3xl h-auto select-none">
              <defs>
                <pattern id="radarGrid" width="40" height="40" patternUnits="userSpaceOnUse">
                  <line x1="0" y1="0" x2="40" y2="0" stroke="rgba(56, 189, 248, 0.05)" strokeWidth="1" />
                  <line x1="0" y1="0" x2="0" y2="40" stroke="rgba(56, 189, 248, 0.05)" strokeWidth="1" />
                </pattern>
              </defs>
              <rect width="740" height="500" fill="url(#radarGrid)" />

              {/* Concentric rings */}
              <circle cx="245" cy="435" r="120" fill="none" stroke="rgba(56, 189, 248, 0.08)" strokeWidth="1" strokeDasharray="3 3" />
              <circle cx="245" cy="435" r="240" fill="none" stroke="rgba(56, 189, 248, 0.06)" strokeWidth="1" strokeDasharray="3 3" />

              {/* Coordinates Grid */}
              <line x1="60" y1="120" x2="700" y2="120" stroke="rgba(255,255,255,0.06)" strokeDasharray="4 4" />
              <text x="690" y="115" fill="rgba(255,255,255,0.3)" fontSize="10" className="mono">30.0°N</text>
              <line x1="60" y1="280" x2="700" y2="280" stroke="rgba(255,255,255,0.06)" strokeDasharray="4 4" />
              <text x="690" y="275" fill="rgba(255,255,255,0.3)" fontSize="10" className="mono">29.0°N</text>

              {counties.map((c) => {
                const geo = COUNTY_GEOGRAPHY[c.fips];
                const isSelected = c.fips === selectedFips;
                const style = getRiskColors(c.fips, isSelected);

                return (
                  <g
                    key={c.fips}
                    onClick={() => onSelectCounty(c.fips)}
                    className="cursor-pointer transition-all duration-200"
                  >
                    <circle
                      cx={(c.lon + 96.5) * 450}
                      cy={(30.6 - c.lat) * 400}
                      r={isSelected ? 42 : 36}
                      fill={style.fill}
                      fillOpacity={isSelected ? 0.6 : 0.35}
                      stroke={style.stroke}
                      strokeWidth={isSelected ? 3 : 1.5}
                    />
                    <text
                      x={(c.lon + 96.5) * 450}
                      y={(30.6 - c.lat) * 400 - 8}
                      textAnchor="middle"
                      fill="#fff"
                      fontSize="12"
                      fontWeight="bold"
                    >
                      {c.name}
                    </text>
                    <text
                      x={(c.lon + 96.5) * 450}
                      y={(30.6 - c.lat) * 400 + 8}
                      textAnchor="middle"
                      fill={style.stroke}
                      fontSize="11"
                      className="mono"
                      fontWeight="bold"
                    >
                      {style.text}
                    </text>
                    <text
                      x={(c.lon + 96.5) * 450}
                      y={(30.6 - c.lat) * 400 + 20}
                      textAnchor="middle"
                      fill="#94a3b8"
                      fontSize="9"
                      className="mono"
                    >
                      {geo?.elevationFt}ft • {c.lat.toFixed(1)}°N
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        )}

        {/* Floating Geographic HUD Inspector (Top Left of Map) */}
        <div className="absolute top-3 left-3 z-[400] bg-slate-950/85 backdrop-blur-md border border-white/[0.12] rounded-xl p-3 shadow-2xl max-w-xs flex flex-col gap-1.5 text-xs pointer-events-none">
          <div className="flex items-center justify-between gap-3">
            <span className="font-extrabold text-white text-sm">{selectedCounty.name} County</span>
            <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-sky-950/70 text-sky-300 border border-sky-800/40">
              FIPS {selectedCounty.fips}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-[11px] mono text-slate-300 pt-1 border-t border-white/10">
            <div>
              <span className="text-slate-500">Latitude:</span> {selectedCounty.lat.toFixed(3)}°N
            </div>
            <div>
              <span className="text-slate-500">Longitude:</span> {Math.abs(selectedCounty.lon).toFixed(3)}°W
            </div>
            <div>
              <span className="text-slate-500">Elevation:</span>{' '}
              <span className="text-emerald-400 font-bold">{selectedGeo.elevationFt} ft</span> MSL
            </div>
            <div>
              <span className="text-slate-500">Zone:</span> {selectedGeo.coastal ? 'Coastal Surge' : 'Inland'}
            </div>
          </div>

          <div className="text-[10px] text-slate-400 italic pt-1 border-t border-white/10">
            {selectedGeo.terrain}
          </div>
        </div>

        {/* Floating Legend (Bottom Left of Map) */}
        <div className="absolute bottom-3 left-3 z-[400] bg-slate-950/85 backdrop-blur-md border border-white/[0.12] rounded-xl px-3 py-2 shadow-2xl flex items-center gap-3 text-xs font-mono text-slate-300 pointer-events-none">
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" /> &lt;15% Low
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500" /> 15–40% Watch
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500" /> ≥40% High
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-purple-500" /> Blackout
          </span>
        </div>
      </div>
    </div>
  );
};
