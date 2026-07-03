import csv
import logging
import os
import sys
import threading
from datetime import datetime
from typing import List, Optional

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


class ActionLogService:
    def __init__(self, csv_folder: Optional[str] = None):
        self._csv_folder = csv_folder or _get_dataset_path()
        self._csv_path = os.path.join(self._csv_folder, "actions_log.csv")
        self._lock = threading.Lock()
        self._ensure_csv()

    def _ensure_csv(self):
        os.makedirs(self._csv_folder, exist_ok=True)
        if not os.path.exists(self._csv_path):
            with open(self._csv_path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["action_id", "customer_id", "action_type", "action_date", "rm_name", "notes", "status"])

    def _next_id(self) -> str:
        return f"ACT_{int(datetime.now().timestamp() * 1000)}"

    def create_action(self, customer_id: str, action_type: str, notes: str = "") -> dict:
        action_id = self._next_id()
        action_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rm_name = "RM Manager"
        status = "Completed"

        row = [action_id, customer_id, action_type, action_date, rm_name, notes, status]

        # Existing CSV write — unchanged
        with self._lock:
            file_exists = os.path.exists(self._csv_path)
            with open(self._csv_path, "a", newline="") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(["action_id", "customer_id", "action_type", "action_date", "rm_name", "notes", "status"])
                writer.writerow(row)

        logger.info("Action created: %s for customer %s (%s)", action_id, customer_id, action_type)

        # Additive: also persist to PostgreSQL (fails silently)
        persistence = _get_persistence()
        if persistence is not None:
            try:
                persistence.save_rm_action(customer_id, action_type, notes)
            except Exception as exc:
                logger.debug("PostgreSQL action save skipped: %s", exc)

        return {
            "action_id": action_id,
            "customer_id": customer_id,
            "action_type": action_type,
            "action_date": action_date,
            "rm_name": rm_name,
            "notes": notes,
            "status": status,
        }

    def get_actions(self, customer_id: str) -> List[dict]:
        results: List[dict] = []
        if not os.path.exists(self._csv_path):
            return results

        with self._lock:
            with open(self._csv_path, "r", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("customer_id", "").strip() == customer_id:
                        results.append({
                            "action_id": row["action_id"],
                            "customer_id": row["customer_id"],
                            "action_type": row["action_type"],
                            "action_date": row["action_date"],
                            "rm_name": row["rm_name"],
                            "notes": row["notes"],
                            "status": row["status"],
                        })

        return sorted(results, key=lambda x: x["action_date"], reverse=True)


action_log_service = ActionLogService()
