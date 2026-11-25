"""Greedy constructions: build the elimination order one vertex at a time.

1. min_degree — classic heuristic for treewidth: always eliminate a vertex with the fewest remaining
   neighbours. Its out-degree is exactly that number, so we greedily keep every step cheap.

2. weighted_greedy — OUR variant. The score of a vertex is
        current degree  +  alpha * original degree
   and ties are broken at random. alpha > 0 delays vertices that were hubs in the original graph
   (they tend to collect fill edges), alpha < 0 eliminates them early. We cycle through several alphas
   and random tie-breaks until the time budget ends; every order contributes its whole trade-off curve
   to the archive. (On the medium graph this lowered the full-graph width from 285 to about 264.)

Pseudocode (both)
    heap = all vertices keyed by score
    while vertices remain:
        v = vertex with the smallest score              (lazy heap: skip outdated entries)
        out-degree of v = |N(v)|;  stop if > 500
        make N(v) a clique (fill edges), delete v
        push the new score of every vertex in N(v)

Time: O(sum over steps of |N(v)|^2) set work + O(F log n) heap work (F = fill edges); for these graphs
seconds at most. Space: O(n + m + F). Unlike random orders, the out-degrees come for free (|N(v)| at
elimination), so no separate evaluation is needed — tests check they equal the evaluator's result.
"""

from __future__ import annotations

import heapq
import time

from algorithms.archive import Archive, improved, keep_going
from torso.evaluator import MAX_WIDTH

ALPHAS = [1.0, 0.0, 0.5, 2.0, 0.25, -0.25]     # weights tried by weighted_greedy, best ones first


def greedy_order(adj, alpha: float = 0.0, rng=None, cap: int | None = MAX_WIDTH):
    """Build one order. Returns (order, out_degrees), or (None, None) if an out-degree exceeds `cap`."""
    n = len(adj)
    g = [set(a) for a in adj]
    original = [len(a) for a in adj]
    tie = (lambda v: rng.random()) if rng else (lambda v: v)     # random or deterministic tie-break

    def score(v):
        return len(g[v]) + alpha * original[v]

    current = [score(v) for v in range(n)]
    heap = [(current[v], tie(v), v) for v in range(n)]
    heapq.heapify(heap)
    alive = [True] * n
    order, degrees = [], []
    while heap:
        s, _, v = heapq.heappop(heap)
        if not alive[v] or s != current[v]:
            continue                                     # outdated entry
        nbrs = g[v]
        if cap is not None and len(nbrs) > cap:
            return None, None
        order.append(v)
        degrees.append(len(nbrs))
        alive[v] = False
        for u in nbrs:                                   # fill: the neighbours become a clique
            g[u] |= nbrs
            g[u].discard(u)
            g[u].discard(v)
        for u in nbrs:
            current[u] = score(u)
            heapq.heappush(heap, (current[u], tie(u), u))
        g[v] = set()
    return order, degrees


def min_degree(problem, budget_seconds, meter, rng):
    """One deterministic min-degree order (ties: smallest vertex id)."""
    archive = Archive(problem.n)
    order, degrees = greedy_order(problem.adj)
    meter.count()
    if order is not None:
        archive.add(order, degrees)
        improved(meter, archive)
    return archive.best_vectors()


def weighted_greedy(problem, budget_seconds, meter, rng):
    """Repeat the weighted greedy with different alphas and random tie-breaks until time is up."""
    archive = Archive(problem.n)
    deadline = time.perf_counter() + budget_seconds
    run = 0
    while keep_going(deadline, meter):
        alpha = ALPHAS[run % len(ALPHAS)]
        order, degrees = greedy_order(problem.adj, alpha, rng)
        meter.count()
        run += 1
        if order is not None and archive.add(order, degrees):
            improved(meter, archive)
    return archive.best_vectors()
