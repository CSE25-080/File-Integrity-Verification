"""Create and load SHA-256 integrity baselines safely without silent overwrites."""

from __future__ import annotations

import os
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from core.baseline import create_baseline, load_baseline, save_baseline
from core.hashing import format_file_size
from gui.app_state import AppState
from gui.styles import COLORS, FONTS, create_scrollable_treeview


class BaselineView(ttk.Frame):
    """View for creating, saving, and loading SHA-256 baseline JSON snapshots."""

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
        ttk.Label(header, text="Create & Manage SHA-256 Baselines", style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="A baseline records the trusted original SHA-256 hashes and metadata of your selected lab files.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(3, 0))

        # Action & Info Card
        top_card = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        top_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        btn_row = ttk.Frame(top_card, style="Card.TFrame")
        btn_row.pack(fill="x", pady=(0, 10))

        ttk.Button(
            btn_row,
            text="Generate & Save New Baseline...",
            style="Accent.TButton",
            command=self._on_create_and_save,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            btn_row,
            text="Load Existing Baseline...",
            style="Secondary.TButton",
            command=self._on_load_baseline,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            btn_row,
            text="Go to Select Files",
            style="Secondary.TButton",
            command=lambda: self.app_state.navigate_to("select_files"),
        ).pack(side="left")

        self.selection_ready_label = ttk.Label(
            top_card, text="Files currently selected for new baseline: 0", style="Card.TLabel"
        )
        self.selection_ready_label.pack(anchor="w", pady=(0, 4))

        self.active_baseline_label = ttk.Label(
            top_card, text="Active Loaded Baseline: None", style="CardMuted.TLabel"
        )
        self.active_baseline_label.pack(anchor="w")

        # Baseline Contents Table
        table_card = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=12,
            pady=12,
        )
        table_card.grid(row=2, column=0, sticky="nsew")
        table_card.grid_rowconfigure(1, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        ttk.Label(table_card, text="Recorded Baseline Entries", style="SectionTitle.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )

        columns = [
            ("file_name", "File Name", 160),
            ("file_path", "File Path", 320),
            ("file_size", "Size", 90),
            ("modified_time", "Modified Timestamp", 150),
            ("sha256", "Recorded SHA-256 Hash", 390),
        ]
        tree_frame, self.baseline_tree = create_scrollable_treeview(table_card, columns, height=13)
        tree_frame.grid(row=1, column=0, sticky="nsew")

    def _on_create_and_save(self) -> None:
        if not self.app_state.selected_files:
            if messagebox.askyesno(
                "No Files Selected",
                "No files are currently selected. Would you like to go to Select Files now?",
            ):
                self.app_state.navigate_to("select_files")
            return

        default_name = f"baseline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        dest_path = filedialog.asksaveasfilename(
            title="Save SHA-256 Baseline JSON",
            initialdir=str(self.app_state.baselines_dir),
            initialfile=default_name,
            defaultextension=".json",
            filetypes=[("JSON Baseline Files", "*.json"), ("All Files", "*.*")],
            confirmoverwrite=False,
        )
        if not dest_path:
            return

        overwrite = False
        if os.path.exists(dest_path):
            overwrite = messagebox.askyesno(
                "Confirm Baseline Overwrite",
                f"The baseline file already exists:\n{dest_path}\n\n"
                "Do you want to overwrite this existing baseline?",
            )
            if not overwrite:
                return

        baseline_data = create_baseline(
            file_paths=self.app_state.selected_files,
            source_folders=self.app_state.selected_folders,
            baseline_name=os.path.basename(dest_path),
            logger=self.app_state.logger,
        )

        saved_path = save_baseline(
            baseline_data,
            dest_path,
            overwrite=overwrite,
            logger=self.app_state.logger,
        )
        baseline_data["baseline_path"] = str(saved_path)
        self.app_state.current_baseline = baseline_data
        self.app_state.current_baseline_path = str(saved_path)

        # Also populate computed hashes back into selected_file_records
        for key, entry in baseline_data["files"].items():
            self.app_state.selected_file_records[key] = {
                **entry,
                "status": "OK",
                "error": None,
            }

        self.app_state.notify_change()

        err_count = baseline_data.get("error_count", 0)
        msg = (
            f"Baseline saved to:\n{saved_path}\n\n"
            f"Files recorded: {baseline_data.get('total_files', 0)}"
        )
        if err_count:
            msg += f"\nInaccessible file errors: {err_count} (logged)."
        messagebox.showinfo("Baseline Created", msg)

    def _on_load_baseline(self) -> None:
        src_path = filedialog.askopenfilename(
            title="Load Existing SHA-256 Baseline",
            initialdir=str(self.app_state.baselines_dir),
            filetypes=[("JSON Baseline Files", "*.json"), ("All Files", "*.*")],
        )
        if not src_path:
            return

        try:
            loaded = load_baseline(src_path, logger=self.app_state.logger)
        except Exception as exc:
            self.app_state.logger.log(
                "ERROR",
                f"Failed to load baseline '{os.path.basename(src_path)}'",
                status="ERROR",
                target=src_path,
                details=str(exc),
            )
            messagebox.showerror("Load Baseline Error", f"Could not load baseline:\n{exc}")
            return

        self.app_state.current_baseline = loaded
        self.app_state.current_baseline_path = str(loaded.get("baseline_path", src_path))
        self.app_state.notify_change()
        messagebox.showinfo(
            "Baseline Loaded",
            f"Loaded baseline '{loaded['baseline_name']}' with {len(loaded['files'])} file(s).",
        )

    def refresh(self) -> None:
        self.selection_ready_label.config(
            text=(
                f"Files currently selected for new baseline: {len(self.app_state.selected_files)} "
                f"(Monitored folders: {len(self.app_state.selected_folders)})"
            )
        )

        for item in self.baseline_tree.get_children():
            self.baseline_tree.delete(item)

        baseline = self.app_state.current_baseline
        if not baseline:
            self.active_baseline_label.config(text="Active Loaded Baseline: None")
            return

        folders_str = ", ".join(baseline.get("source_folders", [])) or "Individual file selection"
        self.active_baseline_label.config(
            text=(
                f"Active Baseline: {baseline.get('baseline_name', 'Unknown')} | "
                f"Created: {baseline.get('created_at', 'N/A')} | "
                f"Files: {len(baseline.get('files', {}))} | "
                f"Source: {folders_str}"
            )
        )

        for _, entry in sorted(
            baseline.get("files", {}).items(),
            key=lambda kv: kv[1].get("file_name", "").lower(),
        ):
            self.baseline_tree.insert(
                "",
                "end",
                values=(
                    entry.get("file_name", ""),
                    entry.get("file_path", ""),
                    format_file_size(entry.get("file_size")),
                    entry.get("modified_time", ""),
                    entry.get("sha256", ""),
                ),
            )
