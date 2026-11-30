"""Tab 1 — "The party": the problem explained with an animation.

Guests A..E leave one by one. Whoever leaves introduces the friends that are still at the party to each other
(new red edges). His "number" (out-degree) = how many friends were still there. Width = the largest number.

How the animation works: `_loop` runs ~60 times per second. It moves the state forward (`_update`) and
redraws the whole canvas (`draw`). Each step lasts STEP_TIME seconds and has three phases (p = 0 … 1):
    0.0 – 0.3   the leaving guest glows, the edges to his friends turn blue
    0.3 – 0.7   the new edges "grow" from their middle
    0.7 – 1.0   the guest fades out and his card (name + number) pops up at the bottom
The logic (who has which friends, which edges are new) comes from `party_model.play`, which is tested.
"""

from __future__ import annotations

import math
import time
import tkinter as tk
from tkinter import ttk

from algorithms.greedy import greedy_order
from gui import theme
from gui.party_model import PARTY_BAD_ORDER, PARTY_GOOD_ORDER, PARTY_NAMES, party_graph, play
from gui.theme import ease, ease_back, mix

STEP_TIME = 3.5          # seconds per guest (slow, so it can be explained while it plays)
PAUSE = 1.5              # pause between two guests when playing
TYPE_TIME = 1.8          # the sentence on top is "typed" in this many seconds
FLY_IN = 0.35            # guests fly in one after another, this many seconds apart
CANVAS_BG = "#0f1626"

# Where the 5 guests are drawn (fractions of the graph area), like the picture in the README.
PARTY_XY = [(0.12, 0.12), (0.5, 0.12), (0.12, 0.88), (0.5, 0.88), (0.88, 0.5)]

ORDERS = {
    "Radhë e mirë": lambda adj: PARTY_GOOD_ORDER,
    "Radhë e keqe (D i pari)": lambda adj: PARTY_BAD_ORDER,
    "Greedy (më pak të njohur)": lambda adj: greedy_order(adj, 0.0, cap=None)[0],
}


class PartyTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.adj = party_graph()
        self.stars = []
        self._build()
        self._order_changed()
        self._loop()

    # ------------------------------------------------------------------ layout
    def _build(self):
        self.canvas = tk.Canvas(self, bg=CANVAS_BG, highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: setattr(self, "stars", theme.stars(e.width, e.height)))

        side = ttk.Frame(self, width=330)
        side.pack(side="right", fill="y", padx=(12, 0))
        side.pack_propagate(False)
        box = theme.card(side, fill="both", expand=True)
        ttk.Label(box, text="Festa", style="Title.TLabel", font=(theme.FONT, 20, "bold")).pack(anchor="w")
        ttk.Label(box, style="CardMuted.TLabel", wraplength=290, justify="left", font=(theme.FONT, 11),
                  text="Mysafirët largohen një nga një. Kush largohet, i prezanton me njëri-tjetrin "
                       "të njohurit e tij që janë ende në festë.").pack(anchor="w", pady=(4, 14))

        ttk.Label(box, text="Zgjidh radhën", style="Card.TLabel", font=(theme.FONT, 11, "bold")).pack(anchor="w")
        self.order_var = tk.StringVar(value=next(iter(ORDERS)))
        for name in ORDERS:
            ttk.Radiobutton(box, text=name, value=name, variable=self.order_var, style="Chip.Toolbutton",
                            command=self._order_changed).pack(fill="x", pady=2)
        self.order_label = ttk.Label(box, style="CardMuted.TLabel", font=(theme.FONT, 12, "bold"))
        self.order_label.pack(anchor="w", pady=(6, 14))

        self.play_btn = ttk.Button(box, text="▶  Fillo", style="Accent.TButton", command=self.toggle_play)
        self.play_btn.pack(fill="x")
        row = ttk.Frame(box, style="Inner.TFrame")
        row.pack(fill="x", pady=(6, 0))
        ttk.Button(row, text="⏭  Hapi tjetër", command=self.next_step).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="↺  Rifillo", command=self.restart).pack(side="left", fill="x", expand=True,
                                                                     padx=(6, 0))

        ttk.Label(box, text="Mysafirë \"falas\" (t)", style="Card.TLabel",
                  font=(theme.FONT, 11, "bold")).pack(anchor="w", pady=(14, 0))
        ttk.Label(box, style="CardMuted.TLabel", wraplength=290, justify="left",
                  text="Të parët t nuk numërohen. Të tjerët janë torso (me të gjelbër).").pack(anchor="w")
        self.t_var = tk.IntVar(value=0)
        row = ttk.Frame(box, style="Inner.TFrame")
        row.pack(fill="x", pady=(6, 0))
        for value in range(len(PARTY_NAMES)):                       # t = 0 … 4 as small toggle buttons
            ttk.Radiobutton(row, text=str(value), value=value, variable=self.t_var, style="Chip.Toolbutton",
                            command=self._t_changed).pack(side="left", fill="x", expand=True, padx=1)

        legend = ttk.Frame(box, style="Inner.TFrame")                # two columns, to save height
        legend.pack(side="bottom", fill="x")
        items = ((theme.CURRENT, "po largohet"), (theme.NEIGHBOUR, "të njohurit e tij"),
                 (theme.FILL_EDGE, "njohje e re"), (theme.TORSO, "numërohet (torso)"))
        for i, (colour, text) in enumerate(items):
            cell = ttk.Frame(legend, style="Inner.TFrame")
            cell.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 12))
            dot = tk.Canvas(cell, width=14, height=14, bg=theme.PANEL, highlightthickness=0)
            dot.create_oval(2, 2, 12, 12, fill=colour, outline=colour)
            dot.pack(side="left")
            ttk.Label(cell, text=text, style="CardMuted.TLabel").pack(side="left", padx=(4, 0))

        self.bind_all("<Right>", lambda e: self.winfo_ismapped() and self.next_step())
        self.bind_all("<space>", lambda e: self.winfo_ismapped() and self.toggle_play())

    # ------------------------------------------------------------------ state
    def _order_changed(self):
        order = ORDERS[self.order_var.get()](self.adj)
        self.game = play(self.adj, order)
        self.order_label.configure(text="  →  ".join(PARTY_NAMES[v] for v in order))
        self.pos_of = {v: i for i, v in enumerate(order)}
        self.created_by = {e: s.position for s in self.game.steps for e in s.fill}   # new edge -> its step
        self.restart()

    def restart(self):
        self.k = 0                    # guests that have already left
        self.step_start = None        # time the current step started (None = no step running)
        self.playing = False
        self.next_at = None
        self.finished_at = None
        self.intro_start = time.perf_counter()
        self.play_btn.configure(text="▶  Fillo")
        self._say("Festa fillon. Një vijë do të thotë \"këta dy njihen\". Shtyp ▶ Fillo.")

    def toggle_play(self):
        if self.k == self.game.n:
            self.restart()
        self.playing = not self.playing
        self.play_btn.configure(text="⏸  Pauzë" if self.playing else "▶  Vazhdo")
        if self.playing and self.step_start is None:
            self._start_step()

    def next_step(self):
        if self.step_start is not None:               # a step is running: jump to its end
            self.step_start = time.perf_counter() - STEP_TIME
        elif self.k < self.game.n:
            self._start_step()

    def _start_step(self):
        self.step_start = time.perf_counter()
        self.next_at = None
        self._say(self._sentence(self.game.steps[self.k]))

    def _t_changed(self):
        if self.finished_at:
            self._say(self._final_sentence())

    def t(self) -> int:
        return int(self.t_var.get())

    def _say(self, text):
        self.sentence, self.sentence_start = text, time.perf_counter()

    def _sentence(self, s) -> str:
        who = PARTY_NAMES[s.vertex]
        friends = ", ".join(PARTY_NAMES[u] for u in s.out_neighbours)
        if s.degree == 0:
            return f"{who} largohet. S'ka më asnjë të njohur në festë → numri i {who} është 0."
        text = f"{who} largohet. Të njohurit e tij ende këtu: {friends} → numri = {s.degree}. "
        if s.fill:
            new = ", ".join(f"{PARTY_NAMES[a]}–{PARTY_NAMES[b]}" for a, b in s.fill)
            return text + f"I prezanton me njëri-tjetrin: vija të reja {new}."
        if s.degree == 1:
            return text + "Vetëm një, s'ka kë të prezantojë."
        return text + "Ata njihen tashmë, nuk shtohet asnjë vijë."

    def _final_sentence(self) -> str:
        t = self.t()
        free = f" (pa {t} të parët, që janë falas)" if t else ""
        return (f"Të gjithë ikën. Gjerësia = numri më i madh{free} = {self.game.width(t)}. "
                "Provo një radhë tjetër dhe krahaso!")

    def _update(self, now):
        if self.step_start is not None and now - self.step_start >= STEP_TIME:
            self.k += 1
            self.step_start = None
            if self.k == self.game.n:
                self.finished_at, self.playing = now, False
                self.play_btn.configure(text="↺  Edhe një herë")
                self._say(self._final_sentence())
            elif self.playing:
                self.next_at = now + PAUSE
        if self.playing and self.step_start is None and self.next_at and now >= self.next_at:
            self._start_step()

    def _loop(self):
        if self.winfo_ismapped():
            now = time.perf_counter()
            self._update(now)
            self.draw(now)
        self.after(16, self._loop)

    # ------------------------------------------------------------------ drawing
    def draw(self, now):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 100 or h < 100:
            return
        for x, y, size, phase in self.stars:                            # twinkling background
            c.create_oval(x, y, x + size, y + size, outline="",
                          fill=mix(CANVAS_BG, "#9fb3d9", 0.25 + 0.25 * math.sin(now * 1.3 + phase)))

        shown = self.sentence[:int(len(self.sentence) * min(1, (now - self.sentence_start) / TYPE_TIME)) + 1]
        c.create_text(32, 26, anchor="nw", width=w - 64, text=shown, fill=theme.TEXT, font=(theme.FONT, 15))

        g, k, t = self.game, self.k, self.t()
        p = (now - self.step_start) / STEP_TIME if self.step_start is not None else None
        current = g.steps[k] if p is not None else None
        intro = now - self.intro_start
        top, bottom = 120, h - 175
        side = min(w - 160, (bottom - top) * 1.9)
        left = (w - side) / 2
        xy = {v: (left + fx * side, top + fy * (bottom - top)) for v, (fx, fy) in enumerate(PARTY_XY)}
        edge_alpha = ease((intro - FLY_IN * g.n) / 0.8)              # edges appear after the guests

        for u, v, is_new in g.all_edges():                               # 1. edges
            self._draw_edge(u, v, is_new, xy, k, p, current, edge_alpha)
        for v in range(g.n):                                             # 2. guests
            self._draw_guest(v, xy[v], k, p, current, t, intro, now)
        self._draw_cards(w, h, k, p, t, now)                             # 3. cards + result

    def _draw_edge(self, u, v, is_new, xy, k, p, current, alpha):
        c = self.canvas
        (x1, y1), (x2, y2) = xy[u], xy[v]
        made_at = self.created_by.get((u, v)) if is_new else None
        if is_new and (made_at > k or (made_at == k and p is None)):
            return                                                       # not introduced yet
        gone = min(self.pos_of[u], self.pos_of[v]) < k                   # one of them already left
        colour, width = (theme.FILL_EDGE, 3) if is_new else (theme.EDGE, 2)
        if gone:
            colour, width = (mix(theme.FILL_EDGE, CANVAS_BG, 0.75) if is_new else theme.EDGE_DONE), 1
        if current is not None and current.vertex in (u, v) and (v if u == current.vertex else u) in \
                current.out_neighbours:
            colour, width = theme.NEIGHBOUR, 3                           # leaving guest -> a friend still here
            if p > 0.7:
                colour = mix(theme.NEIGHBOUR, theme.EDGE_DONE, ease((p - 0.7) / 0.3))
        if made_at == k and p is not None:                               # this step's new edge: it grows
            f = ease((p - 0.3) / 0.4)
            if f <= 0:
                return
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            x1, y1 = mx + (x1 - mx) * f, my + (y1 - my) * f
            x2, y2 = mx + (x2 - mx) * f, my + (y2 - my) * f
            c.create_line(x1, y1, x2, y2, fill=mix(CANVAS_BG, theme.FILL_EDGE, 0.35), width=12,
                          capstyle="round")                              # soft glow under it
            colour, width = theme.FILL_EDGE, 4
        c.create_line(x1, y1, x2, y2, fill=mix(CANVAS_BG, colour, alpha), width=width, capstyle="round")

    def _draw_guest(self, v, xy, k, p, current, t, intro, now):
        c = self.canvas
        x, y = xy
        i = self.pos_of[v]
        r = 30 * ease_back((intro - FLY_IN * v) / 0.8)                     # fly-in at the start
        if r <= 1:
            return
        fill, outline, ow, label = theme.VERTEX, (theme.TORSO if i >= t else theme.EDGE), 3, theme.TEXT
        if i < k:                                                        # already left
            fill, outline, r, label = theme.VERTEX_DONE, theme.EDGE_DONE, r * 0.8, theme.MUTED
        elif current is not None and i == k:                             # leaving now
            glow = 8 + 4 * math.sin(now * 9)
            if p < 0.75:
                c.create_oval(x - r - glow, y - r - glow, x + r + glow, y + r + glow,
                              outline=mix(CANVAS_BG, theme.CURRENT, 0.6), width=3)
            f = ease((p - 0.7) / 0.3)
            fill, outline = mix(theme.CURRENT, theme.VERTEX_DONE, f), mix(theme.CURRENT, theme.EDGE_DONE, f)
            r *= 1 - 0.2 * f
            label = mix("#1a1a1a", theme.MUTED, f)
        elif current is not None and v in current.out_neighbours:        # a friend of the leaving guest
            outline, ow = theme.NEIGHBOUR, 4 + 2 * math.sin(now * 9)
        c.create_oval(x - r, y - r, x + r, y + r, fill=fill, outline=outline, width=ow)
        c.create_text(x, y, text=PARTY_NAMES[v], fill=label, font=(theme.FONT, max(8, int(r * 0.6)), "bold"))
        if i < k or (current is not None and i == k and p > 0.7):
            c.create_text(x, y + r + 16, text=f"numri {self.game.steps[i].degree}", fill=theme.MUTED,
                          font=(theme.FONT, 11))

    def _draw_cards(self, w, h, k, p, t, now):
        c = self.canvas
        g = self.game
        cw, ch, gap = 82, 92, 14
        y0 = h - 140
        c.create_text(32, y0 - 14, anchor="w", text="Kush u largua dhe numri i tij:", fill=theme.MUTED,
                      font=(theme.FONT, 11))
        width_now = g.width(t)
        for j, s in enumerate(g.steps):
            x0 = 32 + j * (cw + gap)
            if j < k:
                scale = 1.0
            elif j == k and p is not None and p > 0.7:
                scale = ease_back((p - 0.7) / 0.3)
            else:                                                        # empty slot
                self._round_rect(x0, y0, x0 + cw, y0 + ch, 14, fill="", outline=theme.BORDER, dash=(4, 4))
                continue
            free = j < t
            mx, my = x0 + cw / 2, y0 + ch / 2
            hw, hh = cw / 2 * scale, ch / 2 * scale
            best = self.finished_at and not free and s.degree == width_now
            if best:                                                     # the card that decides the width
                pulse = 0.5 + 0.5 * math.sin(now * 4)
                self._round_rect(mx - hw - 5, my - hh - 5, mx + hw + 5, my + hh + 5, 18, fill="",
                                 outline=mix(CANVAS_BG, theme.TORSO, 0.5 + 0.5 * pulse), width=3)
            self._round_rect(mx - hw, my - hh, mx + hw, my + hh, 14,
                             fill=mix(theme.PANEL_2, CANVAS_BG, 0.5) if free else theme.PANEL_2,
                             outline=theme.TORSO if not free else theme.BORDER, width=2)
            if scale > 0.3:
                c.create_text(mx, my - 22 * scale, text=PARTY_NAMES[s.vertex], fill=theme.MUTED,
                              font=(theme.FONT, max(6, int(12 * scale)), "bold"))
                c.create_text(mx, my + 10 * scale, text=str(s.degree),
                              fill=theme.MUTED if free else theme.TEXT,
                              font=(theme.FONT, max(6, int(26 * scale)), "bold"))
                if free:
                    c.create_text(mx, my + 36 * scale, text="falas", fill=theme.MUTED,
                                  font=(theme.FONT, max(6, int(9 * scale))))

        rx = 32 + g.n * (cw + gap) + 30                                  # the result, right of the cards
        c.create_text(rx, y0 + 8, anchor="nw", text="GJERËSIA", fill=theme.MUTED, font=(theme.FONT, 11, "bold"))
        if self.finished_at:
            pop = ease_back((now - self.finished_at) / 1.0)
            c.create_text(rx, y0 + 30, anchor="nw", text=str(width_now), fill=theme.TORSO,
                          font=(theme.FONT, max(6, int(48 * pop)), "bold"))
            c.create_text(rx + 70, y0 + 52, anchor="nw", text="= numri më i madh\n   i kartave të gjelbra",
                          fill=theme.MUTED, font=(theme.FONT, 11))
        else:
            c.create_text(rx, y0 + 30, anchor="nw", text="?", fill=theme.MUTED, font=(theme.FONT, 48, "bold"))

    def _round_rect(self, x1, y1, x2, y2, r, **kw):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
               x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.canvas.create_polygon(pts, smooth=True, **kw)
