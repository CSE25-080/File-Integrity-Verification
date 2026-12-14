"""TXT and CSV report generation for File Integrity Verification results."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from core.activity_logger import ActivityLogger
from core.hashing import normalize_path_key
from core.verification import (
    STATUS_DELETED,
    STATUS_ERROR,
    STATUS_MODIFIED,
    STATUS_NEW,
    STATUS_UNCHANGED,
)

PROJECT_NAME = "FILE INTEGRITY VERIFICATION SYSTEM"


def _build_change_lookup(change_records: list[dict] | None) -> dict[tuple[str, str], dict]:
    lookup: dict[tuple[str, str], dict] = {}
    for entry in change_records or []:
        key = (normalize_path_key(entry.get("file_path", "")), entry.get("change_type", ""))
        lookup[key] = entry
    return lookup


def _compute_final_verdict(summary: dict, change_records: list[dict] | None) -> str:
    changes = summary.get("modified", 0) + summary.get("new_files", 0) + summary.get("deleted_files", 0)
    errors = summary.get("errors", 0)

    if changes == 0 and errors == 0:
        return "INTEGRITY INTACT - All verified files match the SHA-256 baseline."

    unexpected_count = sum(
        1 for c in (change_records or []) if c.get("classification") == "UNEXPECTED"
    )
    pending_count = sum(
        1 for c in (change_records or []) if c.get("classification", "PENDING") == "PENDING"
    )

    if unexpected_count > 0:
        return (
            f"INTEGRITY ALERT - {unexpected_count} unexpected change(s) detected and documented. "
            "Immediate security review recommended."
        )
    if pending_count > 0:
        return (
            f"REVIEW REQUIRED - {pending_count} detected change(s) have not yet been classified "
            "as EXPECTED or UNEXPECTED."
        )
    if errors > 0:
        return (
            f"COMPLETED WITH ERRORS - {errors} file error(s) occurred; "
            "all classified changes were marked EXPECTED."
        )
    return "VERIFIED WITH EXPECTED CHANGES - All detected changes were reviewed and documented as EXPECTED."


def generate_txt_report(
    verification_result: dict,
    change_records: list[dict] | None,
    output_path: str | Path,
    logger: ActivityLogger | None = None,
) -> Path:
    """Generate a structured, human-readable TXT integrity verification report."""
    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)

    summary = verification_result.get("summary", {})
    records = verification_result.get("records", [])
    change_lookup = _build_change_lookup(change_records)
    verdict = _compute_final_verdict(summary, change_records)
    generated_at = datetime.now().isoformat(timespec="seconds")

    lines = [
        "=" * 84,
        f"  {PROJECT_NAME} - INTEGRITY VERIFICATION REPORT",
        "=" * 84,
        f"Project Name      : {PROJECT_NAME}",
        f"Report Generated  : {generated_at}",
        f"Scan Date & Time  : {verification_result.get('scan_timestamp', 'N/A')}",
        f"Baseline File     : {verification_result.get('baseline_name', 'N/A')}",
        f"Baseline Path     : {verification_result.get('baseline_path', 'N/A')}",
        "",
        "-" * 84,
        "  VERIFICATION SUMMARY COUNTS",
        "-" * 84,
        f"Total Files Checked : {summary.get('total_checked', 0)}",
        f"Unchanged Files     : {summary.get('unchanged', 0)}",
        f"Modified Files      : {summary.get('modified', 0)}",
        f"New Files           : {summary.get('new_files', 0)}",
        f"Deleted Files       : {summary.get('deleted_files', 0)}",
        f"Errors              : {summary.get('errors', 0)}",
        "",
        "-" * 84,
        "  DETAILED FILE VERIFICATION RESULTS",
        "-" * 84,
    ]

    for idx, rec in enumerate(records, start=1):
        status = rec.get("status", "UNKNOWN")
        key = (normalize_path_key(rec.get("file_path", "")), status)
        change_info = change_lookup.get(key)

        if status in {STATUS_MODIFIED, STATUS_NEW, STATUS_DELETED}:
            classification = (change_info or {}).get("classification", "PENDING")
            explanation = (change_info or {}).get("explanation") or "No explanation provided yet."
        elif status == STATUS_UNCHANGED:
            classification = "N/A (Unchanged)"
            explanation = rec.get("details", "Matches baseline.")
        else:
            classification = "N/A (Error)"
            explanation = rec.get("details", "Error reading file.")

        lines.extend(
            [
                f"[{idx}] File Name      : {rec.get('file_name', 'N/A')}",
                f"    File Path      : {rec.get('file_path', 'N/A')}",
                f"    Status         : {status}",
                f"    Old SHA-256    : {rec.get('old_hash') or 'N/A'}",
                f"    New SHA-256    : {rec.get('new_hash') or 'N/A'}",
                f"    Classification : {classification}",
                f"    Explanation    : {explanation}",
                f"    Notes          : {rec.get('details', '')}",
                "",
            ]
        )

    lines.extend(
        [
            "-" * 84,
            "  FINAL VERIFICATION SUMMARY",
            "-" * 84,
            verdict,
            "=" * 84,
        ]
    )

    with open(dest, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")

    if logger:
        logger.log(
            "REPORT_GENERATED",
            f"Generated TXT verification report '{dest.name}'",
            status="INFO",
            target=str(dest.resolve()),
            details=verdict,
        )

    return dest.resolve()


def generate_csv_report(
    verification_result: dict,
    change_records: list[dict] | None,
    output_path: str | Path,
    logger: ActivityLogger | None = None,
) -> Path:
    """Generate a structured CSV integrity verification report with summary metadata."""
    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)

    summary = verification_result.get("summary", {})
    records = verification_result.get("records", [])
    change_lookup = _build_change_lookup(change_records)
    verdict = _compute_final_verdict(summary, change_records)
    generated_at = datetime.now().isoformat(timespec="seconds")

    with open(dest, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Report Metadata", "Value"])
        writer.writerow(["Project Name", PROJECT_NAME])
        writer.writerow(["Report Generated", generated_at])
        writer.writerow(["Scan Date and Time", verification_result.get("scan_timestamp", "N/A")])
        writer.writerow(["Baseline File Name", verification_result.get("baseline_name", "N/A")])
        writer.writerow(["Total Files Checked", summary.get("total_checked", 0)])
        writer.writerow(["Unchanged Files", summary.get("unchanged", 0)])
        writer.writerow(["Modified Files", summary.get("modified", 0)])
        writer.writerow(["New Files", summary.get("new_files", 0)])
        writer.writerow(["Deleted Files", summary.get("deleted_files", 0)])
        writer.writerow(["Errors", summary.get("errors", 0)])
        writer.writerow(["Final Verification Summary", verdict])
        writer.writerow([])

        writer.writerow(
            [
                "File Name",
                "File Path",
                "Status",
                "Old SHA-256",
                "New SHA-256",
                "Classification",
                "User Explanation",
                "Detection Timestamp",
                "Notes",
            ]
        )

        for rec in records:
            status = rec.get("status", "UNKNOWN")
            key = (normalize_path_key(rec.get("file_path", "")), status)
            change_info = change_lookup.get(key)

            if status in {STATUS_MODIFIED, STATUS_NEW, STATUS_DELETED}:
                classification = (change_info or {}).get("classification", "PENDING")
                explanation = (change_info or {}).get("explanation", "")
            elif status == STATUS_UNCHANGED:
                classification = "N/A"
                explanation = rec.get("details", "")
            else:
                classification = "ERROR"
                explanation = rec.get("details", "")

            writer.writerow(
                [
                    rec.get("file_name", ""),
                    rec.get("file_path", ""),
                    status,
                    rec.get("old_hash") or "N/A",
                    rec.get("new_hash") or "N/A",
                    classification,
                    explanation,
                    rec.get("detection_timestamp", ""),
                    rec.get("details", ""),
                ]
            )

    if logger:
        logger.log(
            "REPORT_GENERATED",
            f"Generated CSV verification report '{dest.name}'",
            status="INFO",
            target=str(dest.resolve()),
            details=verdict,
        )

    return dest.resolve()
