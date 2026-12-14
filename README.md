# FILE INTEGRITY VERIFICATION SYSTEM

A complete, beginner-friendly cybersecurity desktop application built with Python 3, Tkinter/ttk, and Python's standard `hashlib` SHA-256 hashing utility to record cryptographic file baselines, detect unauthorized or planned file changes, document whether changes were expected or unexpected, and generate audit-ready TXT and CSV reports.

---

## 1. Project Introduction

File integrity monitoring (FIM) is a foundational defensive control in cybersecurity. Critical configuration files, security policies, scripts, and system binaries must remain trustworthy over time. The **File Integrity Verification System** provides an intuitive dark-navy cybersecurity desktop console that computes real SHA-256 digests for user-selected lab files, stores trusted baselines in JSON format, compares live file states against those baselines, supports human-in-the-loop classification of changes (`EXPECTED` vs. `UNEXPECTED`), maintains persistent timestamped activity logs, and exports structured verification reports.

## 2. Problem Statement

Without cryptographic integrity verification, subtle or unauthorized modifications to configuration files, policy documents, or lab artifacts can go unnoticed—especially when file sizes look similar or timestamps are manipulated. At the same time, legitimate administrative edits also occur during normal maintenance. Academic and operational cybersecurity workflows require a reliable mechanism to:
1. Record verifiable cryptographic hashes of original files.
2. Detect modified, newly added, deleted, or unreadable files.
3. Explicitly document whether each detected change was expected or unexpected, with written justification.

## 3. Project Objectives

- Use Python's existing `hashlib` utility to compute real SHA-256 cryptographic hashes without external dependencies.
- Provide a clean Tkinter/ttk GUI with sidebar navigation across all operational sections.
- Support explicit individual file selection and folder-level batch scanning (never scanning the entire disk automatically).
- Read files safely in fixed 64 KB binary chunks without executing or altering target files.
- Save and load JSON baselines while preventing silent overwrites.
- Detect and classify five verification states: `UNCHANGED`, `MODIFIED`, `NEW FILE`, `DELETED FILE`, and `ERROR`.
- Require explicit user classification (`EXPECTED` / `UNEXPECTED`) and written explanations for every change.
- Maintain local timestamped activity logs and generate TXT and CSV reports.

## 4. Technologies Used

| Component | Technology / Module | Purpose |
| :--- | :--- | :--- |
| Programming Language | Python 3 (tested on Python 3.14.7) | Core logic and desktop application runtime |
| Desktop GUI | `tkinter` and `tkinter.ttk` | Dark-navy dashboard, sidebar navigation, scrollable tables, dialogs |
| Hashing Utility | `hashlib` (`hashlib.sha256`) | Cryptographic SHA-256 digest generation |
| File & Path Operations | `os`, `pathlib` | Safe path normalization, metadata lookup, chunked binary reads |
| Baseline & Change Storage | `json` | Persistent baselines and change documentation records |
| Activity Logging & Reports | `datetime`, `csv` | Timestamped audit logging and TXT/CSV report export |
| Automated Testing | `unittest` | Unit, integration, and GUI smoke verification |

## 5. SHA-256 Explanation

**SHA-256 (Secure Hash Algorithm 256-bit)** is a cryptographic hash function from the SHA-2 family that transforms any file—regardless of size—into a fixed 256-bit (64 hexadecimal character) fingerprint.

Key properties used in this system:
- **Deterministic:** Identical file contents always produce the exact same SHA-256 hash.
- **Avalanche Effect:** Changing even a single byte or newline inside a file produces a completely different 64-character digest.
- **One-Way (Pre-image Resistant):** The original file contents cannot be reconstructed from the hash.
- **Content vs. Metadata Distinction:** Because SHA-256 hashes file bytes rather than timestamps, updating a file's modified timestamp without altering content still reports `UNCHANGED` (while noting the timestamp shift).

## 6. How File Integrity Verification Works

1. **Baseline Creation:** Selected files are opened in read-only binary mode (`"rb"`), read in 64 KB chunks (`CHUNK_SIZE = 65536`), and hashed with `hashlib.sha256()`. Digests and metadata are saved to a JSON baseline file.
2. **Comparison Engine:** During verification, current files (and monitored folders) are re-scanned and hashed, then compared against the baseline map using normalized path keys:
   - **UNCHANGED:** File exists and `current_sha256 == baseline_sha256`.
   - **MODIFIED:** File exists and `current_sha256 != baseline_sha256`.
   - **NEW FILE:** File exists in the current scan target/selection but is absent from the baseline.
   - **DELETED FILE:** File exists in the baseline but is missing from the scanned folder/disk.
   - **ERROR:** File or folder could not be accessed or read (e.g., permission denied).
