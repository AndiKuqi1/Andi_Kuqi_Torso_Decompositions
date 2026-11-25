"""Correctness of the graph loader and of our evaluator (without the official code)."""

import itertools
import random

import pytest

from torso.evaluator import (INVALID_WIDTH, elimination_degrees, elimination_degrees_reference, fitness,
                       hypervolume_pct, tradeoff_curve, width_at)
from torso.graph import graph_from_edges, load_graph

# Worked example from the official challenge page.
EXAMPLE_EDGES = [(0, 1), (0, 2), (1, 6), (2, 8), (3, 8), (3, 9), (4, 5), (4, 6), (4, 7)]
EXAMPLE_X = [0, 1, 2, 4, 5, 3, 6, 8, 9, 7, 6]


def random_graph(n, p, rng):
    return graph_from_edges([(u, v) for u, v in itertools.combinations(range(n), 2) if rng.random() < p], n)


def test_loader_reads_edge_list(tmp_path):
    f = tmp_path / "g.gr"
    f.write_text("0 1\n1 2\n\n2 0\n0 1\n", encoding="utf-8")     # duplicate edge and empty line
    adj = load_graph(f)
    assert adj == [{1, 2}, {0, 2}, {0, 1}]


def test_official_example_size_4_width_2():
    adj = graph_from_edges(EXAMPLE_EDGES)
    width, t = fitness(adj, EXAMPLE_X)
    assert (width, len(adj) - t) == (2, 4)                     # width 2, torso size 4


def test_tiny_example_by_hand():
    # path 0-1-2: eliminating 1 first creates the fill edge 0-2.
    adj = graph_from_edges([(0, 1), (1, 2)])
    assert elimination_degrees_reference(adj, [1, 0, 2]) == [2, 1, 0]
    assert elimination_degrees(adj, [1, 0, 2]) == [2, 1, 0]
    assert elimination_degrees(adj, [0, 1, 2]) == [1, 1, 0]   # no fill from the end of a path


@pytest.mark.parametrize("seed", range(300))
def test_fast_equals_reference(seed):
    rng = random.Random(seed)
    n = rng.randint(1, 25)
    adj = random_graph(n, rng.choice([0.1, 0.3, 0.6]), rng)
    order = list(range(n))
    rng.shuffle(order)
    assert elimination_degrees(adj, order, cap=None) == elimination_degrees_reference(adj, order)


def test_cap_gives_official_penalty():
    adj = graph_from_edges([(0, v) for v in range(1, 503)])    # a star: centre has degree 502
    centre_first = [0] + list(range(1, 503))
    assert elimination_degrees(adj, centre_first) is None
    assert fitness(adj, centre_first + [5]) == [INVALID_WIDTH, 5]
    leaves_first = list(range(1, 503)) + [0]
    assert fitness(adj, leaves_first + [0]) == [1, 0]


def test_invalid_vectors_are_penalised():
    adj = graph_from_edges(EXAMPLE_EDGES)
    assert fitness(adj, [0] * 10 + [3]) == [INVALID_WIDTH, 10]       # repeated vertex
    assert fitness(adj, EXAMPLE_X[:-1] + [10]) == [INVALID_WIDTH, 10]  # t out of range


def test_tradeoff_curve_matches_width_at_every_threshold():
    rng = random.Random(1)
    for _ in range(50):
        degrees = [rng.randint(0, 9) for _ in range(rng.randint(1, 30))]
        curve = tradeoff_curve(degrees)
        for w, t in curve:
            assert width_at(degrees, t) == w
        # every threshold is dominated by (or equal to) some curve point
        for t in range(len(degrees)):
            assert any(w <= width_at(degrees, t) and tc <= t for w, tc in curve)


def test_hypervolume_pct():
    assert hypervolume_pct([(0, 0)], 10) == 100.0
    assert hypervolume_pct([(5, 0)], 10) == 50.0
    assert hypervolume_pct([], 10) == 0.0
