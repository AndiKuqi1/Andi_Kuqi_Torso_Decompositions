"""Tab 2 — the real ESA graphs: pick a graph and an algorithm, press Start, watch the result.

The algorithm runs in a background thread (so the window does not freeze); every 0.4 s the tab reads the
meter and redraws. The lower bound ("nobody can do better than this") is computed in the background too.
"""

from __future__ import annotations

import random
import threading
import time
import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from algorithms import ALGORITHMS
from gui import theme
from run import score
from torso.bounds import lower_bound
from torso.graph import GRAPH_FILES
from torso.problem import load_problem
from vsi.measure import Meter

GRAPH_LABELS = {"small-graph": "I vogël (easy.gr)", "medium-graph": "I mesëm (medium.gr)",
                "large-graph": "I madh (hard.gr)"}

ALGO_TEXT = {
    "random_search": ("Rastësisht (pa strategji)",
                      "Provon radhë krejt të rastit. Shërben vetëm për krahasim: tregon pse duhet një strategji."),
    "min_degree": ("Greedy: më pak të njohur",
                   "Çdo hap largon mysafirin që ka më pak të njohur në festë. Një radhë e vetme, shumë e shpejtë."),
    "weighted_greedy": ("Greedy i peshuar (varianti ynë)",
                        "Si greedy, por i mban më gjatë ata që në fillim kishin shumë të njohur. Provon shumë "
                        "variante deri sa mbaron koha dhe mban më të mirat."),
}


class LiveMeter(Meter):
    """A Meter the GUI can read while the algorithm runs, and stop."""

    def __init__(self):
        super().__init__()
        self.stop = False
        self.front: list[tuple[int, int]] = []


class RunTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.problems = {}                 # graph id -> TorsoProblem (loaded once)
        self.bounds = {}                   # graph id -> lower bound (computed once, in the background)
        self.meter = None
        self.worker = None
        self.result = None
        self._build()
        self._graph_changed()

    # ------------------------------------------------------------------ layout
    def _build(self):
        side = ttk.Frame(self, width=360)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        box = theme.card(side, fill="x")
        ttk.Label(box, text="1. Grafi", style="Title.TLabel").pack(anchor="w")
        self.graph_var = tk.StringVar(value="small-graph")
        for pid, label in GRAPH_LABELS.items():
            ttk.Radiobutton(box, text=label, value=pid, variable=self.graph_var, style="Card.TRadiobutton",
                            command=self._graph_changed).pack(anchor="w")
        self.graph_info = ttk.Label(box, style="CardMuted.TLabel")
        self.graph_info.pack(anchor="w", pady=(4, 0))

        box = theme.card(side, fill="x", pady=(10, 0))
        ttk.Label(box, text="2. Algoritmi", style="Title.TLabel").pack(anchor="w")
        self.algo_var = tk.StringVar(value="min_degree")
        for key, (label, _) in ALGO_TEXT.items():
            ttk.Radiobutton(box, text=label, value=key, variable=self.algo_var, style="Card.TRadiobutton",
                            command=self._algo_changed).pack(anchor="w")
        self.algo_desc = ttk.Label(box, style="CardMuted.TLabel", wraplength=330, justify="left")
        self.algo_desc.pack(anchor="w", pady=(4, 0))
        row = ttk.Frame(box, style="Inner.TFrame")
        row.pack(fill="x", pady=(8, 0))
        self.start_btn = ttk.Button(row, text="▶ Fillo", style="Accent.TButton", command=self.start)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(row, text="■ Ndalo", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=6)
        ttk.Label(row, text="sekonda:", style="Card.TLabel").pack(side="left", padx=(6, 2))
        self.budget = tk.IntVar(value=10)
        ttk.Spinbox(row, from_=1, to=600, textvariable=self.budget, width=5).pack(side="left")
        self.progress = ttk.Progressbar(box, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(8, 0))

        box = theme.card(side, fill="x", pady=(10, 0))
        ttk.Label(box, text="3. Rezultati", style="Title.TLabel").pack(anchor="w")
        grid = ttk.Frame(box, style="Inner.TFrame")
        grid.pack(fill="x", pady=(4, 0))
        grid.columnconfigure(1, weight=1)
        self.stats = {}
        rows = (("width", "Gjerësia për gjithë grafin"), ("bound", "Askush s'bën më mirë se"),
                ("hv", "Cilësia (hipervëllimi)"), ("orders", "Radhë të provuara"))
        for i, (key, label) in enumerate(rows):
            ttk.Label(grid, text=label, style="CardMuted.TLabel").grid(row=i, column=0, sticky="w", pady=1)
            self.stats[key] = ttk.Label(grid, text="–", style="Card.TLabel", font=(theme.FONT, 11, "bold"))
            self.stats[key].grid(row=i, column=1, sticky="e", pady=1)
        self.message = ttk.Label(side, style="Muted.TLabel", wraplength=340, justify="left",
                                 font=(theme.FONT, 11))
        self.message.pack(anchor="w", pady=(8, 0))

        right = theme.card(self, side="left", fill="both", expand=True, padx=(12, 0))
        self.fig = Figure(figsize=(8, 6), dpi=100, facecolor=theme.PANEL)
        self.ax = self.fig.add_subplot(1, 1, 1)
        self.fig.subplots_adjust(left=0.09, right=0.97, top=0.9, bottom=0.11)
        self.plot = FigureCanvasTkAgg(self.fig, master=right)
        self.plot.get_tk_widget().pack(fill="both", expand=True)
        self._algo_changed()

    # ------------------------------------------------------------------ graph + lower bound
    def _problem(self, pid):
        if pid not in self.problems:
            if not GRAPH_FILES[pid].exists():
                raise FileNotFoundError("Grafi mungon: ekzekuto `python tasks.py data`.")
            self.problems[pid] = load_problem(pid)
        return self.problems[pid]

    def _graph_changed(self):
        pid = self.graph_var.get()
        try:
            p = self._problem(pid)
        except FileNotFoundError as exc:
            self.graph_info.configure(text=str(exc))
            return
        self.graph_info.configure(text=f"{p.n} kulme (mysafirë) · {p.m} skaje (njohje)")
        for key in ("width", "hv", "orders"):
            self.stats[key].configure(text="–")
        self.message.configure(text="")
        self._draw([])
        if pid in self.bounds:
            self.stats["bound"].configure(text=str(self.bounds[pid]))
        else:                                             # compute it once, without freezing the window
            self.stats["bound"].configure(text="duke llogaritur …")
            threading.Thread(target=lambda: self.bounds.setdefault(pid, lower_bound(p.adj)), daemon=True).start()
            self.after(300, self._wait_bound, pid)

    def _wait_bound(self, pid):
        if pid not in self.bounds:
            self.after(300, self._wait_bound, pid)
        elif pid == self.graph_var.get():
            self.stats["bound"].configure(text=str(self.bounds[pid]))

    def _algo_changed(self):
        self.algo_desc.configure(text=ALGO_TEXT[self.algo_var.get()][1])

    # ------------------------------------------------------------------ running
    def start(self):
        pid, name = self.graph_var.get(), self.algo_var.get()
        problem = self._problem(pid)
        self.meter = LiveMeter()
        self.result, self.error = None, None
        self.budget_s = float(self.budget.get())
        self.started = time.perf_counter()
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.message.configure(text="Po punon …", foreground=theme.MUTED)

        def work():
            try:
                vectors = ALGORITHMS[name](problem, self.budget_s, self.meter, random.Random(0))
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
        widths = [w for w, t in m.front if t == 0]
        if widths:
            self.stats["width"].configure(text=str(min(widths)))
        self._draw(list(m.front))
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
            return
        pid, name, vectors = self.result
        row = score(pid, self._problem(pid), {"algorithm": name, "vectors": vectors})   # re-scores + saves
        self.stats["hv"].configure(text=f"{row['hypervolume_pct']:.2f} %")
        self._draw(row["_front"])
        width = row["width_full_graph"]
        if width is None:
            self.stats["width"].configure(text="asnjë")
            self.message.configure(foreground=theme.FILL_EDGE, text=(
                "Asnjë radhë e rastit nuk mbeti nën kufirin 500 → asnjë zgjidhje e vlefshme. "
                "Prandaj na duhet një strategji si greedy."))
            return
        self.stats["width"].configure(text=str(width))
        bound = self.bounds.get(pid)
        if bound == width:
            text, colour = (f"✔ Gjetëm gjerësinë {width}, dhe askush nuk mund të bëjë më mirë se {bound}. "
                            "Pra kjo është zgjidhja OPTIMALE për gjithë grafin."), theme.TORSO
        elif bound is not None:
            text, colour = (f"Gjetëm gjerësinë {width}. Më e mira e mundshme është diku mes {bound} dhe "
                            f"{width}."), theme.TEXT
        else:
            text, colour = f"Gjetëm gjerësinë {width}.", theme.TEXT
        self.message.configure(text=text + f"\nU ruajt: results/submission_{pid}_{name}.json", foreground=colour)

    # ------------------------------------------------------------------ plot
    def _draw(self, front):
        pid = self.graph_var.get()
        n = self.problems[pid].n if pid in self.problems else 1
        ax = self.ax
        ax.clear()
        if front:
            self.staircase(ax, front, n, theme.SERIES[0], ALGO_TEXT[self.algo_var.get()][0], alpha=1)
        ax.set_title("Sa më shumë kulme numërojmë (djathtas), aq më e madhe del gjerësia", fontsize=11)
        self.label_front_axes(ax)
        self.plot.draw_idle()

    @staticmethod
    def label_front_axes(ax):
        # log scale: most trade-offs are small torsos, the full graph (t = 0) is far to the right
        ax.set_xscale("log")
        ax.set_xlabel("sa kulme numërohen (madhësia e torsos n − t, shkallë log)")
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
