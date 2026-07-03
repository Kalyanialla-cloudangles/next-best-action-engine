import logging
import os
from typing import Optional
import pandas as pd

logger = logging.getLogger(__name__)


def _get_dataset_path() -> str:
    base = os.path.normpath(os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
        "dataset",
    ))
    enriched = os.path.join(base, "enriched")
    if os.path.isdir(enriched):
        logger.info("Using enriched dataset from: %s", enriched)
        return enriched
    logger.info("Enriched dataset not found, using original dataset: %s", base)
    return base


def _get_files_folder_path() -> Optional[str]:
    base = os.path.normpath(os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
        "dataset",
    ))
    files_folder = os.path.join(base, "files (2)")
    if os.path.isdir(files_folder):
        logger.info("Found files folder: %s", files_folder)
        return files_folder
    return None


class CSVLoader:
    def __init__(self, csv_folder: Optional[str] = None):
        self._csv_folder = csv_folder or _get_dataset_path()
        self._dataframes: dict[str, pd.DataFrame] = {}
        self._loaded = False

    def _load_csv(self, filename: str, required: bool = True) -> Optional[pd.DataFrame]:
        if filename in self._dataframes:
            return self._dataframes[filename]
        path = os.path.join(self._csv_folder, filename)
        if not os.path.exists(path):
            if required:
                raise FileNotFoundError(f"Required CSV file not found: {path}")
            logger.warning("Optional CSV file not found: %s", path)
            return None
        df = pd.read_csv(path, low_memory=False)
        self._dataframes[filename] = df
        logger.info("Loaded %s: %d rows, %d columns", filename, len(df), len(df.columns))
        return df

    def load_all(self):
        if self._loaded:
            return
        self.load_customers()
        self.load_customer_features()
        self.load_customers_enriched()
        self.load_transactions()
        self.load_behavioral_events()
        self.load_product_holdings()
        self.load_offer_catalogue()
        self.load_offer_log()
        self._loaded = True
        logger.info("All CSV files loaded from %s", self._csv_folder)

    def load_customers(self) -> pd.DataFrame:
        return self._load_csv("customers.csv")

    def load_customer_features(self) -> pd.DataFrame:
        return self._load_csv("customer_features.csv")

    def load_transactions(self) -> pd.DataFrame:
        return self._load_csv("transactions.csv")

    def load_behavioral_events(self) -> pd.DataFrame:
        return self._load_csv("behavioral_events.csv")

    def load_product_holdings(self) -> pd.DataFrame:
        return self._load_csv("product_holdings.csv")

    def load_offer_catalogue(self) -> pd.DataFrame:
        return self._load_csv("offer_catalogue.csv")

    def load_offer_log(self) -> pd.DataFrame:
        return self._load_csv("offer_log.csv")

    def load_customers_enriched(self) -> pd.DataFrame:
        if "customers_enriched" in self._dataframes:
            return self._dataframes["customers_enriched"]
        path = os.path.join(self._csv_folder, "customers_enriched.csv")
        if os.path.exists(path):
            return self._load_csv("customers_enriched.csv")
        files_folder = _get_files_folder_path()
        if files_folder:
            files_path = os.path.join(files_folder, "customers_enriched.csv")
            if os.path.exists(files_path):
                df = pd.read_csv(files_path, low_memory=False)
                self._dataframes["customers_enriched"] = df
                logger.info("Loaded customers_enriched from files folder: %d rows, %d columns", len(df), len(df.columns))
                return df
        logger.warning("customers_enriched.csv not found in any location")
        return pd.DataFrame()

    def get_customers(self) -> pd.DataFrame:
        return self.load_customers()

    def get_customers_enriched(self) -> pd.DataFrame:
        return self.load_customers_enriched()

    def get_customer_features(self) -> pd.DataFrame:
        return self.load_customer_features()

    def get_transactions(self) -> pd.DataFrame:
        return self.load_transactions()

    def get_behavioral_events(self) -> pd.DataFrame:
        return self.load_behavioral_events()

    def get_product_holdings(self) -> pd.DataFrame:
        return self.load_product_holdings()

    def get_offer_catalogue(self) -> pd.DataFrame:
        return self.load_offer_catalogue()

    def get_offer_log(self) -> pd.DataFrame:
        return self.load_offer_log()

    def _parse_customer_id(self, raw_id) -> str:
        s = str(raw_id).strip().upper().replace("CUST_", "").replace("CUST", "")
        s = s.lstrip("0")
        return f"CUST_{s}" if s else "CUST_000000"

    def normalize_customer_ids(self):
        for name in list(self._dataframes.keys()):
            df = self._dataframes[name]
            if "customer_id" in df.columns:
                df["customer_id"] = df["customer_id"].astype(str).apply(self._parse_customer_id)
                self._dataframes[name] = df


csv_loader = CSVLoader()
