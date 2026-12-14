"""Main entry point for FILE INTEGRITY VERIFICATION SYSTEM desktop application."""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import ttk

from gui.about_view import AboutView
from gui.app_state import AppState
from gui.baseline_view import BaselineView
from gui.change_analysis import ChangeAnalysisView
from gui.dashboard import DashboardView
from gui.file_selection import FileSelectionView
from gui.logs_view import ActivityLogsView
from gui.reports_view import ReportsView
from gui.styles import COLORS, FONTS, configure_ttk_styles
from gui.verification_view import VerificationView


class FileIntegrityApp(tk.Tk):
    """Main Tkinter window hosting the dark-navy sidebar and all 8 functional views."""

    def __init__(self, project_root: Path) -> None:
        super().__init__()
        self.title("FILE INTEGRITY VERIFICATION SYSTEM")
        self.geometry("1260x780")
        self.minsize(1060, 660)
        self.configure(bg=COLORS["bg_primary"])

        configure_ttk_styles(self)
        self.app_state = AppState(project_root)
        self.app_state.set_navigation_callback(self.show_section)

        self.nav_buttons: dict[str, tk.Button] = {}
        self.views: dict[str, ttk.Frame] = {}
        self.active_section: str = ""

        self._build_layout()
        self.show_section("dashboard")

    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Left Sidebar
        sidebar = tk.Frame(self, bg=COLORS["bg_sidebar"], width=235)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)

        brand_frame = tk.Frame(sidebar, bg=COLORS["bg_sidebar"], padx=16, pady=18)
        brand_frame.pack(fill="x")

        tk.Label(
            brand_frame,
            text="FILE INTEGRITY\nVERIFICATION SYSTEM",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["accent"],
            font=FONTS["app_title"],
            justify="left",
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            brand_frame,
            text="SHA-256 Security Console",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["text_muted"],
            font=FONTS["small"],
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        tk.Frame(sidebar, bg=COLORS["border"], height=1).pack(fill="x", padx=14, pady=(0, 10))

        nav_items = [
            ("dashboard", "1. Dashboard"),
            ("select_files", "2. Select Files"),
            ("baseline", "3. Create Baseline"),
            ("verify", "4. Verify Integrity"),
            ("change_analysis", "5. Change Analysis"),
            ("logs", "6. Activity Logs"),
            ("reports", "7. Generate Reports"),
            ("about", "8. About Project"),
        ]

        for key, label in nav_items:
            btn = tk.Button(
                sidebar,
                text=f"  {label}",
                bg=COLORS["bg_sidebar"],
                fg=COLORS["text_primary"],
                activebackground=COLORS["nav_hover"],
                activeforeground="#FFFFFF",
                font=FONTS["body_bold"],
                relief="flat",
                bd=0,
                anchor="w",
                padx=14,
                pady=10,
                cursor="hand2",
                command=lambda k=key: self.show_section(k),
            )
            btn.pack(fill="x", padx=8, pady=2)
            self.nav_buttons[key] = btn

        footer = tk.Frame(sidebar, bg=COLORS["bg_sidebar"], padx=14, pady=12)
        footer.pack(side="bottom", fill="x")
        tk.Label(
            footer,
            text="Engine: Python hashlib (SHA-256)\nMode: Local Read-Only",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["text_muted"],
            font=FONTS["small"],
            justify="left",
            anchor="w",
        ).pack(fill="x")

        # Main Content Area
        self.content_area = ttk.Frame(self, style="TFrame", padding=18)
        self.content_area.grid(row=0, column=1, sticky="nsew")
        self.content_area.grid_rowconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(0, weight=1)

        view_classes = {
            "dashboard": DashboardView,
            "select_files": FileSelectionView,
            "baseline": BaselineView,
            "verify": VerificationView,
            "change_analysis": ChangeAnalysisView,
            "logs": ActivityLogsView,
            "reports": ReportsView,
            "about": AboutView,
        }

        for key, view_cls in view_classes.items():
            view = view_cls(self.content_area, self.app_state)
            view.grid(row=0, column=0, sticky="nsew")
            self.views[key] = view
            if hasattr(view, "refresh"):
                self.app_state.register_refresh_callback(view.refresh)

    def show_section(self, section_key: str) -> None:
        if section_key not in self.views:
            return
        self.active_section = section_key
        view = self.views[section_key]
        if hasattr(view, "refresh"):
            view.refresh()
        view.tkraise()

        for key, btn in self.nav_buttons.items():
            if key == section_key:
                btn.configure(bg=COLORS["nav_active"], fg="#FFFFFF")
            else:
                btn.configure(bg=COLORS["bg_sidebar"], fg=COLORS["text_primary"])


def main() -> None:
    project_root = Path(__file__).resolve().parent
    app = FileIntegrityApp(project_root)
    app.mainloop()


if __name__ == "__main__":
    main()
