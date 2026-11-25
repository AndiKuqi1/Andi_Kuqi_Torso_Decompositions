"""The step-by-step demo shows exactly what the evaluator computes."""

import random

import pytest

from gui.demo_model import (EXAMPLE_ORDER, EXAMPLE_T, example_graph, grid_graph, parse_order, play,
                            random_demo_graph)
from torso.evaluator import elimination_degrees_reference, fitness


def test_demo_reproduces_the_official_example():
    game = play(example_graph(), EXAMPLE_ORDER)
    assert game.torso(EXAMPLE_T) == [6, 8, 9, 7]
    assert game.width(EXAMPLE_T) == 2
    assert fitness(example_graph(), EXAMPLE_ORDER + [EXAMPLE_T]) == [2, EXAMPLE_T]


@pytest.mark.parametrize("seed", range(30))
def test_demo_degrees_equal_the_evaluator(seed):
    rng = random.Random(seed)
    adj = random_demo_graph(12, seed) if seed % 2 else grid_graph()
    order = rng.sample(range(len(adj)), len(adj))
    game = play(adj, order)
    assert game.degrees() == elimination_degrees_reference(adj, order)
    for step in game.steps:                       # fill edges join two out-neighbours of the eliminated vertex
        for a, b in step.fill:
            assert a in step.out_neighbours and b in step.out_neighbours


def test_demo_graphs_are_connected():
    for adj in (example_graph(), random_demo_graph(12, 5), grid_graph()):
        seen, stack = {0}, [0]
        while stack:
            for u in adj[stack.pop()]:
                if u not in seen:
                    seen.add(u)
                    stack.append(u)
        assert len(seen) == len(adj)


def test_parse_order():
    assert parse_order("2, 0 1", 3) == [2, 0, 1]
    with pytest.raises(ValueError):
        parse_order("0 0 1", 3)
    with pytest.raises(ValueError):
        parse_order("0 1", 3)
