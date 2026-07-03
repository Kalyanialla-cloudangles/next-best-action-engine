import logging
import os
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd

from nba_system.services.csv_loader import csv_loader
from nba_system.services.feature_engineering import feature_engineering

logger = logging.getLogger(__name__)


CONVERSION_STATUSES = {"CONVERTED"}
NEGATIVE_STATUSES = {"REJECTED", "NO_RESPONSE", "PENDING", "CONTACTED", "INTERESTED"}


def _get_dataset_path() -> str:
    return os.path.normpath(os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
        "dataset"
    ))


class FeedbackDatasetBuilder:
    def build_dataset(
        self,
        outcomes_path: Optional[str] = None,
        output_path: Optional[str] = None,
        include_pending: bool = False,
    ) -> str:
        dataset_dir = _get_dataset_path()
        if outcomes_path is None:
            outcomes_path = os.path.join(dataset_dir, "recommendation_outcomes.csv")
        if output_path is None:
            output_path = os.path.join(dataset_dir, "training_feedback_dataset.csv")

        if not os.path.exists(outcomes_path):
            logger.warning("Outcomes file not found: %s", outcomes_path)
            return self._generate_empty_dataset(output_path)

        outcomes_df = pd.read_csv(outcomes_path, low_memory=False)
        if outcomes_df.empty:
            logger.warning("Outcomes file is empty: %s", outcomes_path)
            return self._generate_empty_dataset(output_path)

        logger.info(
            "Loaded %d outcome records from %s",
            len(outcomes_df), outcomes_path,
        )

        feedback_rows = []

        customers_df = csv_loader.get_customers()
        if customers_df is None or customers_df.empty:
            logger.error("No customer data available for feedback dataset")
            return self._generate_empty_dataset(output_path)

        for _, outcome_row in outcomes_df.iterrows():
            customer_id = str(outcome_row.get("customer_id", "")).strip()
            product = str(outcome_row.get("product", "")).strip()
            status = str(outcome_row.get("outcome_status", "")).strip()

            if not customer_id or not product:
                continue

            if not include_pending and status in ("PENDING",):
                continue

            label = 1 if status in CONVERSION_STATUSES else 0

            try:
                features = feature_engineering.build_features_for_customer(customer_id)
            except Exception as e:
                logger.debug("Could not compute features for %s: %s", customer_id, e)
                continue

            if not features:
                continue

            features["label"] = label
            features["target_product"] = product
            features["feedback_status"] = status
            features["feedback_date"] = str(outcome_row.get("last_updated", ""))
            feedback_rows.append(features)

        if not feedback_rows:
            logger.warning("No feedback rows generated")
            return self._generate_empty_dataset(output_path)

        feedback_df = pd.DataFrame(feedback_rows)

        for col in feedback_df.columns:
            if feedback_df[col].dtype == object:
                feedback_df[col] = feedback_df[col].fillna("unknown")
            else:
                feedback_df[col] = feedback_df[col].fillna(0)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        feedback_df.to_csv(output_path, index=False)

        pos_count = int((feedback_df["label"] == 1).sum())
        neg_count = int((feedback_df["label"] == 0).sum())
        logger.info(
            "Feedback dataset saved to %s: %d rows (%d positive, %d negative, ratio=%.2f)",
            output_path, len(feedback_df), pos_count, neg_count,
            neg_count / pos_count if pos_count > 0 else 0,
        )

        return output_path

    @staticmethod
    def _generate_empty_dataset(output_path: str) -> str:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        empty_df = pd.DataFrame(columns=["customer_id", "label", "target_product", "feedback_status", "feedback_date"])
        empty_df.to_csv(output_path, index=False)
        logger.warning("Empty feedback dataset saved to %s", output_path)
        return output_path


feedback_dataset_builder = FeedbackDatasetBuilder()
