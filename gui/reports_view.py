"""Report generation view for TXT and CSV verification reports."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from core.report_generator import generate_csv_report, generate_txt_report
from gui.app_state import AppState
from gui.styles import COLORS, FONTS


class ReportsView(ttk.Frame):
    """Generates TXT and CSV integrity verification reports with live preview."""

    def __init__(self, parent: tk.Widget, app_state: AppState) -> None:
        super().__init__(parent, style="TFrame")
        self.app_state = app_state
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ttk.Frame(self, style="TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text="Generate Verification Reports", style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Export complete verification findings, SHA-256 digests, and Expected/Unexpected change explanations to TXT and CSV.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(3, 0))

        # Controls Card
        controls = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        controls.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        self.status_info_label = ttk.Label(
            controls,
            text="No verification scan available yet. Run Verify Integrity first.",
            style="Card.TLabel",
        )
        self.status_info_label.pack(anchor="w", pady=(0, 8))

        btn_row = ttk.Frame(controls, style="Card.TFrame")
        btn_row.pack(fill="x")

        ttk.Button(
            btn_row,
            text="Save TXT Report...",
            style="Accent.TButton",
            command=self._on_generate_txt,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            btn_row,
            text="Save CSV Report...",
            style="Accent.TButton",
            command=self._on_generate_csv,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            btn_row,
            text="Save Both (TXT + CSV)...",
            style="Secondary.TButton",
            command=self._on_generate_both,
        ).pack(side="left")

        # Preview Card
        preview_card = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=12,
            pady=12,
        )
        preview_card.grid(row=2, column=0, sticky="nsew")
        preview_card.grid_rowconfigure(1, weight=1)
        preview_card.grid_columnconfigure(0, weight=1)

        ttk.Label(preview_card, text="Generated Report Preview", style="SectionTitle.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )

        text_frame = ttk.Frame(preview_card, style="Card.TFrame")
        text_frame.grid(row=1, column=0, sticky="nsew")
        text_frame.grid_rowconfigure(0, weight=1)
        text_frame.grid_columnconfigure(0, weight=1)

        self.preview_text = tk.Text(
            text_frame,
            bg=COLORS["bg_input"],
            fg=COLORS["text_primary"],
            font=FONTS["mono"],
            wrap="none",
            relief="solid",
            bd=1,
        )
        y_scroll = ttk.Scrollbar(text_frame, orient="vertical", command=self.preview_text.yview)
        x_scroll = ttk.Scrollbar(text_frame, orient="horizontal", command=self.preview_text.xview)
        self.preview_text.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.preview_text.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        self.preview_text.configure(state="disabled")

    def _ensure_ready(self) -> tuple[dict, list[dict]] | None:
        verification = self.app_state.last_verification
        if not verification:
            messagebox.showwarning(
                "No Verification Results",
                "Please run 'Verify Integrity' before generating a report.",
            )
            return None

        changes = self.app_state.change_tracker.get_changes_for_verification(verification)
        pending = [c for c in changes if c.get("classification", "PENDING") == "PENDING"]
        if pending:
            proceed = messagebox.askyesno(
                "Unclassified Changes Present",
                f"{len(pending)} detected change(s) have not yet been classified as EXPECTED or UNEXPECTED.\n\n"
                "Generate the report anyway (they will be marked PENDING)?",
            )
            if not proceed:
                return None

        return verification, changes

    def _display_preview_file(self, file_path: Path) -> None:
        try:
            content = file_path.read_text(encoding="utf-8")
        except OSError as exc:
            content = f"Could not preview file: {exc}"

        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("1.0", content)
        self.preview_text.configure(state="disabled")

    def _on_generate_txt(self) -> None:
        ready = self._ensure_ready()
        if not ready:
            return
        verification, changes = ready

        default_name = f"integrity_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        dest = filedialog.asksaveasfilename(
            title="Save TXT Verification Report",
            initialdir=str(self.app_state.reports_dir),
            initialfile=default_name,
            defaultextension=".txt",
            filetypes=[("Text Reports", "*.txt"), ("All Files", "*.*")],
        )
        if not dest:
            return

        saved = generate_txt_report(verification, changes, dest, logger=self.app_state.logger)
        self._display_preview_file(saved)
        self.app_state.notify_change()
        messagebox.showinfo("TXT Report Saved", f"Report successfully saved to:\n{saved}")

    def _on_generate_csv(self) -> None:
        ready = self._ensure_ready()
        if not ready:
            return
        verification, changes = ready

        default_name = f"integrity_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        dest = filedialog.asksaveasfilename(
            title="Save CSV Verification Report",
            initialdir=str(self.app_state.reports_dir),
            initialfile=default_name,
            defaultextension=".csv",
            filetypes=[("CSV Reports", "*.csv"), ("All Files", "*.*")],
        )
        if not dest:
            return

        saved = generate_csv_report(verification, changes, dest, logger=self.app_state.logger)
        self._display_preview_file(saved)
        self.app_state.notify_change()
        messagebox.showinfo("CSV Report Saved", f"Report successfully saved to:\n{saved}")

    def _on_generate_both(self) -> None:
        ready = self._ensure_ready()
        if not ready:
            return
        verification, changes = ready

        folder = filedialog.askdirectory(
            title="Select Folder to Save TXT & CSV Reports",
            initialdir=str(self.app_state.reports_dir),
        )
        if not folder:
            return

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        txt_path = Path(folder) / f"integrity_report_{stamp}.txt"
        csv_path = Path(folder) / f"integrity_report_{stamp}.csv"

        saved_txt = generate_txt_report(verification, changes, txt_path, logger=self.app_state.logger)
        saved_csv = generate_csv_report(verification, changes, csv_path, logger=self.app_state.logger)
        self._display_preview_file(saved_txt)
        self.app_state.notify_change()
        messagebox.showinfo(
            "Reports Saved",
            f"Generated both reports:\n\nTXT: {saved_txt}\nCSV: {saved_csv}",
        )

    def refresh(self) -> None:
        verification = self.app_state.last_verification
        if not verification:
            self.status_info_label.config(
                text="No verification scan available yet. Run 'Verify Integrity' first."
            )
            return

        s = verification["summary"]
        changes = self.app_state.change_tracker.get_changes_for_verification(verification)
        classified = sum(1 for c in changes if c.get("classification") in {"EXPECTED", "UNEXPECTED"})
        self.status_info_label.config(
            text=(
                f"Ready to Export — Scan: {verification['scan_timestamp']} | "
                f"Baseline: {verification['baseline_name']} | "
                f"Checked: {s['total_checked']} | Documented Changes: {classified}/{len(changes)}"
            )
        )
