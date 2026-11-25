"""Our evaluator must give EXACTLY the official ESA score on the real graphs.

Needs the official code (`python tasks.py data`) and numpy + torch + loguru (see requirements.txt).
Skipped with a clear reason otherwise.
"""

import random

import pytest

from torso import official as esa_problem
from torso.graph import GRAPH_FILES, load_graph
from torso.problem import load_problem


def official(problem_id):
    if not esa_problem.udp_file(problem_id).exists() or not GRAPH_FILES[problem_id].exists():
        pytest.skip("official code / graphs not downloaded yet: python tasks.py data")
    try:
        return esa_problem.load_udp(problem_id)
    except ImportError as exc:
        pytest.skip(f"official code needs a package: {exc} (see requirements.txt)")


def degree_order(adj):
    """A reasonable order (low original degree first) so the big graphs stay under the 500 bound."""
    return sorted(range(len(adj)), key=lambda v: len(adj[v]))


@pytest.mark.parametrize("problem_id", esa_problem.PROBLEM_IDS)
def test_same_size_as_official(problem_id):
    udp = official(problem_id)
    assert int(udp.n_nodes) == load_problem(problem_id).n


@pytest.mark.parametrize("problem_id", esa_problem.PROBLEM_IDS)
def test_same_fitness_as_official(problem_id):
    udp = official(problem_id)
    prob = load_problem(problem_id)
    n = prob.n
    rng = random.Random(42)
    shuffled = list(range(n))
    rng.shuffle(shuffled)
    orders = [degree_order(prob.adj), shuffled]          # shuffled breaks the bound on medium/large graphs
    for order in orders:
        for t in (0, rng.randrange(n), n - 5):
            x = order + [t]
            ours = prob.fitness(x)
            theirs = [int(v) for v in udp.fitness(x)]
            assert ours == theirs, (problem_id, t)


def test_official_example_with_official_code(tmp_path):
    """The official code itself confirms the worked example (size 4, width 2)."""
    udp = official("small-graph")
    import torch
    adj = load_graph_from_text(tmp_path, "0 1\n0 2\n1 6\n2 8\n3 8\n3 9\n4 5\n4 6\n4 7\n")
    udp.n_nodes = len(adj)
    udp.graph = torch.zeros((udp.n_nodes, udp.n_nodes), dtype=torch.bool)
    for u, nbrs in enumerate(adj):
        for v in nbrs:
            udp.graph[u, v] = True
    assert [int(v) for v in udp.fitness([0, 1, 2, 4, 5, 3, 6, 8, 9, 7, 6])] == [2, 6]


def load_graph_from_text(tmp_path, text):
    f = tmp_path / "example.gr"
    f.write_text(text, encoding="utf-8")
    return load_graph(f)