3. **Human-in-the-Loop Analysis:** Detected changes start as `PENDING` until the user marks each one as `EXPECTED` or `UNEXPECTED` with a reason.

## 7. Project Architecture

```text
File-Integrity-Verification/
├── main.py                     # Tkinter application entry point and sidebar router
├── requirements.txt            # Standard-library dependency declaration
├── README.md                   # Project documentation
├── PROJECT_REPORT.md           # Academic submission report
│
├── core/
│   ├── __init__.py
│   ├── hashing.py              # Chunked SHA-256 computation, metadata & folder scanning
│   ├── baseline.py             # Baseline JSON creation, overwrite-safe saving & loading
│   ├── verification.py         # Baseline vs. current comparison engine (5 states)
│   ├── change_tracker.py       # Expected/Unexpected classification & persistence
│   ├── activity_logger.py      # Local JSONL + plain-text timestamped audit logger
│   └── report_generator.py     # TXT and CSV verification report generator
│
├── gui/
│   ├── __init__.py
│   ├── styles.py               # Dark navy/blue theme palette, fonts, scrollable Treeview helper
│   ├── app_state.py            # Centralized shared state and refresh coordinator
│   ├── dashboard.py            # Live KPI cards (Green/Orange/Blue/Red/Grey) & recent logs
│   ├── file_selection.py       # Individual/folder file picker & SHA-256 generator
│   ├── baseline_view.py        # Baseline creation, save confirmation, and loading
│   ├── verification_view.py    # Integrity verification table, filters & hash inspector
│   ├── change_analysis.py      # Expected/Unexpected radio controls & reason editor
│   ├── logs_view.py            # Filterable activity log viewer & TXT exporter
│   ├── reports_view.py         # TXT/CSV report exporter with live embedded preview
│   └── about_view.py           # Project overview, theory & security guarantees
│
├── data/
│   ├── baselines/              # Saved JSON baseline snapshots
│   ├── logs/                   # Persistent activity logs and change analysis JSON
│   └── reports/                # Generated TXT and CSV verification reports
│
├── sample_lab/                 # Sample lab files for testing & demonstration
│   ├── sample1.txt
│   ├── sample2.txt
│   └── sample3.txt
│
└── tests/
    ├── test_suite.py           # Automated unit, workflow, and GUI smoke tests
    └── run_lab_tests.py        # Repeatable demonstration script for Tests 1-7
```

## 8. Installation Instructions

This project uses **Python 3 standard library modules only**. No external `pip` packages are required.

1. Ensure Python 3 (3.10+ recommended; verified on Python 3.14.7) with Tkinter support is installed on Windows 10/11.
2. Open PowerShell or Command Prompt in the project root (`File-Integrity-Verification`).
3. Verify Python and Tkinter:
   ```powershell
   python --version
   python -c "import tkinter, tkinter.ttk; print('Tkinter OK')"
   ```
   *(If `python` points to a Windows Store alias, invoke your installed Python path directly, e.g. `C:\Users\<username>\AppData\Local\Python\bin\python.exe`.)*

## 9. How to Run the Project

Launch the desktop GUI application from the project root:

```powershell
python main.py
```

To run the automated test suite:

```powershell
python -m unittest tests.test_suite -v
```

To run the sample lab verification demonstration (executes Tests 1–7 on `sample_lab` and restores `sample_lab` afterward):

```powershell
python -m tests.run_lab_tests
```

## 10. How to Create a Baseline

1. Open **2. Select Files** from the left sidebar.
2. Click **Add Individual Files...** or **Select Folder (Batch Scan)...** and choose `sample_lab/`.
3. Optionally click **Compute SHA-256 Hashes** to inspect digests immediately.
4. Open **3. Create Baseline** and click **Generate & Save New Baseline...**.
5. Choose a destination in `data/baselines/` (e.g., `sample_lab_baseline.json`). If a file with that name already exists, the system prompts for explicit overwrite confirmation.

## 11. How to Verify File Integrity

