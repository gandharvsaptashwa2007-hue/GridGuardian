import React, { useEffect, useState, useCallback } from 'react';
import {
  CountyMetadata,
  PredictionPayload,
  ReplayState,
  EvaluationMetrics,
  StressBenchmarkReport,
} from './types';
import {
  fetchCounties,
  fetchForecasts,
  fetchReplayStatus,
  controlReplay,
  createReplay,
  fetchEvaluationMetrics,
  fetchStressBenchmark,
  FALLBACK_COUNTIES,
} from './api/client';
import { Navbar } from './components/Navbar';
import { RiskMap } from './components/RiskMap';
import { ExplainabilityPanel } from './components/ExplainabilityPanel';
import { ReplayControls } from './components/ReplayControls';
import { ResearchDashboard } from './components/ResearchDashboard';
import { CountyTimeline } from './components/CountyTimeline';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'operations' | 'research'>('operations');
  const [counties, setCounties] = useState<CountyMetadata[]>(FALLBACK_COUNTIES);
  const [selectedFips, setSelectedFips] = useState<string>('48201'); // Harris County default
  const [forecasts, setForecasts] = useState<Record<string, PredictionPayload>>({});
  const [replayState, setReplayState] = useState<ReplayState | null>(null);
  const [selectedScenario, setSelectedScenario] = useState<string>('historical_actual');
  const [backendOnline, setBackendOnline] = useState<boolean>(true);
  const [metrics, setMetrics] = useState<EvaluationMetrics | null>(null);
  const [stressBenchmark, setStressBenchmark] = useState<StressBenchmarkReport | null>(null);

  const activeRunId = `beryl_replay_${selectedScenario}`;

  // Initial Data Ingestion
  useEffect(() => {
    async function loadInitialData() {
      try {
        const [cList, mData, sData] = await Promise.all([
          fetchCounties(),
          fetchEvaluationMetrics(),
          fetchStressBenchmark(),
        ]);
        if (cList && cList.length > 0) setCounties(cList);
        if (mData) setMetrics(mData);
        if (sData) setStressBenchmark(sData);
        setBackendOnline(true);
      } catch (err) {
        console.warn('Backend connection issue:', err);
        setBackendOnline(false);
      }
    }
    loadInitialData();
  }, []);

  // Fetch forecast snapshots for the current replay state
  const loadForecasts = useCallback(async () => {
    try {
      const preds = await fetchForecasts(
        activeRunId,
        replayState?.current_replay_time
      );
      const dict: Record<string, PredictionPayload> = {};
      preds.forEach((p) => {
        dict[p.county_fips] = p;
      });
      setForecasts(dict);
    } catch (err) {
      console.warn('Failed to fetch forecasts:', err);
    }
  }, [activeRunId, replayState?.current_replay_time]);

  useEffect(() => {
    loadForecasts();
  }, [loadForecasts]);

  // Replay Actions
  const handleStep = async () => {
    const updated = await controlReplay(activeRunId, 'step');
    if (updated) {
      setReplayState(updated);
      loadForecasts();
    } else {
      // In synthetic mode, advance local replay state
      setReplayState((prev) => {
        if (!prev) return null;
        const cur = new Date(prev.current_replay_time);
        cur.setHours(cur.getHours() + 1);
        return {
          ...prev,
          current_step: prev.current_step + 1,
          current_replay_time: cur.toISOString(),
        };
      });
    }
  };

  const handleRunAll = async () => {
    const updated = await controlReplay(activeRunId, 'run_all');
    if (updated) {
      setReplayState(updated);
      loadForecasts();
    }
  };

  const handlePause = async () => {
    const updated = await controlReplay(activeRunId, 'pause');
    if (updated) setReplayState(updated);
  };

  const handleReset = async () => {
    const isDelayed = selectedScenario === 'delayed_weather_120m';
    const isMissing = selectedScenario === 'missing_weather';

    const newState = await createReplay({
      run_id: activeRunId,
      scenario_id: selectedScenario,
      weather_delay_minutes: isDelayed ? 120 : 0,
      simulate_missing_weather: isMissing,
    });

    if (newState) {
      setReplayState(newState);
      loadForecasts();
    } else {
      // Synthetic fallback initialization
      setReplayState({
        run_id: activeRunId,
        scenario: {
          scenario_id: selectedScenario,
          name: selectedScenario,
          description: 'Historical simulation',
          weather_delay_minutes: isDelayed ? 120 : 0,
          outage_delay_minutes: 0,
          simulate_missing_weather: isMissing,
        },
        clock_state: 'initialized',
        current_replay_time: '2024-07-08T12:00:00Z',
        start_time: '2024-07-06T00:00:00Z',
        end_time: '2024-07-09T00:00:00Z',
        step_size_hours: 1,
        speed_multiplier: 1.0,
        total_steps: 72,
        current_step: 60,
      });
    }
  };

  // Scenario Change Handler
  const handleSelectScenario = (scenId: string) => {
    setSelectedScenario(scenId);
  };

  const selectedCounty = counties.find((c) => c.fips === selectedFips) || counties[0];
  const selectedForecast = forecasts[selectedFips] || null;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <Navbar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        backendOnline={backendOnline}
        activeScenarioName={
          selectedScenario === 'delayed_weather_120m'
            ? 'Degraded Telemetry (+120m Delay)'
            : selectedScenario === 'missing_weather'
            ? 'Sensor Station Blackout'
            : 'Baseline Real-Time'
        }
      />

      <main className="max-w-7xl mx-auto w-full p-6 flex flex-col gap-6 flex-1">
        {activeTab === 'operations' ? (
          <>
            {/* Replay Control Bar */}
            <ReplayControls
              replayState={replayState}
              onStep={handleStep}
              onRunAll={handleRunAll}
              onPause={handlePause}
              onReset={handleReset}
              onSelectScenario={handleSelectScenario}
              selectedScenario={selectedScenario}
            />

            {/* Split Grid: Interactive Map + TreeSHAP Explainability Panel */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              <div className="lg:col-span-7">
                <RiskMap
                  counties={counties}
                  forecasts={forecasts}
                  selectedFips={selectedFips}
                  onSelectCounty={setSelectedFips}
                />
              </div>
              <div className="lg:col-span-5">
                <ExplainabilityPanel
                  county={selectedCounty}
                  forecast={selectedForecast}
                />
              </div>
            </div>

            {/* County Historical Outage Progression & Lead Time */}
            <CountyTimeline
              county={selectedCounty}
              forecast={selectedForecast}
            />
          </>
        ) : (
          /* Research Evaluation & Metrics Dashboard */
          <ResearchDashboard
            metrics={metrics}
            stressBenchmark={stressBenchmark}
          />
        )}
      </main>

      <footer className="border-t border-slate-800/80 py-4 px-6 text-center text-xs text-slate-500 mono">
        GridGuardian v1.0.0 — Hurricane Beryl (AL022024) Gulf Coast Pilot — ERCOT & NOAA GHCNh Integrated Telemetry
      </footer>
    </div>
  );
};
