import logging
import time
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.preprocessing import OrdinalEncoder

from nba_system.config.model_config import MODEL_CONFIGS, ModelConfig
from nba_system.features.feature_service import feature_service
from nba_system.models.model_registry import model_registry
from nba_system.utils.exceptions import ModelPredictionError

logger = logging.getLogger(__name__)


class ModelScorer:
    def __init__(self):
        self._models: Dict[str, xgb.XGBModel] = {}
        self._encoders: Dict[str, Optional[Union[OrdinalEncoder, Tuple[OrdinalEncoder, List[str]]]]] = {}
        self._feature_cols_cache: Dict[str, list] = {}

    def _load_model(self, model_name: str) -> xgb.XGBModel:
        if model_name not in self._models:
            model = model_registry.load_model(model_name)
            self._models[model_name] = model
            encoder = model_registry.load_encoder(model_name)
            self._encoders[model_name] = encoder
        return self._models[model_name]

    def score_customer(
        self, customer_id: str, features: Optional[Dict[str, Any]] = None
    ) -> Dict[str, float]:
        if features is None:
            features = feature_service.get_features(customer_id)

        features = feature_service.validate_features(features)

        results: Dict[str, float] = {}
        errors: Dict[str, str] = {}

        for offer_name, config in MODEL_CONFIGS.items():
            try:
                prob = self._predict_single(config, features)
                results[offer_name] = prob
            except Exception as e:
                logger.error("Prediction error for %s on customer %s: %s",
                             offer_name, customer_id, e)
                errors[offer_name] = str(e)
                results[offer_name] = 0.0

        return results

    def _predict_single(self, config: ModelConfig, features: Dict[str, Any]) -> float:
        model_name = config.name
        model = self._load_model(model_name)

        feature_vector = self._build_feature_vector(config, features)
        if feature_vector is None:
            return 0.0

        proba = model.predict_proba(feature_vector)[0, 1]
        return round(float(proba), 6)

    def _build_feature_vector(
        self, config: ModelConfig, features: Dict[str, Any]
    ) -> Optional[np.ndarray]:
        if config.name not in self._feature_cols_cache:
            self._feature_cols_cache[config.name] = self._resolve_feature_columns(config)

        feature_cols = self._feature_cols_cache[config.name]

        encoder_info = self._encoders.get(config.name)
        cat_cols: List[str] = []
        encoder: Optional[OrdinalEncoder] = None
        if encoder_info is not None:
            if isinstance(encoder_info, tuple):
                encoder, cat_cols = encoder_info
            else:
                encoder = encoder_info
                cat_cols = [c for c in config.categorical_features if c in feature_cols]
        cat_cols_set = set(cat_cols)

        row = []
        cat_values: Dict[str, str] = {}
        for col in feature_cols:
            val = features.get(col, 0)
            if val is None:
                val = 0
            if col in cat_cols_set and encoder is not None:
                str_val = str(val)
                cat_values[col] = str_val
                row.append(0.0)
            else:
                try:
                    row.append(float(val))
                except (ValueError, TypeError):
                    row.append(0.0)

        if encoder is not None and cat_values:
            present_cat_cols = [c for c in cat_cols if c in feature_cols and c in cat_values]
            if present_cat_cols:
                cat_array = [[cat_values[c] for c in present_cat_cols]]
                try:
                    encoded = encoder.transform(cat_array)
                    if encoded.ndim == 2 and encoded.shape[0] == 1:
                        encoded = encoded.flatten()
                    for j, col in enumerate(present_cat_cols):
                        idx = feature_cols.index(col)
                        row[idx] = float(encoded[j])
                except Exception as e:
                    logger.warning("Encoder transform failed for %s: %s", config.name, e)

        return np.array([row], dtype=np.float32)

    def _resolve_feature_columns(self, config: ModelConfig) -> list:
        saved_cols = model_registry.load_feature_columns(config.name)
        if saved_cols is not None:
            return saved_cols

        try:
            model = self._load_model(config.name)
            if hasattr(model, "feature_names_in_") and model.feature_names_in_ is not None:
                return list(model.feature_names_in_)
        except Exception:
            pass

        exclude = set(config.feature_exclude + ["label"])
        all_cols = feature_service.FEATURE_COLUMNS
        return [c for c in all_cols if c not in exclude and c != "customer_id"]

    def clear_cache(self):
        self._models.clear()
        self._encoders.clear()
        self._feature_cols_cache.clear()
        logger.info("Model scorer cache cleared")


model_scorer = ModelScorer()
