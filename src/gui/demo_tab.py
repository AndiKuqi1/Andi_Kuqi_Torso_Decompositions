"""Tab 1 — "How it works": the elimination game, step by step, on a small graph."""

from __future__ import annotations

import math
import random
import tkinter as tk
from tkinter import ttk

from algorithms.greedy import greedy_order
from gui import theme
from gui.demo_model import (EXAMPLE_ORDER, EXAMPLE_T, example_graph, grid_graph, parse_order, play,
                            random_demo_graph)

GRAPHS = {
    "Shembulli zyrtar ESA (10 kulme)": example_graph,
    "Graf i rastësishëm (12 kulme)": lambda: random_demo_graph(12, seed=random.randrange(10**6)),
    "Rrjetë 3 × 4 (12 kulme)": grid_graph,
}
ORDERS = ["Rendi i shembullit zyrtar", "Min-degree (greedy)", "Weighted greedy (α = 1)",
          "Rend i rastësishëm", "Rend me dorë"]
VIEWS = ["Rendi (vijë)", "Grafi (rreth)"]


class DemoTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.adj = example_graph()
        self.game = play(self.adj, EXAMPLE_ORDER)
        self.k = 0                         # how many vertices are eliminated in the picture
        self.playing = False
        self._build()
        self._load_order()

    # ------------------------------------------------------------------ layout
    def _build(self):
        left = theme.card(self, side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(left, bg=theme.PANEL, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self._legend(left)
        bottom = ttk.Frame(left, style="Inner.TFrame")       # explanation (left) + step table (right)
        bottom.pack(fill="x", pady=(8, 0))
        cols = ("pos", "v", "out", "d", "torso")
        self.table = ttk.Treeview(bottom, columns=cols, show="headings", height=6)
        for c, title, w in zip(cols, ("Poz.", "Kulmi", "Fqinjët pasues", "Out-deg.", "Torso"),
                               (40, 50, 140, 65, 50)):
            self.table.heading(c, text=title)
            self.table.column(c, width=w, anchor="center", stretch=False)
        self.table.tag_configure("current", background="#fde7cc")
        self.table.tag_configure("torso", foreground=theme.TORSO)
        self.table.tag_configure("width", font=(theme.FONT, 10, "bold"))
        self.table.pack(side="right")
        self.explain = ttk.Label(bottom, style="Card.TLabel", wraplength=420, justify="left",
                                 font=(theme.FONT, 11))
        self.explain.pack(side="left", fill="both", expand=True, padx=(0, 12))
        self.explain.bind("<Configure>", lambda e: self.explain.configure(wraplength=max(200, e.width - 10)))

        side = ttk.Frame(self, width=360)
        side.pack(side="right", fill="y", padx=(12, 0))
        side.pack_propagate(False)

        box = theme.card(side, fill="x")
        ttk.Label(box, text="1. Grafi", style="Title.TLabel").pack(anchor="w")
        self.graph_var = tk.StringVar(value=list(GRAPHS)[0])
        cb = ttk.Combobox(box, textvariable=self.graph_var, values=list(GRAPHS), state="readonly")
        cb.pack(fill="x", pady=(4, 6))
        cb.bind("<<ComboboxSelected>>", lambda e: self._new_graph())

        ttk.Label(box, text="2. Rendi i eliminimit", style="Title.TLabel").pack(anchor="w")
        self.order_var = tk.StringVar(value=ORDERS[0])
        cb = ttk.Combobox(box, textvariable=self.order_var, values=ORDERS, state="readonly")
        cb.pack(fill="x", pady=(4, 4))
        cb.bind("<<ComboboxSelected>>", lambda e: self._load_order())
        row = ttk.Frame(box, style="Inner.TFrame")
        row.pack(fill="x")
        self.order_entry = ttk.Entry(row)
        self.order_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Apliko", command=self._manual_order).pack(side="left", padx=(4, 0))

        ttk.Label(box, text="3. Pragu t  (torso = pozitat t … n−1)", style="Title.TLabel").pack(anchor="w",
                                                                                              pady=(8, 0))
        self.t_var = tk.IntVar(value=EXAMPLE_T)
        self.t_scale = tk.Scale(box, from_=0, to=9, orient="horizontal", variable=self.t_var,
                                command=lambda v: self._refresh(), bg=theme.PANEL, highlightthickness=0,
                                troughcolor=theme.BORDER, activebackground=theme.ACCENT)
        self.t_scale.pack(fill="x")

        ttk.Label(box, text="Pamja", style="Title.TLabel").pack(anchor="w", pady=(4, 0))
        self.view_var = tk.StringVar(value=VIEWS[0])
        views = ttk.Frame(box, style="Inner.TFrame")
        views.pack(fill="x")
        for v in VIEWS:
            ttk.Radiobutton(views, text=v, value=v, variable=self.view_var, style="Card.TRadiobutton",
                            command=self.draw).pack(side="left", padx=(0, 10))

        nav = theme.card(side, fill="x", pady=(10, 0))
        buttons = ttk.Frame(nav, style="Inner.TFrame")
        buttons.pack()
        for text, cmd in (("⏮", lambda: self.goto(0)), ("◀", lambda: self.goto(self.k - 1)),
                          ("▶", lambda: self.goto(self.k + 1)), ("⏭", lambda: self.goto(self.game.n))):
            ttk.Button(buttons, text=text, width=4, command=cmd).pack(side="left", padx=2)
        self.play_btn = ttk.Button(buttons, text="▶ Luaj", style="Accent.TButton", command=self.toggle_play)
        self.play_btn.pack(side="left", padx=(8, 0))
        self.step_label = ttk.Label(nav, style="CardMuted.TLabel")
        self.step_label.pack(pady=(6, 0))

        res = theme.card(side, fill="x", pady=(10, 0))
        ttk.Label(res, text="Rezultati", style="Title.TLabel").pack(anchor="w")
        self.result_big = ttk.Label(res, style="Big.TLabel")
        self.result_big.pack(anchor="w")
        self.result = ttk.Label(res, style="Card.TLabel", wraplength=330, justify="left")
        self.result.pack(anchor="w")

        self.bind_all("<Right>", lambda e: self._arrow(e, +1))
        self.bind_all("<Left>", lambda e: self._arrow(e, -1))

    def _arrow(self, event, delta):
        """Arrow keys step through the demo, but only on this tab and not while typing in a text field."""
        if self.winfo_ismapped() and not isinstance(event.widget, (tk.Entry, ttk.Entry, ttk.Combobox)):
            self.goto(self.k + delta)

    def _legend(self, parent):
        bar = ttk.Frame(parent, style="Inner.TFrame", padding=(0, 6, 0, 0))
        bar.pack(fill="x")
        items = [(theme.CURRENT, "kulmi që eliminohet"), (theme.NEIGHBOUR, "fqinjët pasues (out-neighbours)"),
                 (theme.FILL_EDGE, "skaj fill"), (theme.TORSO, "torso"), (theme.VERTEX_DONE, "i eliminuar")]
        for colour, text in items:
            c = tk.Canvas(bar, width=14, height=14, bg=theme.PANEL, highlightthickness=0)
            c.create_oval(2, 2, 12, 12, fill=colour, outline=colour)
            c.pack(side="left")
            ttk.Label(bar, text=text, style="CardMuted.TLabel").pack(side="left", padx=(3, 14))

    # ------------------------------------------------------------------ actions
    def _new_graph(self):
        self.adj = GRAPHS[self.graph_var.get()]()
        if self.graph_var.get() != list(GRAPHS)[0] and self.order_var.get() == ORDERS[0]:
            self.order_var.set(ORDERS[1])
        self.t_scale.configure(to=len(self.adj) - 1)
        self.t_var.set(len(self.adj) // 2)
        self._load_order()

    def _load_order(self):
        n = len(self.adj)
        choice = self.order_var.get()
        if choice == ORDERS[0]:
            if self.graph_var.get() != list(GRAPHS)[0]:
                self.order_var.set(ORDERS[1])
                return self._load_order()
            order = EXAMPLE_ORDER
            self.t_var.set(EXAMPLE_T)
        elif choice == ORDERS[1]:
            order, _ = greedy_order(self.adj, 0.0, cap=None)
        elif choice == ORDERS[2]:
            order, _ = greedy_order(self.adj, 1.0, random.Random(0), cap=None)
        elif choice == ORDERS[3]:
            order = random.sample(range(n), n)
        else:
            self.order_entry.focus_set()
            return
        self._set_order(order)

    def _manual_order(self):
        try:
            order = parse_order(self.order_entry.get(), len(self.adj))
        except ValueError as exc:
            self.explain.configure(text=f"⚠ {exc}", foreground=theme.FILL_EDGE)
            return
        self.order_var.set(ORDERS[4])
        self._set_order(order)

    def _set_order(self, order):
        self.game = play(self.adj, order)
        self.order_entry.delete(0, "end")
        self.order_entry.insert(0, " ".join(map(str, order)))
        self.goto(0)

    def goto(self, k):
        self.k = max(0, min(self.game.n, k))
        self._refresh()

    def toggle_play(self):
        self.playing = not self.playing
        self.play_btn.configure(text="⏸ Ndalo" if self.playing else "▶ Luaj")
        if self.playing:
            if self.k >= self.game.n:
                self.goto(0)
            self._tick()

    def _tick(self):
        if not self.playing:
            return
        if self.k >= self.game.n:
            self.toggle_play()
            return
        self.goto(self.k + 1)
        self.after(1100, self._tick)

    # ------------------------------------------------------------------ text + table
    def _refresh(self):
        g, k, t = self.game, self.k, self.t_var.get()
        self.step_label.configure(text=f"Hapi {k} nga {g.n}   (shigjetat ← → në tastierë)")
        width = g.width(t)
        self.result_big.configure(text=f"madhësia {g.n - t}  ·  gjerësia {width}")
        self.result.configure(text=f"Torso = {g.torso(t)}\nVektori x = {g.order + [t]}\n"
                                   f"Vlerësimi zyrtar: [gjerësia, t] = [{width}, {t}]")
        self.explain.configure(text=self._explanation(), foreground=theme.TEXT)
        self.table.delete(*self.table.get_children())
        for s in g.steps:
            done = s.position < k
            tags = []
            if s.position == k - 1:
                tags.append("current")
            if s.position >= t:
                tags.append("torso")
                if done and s.degree == width and width > 0:
                    tags.append("width")
            self.table.insert("", "end", tags=tags, values=(
                s.position, s.vertex, ", ".join(map(str, s.out_neighbours)) if done else "…",
                s.degree if done else "…", "✔" if s.position >= t else ""))
        self.draw()

    def _explanation(self) -> str:
        g, k, t = self.game, self.k, self.t_var.get()
        if k == 0:
            return ("Fillimi: grafi origjinal. Rendi i eliminimit orienton çdo skaj nga kulmi i hershëm te "
                    "kulmi i vonë. Shtyp ▶ për të eliminuar kulmin e parë.")
        s = g.steps[k - 1]
        text = (f"Hapi {k}: eliminojmë kulmin {s.vertex}. Fqinjët e tij që ende s'janë eliminuar: "
                f"{{{', '.join(map(str, s.out_neighbours))}}}  →  out-degree = {s.degree}. ")
        if s.fill:
            text += ("Ata duhet të bëhen klikë, prandaj shtojmë skajet fill: "
                     + ", ".join(f"{a}–{b}" for a, b in s.fill) + " (të kuqe). ")
        else:
            text += "Ata janë tashmë të lidhur mes vete (ose janë ≤ 1), prandaj nuk shtohet asnjë skaj. "
        text += ("Ky kulm ËSHTË në torso, pra out-degree i tij numërohet në gjerësi."
                 if s.position >= t else "Ky kulm NUK është në torso (pozita < t).")
        if k == g.n:
            text += f"\n\nPërfundim: gjerësia = maksimumi i out-degree në torso = {g.width(t)}."
        return text

    # ------------------------------------------------------------------ drawing
    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 50 or h < 50:
            return
        g, k, t = self.game, self.k, self.t_var.get()
        pos_of = {v: i for i, v in enumerate(g.order)}
        linear = self.view_var.get() == VIEWS[0]
        xy = self._linear_xy(w, h) if linear else self._circle_xy(w, h)
        r = max(12, min(20, int(min(w, h) / (2.2 * max(g.n, 8)) * 2)))

        if linear:                                         # torso area + threshold line
            x0 = (xy[g.order[t - 1]][0] + xy[g.order[t]][0]) / 2 if t > 0 else 20
            c.create_rectangle(x0, 20, w - 10, h - 20, fill="#e9f6ee", outline="")
            c.create_line(x0, 20, x0, h - 20, dash=(6, 4), fill=theme.TORSO, width=2)
            c.create_text(x0 + 8, 30, anchor="nw", fill=theme.TORSO, font=(theme.FONT, 11, "bold"),
                          text=f"TORSO  (t = {t}, madhësia {g.n - t})")
            c.create_text(20, h - 30, anchor="sw", fill=theme.MUTED, font=(theme.FONT, 9),
                          text="rendi i eliminimit  →")

        current = g.steps[k - 1] if k > 0 else None
        new_fill = set(current.fill) if current else set()
        created = set(g.fill_until(k))
        for u, v, is_fill in g.all_edges():
            if is_fill and (min(u, v), max(u, v)) not in created:
                continue                                   # fill edge not created yet
            gone = min(pos_of[u], pos_of[v]) <= k - 1          # touches an eliminated vertex
            out_edge = current is not None and current.vertex in (u, v) and                 (v if u == current.vertex else u) in current.out_neighbours
            colour, width_px, dash = theme.EDGE, 2, ()
            if out_edge:
                colour, width_px = theme.NEIGHBOUR, 3       # the out-edges of the vertex being eliminated
            elif gone:
                colour, width_px = theme.EDGE_DONE, 1
            if is_fill:
                colour = theme.FILL_EDGE if not gone or out_edge else "#f3b3ae"
                width_px = 4 if (min(u, v), max(u, v)) in new_fill else 2
                dash = () if (min(u, v), max(u, v)) in new_fill else (5, 3)
            self._edge(xy, u, v, colour, width_px, dash, linear, h)

        for v in range(g.n):
            x, y = xy[v]
            i = pos_of[v]
            fill, outline, ow = theme.VERTEX, theme.EDGE, 2
            if i < k - 1:
                fill = theme.VERTEX_DONE
            if i >= t:
                outline, ow = theme.TORSO, 3
                if i >= k:
                    fill = "#d4f0de"
            if current and v in current.out_neighbours:
                outline, ow = theme.NEIGHBOUR, 4
            if current and v == current.vertex:
                fill, outline, ow = theme.CURRENT, theme.CURRENT, 3
            c.create_oval(x - r, y - r, x + r, y + r, fill=fill, outline=outline, width=ow)
            c.create_text(x, y, text=str(v), font=(theme.FONT, 11, "bold"),
                          fill=theme.MUTED if i < k - 1 else theme.TEXT)
            if i < k:                                       # out-degree under eliminated vertices
                c.create_text(x, y + r + 10, text=f"d={g.steps[i].degree}", font=(theme.FONT, 9),
                              fill=theme.MUTED)
            if linear:
                c.create_text(x, y + r + 26, text=f"#{i}", font=(theme.FONT, 8), fill=theme.MUTED)

    def _linear_xy(self, w, h):
        n = self.game.n
        margin = 40
        step = (w - 2 * margin) / max(n - 1, 1)
        y = h * 0.72
        return {v: (margin + i * step, y) for i, v in enumerate(self.game.order)}

    def _circle_xy(self, w, h):
        n = self.game.n
        cx, cy, rad = w / 2, h / 2, min(w, h) / 2 - 50
        return {v: (cx + rad * math.cos(2 * math.pi * v / n - math.pi / 2),
                    cy + rad * math.sin(2 * math.pi * v / n - math.pi / 2)) for v in range(n)}

    def _edge(self, xy, u, v, colour, width_px, dash, linear, h):
        (x1, y1), (x2, y2) = xy[u], xy[v]
        if linear:                                          # arcs above the line, higher for longer edges
            lift = min(abs(x2 - x1) * 0.45, h * 0.6)
            self.canvas.create_line(x1, y1, (x1 + x2) / 2, y1 - lift, x2, y2, smooth=True, fill=colour,
                                    width=width_px, dash=dash)
        else:
            self.canvas.create_line(x1, y1, x2, y2, fill=colour, width=width_px, dash=dash)
