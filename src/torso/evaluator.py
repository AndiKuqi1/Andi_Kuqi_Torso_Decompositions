"""Scoring a solution x = [p1, …, pn, t]  ->  [width, t]   (both objectives are minimised).

Vocabulary
----------
- order (permutation): the order in which vertices are *eliminated*.
- eliminating v: connect all its remaining neighbours to each other (fill edges), then delete v.
  The number of remaining neighbours at that moment is v's *out-degree* ("degree at elimination").
- torso: the last n - t vertices of the order.  width = largest out-degree inside the torso.
- the official rule: if ANY vertex (torso or not) has out-degree > 500, the solution gets width 501.

Two implementations of the same thing
-------------------------------------
1. `elimination_degrees_reference` — the elimination game written literally (easy to trust).
2. `elimination_degrees`           — our fast version (elimination tree + bitsets). Tests check that
   both always give the same answer, and that both agree with the official ESA scorer.

Key observation (used by every algorithm): one simulation of an order gives the out-degree d[i] of every
position i, so the width for EVERY threshold t is just the suffix maximum  max(d[t:]).
=> one O(simulation) gives the whole curve of n trade-offs, not just one point.
"""

from __future__ import annotations

from torso.graph import Graph

MAX_WIDTH = 500                   # official sanity bound on the out-degree
INVALID_WIDTH = MAX_WIDTH + 1     # what the official scorer gives to orders that break the bound


def is_permutation(order, n: int) -> bool:
    return len(order) == n and set(order) == set(range(n))


# --------------------------------------------------------------------------- 1. reference (literal) version
def elimination_degrees_reference(adj: Graph, order) -> list[int]:
    """Out-degree of each position, by playing the elimination game literally.

    Time O(sum over v of deg(v)^2) in the filled graph, space O(n + m + fill).
    Does not stop at 500 (it is only used on small inputs and in tests)."""
    g = [set(a) for a in adj]                 # copy: we add fill edges and delete vertices
    degrees = []
    for v in order:
        nbrs = g[v]                           # remaining neighbours = later in the order
        degrees.append(len(nbrs))
        for u in nbrs:                        # make the neighbourhood a clique ...
            g[u] |= nbrs
            g[u].discard(u)
            g[u].discard(v)                   # ... and delete v
        g[v] = set()
    return degrees


# --------------------------------------------------------------------------- 2. fast version
def elimination_degrees(adj: Graph, order, cap: int | None = MAX_WIDTH) -> list[int] | None:
    """Same result as the reference version, much faster. Returns None as soon as a degree exceeds `cap`.

    Idea (classic "symbolic elimination" from sparse matrix factorisation):
      Number the vertices by their position. Row R[i] = bitset of the LATER neighbours of position i
      (original edges + fill edges).  When i is eliminated, its later neighbours become a clique.
      Let p = the smallest position in R[i] (the "parent" of i).  Instead of adding all the clique edges,
      we only add R[i] - {p} to R[p]:
        * edges p–w (w in R[i]) are exactly what p needs;
        * edges w1–w2 between two later vertices will be created anyway when p is eliminated,
          because then w1 and w2 are both in R[p].
      So each step is ONE bitset OR instead of |R[i]|^2 edge insertions.

    Time O((n + m) * n/64) word operations (Python ints are bitsets of up to n bits = n/64 machine words;
    building each row ORs one bit per edge, each elimination step does one OR + one bit count).
    The same for every order (best = worst), except that it stops early when a degree exceeds the cap.
    Space O(n * n/64) words.
    """
    n = len(order)
    pos = [0] * n
    for i, v in enumerate(order):
        pos[v] = i
    rows = [0] * n                                  # rows[i] = bitset of later neighbours of position i
    for i, v in enumerate(order):
        r = 0
        for u in adj[v]:
            if pos[u] > i:
                r |= 1 << pos[u]
        rows[i] = r
    degrees = [0] * n
    for i in range(n):
        r = rows[i]
        d = r.bit_count()
        if cap is not None and d > cap:
            return None
        degrees[i] = d
        if r:
            lowest = r & -r                         # bit of the parent p (smallest later position)
            p = lowest.bit_length() - 1
            rows[p] |= r ^ lowest                   # pass the other later neighbours up to p
    return degrees


# --------------------------------------------------------------------------- from degrees to objectives
def width_at(degrees: list[int], t: int) -> int:
    """Width of the torso = positions t … n-1."""
    return max(degrees[t:], default=0)


def tradeoff_curve(degrees: list[int]) -> list[tuple[int, int]]:
    """All non-dominated (width, t) points of ONE order: for each width the smallest t reaching it. O(n)."""
    n = len(degrees)
    points = []
    best = 0
    for t in range(n - 1, -1, -1):                  # suffix maximum from the right
        best = max(best, degrees[t])
        if points and points[-1][0] == best:
            points[-1] = (best, t)                  # same width, bigger torso: replace
        else:
            points.append((best, t))
    return points                                   # widths increase, t decreases


def fitness(adj: Graph, x) -> list[int]:
    """Official objective vector [width, t] for x = [p1, …, pn, t] (with the official penalties)."""
    n = len(adj)
    x = [int(v) for v in x]
    order, t = x[:-1], x[-1]
    if not is_permutation(order, n) or not 0 <= t < n:
        return [INVALID_WIDTH, n]
    degrees = elimination_degrees(adj, order)
    if degrees is None:                             # some out-degree > 500: official penalty
        return [INVALID_WIDTH, t]
    return [width_at(degrees, t), t]


def hypervolume_pct(points, n: int) -> float:
    """Official quality measure: area dominated by the (width, t) points, reference point (n, n), in %."""
    from vsi.pareto import hypervolume
    return 100.0 * hypervolume([tuple(p) for p in points], (n, n)) / (n * n)
