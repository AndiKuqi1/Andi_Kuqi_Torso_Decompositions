"""Tab 3 — the full experiment: every algorithm on every graph, results table and Pareto fronts."""

from __future__ import annotations

import contextlib
import csv
import io
import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from gui import theme
from gui.run_tab import GRAPH_LABELS

RESULTS = Path("results")
COLUMNS = [("instance", "Grafi", 110), ("algorithm", "Algoritmi", 120), ("hypervolume_pct", "HV %", 70),
           ("width_full_graph", "Gjerësia t=0", 85), ("evaluated", "Rende", 55), ("seconds", "Koha s", 60),
           ("peak_mb", "Mem. MB", 65)]


def staircase(ax, points, n, colour, label):
    """Draw (width, t) points as the staircase 'torso size -> smallest width found'."""
    pts = sorted((n - t, w) for w, t in points)          # (size, width)
    if not pts:
        return
    xs, ys = zip(*pts)
    ax.step(xs, ys, where="pre", color=colour, lw=2, label=label)   # size in (s_i, s_i+1] needs width w_i+1
    ax.scatter(xs, ys, color=colour, s=14, zorder=3)


class CompareTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.worker = None
        self._build()
        self.load()

    def _build(self):
        top = theme.card(self, fill="x")
        ttk.Label(top, text="Eksperimenti i plotë: të gjithë algoritmet × të gjitha grafet",
                  style="Title.TLabel").pack(side="left")
        self.run_btn = ttk.Button(top, text="▶ Ekzekuto", style="Accent.TButton", command=self.run)
        self.run_btn.pack(side="right")
        self.budget = tk.IntVar(value=20)
        ttk.Spinbox(top, from_=1, to=3600, textvariable=self.budget, width=6).pack(side="right", padx=6)
        ttk.Label(top, text="sekonda për algoritëm:", style="Card.TLabel").pack(side="right")
        self.status = ttk.Label(self, style="Muted.TLabel")
        self.status.pack(anchor="w", pady=(6, 0))

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, pady=(6, 0))
        tab = theme.card(body, side="left", fill="y")
        self.table = ttk.Treeview(tab, columns=[c for c, _, _ in COLUMNS], show="headings", height=12)
        for key, title, w in COLUMNS:
            self.table.heading(key, text=title)
            self.table.column(key, width=w, anchor="center", stretch=False)
        self.table.tag_configure("best", font=(theme.FONT, 10, "bold"), foreground=theme.TORSO)
        self.table.pack(fill="y", expand=True)
        ttk.Label(tab, text="Me të gjelbër: më i miri për çdo graf (HV = hipervëllimi,\n"
                            "kriteri zyrtar i ESA; më i madh = më mirë).",
                  style="CardMuted.TLabel", justify="left").pack(anchor="w", pady=(6, 0))

        right = theme.card(body, side="left", fill="both", expand=True, padx=(12, 0))
        self.graph_var = tk.StringVar(value="small-graph")
        row = ttk.Frame(right, style="Inner.TFrame")
        row.pack(fill="x")
        for pid, label in GRAPH_LABELS.items():
            ttk.Radiobutton(row, text=label, value=pid, variable=self.graph_var, style="Chip.Toolbutton",
                            command=self.draw).pack(side="left", padx=(0, 6))
        self.fig = Figure(figsize=(6, 4), dpi=100, facecolor=theme.PANEL)
        self.ax = self.fig.add_subplot(1, 1, 1)
        self.fig.subplots_adjust(left=0.1, right=0.97, top=0.92, bottom=0.12)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def load(self):
        self.table.delete(*self.table.get_children())
        path = RESULTS / "metrics.csv"
        if not path.exists():
            self.status.configure(text="Ende s'ka rezultate: shtyp ▶ Ekzekuto.")
            self.fronts, self.sizes = {}, {}
            self.draw()
            return
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.sizes = {r["instance"]: int(r["n"]) for r in rows if r.get("n")}
        best = {}
        for r in rows:
            hv = float(r.get("hypervolume_pct") or 0)
            if hv > best.get(r["instance"], -1):
                best[r["instance"]] = hv
        for r in rows:
            tag = ("best",) if float(r.get("hypervolume_pct") or 0) == best[r["instance"]] else ()
            self.table.insert("", "end", tags=tag,
                              values=[r.get(k) or "–" for k, _, _ in COLUMNS])
        fronts = RESULTS / "fronts.json"
        self.fronts = json.loads(fronts.read_text()) if fronts.exists() else {}
        self.status.configure(text=f"Rezultatet nga {path} ({len(rows)} rreshta).")
        self.draw()

    def draw(self):
        ax = self.ax
        ax.clear()
        pid = self.graph_var.get()
        n = self.sizes.get(pid, 1)
        i = 0
        for key, pts in sorted(self.fronts.items()):
            inst, algo = key.split("/", 1)
            if inst != pid or not pts:
                continue
            staircase(ax, [(p["f1"], p["f2"]) for p in pts], n, theme.SERIES[i % len(theme.SERIES)], algo)
            i += 1
        ax.set_title(f"Kompromiset e dorëzuara — grafi {GRAPH_LABELS[pid].lower()}", fontsize=11)
        ax.set_xscale("log")      # most trade-offs are small torsos; the full graph (t = 0) is far right
        ax.set_xlabel("sa kulme numërohen (madhësia e torsos n − t, shkallë log)")
        ax.set_ylabel("gjerësia (më pak = më mirë)")
        ax.grid(alpha=0.3, which="both")
        if i:
            ax.legend(fontsize=9, loc="upper left")
        self.canvas.draw_idle()

    def run(self):
        from run import main as run_main
        budget = str(self.budget.get())
        self.run_btn.configure(state="disabled")
        self.status.configure(text=f"Duke ekzekutuar ({budget} s për algoritëm × graf) … mund të zgjasë disa minuta.")

        self.error = None

        def work():
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    run_main(["--budget", budget])
            except Exception as exc:                      # shown in the window instead of lost
                self.error = exc

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()
        self.after(500, self._poll)

    def _poll(self):
        if self.worker.is_alive():
            self.after(500, self._poll)
            return
        self.run_btn.configure(state="normal")
        self.load()
        if self.error:
            self.status.configure(text=f"⚠ Gabim: {self.error}", foreground=theme.FILL_EDGE)
