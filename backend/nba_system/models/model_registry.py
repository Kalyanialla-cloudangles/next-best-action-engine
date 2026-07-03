import json
import logging
import os
import pickle
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import xgboost as xgb
from sklearn.preprocessing import OrdinalEncoder

from nba_system.config.settings import settings
from nba_system.utils.exceptions import ModelNotFoundError

logger = logging.getLogger(__name__)


class ModelRegistry:
    def __init__(self):
        self._loaded_models: Dict[str, xgb.XGBModel] = {}
        self._loaded_encoders: Dict[str, Tuple[OrdinalEncoder, List[str]]] = {}
        self._model_metadata: Dict[str, Dict] = {}
        self._load_active_models()

    def _get_artifact_path(self, model_name: str) -> str:
        return os.path.join(settings.model_artifacts_dir, f"{model_name}.pkl")

    def _get_encoder_path(self, model_name: str) -> str:
        return os.path.join(settings.model_artifacts_dir, f"{model_name}_encoder.pkl")

    def _get_features_path(self, model_name: str) -> str:
        return os.path.join(settings.model_artifacts_dir, f"{model_name}_features.json")

    def save_model(
        self,
        model: xgb.XGBModel,
        model_name: str,
        target_product: str,
        start_date: str,
        end_date: str,
        feature_count: int,
        training_row_count: int,
        positive_label_count: int,
        evaluation_metrics: Dict[str, Any],
        feature_importance: Dict[str, float],
        hyperparameters: Dict[str, Any],
        encoder: Optional[Tuple[OrdinalEncoder, List[str]]] = None,
        feature_columns: Optional[List[str]] = None,
    ) -> int:
        os.makedirs(settings.model_artifacts_dir, exist_ok=True)
        artifact_path = self._get_artifact_path(model_name)

        with open(artifact_path, "wb") as f:
            pickle.dump(model, f)

        if encoder is not None:
            encoder_path = self._get_encoder_path(model_name)
            with open(encoder_path, "wb") as f:
                pickle.dump(encoder, f)
            logger.info("Encoder for %s saved to %s", model_name, encoder_path)

        if feature_columns is not None:
            features_path = self._get_features_path(model_name)
            with open(features_path, "w") as f:
                json.dump(feature_columns, f)
            logger.info("Feature columns for %s saved to %s", model_name, features_path)

        logger.info("Model %s saved to %s", model_name, artifact_path)

        self._loaded_models[model_name] = model
        if encoder is not None:
            self._loaded_encoders[model_name] = encoder
        self._model_metadata[model_name] = {
            "model_id": 0,
            "target_product": target_product,
            "evaluation_metrics": evaluation_metrics,
            "feature_importance": feature_importance,
        }

        return 0

    def load_model(self, model_name: str) -> xgb.XGBModel:
        if model_name in self._loaded_models:
            return self._loaded_models[model_name]

        artifact_path = self._get_artifact_path(model_name)
        if os.path.exists(artifact_path):
            with open(artifact_path, "rb") as f:
                model = pickle.load(f)
            self._loaded_models[model_name] = model
            logger.info("Model %s loaded from disk", model_name)
            return model

        raise ModelNotFoundError(model_name)

    def load_encoder(self, model_name: str) -> Optional[Tuple[OrdinalEncoder, List[str]]]:
        if model_name in self._loaded_encoders:
            return self._loaded_encoders[model_name]

        encoder_path = self._get_encoder_path(model_name)
        if os.path.exists(encoder_path):
            try:
                with open(encoder_path, "rb") as f:
                    encoder = pickle.load(f)
                self._loaded_encoders[model_name] = encoder
                logger.info("Encoder for %s loaded from disk", model_name)
                return encoder
            except Exception as e:
                logger.warning("Failed to load encoder for %s: %s", model_name, e)

        return None

    def load_feature_columns(self, model_name: str) -> Optional[List[str]]:
        features_path = self._get_features_path(model_name)
        if os.path.exists(features_path):
            try:
                with open(features_path, "r") as f:
                    feature_cols = json.load(f)
                logger.info("Feature columns for %s loaded from disk (%d cols)", model_name, len(feature_cols))
                return feature_cols
            except Exception as e:
                logger.warning("Failed to load feature columns for %s: %s", model_name, e)
        return None

    def _load_active_models(self):
        for target_product in ["credit_card", "personal_loan", "home_loan",
                               "fixed_deposit", "mutual_fund", "retention", "churn"]:
            model_name = f"{target_product}_model"
            artifact_path = self._get_artifact_path(model_name)
            if os.path.exists(artifact_path):
                try:
                    with open(artifact_path, "rb") as f:
                        model = pickle.load(f)
                    self._loaded_models[model_name] = model
                    logger.info("Auto-loaded model %s", model_name)
                    self.load_encoder(model_name)
                except Exception as e:
                    logger.warning("Failed to auto-load %s: %s", model_name, e)

    def get_active_model_id(self, target_product: str) -> Optional[int]:
        return None

    def unload_model(self, model_name: str):
        self._loaded_models.pop(model_name, None)
        self._loaded_encoders.pop(model_name, None)
        self._model_metadata.pop(model_name, None)

    def list_loaded_models(self) -> Dict[str, str]:
        return {
            name: self._model_metadata.get(name, {}).get("target_product", "unknown")
            for name in self._loaded_models
        }

    @property
    def loaded_count(self) -> int:
        return len(self._loaded_models)


model_registry = ModelRegistry()
