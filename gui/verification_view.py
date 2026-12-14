"""File Integrity Verification view comparing live files against the active baseline."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from core.baseline import load_baseline
from core.hashing import normalize_path_key
from core.verification import verify_integrity
from gui.app_state import AppState
from gui.styles import COLORS, FONTS, create_scrollable_treeview


class VerificationView(ttk.Frame):
    """Runs real SHA-256 verification and displays color-coded file results."""

    def __init__(self, parent: tk.Widget, app_state: AppState) -> None:
        super().__init__(parent, style="TFrame")
        self.app_state = app_state
        self.auto_rescan_var = tk.BooleanVar(value=True)
        self.filter_var = tk.StringVar(value="ALL")
        self.search_var = tk.StringVar(value="")
        self._row_record_map: dict[str, dict] = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ttk.Frame(self, style="TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text="Verify File Integrity", style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Compare current SHA-256 hashes against the saved baseline to detect Unchanged, Modified, New, Deleted, or Error files.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(3, 0))

        # Controls card
        controls = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        controls.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        top_row = ttk.Frame(controls, style="Card.TFrame")
        top_row.pack(fill="x", pady=(0, 8))

        ttk.Button(
            top_row,
            text="Run Integrity Verification",
            style="Accent.TButton",
            command=self._on_run_verification,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            top_row,
            text="Load Baseline...",
            style="Secondary.TButton",
            command=self._on_load_baseline,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            top_row,
            text="Select Folder to Verify...",
            style="Secondary.TButton",
            command=self._on_pick_folder,
        ).pack(side="left", padx=(0, 12))

        ttk.Checkbutton(
            top_row,
            text="Auto-rescan monitored folders",
            variable=self.auto_rescan_var,
        ).pack(side="left")

        filter_row = ttk.Frame(controls, style="Card.TFrame")
        filter_row.pack(fill="x", pady=(0, 6))

        ttk.Label(filter_row, text="Filter Status:", style="Card.TLabel").pack(side="left", padx=(0, 6))
        filter_combo = ttk.Combobox(
            filter_row,
            textvariable=self.filter_var,
            values=["ALL", "UNCHANGED", "MODIFIED", "NEW FILE", "DELETED FILE", "ERROR"],
            state="readonly",
            width=16,
        )
        filter_combo.pack(side="left", padx=(0, 14))
        filter_combo.bind("<<ComboboxSelected>>", lambda _e: self._populate_table())

        ttk.Label(filter_row, text="Search:", style="Card.TLabel").pack(side="left", padx=(0, 6))
        search_entry = ttk.Entry(filter_row, textvariable=self.search_var, width=28)
        search_entry.pack(side="left", padx=(0, 8))
        search_entry.bind("<KeyRelease>", lambda _e: self._populate_table())

        self.baseline_status_label = ttk.Label(
            controls, text="Active Baseline: None", style="CardMuted.TLabel"
        )
        self.baseline_status_label.pack(anchor="w")

        self.summary_status_label = ttk.Label(
            controls, text="Verification Summary: Not run yet", style="Card.TLabel"
        )
        self.summary_status_label.pack(anchor="w", pady=(3, 0))

        # Results table
        table_card = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=12,
            pady=12,
        )
        table_card.grid(row=2, column=0, sticky="nsew")
        table_card.grid_rowconfigure(0, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        columns = [
            ("status", "Status", 120),
            ("file_name", "File Name", 160),
            ("file_path", "File Path", 280),
            ("old_hash", "Baseline SHA-256", 200),
            ("new_hash", "Current SHA-256", 200),
            ("details", "Verification Details", 260),
        ]
        tree_frame, self.verify_tree = create_scrollable_treeview(table_card, columns, height=11)
        tree_frame.grid(row=0, column=0, sticky="nsew")
        self.verify_tree.bind("<<TreeviewSelect>>", self._on_row_selected)

        # Detail inspector panel for full 64-char SHA-256 comparison
        detail_card = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        detail_card.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        detail_card.grid_columnconfigure(1, weight=1)

        ttk.Label(detail_card, text="Selected File Hash Inspector", style="SectionTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6)
        )

        self.detail_file_var = tk.StringVar(value="-")
        self.detail_old_hash_var = tk.StringVar(value="-")
        self.detail_new_hash_var = tk.StringVar(value="-")
        self.detail_notes_var = tk.StringVar(value="Select a row above to inspect full SHA-256 hashes.")

        for row_idx, (lbl, var) in enumerate(
            [
                ("File Path:", self.detail_file_var),
                ("Old SHA-256:", self.detail_old_hash_var),
                ("New SHA-256:", self.detail_new_hash_var),
                ("Details:", self.detail_notes_var),
            ],
            start=1,
        ):
            ttk.Label(detail_card, text=lbl, style="CardMuted.TLabel").grid(
                row=row_idx, column=0, sticky="w", padx=(0, 10), pady=2
            )
            entry = ttk.Entry(detail_card, textvariable=var, state="readonly", font=FONTS["mono"])
            entry.grid(row=row_idx, column=1, sticky="ew", pady=2)

    def _on_load_baseline(self) -> None:
        src_path = filedialog.askopenfilename(
            title="Select Baseline JSON File",
            initialdir=str(self.app_state.baselines_dir),
            filetypes=[("JSON Baseline Files", "*.json"), ("All Files", "*.*")],
        )
        if not src_path:
            return
        try:
            loaded = load_baseline(src_path, logger=self.app_state.logger)
        except Exception as exc:
            messagebox.showerror("Error Loading Baseline", str(exc))
            return

        self.app_state.current_baseline = loaded
        self.app_state.current_baseline_path = str(loaded.get("baseline_path", src_path))
        self.app_state.notify_change()

    def _on_pick_folder(self) -> None:
        initial_dir = (
            str(self.app_state.sample_lab_dir)
            if self.app_state.sample_lab_dir.exists()
            else str(self.app_state.project_root)
        )
        folder = filedialog.askdirectory(title="Select Folder to Verify", initialdir=initial_dir)
        if not folder:
            return
        abs_folder = os.path.abspath(folder)
        if abs_folder not in self.app_state.selected_folders:
            self.app_state.selected_folders.append(abs_folder)
        self.app_state.notify_change()

    def _on_run_verification(self) -> None:
        baseline = self.app_state.current_baseline
        if not baseline:
            if messagebox.askyesno(
                "No Active Baseline",
                "No baseline is currently loaded. Would you like to load a baseline file now?",
            ):
                self._on_load_baseline()
                baseline = self.app_state.current_baseline
            if not baseline:
                return

        folders_to_scan: list[str] = []
        seen_folder_keys: set[str] = set()
        candidate_folders = list(self.app_state.selected_folders)
        if self.auto_rescan_var.get():
            candidate_folders.extend(baseline.get("source_folders", []))

        for folder in candidate_folders:
            if folder:
                key = normalize_path_key(folder)
                if key not in seen_folder_keys:
                    seen_folder_keys.add(key)
                    folders_to_scan.append(folder)

        result = verify_integrity(
            baseline_data=baseline,
            current_file_paths=self.app_state.selected_files,
            scan_folders=folders_to_scan,
            recursive=self.app_state.recursive_scan,
            logger=self.app_state.logger,
        )

        self.app_state.last_verification = result
        self.app_state.change_tracker.sync_from_verification(result)
        self.app_state.notify_change()

        summary = result["summary"]
        changes_found = summary["modified"] + summary["new_files"] + summary["deleted_files"]
        msg = (
            f"Verification completed.\n\n"
            f"Total Checked: {summary['total_checked']}\n"
            f"Unchanged: {summary['unchanged']}\n"
            f"Modified: {summary['modified']}\n"
            f"New Files: {summary['new_files']}\n"
            f"Deleted Files: {summary['deleted_files']}\n"
            f"Errors: {summary['errors']}"
        )
        if changes_found > 0:
            msg += "\n\nPlease open 'Change Analysis' to classify changes as EXPECTED or UNEXPECTED."
            messagebox.showwarning("Integrity Changes Detected", msg)
        elif summary["errors"] > 0:
            messagebox.showwarning("Verification Completed with Errors", msg)
        else:
            messagebox.showinfo("Integrity Verification Passed", msg)

    def _on_row_selected(self, _event: tk.Event) -> None:
        selection = self.verify_tree.selection()
        if not selection:
            return
        rec = self._row_record_map.get(selection[0])
        if not rec:
            return
        self.detail_file_var.set(rec.get("file_path", "-"))
        self.detail_old_hash_var.set(rec.get("old_hash") or "N/A")
        self.detail_new_hash_var.set(rec.get("new_hash") or "N/A")
        self.detail_notes_var.set(rec.get("details", ""))

    def _populate_table(self) -> None:
        for item in self.verify_tree.get_children():
            self.verify_tree.delete(item)
        self._row_record_map.clear()

        result = self.app_state.last_verification
        if not result:
            return

        status_filter = self.filter_var.get()
        query = self.search_var.get().strip().lower()

        for rec in result.get("records", []):
            status = rec.get("status", "")
            if status_filter != "ALL" and status != status_filter:
                continue
            if query:
                haystack = f"{rec.get('file_name', '')} {rec.get('file_path', '')} {rec.get('details', '')}".lower()
                if query not in haystack:
                    continue

            item_id = self.verify_tree.insert(
                "",
                "end",
                values=(
                    status,
                    rec.get("file_name", ""),
                    rec.get("file_path", ""),
                    rec.get("old_hash") or "N/A",
                    rec.get("new_hash") or "N/A",
                    rec.get("details", ""),
                ),
                tags=(status,),
            )
            self._row_record_map[item_id] = rec

    def refresh(self) -> None:
        baseline = self.app_state.current_baseline
        if baseline:
            self.baseline_status_label.config(
                text=f"Active Baseline: {baseline.get('baseline_name', 'Loaded')} ({len(baseline.get('files', {}))} baseline file(s))"
            )
        else:
            self.baseline_status_label.config(text="Active Baseline: None (load or create a baseline first)")

        result = self.app_state.last_verification
        if result:
            s = result["summary"]
            self.summary_status_label.config(
                text=(
                    f"Latest Scan ({result['scan_timestamp']}): "
                    f"Total={s['total_checked']} | Unchanged={s['unchanged']} | "
                    f"Modified={s['modified']} | New={s['new_files']} | "
                    f"Deleted={s['deleted_files']} | Errors={s['errors']}"
                )
            )
        else:
            self.summary_status_label.config(text="Verification Summary: No scan executed yet.")

        self._populate_table()
