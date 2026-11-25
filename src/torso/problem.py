"""One problem instance, as the algorithms see it (our own evaluator — no pygmo / torch needed)."""

from __future__ import annotations

from dataclasses import dataclass

from torso import evaluator
from torso.graph import Graph, load_problem_graph, n_edges


@dataclass
class TorsoProblem:
    name: str
    adj: Graph

    @property
    def n(self) -> int:
        return len(self.adj)

    @property
    def m(self) -> int:
        return n_edges(self.adj)

    def degrees(self, order) -> list[int] | None:
        """Out-degree of every position (None if the order breaks the official 500 bound)."""
        return evaluator.elimination_degrees(self.adj, order)

    def fitness(self, x) -> list[int]:
        return evaluator.fitness(self.adj, x)

    def get_nobj(self) -> int:
        return 2


def load_problem(problem_id: str) -> TorsoProblem:
    return TorsoProblem(problem_id, load_problem_graph(problem_id))
