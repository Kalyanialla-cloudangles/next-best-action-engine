import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import xgboost as xgb

from nba_system.config.model_config import MODEL_CONFIGS, ModelConfig
from nba_system.config.settings import settings
from nba_system.models.model_registry import model_registry
from nba_system.training.csv_training_loader import csv_training_data_loader
from nba_system.training.evaluate import ModelEvaluator
from nba_system.utils.exceptions import TrainingDataError

logger = logging.getLogger(__name__)


class ModelTrainer:
    def __init__(self):
        self.evaluator = ModelEvaluator()

    def train_model(
        self,
        model_name: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        force_retrain: bool = False,
        custom_params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if model_name not in MODEL_CONFIGS:
            available = list(MODEL_CONFIGS.keys())
            raise ValueError(f"Unknown model '{model_name}'. Available: {available}")

        config = MODEL_CONFIGS[model_name]
        logger.info("=" * 60)
        logger.info("Training model: %s (target: %s)", config.name, config.target_product)
        logger.info("=" * 60)

        import datetime
        start = datetime.datetime.strptime(start_date, "%Y-%m-%d").date() if start_date else None
        end = datetime.datetime.strptime(end_date, "%Y-%m-%d").date() if end_date else None

        df = csv_training_data_loader.load_training_data(
            config, start_date=start, end_date=end, force_reload=force_retrain,
        )

        train_df, val_df, test_df = csv_training_data_loader.split_train_val_test(df, config)

        X_train, y_train, feature_cols = csv_training_data_loader.prepare_features_labels(train_df, config)
        X_val, y_val, _ = csv_training_data_loader.prepare_features_labels(val_df, config)
        X_test, y_test, _ = csv_training_data_loader.prepare_features_labels(test_df, config)

        class_ratio = csv_training_data_loader.compute_class_ratio(train_df)
        logger.info("Class ratio (neg/pos) for %s: %.2f", model_name, class_ratio)

        params = dict(config.params)
        if custom_params:
            params.update(custom_params)
        params["scale_pos_weight"] = class_ratio

        pos_count = int((y_train == 1).sum())
        neg_count = int((y_train == 0).sum())

        if pos_count == 0:
            logger.warning("No positive samples for %s. Skipping training.", model_name)
            return {"model_name": config.name, "error": "No positive samples in training data"}

        logger.info("Training %s with %d features, %d rows (%d pos, %d neg)",
                    model_name, len(feature_cols), len(y_train), pos_count, neg_count)

        evaluation = [(X_train, y_train), (X_val, y_val)]
        model = xgb.XGBClassifier(**params)
        model.fit(
            X_train, y_train,
            eval_set=evaluation,
            verbose=False,
        )

        train_metrics = self.evaluator.evaluate(model, X_train, y_train, "train")
        val_metrics = self.evaluator.evaluate(model, X_val, y_val, "validation")
        test_metrics = self.evaluator.evaluate(model, X_test, y_test, "test")

        logger.info("Train metrics for %s: AUC=%.4f, F1=%.4f",
                    model_name, train_metrics["roc_auc"], train_metrics["f1_score"])
        logger.info("Val metrics for %s: AUC=%.4f, F1=%.4f",
                    model_name, val_metrics["roc_auc"], val_metrics["f1_score"])
        logger.info("Test metrics for %s: AUC=%.4f, F1=%.4f",
                    model_name, test_metrics["roc_auc"], test_metrics["f1_score"])

        feature_importance = self._get_feature_importance(model, feature_cols)

        combined_metrics = {
            "train": train_metrics,
            "validation": val_metrics,
            "test": test_metrics,
        }

        encoder = csv_training_data_loader.get_encoder(config.name)

        model_id = model_registry.save_model(
            model=model,
            model_name=config.name,
            target_product=config.target_product,
            start_date=str(start or ""),
            end_date=str(end or ""),
            feature_count=len(feature_cols),
            training_row_count=len(y_train),
            positive_label_count=pos_count,
            evaluation_metrics=combined_metrics,
            feature_importance=feature_importance,
            hyperparameters=params,
            encoder=encoder,
            feature_columns=feature_cols,
        )

        result = {
            "model_name": config.name,
            "target_product": config.target_product,
            "model_id": model_id,
            "feature_count": len(feature_cols),
            "training_rows": len(y_train),
            "positive_labels": pos_count,
            "negative_labels": neg_count,
            "class_ratio": round(class_ratio, 2),
            "train_metrics": train_metrics,
            "validation_metrics": val_metrics,
            "test_metrics": test_metrics,
            "feature_importance": feature_importance,
            "top_features": dict(sorted(feature_importance.items(), key=lambda x: -x[1])[:20]),
        }

        logger.info("Model %s training complete. model_id=%s", config.name, model_id)
        return result

    def train_all_models(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        force_retrain: bool = False,
        model_names: Optional[List[str]] = None,
    ) -> Dict[str, Dict[str, Any]]:
        if model_names:
            models_to_train = [m for m in model_names if m in MODEL_CONFIGS]
        else:
            models_to_train = list(MODEL_CONFIGS.keys())

        results = {}
        for model_name in models_to_train:
            try:
                result = self.train_model(
                    model_name,
                    start_date=start_date,
                    end_date=end_date,
                    force_retrain=force_retrain,
                )
                results[model_name] = result
            except Exception as e:
                logger.error("Failed to train model %s: %s", model_name, e, exc_info=True)
                results[model_name] = {"error": str(e)}

        return results

    def _get_feature_importance(
        self, model: xgb.XGBModel, feature_names: List[str]
    ) -> Dict[str, float]:
        importance = model.feature_importances_
        return {
            name: round(float(imp), 6)
            for name, imp in sorted(
                zip(feature_names, importance),
                key=lambda x: -x[1],
            )
            if imp > 0
        }


model_trainer = ModelTrainer()
