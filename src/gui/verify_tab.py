"""Tab 4 — open a submission file and check every vector again, with our evaluator AND the official ESA one."""

from __future__ import annotations

import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from gui import theme
from torso.evaluator import INVALID_WIDTH, hypervolume_pct
from torso.problem import load_problem


class VerifyTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.entries = []          # (problem id, vector)
        self.problem = None
        self.worker = None
        self._build()

    def _build(self):
        top = theme.card(self, fill="x")
        ttk.Button(top, text="📂 Hap një skedar submission (.json)", style="Accent.TButton",
                   command=self.open).pack(side="left")
        self.official_btn = ttk.Button(top, text="Kontrollo me vlerësuesin ZYRTAR të ESA",
                                       command=self.check_official, state="disabled")
        self.official_btn.pack(side="left", padx=8)
        self.file_label = ttk.Label(top, style="CardMuted.TLabel")
        self.file_label.pack(side="left", padx=8)

        summary = theme.card(self, fill="x", pady=(10, 0))
        self.summary = ttk.Label(summary, style="Big.TLabel", text="–")
        self.summary.pack(anchor="w")
        self.detail = ttk.Label(summary, style="CardMuted.TLabel", wraplength=1000, justify="left",
                                text="Çdo vektor rivlerësohet nga e para. Vlerësuesi zyrtar është i ngadaltë "
                                     "(matricë n × n në torch): grafi i madh zgjat rreth një minutë.")
        self.detail.pack(anchor="w")

        tab = theme.card(self, fill="both", expand=True, pady=(10, 0))
        cols = (("i", "#", 40), ("width", "Gjerësia", 90), ("t", "Pragu t", 80), ("size", "Madhësia n−t", 110),
                ("valid", "I vlefshëm", 90), ("official", "ESA zyrtar", 120))
        self.table = ttk.Treeview(tab, columns=[c for c, _, _ in cols], show="headings")
        for key, title, w in cols:
            self.table.heading(key, text=title)
            self.table.column(key, width=w, anchor="center")
        self.table.tag_configure("bad", foreground=theme.FILL_EDGE)
        self.table.pack(fill="both", expand=True)

    def open(self):
        path = filedialog.askopenfilename(initialdir=Path("results").resolve(), title="Zgjidh submission",
                                          filetypes=[("Submission JSON", "*.json")])
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            entry = data[0]
            vectors = entry["decisionVector"]
            if vectors and not isinstance(vectors[0], list):
                vectors = [vectors]                       # a single vector
            self.problem = load_problem(entry["problem"])
        except Exception as exc:
            self.summary.configure(text="Skedar i pavlefshëm")
            self.detail.configure(text=str(exc))
            return
        self.vectors = vectors
        self.file_label.configure(text=f"{Path(path).name} · problemi: {entry['problem']}")
        self.table.delete(*self.table.get_children())
        valid = []
        for i, x in enumerate(vectors):
            width, t = self.problem.fitness(x)
            ok = width < INVALID_WIDTH
            if ok:
                valid.append((width, t))
            self.table.insert("", "end", iid=str(i), tags=() if ok else ("bad",),
                              values=(i, width, t, self.problem.n - t, "✔" if ok else "✘ (501)", "–"))
        n = self.problem.n
        self.summary.configure(text=f"Hipervëllimi {hypervolume_pct(valid, n):.3f} %   ·   "
                                    f"{len(valid)}/{len(vectors)} të vlefshëm   ·   n = {n}")
        self.detail.configure(text=f"Limiti i sfidës: ≤ 20 vektorë → {'✔' if len(vectors) <= 20 else '✘'}. "
                                   "Pika referuese e hipervëllimit: (n, n), si te ESA.")
        self.official_btn.configure(state="normal")

    def check_official(self):
        from torso import official
        self.official_btn.configure(state="disabled")
        pid = self.problem.name
        self.detail.configure(text="Duke ngarkuar vlerësuesin zyrtar …")
        self.done = []

        def work():
            try:
                udp = official.load_udp(pid)
                for i, x in enumerate(self.vectors):
                    theirs = [int(v) for v in udp.fitness(x)]
                    self.done.append((i, theirs, theirs == self.problem.fitness(x)))
            except BaseException as exc:                  # also SystemExit from a missing file
                self.done.append((None, str(exc), False))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()
        self.after(300, self._poll)

    def _poll(self):
        while self.done:
            i, theirs, same = self.done.pop(0)
            if i is None:
                self.detail.configure(text=f"⚠ Vlerësuesi zyrtar nuk u ngarkua: {theirs}")
                continue
            values = list(self.table.item(str(i), "values"))
            values[5] = f"{'✔' if same else '✘'} {theirs}"
            self.table.item(str(i), values=values)
            self.detail.configure(text=f"Vlerësuesi zyrtar: {i + 1}/{len(self.vectors)} të kontrolluar …")
        if self.worker.is_alive():
            self.after(300, self._poll)
        else:
            mismatches = [r for r in self.table.get_children()
                          if str(self.table.item(r, "values")[5]).startswith("✘")]
            if not self.detail.cget("text").startswith("⚠"):
                self.detail.configure(text="✔ Vlerësuesi zyrtar i ESA jep saktësisht të njëjtat vlera."
                                      if not mismatches else f"✘ {len(mismatches)} mospërputhje!")
            self.official_btn.configure(state="normal")
