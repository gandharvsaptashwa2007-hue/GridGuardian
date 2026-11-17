/**
 * GridGuardian TypeScript Type Definitions
 * Exact mirrors of src/gridguardian/contracts/schemas.py
 */

export type RiskBand = 'low' | 'watch' | 'high';
export type PredictionStatus = 'issued' | 'ongoing_episode' | 'ineligible' | 'unavailable' | 'not_yet_issued';
export type QualityStatus = 'ok' | 'degraded' | 'unavailable';
export type ReplayClockState = 'initialized' | 'running' | 'paused' | 'completed' | 'error';
export type OutcomeStatus = 'pending' | 'observed' | 'unknown';

export interface CountyMetadata {
  fips: string;
  name: string;
  state: string;
  lat: number;
  lon: number;
  customers: number;
}

export interface FeatureContribution {
  feature_name: string;
  display_name: string;
  feature_group: 'wind' | 'precipitation' | 'pressure_temp' | 'history' | 'neighborhood';
  feature_value: number | null;
  attribution: number; // Signed SHAP attribution in log-odds
}

export interface ExplanationPayload {
  explanation_id: string;
  target_model_version: string;
  scale: string;
  base_value: number;
  top_contributions: FeatureContribution[];
  other_features_residual: number;
  explanation_quality: QualityStatus;
}

export interface OutcomeRecord {
  status: OutcomeStatus;
  evaluation_time?: string;
  actual_episode_observed?: boolean;
  onset_timestamp?: string;
  peak_outage_count?: number;
}

export interface PredictionPayload {
  prediction_id: string;
  run_id: string;
  scenario_id: string;
  county_fips: string;
  issue_time: string;
  valid_until: string;
  horizon_hours: number;
  probability: number | null;
  risk_band: RiskBand | null;
  prediction_status: PredictionStatus;
  data_quality: QualityStatus;
  status_reason: string;
  latest_input_time?: string;
  max_input_age_minutes?: number;
  model_version: string;
  feature_schema_version: string;
  policy_version: string;
  mode: string;
  explanation?: ExplanationPayload;
  outcome?: OutcomeRecord;
}

export interface ReplayScenario {
  scenario_id: string;
  name: string;
  description: string;
  weather_delay_minutes: number;
  outage_delay_minutes: number;
  simulate_missing_weather: boolean;
}

export interface ReplayState {
  run_id: string;
  scenario: ReplayScenario;
  clock_state: ReplayClockState;
  current_replay_time: string;
  start_time: string;
  end_time: string;
  step_size_hours: number;
  speed_multiplier: number;
  total_steps: number;
  current_step: number;
  last_error?: string;
}

export interface ReliabilityBin {
  bin: number;
  range: [number, number];
  count: number;
  mean_predicted: number | null;
  empirical_prevalence: number | null;
  calibration_gap: number;
}

export interface SplitMetrics {
  n_samples: number;
  n_positives: number;
  prevalence: number;
  average_precision: number;
  brier_score: number;
  log_loss: number;
  ece: number;
  threshold: number;
  confusion: {
    tp: number;
    fp: number;
    tn: number;
    fn: number;
    precision: number;
    recall: number;
    false_positive_rate: number;
  };
  reliability_bins: ReliabilityBin[];
}

export interface EvaluationMetrics {
  baseline_constant_prevalence: { future_test: SplitMetrics; geographic_test: SplitMetrics };
  baseline_weighted_logreg: { future_test: SplitMetrics; geographic_test: SplitMetrics };
  baseline_unweighted_xgboost: { future_test: SplitMetrics; geographic_test: SplitMetrics };
  ablation_local_only_xgboost: { future_test: SplitMetrics; geographic_test: SplitMetrics };
  ablation_no_outage_history_xgboost: { future_test: SplitMetrics; geographic_test: SplitMetrics };
  candidate_uncalibrated_xgboost: { future_test: SplitMetrics; geographic_test: SplitMetrics };
  candidate_calibrated_xgboost: { future_test: SplitMetrics; geographic_test: SplitMetrics };
  global_feature_importance: Array<{
    feature: string;
    mean_abs_shap: number;
    group: string;
    rank: number;
  }>;
}

export interface StressScenarioMetrics {
  scenario_name: string;
  total_forecasts_issued: number;
  event_recall: number;
  mean_lead_time_hours: number;
  false_alert_rate: number;
  false_alerts_per_100_county_days: number;
}

export type StressBenchmarkReport = Record<string, StressScenarioMetrics>;
