"""SHA-256 hashing and safe file metadata utilities using Python's hashlib."""

from __future__ import annotations

import hashlib
import os
from datetime import datetime
from pathlib import Path
from typing import Callable

CHUNK_SIZE = 65536  # 64 KB chunks to avoid loading large files into memory


def normalize_path_key(file_path: str | Path) -> str:
    """Return a canonical normalized path key for cross-call comparisons on Windows."""
    return os.path.normcase(os.path.abspath(str(file_path)))


def format_file_size(size_bytes: int | None) -> str:
    """Convert byte size into a beginner-friendly human-readable string."""
    if size_bytes is None or size_bytes < 0:
        return "N/A"
    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(size_bytes)
    for unit in units:
        if size < 1024.0 or unit == units[-1]:
            return f"{int(size)} B" if unit == "B" else f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size_bytes} B"


def _format_mtime(mtime: float) -> str:
    """Format a POSIX mtime timestamp into ISO-8601 seconds precision."""
    return datetime.fromtimestamp(mtime).isoformat(timespec="seconds")


def get_file_metadata(file_path: str | Path) -> dict:
    """Safely collect file metadata without reading or executing the file."""
    raw_path = Path(file_path)
    abs_path = os.path.abspath(str(raw_path))
    path_key = normalize_path_key(abs_path)
    file_name = os.path.basename(abs_path) or abs_path

    try:
        if not os.path.exists(abs_path):
            raise FileNotFoundError(f"File not found: {abs_path}")
        if os.path.isdir(abs_path):
            raise IsADirectoryError(f"Path is a directory, not a file: {abs_path}")
        stat_info = os.stat(abs_path)
        return {
            "file_name": file_name,
            "file_path": abs_path,
            "path_key": path_key,
            "file_size": stat_info.st_size,
            "modified_time": _format_mtime(stat_info.st_mtime),
            "status": "OK",
            "error": None,
        }
    except OSError as exc:
        return {
            "file_name": file_name,
            "file_path": abs_path,
            "path_key": path_key,
            "file_size": None,
            "modified_time": None,
            "status": "ERROR",
            "error": str(exc),
        }


def compute_sha256(
    file_path: str | Path,
    chunk_size: int = CHUNK_SIZE,
    progress_callback: Callable[[int], None] | None = None,
) -> dict:
    """Compute SHA-256 digest of a file using chunked binary reads."""
    metadata = get_file_metadata(file_path)
    hash_timestamp = datetime.now().isoformat(timespec="seconds")

    if metadata["status"] == "ERROR":
        return {
            **metadata,
            "hash_timestamp": hash_timestamp,
            "sha256": None,
        }

    sha256_hash = hashlib.sha256()
    bytes_read = 0

    try:
        with open(metadata["file_path"], "rb") as file_handle:
            while True:
                chunk = file_handle.read(chunk_size)
                if not chunk:
                    break
                sha256_hash.update(chunk)
                bytes_read += len(chunk)
                if progress_callback is not None:
                    progress_callback(bytes_read)

        return {
            **metadata,
            "hash_timestamp": hash_timestamp,
            "sha256": sha256_hash.hexdigest(),
            "status": "OK",
            "error": None,
        }
    except OSError as exc:
        return {
            **metadata,
            "hash_timestamp": hash_timestamp,
            "sha256": None,
            "status": "ERROR",
            "error": str(exc),
        }


def scan_folder(
    folder_path: str | Path, recursive: bool = True
) -> tuple[list[str], list[dict]]:
    """Collect all regular file paths inside a user-selected folder safely."""
    abs_folder = os.path.abspath(str(folder_path))
    collected_files: list[str] = []
    scan_errors: list[dict] = []

    if not os.path.exists(abs_folder):
        scan_errors.append(
            {
                "file_name": os.path.basename(abs_folder) or abs_folder,
                "file_path": abs_folder,
                "error": f"Folder does not exist: {abs_folder}",
            }
        )
        return collected_files, scan_errors

    if not os.path.isdir(abs_folder):
        scan_errors.append(
            {
                "file_name": os.path.basename(abs_folder) or abs_folder,
                "file_path": abs_folder,
                "error": f"Path is not a directory: {abs_folder}",
            }
        )
        return collected_files, scan_errors

    if not recursive:
        try:
            for entry in sorted(os.scandir(abs_folder), key=lambda item: item.name.lower()):
                try:
                    if entry.is_file(follow_symlinks=False):
                        collected_files.append(os.path.abspath(entry.path))
                except OSError as exc:
                    scan_errors.append(
                        {
                            "file_name": entry.name,
                            "file_path": os.path.abspath(entry.path),
                            "error": str(exc),
                        }
                    )
        except OSError as exc:
            scan_errors.append(
                {
                    "file_name": os.path.basename(abs_folder) or abs_folder,
                    "file_path": abs_folder,
                    "error": str(exc),
                }
            )
        return collected_files, scan_errors

    def _on_walk_error(exc: OSError) -> None:
        failed_path = getattr(exc, "filename", None) or abs_folder
        scan_errors.append(
            {
                "file_name": os.path.basename(str(failed_path)) or str(failed_path),
                "file_path": os.path.abspath(str(failed_path)),
                "error": str(exc),
            }
        )

    for root, dirs, files in os.walk(abs_folder, onerror=_on_walk_error, followlinks=False):
        dirs.sort(key=str.lower)
        files.sort(key=str.lower)
        for filename in files:
            full_path = os.path.abspath(os.path.join(root, filename))
            collected_files.append(full_path)

    return collected_files, scan_errors
