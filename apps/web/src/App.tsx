import React, { useEffect, useState, useCallback, useMemo } from 'react';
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
import { OnboardingTour, TourStep } from './components/OnboardingTour';
import { AlertBanner, AlertNotificationItem } from './components/AlertBanner';
import { soundManager } from './utils/soundManager';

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
  const [isTourOpen, setIsTourOpen] = useState<boolean>(false);
  const [dataSourceMode, setDataSourceMode] = useState<'beryl_replay' | 'live_noaa'>('beryl_replay');
  const [isMuted, setIsMuted] = useState<boolean>(() => soundManager.getMuted());
  const [currentAlert, setCurrentAlert] = useState<AlertNotificationItem | null>(null);
  const previousAlertLevelRef = React.useRef<'none' | 'watch' | 'high'>('none');

  const activeRunId = dataSourceMode === 'live_noaa' ? 'live_noaa_feed' : `beryl_replay_${selectedScenario}`;

  // Onboarding Guided Tour Steps
  const tourSteps: TourStep[] = useMemo(
    () => [
      {
        targetSelector: '[data-tour="nav-tabs"]',
        title: 'Operations & Research Views',
        description:
          'Switch seamlessly between real-time emergency Operations and rigorous ML Research & Calibration benchmarks.',
        placement: 'bottom',
        actionBefore: () => setActiveTab('operations'),
      },
      {
        targetSelector: '[data-tour="replay-controls"]',
        title: 'Priority-Queue Simulation Replay',
        description:
          'Step hour-by-hour through Hurricane Beryl using a discrete-event priority queue, or inject +120m telemetry delays to test resilience.',
        placement: 'bottom',
        actionBefore: () => setActiveTab('operations'),
      },
      {
        targetSelector: '[data-tour="risk-map"]',
        title: 'Interactive Spatial Risk Map',
        description:
          'Visualizes the 10-county Texas corridor. Polygons display calibrated failure probabilities. Click any county to inspect local conditions.',
        placement: 'right',
        actionBefore: () => setActiveTab('operations'),
      },
      {
        targetSelector: '[data-tour="explainability-panel"]',
        title: 'TreeSHAP Attribution Waterfall',
        description:
          'Game-theoretic transparency: see exactly which physical factors (wind gusts, rainfall, neighbor grid stress) drove the forecast.',
        placement: 'left',
        actionBefore: () => setActiveTab('operations'),
      },
      {
        targetSelector: '[data-tour="timeline-panel"]',
        title: 'Early Warning Lead Time',
        description:
          'Tracks how the 40% alert threshold is breached 3 hours before actual outage onset, providing time to stage repair crews.',
        placement: 'top',
        actionBefore: () => setActiveTab('operations'),
      },
      {
        targetSelector: '[data-tour="research-dashboard"]',
        title: 'Model Benchmarks & Generalization',
        description:
          'Inspect empirical validation tables, PR-AUC gains, Isotonic calibration curves, and fault tolerance stress test results.',
        placement: 'bottom',
        actionBefore: () => setActiveTab('research'),
      },
    ],
    []
  );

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

      // Check if user has seen onboarding tour before
      try {
        const hasSeenTour = localStorage.getItem('gridguardian_tour_seen');
        if (!hasSeenTour) {
          // Slight delay so DOM elements have rendered
          setTimeout(() => {
            setIsTourOpen(true);
          }, 800);
        }
      } catch (e) {
        console.warn('localStorage not accessible:', e);
      }
    }
    loadInitialData();
  }, []);

  // Listen for manual Test Alarm triggers from Navbar or examiner buttons
  useEffect(() => {
    const handleTestAlarm = (e: any) => {
      const type = e.detail?.type || 'soft';
      if (type === 'serious') {
        soundManager.playSeriousAlarm();
        setCurrentAlert({
          id: `test_serious_${Date.now()}`,
          level: 'high',
          title: '🚨 MANUAL TEST: CRITICAL RED ALARM',
          message: 'Audible test of Category 1 storm failure alert. Serious alarm siren active.',
          counties: ['Harris County (Houston)', 'Galveston County', 'Brazoria County'],
          timestamp: new Date().toISOString(),
          probability: 0.88,
        });
      } else {
        soundManager.playSoftAlarm();
        setCurrentAlert({
          id: `test_soft_${Date.now()}`,
          level: 'watch',
          title: '🔔 MANUAL TEST: ELEVATED WATCH ALARM',
          message: 'Audible test of approaching squall line notification. Soft chime alarm active.',
          counties: ['Galveston County', 'Matagorda County'],
          timestamp: new Date().toISOString(),
          probability: 0.28,
        });
      }
    };

    window.addEventListener('gridguardian:test_alarm', handleTestAlarm);
    return () => window.removeEventListener('gridguardian:test_alarm', handleTestAlarm);
  }, []);

  // Fetch forecast snapshots for the current replay state
  const loadForecastsForTime = useCallback(async (targetTime?: string) => {
    try {
      const preds = await fetchForecasts(
        activeRunId,
        targetTime || replayState?.current_replay_time
      );
      const dict: Record<string, PredictionPayload> = {};
      const highCounties: string[] = [];
      const watchCounties: string[] = [];
      let maxProb = 0;

      preds.forEach((p) => {
        dict[p.county_fips] = p;
        const cName = counties.find((c) => c.fips === p.county_fips)?.name || p.county_fips;
        if (p.probability && p.probability > maxProb) {
          maxProb = p.probability;
        }

        if (p.risk_band === 'high' || p.prediction_status === 'ongoing_episode' || (p.probability && p.probability >= 0.40)) {
          highCounties.push(cName);
        } else if (p.risk_band === 'watch' || (p.probability && p.probability >= 0.15)) {
          watchCounties.push(cName);
        }
      });
      setForecasts(dict);

      // Determine highest active alert level
      let currentLevel: 'none' | 'watch' | 'high' = 'none';
      if (highCounties.length > 0) {
        currentLevel = 'high';
      } else if (watchCounties.length > 0) {
        currentLevel = 'watch';
      }

      // Check for alert state transition or initial alert arrival (only if not permanently silenced)
      if (currentLevel !== 'none' && !soundManager.isSilenced()) {
        const isEscalation =
          previousAlertLevelRef.current !== currentLevel ||
          (currentLevel === 'high' && highCounties.length !== (currentAlert?.counties?.length || 0));

        if (isEscalation) {
          if (currentLevel === 'high') {
            soundManager.playSeriousAlarm();
            setCurrentAlert({
              id: `alert_high_${Date.now()}`,
              level: 'high',
              title: `CRITICAL GRID OUTAGE RISK (${(maxProb * 100).toFixed(0)}%)`,
              message: `Severe line tripping and storm damage predicted across ${highCounties.length} counties. Immediate prepositioning advised.`,
              counties: highCounties,
              timestamp: targetTime || new Date().toISOString(),
              probability: maxProb,
            });
          } else {
            soundManager.playSoftAlarm();
            setCurrentAlert({
              id: `alert_watch_${Date.now()}`,
              level: 'watch',
              title: `Elevated Storm Watch (${(maxProb * 100).toFixed(0)}%)`,
              message: `Squall lines and barometric drops detected. Watch status issued across ${watchCounties.length} counties.`,
              counties: watchCounties,
              timestamp: targetTime || new Date().toISOString(),
              probability: maxProb,
            });
          }
        }
      } else {
        // Returned to normal conditions
        if (previousAlertLevelRef.current !== 'none') {
          soundManager.stopAll();
          setCurrentAlert(null);
        }
      }
      previousAlertLevelRef.current = currentLevel;
    } catch (err) {
      console.warn('Failed to fetch forecasts:', err);
    }
  }, [activeRunId, replayState?.current_replay_time, counties, currentAlert?.counties?.length]);

  useEffect(() => {
    loadForecastsForTime();
  }, [loadForecastsForTime]);

  // Continuous Fast-Forward playback ref
  const playbackIntervalRef = React.useRef<any>(null);

  // Replay Actions
  const handleStep = async () => {
    const updated = await controlReplay(activeRunId, 'step');
    if (updated) {
      setReplayState(updated);
      loadForecastsForTime(updated.current_replay_time);
    } else {
      // In synthetic mode, advance local replay state and immediately update forecasts
      setReplayState((prev) => {
        if (!prev) return null;
        const cur = new Date(prev.current_replay_time);
        cur.setHours(cur.getHours() + 1);
        const nextTimeIso = cur.toISOString();
        loadForecastsForTime(nextTimeIso);
        return {
          ...prev,
          current_step: prev.current_step + 1,
          current_replay_time: nextTimeIso,
        };
      });
    }
  };

  const handleRunAll = () => {
    if (playbackIntervalRef.current) return;
    setReplayState((prev) => prev ? { ...prev, clock_state: 'running' } : null);
    playbackIntervalRef.current = setInterval(() => {
      setReplayState((prev) => {
        if (!prev) return null;
        if (prev.current_step >= prev.total_steps) {
          clearInterval(playbackIntervalRef.current);
          playbackIntervalRef.current = null;
          return { ...prev, clock_state: 'completed' };
        }
        const cur = new Date(prev.current_replay_time);
        cur.setHours(cur.getHours() + 1);
        const nextTimeIso = cur.toISOString();
        loadForecastsForTime(nextTimeIso);
        return {
          ...prev,
          current_step: prev.current_step + 1,
          current_replay_time: nextTimeIso,
        };
      });
    }, 700);
  };

  const handlePause = () => {
    if (playbackIntervalRef.current) {
      clearInterval(playbackIntervalRef.current);
      playbackIntervalRef.current = null;
    }
    setReplayState((prev) => prev ? { ...prev, clock_state: 'paused' } : null);
  };

  const handleReset = async () => {
    if (playbackIntervalRef.current) {
      clearInterval(playbackIntervalRef.current);
      playbackIntervalRef.current = null;
    }

    const isDelayed = selectedScenario === 'delayed_weather_120m';
    const isMissing = selectedScenario === 'missing_weather';
    const initialStartTime = '2024-07-06T00:00:00Z';

    const newState = await createReplay({
      run_id: activeRunId,
      scenario_id: selectedScenario,
      weather_delay_minutes: isDelayed ? 120 : 0,
      simulate_missing_weather: isMissing,
    });

    if (newState) {
      setReplayState(newState);
      loadForecastsForTime(newState.current_replay_time);
    } else {
      // Synthetic fallback initialization back to hour 0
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
        current_replay_time: initialStartTime,
        start_time: '2024-07-06T00:00:00Z',
        end_time: '2024-07-09T00:00:00Z',
        step_size_hours: 1,
        speed_multiplier: 1.0,
        total_steps: 72,
        current_step: 0,
      });
      loadForecastsForTime(initialStartTime);
    }
  };

  // Scenario Change Handler
  const handleSelectScenario = (scenId: string) => {
    setSelectedScenario(scenId);
  };

  const selectedCounty = counties.find((c) => c.fips === selectedFips) || counties[0];
  const selectedForecast = forecasts[selectedFips] || null;

  return (
    <div className="min-h-screen w-full max-w-full overflow-x-clip bg-[#070b14] text-slate-100 flex flex-col font-sans">
      <Navbar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onStartTour={() => {
          setActiveTab('operations');
          setIsTourOpen(true);
        }}
        dataSourceMode={dataSourceMode}
        onToggleMode={(newMode) => {
          setDataSourceMode(newMode);
        }}
        isMuted={isMuted}
        onToggleMute={() => {
          const next = !isMuted;
          setIsMuted(next);
          soundManager.setMuted(next);
        }}
      />

      {/* Floating Audio Alert Banner Notification: Strictly suppressed on Benchmarks tab */}
      {activeTab === 'operations' && !soundManager.isSilenced() && (
        <AlertBanner
          currentAlert={currentAlert}
          onDismiss={() => {
            const count = soundManager.registerDismissal();
            if (count >= 2) {
              setIsMuted(true);
            }
            setCurrentAlert(null);
          }}
          isMuted={isMuted}
          onToggleMute={() => {
            const next = !isMuted;
            setIsMuted(next);
            soundManager.setMuted(next);
            if (!next) {
              soundManager.resetDismissals();
            }
          }}
        />
      )}

      <main className="max-w-7xl mx-auto w-full min-w-0 p-3 sm:p-6 flex flex-col gap-4 sm:gap-6 flex-1">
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
              isLiveMode={dataSourceMode === 'live_noaa'}
            />

            {/* Split Grid: Interactive Map + TreeSHAP Explainability Panel */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 sm:gap-6 min-w-0">
              <div className="lg:col-span-7 min-w-0">
                <RiskMap
                  counties={counties}
                  forecasts={forecasts}
                  selectedFips={selectedFips}
                  onSelectCounty={setSelectedFips}
                  dataSourceMode={dataSourceMode}
                />
              </div>
              <div className="lg:col-span-5 min-w-0">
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
              dataSourceMode={dataSourceMode}
            />
          </>
        ) : (
          /* Research Evaluation & Metrics Dashboard */
          <ResearchDashboard
            metrics={metrics}
            stressBenchmark={stressBenchmark}
            dataSourceMode={dataSourceMode}
            onToggleMode={setDataSourceMode}
            forecasts={forecasts}
            counties={counties}
          />
        )}
      </main>

      {/* Interactive Onboarding Tour Modal */}
      <OnboardingTour
        isOpen={isTourOpen}
        onClose={() => {
          setIsTourOpen(false);
          try {
            localStorage.setItem('gridguardian_tour_seen', 'true');
          } catch (e) {
            // ignore
          }
        }}
        steps={tourSteps}
      />

      <footer className="border-t border-slate-800/80 py-3.5 px-4 sm:px-6 text-center text-[11px] sm:text-xs text-slate-500 mono">
        GridGuardian v1.0.0 — Hurricane Beryl (AL022024) Gulf Coast Pilot — ERCOT & NOAA GHCNh Integrated Telemetry
      </footer>
    </div>
  );
};
