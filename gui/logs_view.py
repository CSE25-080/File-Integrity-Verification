"""Activity Logs view displaying persistent local audit records."""

from __future__ import annotations

from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from gui.app_state import AppState
from gui.styles import COLORS, create_scrollable_treeview

EVENT_TYPES = [
    "ALL",
    "BASELINE_CREATED",
    "BASELINE_LOADED",
    "FILE_SCAN",
    "HASH_GENERATED",
    "VERIFICATION",
    "FILE_MODIFIED",
    "FILE_NEW",
    "FILE_DELETED",
    "ERROR",
    "CHANGE_CLASSIFIED",
    "REPORT_GENERATED",
]


class ActivityLogsView(ttk.Frame):
    """Displays timestamped security activity logs with filtering and export."""

    def __init__(self, parent: tk.Widget, app_state: AppState) -> None:
        super().__init__(parent, style="TFrame")
        self.app_state = app_state
        self.event_filter_var = tk.StringVar(value="ALL")
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ttk.Frame(self, style="TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text="Security Activity Logs", style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text=f"All events are recorded locally in '{self.app_state.logs_dir}' with timestamps.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(3, 0))

        controls = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=10,
        )
        controls.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        ttk.Label(controls, text="Filter by Event Type:", style="Card.TLabel").pack(side="left", padx=(0, 8))
        combo = ttk.Combobox(
            controls,
            textvariable=self.event_filter_var,
            values=EVENT_TYPES,
            state="readonly",
            width=22,
        )
        combo.pack(side="left", padx=(0, 12))
        combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        ttk.Button(controls, text="Refresh Logs", style="Secondary.TButton", command=self.refresh).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(
            controls, text="Export Logs to TXT...", style="Accent.TButton", command=self._on_export_logs
        ).pack(side="left")

        self.count_label = ttk.Label(controls, text="Entries: 0", style="CardMuted.TLabel")
        self.count_label.pack(side="right")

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
            ("timestamp", "Timestamp", 150),
            ("status", "Level", 80),
            ("event_type", "Event Type", 150),
            ("message", "Message", 340),
            ("target", "Target Path / Item", 250),
            ("details", "Details", 260),
        ]
        tree_frame, self.logs_tree = create_scrollable_treeview(table_card, columns, height=16)
        tree_frame.grid(row=0, column=0, sticky="nsew")

    def _on_export_logs(self) -> None:
        default_name = f"activity_log_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        dest_path = filedialog.asksaveasfilename(
            title="Export Activity Logs",
            initialdir=str(self.app_state.logs_dir),
            initialfile=default_name,
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
        )
        if not dest_path:
            return
        saved = self.app_state.logger.export_logs_text(dest_path)
        messagebox.showinfo("Logs Exported", f"Activity logs exported to:\n{saved}")

    def refresh(self) -> None:
        for item in self.logs_tree.get_children():
            self.logs_tree.delete(item)

        event_filter = self.event_filter_var.get()
        logs = self.app_state.logger.get_logs(event_type=event_filter, newest_first=True)
        for entry in logs:
            level = entry.get("status", "INFO")
            tag = "ERROR" if level == "ERROR" else ("MODIFIED" if level in {"WARNING", "ALERT"} else "")
            self.logs_tree.insert(
                "",
                "end",
                values=(
                    entry.get("timestamp", ""),
                    level,
                    entry.get("event_type", ""),
                    entry.get("message", ""),
                    entry.get("target", ""),
                    entry.get("details", ""),
                ),
                tags=(tag,) if tag else (),
            )
        self.count_label.config(text=f"Entries: {len(logs)}")
