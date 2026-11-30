"""Tab 2 — the real ESA graphs: pick a graph and an algorithm, press Start, watch it work.

The algorithm runs in a background thread (the window does not freeze). ~30 times per second `_loop` reads
the meter, moves the numbers smoothly towards their new values and redraws the bar chart:
    one bar = one vertex in the order of elimination, its height = its out-degree ("number");
    the green line t can be dragged: vertices left of it are "free", the rest is the torso;
    width = the highest bar right of t.
The lower bound ("nobody can do better") is computed in the background as soon as a graph is chosen.
At the bottom: the widths found by each algorithm in this session (comparison) and a button that scores the
saved solutions again with ESA's own program (official check).
"""

from __future__ import annotations

import math
import random
import threading
import time
import tkinter as tk
from tkinter import ttk

from algorithms import ALGORITHMS
from gui import theme
from gui.theme import ease, mix
from run import score
from torso.bounds import lower_bound
from torso.graph import GRAPH_FILES
from torso.problem import load_problem
from vsi.measure import Meter

GRAPH_LABELS = {"small-graph": "I vogël", "medium-graph": "I mesëm", "large-graph": "I madh"}

ALGO_TEXT = {   # key: (button text, one-line explanation, seconds to run)
    "min_degree": ("Greedy", "Çdo hap largon kulmin me më pak fqinj. Një radhë e vetme, shumë e shpejtë.", 10),
    "weighted_greedy": ("Greedy i peshuar (yni)", "Si greedy, por i mban më gjatë kulmet që në fillim kishin "
                        "shumë fqinj. Provon shumë variante për 10 sekonda.", 10),
    "random_search": ("Rastësisht", "Radhë krejt të rastit, për krahasim: tregon pse na duhet një strategji.", 5),
}
CANVAS_BG = "#0f1626"


class LiveMeter(Meter):
    """A Meter the GUI can read while the algorithm runs, and stop."""

    def __init__(self):
        super().__init__()
        self.stop = False
        self.front: list[tuple[int, int]] = []
        self.best_degrees: list[int] = []


