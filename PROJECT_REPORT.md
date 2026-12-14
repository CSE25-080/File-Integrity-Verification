# PROJECT REPORT: FILE INTEGRITY VERIFICATION SYSTEM USING PYTHON

---

## 1. Abstract

The **File Integrity Verification System** is a Windows desktop cybersecurity application developed in Python 3 using Tkinter/ttk and Python's standard cryptographic library (`hashlib`). Designed to fulfill the academic requirement of recording and comparing cryptographic hashes of selected lab files, documenting detected changes, and explaining whether those changes were expected, the system implements a complete end-to-end File Integrity Monitoring (FIM) workflow. It computes real SHA-256 digests in 64 KB binary chunks, stores tamper-evident JSON baselines with explicit overwrite protection, detects `UNCHANGED`, `MODIFIED`, `NEW FILE`, `DELETED FILE`, and `ERROR` states, enforces human-in-the-loop `EXPECTED` / `UNEXPECTED` classification with written explanations, maintains local timestamped audit logs, and exports structured TXT and CSV verification reports. Automated testing and live lab verification confirmed accurate detection across all seven test scenarios.

---

## 2. Introduction

In modern computing environments, verifying that sensitive files have not been altered unexpectedly is essential for maintaining data integrity and detecting unauthorized tampering. Whether caused by malicious activity, misconfiguration, accidental deletion, or authorized administrative maintenance, file changes must be reliably detected and audited.

Traditional file inspection methods—such as checking file names, sizes, or last-modified timestamps—are insufficient because metadata can be forged or left identical in size while file contents change. Cryptographic hashing solves this problem by generating a unique digital fingerprint (SHA-256 digest) derived from the exact byte sequence of a file. This project implements an accessible, beginner-friendly, zero-dependency desktop application tailored for cybersecurity students and lab environments on Windows 10/11.

---

## 3. Objectives

1. **Cryptographic Hashing:** Generate real SHA-256 digests using Python's built-in `hashlib` module via memory-safe chunked reading (64 KB blocks).
2. **Controlled File Selection:** Allow explicit user selection of individual files and folders without performing unauthorized full-system scans.
3. **Baseline Management:** Create, save, and load JSON baselines containing file paths, sizes, timestamps, and SHA-256 digests, while preventing silent overwrites.
4. **Accurate Integrity Verification:** Compare current file states against a baseline and categorize every file into `UNCHANGED`, `MODIFIED`, `NEW FILE`, `DELETED FILE`, or `ERROR`.
5. **Expected vs. Unexpected Documentation:** Enable users to classify every detected change as `EXPECTED` or `UNEXPECTED` with mandatory written explanations, without automated assumptions.
6. **Audit Logging & Reporting:** Record timestamped operational logs locally and generate complete TXT and CSV verification reports.
7. **Cybersecurity GUI:** Present all capabilities in a cohesive dark-navy Tkinter desktop interface with an 8-section sidebar and live dashboard indicators.

---

## 4. Methodology

The project follows a modular, layered software engineering methodology separating core cryptographic/business logic (`core/`) from presentation logic (`gui/`):

1. **Chunked Read-Only Hashing:** Every file is opened strictly in `"rb"` mode and read in 65,536-byte chunks. This prevents high memory consumption on large files and guarantees scanned files are never modified or executed.
2. **Canonical Path Normalization:** On Windows, file paths are case-insensitive. The engine normalizes path keys using `os.path.normcase(os.path.abspath(...))` during dictionary lookups so baseline comparisons remain consistent.
3. **Five-State Comparison Algorithm:**
   - Baseline entries matched against current targets are hashed and compared by SHA-256 digest (`UNCHANGED` vs. `MODIFIED`).
   - Baseline entries whose content hash matches despite an updated modification timestamp are explicitly identified as `UNCHANGED` with a metadata-change note.
   - Files present in scanned targets/folders but absent from the baseline are flagged `NEW FILE`.
   - Baseline entries missing from scanned folders or disk are flagged `DELETED FILE`.
   - Unreadable files or inaccessible directories are caught via `OSError` handling and reported as `ERROR`.
