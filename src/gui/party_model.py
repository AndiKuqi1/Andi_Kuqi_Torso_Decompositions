"""The logic behind the step-by-step demo (no drawing here, so it can be tested).

`play(adj, order)` plays the elimination game and records, for every step, which vertex is eliminated,
its remaining neighbours (= its out-neighbours, they come later in the order) and the fill edges it creates.
"""

from __future__ import annotations

import itertools
import random
from dataclasses import dataclass, field

from torso.graph import Graph, graph_from_edges

# The small graph used to explain the problem (tab 1 of the app), vertices 0..4:
#    0 --- 1
#    |     |
#    2 --- 3 --- 4
PARTY_NAMES = "01234"                        # labels of the 5 vertices
PARTY_EDGES = [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4)]
PARTY_GOOD_ORDER = [0, 1, 2, 3, 4]          # 0, 1, 2, 3, 4  -> width 2
PARTY_BAD_ORDER = [3, 0, 1, 2, 4]           # 3 goes first   -> 3 new edges, width 3

# Worked example of the official challenge page: x = [0,1,2,4,5,3,6,8,9,7, t=6] -> torso size 4, width 2.
EXAMPLE_EDGES = [(0, 1), (0, 2), (1, 6), (2, 8), (3, 8), (3, 9), (4, 5), (4, 6), (4, 7)]
EXAMPLE_ORDER = [0, 1, 2, 4, 5, 3, 6, 8, 9, 7]
EXAMPLE_T = 6


@dataclass
class Step:
    position: int                      # i: the i-th vertex of the order (0-based)
    vertex: int
    out_neighbours: list[int]          # remaining neighbours when it is eliminated
    fill: list[tuple[int, int]]        # edges added by this elimination

    @property
    def degree(self) -> int:
        return len(self.out_neighbours)

    @property
    def work(self) -> int:
        """Time of this step: every pair of remaining friends is checked once = d·(d-1)/2 pairs."""
        return self.degree * (self.degree - 1) // 2


@dataclass
class Game:
    adj: Graph
    order: list[int]
    steps: list[Step] = field(default_factory=list)

    @property
    def n(self) -> int:
        return len(self.adj)

    def degrees(self) -> list[int]:
        return [s.degree for s in self.steps]

    def width(self, t: int) -> int:
        return max((s.degree for s in self.steps[t:]), default=0)

    def torso(self, t: int) -> list[int]:
        return self.order[t:]

    def fill_until(self, k: int) -> list[tuple[int, int]]:
        """All fill edges created by the first k eliminations."""
        return [e for s in self.steps[:k] for e in s.fill]

    def edges_in_memory(self, k: int) -> int:
        """Space after k steps: the original edges + the new edges made so far."""
        original = sum(len(a) for a in self.adj) // 2
        return original + len(self.fill_until(k))

    def step_case(self, i: int) -> str:
        """'best' = step i costs no work, 'worst' = step i costs the most work of this order, else 'middle'."""
        work = [s.work for s in self.steps]
        if work[i] == 0:
            return "best"
        return "worst" if work[i] == max(work) else "middle"

    def all_edges(self) -> list[tuple[int, int, bool]]:
        """(u, v, is_fill) for the original and all fill edges."""
        original = [(u, v, False) for u in range(self.n) for v in self.adj[u] if u < v]
        return original + [(u, v, True) for u, v in self.fill_until(self.n)]


def play(adj: Graph, order: list[int]) -> Game:
    g = [set(a) for a in adj]
    game = Game(adj, list(order))
    for i, v in enumerate(order):
        nbrs = sorted(g[v])
        fill = [(a, b) for a, b in itertools.combinations(nbrs, 2) if b not in g[a]]
        for a, b in fill:
            g[a].add(b)
            g[b].add(a)
        for u in nbrs:
            g[u].discard(v)
        g[v] = set()
        game.steps.append(Step(i, v, nbrs, [(min(a, b), max(a, b)) for a, b in fill]))
    return game


# --------------------------------------------------------------------------- demo graphs
def party_graph() -> Graph:
    return graph_from_edges(PARTY_EDGES, len(PARTY_NAMES))


def example_graph() -> Graph:
    return graph_from_edges(EXAMPLE_EDGES, 10)


def random_demo_graph(n: int = 12, seed: int | None = None) -> Graph:
    """A connected random graph: a random tree plus a few extra edges."""
    rng = random.Random(seed)
    edges = {(rng.randrange(v), v) for v in range(1, n)}
    while len(edges) < n + n // 3:
        a, b = sorted(rng.sample(range(n), 2))
        edges.add((a, b))
    return graph_from_edges(edges, n)


def grid_graph(rows: int = 3, cols: int = 4) -> Graph:
    edges = [(r * cols + c, r * cols + c + 1) for r in range(rows) for c in range(cols - 1)]
    edges += [(r * cols + c, (r + 1) * cols + c) for r in range(rows - 1) for c in range(cols)]
    return graph_from_edges(edges, rows * cols)
