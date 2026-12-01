"""The step-by-step demo shows exactly what the evaluator computes."""

import random

import pytest

from gui.party_model import (EXAMPLE_ORDER, EXAMPLE_T, PARTY_BAD_ORDER, PARTY_GOOD_ORDER, example_graph,
                            grid_graph, party_graph, play, random_demo_graph)
from torso.evaluator import elimination_degrees_reference, fitness


def test_demo_reproduces_the_official_example():
    game = play(example_graph(), EXAMPLE_ORDER)
    assert game.torso(EXAMPLE_T) == [6, 8, 9, 7]
    assert game.width(EXAMPLE_T) == 2
    assert fitness(example_graph(), EXAMPLE_ORDER + [EXAMPLE_T]) == [2, EXAMPLE_T]


def test_party_example_from_the_readme():
    good = play(party_graph(), PARTY_GOOD_ORDER)
    assert good.degrees() == [2, 2, 1, 1, 0] and good.width(0) == 2
    assert good.steps[0].fill == [(1, 2)]                       # A leaves: B and C get introduced
    bad = play(party_graph(), PARTY_BAD_ORDER)
    assert bad.steps[0].fill == [(1, 2), (1, 4), (2, 4)]        # D leaves first: 3 new edges
    assert bad.width(0) == 3
    assert good.width(2) == 1                                    # the first 2 guests are "free"


def test_party_work_space_and_cases():
    """The numbers shown in the 'Kompleksiteti' box of the app."""
    good = play(party_graph(), PARTY_GOOD_ORDER)
    assert [s.work for s in good.steps] == [1, 1, 0, 0, 0]       # d·(d-1)/2 pairs of friends
    assert [good.step_case(i) for i in range(5)] == ["worst", "worst", "best", "best", "best"]
    assert good.edges_in_memory(0) == 5 and good.edges_in_memory(5) == 6
    bad = play(party_graph(), PARTY_BAD_ORDER)
    assert bad.steps[0].work == 3 and bad.step_case(0) == "worst"
    assert bad.edges_in_memory(1) == 8                           # 5 old edges + 3 new ones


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
    for adj in (party_graph(), example_graph(), random_demo_graph(12, 5), grid_graph()):
        seen, stack = {0}, [0]
        while stack:
            for u in adj[stack.pop()]:
                if u not in seen:
                    seen.add(u)
                    stack.append(u)
        assert len(seen) == len(adj)