4. **Human-in-the-Loop Change Governance:** Every `MODIFIED`, `NEW FILE`, and `DELETED FILE` record defaults to `PENDING`. The user must manually select `EXPECTED` or `UNEXPECTED` and supply a written justification before saving.

---

## 5. System Architecture

The system is structured into four primary layers:

```text
+-------------------------------------------------------------------+
|                   GUI LAYER (Tkinter / ttk)                       |
|  Dashboard | Select Files | Baseline | Verify | Change Analysis   |
|  Activity Logs | Generate Reports | About Project                 |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                   SHARED STATE CONTROLLER                         |
|  gui/app_state.py  (Selection, Active Baseline, Latest Scan)      |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                   CORE ENGINE LAYER (Python Stdlib)               |
|  hashing.py        -> SHA-256 chunked hashing & folder scanner    |
|  baseline.py       -> JSON baseline creation, save & load         |
|  verification.py   -> 5-state comparison engine                   |
|  change_tracker.py -> Expected/Unexpected persistence             |
|  activity_logger.py-> Timestamped JSONL & plain-text logger       |
|  report_generator.py-> TXT & CSV audit report builder             |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                   LOCAL STORAGE LAYER (data/)                     |
|  data/baselines/   |   data/logs/   |   data/reports/             |
+-------------------------------------------------------------------+
```

---

## 6. Implementation

### 6.1 Core Modules (`core/`)
- **`hashing.py`:** Implements `compute_sha256()`, `get_file_metadata()`, `scan_folder()`, `normalize_path_key()`, and `format_file_size()`. Handles `FileNotFoundError`, `PermissionError`, `IsADirectoryError`, and general `OSError` exceptions gracefully.
- **`baseline.py`:** Implements `create_baseline()`, `save_baseline(overwrite=False)` (raising `FileExistsError` unless explicitly confirmed), and `load_baseline()` with schema validation.
- **`verification.py`:** Implements `verify_integrity()`, producing structured summaries and sorted per-file records with old/new hashes, sizes, timestamps, and diagnostic notes.
- **`change_tracker.py`:** Implements `ChangeTracker` backed by `data/logs/change_analysis.json`, ensuring classifications are never auto-assigned and storing both detection and documentation timestamps.
- **`activity_logger.py`:** Implements `ActivityLogger`, persisting events simultaneously to `data/logs/activity_log.jsonl` and `data/logs/activity.log`.
- **`report_generator.py`:** Implements `generate_txt_report()` and `generate_csv_report()`, embedding summary counts, before/after hashes, classifications, user explanations, and an overall verification verdict.

### 6.2 Graphical User Interface (`gui/` & `main.py`)
- **`styles.py`:** Configures the `clam` ttk theme with a dark navy palette (`#0A1128`, `#131F3D`, `#38BDF8`) and exact semantic status colors (Green `#22C55E` Unchanged, Orange `#F97316` Modified, Blue `#3B82F6` New, Red `#EF4444` Deleted, Grey `#64748B` Error).
- **8 Working Sidebar Views:** `DashboardView`, `FileSelectionView`, `BaselineView`, `VerificationView`, `ChangeAnalysisView`, `ActivityLogsView`, `ReportsView`, and `AboutView`, all connected to real backend state via `AppState`.

---

## 7. Testing

Testing was performed using two complementary methods:
1. **Automated Unit & GUI Test Suite (`tests/test_suite.py`):** Verified end-to-end Scenarios 1–7 in isolated temporary directories, metadata-only timestamp changes, missing-file error handling, >1 MB chunked file hashing, overwrite protection, and Tkinter GUI initialization across all 8 sidebar views.
2. **Sample Lab Verification Run (`tests/run_lab_tests.py`):** Executed Scenarios 1–7 directly on `sample_lab/` (`sample1.txt`, `sample2.txt`, `sample3.txt`), generating persistent baseline, log, and report artifacts, then restoring `sample_lab/` to its original 3-file state.

