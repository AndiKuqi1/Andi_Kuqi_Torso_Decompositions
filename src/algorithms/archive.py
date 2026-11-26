"""Shared by all algorithms: the Pareto archive and the time / stop check."""

from __future__ import annotations

import time

from torso.evaluator import hypervolume_pct, tradeoff_curve
from vsi.pareto import pareto_filter, select_best

SUBMISSION_LIMIT = 20       # the challenge accepts at most 20 decision vectors per problem


class Archive:
    """Non-dominated (width, t) points found so far, each with the order that produced it."""

    def __init__(self, n: int):
        self.n = n
        self.orders: list[list[int]] = []                    # orders we keep (items refer to them by index)
        self.degrees: list[list[int]] = []                   # out-degrees of each kept order (for the app)
        self.items: list[tuple[tuple[int, int], int]] = []   # ((width, t), index into self.orders)

    def add(self, order: list[int], degrees: list[int]) -> bool:
        """Add every trade-off point of one order. Returns True if the front improved.

        Time O(n + k log k) (curve + Pareto filter, k = points). The order is stored ONLY if it improved the
        front, so memory grows with the number of improvements, not with the number of orders tried."""
        k = len(self.orders)                                   # index the order WOULD get
        merged = pareto_filter(self.items + [(p, k) for p in tradeoff_curve(degrees)])
        if [p for p, _ in merged] == self.points():
            return False                                       # nothing new: keep the archive as it was
        self.orders.append(list(order))
        self.degrees.append(list(degrees))
        self.items = merged
        return True

    def best_degrees(self) -> list[int]:
        """Out-degrees of the order behind the point with the biggest torso (smallest t)."""
        return self.degrees[self.items[-1][1]] if self.items else []

    def points(self) -> list[tuple[int, int]]:
        return [p for p, _ in self.items]

    def hypervolume_pct(self) -> float:
        return hypervolume_pct(self.points(), self.n)

    def best_vectors(self, limit: int = SUBMISSION_LIMIT) -> list[list[int]]:
        """At most `limit` decision vectors, chosen greedily for the largest hypervolume."""
        chosen = select_best(self.items, limit, (self.n, self.n))
        return [self.orders[k] + [t] for (width, t), k in chosen]


def improved(meter, archive: Archive) -> None:
    """Report progress: hypervolume for the convergence chart, the current front for the GUI."""
    meter.front = archive.points()
    meter.best_degrees = archive.best_degrees()          # the app draws these as bars
    meter.record(archive.hypervolume_pct())


def keep_going(deadline: float, meter) -> bool:
    """True while there is time left and nobody pressed Stop (the GUI sets meter.stop = True)."""
    return time.perf_counter() < deadline and not getattr(meter, "stop", False)
