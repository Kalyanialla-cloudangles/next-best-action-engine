import logging
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.preprocessing import OrdinalEncoder

from nba_system.config.model_config import MODEL_CONFIGS, ModelConfig
from nba_system.services.feature_engineering import feature_engineering
from nba_system.utils.exceptions import TrainingDataError

logger = logging.getLogger(__name__)


class CSVTrainingDataLoader:
    def __init__(self):
        self._cached_data: Dict[str, pd.DataFrame] = {}
        self._encoders: Dict[str, OrdinalEncoder] = {}

    def load_training_data(
        self,
        model_config: ModelConfig,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        force_reload: bool = False,
    ) -> pd.DataFrame:
        cache_key = f"{model_config.name}_{start_date}_{end_date}"
        if cache_key in self._cached_data and not force_reload:
            logger.info("Using cached training data for %s", model_config.name)
            return self._cached_data[cache_key]

        logger.info("Loading training data for %s from CSV", model_config.name)
        df = feature_engineering.build_features_dataframe()
        df = self._generate_labels(df, model_config)
        df = self._validate_and_clean(df, model_config)

        self._cached_data[cache_key] = df
        logger.info("Loaded %d rows, %d columns for %s", len(df), len(df.columns), model_config.name)
        return df

    def _generate_labels(self, df: pd.DataFrame, config: ModelConfig) -> pd.DataFrame:
        target = config.target_product
        if target == "credit_card":
            df["label"] = ((df["has_credit_card"] == 0) & (df["credit_score"] >= 650)).astype(int)
        elif target == "personal_loan":
            df["label"] = ((df["has_personal_loan"] == 0) & (df["credit_score"] >= 600) & (df["emi_to_income_ratio_pct"] <= 50)).astype(int)
        elif target == "home_loan":
            df["label"] = ((df["has_home_loan"] == 0) & (df["credit_score"] >= 700) & (df["annual_income"] >= 600000)).astype(int)
        elif target == "fixed_deposit":
            df["label"] = ((df["has_fixed_deposit"] == 0) & (df["annual_income"] >= 300000)).astype(int)
        elif target == "mutual_fund":
            df["label"] = ((df["has_mutual_fund"] == 0) & (df["annual_income"] >= 500000)).astype(int)
        elif target == "retention":
            df["label"] = ((df["days_since_last_txn"] > 7) | (df["engagement_tier"] == "lapsed")).astype(int)
        elif target == "churn":
            df["label"] = (df["days_since_last_txn"] > 14).astype(int)
        else:
            df["label"] = np.random.randint(0, 2, size=len(df))
        return df

    def _validate_and_clean(self, df: pd.DataFrame, config: ModelConfig) -> pd.DataFrame:
        if "label" not in df.columns:
            raise TrainingDataError(f"Label column 'label' not found for {config.name}")

        df = df.dropna(subset=["label"])
        df["label"] = df["label"].astype(int)

        feature_cols = self._get_feature_columns(df, config)
        for col in config.categorical_features:
            if col in df.columns:
                df[col] = df[col].fillna("unknown").astype(str)
        numeric_cols = [c for c in feature_cols if c not in config.categorical_features]
        df[numeric_cols] = df[numeric_cols].fillna(0)
        return df

    def split_train_val_test(
        self, df: pd.DataFrame, config: ModelConfig
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        from sklearn.model_selection import train_test_split
        from nba_system.config.settings import settings

        label_counts = df["label"].value_counts()
        if label_counts.min() < 2:
            logger.warning("Too few samples per class for stratification (%s). Using non-stratified split.", dict(label_counts))
            train_df, temp_df = train_test_split(
                df, test_size=settings.test_size + settings.validation_size,
                random_state=settings.random_seed,
            )
        else:
            train_df, temp_df = train_test_split(
                df, test_size=settings.test_size + settings.validation_size,
                random_state=settings.random_seed, stratify=df["label"],
            )
        val_ratio = settings.validation_size / (settings.test_size + settings.validation_size)
        temp_label_counts = temp_df["label"].value_counts()
        if temp_label_counts.min() < 2:
            val_df, test_df = train_test_split(
                temp_df, test_size=1 - val_ratio,
                random_state=settings.random_seed,
            )
        else:
            val_df, test_df = train_test_split(
                temp_df, test_size=1 - val_ratio,
                random_state=settings.random_seed, stratify=temp_df["label"],
            )
        logger.info("Split sizes - train: %d, val: %d, test: %d for %s",
                    len(train_df), len(val_df), len(test_df), config.name)
        return train_df, val_df, test_df

    def prepare_features_labels(
        self, df: pd.DataFrame, config: ModelConfig
    ) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        feature_cols = self._get_feature_columns(df, config)
        X = df[feature_cols].copy()
        y = df["label"].values

        cat_cols = [c for c in config.categorical_features if c in X.columns]
        if cat_cols:
            for col in cat_cols:
                X[col] = X[col].astype(str)
            encoder = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
            X[cat_cols] = encoder.fit_transform(X[cat_cols])
            self._encoders[config.name] = (encoder, cat_cols)

        for col in X.columns:
            X[col] = pd.to_numeric(X[col], errors="coerce").fillna(0)

        return X.values.astype(np.float32), y, feature_cols

    def get_encoder(self, config_name: str) -> Optional[Tuple[OrdinalEncoder, List[str]]]:
        return self._encoders.get(config_name)

    def _get_feature_columns(self, df: pd.DataFrame, config: ModelConfig) -> List[str]:
        exclude = set(config.feature_exclude + ["label"])
        return [c for c in df.columns if c not in exclude]

    def compute_class_ratio(self, df: pd.DataFrame) -> float:
        pos = (df["label"] == 1).sum()
        neg = (df["label"] == 0).sum()
        return neg / pos if pos > 0 else 1.0


csv_training_data_loader = CSVTrainingDataLoader()