1. Open **4. Verify Integrity** in the sidebar.
2. Confirm the active baseline is loaded (or click **Load Baseline...** to select an existing `.json` baseline).
3. Keep **Auto-rescan monitored folders** checked so newly added or removed files in `sample_lab/` are automatically detected.
4. Click **Run Integrity Verification**.

## 12. How to Identify File Modifications

- The verification table color-codes each result:
  - **Green (`UNCHANGED`):** Current SHA-256 matches baseline SHA-256.
  - **Orange (`MODIFIED`):** Current SHA-256 differs from baseline SHA-256.
  - **Blue (`NEW FILE`):** File exists in the current target but not in the baseline.
  - **Red (`DELETED FILE`):** File was in the baseline but is missing from the target/disk.
  - **Grey (`ERROR`):** File could not be read or hashed.
- Select any row to inspect full 64-character **Old SHA-256** and **New SHA-256** digests in the **Selected File Hash Inspector**.

## 13. How to Document Expected/Unexpected Changes

1. Open **5. Change Analysis**.
2. Click any detected change row (`MODIFIED`, `NEW FILE`, or `DELETED FILE`). All new changes start as `PENDING`.
3. Choose **EXPECTED** or **UNEXPECTED**.
4. Enter a clear written explanation in the **Explanation / Reason** box.
5. Click **Save Classification & Explanation**.

## 14. How to Generate Reports

1. Open **7. Generate Reports**.
2. Click **Save TXT Report...**, **Save CSV Report...**, or **Save Both (TXT + CSV)...**.
3. Choose a save path (defaults to `data/reports/`).
4. Review the generated report immediately in the **Generated Report Preview** panel.

## 15. Testing Scenarios and Results

All 7 scenarios were executed on `sample_lab/` using `tests/run_lab_tests.py` and verified via `tests/test_suite.py` (4/4 unit/GUI tests passing):

| Test | Scenario | Observed Result |
| :--- | :--- | :--- |
| **TEST 1** | Initial Baseline (`sample1.txt`, `sample2.txt`, `sample3.txt`) | 3 files hashed with SHA-256, 0 errors, saved to `data/baselines/sample_lab_baseline.json` and reloaded cleanly. |
| **TEST 2** | Unchanged Files | Total: 3, Unchanged: 3, Modified: 0, New: 0, Deleted: 0, Errors: 0. |
| **TEST 3** | Modified File (`sample1.txt` edited) | Total: 3, Unchanged: 2, Modified: 1 (`sample1.txt` hash changed from `236f2d59...` to `828c5780...`). |
| **TEST 4** | New File (`sample4.txt` added) | Total: 4, Unchanged: 2, Modified: 1, New: 1 (`sample4.txt`, Old=`N/A`, New=`72d8888f...`). |
| **TEST 5** | Deleted File (`sample3.txt` removed) | Total: 4, Unchanged: 1 (`sample2.txt`), Modified: 1 (`sample1.txt`), New: 1 (`sample4.txt`), Deleted: 1 (`sample3.txt`, Old=`e3fe53b4...`, New=`N/A`). |
| **TEST 6** | Expected / Unexpected Changes | Marked `sample1.txt` as `EXPECTED`, `sample4.txt` as `UNEXPECTED`, and `sample3.txt` as `EXPECTED` with written explanations saved to `data/logs/change_analysis.json`. |
| **TEST 7** | Report Generation | Generated `data/reports/sample_lab_verification_report.txt` and `data/reports/sample_lab_verification_report.csv` with counts, SHA-256 digests, classifications, explanations, and `INTEGRITY ALERT` summary. |

## 16. Limitations

- **On-Demand Scanning:** Verification runs when triggered by the user rather than acting as a kernel-level real-time filesystem watcher.
- **Local JSON Storage:** Baselines and logs are stored locally; if an attacker gains write access to `data/`, they could tamper with unprotected local baseline files unless stored on read-only or external media.
- **No Built-In PDF Export:** Reports are generated in TXT and CSV formats using Python's standard library to avoid fragile third-party PDF dependencies.

## 17. Future Improvements

- Digital signing (HMAC or asymmetric signatures) for baseline JSON files to prevent baseline tampering.
- Scheduled background verification scans with desktop notifications.
- Optional PDF report export and email/webhook alerting integration.
- File permission and ownership attribute tracking alongside SHA-256 content hashes.
