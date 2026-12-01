# Design decisions log

Append one entry per decision (agents: always do this when adding or changing an algorithm).

```
## YYYY-MM-DD — <title>
- What: …
- Why: …
- Complexity: …
- Alternatives tried / rejected: …
```

## 2026-11-25 — Our own evaluator instead of the official scorer
- What: `src/evaluator.py` scores x = [order, t] -> [width, t] with the official penalties (duplicate vertex
  or t out of range -> [501, n]; any out-degree > 500 -> width 501). Two versions: a literal elimination game
  (`elimination_degrees_reference`) and a fast one (`elimination_degrees`).
- Why: the official scorer needs pygmo (no Windows / Python 3.14 package) and torch, and builds an n x n matrix
  with O(n^2) work per vertex. Experiments need thousands of evaluations.
- Fast version: symbolic elimination / elimination tree. Each position keeps a bitset of its later neighbours;
  when it is eliminated, the bitset (minus the parent = smallest later neighbour) is OR-ed into the parent's
  bitset. Same filled graph, one OR per vertex instead of |N(v)|^2 edge insertions.
- Complexity: O(m + n * n/64) word operations, O(n^2/64) memory (bits). Reference: O(sum deg^2) in the filled graph.
- Verified: equal to the reference on 300 random graphs; equal to the official scorer on all three real graphs
  (tests/test_official_scorer.py, pygmo replaced by an empty stand-in — it is never used by fitness()).
- Observation used by all algorithms: one simulation gives every position's out-degree, so the width for EVERY
  threshold t is a suffix maximum — one order yields a whole curve of trade-offs in O(n).

## 2026-11-25 — Baseline: random search, fixed
- What: random permutations (Fisher–Yates shuffle), each contributing its whole trade-off curve to a Pareto
  archive; at most 20 vectors returned, chosen greedily for hypervolume (`vsi.pareto.select_best`).
- Why: the VSI starter drew each vertex independently, so it never produced a valid permutation (0 of 2000).
- Result (10 s): small graph 95.7 % hypervolume; medium and large graphs: every random order breaks the
  500 bound -> no valid solution. This motivates the greedy heuristics.

## 2026-11-25 — Greedy constructions: min-degree and weighted greedy
- What: `src/algorithms/greedy.py`. Min-degree eliminates the vertex with the fewest remaining neighbours.
  Weighted greedy (our variant) uses score = current degree + alpha * original degree, random tie-breaks, and cycles
  through alphas [1, 0, 0.5, 2, 0.25, -0.25] until the time budget ends; every order adds its whole curve.
- Why: random orders break the 500 bound on the medium and large graphs; min-degree is the classic treewidth
  heuristic; the original-degree term delays hubs of the original graph, which collect fill edges.
- Complexity: O(sum of deg(v)^2 + F log n) per order (F = fill edges), space O(n + m + F).
- Result (20 s): width at t = 0 — small 20 -> 19, medium 285 -> 274 (about 264 with 2 min), large 499 = 499.
- Alternatives: random-insertion local search on min-degree orders (60 s) improved hypervolume only by
  about 0.01 percentage points, so it was not kept as the main method.

## 2026-11-25 — Lower bounds (degeneracy, minor-min-width)
- What: `src/torso/bounds.py`. Both are treewidth lower bounds, hence lower bounds for the width at t = 0.
- Why: to know how far a heuristic is from optimal. Large graph: bound 499 = min-degree width 499 -> proven optimal.
- Complexity: O((n + m) log n) and O(sum of merged neighbourhoods * log n); about 1 s on the large graph.

## 2026-11-25 — Project layout and the app
- What: `src/torso` (problem), `src/algorithms` (one file per algorithm), `src/gui` (app), `tools/vsi` (library).
  Tkinter + Matplotlib app with four tabs: step-by-step demo, live run, comparison, verification.
- Why: Tkinter ships with Python (nothing to install, works offline). The demo logic (`src/gui/demo_model.py`)
  is separate from drawing so it is tested against the evaluator.

## 2026-11-26 — Archive memory fix and complexity table
- What: `Archive.add` stores an order only when it improves the front (before: every order was stored).
  README section 4.7 lists best / worst time and space for every algorithm.
- Why: random search tries thousands of orders, so memory grew with R * n instead of I * n
  (R = orders tried, I = improvements). While checking complexity we also corrected the fast evaluator
  to O((n + m) * n/64): building each row costs n/64 words per edge.
- Test: `test_archive_stores_only_orders_that_improve_the_front`.

