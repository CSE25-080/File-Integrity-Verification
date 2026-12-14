"""About Project view explaining SHA-256 integrity verification and academic scope."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from gui.app_state import AppState
from gui.styles import COLORS, FONTS


class AboutView(ttk.Frame):
    """Informational page summarizing architecture, SHA-256 theory, and security design."""

    def __init__(self, parent: tk.Widget, app_state: AppState) -> None:
        super().__init__(parent, style="TFrame")
        self.app_state = app_state
        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        header = ttk.Frame(self, style="TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text="About File Integrity Verification System", style="PageTitle.TLabel").pack(
            anchor="w"
        )
        ttk.Label(
            header,
            text="Cybersecurity Academic Project — Cryptographic File Hashing, Baseline Comparison & Change Documentation",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(3, 0))

        sections = [
            (
                "Academic Objective",
                (
                    "This application fulfills the cybersecurity lab requirement: 'Use an existing file-integrity or "
                    "hashing utility to record and compare hashes of selected lab files. Document any changes and "
                    "explain whether they were expected.' Every operation uses real files and Python's standard "
                    "library hashlib SHA-256 implementation."
                ),
            ),
            (
                "How SHA-256 Integrity Verification Works",
                (
                    "SHA-256 (Secure Hash Algorithm 256-bit) generates a deterministic 64-character hexadecimal fingerprint "
                    "for any file. Even a single-bit alteration produces a completely different digest (the avalanche effect). "
                    "Files are read strictly in read-only binary chunks (64 KB) so large files remain memory-safe and "
                    "original file contents are never altered or executed."
                ),
            ),
            (
                "Standard Lab Workflow",
                (
                    "1. Select Files: Choose individual lab files or scan a target folder.\n"
                    "2. Create Baseline: Record original SHA-256 digests and metadata into a JSON baseline.\n"
                    "3. Verify Integrity: Compare current file hashes against the baseline to classify Unchanged, "
                    "Modified, New File, Deleted File, or Error states.\n"
                    "4. Change Analysis: Explicitly mark detected changes as EXPECTED or UNEXPECTED and record reasons.\n"
                    "5. Generate Reports: Export TXT and CSV audit reports containing before/after hashes and explanations."
                ),
            ),
            (
                "Security & Reliability Guarantees",
                (
                    "• Read-only binary hashing — scanned files are never executed or modified.\n"
                    "• Local-only processing — no file contents or hashes leave your machine.\n"
                    "• No silent overwrites — overwriting an existing baseline requires explicit user confirmation.\n"
                    "• Human-in-the-loop analysis — the system never guesses whether a change is expected or malicious."
                ),
            ),
        ]

        for idx, (title, body) in enumerate(sections, start=1):
            card = tk.Frame(
                self,
                bg=COLORS["bg_surface"],
                highlightbackground=COLORS["border"],
                highlightthickness=1,
                padx=16,
                pady=12,
            )
            card.grid(row=idx, column=0, sticky="ew", pady=(0, 10))

            tk.Label(
                card,
                text=title,
                bg=COLORS["bg_surface"],
                fg=COLORS["accent"],
                font=FONTS["section_title"],
                anchor="w",
            ).pack(fill="x", pady=(0, 4))

            tk.Label(
                card,
                text=body,
                bg=COLORS["bg_surface"],
                fg=COLORS["text_primary"],
                font=FONTS["body"],
                justify="left",
                wraplength=920,
                anchor="w",
            ).pack(fill="x")

    def refresh(self) -> None:
        pass
