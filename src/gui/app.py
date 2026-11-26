"""The main window: a header and four tabs."""

from __future__ import annotations

import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from gui import theme

ROOT = Path(__file__).resolve().parents[2]


def create_window() -> tuple[tk.Tk, ttk.Notebook]:
    """Build the window (also used by the GUI test, which drives it without a human)."""
    os.chdir(ROOT)                                   # results/ and data/ are relative to the project folder
    if sys.platform == "win32":                      # sharp text on high-DPI screens
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    root = tk.Tk()
    root.title("Torso Decompositions — Andi Kuqi")
    root.geometry("1340x740")
    root.minsize(1000, 620)
    if sys.platform == "win32":
        root.state("zoomed")                         # start maximised (fits 1366 x 768 laptops)
    theme.apply(root)

    header = ttk.Frame(root, style="Header.TFrame", padding=(16, 8))
    header.pack(fill="x")
    ttk.Label(header, text="Torso Decompositions", style="Header.TLabel").pack(side="left")
    ttk.Label(header, text="   ESA SpOC 3 · Dizajnimi dhe Analiza e Algoritmeve · Andi Kuqi",
              style="HeaderSub.TLabel").pack(side="left", pady=(4, 0))

    from gui.compare_tab import CompareTab           # imported here: the header shows while they load
    from gui.demo_tab import DemoTab
    from gui.run_tab import RunTab
    from gui.verify_tab import VerifyTab

    tabs = ttk.Notebook(root)
    tabs.pack(fill="both", expand=True, padx=8, pady=8)
    for cls, title in ((DemoTab, "1 · Si funksionon (festa)"), (RunTab, "2 · Grafet e vërteta"),
                       (CompareTab, "3 · Krahasimi"), (VerifyTab, "4 · Kontrolli zyrtar")):
        tabs.add(cls(tabs), text=title)
    return root, tabs


def main() -> None:
    root, _ = create_window()
    root.mainloop()


if __name__ == "__main__":
    main()
