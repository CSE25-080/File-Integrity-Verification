"""Tracking and user documentation for Expected and Unexpected file changes."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from core.activity_logger import ActivityLogger
from core.hashing import normalize_path_key
from core.verification import STATUS_DELETED, STATUS_MODIFIED, STATUS_NEW

CHANGE_STATUSES = {STATUS_MODIFIED, STATUS_NEW, STATUS_DELETED}
VALID_CLASSIFICATIONS = {"EXPECTED", "UNEXPECTED", "PENDING"}


class ChangeTracker:
    """Manages user-provided Expected/Unexpected classifications and explanations."""

    def __init__(self, storage_path: str | Path) -> None:
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.records: dict[str, dict] = {}
        self.load()

    def _make_key(self, file_path: str, change_type: str, baseline_name: str) -> str:
        return f"{normalize_path_key(file_path)}|{change_type}|{baseline_name}"

    def load(self) -> None:
        """Load persisted change analysis records from disk if present."""
        if not self.storage_path.exists():
            self.records = {}
            return
        try:
            with open(self.storage_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict) and isinstance(data.get("changes"), dict):
                self.records = data["changes"]
            else:
                self.records = {}
        except (OSError, json.JSONDecodeError):
            self.records = {}

    def save(self) -> None:
        """Persist current change analysis records to JSON."""
        payload = {
            "updated_at": datetime.now().isoformat(timespec="seconds"),
            "changes": self.records,
        }
        with open(self.storage_path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)

    def sync_from_verification(self, verification_result: dict) -> list[dict]:
        """Extract detected changes from a verification run without auto-classifying them."""
        baseline_name = verification_result.get("baseline_name", "Unknown Baseline")
        synced: list[dict] = []

        for record in verification_result.get("records", []):
            status = record.get("status")
            if status not in CHANGE_STATUSES:
                continue

            key = self._make_key(record["file_path"], status, baseline_name)
            existing = self.records.get(key)

            # Reuse existing user classification ONLY if hashes still match the same change state
            if (
                existing
                and existing.get("old_hash") == record.get("old_hash")
                and existing.get("new_hash") == record.get("new_hash")
            ):
                classification = existing.get("classification", "PENDING")
                explanation = existing.get("explanation", "")
                documented_timestamp = existing.get("documented_timestamp", "")
            else:
                # Never automatically assume expected or malicious
                classification = "PENDING"
                explanation = ""
                documented_timestamp = ""

            entry = {
                "record_key": key,
                "file_name": record["file_name"],
                "file_path": record["file_path"],
                "change_type": status,
                "classification": classification,
                "explanation": explanation,
                "old_hash": record.get("old_hash") or "N/A",
                "new_hash": record.get("new_hash") or "N/A",
                "detection_timestamp": record.get("detection_timestamp", ""),
                "documented_timestamp": documented_timestamp,
                "baseline_name": baseline_name,
            }
            self.records[key] = entry
            synced.append(entry)

        self.save()
        return synced

    def classify_change(
        self,
        file_path: str,
        change_type: str,
        baseline_name: str,
        classification: str,
        explanation: str,
        old_hash: str | None = None,
        new_hash: str | None = None,
        detection_timestamp: str | None = None,
        logger: ActivityLogger | None = None,
    ) -> dict:
        """Save the user's explicit EXPECTED or UNEXPECTED classification and reason."""
        upper_class = classification.strip().upper()
        if upper_class not in {"EXPECTED", "UNEXPECTED"}:
            raise ValueError("Classification must be 'EXPECTED' or 'UNEXPECTED'.")

        clean_explanation = explanation.strip()
        if not clean_explanation:
            raise ValueError("Please provide a written explanation for the change.")

        key = self._make_key(file_path, change_type, baseline_name)
        existing = self.records.get(key, {})
        now_ts = datetime.now().isoformat(timespec="seconds")

        entry = {
            "record_key": key,
            "file_name": existing.get("file_name") or Path(file_path).name,
            "file_path": file_path,
            "change_type": change_type,
            "classification": upper_class,
            "explanation": clean_explanation,
            "old_hash": old_hash if old_hash is not None else existing.get("old_hash", "N/A"),
            "new_hash": new_hash if new_hash is not None else existing.get("new_hash", "N/A"),
            "detection_timestamp": (
                detection_timestamp
                if detection_timestamp is not None
                else existing.get("detection_timestamp", now_ts)
            ),
            "documented_timestamp": now_ts,
            "baseline_name": baseline_name,
        }
        self.records[key] = entry
        self.save()

        if logger:
            logger.log(
                "CHANGE_CLASSIFIED",
                f"Marked {entry['file_name']} ({change_type}) as {upper_class}",
                status="INFO" if upper_class == "EXPECTED" else "WARNING",
                target=file_path,
                details=f"Reason: {clean_explanation}",
            )

        return entry

    def get_changes_for_verification(self, verification_result: dict) -> list[dict]:
        """Return change entries matching the latest verification result."""
        baseline_name = verification_result.get("baseline_name", "Unknown Baseline")
        results: list[dict] = []
        for record in verification_result.get("records", []):
            status = record.get("status")
            if status not in CHANGE_STATUSES:
                continue
            key = self._make_key(record["file_path"], status, baseline_name)
            if key in self.records:
                results.append(self.records[key])
            else:
                results.append(
                    {
                        "record_key": key,
                        "file_name": record["file_name"],
                        "file_path": record["file_path"],
                        "change_type": status,
                        "classification": "PENDING",
                        "explanation": "",
                        "old_hash": record.get("old_hash") or "N/A",
                        "new_hash": record.get("new_hash") or "N/A",
                        "detection_timestamp": record.get("detection_timestamp", ""),
                        "documented_timestamp": "",
                        "baseline_name": baseline_name,
                    }
                )
        return results
