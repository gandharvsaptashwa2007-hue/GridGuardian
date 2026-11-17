import {
  CountyMetadata,
  PredictionPayload,
  ExplanationPayload,
  ReplayState,
  EvaluationMetrics,
  StressBenchmarkReport,
} from '../types';

const API_BASE = '/api/v1';

// Default pilot counties fallback
export const FALLBACK_COUNTIES: CountyMetadata[] = [
  { fips: '48201', name: 'Harris', state: 'TX', lat: 29.857, lon: -95.393, customers: 2100000 },
  { fips: '48167', name: 'Galveston', state: 'TX', lat: 29.383, lon: -94.992, customers: 165000 },
  { fips: '48039', name: 'Brazoria', state: 'TX', lat: 29.170, lon: -95.438, customers: 185000 },
  { fips: '48157', name: 'Fort Bend', state: 'TX', lat: 29.528, lon: -95.770, customers: 320000 },
  { fips: '48339', name: 'Montgomery', state: 'TX', lat: 30.301, lon: -95.500, customers: 280000 },
  { fips: '48291', name: 'Liberty', state: 'TX', lat: 30.150, lon: -94.810, customers: 45000 },
  { fips: '48071', name: 'Chambers', state: 'TX', lat: 29.704, lon: -94.678, customers: 28000 },
  { fips: '48473', name: 'Waller', state: 'TX', lat: 30.012, lon: -95.987, customers: 26000 },
  { fips: '48481', name: 'Wharton', state: 'TX', lat: 29.280, lon: -96.220, customers: 22000 },
  { fips: '48321', name: 'Matagorda', state: 'TX', lat: 28.780, lon: -95.990, customers: 21000 },
];

export async function fetchCounties(): Promise<CountyMetadata[]> {
  try {
    const res = await fetch(`${API_BASE}/counties`);
    if (!res.ok) throw new Error(`HTTP error: ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn('Backend unavailable, using fallback county metadata:', err);
    return FALLBACK_COUNTIES;
  }
}

export async function fetchForecasts(runId?: string, asOf?: string, fips?: string): Promise<PredictionPayload[]> {
  try {
    const params = new URLSearchParams();
    if (runId) params.append('run_id', runId);
    if (asOf) params.append('as_of', asOf);
    if (fips) params.append('fips', fips);

    const res = await fetch(`${API_BASE}/forecasts?${params.toString()}`);
    if (!res.ok) throw new Error(`HTTP error: ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn('Backend unavailable, using synthetic forecast fixtures:', err);
    return [
      {
        prediction_id: 'pred_48201_20240708T120000Z',
        run_id: runId || 'beryl_replay_01',
        scenario_id: 'historical_actual',
        county_fips: '48201',
        issue_time: asOf || '2024-07-08T12:00:00Z',
        valid_until: '2024-07-08T15:00:00Z',
        horizon_hours: 3,
        probability: 0.725,
        risk_band: 'high',
        prediction_status: 'issued',
        data_quality: 'ok',
        status_reason: 'Hurricane Beryl eyewall approach with severe barometric drop',
        latest_input_time: '2024-07-08T11:45:00Z',
        max_input_age_minutes: 15.0,
        model_version: 'v1.0.0',
        feature_schema_version: 'v1.0',
        policy_version: 'policy_v1',
        mode: 'historical_replay',
        explanation: {
          explanation_id: 'exp_pred_48201_20240708T120000Z',
          target_model_version: 'v1.0.0',
          scale: 'log_odds',
          base_value: -2.388,
          explanation_quality: 'ok',
          other_features_residual: 0.045,
          top_contributions: [
            { feature_name: 'neighbor_wind_gust_max', display_name: 'Neighbor Peak Wind Gust', feature_group: 'neighborhood', feature_value: 32.5, attribution: 0.884 },
            { feature_name: 'pressure_trend_3h', display_name: 'Pressure Drop (3h)', feature_group: 'pressure_temp', feature_value: -7.2, attribution: 0.712 },
            { feature_name: 'wind_gust', display_name: 'Local Wind Gust', feature_group: 'wind', feature_value: 28.4, attribution: 0.651 },
            { feature_name: 'recent_outage_max_below_thresh', display_name: 'Sub-threshold Outages (6h)', feature_group: 'history', feature_value: 48, attribution: 0.421 },
            { feature_name: 'precipitation_sum_3h', display_name: 'Rain Accumulation (3h)', feature_group: 'precipitation', feature_value: 38.5, attribution: 0.312 },
          ],
        },
      },
      {
        prediction_id: 'pred_48167_20240708T120000Z',
        run_id: runId || 'beryl_replay_01',
        scenario_id: 'historical_actual',
        county_fips: '48167',
        issue_time: asOf || '2024-07-08T12:00:00Z',
        valid_until: '2024-07-08T15:00:00Z',
        horizon_hours: 3,
        probability: null,
        risk_band: null,
        prediction_status: 'ongoing_episode',
        data_quality: 'ok',
        status_reason: 'County already in sustained outage episode (5,420 customers out). Forecaster strictly suppressed.',
        latest_input_time: '2024-07-08T11:50:00Z',
        max_input_age_minutes: 10.0,
        model_version: 'v1.0.0',
        feature_schema_version: 'v1.0',
        policy_version: 'policy_v1',
        mode: 'historical_replay',
      },
    ];
  }
}

export async function fetchExplanation(predictionId: string): Promise<ExplanationPayload | null> {
  try {
    const res = await fetch(`${API_BASE}/forecasts/${predictionId}/explanation`);
    if (!res.ok) throw new Error(`HTTP error: ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn(`Could not fetch explanation for ${predictionId}:`, err);
    return null;
  }
}

export async function fetchReplayStatus(runId: string): Promise<ReplayState | null> {
  try {
    const res = await fetch(`${API_BASE}/replays/${runId}`);
    if (!res.ok) throw new Error(`HTTP error: ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn(`Could not fetch replay state for ${runId}:`, err);
    return null;
  }
}

export async function controlReplay(runId: string, action: 'step' | 'run_all' | 'pause'): Promise<ReplayState | null> {
  try {
    const res = await fetch(`${API_BASE}/replays/${runId}/control`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action }),
    });
    if (!res.ok) throw new Error(`HTTP error: ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn(`Could not control replay for ${runId}:`, err);
    return null;
  }
}

export async function createReplay(req: {
  run_id: string;
  scenario_id: string;
  weather_delay_minutes: number;
  simulate_missing_weather: boolean;
}): Promise<ReplayState | null> {
  try {
    const res = await fetch(`${API_BASE}/replays`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req),
    });
    if (!res.ok) throw new Error(`HTTP error: ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn('Could not create replay:', err);
    return null;
  }
}

export async function fetchEvaluationMetrics(): Promise<EvaluationMetrics | null> {
  try {
    const res = await fetch(`${API_BASE}/evaluation/metrics`);
    if (!res.ok) throw new Error(`HTTP error: ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn('Could not fetch evaluation metrics:', err);
    return null;
  }
}

export async function fetchStressBenchmark(): Promise<StressBenchmarkReport | null> {
  try {
    const res = await fetch(`${API_BASE}/evaluation/stress-benchmark`);
    if (!res.ok) throw new Error(`HTTP error: ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn('Could not fetch stress benchmark:', err);
    return null;
  }
}
