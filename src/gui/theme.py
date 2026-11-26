"""Colours, fonts and ttk styles used by the whole app (one place to change the look). Dark theme."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

FONT = "Segoe UI"

BG = "#0e1320"            # window background
PANEL = "#161d2e"         # cards
PANEL_2 = "#1e2740"       # buttons / chips inside cards
HEADER = "#0a0e18"        # top bar
ACCENT = "#5b8cff"        # main buttons, current item
ACCENT_DARK = "#3f6fe0"
TEXT = "#e7ebf3"
MUTED = "#8b95ab"
BORDER = "#28324a"

# Graph drawing
EDGE = "#6c7a99"          # original edge
EDGE_DONE = "#2b3449"     # edge of a guest who has left
FILL_EDGE = "#ff5f6d"     # new edge (fill)
VERTEX = "#22304d"
VERTEX_DONE = "#262e40"   # guest who has left
CURRENT = "#ffae42"       # guest who is leaving
NEIGHBOUR = "#5b8cff"     # his friends still at the party
TORSO = "#3ddc84"         # counted part (torso)

# Plot series
SERIES = ["#5b8cff", "#ff5f6d", "#3ddc84", "#c084fc", "#ffae42", "#22d3ee"]


def mix(c1: str, c2: str, f: float) -> str:
    """Colour between c1 (f = 0) and c2 (f = 1). Tk has no transparency, so fades are done with this."""
    f = max(0.0, min(1.0, f))
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * f):02x}" for x, y in zip(a, b))


def ease(p: float) -> float:
    """Smooth start and end (0 -> 1)."""
    p = max(0.0, min(1.0, p))
    return p * p * (3 - 2 * p)


def ease_back(p: float) -> float:
    """Overshoots a little and settles: a "pop" effect (0 -> 1)."""
    p = max(0.0, min(1.0, p))
    c = 1.7
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2


def apply(root: tk.Tk) -> None:
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT, 10), background=BG, foreground=TEXT, bordercolor=BORDER,
                    lightcolor=PANEL, darkcolor=PANEL, troughcolor=PANEL_2, fieldbackground=PANEL_2,
                    insertcolor=TEXT, selectbackground=ACCENT, selectforeground="white")
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=PANEL, relief="solid", borderwidth=1, bordercolor=BORDER)
    style.configure("Inner.TFrame", background=PANEL)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Card.TLabel", background=PANEL, foreground=TEXT)
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("CardMuted.TLabel", background=PANEL, foreground=MUTED)
    style.configure("Title.TLabel", font=(FONT, 13, "bold"), background=PANEL, foreground=TEXT)
    style.configure("Big.TLabel", font=(FONT, 18, "bold"), background=PANEL, foreground=ACCENT)
    style.configure("Header.TFrame", background=HEADER)
    style.configure("Header.TLabel", background=HEADER, foreground="white", font=(FONT, 16, "bold"))
    style.configure("HeaderSub.TLabel", background=HEADER, foreground=MUTED, font=(FONT, 10))

    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 4, 0, 0))
    style.configure("TNotebook.Tab", padding=(18, 8), font=(FONT, 10, "bold"), background=BG,
                    foreground=MUTED, borderwidth=0)
    style.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", TEXT)])

    style.configure("TButton", padding=(10, 6), background=PANEL_2, foreground=TEXT, borderwidth=0)
    style.map("TButton", background=[("active", BORDER), ("disabled", PANEL)],
              foreground=[("disabled", MUTED)])
    style.configure("Accent.TButton", background=ACCENT, foreground="white", padding=(16, 10),
                    font=(FONT, 12, "bold"), borderwidth=0)
    style.map("Accent.TButton", background=[("disabled", "#34405e"), ("active", ACCENT_DARK)])

    # "Chips": radio buttons that look like toggle buttons (the selected one is blue)
    style.configure("Chip.Toolbutton", background=PANEL_2, foreground=TEXT, padding=(12, 8),
                    font=(FONT, 10, "bold"), borderwidth=0, anchor="w")
    style.map("Chip.Toolbutton", background=[("selected", ACCENT), ("active", BORDER)],
              foreground=[("selected", "white")])

    style.configure("TRadiobutton", background=PANEL, foreground=TEXT)
    style.configure("Card.TRadiobutton", background=PANEL, foreground=TEXT)
    style.map("Card.TRadiobutton", background=[("active", PANEL)])
    style.configure("TSpinbox", arrowcolor=TEXT, foreground=TEXT)
    style.configure("Horizontal.TScale", background=ACCENT, troughcolor=PANEL_2)
    style.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=PANEL_2, thickness=6)
    style.configure("Treeview", rowheight=26, font=(FONT, 10), background=PANEL, fieldbackground=PANEL,
                    foreground=TEXT, borderwidth=0)
    style.map("Treeview", background=[("selected", ACCENT)])
    style.configure("Treeview.Heading", font=(FONT, 10, "bold"), background=PANEL_2, foreground=TEXT,
                    borderwidth=0)
    style.map("Treeview.Heading", background=[("active", BORDER)])
    style.configure("Vertical.TScrollbar", background=PANEL_2, troughcolor=PANEL, arrowcolor=TEXT)

    import matplotlib                                   # plots in the same dark colours
    matplotlib.rcParams.update({
        "figure.facecolor": PANEL, "axes.facecolor": PANEL, "savefig.facecolor": PANEL,
        "axes.edgecolor": BORDER, "axes.labelcolor": TEXT, "text.color": TEXT,
        "xtick.color": MUTED, "ytick.color": MUTED, "grid.color": BORDER,
        "legend.facecolor": PANEL_2, "legend.edgecolor": BORDER, "font.family": "sans-serif",
    })


def card(parent, **pack) -> ttk.Frame:
    """A dark panel with a thin border."""
    frame = ttk.Frame(parent, style="Card.TFrame", padding=14)
    if pack:
        frame.pack(**pack)
    return frame


def stars(width: int, height: int, count: int = 70, seed: int = 7) -> list[tuple[float, float, float, float]]:
    """Background stars: (x, y, size, twinkle phase). Fixed seed so they do not jump around."""
    import random
    rng = random.Random(seed)
    return [(rng.random() * width, rng.random() * height, rng.choice((1, 1, 1.5, 2)), rng.random() * 6.28)
            for _ in range(count)]
