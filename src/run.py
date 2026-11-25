"""Run every optimiser on every graph, score with our evaluator (checked against the official one in tests),
save metrics, Pareto fronts and ESA submission files.

    python tasks.py run                       all algorithms, all graphs, 10 s each
    python tasks.py run --budget 60 --problems medium-graph --algorithms random_search
"""

from __future__ import annotations

import argparse
import random

from vsi.esa import write_submission
from vsi.experiment import run_experiments

from algorithms import ALGORITHMS, SUBMISSION_LIMIT
from torso.evaluator import INVALID_WIDTH, hypervolume_pct
from torso.official import CHALLENGE, PROBLEM_IDS
from torso.problem import load_problem


def score(problem_id, problem, result) -> dict:
    """Quality of one run. `result` = {"algorithm": name, "vectors": [...]}."""
    vectors = result["vectors"]
    assert len(vectors) <= SUBMISSION_LIMIT, "an algorithm returned more than 20 vectors"
    # Re-score every vector from scratch: never trust an algorithm's own bookkeeping.
    fits = [problem.fitness(x) for x in vectors]
    valid = [f for f in fits if f[0] < INVALID_WIDTH]
    if vectors:
        write_submission(CHALLENGE, problem_id, [[int(v) for v in x] for x in vectors],
                         f"results/submission_{problem_id}_{result['algorithm']}.json")
    hv = round(hypervolume_pct(valid, problem.n), 3)
    return {
        "n": problem.n,
        "fitness": hv,                                    # = hypervolume %, bigger is better
        "hypervolume_pct": hv,
        "width_full_graph": min((w for w, t in valid if t == 0), default=None),
        "solutions": len(vectors),
        "_front": [[int(w), int(t)] for w, t in valid],   # -> Pareto chart (plain ints for JSON)
    }


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=float, default=10.0, help="seconds per optimiser per problem")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--problems", nargs="*", default=PROBLEM_IDS, choices=PROBLEM_IDS)
    parser.add_argument("--algorithms", nargs="*", default=list(ALGORITHMS), choices=list(ALGORITHMS))
    args = parser.parse_args(argv)

    instances = {p: load_problem(p) for p in args.problems}

    def runner(name):
        def run(problem, meter):
            vectors = ALGORITHMS[name](problem, args.budget, meter, random.Random(args.seed))
            return {"algorithm": name, "vectors": vectors}
        return run

    run_experiments({name: runner(name) for name in args.algorithms}, instances, score)


if __name__ == "__main__":
    main()
