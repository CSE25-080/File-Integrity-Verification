"""Local persistent activity logger for File Integrity Verification System."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path


class ActivityLogger:
    """Records timestamped security and operational events locally."""

    def __init__(self, logs_dir: str | Path) -> None:
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.jsonl_path = self.logs_dir / "activity_log.jsonl"
        self.text_log_path = self.logs_dir / "activity.log"

    def log(
        self,
        event_type: str,
        message: str,
        status: str = "INFO",
        target: str | None = None,
        details: str | None = None,
    ) -> dict:
        """Append a structured log record to both JSONL and plain-text logs."""
        timestamp = datetime.now().isoformat(timespec="seconds")
        entry = {
            "timestamp": timestamp,
            "event_type": event_type,
            "status": status,
            "target": target or "-",
            "message": message,
            "details": details or "",
        }

        with open(self.jsonl_path, "a", encoding="utf-8") as jsonl_file:
            jsonl_file.write(json.dumps(entry, ensure_ascii=False) + "\n")

        detail_suffix = f" | Details: {details}" if details else ""
        line = (
            f"[{timestamp}] [{status}] [{event_type}] "
            f"Target={entry['target']} | {message}{detail_suffix}\n"
        )
        with open(self.text_log_path, "a", encoding="utf-8") as text_file:
            text_file.write(line)

        return entry

    def get_logs(
        self,
        limit: int | None = None,
        event_type: str | None = None,
        newest_first: bool = True,
    ) -> list[dict]:
        """Read saved activity log entries, optionally filtered and limited."""
        if not self.jsonl_path.exists():
            return []

        records: list[dict] = []
        with open(self.jsonl_path, "r", encoding="utf-8") as jsonl_file:
            for line in jsonl_file:
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    record = json.loads(stripped)
                except json.JSONDecodeError:
                    continue
                if event_type and event_type != "ALL" and record.get("event_type") != event_type:
                    continue
                records.append(record)

        if newest_first:
            records.reverse()

        if limit is not None and limit > 0:
            return records[:limit]
        return records

    def export_logs_text(self, destination_path: str | Path) -> Path:
        """Export all activity logs to a user-specified text file."""
        dest = Path(destination_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        logs = self.get_logs(newest_first=False)
        with open(dest, "w", encoding="utf-8") as out_file:
            out_file.write("FILE INTEGRITY VERIFICATION SYSTEM - ACTIVITY LOG EXPORT\n")
            out_file.write(f"Exported At: {datetime.now().isoformat(timespec='seconds')}\n")
            out_file.write("=" * 72 + "\n\n")
            for entry in logs:
                detail_suffix = f" | Details: {entry['details']}" if entry.get("details") else ""
                out_file.write(
                    f"[{entry['timestamp']}] [{entry['status']}] [{entry['event_type']}] "
                    f"Target={entry['target']} | {entry['message']}{detail_suffix}\n"
                )
        return dest
