import json
import logging
import os
import pickle
import sys
import time
from typing import Any, Dict, List, Optional

import numpy as np
import xgboost as xgb

from nba_system.config.model_config import MODEL_CONFIGS
from nba_system.config.settings import settings
from nba_system.features.feature_service import feature_service
from nba_system.models.model_registry import model_registry
from nba_system.utils.exceptions import (
    CustomerNotFoundError,
    FeaturesNotFoundError,
    ModelNotFoundError,
    ModelPredictionError,
)

logger = logging.getLogger(__name__)


def _get_persistence():
    """Lazy import to avoid startup circular imports."""
    try:
        backend_dir = os.path.normpath(
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
        )
        if backend_dir not in sys.path:
            sys.path.insert(0, backend_dir)
        from database.persistence_service import persistence
        return persistence
    except Exception:
        return None


class ScoringService:
    def __init__(self):
        self._models: Dict[str, xgb.XGBModel] = {}
        self._feature_cols_cache: Dict[str, list] = {}
        self._encoders: Dict[str, Any] = {}

    def score_customer(self, customer_id: str) -> Dict[str, float]:
        t0 = time.time()
        logger.info("Scoring customer %s", customer_id)

        features = self._get_features(customer_id)

        results = self._score_all_models(features)

        elapsed = (time.time() - t0) * 1000
        logger.info(
            "Scored customer %s: %d models in %.1fms",
            customer_id, len(results), elapsed,
        )

        # Additive: persist ML predictions to PostgreSQL (fails silently)
        persistence = _get_persistence()
        if persistence is not None:
            try:
                persistence.save_predictions(customer_id, results)
            except Exception as exc:
                logger.debug("PostgreSQL predictions save skipped: %s", exc)

        return results

    def _get_features(self, customer_id: str) -> Dict[str, Any]:
        try:
            features = feature_service.get_features(customer_id)
        except CustomerNotFoundError:
            raise
        except FeaturesNotFoundError:
            raise
        except Exception as e:
            raise FeaturesNotFoundError(customer_id) from e

        if not features:
            raise FeaturesNotFoundError(customer_id)

        return feature_service.validate_features(features)

    def _score_all_models(self, features: Dict[str, Any]) -> Dict[str, float]:
        results: Dict[str, float] = {}
        loaded_count = 0
        skipped_count = 0
        failed_count = 0

        for offer_name, config in MODEL_CONFIGS.items():
            try:
                prob = self._predict_model(config, features)
                results[offer_name] = prob
                loaded_count += 1
                logger.debug("Scored %s: probability=%.6f", offer_name, prob)
            except ModelNotFoundError:
                logger.warning("Model %s not available, skipping", config.name)
                skipped_count += 1
            except Exception as e:
                logger.error(
                    "Prediction failed for %s: %s", config.name, e, exc_info=True,
                )
                failed_count += 1

        if not results:
            logger.warning("No models available for scoring - returning default scores")
            for offer_name in MODEL_CONFIGS:
                results[offer_name] = 0.15
            return results

        logger.info(
            "Scoring complete: %d loaded, %d skipped, %d failed",
            loaded_count, skipped_count, failed_count,
        )
        return results

    def _predict_model(
        self, config: Any, features: Dict[str, Any],
    ) -> float:
        model = self._load_model(config.name)
        feature_vector = self._build_feature_vector(config, model, features)
        proba = model.predict_proba(feature_vector)[0, 1]
        return round(float(proba), 6)

    def _load_model(self, model_name: str) -> xgb.XGBModel:
        if model_name not in self._models:
            self._models[model_name] = model_registry.load_model(model_name)
        return self._models[model_name]

    def _load_feature_columns(self, model_name: str) -> Optional[List[str]]:
        if model_name in self._feature_cols_cache:
            return self._feature_cols_cache[model_name]

        features_path = os.path.join(
            settings.model_artifacts_dir, f"{model_name}_features.json",
        )
        if os.path.exists(features_path):
            with open(features_path) as f:
                cols = json.load(f)
            self._feature_cols_cache[model_name] = cols
            logger.debug("Loaded %d feature columns from %s", len(cols), features_path)
            return cols

        return None

    def _load_encoder(self, model_name: str):
        if model_name in self._encoders:
            return self._encoders[model_name]

        encoder_path = os.path.join(
            settings.model_artifacts_dir, f"{model_name}_encoder.pkl",
        )
        if os.path.exists(encoder_path):
            with open(encoder_path, "rb") as f:
                encoder_data = pickle.load(f)
            if isinstance(encoder_data, tuple):
                encoder = encoder_data[0]
            else:
                encoder = encoder_data
            self._encoders[model_name] = encoder
            logger.debug("Loaded encoder from %s", encoder_path)
            return encoder

        return None

    def _build_feature_vector(
        self, config: Any, model: xgb.XGBModel, features: Dict[str, Any],
    ) -> np.ndarray:
        feature_cols = self._load_feature_columns(config.name)

        if feature_cols is None:
            if hasattr(model, "feature_names_in_") and model.feature_names_in_ is not None:
                feature_cols = list(model.feature_names_in_)
            else:
                exclude = set(config.feature_exclude + ["label"])
                all_cols = feature_service.FEATURE_COLUMNS
                feature_cols = [
                    c for c in all_cols if c not in exclude and c != "customer_id"
                ]

        n_expected = getattr(model, "n_features_in_", len(feature_cols))
        if len(feature_cols) != n_expected:
            logger.warning(
                "Feature count mismatch for %s: %d columns vs model expects %d",
                config.name, len(feature_cols), n_expected,
            )

        encoder = self._load_encoder(config.name)
        cat_cols = set(getattr(config, "categorical_features", []))

        row = [features.get(c, 0) or 0 for c in feature_cols]

        if encoder is not None and cat_cols:
            cat_idxs = [i for i, c in enumerate(feature_cols) if c in cat_cols]
            cat_values = [[str(row[i]) for i in cat_idxs]]
            try:
                encoded = encoder.transform(cat_values)[0]
                for idx, enc_val in zip(cat_idxs, encoded):
                    row[idx] = float(enc_val)
            except Exception as e:
                logger.error(
                    "Encoder failed for %s: %s, falling back to zero for categoricals",
                    config.name, e,
                )
                for i in cat_idxs:
                    row[i] = 0.0

        for i, val in enumerate(row):
            if not isinstance(val, (int, float, np.number)):
                row[i] = 0.0
            else:
                row[i] = float(val)

        return np.array([row], dtype=np.float32)

    def clear_cache(self):
        count = len(self._models)
        self._models.clear()
        self._feature_cols_cache.clear()
        self._encoders.clear()
        logger.info("All caches cleared (%d models)", count)


scoring_service = ScoringService()
