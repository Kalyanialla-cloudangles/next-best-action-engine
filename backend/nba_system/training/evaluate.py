import logging
from typing import Dict

import numpy as np
import xgboost as xgb

from nba_system.utils.metrics import (
    compute_classification_metrics,
    compute_gini,
    compute_ks_statistic,
)

logger = logging.getLogger(__name__)


class ModelEvaluator:
    def evaluate(
        self,
        model: xgb.XGBModel,
        X: np.ndarray,
        y: np.ndarray,
        dataset_name: str = "unknown",
    ) -> Dict[str, float]:
        y_pred_proba = model.predict_proba(X)[:, 1]
        y_pred = model.predict(X)

        metrics = compute_classification_metrics(y, y_pred_proba)
        metrics["gini"] = compute_gini(y, y_pred_proba)
        metrics["ks_statistic"] = compute_ks_statistic(y, y_pred_proba)

        logger.info(
            "%s metrics — AUC: %.4f | Precision: %.4f | Recall: %.4f | F1: %.4f | Gini: %.4f | KS: %.4f",
            dataset_name,
            metrics["roc_auc"],
            metrics["precision"],
            metrics["recall"],
            metrics["f1_score"],
            metrics["gini"],
            metrics["ks_statistic"],
        )

        return metrics