### Observed Test Results

- **Unit & GUI Test Suite (`python -m unittest tests.test_suite -v`):**
  - `test_1_to_7_full_workflow`: **PASSED**
  - `test_error_handling_for_missing_and_large_chunked_file`: **PASSED**
  - `test_gui_initializes_all_eight_views`: **PASSED**
  - `test_metadata_only_change_vs_hash_change`: **PASSED**
  - **Total:** 4 tests run, 0 failures, 0 errors.

- **Live GUI Mainloop Verification:** Launched `FileIntegrityApp`, navigated across all 8 sidebar views, and closed cleanly (`GUI mainloop OK`).

---

## 8. Results

Running `python -m tests.run_lab_tests` against `sample_lab/` produced the following verified outputs:

1. **TEST 1 (Initial Baseline):** Recorded 3 files with 0 errors in `data/baselines/sample_lab_baseline.json`:
   - `sample1.txt`: `236f2d5907e4d63aae1457e8f93821fff99f712fdd2ba4f2d9e4be2402d71320`
   - `sample2.txt`: `c3a439bbf6581dfb4b98a7a3770dfc2ed67ad4d1b19cb597e1a8e7c920f76735`
   - `sample3.txt`: `e3fe53b45b29ca71d415011a853f92838ce6eb44ac2a1194975231e870e19cbf`
2. **TEST 2 (Unchanged Files):** `Total=3, Unchanged=3, Modified=0, New=0, Deleted=0, Errors=0`.
3. **TEST 3 (Modified File):** Appended `Port_Secondary: 9443` to `sample1.txt`. Verification detected `Modified=1, Unchanged=2`, with `sample1.txt` SHA-256 changing to `828c57807fc758d805a2da9f32954f6a591718e8ec2248ed1ae7fe988a2e672d`.
4. **TEST 4 (New File):** Created `sample4.txt`. Verification detected `New=1`, with `sample4.txt` SHA-256 `72d8888fb865b203828bd1c5329cc890dde67621a41281d5ee44492d93c56875`.
5. **TEST 5 (Deleted File):** Removed `sample3.txt`. Verification detected `Total=4, Unchanged=1, Modified=1, New=1, Deleted=1, Errors=0`.
6. **TEST 6 (Expected/Unexpected Analysis):**
   - `sample1.txt` (`MODIFIED`): Marked **EXPECTED** — *"Intentionally edited sample1.txt (added Port_Secondary: 9443) for Lab Test 3."*
   - `sample4.txt` (`NEW FILE`): Marked **UNEXPECTED** — *"sample4.txt appeared in sample_lab without prior authorization (Lab Test 4)."*
   - `sample3.txt` (`DELETED FILE`): Marked **EXPECTED** — *"Intentionally removed sample3.txt to test missing-file detection in Lab Test 5."*
7. **TEST 7 (Report Generation):** Generated `data/reports/sample_lab_verification_report.txt` and `data/reports/sample_lab_verification_report.csv`, both displaying the `INTEGRITY ALERT - 1 unexpected change(s) detected and documented. Immediate security review recommended.` final verdict.

---

## 9. Conclusion

The **File Integrity Verification System** successfully satisfies every technical and academic requirement. By combining Python's `hashlib` SHA-256 utility, safe chunked file I/O, strict baseline overwrite protection, five-state verification, explicit user-driven Expected/Unexpected documentation, persistent activity logging, and dual TXT/CSV reporting inside a clean Tkinter cybersecurity dashboard, the project demonstrates practical host-based file integrity monitoring from start to finish.

---

## 10. Future Scope

- Cryptographic HMAC or RSA signing of baseline JSON files to protect baselines from unauthorized local edits.
- Real-time background directory monitoring or Windows Task Scheduler integration for automated periodic checks.
- Role-based analyst attribution and optional PDF export support.
- Tracking Windows ACL/file-attribute changes alongside cryptographic content digests.
