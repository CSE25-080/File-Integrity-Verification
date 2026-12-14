"""Shared application state and navigation controller for the GUI."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

from core.activity_logger import ActivityLogger
from core.change_tracker import ChangeTracker
from core.hashing import get_file_metadata, normalize_path_key


class AppState:
    """Centralized runtime state shared across all sidebar views."""

    def __init__(self, project_root: str | Path) -> None:
        self.project_root = Path(project_root).resolve()
        self.data_dir = self.project_root / "data"
        self.baselines_dir = self.data_dir / "baselines"
        self.logs_dir = self.data_dir / "logs"
        self.reports_dir = self.data_dir / "reports"
        self.sample_lab_dir = self.project_root / "sample_lab"

        self.baselines_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

        self.logger = ActivityLogger(self.logs_dir)
        self.change_tracker = ChangeTracker(self.logs_dir / "change_analysis.json")

        self.selected_files: list[str] = []
        self.selected_folders: list[str] = []
        self.recursive_scan: bool = True
        self.selected_file_records: dict[str, dict] = {}

        self.current_baseline: dict | None = None
        self.current_baseline_path: str | None = None
        self.last_verification: dict | None = None

        self._navigate_callback: Callable[[str], None] | None = None
        self._refresh_callbacks: list[Callable[[], None]] = []

    def set_navigation_callback(self, callback: Callable[[str], None]) -> None:
        self._navigate_callback = callback

    def navigate_to(self, section_key: str) -> None:
        if self._navigate_callback is not None:
            self._navigate_callback(section_key)

    def register_refresh_callback(self, callback: Callable[[], None]) -> None:
        self._refresh_callbacks.append(callback)

    def notify_change(self) -> None:
        for cb in self._refresh_callbacks:
            cb()

    def add_files(self, file_paths: list[str]) -> int:
        """Add individual files to selection without duplicates; returns count added."""
        added = 0
        existing_keys = {normalize_path_key(p) for p in self.selected_files}
        for raw_path in file_paths:
            abs_path = os.path.abspath(raw_path)
            key = normalize_path_key(abs_path)
            if key not in existing_keys:
                self.selected_files.append(abs_path)
                existing_keys.add(key)
                added += 1
            meta = get_file_metadata(abs_path)
            prev = self.selected_file_records.get(key)
            if prev and prev.get("sha256"):
                meta["sha256"] = prev["sha256"]
            else:
                meta["sha256"] = ""
            self.selected_file_records[key] = meta
        return added

    def remove_file(self, file_path: str) -> None:
        key = normalize_path_key(file_path)
        self.selected_files = [p for p in self.selected_files if normalize_path_key(p) != key]
        self.selected_file_records.pop(key, None)

    def clear_selection(self) -> None:
        self.selected_files.clear()
        self.selected_folders.clear()
        self.selected_file_records.clear()
