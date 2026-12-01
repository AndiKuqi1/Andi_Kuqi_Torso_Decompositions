"""Our optimisers. Each one: fn(problem, budget_seconds, meter, rng) -> at most 20 vectors [p1, …, pn, t].

Rules for every algorithm
- meter.count() once per elimination order it builds (one order = a whole curve of trade-offs),
- improved(meter, archive) whenever the Pareto front gets better (-> convergence chart, live GUI),
- stop when keep_going(deadline, meter) is False (time is up or Stop was pressed).
"""

from algorithms.archive import SUBMISSION_LIMIT
from algorithms.greedy import min_degree, weighted_greedy
from algorithms.local_search import local_search
from algorithms.random_search import random_search

ALGORITHMS = {
    "random_search": random_search,
    "min_degree": min_degree,
    "weighted_greedy": weighted_greedy,
    "local_search": local_search,
}

# Short descriptions (shown in the app).
DESCRIPTIONS = {
    "random_search": "Baseline: random orders. Shows why a strategy is needed.",
    "min_degree": "Classic greedy: always eliminate the vertex with the fewest neighbours. One run.",
    "weighted_greedy": "Our variant: score = degree + alpha * original degree, random ties, many runs.",
    "local_search": "Improvement: start from the best weighted greedy order, then move one vertex at a time; "
                    "keep a move if the order is not worse.",
}

__all__ = ["ALGORITHMS", "DESCRIPTIONS", "SUBMISSION_LIMIT"]
