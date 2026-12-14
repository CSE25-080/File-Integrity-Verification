"""Cybersecurity Dashboard view displaying live scan metrics and recent activity."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from gui.app_state import AppState
from gui.styles import COLORS, FONTS, create_scrollable_treeview


class DashboardView(ttk.Frame):
    """Main overview dashboard powered strictly by live verification and log data."""

    def __init__(self, parent: tk.Widget, app_state: AppState) -> None:
        super().__init__(parent, style="TFrame")
        self.app_state = app_state
        self.kpi_value_labels: dict[str, tk.Label] = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Header
        header = ttk.Frame(self, style="TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.grid_columnconfigure(0, weight=1)

        ttk.Label(header, text="Cybersecurity Operations Dashboard", style="PageTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.subtitle_label = ttk.Label(
            header,
            text="No verification scan executed yet. Select files, create a baseline, and run verification.",
            style="Muted.TLabel",
        )
        self.subtitle_label.grid(row=1, column=0, sticky="w", pady=(3, 0))

        self.baseline_badge = tk.Label(
            header,
            text="Active Baseline: None",
            bg=COLORS["bg_surface"],
            fg=COLORS["accent"],
            font=FONTS["small"],
            padx=10,
            pady=6,
            relief="flat",
        )
        self.baseline_badge.grid(row=0, column=1, rowspan=2, sticky="e")

        # KPI Cards Row
        cards_frame = ttk.Frame(self, style="TFrame")
        cards_frame.grid(row=1, column=0, sticky="ew", pady=(0, 14))

        kpi_specs = [
            ("total", "TOTAL SCANNED", COLORS["accent"]),
            ("unchanged", "UNCHANGED", COLORS["unchanged"]),
            ("modified", "MODIFIED", COLORS["modified"]),
            ("new_files", "NEW FILES", COLORS["new_file"]),
            ("deleted_files", "DELETED FILES", COLORS["deleted_file"]),
            ("errors", "ERRORS", COLORS["error"]),
        ]

        for idx, (key, title, accent_color) in enumerate(kpi_specs):
            cards_frame.grid_columnconfigure(idx, weight=1, uniform="kpi")
            card = tk.Frame(
                cards_frame,
                bg=COLORS["bg_surface"],
                highlightbackground=COLORS["border"],
                highlightthickness=1,
            )
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 6, 0))

            strip = tk.Frame(card, bg=accent_color, height=4)
            strip.pack(fill="x", side="top")

            title_lbl = tk.Label(
                card,
                text=title,
                bg=COLORS["bg_surface"],
                fg=COLORS["text_secondary"],
                font=FONTS["kpi_label"],
                anchor="w",
            )
            title_lbl.pack(fill="x", padx=12, pady=(10, 2))

            val_lbl = tk.Label(
                card,
                text="0",
                bg=COLORS["bg_surface"],
                fg=accent_color,
                font=FONTS["kpi_value"],
                anchor="w",
            )
            val_lbl.pack(fill="x", padx=12, pady=(0, 12))
            self.kpi_value_labels[key] = val_lbl

        # Quick Actions Bar
        actions_card = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        actions_card.grid(row=2, column=0, sticky="ew", pady=(0, 14))

        tk.Label(
            actions_card,
            text="Quick Workflow Actions",
            bg=COLORS["bg_surface"],
            fg=COLORS["accent"],
            font=FONTS["section_title"],
        ).pack(anchor="w", pady=(0, 8))

        btn_row = ttk.Frame(actions_card, style="Card.TFrame")
        btn_row.pack(fill="x")

        ttk.Button(
            btn_row,
            text="1. Select Lab Files",
            style="Secondary.TButton",
            command=lambda: self.app_state.navigate_to("select_files"),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            btn_row,
            text="2. Create / Load Baseline",
            style="Secondary.TButton",
            command=lambda: self.app_state.navigate_to("baseline"),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            btn_row,
            text="3. Verify Integrity",
            style="Accent.TButton",
            command=lambda: self.app_state.navigate_to("verify"),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            btn_row,
            text="4. Analyze Changes",
            style="Secondary.TButton",
            command=lambda: self.app_state.navigate_to("change_analysis"),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            btn_row,
            text="5. Generate Reports",
            style="Secondary.TButton",
            command=lambda: self.app_state.navigate_to("reports"),
        ).pack(side="left")

        # Recent Activity Section
        activity_card = tk.Frame(
            self,
            bg=COLORS["bg_surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        activity_card.grid(row=3, column=0, sticky="nsew")
        activity_card.grid_rowconfigure(1, weight=1)
        activity_card.grid_columnconfigure(0, weight=1)

        top_act = ttk.Frame(activity_card, style="Card.TFrame")
        top_act.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        top_act.grid_columnconfigure(0, weight=1)

        ttk.Label(top_act, text="Recent Security Activity Log", style="SectionTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Button(
            top_act,
            text="View All Logs",
            style="Secondary.TButton",
            command=lambda: self.app_state.navigate_to("logs"),
        ).grid(row=0, column=1, sticky="e")

        columns = [
            ("timestamp", "Timestamp", 150),
            ("status", "Level", 85),
            ("event_type", "Event", 145),
            ("message", "Activity Description", 400),
            ("target", "Target", 250),
        ]
        tree_frame, self.activity_tree = create_scrollable_treeview(activity_card, columns, height=10)
        tree_frame.grid(row=1, column=0, sticky="nsew")

    def refresh(self) -> None:
        """Update dashboard KPIs and recent activity from real state."""
        baseline = self.app_state.current_baseline
        if baseline:
            bname = baseline.get("baseline_name", "Loaded")
            bcount = baseline.get("total_files", len(baseline.get("files", {})))
            self.baseline_badge.config(text=f"Active Baseline: {bname} ({bcount} files)")
        else:
            self.baseline_badge.config(text="Active Baseline: None")

        verification = self.app_state.last_verification
        if verification:
            summary = verification.get("summary", {})
            self.kpi_value_labels["total"].config(text=str(summary.get("total_checked", 0)))
            self.kpi_value_labels["unchanged"].config(text=str(summary.get("unchanged", 0)))
            self.kpi_value_labels["modified"].config(text=str(summary.get("modified", 0)))
            self.kpi_value_labels["new_files"].config(text=str(summary.get("new_files", 0)))
            self.kpi_value_labels["deleted_files"].config(text=str(summary.get("deleted_files", 0)))
            self.kpi_value_labels["errors"].config(text=str(summary.get("errors", 0)))
            self.subtitle_label.config(
                text=(
                    f"Latest Verification Scan: {verification.get('scan_timestamp', 'N/A')} | "
                    f"Baseline: {verification.get('baseline_name', 'N/A')}"
                )
            )
        else:
            selected_count = len(self.app_state.selected_files)
            self.kpi_value_labels["total"].config(text=str(selected_count))
            for key in ("unchanged", "modified", "new_files", "deleted_files", "errors"):
                self.kpi_value_labels[key].config(text="0")
            if selected_count > 0:
                self.subtitle_label.config(
                    text=f"{selected_count} file(s) currently selected. Create a baseline or run verification."
                )
            else:
                self.subtitle_label.config(
                    text="No verification scan executed yet. Select files, create a baseline, and run verification."
                )

        # Populate live activity logs
        for item in self.activity_tree.get_children():
            self.activity_tree.delete(item)

        recent_logs = self.app_state.logger.get_logs(limit=20, newest_first=True)
        for entry in recent_logs:
            self.activity_tree.insert(
                "",
                "end",
                values=(
                    entry.get("timestamp", ""),
                    entry.get("status", ""),
                    entry.get("event_type", ""),
                    entry.get("message", ""),
                    entry.get("target", ""),
                ),
            )
