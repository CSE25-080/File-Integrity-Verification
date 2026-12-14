# PROJECT SYNOPSIS

## Project Title
**File Integrity Verification System Using Python**

## GitHub Repository Link
> **GitHub URL:** `https://github.com/<your-username>/File-Integrity-Verification` *(Replace `<your-username>` with your actual GitHub username after uploading)*

---

## 1. Introduction

In cybersecurity, ensuring the integrity of critical files—such as configuration files, security policies, scripts, and system records—is essential for detecting unauthorized tampering, accidental corruption, or unexpected deletions. Traditional file properties like file name, file size, or last-modified timestamps are unreliable indicators because timestamps can change without altering content, or malicious edits can preserve approximate file sizes.

The **File Integrity Verification System** is a Windows desktop cybersecurity application built with Python 3 and Tkinter/ttk that uses Python's standard `hashlib` SHA-256 cryptographic hashing utility to create trusted file baselines, compare current file hashes against saved baselines, classify detected changes as **Expected** or **Unexpected** with written explanations, maintain local activity logs, and export TXT and CSV verification reports.

---

## 2. Problem Statement

Manual comparison of file checksums across multiple lab files is slow, error-prone, and lacks structured documentation of *why* a file changed. In academic and operational cybersecurity tasks, analysts must not only detect whether a file was modified, added, or deleted, but also record cryptographic proof (before/after hashes) and explain whether each change was planned (expected) or unauthorized (unexpected).

---

## 3. Objectives

1. **Cryptographic Hashing:** Compute real SHA-256 digests of user-selected files using Python's `hashlib` library in memory-safe 64 KB binary chunks (`"rb"` mode).
2. **Controlled File & Folder Selection:** Allow explicit individual file selection and folder batch scanning without scanning the entire system automatically.
3. **Baseline Management:** Generate and store trusted original file metadata and SHA-256 hashes in JSON baselines, preventing silent overwrites.
4. **Automated Integrity Comparison:** Detect five clear states: `UNCHANGED`, `MODIFIED`, `NEW FILE`, `DELETED FILE`, and `ERROR`.
5. **Expected vs. Unexpected Change Documentation:** Require the user to manually classify every detected change as `EXPECTED` or `UNEXPECTED` and record a written justification.
6. **Audit Logging & Reporting:** Maintain persistent local timestamped logs and export complete TXT and CSV verification reports.

---

## 4. Technology Stack

| Layer | Technology |
| :--- | :--- |
| Programming Language | Python 3 (standard library only; tested on Python 3.14.7) |
| Desktop GUI | `tkinter` and `tkinter.ttk` (dark navy cybersecurity theme) |
| Cryptographic Hashing | Python `hashlib` (`SHA-256`) |
| File & Data Handling | `os`, `pathlib`, `json`, `datetime`, `csv` |
| Testing | `unittest` (`tests/test_suite.py`, `tests/run_lab_tests.py`) |
| Target Platform | Windows 10 / Windows 11 |

---

## 5. System Architecture & Modules

- **Core Engine (`core/`):**
  - `hashing.py` — Chunked SHA-256 computation, safe metadata collection, and folder traversal.
  - `baseline.py` — Baseline JSON creation, overwrite-safe saving, and loading.
  - `verification.py` — Five-state integrity comparison engine (`UNCHANGED`, `MODIFIED`, `NEW FILE`, `DELETED FILE`, `ERROR`).
  - `change_tracker.py` — Persistent storage of user `EXPECTED` / `UNEXPECTED` classifications and reasons.
  - `activity_logger.py` — Timestamped local audit logs (`activity_log.jsonl` and `activity.log`).
  - `report_generator.py` — Structured TXT and CSV verification report generation.
- **Desktop Interface (`gui/` & `main.py`):**
  - 8 working sidebar modules: *Dashboard*, *Select Files*, *Create Baseline*, *Verify Integrity*, *Change Analysis*, *Activity Logs*, *Generate Reports*, and *About Project*.

---

## 6. Methodology & Workflow

1. **Select Files:** User selects individual lab files or a target folder (e.g., `sample_lab/`).
2. **Create Baseline:** Application computes SHA-256 hashes and saves the baseline JSON file.
3. **Verify Integrity:** Application re-hashes target files and compares against the baseline to flag `UNCHANGED`, `MODIFIED`, `NEW FILE`, `DELETED FILE`, or `ERROR`.
4. **Analyze Changes:** User reviews each detected change, selects `EXPECTED` or `UNEXPECTED`, and enters an explanation.
5. **Generate Reports:** User exports TXT and CSV reports containing summary counts, before/after SHA-256 hashes, classifications, explanations, and final verification verdict.

---

## 7. Expected Outcomes & Verified Results

- Fully functional local desktop application with zero external dependencies.
- Successfully verified across all 7 lab scenarios on `sample_lab/` (`sample1.txt`, `sample2.txt`, `sample3.txt`): baseline creation, unchanged check, modification detection, new file detection, deleted file detection, expected/unexpected classification, and TXT/CSV report generation.
- Automated `unittest` suite (`tests/test_suite.py`) passes all 4 test cases (workflow, metadata-only change vs. content change, missing/large chunked file handling, and 8-view GUI initialization).

---

## 8. Future Scope

- Cryptographic signing (HMAC/RSA) of baseline JSON files to protect baselines against local tampering.
- Scheduled automated background scans and optional PDF report export.
- File ownership and permission attribute tracking alongside SHA-256 hashes.