## 2026-11-26 — Simpler app and README
- What: tab 1 is now "the party" (5 guests A–E, one "Next step" button, one plain sentence per step, a 4-column
  table); the official ESA example stays as a second graph. Removed: the linear view, the manual order field,
  random/grid demo graphs in the GUI. Tab 2: plain algorithm names, no seed field, one plot, the lower bound
  is computed automatically in the background and the result is explained in one sentence.
  The README starts with the party explanation; technical terms are introduced only after it.
- Why: the app and README must be understandable without knowing graph theory first, and easy to present.
- Test: `test_party_example_from_the_readme` checks the numbers used in the README and the app.

## 2026-11-26 — Dark theme and animations
- What: dark theme (`theme.py`, also for Matplotlib). Tab 1 animates each step (glow → new edges grow →
  the guest fades and his card pops up); a 60 fps loop redraws the canvas, colours fade with `theme.mix`.
  Tab 2: three choices only (graph, algorithm, Start), fixed run time per algorithm, numbers that count
  smoothly, and a bar chart of the out-degrees of the best order with a draggable threshold t.
  `Archive` keeps the out-degrees of stored orders so the app can draw them while the algorithm runs.
- Why: fewer options and a picture that moves make the idea visible without reading formulas.

## 2026-11-30 — Two tabs, slower animations, cleaner layout, study guide
- What: the app has two tabs only: "Festa" (`gui/party_tab.py`) and "Grafet e ESA" (`gui/graphs_tab.py`).
  The comparison and the official ESA check moved to the bottom of tab 2 (one line + one button), so
  `compare_tab.py` and `verify_tab.py` were removed. Animations are about twice as slow (3.5 s per guest).
  `demo_model.py` was renamed `party_model.py`. Unused `docs/images/` was removed, and `tasks.py plots`
  draws only the meaningful charts (hypervolume, time, Pareto fronts).
  New: `docs/Udhezuesi_Torso.pdf`, a 16-page study guide in Albanian (problem, algorithms, complexity
  best/worst time and space with reasons, likely questions with answers).
- Why: fewer screens and options are easier to present; the guide is for preparing the defence.

## 2026-11-30 — Complexity box in the party animation; all submissions checked
- What: tab 1 shows a "Kompleksiteti" box. During each step, first the TIME (pairs of friends checked,
  d·(d-1)/2), then the SPACE (edges kept in memory), then whether the step is the best case (0 work) or the
  worst case (most work of this order). Cards get a small "best" / "worst" tag. At the end it shows
  best O(n + m) / worst O(n³) time and best O(n + m) / worst O(n²) space. The numbers come from
  `Step.work`, `Game.edges_in_memory`, `Game.step_case` in `party_model.py` (tested).
  Clicking a card freezes the graph at that step (`view`), with its time, space and best/worst case;
  a second click (or ▶) goes back to the live animation.
- All 7 submission files in results/ (3 problems) were scored with the official ESA code: 20/20 vectors
  give exactly our fitness, problem ids and the challenge id are right, at most 20 vectors each.
- Why: the professor asks about best/worst time and space; seeing them during the animation makes it simple.
- Wording (same day): the app no longer talks about a "party" and "guests". Tab 1 uses the real terms:
  vertices 0..4, neighbours, new edges (fill), out-degree. The header names the course correctly:
  "Dizajni dhe Analiza e Algoritmeve".

## 2026-12-01 — Local search (improvement method), scaling, README complete
- What: `src/algorithms/local_search.py`. Phase 1 (40 % of the time): weighted greedy restarts, the order
  with the best score is the start. Phase 2: hill climbing with insertion moves (take one vertex out, put it
  at another position). Half of the moves take a vertex with the largest out-degree and move it later;
  the other half are random. Score = (hypervolume of the order's own curve, −Σ d²); equal scores are
  accepted (walk over plateaus). Every move is evaluated with the bitset evaluator.
- Why: the requirements ask for an improvement method on top of the constructive heuristics; insertion
  moves keep a valid permutation and are easy to explain.
- Result (10 s, seed 0): never worse than its start, but with the same total time it is slightly worse
  than weighted greedy (small 20 vs 19, medium 279 vs 276, large 499 = optimum for all). Reason: fewer
  greedy restarts, and one move rarely lowers the maximum of the dense core. Reported as it is.
- Scaling: measured the bitset evaluator on random graphs with m = 4n (n = 500 … 8000): ×2.2 per doubling
  for small n (Python's fixed cost per operation dominates), ×3–3.6 for n ≥ 4000 (approaching the ×4 of
  Θ(n²)). Min-degree time follows Σ d², not n (small vs medium graph: same n, 16× time).
- README sections 6–10 filled; README and the study guide now use vertices 0–4 instead of the party.
