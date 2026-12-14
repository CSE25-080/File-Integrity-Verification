"""Automated unit, integration, and GUI smoke tests for File Integrity Verification System."""

from __future__ import annotations

import csv
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from core.activity_logger import ActivityLogger
from core.baseline import create_baseline, load_baseline, save_baseline
from core.change_tracker import ChangeTracker
from core.hashing import compute_sha256, scan_folder
from core.report_generator import generate_csv_report, generate_txt_report
from core.verification import (
    STATUS_DELETED,
    STATUS_ERROR,
    STATUS_MODIFIED,
    STATUS_NEW,
    STATUS_UNCHANGED,
    verify_integrity,
)
from main import FileIntegrityApp


class TestFileIntegritySystem(unittest.TestCase):
    """Covers Tests 1-7, security/reliability checks, and Tkinter GUI startup."""

    def setUp(self) -> None:
        self.temp_dir = Path(tempfile.mkdtemp(prefix="fivs_test_"))
        self.lab_dir = self.temp_dir / "sample_lab"
        self.data_dir = self.temp_dir / "data"
        self.lab_dir.mkdir()
        (self.data_dir / "baselines").mkdir(parents=True)
        (self.data_dir / "logs").mkdir(parents=True)
        (self.data_dir / "reports").mkdir(parents=True)

        project_sample_lab = Path(__file__).resolve().parent.parent / "sample_lab"
        for src in project_sample_lab.glob("*.txt"):
            shutil.copy2(src, self.lab_dir / src.name)

        self.logger = ActivityLogger(self.data_dir / "logs")
        self.tracker = ChangeTracker(self.data_dir / "logs" / "change_analysis.json")
        self.baseline_path = self.data_dir / "baselines" / "lab_baseline.json"

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_1_to_7_full_workflow(self) -> None:
        # TEST 1: Initial Baseline
        files, errors = scan_folder(self.lab_dir)
        self.assertEqual(len(errors), 0)
        self.assertEqual(len(files), 3)

        baseline = create_baseline(
            files, source_folders=[str(self.lab_dir)], baseline_name="lab_baseline.json", logger=self.logger
        )
        self.assertEqual(baseline["total_files"], 3)
        self.assertEqual(baseline["error_count"], 0)
        save_baseline(baseline, self.baseline_path, overwrite=False, logger=self.logger)

        # Verify overwrite protection
        with self.assertRaises(FileExistsError):
            save_baseline(baseline, self.baseline_path, overwrite=False)

        loaded_baseline = load_baseline(self.baseline_path, logger=self.logger)
        self.assertEqual(len(loaded_baseline["files"]), 3)

        # TEST 2: Unchanged Files
        res_unchanged = verify_integrity(
            loaded_baseline, scan_folders=[str(self.lab_dir)], logger=self.logger
        )
        self.assertEqual(res_unchanged["summary"]["total_checked"], 3)
        self.assertEqual(res_unchanged["summary"]["unchanged"], 3)
        self.assertEqual(res_unchanged["summary"]["modified"], 0)
        self.assertEqual(res_unchanged["summary"]["new_files"], 0)
        self.assertEqual(res_unchanged["summary"]["deleted_files"], 0)
        self.assertEqual(res_unchanged["summary"]["errors"], 0)

        # TEST 3: Modified File
        sample1 = self.lab_dir / "sample1.txt"
        sample1.write_text(sample1.read_text(encoding="utf-8") + "\nPort_Updated: 9443\n", encoding="utf-8")

        res_modified = verify_integrity(
            loaded_baseline, scan_folders=[str(self.lab_dir)], logger=self.logger
        )
        self.assertEqual(res_modified["summary"]["modified"], 1)
        self.assertEqual(res_modified["summary"]["unchanged"], 2)
        mod_rec = next(r for r in res_modified["records"] if r["file_name"] == "sample1.txt")
        self.assertEqual(mod_rec["status"], STATUS_MODIFIED)
        self.assertNotEqual(mod_rec["old_hash"], mod_rec["new_hash"])

        # TEST 4: New File
        sample4 = self.lab_dir / "sample4.txt"
        sample4.write_text("Unexpected new script dropped in lab folder.\n", encoding="utf-8")

        res_new = verify_integrity(
            loaded_baseline, scan_folders=[str(self.lab_dir)], logger=self.logger
        )
        self.assertEqual(res_new["summary"]["new_files"], 1)
        new_rec = next(r for r in res_new["records"] if r["file_name"] == "sample4.txt")
        self.assertEqual(new_rec["status"], STATUS_NEW)
        self.assertIsNone(new_rec["old_hash"])
        self.assertIsNotNone(new_rec["new_hash"])

        # TEST 5: Deleted File
        sample3 = self.lab_dir / "sample3.txt"
        sample3.unlink()

        res_deleted = verify_integrity(
            loaded_baseline, scan_folders=[str(self.lab_dir)], logger=self.logger
        )
        self.assertEqual(res_deleted["summary"]["total_checked"], 4)
        self.assertEqual(res_deleted["summary"]["unchanged"], 1)
        self.assertEqual(res_deleted["summary"]["modified"], 1)
        self.assertEqual(res_deleted["summary"]["new_files"], 1)
        self.assertEqual(res_deleted["summary"]["deleted_files"], 1)

        del_rec = next(r for r in res_deleted["records"] if r["file_name"] == "sample3.txt")
        self.assertEqual(del_rec["status"], STATUS_DELETED)

        # TEST 6: Expected / Unexpected Change Documentation
        synced = self.tracker.sync_from_verification(res_deleted)
        self.assertEqual(len(synced), 3)
        # Never automatically assumed expected or malicious
        for item in synced:
            self.assertEqual(item["classification"], "PENDING")

        self.tracker.classify_change(
            file_path=str(sample1),
            change_type=STATUS_MODIFIED,
            baseline_name="lab_baseline.json",
            classification="EXPECTED",
            explanation="Intentionally updated Port_Updated in sample1.txt during Test 3.",
            logger=self.logger,
        )
        self.tracker.classify_change(
            file_path=str(sample4),
            change_type=STATUS_NEW,
            baseline_name="lab_baseline.json",
            classification="UNEXPECTED",
            explanation="sample4.txt appeared without an approved change request.",
            logger=self.logger,
        )
        self.tracker.classify_change(
            file_path=str(sample3),
            change_type=STATUS_DELETED,
            baseline_name="lab_baseline.json",
            classification="EXPECTED",
            explanation="Intentionally deleted sample3.txt to validate missing-file detection in Test 5.",
            logger=self.logger,
        )

        documented_changes = self.tracker.get_changes_for_verification(res_deleted)
        self.assertEqual(
            {c["file_name"]: c["classification"] for c in documented_changes},
            {"sample1.txt": "EXPECTED", "sample4.txt": "UNEXPECTED", "sample3.txt": "EXPECTED"},
        )

        # TEST 7: Report Generation (TXT & CSV)
        txt_path = self.data_dir / "reports" / "test_report.txt"
        csv_path = self.data_dir / "reports" / "test_report.csv"
        generate_txt_report(res_deleted, documented_changes, txt_path, logger=self.logger)
        generate_csv_report(res_deleted, documented_changes, csv_path, logger=self.logger)

        txt_content = txt_path.read_text(encoding="utf-8")
        self.assertIn("FILE INTEGRITY VERIFICATION SYSTEM", txt_content)
        self.assertIn("lab_baseline.json", txt_content)
        self.assertIn("EXPECTED", txt_content)
        self.assertIn("UNEXPECTED", txt_content)
        self.assertIn("Intentionally updated Port_Updated", txt_content)
        self.assertIn("INTEGRITY ALERT", txt_content)

        with open(csv_path, "r", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        flat = "\n".join(",".join(r) for r in rows)
        self.assertIn("sample1.txt", flat)
        self.assertIn("sample4.txt", flat)
        self.assertIn("sample3.txt", flat)
        self.assertIn("UNEXPECTED", flat)

        # Activity log completeness check
        logs = self.logger.get_logs()
        recorded_events = {entry["event_type"] for entry in logs}
        for expected_event in {
            "HASH_GENERATED",
            "BASELINE_CREATED",
            "BASELINE_LOADED",
            "FILE_SCAN",
            "VERIFICATION",
            "FILE_MODIFIED",
            "FILE_NEW",
            "FILE_DELETED",
            "CHANGE_CLASSIFIED",
            "REPORT_GENERATED",
        }:
            self.assertIn(expected_event, recorded_events)

    def test_metadata_only_change_vs_hash_change(self) -> None:
        sample2 = self.lab_dir / "sample2.txt"
        baseline = create_baseline([str(sample2)], baseline_name="meta.json")
        # Touch mtime without altering content
        stat = sample2.stat()
        os.utime(sample2, (stat.st_atime + 60, stat.st_mtime + 60))

        result = verify_integrity(baseline, current_file_paths=[str(sample2)])
        self.assertEqual(result["summary"]["unchanged"], 1)
        self.assertEqual(result["records"][0]["status"], STATUS_UNCHANGED)
        self.assertIn("file timestamp changed, content identical", result["records"][0]["details"].lower())

    def test_error_handling_for_missing_and_large_chunked_file(self) -> None:
        missing = self.lab_dir / "does_not_exist.txt"
        err_hash = compute_sha256(missing)
        self.assertEqual(err_hash["status"], STATUS_ERROR)
        self.assertIsNone(err_hash["sha256"])

        # Verify large file (>1 MB) hashes accurately via chunks
        large_file = self.lab_dir / "large_test.bin"
        large_file.write_bytes(b"A" * (1024 * 1024 + 123))
        large_hash = compute_sha256(large_file)
        self.assertEqual(large_hash["status"], "OK")
        self.assertEqual(len(large_hash["sha256"]), 64)

    def test_gui_initializes_all_eight_views(self) -> None:
        project_root = Path(__file__).resolve().parent.parent
        app = FileIntegrityApp(project_root)
        try:
            app.update_idletasks()
            expected_sections = [
                "dashboard",
                "select_files",
                "baseline",
                "verify",
                "change_analysis",
                "logs",
                "reports",
                "about",
            ]
            self.assertEqual(list(app.views.keys()), expected_sections)
            for key in expected_sections:
                app.show_section(key)
                app.update_idletasks()
                self.assertEqual(app.active_section, key)
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
