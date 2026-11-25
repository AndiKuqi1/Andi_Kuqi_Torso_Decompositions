"""The whole pipeline runs end to end on a tiny graph and returns valid submissions."""

import random

from algorithms import ALGORITHMS, SUBMISSION_LIMIT
from torso.evaluator import INVALID_WIDTH
from torso.graph import graph_from_edges
from torso.problem import TorsoProblem
from run import score
from vsi.measure import Meter


def test_every_algorithm_returns_valid_vectors(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)                       # score() writes results/ here
    rng = random.Random(0)
    edges = [(u, v) for u in range(30) for v in range(u + 1, 30) if rng.random() < 0.15]
    problem = TorsoProblem("small-graph", graph_from_edges(edges, 30))
    for name, algo in ALGORITHMS.items():
        meter = Meter()
        vectors = algo(problem, 0.3, meter, random.Random(1))
        assert 1 <= len(vectors) <= SUBMISSION_LIMIT, name
        for x in vectors:
            assert sorted(x[:-1]) == list(range(30))
            assert problem.fitness(x)[0] < INVALID_WIDTH
        assert meter.evaluated > 0
        row = score("small-graph", problem, {"algorithm": name, "vectors": vectors})
        assert 0 < row["hypervolume_pct"] <= 100
        assert (tmp_path / "results" / f"submission_small-graph_{name}.json").exists()
