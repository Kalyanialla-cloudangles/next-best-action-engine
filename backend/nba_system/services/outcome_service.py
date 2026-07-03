import csv
import logging
import os
import sys
import threading
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def _get_dataset_path() -> str:
    return os.path.normpath(os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
        "dataset"
    ))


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


OUTCOME_COLUMNS = [
    "outcome_id", "customer_id", "product", "recommended_date",
    "recommended_score", "action_taken", "outcome_status",
    "conversion_date", "revenue_generated", "rm_name", "last_updated",
]

VALID_STATUSES = {"PENDING", "CONTACTED", "INTERESTED", "REJECTED", "NO_RESPONSE", "CONVERTED"}


class OutcomeService:
    def __init__(self, csv_folder: Optional[str] = None):
        self._csv_folder = csv_folder or _get_dataset_path()
        self._csv_path = os.path.join(self._csv_folder, "recommendation_outcomes.csv")
        self._lock = threading.Lock()
        self._ensure_csv()

    def _ensure_csv(self):
        os.makedirs(self._csv_folder, exist_ok=True)
        if not os.path.exists(self._csv_path):
            with open(self._csv_path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(OUTCOME_COLUMNS)

    def _next_id(self) -> str:
        return f"OUT_{int(datetime.now().timestamp() * 1000)}"

    def _now_str(self) -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def create_outcome(
        self,
        customer_id: str,
        product: str,
        recommended_score: float = 0.0,
        action_taken: str = "",
        outcome_status: str = "PENDING",
        revenue_generated: float = 0.0,
        rm_name: str = "RM Manager",
    ) -> Dict[str, Any]:
        outcome_id = self._next_id()
        now = self._now_str()

        row = [
            outcome_id, customer_id, product, now,
            str(round(recommended_score, 6)), action_taken, outcome_status,
            "", str(round(revenue_generated, 2)), rm_name, now,
        ]

        with self._lock:
            file_exists = os.path.exists(self._csv_path)
            with open(self._csv_path, "a", newline="") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(OUTCOME_COLUMNS)
                writer.writerow(row)

        logger.info(
            "Outcome created: %s for customer %s, product %s, status %s",
            outcome_id, customer_id, product, outcome_status,
        )

        # Additive: also persist to PostgreSQL (fails silently)
        persistence = _get_persistence()
        if persistence is not None:
            try:
                persistence.save_outcome(
                    customer_id=customer_id,
                    recommendation_id=outcome_id,
                    status=outcome_status,
                    revenue_generated=revenue_generated,
                )
            except Exception as exc:
                logger.debug("PostgreSQL outcome save skipped: %s", exc)

        return self._row_to_dict(row)

    def update_outcome(
        self,
        outcome_id: str,
        status: Optional[str] = None,
        revenue_generated: Optional[float] = None,
        action_taken: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        if status is not None and status not in VALID_STATUSES:
            raise ValueError(
                f"Invalid status '{status}'. Valid: {', '.join(sorted(VALID_STATUSES))}"
            )

        with self._lock:
            rows: List[List[str]] = []
            updated_row = None
            if os.path.exists(self._csv_path):
                with open(self._csv_path, "r", newline="") as f:
                    reader = csv.reader(f)
                    header = next(reader)
                    rows.append(header)
                    for row in reader:
                        if row and row[0] == outcome_id:
                            if status is not None:
                                row[6] = status
                            if revenue_generated is not None:
                                row[8] = str(round(revenue_generated, 2))
                            if action_taken is not None:
                                row[5] = action_taken
                            if status == "CONVERTED" and not row[7]:
                                row[7] = self._now_str()
                            row[10] = self._now_str()
                            updated_row = list(row)
                        rows.append(row)

            if updated_row is None:
                logger.warning("Outcome not found: %s", outcome_id)
                return None

            with open(self._csv_path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerows(rows)

        logger.info("Outcome updated: %s, status=%s", outcome_id, status)

        # Additive: also update PostgreSQL (fails silently)
        persistence = _get_persistence()
        if persistence is not None:
            try:
                persistence.update_outcome_status(
                    recommendation_id=outcome_id,
                    status=status or "",
                    revenue_generated=revenue_generated,
                )
            except Exception as exc:
                logger.debug("PostgreSQL outcome update skipped: %s", exc)

        return self._row_to_dict(updated_row)

    def get_customer_outcomes(self, customer_id: str) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        if not os.path.exists(self._csv_path):
            return results

        with self._lock:
            with open(self._csv_path, "r", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("customer_id", "").strip() == customer_id:
                        results.append(self._row_to_dict(list(row.values())))

        return sorted(results, key=lambda x: x["last_updated"], reverse=True)

    def get_outcome_by_id(self, outcome_id: str) -> Optional[Dict[str, Any]]:
        if not os.path.exists(self._csv_path):
            return None

        with self._lock:
            with open(self._csv_path, "r", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("outcome_id", "").strip() == outcome_id:
                        return self._row_to_dict(list(row.values()))
        return None

    def get_conversion_metrics(self) -> Dict[str, Any]:
        total = 0
        status_counts: Dict[str, int] = {}
        total_revenue = 0.0
        product_conversions: Dict[str, int] = {}
        rm_conversions: Dict[str, int] = {}

        if not os.path.exists(self._csv_path):
            return self._empty_metrics()

        with self._lock:
            with open(self._csv_path, "r", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    total += 1
                    status = row.get("outcome_status", "PENDING")
                    status_counts[status] = status_counts.get(status, 0) + 1

                    try:
                        rev = float(row.get("revenue_generated", 0) or 0)
                        total_revenue += rev
                    except (ValueError, TypeError):
                        pass

                    if status == "CONVERTED":
                        product = row.get("product", "unknown")
                        product_conversions[product] = product_conversions.get(product, 0) + 1
                        rm_name = row.get("rm_name", "Unknown")
                        rm_conversions[rm_name] = rm_conversions.get(rm_name, 0) + 1

        converted = status_counts.get("CONVERTED", 0)
        conversion_rate = round((converted / total * 100), 2) if total > 0 else 0.0
        top_product = max(product_conversions, key=product_conversions.get) if product_conversions else "N/A"
        top_rm = max(rm_conversions, key=rm_conversions.get) if rm_conversions else "N/A"

        return {
            "total_recommendations": total,
            "pending": status_counts.get("PENDING", 0),
            "contacted": status_counts.get("CONTACTED", 0),
            "interested": status_counts.get("INTERESTED", 0),
            "rejected": status_counts.get("REJECTED", 0),
            "no_response": status_counts.get("NO_RESPONSE", 0),
            "converted": converted,
            "conversion_rate": conversion_rate,
            "revenue_generated": round(total_revenue, 2),
            "top_converting_product": top_product,
            "top_rm": top_rm,
        }

    def get_revenue_metrics(self) -> Dict[str, Any]:
        return self.get_conversion_metrics()

    def outcome_exists(self, customer_id: str, product: str) -> bool:
        if not os.path.exists(self._csv_path):
            return False
        with self._lock:
            with open(self._csv_path, "r", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if (row.get("customer_id", "").strip() == customer_id
                            and row.get("product", "").strip() == product
                            and row.get("outcome_status", "").strip() in ("PENDING", "CONTACTED", "INTERESTED")):
                        return True
        return False

    def _row_to_dict(self, row) -> Dict[str, Any]:
        if isinstance(row, dict):
            return {
                "outcome_id": row.get("outcome_id", ""),
                "customer_id": row.get("customer_id", ""),
                "product": row.get("product", ""),
                "recommended_date": row.get("recommended_date", ""),
                "recommended_score": float(row.get("recommended_score", 0) or 0),
                "action_taken": row.get("action_taken", ""),
                "outcome_status": row.get("outcome_status", "PENDING"),
                "conversion_date": row.get("conversion_date", "") or "",
                "revenue_generated": float(row.get("revenue_generated", 0) or 0),
                "rm_name": row.get("rm_name", ""),
                "last_updated": row.get("last_updated", ""),
            }
        return {
            "outcome_id": str(row[0]),
            "customer_id": str(row[1]),
            "product": str(row[2]),
            "recommended_date": str(row[3]),
            "recommended_score": float(row[4]) if row[4] else 0.0,
            "action_taken": str(row[5]),
            "outcome_status": str(row[6]),
            "conversion_date": str(row[7]) if len(row) > 7 else "",
            "revenue_generated": float(row[8]) if len(row) > 8 and row[8] else 0.0,
            "rm_name": str(row[9]) if len(row) > 9 else "",
            "last_updated": str(row[10]) if len(row) > 10 else "",
        }

    @staticmethod
    def _empty_metrics() -> Dict[str, Any]:
        return {
            "total_recommendations": 0,
            "pending": 0,
            "contacted": 0,
            "interested": 0,
            "rejected": 0,
            "no_response": 0,
            "converted": 0,
            "conversion_rate": 0.0,
            "revenue_generated": 0.0,
            "top_converting_product": "N/A",
            "top_rm": "N/A",
        }


outcome_service = OutcomeService()
