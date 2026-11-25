"""Lower bounds: "no order can do better than this".

They bound the width of the WHOLE graph (threshold t = 0). For t = 0 the width of an order is the width of an
elimination ordering, and the best possible value is the treewidth of G. So any treewidth lower bound is a
lower bound for our first objective at t = 0. If a heuristic reaches the bound, that point is PROVEN optimal.

1. degeneracy  — repeatedly delete a vertex of minimum degree; the largest degree seen.
   Why it is a lower bound: take the subgraph H where every vertex has degree >= k (it exists for k = degeneracy).
   Whatever the order, the FIRST vertex of H to be eliminated still has all its >= k neighbours in H around,
   so its out-degree is >= k.
2. contraction degeneracy (minor-min-width, MMW) — the same, but instead of deleting the min-degree vertex v,
   contract it into its minimum-degree neighbour. Contraction gives a minor of G, and treewidth never grows
   when taking minors, so the bound stays valid — and it is usually stronger.
"""

from __future__ import annotations

import heapq

from torso.graph import Graph


def degeneracy(adj: Graph) -> int:
    """Time O((n + m) log n) with a lazy heap, space O(n + m)."""
    deg = [len(a) for a in adj]
    alive = [True] * len(adj)
    heap = [(d, v) for v, d in enumerate(deg)]
    heapq.heapify(heap)
    best = 0
    while heap:
        d, v = heapq.heappop(heap)
        if not alive[v] or d != deg[v]:
            continue                                  # outdated heap entry
        best = max(best, d)
        alive[v] = False
        for u in adj[v]:
            if alive[u]:
                deg[u] -= 1
                heapq.heappush(heap, (deg[u], u))
    return best


def contraction_degeneracy(adj: Graph) -> int:
    """Minor-min-width. Time O(sum of merged neighbourhood sizes * log n); in practice seconds on our graphs."""
    g = [set(a) for a in adj]
    alive = [True] * len(g)
    heap = [(len(a), v) for v, a in enumerate(g)]
    heapq.heapify(heap)
    best = 0
    remaining = len(g)
    while heap and remaining > 1:
        d, v = heapq.heappop(heap)
        if not alive[v] or d != len(g[v]):
            continue
        best = max(best, d)
        alive[v] = False
        remaining -= 1
        if not g[v]:
            continue
        u = min(g[v], key=lambda w: len(g[w]))        # the neighbour to contract v into
        for w in g[v]:
            g[w].discard(v)
            if w != u:                                 # every other neighbour of v becomes a neighbour of u
                g[w].add(u)
                g[u].add(w)
        for w in g[v]:
            heapq.heappush(heap, (len(g[w]), w))
        g[v] = set()
    return best


def lower_bound(adj: Graph) -> int:
    return max(degeneracy(adj), contraction_degeneracy(adj))
