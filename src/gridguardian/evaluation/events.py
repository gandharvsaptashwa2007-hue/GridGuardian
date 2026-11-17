"""
GridGuardian Canonical Alert and Event Evaluator.

Matches issued forecast alerts to observed outage episodes:
1. Groups consecutive hourly alert forecasts into Alert Episodes.
2. Evaluates one-to-one matches with ground truth EventRecord episodes.
3. Computes Episode Recall, First-Alert Lead Time, and False Alert Rates.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import pandas as pd
import numpy as np

from gridguardian.contracts.schemas import PredictionPayload, EventRecord


def evaluate_event_detection(
    predictions: List[PredictionPayload],
    ground_truth_events: List[EventRecord],
    alert_threshold: float = 0.50,
) -> Dict[str, Any]:
    """
    Evaluates operational early warning quality on ground truth outage episodes.

    Args:
        predictions: List of issued PredictionPayload objects across replay / evaluation.
        ground_truth_events: List of EventRecord objects representing confirmed ground truth episodes.
        alert_threshold: Probability cutoff defining an issued alert (e.g. 0.50 or tuned P*).

    Returns:
        Structured evaluation metrics including Episode Recall, Lead Times, and False Alert Rates.
    """
    # 1. Filter issued forecasts and identify alert instances
    valid_preds = [p for p in predictions if p.prediction_status.value == "issued" and p.probability is not None]
    alerts = [p for p in valid_preds if p.probability >= alert_threshold]

    # Convert to DataFrames for grouping
    pred_records = [
        {
            "prediction_id": p.prediction_id,
            "county_fips": p.county_fips,
            "issue_time": p.issue_time,
            "valid_until": p.valid_until,
            "probability": p.probability,
        }
        for p in alerts
    ]
    alerts_df = pd.DataFrame(pred_records) if pred_records else pd.DataFrame(columns=["county_fips", "issue_time", "valid_until"])

    # 2. Match alerts to ground-truth events per county
    total_events = len(ground_truth_events)
    detected_events = 0
    lead_times_hours = []
    matched_event_ids = set()

    for event in ground_truth_events:
        fips = event.county_fips
        t_onset = event.threshold_crossing_time

        if alerts_df.empty:
            continue

        # Find alerts in same county that were issued BEFORE onset
        county_alerts = alerts_df[
            (alerts_df["county_fips"] == fips)
            & (alerts_df["issue_time"] < t_onset)
            & (alerts_df["valid_until"] >= t_onset)
        ].sort_values("issue_time")

        if not county_alerts.empty:
            detected_events += 1
            matched_event_ids.add(event.event_id)
            first_alert_time = county_alerts.iloc[0]["issue_time"]
            lead_time = (t_onset - first_alert_time).total_seconds() / 3600.0
            lead_times_hours.append(round(lead_time, 2))

    missed_events = total_events - detected_events
    recall = float(detected_events / total_events) if total_events > 0 else 0.0

    # 3. Calculate False Alerts
    # An alert is false if no event onset occurred in that county during [issue_time, valid_until]
    false_alert_count = 0
    for _, alert_row in alerts_df.iterrows():
        fips = alert_row["county_fips"]
        t_issue = alert_row["issue_time"]
        t_valid = alert_row["valid_until"]

        # Check if any event has onset in [t_issue, t_valid]
        has_event = any(
            e.county_fips == fips and (t_issue <= e.threshold_crossing_time <= t_valid)
            for e in ground_truth_events
        )
        if not has_event:
            false_alert_count += 1

    total_alerts_issued = len(alerts_df)
    far = float(false_alert_count / total_alerts_issued) if total_alerts_issued > 0 else 0.0

    # Estimate eligible county-days exposure
    total_eligible_hours = len(valid_preds)
    eligible_county_days = total_eligible_hours / 24.0
    false_alerts_per_100_days = (
        round((false_alert_count / eligible_county_days) * 100, 2)
        if eligible_county_days > 0
        else 0.0
    )

    return {
        "alert_threshold": alert_threshold,
        "total_ground_truth_events": total_events,
        "detected_events": detected_events,
        "missed_events": missed_events,
        "event_recall": round(recall, 4),
        "mean_lead_time_hours": round(float(np.mean(lead_times_hours)), 2) if lead_times_hours else None,
        "median_lead_time_hours": round(float(np.median(lead_times_hours)), 2) if lead_times_hours else None,
        "total_alerts_issued": total_alerts_issued,
        "false_alerts_count": false_alert_count,
        "false_alert_rate": round(far, 4),
        "false_alerts_per_100_county_days": false_alerts_per_100_days,
        "lead_time_distribution": lead_times_hours,
    }
