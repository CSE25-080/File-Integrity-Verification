"""Dark navy cybersecurity theme styles and reusable Tkinter widgets."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

COLORS = {
    "bg_primary": "#0A1128",
    "bg_sidebar": "#070D1F",
    "bg_surface": "#131F3D",
    "bg_surface_alt": "#1A294E",
    "bg_input": "#0E1730",
    "border": "#263B6B",
    "text_primary": "#F1F5F9",
    "text_secondary": "#94A3B8",
    "text_muted": "#64748B",
    "accent": "#38BDF8",
    "accent_hover": "#0EA5E9",
    "accent_dark": "#0284C7",
    "nav_active": "#1E3A8A",
    "nav_hover": "#172554",
    # Mandatory status indicator colors
    "unchanged": "#22C55E",      # Green
    "modified": "#F97316",       # Orange
    "new_file": "#3B82F6",       # Blue
    "deleted_file": "#EF4444",   # Red
    "error": "#64748B",          # Grey
    # Subtle row background tints for readability
    "row_unchanged": "#0F2922",
    "row_modified": "#2D1C10",
    "row_new": "#102442",
    "row_deleted": "#2E1218",
    "row_error": "#1E2430",
}

FONTS = {
    "app_title": ("Segoe UI", 12, "bold"),
    "page_title": ("Segoe UI", 17, "bold"),
    "section_title": ("Segoe UI", 11, "bold"),
    "body": ("Segoe UI", 10),
    "body_bold": ("Segoe UI", 10, "bold"),
    "small": ("Segoe UI", 9),
    "mono": ("Consolas", 9),
    "kpi_value": ("Segoe UI", 22, "bold"),
    "kpi_label": ("Segoe UI", 9, "bold"),
}


def configure_ttk_styles(root: tk.Misc) -> ttk.Style:
    """Configure global ttk styles for a cohesive dark navy cybersecurity UI."""
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".", background=COLORS["bg_primary"], foreground=COLORS["text_primary"], font=FONTS["body"])
    style.configure("TFrame", background=COLORS["bg_primary"])
    style.configure("Card.TFrame", background=COLORS["bg_surface"], relief="flat")
    style.configure("Sidebar.TFrame", background=COLORS["bg_sidebar"])

    style.configure("TLabel", background=COLORS["bg_primary"], foreground=COLORS["text_primary"], font=FONTS["body"])
    style.configure("Muted.TLabel", background=COLORS["bg_primary"], foreground=COLORS["text_secondary"], font=FONTS["small"])
    style.configure("Card.TLabel", background=COLORS["bg_surface"], foreground=COLORS["text_primary"], font=FONTS["body"])
    style.configure("CardMuted.TLabel", background=COLORS["bg_surface"], foreground=COLORS["text_secondary"], font=FONTS["small"])
    style.configure("PageTitle.TLabel", background=COLORS["bg_primary"], foreground=COLORS["text_primary"], font=FONTS["page_title"])
    style.configure("SectionTitle.TLabel", background=COLORS["bg_surface"], foreground=COLORS["accent"], font=FONTS["section_title"])

    # Primary & secondary buttons
    style.configure(
        "Accent.TButton",
        background=COLORS["accent_dark"],
        foreground="#FFFFFF",
        borderwidth=0,
        padding=(12, 7),
        font=FONTS["body_bold"],
    )
    style.map(
        "Accent.TButton",
        background=[("active", COLORS["accent_hover"]), ("disabled", COLORS["border"])],
        foreground=[("disabled", COLORS["text_muted"])],
    )

    style.configure(
        "Secondary.TButton",
        background=COLORS["bg_surface_alt"],
        foreground=COLORS["text_primary"],
        borderwidth=1,
        bordercolor=COLORS["border"],
        padding=(10, 6),
        font=FONTS["body"],
    )
    style.map(
        "Secondary.TButton",
        background=[("active", COLORS["border"])],
    )

    style.configure(
        "Danger.TButton",
        background="#991B1B",
        foreground="#FFFFFF",
        borderwidth=0,
        padding=(10, 6),
        font=FONTS["body_bold"],
    )
    style.map(
        "Danger.TButton",
        background=[("active", "#DC2626")],
    )

    # Entries & Comboboxes
    style.configure(
        "TEntry",
        fieldbackground=COLORS["bg_input"],
        foreground=COLORS["text_primary"],
        insertcolor=COLORS["text_primary"],
        bordercolor=COLORS["border"],
        padding=5,
    )
    style.configure(
        "TCombobox",
        fieldbackground=COLORS["bg_input"],
        background=COLORS["bg_surface_alt"],
        foreground=COLORS["text_primary"],
        arrowcolor=COLORS["accent"],
        bordercolor=COLORS["border"],
        padding=4,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", COLORS["bg_input"])],
        foreground=[("readonly", COLORS["text_primary"])],
    )

    # Checkbutton & Radiobutton
    style.configure(
        "TCheckbutton",
        background=COLORS["bg_surface"],
        foreground=COLORS["text_primary"],
        font=FONTS["body"],
    )
    style.map(
        "TCheckbutton",
        background=[("active", COLORS["bg_surface"])],
    )
    style.configure(
        "TRadiobutton",
        background=COLORS["bg_surface"],
        foreground=COLORS["text_primary"],
        font=FONTS["body_bold"],
    )
    style.map(
        "TRadiobutton",
        background=[("active", COLORS["bg_surface"])],
    )

    # Treeview
    style.configure(
        "Cyber.Treeview",
        background=COLORS["bg_input"],
        foreground=COLORS["text_primary"],
        fieldbackground=COLORS["bg_input"],
        bordercolor=COLORS["border"],
        rowheight=27,
        font=FONTS["small"],
    )
    style.map(
        "Cyber.Treeview",
        background=[("selected", COLORS["nav_active"])],
        foreground=[("selected", "#FFFFFF")],
    )
    style.configure(
        "Cyber.Treeview.Heading",
        background=COLORS["bg_surface_alt"],
        foreground=COLORS["accent"],
        bordercolor=COLORS["border"],
        relief="flat",
        padding=(6, 6),
        font=FONTS["body_bold"],
    )
    style.map(
        "Cyber.Treeview.Heading",
        background=[("active", COLORS["border"])],
    )

    # Scrollbars
    style.configure(
        "Vertical.TScrollbar",
        background=COLORS["bg_surface_alt"],
        troughcolor=COLORS["bg_input"],
        bordercolor=COLORS["bg_input"],
        arrowcolor=COLORS["text_secondary"],
    )
    style.configure(
        "Horizontal.TScrollbar",
        background=COLORS["bg_surface_alt"],
        troughcolor=COLORS["bg_input"],
        bordercolor=COLORS["bg_input"],
        arrowcolor=COLORS["text_secondary"],
    )

    return style


def create_scrollable_treeview(
    parent: tk.Widget,
    columns: list[tuple[str, str, int]],
    height: int = 12,
) -> tuple[ttk.Frame, ttk.Treeview]:
    """Create a dark-themed Treeview with vertical and horizontal scrollbars."""
    container = ttk.Frame(parent, style="Card.TFrame")
    container.grid_rowconfigure(0, weight=1)
    container.grid_columnconfigure(0, weight=1)

    col_ids = [col[0] for col in columns]
    tree = ttk.Treeview(
        container,
        columns=col_ids,
        show="headings",
        height=height,
        style="Cyber.Treeview",
        selectmode="browse",
    )

    for col_id, heading_text, width in columns:
        tree.heading(col_id, text=heading_text, anchor="w")
        tree.column(col_id, width=width, minwidth=min(80, width), anchor="w", stretch=True)

    y_scroll = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
    x_scroll = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

    tree.grid(row=0, column=0, sticky="nsew")
    y_scroll.grid(row=0, column=1, sticky="ns")
    x_scroll.grid(row=1, column=0, sticky="ew")

    # Configure semantic status tags
    tree.tag_configure("UNCHANGED", background=COLORS["row_unchanged"], foreground=COLORS["unchanged"])
    tree.tag_configure("MODIFIED", background=COLORS["row_modified"], foreground=COLORS["modified"])
    tree.tag_configure("NEW FILE", background=COLORS["row_new"], foreground=COLORS["new_file"])
    tree.tag_configure("DELETED FILE", background=COLORS["row_deleted"], foreground=COLORS["deleted_file"])
    tree.tag_configure("ERROR", background=COLORS["row_error"], foreground=COLORS["text_secondary"])
    tree.tag_configure("EXPECTED", background=COLORS["row_unchanged"], foreground=COLORS["unchanged"])
    tree.tag_configure("UNEXPECTED", background=COLORS["row_deleted"], foreground=COLORS["deleted_file"])
    tree.tag_configure("PENDING", background=COLORS["row_modified"], foreground=COLORS["modified"])

    return container, tree
