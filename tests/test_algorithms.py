"""Greedy algorithms and lower bounds are correct on small graphs (checked by brute force)."""

import itertools
import random

import pytest

from algorithms.archive import Archive
from algorithms.greedy import greedy_order
from torso.bounds import contraction_degeneracy, degeneracy, lower_bound
from torso.evaluator import elimination_degrees_reference
from torso.graph import graph_from_edges


def random_graph(n, p, rng):
    return graph_from_edges([(u, v) for u, v in itertools.combinations(range(n), 2) if rng.random() < p], n)


def best_width_brute_force(adj):
    """Smallest possible full-graph width (= treewidth), trying all n! orders."""
    return min(max(elimination_degrees_reference(adj, order), default=0)
               for order in itertools.permutations(range(len(adj))))


@pytest.mark.parametrize("seed", range(60))
def test_greedy_degrees_match_the_evaluator(seed):
    rng = random.Random(seed)
    adj = random_graph(rng.randint(1, 30), rng.choice([0.1, 0.3, 0.5]), rng)
    for alpha in (0.0, 1.0, -0.25):
        order, degrees = greedy_order(adj, alpha, rng, cap=None)
        assert sorted(order) == list(range(len(adj)))
        assert degrees == elimination_degrees_reference(adj, order)


@pytest.mark.parametrize("seed", range(40))
def test_lower_bounds_never_exceed_the_optimum(seed):
    rng = random.Random(seed)
    adj = random_graph(rng.randint(2, 7), rng.choice([0.3, 0.5, 0.8]), rng)
    best = best_width_brute_force(adj)
    assert degeneracy(adj) <= best
    assert contraction_degeneracy(adj) <= best


def test_bounds_on_known_graphs():
    clique = graph_from_edges(list(itertools.combinations(range(6), 2)))      # K6: treewidth 5
    assert lower_bound(clique) == 5
    cycle = graph_from_edges([(i, (i + 1) % 8) for i in range(8)])           # cycle: treewidth 2
    assert degeneracy(cycle) == 2 and lower_bound(cycle) == 2
    grid = graph_from_edges([(r * 4 + c, r * 4 + c + 1) for r in range(4) for c in range(3)]
                            + [(r * 4 + c, (r + 1) * 4 + c) for r in range(3) for c in range(4)])
    assert degeneracy(grid) == 2 and degeneracy(grid) <= lower_bound(grid) <= 4   # 4x4 grid: treewidth 4


def test_archive_stores_only_orders_that_improve_the_front():
    archive = Archive(4)
    assert archive.add([0, 1, 2, 3], [2, 2, 1, 0])          # first order: always new
    assert not archive.add([3, 2, 1, 0], [2, 2, 1, 0])      # same curve: rejected, not stored
    assert len(archive.orders) == 1
    assert archive.add([1, 0, 2, 3], [1, 1, 1, 0])          # better width at t = 0: stored
    assert archive.points() == [(0, 3), (1, 0)]
    assert archive.best_degrees() == [1, 1, 1, 0]           # the order behind t = 0
    for vector in archive.best_vectors():                    # every vector points to a stored order
        assert vector[:-1] in archive.orders


def test_min_degree_is_optimal_on_a_tree():
    rng = random.Random(3)
    tree = graph_from_edges([(v, rng.randrange(v)) for v in range(1, 40)])
    order, degrees = greedy_order(tree)
    assert max(degrees) == 1                                                  # leaves first: no fill at all
