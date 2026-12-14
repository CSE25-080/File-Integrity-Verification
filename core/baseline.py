"""Baseline creation, saving, and loading for SHA-256 file integrity states."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from core.activity_logger import ActivityLogger
from core.hashing import compute_sha256, normalize_path_key


def create_baseline(
    file_paths: list[str],
    source_folders: list[str] | None = None,
    baseline_name: str = "baseline",
    logger: ActivityLogger | None = None,
) -> dict:
    """Hash all selected files with SHA-256 and construct a baseline dictionary."""
    created_at = datetime.now().isoformat(timespec="seconds")
    files_map: dict[str, dict] = {}
    errors: list[dict] = []

    seen_keys: set[str] = set()
    for raw_path in file_paths:
        abs_path = os.path.abspath(str(raw_path))
        key = normalize_path_key(abs_path)
        if key in seen_keys:
            continue
        seen_keys.add(key)

        result = compute_sha256(abs_path)
        if result["status"] == "OK":
            files_map[key] = {
                "file_name": result["file_name"],
                "file_path": result["file_path"],
                "path_key": key,
                "file_size": result["file_size"],
                "modified_time": result["modified_time"],
                "hash_timestamp": result["hash_timestamp"],
                "sha256": result["sha256"],
            }
            if logger:
                logger.log(
                    "HASH_GENERATED",
                    f"Computed SHA-256 hash for {result['file_name']}",
                    status="INFO",
                    target=result["file_path"],
                    details=f"SHA-256: {result['sha256']}",
                )
        else:
            errors.append(
                {
                    "file_name": result["file_name"],
                    "file_path": result["file_path"],
                    "error": result["error"] or "Unknown hashing error",
                }
            )
            if logger:
                logger.log(
                    "ERROR",
                    f"Failed to hash {result['file_name']} during baseline creation",
                    status="ERROR",
                    target=result["file_path"],
                    details=result["error"],
                )

    normalized_folders = [os.path.abspath(str(f)) for f in (source_folders or [])]

    baseline_data = {
        "application": "FILE INTEGRITY VERIFICATION SYSTEM",
        "version": "1.0",
        "algorithm": "SHA-256",
        "baseline_name": baseline_name,
        "created_at": created_at,
        "source_folders": normalized_folders,
        "total_files": len(files_map),
        "error_count": len(errors),
        "files": files_map,
        "errors": errors,
    }
    return baseline_data


def save_baseline(
    baseline_data: dict,
    destination_path: str | Path,
    overwrite: bool = False,
    logger: ActivityLogger | None = None,
) -> Path:
    """Save a baseline dictionary to JSON. Never silently overwrites existing files."""
    dest = Path(destination_path)
    if dest.exists() and not overwrite:
        raise FileExistsError(
            f"Baseline file already exists at '{dest}'. Explicit confirmation is required to overwrite."
        )

    dest.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(baseline_data)
    payload["baseline_name"] = dest.name

    with open(dest, "w", encoding="utf-8") as file_handle:
        json.dump(payload, file_handle, indent=2, ensure_ascii=False)

    if logger:
        logger.log(
            "BASELINE_CREATED",
            f"Saved baseline '{dest.name}' with {payload.get('total_files', 0)} file(s)",
            status="INFO",
            target=str(dest.resolve()),
            details=f"Errors during creation: {payload.get('error_count', 0)}",
        )

    return dest.resolve()


def load_baseline(
    source_path: str | Path,
    logger: ActivityLogger | None = None,
) -> dict:
    """Load and validate an existing baseline JSON file."""
    src = Path(source_path)
    if not src.exists():
        raise FileNotFoundError(f"Baseline file not found: {src}")

    with open(src, "r", encoding="utf-8") as file_handle:
        data = json.load(file_handle)

    if not isinstance(data, dict) or "files" not in data or not isinstance(data["files"], dict):
        raise ValueError("Invalid baseline JSON structure: missing 'files' dictionary.")

    if data.get("algorithm") != "SHA-256":
        raise ValueError(
            f"Unsupported baseline hash algorithm: {data.get('algorithm')}. Expected SHA-256."
        )

    # Ensure path keys are normalized for the current host
    normalized_files: dict[str, dict] = {}
    for _, entry in data["files"].items():
        if not isinstance(entry, dict) or "file_path" not in entry or "sha256" not in entry:
            raise ValueError("Invalid file record found inside baseline JSON.")
        key = normalize_path_key(entry["file_path"])
        entry_copy = dict(entry)
        entry_copy["path_key"] = key
        normalized_files[key] = entry_copy

    data["files"] = normalized_files
    data["baseline_path"] = str(src.resolve())
    data["baseline_name"] = data.get("baseline_name") or src.name

    if logger:
        logger.log(
            "BASELINE_LOADED",
            f"Loaded baseline '{data['baseline_name']}' ({len(normalized_files)} file(s))",
            status="INFO",
            target=str(src.resolve()),
            details=f"Created at: {data.get('created_at', 'Unknown')}",
        )

    return data
