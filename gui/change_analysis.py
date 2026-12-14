"""Change Analysis view for user-driven Expected vs. Unexpected documentation."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from gui.app_state import AppState
from gui.styles import COLORS, FONTS, create_scrollable_treeview


class ChangeAnalysisView(ttk.Frame):
    """Allows the user to manually classify detected changes and record explanations."""

    def __init__(self, parent: tk.Widget, app_state: AppState) -> None:
        super().__init__(parent, style="TFrame")
        self.app_state = app_state
        self.classification_var = tk.StringVar(value="")
        self._row_change_map: dict[str, dict] = {}
        self._selected_entry: dict | None = None
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ttk.Frame(self, style="TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text="Expected & Unexpected Change Analysis", style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text=(
                "Review each detected change (Modified, New, Deleted) and explicitly mark whether it was EXPECTED or UNEXPECTED "
                "along with your written explanation."
            ),
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(3, 0))

        # Detected Changes Table
        table_card = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=12,
            pady=12,
        )
        table_card.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        table_card.grid_rowconfigure(1, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        self.table_header_label = ttk.Label(
            table_card, text="Detected Changes Requiring Review: 0", style="SectionTitle.TLabel"
        )
        self.table_header_label.grid(row=0, column=0, sticky="w", pady=(0, 8))

        columns = [
            ("change_type", "Change Type", 115),
            ("file_name", "File Name", 150),
            ("classification", "Classification", 115),
            ("explanation", "User Explanation", 310),
            ("old_hash", "Old SHA-256", 170),
            ("new_hash", "New SHA-256", 170),
            ("detection_timestamp", "Detected At", 140),
        ]
        tree_frame, self.changes_tree = create_scrollable_treeview(table_card, columns, height=9)
        tree_frame.grid(row=1, column=0, sticky="nsew")
        self.changes_tree.bind("<<TreeviewSelect>>", self._on_select_change)

        # Classification & Explanation Editor Card
        editor_card = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        editor_card.grid(row=2, column=0, sticky="ew")
        editor_card.grid_columnconfigure(1, weight=1)

        ttk.Label(editor_card, text="Document Selected Change", style="SectionTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )

        self.selected_file_label = ttk.Label(
            editor_card, text="Selected File: None (click a change row above)", style="Card.TLabel"
        )
        self.selected_file_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 4))

        self.selected_hashes_label = ttk.Label(
            editor_card, text="Old Hash: - | New Hash: -", style="CardMuted.TLabel"
        )
        self.selected_hashes_label.grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 10))

        ttk.Label(editor_card, text="Your Classification:", style="Card.TLabel").grid(
            row=3, column=0, sticky="w", padx=(0, 12), pady=(0, 8)
        )

        radio_frame = ttk.Frame(editor_card, style="Card.TFrame")
        radio_frame.grid(row=3, column=1, sticky="w", pady=(0, 8))
        ttk.Radiobutton(
            radio_frame,
            text="EXPECTED (Authorized / Intentional Lab Change)",
            variable=self.classification_var,
            value="EXPECTED",
        ).pack(side="left", padx=(0, 18))
        ttk.Radiobutton(
            radio_frame,
            text="UNEXPECTED (Unplanned / Suspicious Change)",
            variable=self.classification_var,
            value="UNEXPECTED",
        ).pack(side="left")

        ttk.Label(editor_card, text="Explanation / Reason:", style="Card.TLabel").grid(
            row=4, column=0, sticky="nw", padx=(0, 12)
        )
        self.reason_text = tk.Text(
            editor_card,
            height=4,
            bg=COLORS["bg_input"],
            fg=COLORS["text_primary"],
            insertbackground=COLORS["text_primary"],
            relief="solid",
            bd=1,
            font=FONTS["body"],
            wrap="word",
        )
        self.reason_text.grid(row=4, column=1, sticky="ew")

        btn_row = ttk.Frame(editor_card, style="Card.TFrame")
        btn_row.grid(row=5, column=1, sticky="e", pady=(10, 0))

        ttk.Button(
            btn_row,
            text="Save Classification & Explanation",
            style="Accent.TButton",
            command=self._on_save_classification,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            btn_row,
            text="Proceed to Generate Reports",
            style="Secondary.TButton",
            command=lambda: self.app_state.navigate_to("reports"),
        ).pack(side="left")

    def _on_select_change(self, _event: tk.Event) -> None:
        sel = self.changes_tree.selection()
        if not sel:
            return
        entry = self._row_change_map.get(sel[0])
        if not entry:
            return
        self._selected_entry = entry

        self.selected_file_label.config(
            text=f"Selected File: {entry['file_name']} ({entry['change_type']}) — {entry['file_path']}"
        )
        self.selected_hashes_label.config(
            text=f"Old SHA-256: {entry['old_hash']}  |  New SHA-256: {entry['new_hash']}"
        )

        current_class = entry.get("classification", "PENDING")
        # Never pre-select EXPECTED or UNEXPECTED if the change is still PENDING
        self.classification_var.set(current_class if current_class in {"EXPECTED", "UNEXPECTED"} else "")

        self.reason_text.delete("1.0", "end")
        if entry.get("explanation"):
            self.reason_text.insert("1.0", entry["explanation"])

    def _on_save_classification(self) -> None:
        if not self._selected_entry:
            messagebox.showinfo("No Change Selected", "Please select a detected change from the table first.")
            return

        chosen_class = self.classification_var.get().strip()
        if chosen_class not in {"EXPECTED", "UNEXPECTED"}:
            messagebox.showwarning(
                "Classification Required",
                "Please select either EXPECTED or UNEXPECTED. The system does not assume classifications automatically.",
            )
            return

        explanation = self.reason_text.get("1.0", "end").strip()
        if not explanation:
            messagebox.showwarning(
                "Explanation Required",
                "Please enter a clear explanation describing why this change is expected or unexpected.",
            )
            return

        try:
            self.app_state.change_tracker.classify_change(
                file_path=self._selected_entry["file_path"],
                change_type=self._selected_entry["change_type"],
                baseline_name=self._selected_entry["baseline_name"],
                classification=chosen_class,
                explanation=explanation,
                old_hash=self._selected_entry.get("old_hash"),
                new_hash=self._selected_entry.get("new_hash"),
                detection_timestamp=self._selected_entry.get("detection_timestamp"),
                logger=self.app_state.logger,
            )
        except ValueError as exc:
            messagebox.showerror("Validation Error", str(exc))
            return

        self.app_state.notify_change()
        messagebox.showinfo(
            "Change Documented",
            f"Saved classification '{chosen_class}' for {self._selected_entry['file_name']}.",
        )

    def refresh(self) -> None:
        for item in self.changes_tree.get_children():
            self.changes_tree.delete(item)
        self._row_change_map.clear()

        verification = self.app_state.last_verification
        if not verification:
            self.table_header_label.config(
                text="Detected Changes Requiring Review: 0 (Run Verify Integrity first)"
            )
            return

        changes = self.app_state.change_tracker.get_changes_for_verification(verification)
        pending_count = sum(1 for c in changes if c.get("classification") == "PENDING")
        self.table_header_label.config(
            text=f"Detected Changes: {len(changes)} | Pending Classification: {pending_count}"
        )

        for entry in changes:
            classification = entry.get("classification", "PENDING")
            item_id = self.changes_tree.insert(
                "",
                "end",
                values=(
                    entry.get("change_type", ""),
                    entry.get("file_name", ""),
                    classification,
                    entry.get("explanation") or "(No explanation entered yet)",
                    entry.get("old_hash", "N/A"),
                    entry.get("new_hash", "N/A"),
                    entry.get("detection_timestamp", ""),
                ),
                tags=(classification,),
            )
            self._row_change_map[item_id] = entry
