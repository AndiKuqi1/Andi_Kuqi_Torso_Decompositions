"""Reading the challenge graphs.

A graph file (`.gr`) is an edge list: one line `u v` per edge, vertices numbered 0 … n-1.
We store the graph as an *adjacency list*: `adj[v]` is the set of neighbours of vertex v.

Why sets? The elimination game asks "is w a neighbour of v?" and "add all of N(v) to N(w)" all the time;
a Python set does the first in O(1) and the second in O(|N(v)|).
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]      # project folder

# Official problem id  ->  graph file downloaded by `python tasks.py data`
GRAPH_FILES = {
    "small-graph": ROOT / "data" / "spoc3" / "torso" / "easy.gr",
    "medium-graph": ROOT / "data" / "spoc3" / "torso" / "medium.gr",
    "large-graph": ROOT / "data" / "spoc3" / "torso" / "hard.gr",
}

Graph = list[set[int]]


def graph_from_edges(edges, n: int | None = None) -> Graph:
    """Build the adjacency list. n = number of vertices (default: largest id + 1, like the official code)."""
    edges = list(edges)
    if n is None:
        n = 1 + max(max(u, v) for u, v in edges) if edges else 0
    adj: Graph = [set() for _ in range(n)]
    for u, v in edges:
        if u == v:
            continue                      # a self-loop is not an edge of a simple graph
        adj[u].add(v)
        adj[v].add(u)
    return adj


def load_graph(path: str | Path) -> Graph:
    """Read a `.gr` edge-list file. Time O(n + m), space O(n + m)."""
    edges = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 2:           # skip empty lines
                edges.append((int(parts[0]), int(parts[1])))
    return graph_from_edges(edges)


def load_problem_graph(problem_id: str) -> Graph:
    path = GRAPH_FILES[problem_id]
    if not path.exists():
        raise SystemExit(f"Graph file missing ({path.name}): run `python tasks.py data`.")
    return load_graph(path)


def n_edges(adj: Graph) -> int:
    return sum(len(a) for a in adj) // 2
