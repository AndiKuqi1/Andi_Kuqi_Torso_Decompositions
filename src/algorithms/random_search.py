"""Baseline: random elimination orders until the time budget runs out.

Pseudocode
    archive = empty
    repeat until time is up:
        order = uniformly random permutation          (Fisher–Yates shuffle, O(n))
        d = out-degrees of order                        (one fast simulation)
        if some d > 500: discard                        (official penalty)
        archive.add(every (width, t) point of d)        (suffix maxima, O(n))
    return the <= 20 archive points with the largest hypervolume

Time per iteration: O(n) + one simulation (O((n + m) * n/64)). Space: O(n * n/64) for the simulation
plus the archive (only orders that improved the front are stored).
Purpose: the bar every real algorithm must beat.
"""

from __future__ import annotations

import time

from algorithms.archive import Archive, improved, keep_going


def random_search(problem, budget_seconds, meter, rng):
    archive = Archive(problem.n)
    order = list(range(problem.n))
    deadline = time.perf_counter() + budget_seconds
    while keep_going(deadline, meter):
        rng.shuffle(order)
        degrees = problem.degrees(order)
        meter.count()
        if degrees is None:              # breaks the 500 bound -> worthless
            continue
        if archive.add(order, degrees):
            improved(meter, archive)
    return archive.best_vectors()
