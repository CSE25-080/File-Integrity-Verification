"""File and folder selection view with chunked SHA-256 hash preview."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from core.hashing import compute_sha256, format_file_size, normalize_path_key, scan_folder
from gui.app_state import AppState
from gui.styles import COLORS, FONTS, create_scrollable_treeview


class FileSelectionView(ttk.Frame):
    """Allows users to select individual files or folders and generate SHA-256 hashes."""

    def __init__(self, parent: tk.Widget, app_state: AppState) -> None:
        super().__init__(parent, style="TFrame")
        self.app_state = app_state
        self.recursive_var = tk.BooleanVar(value=True)
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Title
        header = ttk.Frame(self, style="TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text="Select Files & Generate SHA-256 Hashes", style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Explicitly select individual lab files or a target folder. No automatic full-disk scanning is performed.",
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

        row1 = ttk.Frame(controls, style="Card.TFrame")
        row1.pack(fill="x", pady=(0, 8))

        ttk.Button(
            row1, text="Add Individual Files...", style="Accent.TButton", command=self._on_add_files
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            row1, text="Select Folder (Batch Scan)...", style="Accent.TButton", command=self._on_select_folder
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            row1, text="Refresh Monitored Folders", style="Secondary.TButton", command=self._on_refresh_folders
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            row1, text="Compute SHA-256 Hashes", style="Secondary.TButton", command=self._on_compute_hashes
        ).pack(side="left", padx=(0, 8))

        ttk.Checkbutton(
            row1,
            text="Include Subfolders",
            variable=self.recursive_var,
            command=self._on_toggle_recursive,
        ).pack(side="right")

        row2 = ttk.Frame(controls, style="Card.TFrame")
        row2.pack(fill="x")

        ttk.Button(
            row2, text="Remove Selected", style="Secondary.TButton", command=self._on_remove_selected
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            row2, text="Clear All Selection", style="Danger.TButton", command=self._on_clear_all
        ).pack(side="left", padx=(0, 12))

        self.folder_info_label = ttk.Label(
            row2, text="Monitored Folders: None", style="CardMuted.TLabel"
        )
        self.folder_info_label.pack(side="left", fill="x", expand=True)

        # File Table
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
            ("file_name", "File Name", 160),
            ("file_path", "Absolute File Path", 320),
            ("file_size", "Size", 90),
            ("modified_time", "Last Modified", 150),
            ("sha256", "SHA-256 Digest", 340),
            ("status", "Status", 90),
        ]
        tree_frame, self.file_tree = create_scrollable_treeview(table_card, columns, height=14)
        tree_frame.grid(row=0, column=0, sticky="nsew")

        # Bottom summary bar
        self.summary_label = ttk.Label(
            self, text="Selected Files: 0 | Total Size: 0 B", style="Muted.TLabel"
        )
        self.summary_label.grid(row=3, column=0, sticky="w", pady=(8, 0))

    def _on_toggle_recursive(self) -> None:
        self.app_state.recursive_scan = self.recursive_var.get()

    def _on_add_files(self) -> None:
        initial_dir = (
            str(self.app_state.sample_lab_dir)
            if self.app_state.sample_lab_dir.exists()
            else str(self.app_state.project_root)
        )
        paths = filedialog.askopenfilenames(
            title="Select Lab Files for Integrity Verification",
            initialdir=initial_dir,
        )
        if not paths:
            return

        added = self.app_state.add_files(list(paths))
        self.app_state.logger.log(
            "FILE_SCAN",
            f"User added {added} individual file(s) to selection",
            status="INFO",
            target=f"{len(paths)} selected",
        )
        self.app_state.notify_change()

    def _on_select_folder(self) -> None:
        initial_dir = (
            str(self.app_state.sample_lab_dir)
            if self.app_state.sample_lab_dir.exists()
            else str(self.app_state.project_root)
        )
        folder = filedialog.askdirectory(
            title="Select Folder for Batch Scan",
            initialdir=initial_dir,
        )
        if not folder:
            return

        abs_folder = os.path.abspath(folder)
        if abs_folder not in self.app_state.selected_folders:
            self.app_state.selected_folders.append(abs_folder)

        files, errors = scan_folder(abs_folder, recursive=self.recursive_var.get())
        self.app_state.add_files(files)

        self.app_state.logger.log(
            "FILE_SCAN",
            f"Scanned folder '{abs_folder}' ({len(files)} file(s) found)",
            status="INFO" if not errors else "WARNING",
            target=abs_folder,
            details=f"Errors: {len(errors)}",
        )
        for err in errors:
            self.app_state.logger.log(
                "ERROR",
                f"Folder scan error on {err['file_name']}",
                status="ERROR",
                target=err["file_path"],
                details=err["error"],
            )

        if errors:
            messagebox.showwarning(
                "Folder Scan Warnings",
                f"Found {len(files)} file(s), but {len(errors)} item(s) could not be accessed. See Activity Logs.",
            )

        self.app_state.notify_change()

    def _on_refresh_folders(self) -> None:
        if not self.app_state.selected_folders:
            messagebox.showinfo("No Monitored Folders", "No folders have been added yet.")
            return

        existing_hashes = {
            k: v.get("sha256", "")
            for k, v in self.app_state.selected_file_records.items()
            if v.get("sha256")
        }
        refreshed_files: list[str] = []
        total_errors = 0

        for folder in self.app_state.selected_folders:
            files, errors = scan_folder(folder, recursive=self.recursive_var.get())
            refreshed_files.extend(files)
            total_errors += len(errors)
            self.app_state.logger.log(
                "FILE_SCAN",
                f"Refreshed folder '{folder}' ({len(files)} file(s) found)",
                status="INFO",
                target=folder,
                details=f"Errors: {len(errors)}",
            )

        self.app_state.selected_files = []
        self.app_state.selected_file_records = {}
        self.app_state.add_files(refreshed_files)
        for key, digest in existing_hashes.items():
            if key in self.app_state.selected_file_records:
                self.app_state.selected_file_records[key]["sha256"] = digest

        self.app_state.notify_change()
        messagebox.showinfo(
            "Folder Refresh Complete",
            f"Refreshed {len(self.app_state.selected_folders)} folder(s): {len(self.app_state.selected_files)} file(s) found.",
        )

    def _on_compute_hashes(self) -> None:
        if not self.app_state.selected_files:
            messagebox.showwarning("No Files Selected", "Please select one or more files first.")
            return

        ok_count = 0
        err_count = 0
        for file_path in self.app_state.selected_files:
            result = compute_sha256(file_path)
            key = result["path_key"]
            self.app_state.selected_file_records[key] = result
            if result["status"] == "OK":
                ok_count += 1
                self.app_state.logger.log(
                    "HASH_GENERATED",
                    f"Generated SHA-256 hash for {result['file_name']}",
                    status="INFO",
                    target=result["file_path"],
                    details=f"SHA-256: {result['sha256']}",
                )
            else:
                err_count += 1
                self.app_state.logger.log(
                    "ERROR",
                    f"Failed to hash {result['file_name']}",
                    status="ERROR",
                    target=result["file_path"],
                    details=result["error"],
                )

        self.app_state.notify_change()
        if err_count:
            messagebox.showwarning(
                "Hashing Completed with Errors",
                f"Hashed {ok_count} file(s). {err_count} file(s) could not be read.",
            )
        else:
            messagebox.showinfo(
                "SHA-256 Hashing Complete",
                f"Successfully generated SHA-256 digests for {ok_count} file(s).",
            )

    def _on_remove_selected(self) -> None:
        selected_items = self.file_tree.selection()
        if not selected_items:
            messagebox.showinfo("No Row Selected", "Select a file row in the table to remove it.")
            return
        for item_id in selected_items:
            values = self.file_tree.item(item_id, "values")
            if len(values) >= 2:
                self.app_state.remove_file(values[1])
        self.app_state.notify_change()

    def _on_clear_all(self) -> None:
        if not self.app_state.selected_files and not self.app_state.selected_folders:
            return
        if messagebox.askyesno(
            "Confirm Clear Selection",
            "Remove all currently selected files and monitored folders from the list?",
        ):
            self.app_state.clear_selection()
            self.app_state.notify_change()

    def refresh(self) -> None:
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)

        total_bytes = 0
        for file_path in self.app_state.selected_files:
            key = normalize_path_key(file_path)
            rec = self.app_state.selected_file_records.get(key, {})
            size_val = rec.get("file_size")
            if isinstance(size_val, int):
                total_bytes += size_val
            status_text = rec.get("status", "OK")
            if status_text == "ERROR":
                status_display = f"ERROR: {rec.get('error', '')}"
                tag = "ERROR"
            else:
                status_display = "Hashed" if rec.get("sha256") else "Ready"
                tag = ""

            self.file_tree.insert(
                "",
                "end",
                values=(
                    rec.get("file_name", os.path.basename(file_path)),
                    rec.get("file_path", file_path),
                    format_file_size(size_val),
                    rec.get("modified_time") or "N/A",
                    rec.get("sha256") or "(Not hashed yet)",
                    status_display,
                ),
                tags=(tag,) if tag else (),
            )

        folders_text = ", ".join(self.app_state.selected_folders) if self.app_state.selected_folders else "None"
        self.folder_info_label.config(text=f"Monitored Folders: {folders_text}")
        self.summary_label.config(
            text=f"Selected Files: {len(self.app_state.selected_files)} | Total Size: {format_file_size(total_bytes)}"
        )
