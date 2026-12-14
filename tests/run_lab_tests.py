"""Executes Tests 1-7 against sample_lab files and generates real baseline, logs, and reports."""

from __future__ import annotations

from pathlib import Path
import shutil

from core.activity_logger import ActivityLogger
from core.baseline import create_baseline, load_baseline, save_baseline
from core.change_tracker import ChangeTracker
from core.hashing import scan_folder
from core.report_generator import generate_csv_report, generate_txt_report
from core.verification import STATUS_DELETED, STATUS_MODIFIED, STATUS_NEW, verify_integrity


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    sample_lab = project_root / "sample_lab"
    baselines_dir = project_root / "data" / "baselines"
    logs_dir = project_root / "data" / "logs"
    reports_dir = project_root / "data" / "reports"

    # Backup original sample_lab contents in memory to restore cleanly after demo
    backups: dict[str, bytes] = {}
    for file_path in sorted(sample_lab.glob("*.txt")):
        backups[file_path.name] = file_path.read_bytes()

    logger = ActivityLogger(logs_dir)
    tracker = ChangeTracker(logs_dir / "change_analysis.json")
    baseline_file = baselines_dir / "sample_lab_baseline.json"

    try:
        # TEST 1: Initial Baseline
        files, scan_errors = scan_folder(sample_lab)
        print(f"TEST 1 - Initial Scan: {len(files)} files, {len(scan_errors)} errors")
        baseline = create_baseline(
            files,
            source_folders=[str(sample_lab)],
            baseline_name=baseline_file.name,
            logger=logger,
        )
        saved_baseline = save_baseline(baseline, baseline_file, overwrite=True, logger=logger)
        loaded_baseline = load_baseline(saved_baseline, logger=logger)
        print(f"TEST 1 - Saved & Loaded Baseline: {saved_baseline}")
        for _, entry in sorted(loaded_baseline["files"].items()):
            print(f"  {entry['file_name']}: {entry['sha256']}")

        # TEST 2: Unchanged Files
        res2 = verify_integrity(loaded_baseline, scan_folders=[str(sample_lab)], logger=logger)
        print("TEST 2 - Unchanged Summary:", res2["summary"])

        # TEST 3: Modified File
        s1 = sample_lab / "sample1.txt"
        s1.write_text(s1.read_text(encoding="utf-8") + "\nPort_Secondary: 9443\n", encoding="utf-8")
        res3 = verify_integrity(loaded_baseline, scan_folders=[str(sample_lab)], logger=logger)
        print("TEST 3 - Modified Summary:", res3["summary"])

        # TEST 4: New File
        s4 = sample_lab / "sample4.txt"
        s4.write_text("Unauthorized test file added during Test 4.\n", encoding="utf-8")
        res4 = verify_integrity(loaded_baseline, scan_folders=[str(sample_lab)], logger=logger)
        print("TEST 4 - New File Summary:", res4["summary"])

        # TEST 5: Deleted File
        s3 = sample_lab / "sample3.txt"
        s3.unlink()
        res5 = verify_integrity(loaded_baseline, scan_folders=[str(sample_lab)], logger=logger)
        print("TEST 5 - Deleted File Summary:", res5["summary"])
        for rec in res5["records"]:
            print(
                f"  [{rec['status']}] {rec['file_name']} | "
                f"Old={rec['old_hash'] or 'N/A'} | New={rec['new_hash'] or 'N/A'}"
            )

        # TEST 6: Expected/Unexpected Changes
        tracker.sync_from_verification(res5)
        tracker.classify_change(
            file_path=str(s1),
            change_type=STATUS_MODIFIED,
            baseline_name=loaded_baseline["baseline_name"],
            classification="EXPECTED",
            explanation="Intentionally edited sample1.txt (added Port_Secondary: 9443) for Lab Test 3.",
            logger=logger,
        )
        tracker.classify_change(
            file_path=str(s4),
            change_type=STATUS_NEW,
            baseline_name=loaded_baseline["baseline_name"],
            classification="UNEXPECTED",
            explanation="sample4.txt appeared in sample_lab without prior authorization (Lab Test 4).",
            logger=logger,
        )
        tracker.classify_change(
            file_path=str(s3),
            change_type=STATUS_DELETED,
            baseline_name=loaded_baseline["baseline_name"],
            classification="EXPECTED",
            explanation="Intentionally removed sample3.txt to test missing-file detection in Lab Test 5.",
            logger=logger,
        )
        changes = tracker.get_changes_for_verification(res5)
        print("TEST 6 - Documented Changes:", [(c["file_name"], c["classification"]) for c in changes])

        # TEST 7: Report Generation
        txt_report = reports_dir / "sample_lab_verification_report.txt"
        csv_report = reports_dir / "sample_lab_verification_report.csv"
        generate_txt_report(res5, changes, txt_report, logger=logger)
        generate_csv_report(res5, changes, csv_report, logger=logger)
        print(f"TEST 7 - TXT Report: {txt_report}")
        print(f"TEST 7 - CSV Report: {csv_report}")

    finally:
        # Restore sample_lab to clean 3-file initial state
        for extra in sample_lab.glob("*.txt"):
            if extra.name not in backups:
                extra.unlink()
        for name, raw_bytes in backups.items():
            (sample_lab / name).write_bytes(raw_bytes)
        print("Restored sample_lab to original 3-file baseline state.")


if __name__ == "__main__":
    main()
