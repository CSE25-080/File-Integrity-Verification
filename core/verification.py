"""File integrity verification engine comparing live files against a SHA-256 baseline."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from core.activity_logger import ActivityLogger
from core.hashing import compute_sha256, normalize_path_key, scan_folder

STATUS_UNCHANGED = "UNCHANGED"
STATUS_MODIFIED = "MODIFIED"
STATUS_NEW = "NEW FILE"
STATUS_DELETED = "DELETED FILE"
STATUS_ERROR = "ERROR"

_STATUS_SORT_ORDER = {
    STATUS_MODIFIED: 0,
    STATUS_NEW: 1,
    STATUS_DELETED: 2,
    STATUS_ERROR: 3,
    STATUS_UNCHANGED: 4,
}


def _is_under_any_folder(file_path: str, folders: list[str]) -> bool:
    """Return True if file_path resides inside any folder in folders."""
    norm_file = normalize_path_key(file_path)
    for folder in folders:
        norm_folder = normalize_path_key(folder)
        try:
            if os.path.commonpath([norm_file, norm_folder]) == norm_folder:
                return True
        except ValueError:
            continue
    return False


def verify_integrity(
    baseline_data: dict,
    current_file_paths: list[str] | None = None,
    scan_folders: list[str] | None = None,
    recursive: bool = True,
    logger: ActivityLogger | None = None,
) -> dict:
    """Compare current file states and SHA-256 hashes against a saved baseline."""
    scan_timestamp = datetime.now().isoformat(timespec="seconds")
    baseline_files: dict[str, dict] = baseline_data.get("files", {})
    baseline_name = baseline_data.get("baseline_name", "Unknown Baseline")
    baseline_path = baseline_data.get("baseline_path", "")

    folders_to_scan = [os.path.abspath(str(f)) for f in (scan_folders or []) if f]
    target_files: dict[str, str] = {}
    records: list[dict] = []

    for raw_path in current_file_paths or []:
        abs_path = os.path.abspath(str(raw_path))
        target_files[normalize_path_key(abs_path)] = abs_path

    for folder in folders_to_scan:
        found_files, folder_errors = scan_folder(folder, recursive=recursive)
        if logger:
            logger.log(
                "FILE_SCAN",
                f"Scanned folder '{folder}' ({len(found_files)} file(s) found)",
                status="INFO",
                target=folder,
                details=f"Scan errors: {len(folder_errors)}",
            )
        for fpath in found_files:
            target_files[normalize_path_key(fpath)] = fpath
        for err in folder_errors:
            records.append(
                {
                    "file_name": err["file_name"],
                    "file_path": err["file_path"],
                    "path_key": normalize_path_key(err["file_path"]),
                    "status": STATUS_ERROR,
                    "old_hash": None,
                    "new_hash": None,
                    "old_size": None,
                    "new_size": None,
                    "baseline_mtime": None,
                    "current_mtime": None,
                    "detection_timestamp": scan_timestamp,
                    "details": f"Folder scan error: {err['error']}",
                }
            )
            if logger:
                logger.log(
                    "ERROR",
                    f"Folder scan error on {err['file_name']}",
                    status="ERROR",
                    target=err["file_path"],
                    details=err["error"],
                )

    # 1. Check every file recorded in the baseline
    for path_key, base_entry in baseline_files.items():
        base_path = base_entry["file_path"]
        base_name = base_entry.get("file_name") or os.path.basename(base_path)
        old_hash = base_entry.get("sha256")
        old_size = base_entry.get("file_size")
        base_mtime = base_entry.get("modified_time")

        candidate_path = target_files.get(path_key)
        if candidate_path is None or not os.path.exists(candidate_path):
            # If the file belonged to a scanned folder and wasn't found, or doesn't exist on disk -> DELETED
            if (folders_to_scan and _is_under_any_folder(base_path, folders_to_scan)) or not os.path.exists(base_path):
                records.append(
                    {
                        "file_name": base_name,
                        "file_path": base_path,
                        "path_key": path_key,
                        "status": STATUS_DELETED,
                        "old_hash": old_hash,
                        "new_hash": None,
                        "old_size": old_size,
                        "new_size": None,
                        "baseline_mtime": base_mtime,
                        "current_mtime": None,
                        "detection_timestamp": scan_timestamp,
                        "details": "File present in baseline is missing from the current target.",
                    }
                )
                if logger:
                    logger.log(
                        "FILE_DELETED",
                        f"Deleted file detected: {base_name}",
                        status="ALERT",
                        target=base_path,
                        details=f"Expected SHA-256: {old_hash}",
                    )
                continue
            # Otherwise the file is outside scanned folders and still exists on disk: verify it directly
            candidate_path = base_path

        hash_result = compute_sha256(candidate_path)
        if hash_result["status"] == "ERROR":
            records.append(
                {
                    "file_name": base_name,
                    "file_path": candidate_path,
                    "path_key": path_key,
                    "status": STATUS_ERROR,
                    "old_hash": old_hash,
                    "new_hash": None,
                    "old_size": old_size,
                    "new_size": None,
                    "baseline_mtime": base_mtime,
                    "current_mtime": None,
                    "detection_timestamp": scan_timestamp,
                    "details": hash_result["error"] or "Failed to read or hash file.",
                }
            )
            if logger:
                logger.log(
                    "ERROR",
                    f"Error verifying {base_name}",
                    status="ERROR",
                    target=candidate_path,
                    details=hash_result["error"],
                )
            continue

        new_hash = hash_result["sha256"]
        if new_hash == old_hash:
            metadata_changed = hash_result["modified_time"] != base_mtime
            detail_msg = (
                "SHA-256 matches baseline (file timestamp changed, content identical)."
                if metadata_changed
                else "SHA-256 matches baseline."
            )
            records.append(
                {
                    "file_name": base_name,
                    "file_path": hash_result["file_path"],
                    "path_key": path_key,
                    "status": STATUS_UNCHANGED,
                    "old_hash": old_hash,
                    "new_hash": new_hash,
                    "old_size": old_size,
                    "new_size": hash_result["file_size"],
                    "baseline_mtime": base_mtime,
                    "current_mtime": hash_result["modified_time"],
                    "detection_timestamp": scan_timestamp,
                    "details": detail_msg,
                }
            )
        else:
            records.append(
                {
                    "file_name": base_name,
                    "file_path": hash_result["file_path"],
                    "path_key": path_key,
                    "status": STATUS_MODIFIED,
                    "old_hash": old_hash,
                    "new_hash": new_hash,
                    "old_size": old_size,
                    "new_size": hash_result["file_size"],
                    "baseline_mtime": base_mtime,
                    "current_mtime": hash_result["modified_time"],
                    "detection_timestamp": scan_timestamp,
                    "details": "SHA-256 digest differs from baseline.",
                }
            )
            if logger:
                logger.log(
                    "FILE_MODIFIED",
                    f"Modified file detected: {base_name}",
                    status="WARNING",
                    target=hash_result["file_path"],
                    details=f"Old={old_hash[:12]}... -> New={new_hash[:12]}...",
                )

    # 2. Check for new files present in current selection/folders but absent from baseline
    for path_key, target_path in target_files.items():
        if path_key in baseline_files:
            continue

        hash_result = compute_sha256(target_path)
        if hash_result["status"] == "ERROR":
            records.append(
                {
                    "file_name": hash_result["file_name"],
                    "file_path": hash_result["file_path"],
                    "path_key": path_key,
                    "status": STATUS_ERROR,
                    "old_hash": None,
                    "new_hash": None,
                    "old_size": None,
                    "new_size": None,
                    "baseline_mtime": None,
                    "current_mtime": None,
                    "detection_timestamp": scan_timestamp,
                    "details": hash_result["error"] or "Failed to read or hash new file.",
                }
            )
            if logger:
                logger.log(
                    "ERROR",
                    f"Error reading new file {hash_result['file_name']}",
                    status="ERROR",
                    target=hash_result["file_path"],
                    details=hash_result["error"],
                )
        else:
            records.append(
                {
                    "file_name": hash_result["file_name"],
                    "file_path": hash_result["file_path"],
                    "path_key": path_key,
                    "status": STATUS_NEW,
                    "old_hash": None,
                    "new_hash": hash_result["sha256"],
                    "old_size": None,
                    "new_size": hash_result["file_size"],
                    "baseline_mtime": None,
                    "current_mtime": hash_result["modified_time"],
                    "detection_timestamp": scan_timestamp,
                    "details": "File exists in current scan target but not in baseline.",
                }
            )
            if logger:
                logger.log(
                    "FILE_NEW",
                    f"New file detected: {hash_result['file_name']}",
                    status="INFO",
                    target=hash_result["file_path"],
                    details=f"SHA-256: {hash_result['sha256']}",
                )

    records.sort(key=lambda r: (_STATUS_SORT_ORDER.get(r["status"], 99), r["file_name"].lower()))

    summary = {
        "total_checked": len(records),
        "unchanged": sum(1 for r in records if r["status"] == STATUS_UNCHANGED),
        "modified": sum(1 for r in records if r["status"] == STATUS_MODIFIED),
        "new_files": sum(1 for r in records if r["status"] == STATUS_NEW),
        "deleted_files": sum(1 for r in records if r["status"] == STATUS_DELETED),
        "errors": sum(1 for r in records if r["status"] == STATUS_ERROR),
    }

    if logger:
        logger.log(
            "VERIFICATION",
            (
                f"Integrity verification completed against '{baseline_name}': "
                f"Total={summary['total_checked']}, Unchanged={summary['unchanged']}, "
                f"Modified={summary['modified']}, New={summary['new_files']}, "
                f"Deleted={summary['deleted_files']}, Errors={summary['errors']}"
            ),
            status="INFO",
            target=baseline_path or baseline_name,
        )

    return {
        "scan_timestamp": scan_timestamp,
        "baseline_name": baseline_name,
        "baseline_path": baseline_path,
        "scanned_folders": folders_to_scan,
        "summary": summary,
        "records": records,
    }
