"""Tab 1 — "How it works": the party. Guests leave one by one; whoever leaves introduces the friends
that are still at the party to each other. The picture, a plain sentence and a small table show each step.
"""

from __future__ import annotations

import math
import random
import tkinter as tk
from tkinter import ttk

from algorithms.greedy import greedy_order
from gui import theme
from gui.demo_model import (EXAMPLE_ORDER, EXAMPLE_T, PARTY_BAD_ORDER, PARTY_GOOD_ORDER, PARTY_NAMES,
                            example_graph, party_graph, play)

# Where the 5 party guests are drawn (fractions of the canvas), like the picture in the README.
PARTY_XY = [(0.2, 0.2), (0.55, 0.2), (0.2, 0.75), (0.55, 0.75), (0.88, 0.45)]

GRAPHS = ["Festa (5 mysafirë)", "Shembulli zyrtar i ESA (10 mysafirë)"]


def greedy(adj):
    order, _ = greedy_order(adj, 0.0, cap=None)        # "always the one with the fewest friends left"
    return order


def random_order(adj):
    return random.sample(range(len(adj)), len(adj))


# For each graph: the orders the user can pick (name -> function that builds the order).
ORDERS = {
    GRAPHS[0]: {"A, B, C, D, E  (radhë e mirë)": lambda adj: PARTY_GOOD_ORDER,
                "D largohet i pari  (radhë e keqe)": lambda adj: PARTY_BAD_ORDER,
                "Greedy: largohet ai me më pak të njohur": greedy,
                "Rastësisht": random_order},
    GRAPHS[1]: {"Radha e shembullit zyrtar": lambda adj: EXAMPLE_ORDER,
                "Greedy: largohet ai me më pak të njohur": greedy,
                "Rastësisht": random_order},
}


class DemoTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.k = 0                         # how many guests have left so far
        self._build()
        self._graph_changed()

    # ------------------------------------------------------------------ layout
    def _build(self):
        left = theme.card(self, side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(left, bg=theme.PANEL, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self._legend(left)
        self.explain = ttk.Label(left, style="Card.TLabel", justify="left", font=(theme.FONT, 13))
        self.explain.pack(fill="x", pady=(8, 0))
        self.explain.bind("<Configure>", lambda e: self.explain.configure(wraplength=max(200, e.width - 10)))

        side = ttk.Frame(self, width=380)
        side.pack(side="right", fill="y", padx=(12, 0))
        side.pack_propagate(False)

        box = theme.card(side, fill="x")
        ttk.Label(box, text="1. Grafi", style="Title.TLabel").pack(anchor="w")
        self.graph_var = tk.StringVar(value=GRAPHS[0])
        for g in GRAPHS:
            ttk.Radiobutton(box, text=g, value=g, variable=self.graph_var, style="Card.TRadiobutton",
                            command=self._graph_changed).pack(anchor="w")
        ttk.Label(box, text="2. Radha e largimit", style="Title.TLabel").pack(anchor="w", pady=(8, 0))
        self.order_var = tk.StringVar()
        self.order_box = ttk.Frame(box, style="Inner.TFrame")      # radio buttons, filled per graph
        self.order_box.pack(fill="x")
        self.order_label = ttk.Label(box, style="CardMuted.TLabel", wraplength=340)
        self.order_label.pack(anchor="w", pady=(2, 0))

        box = theme.card(side, fill="x", pady=(10, 0))
        row = ttk.Frame(box, style="Inner.TFrame")
        row.pack(fill="x")
        ttk.Button(row, text="▶  Hapi tjetër", style="Accent.TButton",
                   command=lambda: self.goto(self.k + 1)).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="◀", width=3, command=lambda: self.goto(self.k - 1)).pack(side="left", padx=4)
        ttk.Button(row, text="↺ Nga fillimi", command=lambda: self.goto(0)).pack(side="left")
        row = ttk.Frame(box, style="Inner.TFrame")
        row.pack(fill="x", pady=(10, 0))
        ttk.Label(row, text="Mysafirët e parë që janë \"falas\" (t):", style="Card.TLabel").pack(side="left")
        self.t_var = tk.IntVar(value=0)
        self.t_spin = ttk.Spinbox(row, from_=0, to=4, textvariable=self.t_var, width=4, command=self._refresh)
        self.t_spin.pack(side="left", padx=6)
        self.t_spin.bind("<KeyRelease>", lambda e: self._refresh())

        box = theme.card(side, fill="both", expand=True, pady=(10, 0))
        cols = (("step", "Hapi", 45), ("who", "Largohet", 70), ("friends", "Të njohurit në festë", 150),
                ("count", "Numri", 60))
        self.table = ttk.Treeview(box, columns=[c for c, _, _ in cols], show="headings", height=6)
        for key, title, w in cols:
            self.table.heading(key, text=title)
            self.table.column(key, width=w, anchor="center", stretch=key == "friends")
        self.table.tag_configure("now", background="#fde7cc")
        self.table.tag_configure("free", foreground=theme.MUTED)
        self.table.pack(fill="both", expand=True)
        self.result = ttk.Label(box, style="Big.TLabel")
        self.result.pack(anchor="w", pady=(8, 0))
        self.result_note = ttk.Label(box, style="CardMuted.TLabel", wraplength=340, justify="left")
        self.result_note.pack(anchor="w")

        self.bind_all("<Right>", lambda e: self._arrow(+1))
        self.bind_all("<Left>", lambda e: self._arrow(-1))

    def _arrow(self, delta):
        if self.winfo_ismapped():                       # arrow keys only work on this tab
            self.goto(self.k + delta)

    def _legend(self, parent):
        bar = ttk.Frame(parent, style="Inner.TFrame", padding=(0, 6, 0, 0))
        bar.pack(fill="x")
        items = [(theme.CURRENT, "po largohet"), (theme.NEIGHBOUR, "të njohurit e tij në festë"),
                 (theme.FILL_EDGE, "njohje e re (vijë e shtuar)"), (theme.TORSO, "numërohet (torso)"),
                 (theme.VERTEX_DONE, "ka ikur")]
        for colour, text in items:
            c = tk.Canvas(bar, width=14, height=14, bg=theme.PANEL, highlightthickness=0)
            c.create_oval(2, 2, 12, 12, fill=colour, outline=colour)
            c.pack(side="left")
            ttk.Label(bar, text=text, style="CardMuted.TLabel").pack(side="left", padx=(3, 14))

    # ------------------------------------------------------------------ actions
    def _graph_changed(self):
        graph = self.graph_var.get()
        self.adj = party_graph() if graph == GRAPHS[0] else example_graph()
        for w in self.order_box.winfo_children():
            w.destroy()
        for name in ORDERS[graph]:
            ttk.Radiobutton(self.order_box, text=name, value=name, variable=self.order_var,
                            style="Card.TRadiobutton", command=self._order_changed).pack(anchor="w")
        self.order_var.set(next(iter(ORDERS[graph])))
        self.t_spin.configure(to=len(self.adj) - 1)
        self.t_var.set(EXAMPLE_T if graph == GRAPHS[1] else 0)
        self._order_changed()

    def _order_changed(self):
        order = ORDERS[self.graph_var.get()][self.order_var.get()](self.adj)
        self.game = play(self.adj, order)
        self.order_label.configure(text="Radha: " + " → ".join(self.name(v) for v in order))
        self.goto(0)

    def goto(self, k):
        self.k = max(0, min(self.game.n, k))
        self._refresh()

    def name(self, v) -> str:
        return PARTY_NAMES[v] if self.graph_var.get() == GRAPHS[0] else str(v)

    def t(self) -> int:
        try:
            return max(0, min(self.game.n - 1, int(self.t_var.get())))
        except (tk.TclError, ValueError):               # the box is empty while typing
            return 0

    # ------------------------------------------------------------------ text + table
    def _refresh(self):
        g, k, t = self.game, self.k, self.t()
        self.explain.configure(text=self._sentence())
        self.table.delete(*self.table.get_children())
        for s in g.steps:
            done = s.position < k
            tags = ["now"] if s.position == k - 1 else []
            if s.position < t:
                tags.append("free")
            count = (f"{s.degree}" + ("  (falas)" if s.position < t else "")) if done else ""
            friends = ", ".join(self.name(u) for u in s.out_neighbours) or "askush"
            self.table.insert("", "end", tags=tags, values=(s.position + 1, self.name(s.vertex) if done else "",
                                                            friends if done else "", count))
        if k == g.n:
            self.result.configure(text=f"Gjerësia = {g.width(t)}")
            self.result_note.configure(text="= numri më i madh në tabelë" +
                                       (f", pa numëruar {t} të parët (falas)." if t else "."))
        else:
            self.result.configure(text="Gjerësia = ?")
            self.result_note.configure(text="Shtyp \"Hapi tjetër\" derisa të ikin të gjithë.")
        self.draw()

    def _sentence(self) -> str:
        g, k, t = self.game, self.k, self.t()
        if k == 0:
            return ("Festa fillon. Një vijë = këta dy njihen. Mysafirët do të largohen një nga një. "
                    "Rregulli: kush largohet, i prezanton me njëri-tjetrin të gjithë të njohurit e tij që "
                    "janë ende në festë. Shtyp \"▶ Hapi tjetër\".")
        s = g.steps[k - 1]
        who = self.name(s.vertex)
        friends = ", ".join(self.name(u) for u in s.out_neighbours)
        if s.degree == 0:
            text = f"{who} largohet. Nuk ka më asnjë të njohur në festë, pra numri i tij është 0."
        else:
            text = f"{who} largohet. Të njohurit e tij që janë ende në festë: {friends}  →  numri = {s.degree}. "
            if s.fill:
                new = ", ".join(f"{self.name(a)}–{self.name(b)}" for a, b in s.fill)
                text += f"{who} i prezanton me njëri-tjetrin, prandaj shtohen vijat e reja: {new} (të kuqe)."
            elif s.degree == 1:
                text += "Ka vetëm një të njohur, s'ka kë të prezantojë."
            else:
                text += "Ata njihen tashmë me njëri-tjetrin, nuk shtohet asnjë vijë."
        if s.position < t:
            text += f"  ({who} është ndër {t} të parët: \"falas\", numri i tij nuk llogaritet.)"
        if k == g.n:
            text += f"\n\nTë gjithë ikën. Gjerësia = numri më i madh = {g.width(t)}. Provo një radhë tjetër dhe krahaso!"
        return text

    # ------------------------------------------------------------------ drawing
    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 50 or h < 50:
            return
        g, k, t = self.game, self.k, self.t()
        pos_of = {v: i for i, v in enumerate(g.order)}
        xy = self._xy(w, h)
        r = 26 if g.n <= 5 else 20
        current = g.steps[k - 1] if k > 0 else None
        created = set(g.fill_until(k))                       # new edges made so far
        new_now = set(current.fill) if current else set()

        for u, v, is_new in g.all_edges():
            if is_new and (u, v) not in created:
                continue                                      # not introduced yet
            left = min(pos_of[u], pos_of[v]) < k             # one of the two has left the party
            colour, width_px = (theme.FILL_EDGE, 3) if is_new else (theme.EDGE, 2)
            if left:
                colour, width_px = ("#f3b3ae" if is_new else theme.EDGE_DONE), 1
            if current and current.vertex in (u, v) and (v if u == current.vertex else u) in current.out_neighbours:
                colour, width_px = theme.NEIGHBOUR, 3         # the guest who is leaving -> a friend still here
            if (u, v) in new_now:
                colour, width_px = theme.FILL_EDGE, 5
            (x1, y1), (x2, y2) = xy[u], xy[v]
            c.create_line(x1, y1, x2, y2, fill=colour, width=width_px)

        for v in range(g.n):
            x, y = xy[v]
            i = pos_of[v]
            fill, outline, ow = theme.VERTEX, (theme.TORSO if i >= t else theme.EDGE), 3
            if i < k:
                fill = theme.VERTEX_DONE
            if current and v in current.out_neighbours:
                outline, ow = theme.NEIGHBOUR, 5
            if current and v == current.vertex:
                fill, outline = theme.CURRENT, theme.CURRENT
            c.create_oval(x - r, y - r, x + r, y + r, fill=fill, outline=outline, width=ow)
            c.create_text(x, y, text=self.name(v), font=(theme.FONT, 14, "bold"),
                          fill=theme.MUTED if i < k - 1 else theme.TEXT)
            if i < k:
                c.create_text(x, y + r + 14, text=f"numri {g.steps[i].degree}", font=(theme.FONT, 10),
                              fill=theme.MUTED)

    def _xy(self, w, h):
        if self.graph_var.get() == GRAPHS[0]:
            return {v: (fx * w, fy * h) for v, (fx, fy) in enumerate(PARTY_XY)}
        n = self.game.n                                       # the ESA example: guests on a circle
        cx, cy, rad = w / 2, h / 2, min(w, h) / 2 - 50
        return {v: (cx + rad * math.cos(2 * math.pi * v / n - math.pi / 2),
                    cy + rad * math.sin(2 * math.pi * v / n - math.pi / 2)) for v in range(n)}
