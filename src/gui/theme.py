"""Colours, fonts and ttk styles used by the whole app (one place to change the look)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

FONT = "Segoe UI"

BG = "#f5f7fb"            # window background
PANEL = "#ffffff"         # cards
HEADER = "#1f2a44"        # top bar
ACCENT = "#2f6fdf"        # buttons, current item
TEXT = "#1d2433"
MUTED = "#6b7385"
BORDER = "#d9deea"

# Graph drawing
EDGE = "#8a93a6"          # original edge
EDGE_DONE = "#d7dbe4"     # edge of an eliminated vertex
FILL_EDGE = "#e0453a"     # fill edge
VERTEX = "#ffffff"
VERTEX_DONE = "#e4e7ee"   # eliminated vertex
CURRENT = "#f29d38"       # vertex being eliminated
NEIGHBOUR = "#2f6fdf"     # its out-neighbours
TORSO = "#2e9e5b"         # torso vertices / torso area

# Plot series (colour-blind friendly order)
SERIES = ["#2f6fdf", "#e0453a", "#2e9e5b", "#9b59b6", "#f29d38", "#16a2b8"]


def apply(root: tk.Tk) -> None:
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT, 10), background=BG, foreground=TEXT)
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=PANEL, relief="solid", borderwidth=1)
    style.configure("Inner.TFrame", background=PANEL)                  # frame inside a card, no border
    style.configure("Card.TLabel", background=PANEL)
    style.configure("Card.TRadiobutton", background=PANEL)
    style.map("Card.TRadiobutton", background=[("active", PANEL)])
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("CardMuted.TLabel", background=PANEL, foreground=MUTED)
    style.configure("Title.TLabel", font=(FONT, 13, "bold"), background=PANEL)
    style.configure("Big.TLabel", font=(FONT, 18, "bold"), background=PANEL, foreground=ACCENT)
    style.configure("Header.TFrame", background=HEADER)
    style.configure("Header.TLabel", background=HEADER, foreground="white", font=(FONT, 16, "bold"))
    style.configure("HeaderSub.TLabel", background=HEADER, foreground="#b9c3da", font=(FONT, 10))
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(16, 8), font=(FONT, 10, "bold"))
    style.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", ACCENT)])
    style.configure("Accent.TButton", background=ACCENT, foreground="white", padding=(12, 6),
                    font=(FONT, 10, "bold"))
    style.map("Accent.TButton", background=[("disabled", "#9db7e8"), ("active", "#2559b8")])
    style.configure("TButton", padding=(10, 5))
    style.configure("Treeview", rowheight=24, font=(FONT, 10))
    style.configure("Treeview.Heading", font=(FONT, 10, "bold"))
    style.configure("TLabelframe", background=PANEL)
    style.configure("TLabelframe.Label", background=PANEL, font=(FONT, 10, "bold"))


def card(parent, **pack) -> ttk.Frame:
    """A white panel with a thin border."""
    frame = ttk.Frame(parent, style="Card.TFrame", padding=12)
    if pack:
        frame.pack(**pack)
    return frame
