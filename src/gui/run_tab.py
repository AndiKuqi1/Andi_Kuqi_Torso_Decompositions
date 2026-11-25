"""Tab 2 — run one algorithm on one official graph and watch the Pareto front grow live."""

from __future__ import annotations

import random
import threading
import time
import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from algorithms import ALGORITHMS, DESCRIPTIONS
from gui import theme
from run import score
from torso.bounds import lower_bound
from torso.graph import GRAPH_FILES
from torso.problem import load_problem
from vsi.measure import Meter

GRAPH_LABELS = {"small-graph": "I vogël (easy.gr)", "medium-graph": "I mesëm (medium.gr)",
                "large-graph": "I madh (hard.gr)"}


class LiveMeter(Meter):
    """A Meter the GUI can read while the algorithm runs, and stop."""

    def __init__(self):
        super().__init__()
        self.stop = False
        self.front: list[tuple[int, int]] = []


class RunTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.problems = {}                 # problem id -> TorsoProblem (loaded once)
        self.bounds = {}                   # problem id -> lower bound
        self.runs = {}                     # problem id -> {algorithm: front points} (this session)
        self.meter = None
        self.worker = None
        self.result = None
        self._build()
        self._graph_changed()

    # ------------------------------------------------------------------ layout
    def _build(self):
        side = ttk.Frame(self, width=340)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        box = theme.card(side, fill="x")
        ttk.Label(box, text="Grafi zyrtar", style="Title.TLabel").pack(anchor="w")
        self.graph_var = tk.StringVar(value="small-graph")
        for pid, label in GRAPH_LABELS.items():
            ttk.Radiobutton(box, text=label, value=pid, variable=self.graph_var, style="Card.TRadiobutton",
                            command=self._graph_changed).pack(anchor="w")
        self.graph_info = ttk.Label(box, style="CardMuted.TLabel")
        self.graph_info.pack(anchor="w", pady=(4, 0))

        box = theme.card(side, fill="x", pady=(10, 0))
        ttk.Label(box, text="Algoritmi", style="Title.TLabel").pack(anchor="w")
        self.algo_var = tk.StringVar(value="weighted_greedy")
        cb = ttk.Combobox(box, textvariable=self.algo_var, values=list(ALGORITHMS), state="readonly")
        cb.pack(fill="x", pady=4)
        cb.bind("<<ComboboxSelected>>", lambda e: self.algo_desc.configure(text=DESCRIPTIONS[self.algo_var.get()]))
        self.algo_desc = ttk.Label(box, text=DESCRIPTIONS["weighted_greedy"], style="CardMuted.TLabel",
                                   wraplength=310, justify="left")
        self.algo_desc.pack(anchor="w")
        row = ttk.Frame(box, style="Inner.TFrame")
        row.pack(fill="x", pady=(8, 0))
        ttk.Label(row, text="Koha (s)", style="Card.TLabel").pack(side="left")
        self.budget = tk.IntVar(value=30)
        ttk.Spinbox(row, from_=1, to=3600, textvariable=self.budget, width=6).pack(side="left", padx=(4, 12))
        ttk.Label(row, text="Seed", style="Card.TLabel").pack(side="left")
        self.seed = tk.IntVar(value=0)
        ttk.Spinbox(row, from_=0, to=10**6, textvariable=self.seed, width=6).pack(side="left", padx=4)
        row = ttk.Frame(box, style="Inner.TFrame")
        row.pack(fill="x", pady=(10, 0))
        self.start_btn = ttk.Button(row, text="▶ Fillo", style="Accent.TButton", command=self.start)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(row, text="■ Ndalo", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=6)
        self.progress = ttk.Progressbar(box, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(10, 0))

        box = theme.card(side, fill="x", pady=(10, 0))
        ttk.Label(box, text="Rezultati", style="Title.TLabel").pack(anchor="w")
        grid = ttk.Frame(box, style="Inner.TFrame")
        grid.pack(fill="x", pady=(4, 0))
        grid.columnconfigure(1, weight=1)
        self.stats = {}
        for row_i, (key, label) in enumerate((("hv", "Hipervëllimi (cilësia)"), ("width", "Gjerësia, t = 0"),
                                              ("bound", "Kufiri i poshtëm"), ("orders", "Rende të ndërtuara"),
                                              ("time", "Koha"))):
            ttk.Label(grid, text=label, style="CardMuted.TLabel").grid(row=row_i, column=0, sticky="w", pady=1)
            self.stats[key] = ttk.Label(grid, text="–", style="Card.TLabel", font=(theme.FONT, 11, "bold"))
            self.stats[key].grid(row=row_i, column=1, sticky="e", pady=1)
        ttk.Button(box, text="Llogarit kufirin e poshtëm", command=self.compute_bound).pack(anchor="w", pady=(6, 0))
        self.message = ttk.Label(side, style="Muted.TLabel", wraplength=320, justify="left")
        self.message.pack(anchor="w", pady=(8, 0))

        right = theme.card(self, side="left", fill="both", expand=True, padx=(12, 0))
        self.fig = Figure(figsize=(8, 6), dpi=100, facecolor=theme.PANEL)
        self.ax_front = self.fig.add_subplot(2, 1, 1)
        self.ax_conv = self.fig.add_subplot(2, 1, 2)
        self.fig.subplots_adjust(hspace=0.45, left=0.09, right=0.97, top=0.93, bottom=0.09)
        self.plot = FigureCanvasTkAgg(self.fig, master=right)
        self.plot.get_tk_widget().pack(fill="both", expand=True)
        self._draw([], [])

    # ------------------------------------------------------------------ data
    def _problem(self, pid):
        if pid not in self.problems:
            if not GRAPH_FILES[pid].exists():
                raise FileNotFoundError("Grafi mungon: ekzekuto `python tasks.py data`.")
            self.problems[pid] = load_problem(pid)
        return self.problems[pid]

    def _graph_changed(self):
        pid = self.graph_var.get()
        self.graph_info.configure(text="duke u ngarkuar …")
        self.update_idletasks()
        try:
            p = self._problem(pid)
        except FileNotFoundError as exc:
            self.graph_info.configure(text=str(exc))
            return
        self.graph_info.configure(text=f"n = {p.n} kulme · m = {p.m} skaje · shkalla max = "
                                       f"{max(len(a) for a in p.adj)}")
        self.stats["bound"].configure(text=str(self.bounds.get(pid, "–")))
        self._draw(self.runs.get(pid, {}).get(self.algo_var.get(), []), [])

    def compute_bound(self):
        pid = self.graph_var.get()
        self.stats["bound"].configure(text="duke llogaritur …")
        self.update_idletasks()
        self.bounds[pid] = lower_bound(self._problem(pid).adj)
        self.stats["bound"].configure(text=str(self.bounds[pid]))
        self._check_optimal()

    def _check_optimal(self):
        pid = self.graph_var.get()
        w = self.stats["width"].cget("text")
        if pid in self.bounds and w.isdigit():
            if int(w) == self.bounds[pid]:
                self.message.configure(text=f"✔ Gjerësia {w} = kufiri i poshtëm {self.bounds[pid]}: kjo pikë "
                                            "(t = 0) është OPTIMALE, asnjë rend nuk bën më mirë.",
                                       foreground=theme.TORSO)
            else:
                self.message.configure(text=f"Gjerësia optimale është diku mes {self.bounds[pid]} dhe {w}.",
                                       foreground=theme.MUTED)

    # ------------------------------------------------------------------ running
    def start(self):
        pid, name = self.graph_var.get(), self.algo_var.get()
        problem = self._problem(pid)
        self.meter = LiveMeter()
        self.result = None
        budget, seed = float(self.budget.get()), int(self.seed.get())
        self.started = time.perf_counter()
        self.budget_s = budget
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.message.configure(text=f"{name} po punon në {GRAPH_LABELS[pid]} …", foreground=theme.MUTED)

        self.error = None

        def work():
            try:
                vectors = ALGORITHMS[name](problem, budget, self.meter, random.Random(seed))
                self.result = (pid, name, vectors)
            except Exception as exc:                      # shown in the window instead of lost
                self.error = exc

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()
        self.after(200, self._poll)

    def stop(self):
        if self.meter:
            self.meter.stop = True

    def _poll(self):
        m = self.meter
        elapsed = time.perf_counter() - self.started
        self.progress["value"] = min(100, 100 * elapsed / max(self.budget_s, 1e-9))
        self.stats["orders"].configure(text=str(m.evaluated))
        self.stats["time"].configure(text=f"{elapsed:.1f} s")
        if m.history:
            self.stats["hv"].configure(text=f"{m.history[-1][2]:.3f} %")
        widths = [w for w, t in m.front if t == 0]
        if widths:
            self.stats["width"].configure(text=str(min(widths)))
        self._draw(list(m.front), list(m.history))
        if self.worker.is_alive():
            self.after(400, self._poll)
        else:
            self._finished()

    def _finished(self):
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.progress["value"] = 100
        if self.error:
            self.message.configure(text=f"⚠ Gabim: {self.error}", foreground=theme.FILL_EDGE)
        if not self.result:
            return
        pid, name, vectors = self.result
        problem = self._problem(pid)
        row = score(pid, problem, {"algorithm": name, "vectors": vectors})   # re-scores + saves JSON
        self.runs.setdefault(pid, {})[name] = [tuple(p) for p in row["_front"]]
        self.stats["hv"].configure(text=f"{row['hypervolume_pct']:.3f} %")
        self.stats["width"].configure(text=str(row["width_full_graph"]) if row["width_full_graph"] is not None
                                      else "asnjë e vlefshme")
        if vectors:
            self.message.configure(text=f"U ruajt: results/submission_{pid}_{name}.json "
                                        f"({len(vectors)} zgjidhje, të rivlerësuara).", foreground=theme.MUTED)
        else:
            self.message.configure(text="Asnjë rend nuk e respektoi kufirin 500 → asnjë zgjidhje e vlefshme. "
                                        "Kjo tregon pse duhet një strategji (greedy).", foreground=theme.FILL_EDGE)
        self._check_optimal()
        self._draw(row["_front"], list(self.meter.history))

    # ------------------------------------------------------------------ plots
    def _draw(self, front, history):
        pid = self.graph_var.get()
        n = self.problems[pid].n if pid in self.problems else 1
        ax = self.ax_front
        ax.clear()
        others = {a: pts for a, pts in self.runs.get(pid, {}).items() if a != self.algo_var.get() or not front}
        for i, (algo, pts) in enumerate(sorted(others.items())):
            self.staircase(ax, pts, n, theme.SERIES[(i + 1) % len(theme.SERIES)], algo, alpha=0.45)
        if front:
            self.staircase(ax, front, n, theme.SERIES[0], f"{self.algo_var.get()} (tani)", alpha=1)
        ax.set_title("Fronti Pareto: torso më e madhe ↔ gjerësi më e vogël", fontsize=11)
        self.label_front_axes(ax)
        if ax.get_legend_handles_labels()[0]:
            ax.legend(fontsize=8, loc="upper left")
        ax2 = self.ax_conv
        ax2.clear()
        if history:
            ax2.plot([h[0] for h in history], [h[2] for h in history], marker="o", ms=3, color=theme.SERIES[0])
        ax2.set_title("Konvergjenca", fontsize=11)
        ax2.set_xlabel("koha (s)")
        ax2.set_ylabel("hipervëllimi %")
        ax2.grid(alpha=0.3)
        self.plot.draw_idle()

    @staticmethod
    def label_front_axes(ax):
        # log scale: most trade-offs are small torsos, the full graph (t = 0) is far to the right
        ax.set_xscale("log")
        ax.set_xlabel("madhësia e torsos  n − t  (shkallë log; më shumë = më mirë)")
        ax.set_ylabel("gjerësia (më pak = më mirë)")
        ax.grid(alpha=0.3, which="both")

    @staticmethod
    def staircase(ax, points, n, colour, label, alpha):
        """Draw (width, t) points as the staircase 'torso size -> smallest width found'."""
        pts = sorted((n - t, w) for w, t in points)          # (size, width)
        if not pts:
            return
        xs, ys = zip(*pts)
        # a torso of size in (s_i, s_i+1] needs width w_i+1  ->  "pre" steps
        ax.step(xs, ys, where="pre", color=colour, alpha=alpha, lw=2, label=label)
        ax.scatter(xs, ys, color=colour, alpha=alpha, s=14, zorder=3)
