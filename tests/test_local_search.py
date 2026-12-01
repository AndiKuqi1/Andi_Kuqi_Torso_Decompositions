"""Local search: its moves keep a permutation, its score is right, and it is never worse than its start."""

import itertools
import random

import pytest

from algorithms.greedy import ALPHAS, greedy_order
from algorithms.local_search import local_search, order_score, pick_move
from torso.evaluator import fitness, hypervolume_pct, tradeoff_curve
from torso.graph import graph_from_edges
from torso.problem import TorsoProblem
from vsi.measure import Meter


def random_problem(seed, n=25, p=0.2):
    rng = random.Random(seed)
    edges = [(u, v) for u, v in itertools.combinations(range(n), 2) if rng.random() < p]
    return TorsoProblem("test", graph_from_edges(edges, n))


def test_order_score():
    degrees = [2, 2, 1, 1, 0]                                     # the small example graph, good order
    hv, minus_work = order_score(degrees, 5)
    assert hv == hypervolume_pct(tradeoff_curve(degrees), 5)
    assert minus_work == -(4 + 4 + 1 + 1)
    assert order_score(None, 5) < order_score([4, 3, 2, 1, 0], 5)  # invalid order is the worst


@pytest.mark.parametrize("seed", range(20))
def test_moves_stay_inside_the_order(seed):
    rng = random.Random(seed)
    degrees = [rng.randint(0, 5) for _ in range(12)]
    for _ in range(50):
        i, j = pick_move(degrees, rng)
        assert 0 <= i < 12 and 0 <= j < 12
        order = list(range(12))
        order.insert(j, order.pop(i))
        assert sorted(order) == list(range(12))                  # still a permutation


@pytest.mark.parametrize("seed", range(5))
def test_local_search_is_not_worse_than_greedy(seed):
    problem = random_problem(seed)
    vectors = local_search(problem, 0.3, Meter(), random.Random(seed))
    assert 1 <= len(vectors) <= 20
    points = [tuple(fitness(problem.adj, x)) for x in vectors]
    for x in vectors:
        assert sorted(x[:-1]) == list(range(problem.n))
    _, start = greedy_order(problem.adj, ALPHAS[0], random.Random(seed))
    best_full_width = min(w for w, t in points if t == 0)
    assert best_full_width <= max(start)                          # at least as good as one greedy order
