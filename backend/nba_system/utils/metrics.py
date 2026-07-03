import numpy as np
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, log_loss,
    confusion_matrix, classification_report,
)
from typing import Dict


def compute_classification_metrics(
    y_true: np.ndarray,
    y_pred_proba: np.ndarray,
    threshold: float = 0.5,
) -> Dict[str, float]:
    y_pred = (y_pred_proba >= threshold).astype(int)

    metrics = {
        "accuracy": round(accuracy_score(y_true, y_pred), 6),
        "precision": round(precision_score(y_true, y_pred, zero_division=0), 6),
        "recall": round(recall_score(y_true, y_pred, zero_division=0), 6),
        "f1_score": round(f1_score(y_true, y_pred, zero_division=0), 6),
        "roc_auc": round(roc_auc_score(y_true, y_pred_proba), 6),
        "avg_precision": round(average_precision_score(y_true, y_pred_proba), 6),
        "log_loss": round(log_loss(y_true, y_pred_proba), 6),
    }

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    metrics["true_positives"] = int(tp)
    metrics["false_positives"] = int(fp)
    metrics["true_negatives"] = int(tn)
    metrics["false_negatives"] = int(fn)

    if (tp + fp) > 0:
        metrics["lift_at_10"] = round(
            precision_score(y_true, y_pred, zero_division=0) / max(y_true.mean(), 0.001), 4
        )
    else:
        metrics["lift_at_10"] = 1.0

    return metrics


def compute_gini(y_true: np.ndarray, y_pred_proba: np.ndarray) -> float:
    try:
        auc = roc_auc_score(y_true, y_pred_proba)
        return round(2 * auc - 1, 6)
    except Exception:
        return 0.0


def compute_ks_statistic(y_true: np.ndarray, y_pred_proba: np.ndarray) -> float:
    y_true = np.array(y_true)
    y_pred_proba = np.array(y_pred_proba)

    pos_scores = y_pred_proba[y_true == 1]
    neg_scores = y_pred_proba[y_true == 0]

    if len(pos_scores) == 0 or len(neg_scores) == 0:
        return 0.0

    from scipy import stats
    ks_stat, _ = stats.ks_2samp(pos_scores, neg_scores)
    return round(ks_stat, 6)
