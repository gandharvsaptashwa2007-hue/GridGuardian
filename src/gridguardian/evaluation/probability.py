"""
GridGuardian Probabilistic and Rare-Event Evaluation Metrics.

Computes:
1. Average Precision (PR-AUC)
2. Brier Score: Mean squared error of probabilistic forecasts
3. Log Loss (Binary Cross-Entropy)
4. Expected Calibration Error (ECE) with reliability diagram binning
5. Confusion statistics at configurable threshold (Precision, Recall, False Alert Rate)
"""

from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, confusion_matrix


def compute_probability_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
    n_bins: int = 10,
) -> Dict[str, Any]:
    """
    Computes rigorous probabilistic and classification metrics.

    Args:
        y_true: Binary ground truth array {0, 1}.
        y_prob: Predicted probabilities array in [0.0, 1.0].
        threshold: Decision threshold for discrete confusion metrics.
        n_bins: Number of equal-width bins for reliability diagram / ECE.

    Returns:
        Dictionary of computed metric values and reliability bin metadata.
    """
    y_t = np.asarray(y_true, dtype=int)
    y_p = np.clip(np.asarray(y_prob, dtype=float), 1e-15, 1.0 - 1e-15)

    n_samples = len(y_t)
    n_positives = int(np.sum(y_t))
    prevalence = float(n_positives / n_samples) if n_samples > 0 else 0.0

    # Handle degenerate single-class cases gracefully
    if n_positives == 0 or n_positives == n_samples:
        return {
            "n_samples": n_samples,
            "n_positives": n_positives,
            "prevalence": prevalence,
            "average_precision": None,
            "brier_score": float(brier_score_loss(y_t, y_p)),
            "log_loss": float(log_loss(y_t, y_p)),
            "ece": None,
            "status": "single_class_evaluated",
        }

    # 1. Discrimination metrics
    ap = float(average_precision_score(y_t, y_p))

    # 2. Proper Scoring Rules (Calibration + Discrimination)
    brier = float(brier_score_loss(y_t, y_p))
    ce_loss = float(log_loss(y_t, y_p))

    # 3. Expected Calibration Error (ECE) & Reliability Bins
    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    bin_indices = np.digitize(y_p, bin_edges) - 1
    bin_indices = np.clip(bin_indices, 0, n_bins - 1)

    bin_data = []
    ece = 0.0

    for i in range(n_bins):
        in_bin = bin_indices == i
        count = int(np.sum(in_bin))
        if count > 0:
            avg_pred = float(np.mean(y_p[in_bin]))
            emp_prob = float(np.mean(y_t[in_bin]))
            abs_err = abs(avg_pred - emp_prob)
            ece += (count / n_samples) * abs_err
            bin_data.append({
                "bin": i,
                "range": [round(bin_edges[i], 2), round(bin_edges[i + 1], 2)],
                "count": count,
                "mean_predicted": round(avg_pred, 4),
                "empirical_prevalence": round(emp_prob, 4),
                "calibration_gap": round(abs_err, 4),
            })
        else:
            bin_data.append({
                "bin": i,
                "range": [round(bin_edges[i], 2), round(bin_edges[i + 1], 2)],
                "count": 0,
                "mean_predicted": None,
                "empirical_prevalence": None,
                "calibration_gap": 0.0,
            })

    # 4. Classification stats at threshold
    y_pred = (y_p >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_t, y_pred, labels=[0, 1]).ravel()

    precision = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
    recall = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

    return {
        "n_samples": n_samples,
        "n_positives": n_positives,
        "prevalence": round(prevalence, 4),
        "average_precision": round(ap, 4),
        "brier_score": round(brier, 4),
        "log_loss": round(ce_loss, 4),
        "ece": round(ece, 4),
        "threshold": threshold,
        "confusion": {
            "tp": int(tp),
            "fp": int(fp),
            "tn": int(tn),
            "fn": int(fn),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "false_positive_rate": round(fpr, 4),
        },
        "reliability_bins": bin_data,
    }


def compute_prevalence_baseline(y_train: np.ndarray, y_eval: np.ndarray) -> Dict[str, Any]:
    """
    Evaluates a dummy baseline that constantly predicts training set prevalence.
    """
    train_prev = float(np.mean(y_train))
    preds = np.full(len(y_eval), train_prev)
    metrics = compute_probability_metrics(y_eval, preds, threshold=0.5)
    metrics["baseline_name"] = "constant_training_prevalence"
    return metrics
