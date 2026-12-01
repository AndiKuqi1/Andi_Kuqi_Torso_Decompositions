"""Tab 1 — "Si funksionon": the elimination game on a small graph, as an animation.

Vertices 0..4 are eliminated one by one (in the chosen order). When a vertex is eliminated, its neighbours
that are still left get connected to each other (new red edges = fill). Its out-degree = how many neighbours
were still left. Width = the largest out-degree in the torso.

How the animation works: `_loop` runs ~60 times per second. It moves the state forward (`_update`) and
redraws the whole canvas (`draw`). Each step lasts STEP_TIME seconds and has three phases (p = 0 … 1):
    0.0 – 0.3   the eliminated vertex glows, the edges to its neighbours turn blue
    0.3 – 0.7   the new edges "grow" from their middle
    0.7 – 1.0   the vertex fades out and its card (name + out-degree) pops up at the bottom
The logic (neighbours, which edges are new) comes from `party_model.play`, which is tested.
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
BOX_W = 280              # width of the "Kompleksiteti" box on the right
CARD_W, CARD_H, CARD_GAP = 82, 92, 14    # the cards at the bottom (one per guest)

# best / worst step: colour and text (shown in the box and under the cards)
CASES = {"best": ("#3ddc84", "RASTI MË I MIRË", "best case: 0 punë"),
         "worst": ("#ff5f6d", "RASTI MË I KEQ", "worst case: hapi me më shumë punë"),
         "middle": ("#ffae42", "RAST MESATAR", "as më i miri, as më i keqi")}

# Where the 5 guests are drawn (fractions of the graph area), like the picture in the README.
PARTY_XY = [(0.12, 0.12), (0.5, 0.12), (0.12, 0.88), (0.5, 0.88), (0.88, 0.5)]

ORDERS = {
    "Radhë e mirë": lambda adj: PARTY_GOOD_ORDER,
    "Radhë e keqe (3 i pari)": lambda adj: PARTY_BAD_ORDER,
    "Greedy (më pak fqinjë)": lambda adj: greedy_order(adj, 0.0, cap=None)[0],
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
        ttk.Label(box, text="Eliminimi", style="Title.TLabel", font=(theme.FONT, 20, "bold")).pack(anchor="w")
        ttk.Label(box, style="CardMuted.TLabel", wraplength=290, justify="left", font=(theme.FONT, 11),
                  text="Kulmet eliminohen një nga një. Kur eliminohet një kulm, fqinjët e tij "
                       "që kanë mbetur lidhen me njëri-tjetrin (brinjë të reja).").pack(anchor="w", pady=(4, 14))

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

        ttk.Label(box, text="Kulme \"falas\" (t)", style="Card.TLabel",
                  font=(theme.FONT, 11, "bold")).pack(anchor="w", pady=(14, 0))
        ttk.Label(box, style="CardMuted.TLabel", wraplength=290, justify="left",
                  text="Kulmet e para t nuk numërohen. Të tjerat janë torso (me të gjelbër).").pack(anchor="w")
        self.t_var = tk.IntVar(value=0)
        row = ttk.Frame(box, style="Inner.TFrame")
        row.pack(fill="x", pady=(6, 0))
        for value in range(len(PARTY_NAMES)):                       # t = 0 … 4 as small toggle buttons
            ttk.Radiobutton(row, text=str(value), value=value, variable=self.t_var, style="Chip.Toolbutton",
                            command=self._t_changed).pack(side="left", fill="x", expand=True, padx=1)

        legend = ttk.Frame(box, style="Inner.TFrame")                # two columns, to save height
        legend.pack(side="bottom", fill="x")
        items = ((theme.CURRENT, "po eliminohet"), (theme.NEIGHBOUR, "fqinjët e tij"),
                 (theme.FILL_EDGE, "brinjë e re"), (theme.TORSO, "numërohet (torso)"))
        for i, (colour, text) in enumerate(items):
            cell = ttk.Frame(legend, style="Inner.TFrame")
            cell.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 12))
            dot = tk.Canvas(cell, width=14, height=14, bg=theme.PANEL, highlightthickness=0)
            dot.create_oval(2, 2, 12, 12, fill=colour, outline=colour)
            dot.pack(side="left")
            ttk.Label(cell, text=text, style="CardMuted.TLabel").pack(side="left", padx=(4, 0))

        self.canvas.bind("<Button-1>", self._clicked)                   # click a card -> look at that step
        self.canvas.bind("<Motion>", lambda e: self.canvas.configure(
            cursor="hand2" if self._card_at(e.x, e.y) is not None else ""))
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
        self.view = None              # a clicked card: we look at that step again (None = live animation)
        self.k = 0                    # guests that have already left
        self.step_start = None        # time the current step started (None = no step running)
        self.playing = False
        self.next_at = None
        self.finished_at = None
        self.intro_start = time.perf_counter()
        self.play_btn.configure(text="▶  Fillo")
        self._say("Një graf i vogël me 5 kulme (0–4). Një vijë = brinjë mes dy kulmeve. Shtyp ▶ Fillo.")

    # ------------------------------------------------------------------ click a card = look at that step
    def _card_at(self, x, y):
        """Index of the card under the mouse (only cards that are already shown), else None."""
        h = self.canvas.winfo_height()
        j = int((x - 32) // (CARD_W + CARD_GAP))
        inside = x >= 32 and (x - 32) % (CARD_W + CARD_GAP) <= CARD_W and h - 140 <= y <= h - 140 + CARD_H
        return j if inside and 0 <= j < self.k else None

    def _clicked(self, event):
        j = self._card_at(event.x, event.y)
        if j is None or j == self.view:               # click outside / same card again: back to normal
            self._leave_view()
            return
        if self.step_start is not None:               # a step is running: finish it first
            self.step_start = time.perf_counter() - STEP_TIME
        self.playing = False
        self.play_btn.configure(text="▶  Vazhdo" if self.k < self.game.n else "↺  Edhe një herë")
        self.view = j
        self._say(f"Hapi {j + 1} (kliko kartën përsëri për t'u kthyer): " + self._sentence(self.game.steps[j]))

    def _leave_view(self):
        if self.view is not None:
            self.view = None
            self._say(self._final_sentence() if self.finished_at else "Shtyp ▶ Vazhdo për të vazhduar.")

    def toggle_play(self):
        self._leave_view()
        if self.k == self.game.n:
            self.restart()
        self.playing = not self.playing
        self.play_btn.configure(text="⏸  Pauzë" if self.playing else "▶  Vazhdo")
        if self.playing and self.step_start is None:
            self._start_step()

    def next_step(self):
        self._leave_view()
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
            return f"Kulmi {who} eliminohet. S'ka më fqinjë → out-degree = 0."
        text = f"Kulmi {who} eliminohet. Fqinjët që kanë mbetur: {friends} → out-degree = {s.degree}. "
        if s.fill:
            new = ", ".join(f"{PARTY_NAMES[a]}–{PARTY_NAMES[b]}" for a, b in s.fill)
            return text + f"Ata lidhen me njëri-tjetrin: brinjë të reja {new}."
        if s.degree == 1:
            return text + "Vetëm një fqinj, s'ka çfarë të lidhë."
        return text + "Ata janë të lidhur tashmë, nuk shtohet asnjë brinjë."

    def _final_sentence(self) -> str:
        t = self.t()
        free = f" (pa {t} kulmet e para)" if t else ""
        return (f"Të gjitha kulmet u eliminuan. Gjerësia = out-degree më i madh{free} = {self.game.width(t)}. "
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
        top, bottom = 120, h - 195
        room = w - BOX_W - 32                                            # width left for the graph
        side = min(room - 140, (bottom - top) * 1.9)
        left = (room - side) / 2
        xy = {v: (left + fx * side, top + fy * (bottom - top)) for v, (fx, fy) in enumerate(PARTY_XY)}
        edge_alpha = ease((intro - FLY_IN * g.n) / 0.8)              # edges appear after the guests

        gk, gp, gcur = k, p, current                                     # what the graph shows
        if self.view is not None:                                        # a clicked card: freeze that step
            gk, gp, gcur = self.view, 0.7, g.steps[self.view]            # (0.7 = new edges fully grown)
        for u, v, is_new in g.all_edges():                               # 1. edges
            self._draw_edge(u, v, is_new, xy, gk, gp, gcur, edge_alpha)
        for v in range(g.n):                                             # 2. guests
            self._draw_guest(v, xy[v], gk, gp, gcur, t, intro, now)
        self._draw_cards(w, h, k, p, t, now)                             # 3. cards + result
        if self.view is None:                                            # 4. time + space box
            self._draw_complexity(w, h, k, p, now)
        else:
            self._draw_complexity(w, h, self.view + 1, None, now)

    def _draw_complexity(self, w, h, k, p, now):
        """Box on the right. During a step: first the TIME appears, then the SPACE, then best/worst case."""
        c, g = self.canvas, self.game
        x0, y0, x1, y1 = w - BOX_W - 16, 110, w - 16, h - 175
        self._round_rect(x0, y0, x1, y1, 16, fill=theme.PANEL, outline=theme.BORDER, width=2)
        x, tw = x0 + 18, BOX_W - 36
        c.create_text(x, y0 + 16, anchor="nw", text="KOMPLEKSITETI", fill=theme.MUTED, font=(theme.FONT, 11, "bold"))

        j = k if p is not None else k - 1                                # the step we talk about
        if j < 0:
            c.create_text(x, y0 + 50, anchor="nw", width=tw, fill=theme.MUTED, font=(theme.FONT, 11),
                          text="Shtyp ▶ Fillo. Këtu shihet sa KOHË (punë) dhe sa HAPËSIRË (memorie) "
                               "kërkon çdo hap.")
            return
        s = g.steps[j]
        done = p is None                                                 # step finished: show everything
        a_time = 1.0 if done else ease((p - 0.3) / 0.15)                 # time appears first …
        a_space = 1.0 if done else ease((p - 0.5) / 0.15)                # … then space …
        a_case = 1.0 if done else ease((p - 0.7) / 0.15)                 # … then best / worst case
        finished = self.finished_at is not None and self.view is None

        # TIME: every pair of friends of the leaving guest is checked once
        total = sum(st.work for st in g.steps[:j + (1 if a_time > 0 else 0)])
        self._complexity_row(x, y0 + 46, tw, "KOHA (sa punë)", theme.ACCENT, a_time,
                             "best: O(n + m)    worst: O(n³)" if finished else
                             f"{PARTY_NAMES[s.vertex]} ka {s.degree} fqinjë → {s.work} çifte",
                             f"{total} kontrolle gjithsej")

        # SPACE: the edges we must remember (old + new)
        self._complexity_row(x, y0 + 136, tw, "HAPËSIRA (sa memorie)", "#c084fc", a_space,
                             "best: O(n + m)    worst: O(n²)" if finished else f"+{len(s.fill)} brinjë të reja",
                             f"{g.edges_in_memory(j + 1)} brinjë në memorie")

        # BEST / WORST CASE of this step (when finished: what n and m mean)
        y = y0 + 226
        if finished:
            c.create_text(x, y, anchor="nw", width=tw, fill=theme.MUTED, font=(theme.FONT, 10),
                          text=f"n = {g.n} kulme, m = {sum(len(a) for a in g.adj) // 2} brinjë.\n"
                               "best: pak fqinjë (p.sh. pemë).\nworst: çdo kulm lidhet me të gjithë.")
        elif a_case > 0 and y + 60 < y1:
            colour, title, sub = CASES[g.step_case(j)]
            pop = ease_back(a_case)
            glow = 0.5 + 0.5 * math.sin(now * 4)
            self._round_rect(x, y, x + tw * pop, y + 56, 12, fill=mix(theme.PANEL, colour, 0.18),
                             outline=mix(theme.PANEL, colour, 0.6 + 0.4 * glow), width=2)
            if pop > 0.6:
                c.create_text(x + 12, y + 8, anchor="nw", text=title, fill=colour, font=(theme.FONT, 13, "bold"))
                c.create_text(x + 12, y + 32, anchor="nw", text=sub, fill=theme.TEXT, font=(theme.FONT, 10))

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
            c.create_text(x, y + r + 16, text=f"out-degree {self.game.steps[i].degree}", fill=theme.MUTED,
                          font=(theme.FONT, 11))

    def _draw_cards(self, w, h, k, p, t, now):
        c = self.canvas
        g = self.game
        cw, ch, gap = CARD_W, CARD_H, CARD_GAP
        y0 = h - 140
        hint = " (kliko një kartë për ta parë atë hap)" if k > 0 else ""
        c.create_text(32, y0 - 14, anchor="w", text="Kulmet e eliminuara dhe out-degree i tyre:" + hint, fill=theme.MUTED,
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
            if self.view == j:                                           # the clicked card: lifted + orange
                my -= 8
                self._round_rect(mx - hw - 5, my - hh - 5, mx + hw + 5, my + hh + 5, 18, fill="",
                                 outline=theme.CURRENT, width=3)
            self._round_rect(mx - hw, my - hh, mx + hw, my + hh, 14,
                             fill=mix(theme.PANEL_2, CANVAS_BG, 0.5) if free else theme.PANEL_2,
                             outline=theme.TORSO if not free else theme.BORDER, width=2)
            if scale > 0.3:
                c.create_text(mx, my - 22 * scale, text=f"kulmi {PARTY_NAMES[s.vertex]}", fill=theme.MUTED,
                              font=(theme.FONT, max(6, int(12 * scale)), "bold"))
                c.create_text(mx, my + 10 * scale, text=str(s.degree),
                              fill=theme.MUTED if free else theme.TEXT,
                              font=(theme.FONT, max(6, int(26 * scale)), "bold"))
                if free:
                    c.create_text(mx, my + 36 * scale, text="falas", fill=theme.MUTED,
                                  font=(theme.FONT, max(6, int(9 * scale))))
            case = g.step_case(j)
            if scale > 0.9 and case != "middle":                         # small tag under the card
                c.create_text(mx, y0 + ch + 12, text="worst" if case == "worst" else "best",
                              fill=CASES[case][0], font=(theme.FONT, 9, "bold"))

        rx = 32 + g.n * (cw + gap) + 30                                  # the result, right of the cards
        c.create_text(rx, y0 + 8, anchor="nw", text="GJERËSIA", fill=theme.MUTED, font=(theme.FONT, 11, "bold"))
        if self.finished_at:
            pop = ease_back((now - self.finished_at) / 1.0)
            c.create_text(rx, y0 + 30, anchor="nw", text=str(width_now), fill=theme.TORSO,
                          font=(theme.FONT, max(6, int(48 * pop)), "bold"))
            c.create_text(rx + 70, y0 + 52, anchor="nw", text="= out-degree më i madh\n   te kartat e gjelbra",
                          fill=theme.MUTED, font=(theme.FONT, 11))
        else:
            c.create_text(rx, y0 + 30, anchor="nw", text="?", fill=theme.MUTED, font=(theme.FONT, 48, "bold"))

    def _complexity_row(self, x, y, tw, title, colour, a, detail, big):
        """One part of the box: a title, one small line, one big number. `a` = how visible (0 … 1)."""
        c = self.canvas
        c.create_text(x, y, anchor="nw", text=title, fill=mix(theme.PANEL, colour, max(a, 0.25)),
                      font=(theme.FONT, 12, "bold"))
        if a > 0:
            c.create_text(x, y + 24, anchor="nw", width=tw, text=detail, fill=mix(theme.PANEL, theme.TEXT, a),
                          font=(theme.FONT, 11))
            c.create_text(x, y + 48, anchor="nw", text=big, fill=mix(theme.PANEL, theme.TEXT, a),
                          font=(theme.FONT, 14, "bold"))

    def _round_rect(self, x1, y1, x2, y2, r, **kw):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
               x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.canvas.create_polygon(pts, smooth=True, **kw)