class BarView(tk.Canvas):
    """Out-degree of every position as a bar; draggable threshold t; animated when the data changes."""
    LEFT, RIGHT, TOP, BOTTOM, BAR = 56, 24, 46, 40, 3

    def __init__(self, master):
        super().__init__(master, bg=CANVAS_BG, highlightthickness=0)
        self.degrees: list[int] = []
        self.bound = None
        self.t = 0
        self.cols, self.old_cols = [], []
        self.changed_at = 0.0
        self.first = True
        self.waiting = False                  # algorithm running but nothing valid yet -> waiting wave
        self.bind("<Button-1>", self._drag)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<Configure>", lambda e: self._columns())

    def set_degrees(self, degrees):
        if degrees == self.degrees:
            return
        self.old_cols = self.cols if self.degrees else []
        self.degrees = list(degrees)
        self.t = min(self.t, max(len(degrees) - 1, 0))
        self.first = not self.old_cols
        self.changed_at = time.perf_counter()
        self._columns()

    def clear(self):
        self.degrees, self.cols, self.old_cols, self.t = [], [], [], 0

    def _columns(self):
        """One value per bar on screen: the largest out-degree of the vertices that fall into that bar."""
        n = len(self.degrees)
        count = max(1, (self.winfo_width() - self.LEFT - self.RIGHT) // self.BAR)
        self.cols = [max(self.degrees[c * n // count: max(c * n // count + 1, (c + 1) * n // count)])
                     for c in range(count)] if n else []

    def _drag(self, event):
        if self.degrees:
            plot_w = self.winfo_width() - self.LEFT - self.RIGHT
            frac = (event.x - self.LEFT) / max(plot_w, 1)
            self.t = max(0, min(len(self.degrees) - 1, int(frac * len(self.degrees))))

    def draw(self, now):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 100 or h < 100:
            return
        x0, x1, y0, y1 = self.LEFT, w - self.RIGHT, self.TOP, h - self.BOTTOM
        if not self.cols:                                           # idle / waiting: a calm wave
            colour = theme.ACCENT if self.waiting else theme.BORDER
            for i, x in enumerate(range(x0, x1, self.BAR * 2)):
                v = 0.5 + 0.5 * math.sin(now * 2.2 + i * 0.12)
                self.create_line(x, y1, x, y1 - (y1 - y0) * (0.08 + 0.25 * v), fill=mix(CANVAS_BG, colour, 0.5),
                                 width=self.BAR)
            self.create_text(w / 2, y0 + 30, fill=theme.MUTED, font=(theme.FONT, 13),
                             text="Po kërkon …" if self.waiting else "Zgjidh grafin dhe algoritmin, pastaj ▶ Fillo")
            return

        n = len(self.degrees)
        top = max(max(self.degrees), self.bound or 0) * 1.15 or 1
        ypix = lambda v: y1 - (y1 - y0) * v / top                    # noqa: E731  (value -> pixel)
        xt = x0 + (x1 - x0) * self.t / n
        self.create_rectangle(xt, y0 - 10, x1, y1, fill=mix(CANVAS_BG, theme.TORSO, 0.07), outline="")
        for v in (0, top / 2, top / 1.15):                           # a few y-axis labels
            self.create_text(x0 - 8, ypix(v), anchor="e", text=str(int(v)), fill=theme.MUTED, font=(theme.FONT, 9))
            self.create_line(x0, ypix(v), x1, ypix(v), fill=theme.BORDER, dash=(2, 4))

        since = now - self.changed_at
        reveal = ease(since / 3.0) if self.first else 1.0            # first time: bars sweep in from the left
        morph = ease(since / 1.0) if not self.first and len(self.old_cols) == len(self.cols) else 1.0
        shown = int(len(self.cols) * reveal)
        for c in range(shown):
            v = self.cols[c] if morph >= 1 else self.old_cols[c] + (self.cols[c] - self.old_cols[c]) * morph
            x = x0 + c * self.BAR + 1
            in_torso = x >= xt
            colour = mix(theme.ACCENT, theme.FILL_EDGE, v / top) if in_torso else mix(CANVAS_BG, theme.MUTED, 0.35)
            self.create_line(x, y1, x, ypix(v), fill=colour, width=self.BAR - 1)

        if reveal >= 1:
            width = max(self.degrees[self.t:])
            self.create_line(x0, ypix(width), x1, ypix(width), fill=theme.TORSO, width=2, dash=(8, 4))
            self.create_text(x1 - 4, ypix(width) - 4, anchor="se", fill=theme.TORSO, font=(theme.FONT, 12, "bold"),
                             text=f"gjerësia = {width}")
            if self.bound:
                self.create_line(x0, ypix(self.bound), x1, ypix(self.bound), fill=theme.CURRENT, dash=(3, 5))
                self.create_text(x0 + 6, ypix(self.bound) + 4, anchor="nw", fill=theme.CURRENT,
                                 font=(theme.FONT, 10), text=f"kufiri i poshtëm = {self.bound} (t = 0)")
        pulse = 0.6 + 0.4 * math.sin(now * 4)                         # draggable threshold
        self.create_line(xt, y0 - 10, xt, y1, fill=theme.TORSO, width=3)
        self.create_oval(xt - 8, y0 - 18, xt + 8, y0 - 2, fill=mix(CANVAS_BG, theme.TORSO, pulse), outline="")
        self.create_text(xt + 14, y0 - 10, anchor="w", fill=theme.TEXT, font=(theme.FONT, 11, "bold"),
                         text=f"t = {self.t}   (torso: {n - self.t} kulme)")
        self.create_text(x0, h - 14, anchor="w", fill=theme.MUTED, font=(theme.FONT, 10),
                         text="Një shtyllë = një kulm sipas radhës; lartësia = numri i tij (out-degree).  "
                              "Tërhiq vijën e gjelbër me maus.")


class GraphsTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.problems = {}                 # graph id -> TorsoProblem (loaded once)
        self.bounds = {}                   # graph id -> lower bound (computed once, in the background)
        self.meter = None
        self.worker = None
        self.result = None
        self.target = {}                   # stat -> value we are moving towards
        self.shown = {}                    # stat -> value on screen now (moves smoothly)
        self.flash = {}                    # stat -> time it last improved (green flash)
        self.widths = {}                   # graph id -> {algorithm: width found}, for the comparison line
        self.saved = None                  # (graph id, vectors) of the last run, for the official check
        self.checker = None                # background thread of the official check
        self._build()
        self._graph_changed()
        self._loop()

    # ------------------------------------------------------------------ layout
    def _build(self):
        side = ttk.Frame(self, width=330)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        box = theme.card(side, fill="both", expand=True)
        ttk.Label(box, text="Grafet e ESA", style="Title.TLabel", font=(theme.FONT, 20, "bold")).pack(anchor="w")
        ttk.Label(box, style="CardMuted.TLabel", wraplength=290, justify="left", font=(theme.FONT, 11),
                  text="Tre grafet e vërteta të konkursit. Zgjidh njërin dhe një algoritëm.").pack(anchor="w",
                                                                                                pady=(4, 12))
        ttk.Label(box, text="1. Grafi", style="Card.TLabel", font=(theme.FONT, 11, "bold")).pack(anchor="w")
        self.graph_var = tk.StringVar(value="small-graph")
        for pid, label in GRAPH_LABELS.items():
            ttk.Radiobutton(box, text=label, value=pid, variable=self.graph_var, style="Chip.Toolbutton",
                            command=self._graph_changed).pack(fill="x", pady=2)
        self.graph_info = ttk.Label(box, style="CardMuted.TLabel")
        self.graph_info.pack(anchor="w", pady=(2, 12))

        ttk.Label(box, text="2. Algoritmi", style="Card.TLabel", font=(theme.FONT, 11, "bold")).pack(anchor="w")
        self.algo_var = tk.StringVar(value="min_degree")
        for key, (label, _, _) in ALGO_TEXT.items():
            ttk.Radiobutton(box, text=label, value=key, variable=self.algo_var, style="Chip.Toolbutton",
                            command=self._algo_changed).pack(fill="x", pady=2)
        self.algo_desc = ttk.Label(box, style="CardMuted.TLabel", wraplength=290, justify="left")
        self.algo_desc.pack(anchor="w", pady=(2, 14))

        self.start_btn = ttk.Button(box, text="▶  Fillo", style="Accent.TButton", command=self._start_or_stop)
        self.start_btn.pack(fill="x")
        self.progress = ttk.Progressbar(box, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(8, 0))
        self.message = ttk.Label(box, style="Card.TLabel", wraplength=290, justify="left", font=(theme.FONT, 11))
        self.message.pack(anchor="w", pady=(10, 0))

        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))
        stats = ttk.Frame(right)
        stats.pack(fill="x")
        self.stat_labels = {}
        for i, (key, title) in enumerate((("width", "GJERËSIA (t = 0)"), ("bound", "S'BËHET MË MIRË SE"),
                                          ("orders", "RADHË TË PROVUARA"), ("hv", "CILËSIA (HIPERVËLLIMI)"))):
            card = theme.card(stats, side="left", fill="x", expand=True, padx=(0 if i == 0 else 10, 0))
            ttk.Label(card, text=title, style="CardMuted.TLabel", font=(theme.FONT, 9, "bold")).pack(anchor="w")
            self.stat_labels[key] = ttk.Label(card, text="–", style="Card.TLabel", font=(theme.FONT, 24, "bold"))
            self.stat_labels[key].pack(anchor="w")
        bottom = theme.card(right, side="bottom", fill="x", pady=(12, 0))    # comparison + official check
        self.check_btn = ttk.Button(bottom, text="✔  Kontrollo me programin zyrtar të ESA", state="disabled",
                                    command=self._official_check)
        self.check_btn.pack(side="right")
        self.compare = ttk.Label(bottom, style="Card.TLabel", font=(theme.FONT, 11), justify="left",
                                 text="Krahasimi: nis algoritme të ndryshme në të njëjtin graf.")
        self.compare.pack(side="left", fill="x")
        self.bars = BarView(right)
        self.bars.pack(fill="both", expand=True, pady=(12, 0))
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
        self.graph_info.configure(text=f"{p.n} kulme · {p.m} skaje")
        self.bars.clear()
        self.message.configure(text="")
        for key in ("width", "orders", "hv"):
            self._set(key, "–")
        self._show_comparison()
        self.check_btn.configure(state="normal" if self.saved and self.saved[0] == pid else "disabled",
                                 text="✔  Kontrollo me programin zyrtar të ESA")
        if pid in self.bounds:
            self._set("bound", self.bounds[pid])
        else:                                             # compute it once, without freezing the window
            self._set("bound", "…")
            threading.Thread(target=lambda: self.bounds.setdefault(pid, lower_bound(p.adj)), daemon=True).start()
        self.bars.bound = self.bounds.get(pid)

    def _algo_changed(self):
        self.algo_desc.configure(text=ALGO_TEXT[self.algo_var.get()][1])

    def _set(self, key, value):
        """Set the target of a stat; numbers then move there smoothly in `_loop`."""
        old = self.target.get(key)
        if isinstance(value, (int, float)) and isinstance(old, (int, float)) and key == "width" and value < old:
            self.flash[key] = time.perf_counter()        # width improved: flash green
        self.target[key] = value
        if not isinstance(value, (int, float)) or not isinstance(self.shown.get(key), (int, float)):
            self.shown[key] = value

    # ------------------------------------------------------------------ running
    def _start_or_stop(self):
        if self.worker and self.worker.is_alive():
            self.meter.stop = True
            return
        pid, name = self.graph_var.get(), self.algo_var.get()
        problem = self._problem(pid)
        self.meter = LiveMeter()
        self.result, self.error = None, None
        self.budget_s = ALGO_TEXT[name][2]
        self.started = time.perf_counter()
        self.start_btn.configure(text="■  Ndalo")
        self.message.configure(text="Po punon …", foreground=theme.MUTED)
        self.bars.clear()
        self.bars.waiting = True
        for key in ("width", "orders", "hv"):
            self._set(key, "–")

        def work():
            try:
                vectors = ALGORITHMS[name](problem, self.budget_s, self.meter, random.Random(0))
                self.result = (pid, name, vectors)
            except Exception as exc:                      # shown in the window instead of lost
                self.error = exc

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def _loop(self):
        if self.winfo_ismapped():
            now = time.perf_counter()
            pid = self.graph_var.get()
            if pid in self.bounds and self.target.get("bound") == "…":
                self._set("bound", self.bounds[pid])
                self.bars.bound = self.bounds[pid]
            if self.worker is not None:
                self._read_meter(now)
            self._animate_stats(now)
            self.bars.draw(now)
        self.after(33, self._loop)

    def _read_meter(self, now):
        m = self.meter
        self.progress["value"] = min(100, 100 * (now - self.started) / self.budget_s)
        self._set("orders", m.evaluated)
        if m.history:
            self._set("hv", m.history[-1][2])
        widths = [w for w, t in m.front if t == 0]
        if widths:
            self._set("width", min(widths))
        if m.best_degrees:
            self.bars.waiting = False
            self.bars.set_degrees(m.best_degrees)
        if not self.worker.is_alive():
            self.worker = None
            self._finished()

    def _animate_stats(self, now):
        for key, label in self.stat_labels.items():
            target, shown = self.target.get(key, "–"), self.shown.get(key, "–")
            if isinstance(target, (int, float)) and isinstance(shown, (int, float)):
                shown += (target - shown) * 0.08              # move 8 % of the way each frame: smooth count
                if abs(target - shown) < 0.01:
                    shown = target
                self.shown[key] = shown
                text = f"{shown:.2f} %" if key == "hv" else f"{round(shown):,}".replace(",", " ")
            else:
                text = str(target)
            colour = mix(theme.TORSO, theme.TEXT, (now - self.flash.get(key, -9)) / 1.0)
            label.configure(text=text, foreground=colour)

    def _finished(self):
        self.start_btn.configure(text="▶  Fillo")
        self.progress["value"] = 100
        self.bars.waiting = False
        if self.error:
            self.message.configure(text=f"⚠ Gabim: {self.error}", foreground=theme.FILL_EDGE)
            return
        pid, name, vectors = self.result
        row = score(pid, self._problem(pid), {"algorithm": name, "vectors": vectors})   # re-scores + saves
        self._set("hv", row["hypervolume_pct"])
        width = row["width_full_graph"]
        self.widths.setdefault(pid, {})[name] = width
        self._show_comparison()
        self.saved = (pid, vectors) if vectors else None
        self.check_btn.configure(state="normal" if vectors else "disabled",
                                 text="✔  Kontrollo me programin zyrtar të ESA")
        if width is None:
            self._set("width", "asnjë")
            self.message.configure(foreground=theme.FILL_EDGE, text=(
                "Asnjë radhë e rastit nuk mbeti nën kufirin 500 → asnjë zgjidhje e vlefshme. "
                "Prandaj na duhet një strategji si greedy."))
            return
        self._set("width", width)
        bound = self.bounds.get(pid)
        if bound == width:
            text, colour = (f"✔ Gjerësia {width} = kufiri i poshtëm {bound}. Askush nuk mund të bëjë më mirë: "
                            "kjo zgjidhje është OPTIMALE."), theme.TORSO
        elif bound is not None:
            text, colour = f"Gjetëm gjerësinë {width}. Më e mira e mundshme është diku mes {bound} dhe {width}.", \
                theme.TEXT
        else:
            text, colour = f"Gjetëm gjerësinë {width}.", theme.TEXT
        self.message.configure(text=text, foreground=colour)

    # ------------------------------------------------------------------ comparison + official check
    def _show_comparison(self):
        found = self.widths.get(self.graph_var.get(), {})
        if not found:
            self.compare.configure(text="Krahasimi: nis algoritme të ndryshme në të njëjtin graf.")
            return
        parts = [f"{ALGO_TEXT[a][0]} → {w if w is not None else 'asnjë'}" for a, w in found.items()]
        self.compare.configure(text="Gjerësia e gjetur:   " + "    ·    ".join(parts))

    def _official_check(self):
        """Score the last saved solutions again with ESA's own program (in the background: it is slow)."""
        pid, vectors = self.saved
        self.check_btn.configure(state="disabled", text="Duke kontrolluar …")
        self.check_done = 0
        self.check_result = None

        def work():
            from torso import official
            try:
                udp = official.load_udp(pid)
                same = 0
                for x in vectors:
                    same += [int(v) for v in udp.fitness(x)] == self.problems[pid].fitness(x)
                    self.check_done += 1
                self.check_result = f"✔ ESA: {same}/{len(vectors)} zgjidhje japin saktësisht të njëjtat vlera" \
                    if same == len(vectors) else f"✘ ESA: vetëm {same}/{len(vectors)} përputhen"
            except BaseException as exc:                  # e.g. the official files were not downloaded
                self.check_result = f"⚠ S'u ngarkua programi zyrtar: {exc}"

        self.checker = threading.Thread(target=work, daemon=True)
        self.checker.start()
        self.after(300, self._wait_check, len(vectors))

    def _wait_check(self, total):
        if self.check_result is None:
            self.check_btn.configure(text=f"Duke kontrolluar … {self.check_done}/{total}")
            self.after(300, self._wait_check, total)
        else:
            self.check_btn.configure(text=self.check_result, state="normal")
