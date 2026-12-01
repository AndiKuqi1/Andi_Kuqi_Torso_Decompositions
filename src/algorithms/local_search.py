"""Improvement method: local search (hill climbing) that starts from a greedy order.

Idea
    Greedy builds a good order but never changes a decision. Local search takes that order and makes
    small changes ("moves"). A move takes ONE vertex out of the order and puts it at another position.
    We keep the change if the order is at least as good as before, otherwise we throw it away.

    Start: weighted greedy (several alphas, random ties) during the first 40 % of the time; the order with
    the best score is the start.
    Score of an order: first the hypervolume of its own (width, t) curve (the measure ESA uses), and when
    that is equal, the smaller sum of squared out-degrees (less fill work). Equal scores are also accepted:
    the order can then "walk" over flat areas instead of getting stuck.

    Which vertex do we move? Half of the time the "bottleneck": a vertex with the largest out-degree
    (it decides the width); it is moved LATER, where fewer of its neighbours are left. The other half a
    random vertex to a random position (so we also explore elsewhere).

Pseudocode
    order = best of the weighted greedy orders built in the first 40 % of the time
    score = (hv(order), -Σ d²)
    repeat until time is up:
        (i, j) = (position of a largest out-degree, random later position)   50 %
                 (random position, random position)                          50 %
        new = order with the vertex at i moved to j
        d = out-degrees of new                          (fast bitset evaluator)
        if score(d) >= score:  order, score = new, score(d);  archive.add(new, d)
    return the <= 20 best archive vectors

Complexity (n vertices, m edges, k = number of moves tried)
    one move:  O(n) to copy / move + one evaluation Θ((n + m)·n/64) + O(n log n) for the hypervolume
    time:      greedy starts (40 % of the budget) + k · Θ((n + m)·n/64)
               (best = worst for one move: the evaluator always simulates the whole order)
    space:     Θ(n²/64) for the evaluator's bitsets + O(n) for the current order + the archive
"""

from __future__ import annotations

import time

from algorithms.archive import Archive, improved, keep_going
from algorithms.greedy import ALPHAS, greedy_order
from torso.evaluator import hypervolume_pct, tradeoff_curve

START_SHARE = 0.4          # part of the time budget used to find a good start


def order_score(degrees, n: int) -> tuple[float, int]:
    """How good one order is (bigger = better), compared first by the first number:
    1. the hypervolume (%) of its own (width, t) curve,
    2. minus the sum of squared out-degrees (less total fill work = a smoother order; breaks ties).
    An invalid order (out-degree > 500) gets (-1, 0)."""
    if degrees is None:
        return (-1.0, 0)
    return (hypervolume_pct(tradeoff_curve(degrees), n), -sum(d * d for d in degrees))


def pick_move(degrees, rng) -> tuple[int, int]:
    """(from position, to position). Half the time we move a vertex with the largest out-degree."""
    n = len(degrees)
    if rng.random() < 0.5:                              # the bottleneck goes LATER (fewer neighbours left)
        top = max(degrees)
        i = rng.choice([p for p, d in enumerate(degrees) if d == top])
        return i, rng.randrange(i, n)
    return rng.randrange(n), rng.randrange(n)


def local_search(problem, budget_seconds, meter, rng):
    n = problem.n
    archive = Archive(n)
    deadline = time.perf_counter() + budget_seconds

    # phase 1 (START_SHARE of the time): weighted greedy restarts, keep the best order as the start
    order, degrees, score = None, None, (-1.0, 0)
    start_end = time.perf_counter() + START_SHARE * budget_seconds
    run = 0
    while keep_going(start_end, meter) or order is None:
        o, d = greedy_order(problem.adj, ALPHAS[run % len(ALPHAS)], rng)
        meter.count()
        run += 1
        if o is None:
            if run >= len(ALPHAS) and order is None:                # no valid greedy order at all
                break
            continue
        if archive.add(o, d):
            improved(meter, archive)
        if order_score(d, n) > score:
            order, degrees, score = o, d, order_score(d, n)

    # phase 2: local search from the best start
    while order is not None and keep_going(deadline, meter):
        i, j = pick_move(degrees, rng)
        if i == j:
            continue
        new = order[:]
        new.insert(j, new.pop(i))                                   # the move
        new_degrees = problem.degrees(new)
        meter.count()
        new_score = order_score(new_degrees, n)
        if new_score >= score:                                      # not worse: keep it
            order, degrees, score = new, new_degrees, new_score
            if archive.add(order, degrees):
                improved(meter, archive)
    return archive.best_vectors()
