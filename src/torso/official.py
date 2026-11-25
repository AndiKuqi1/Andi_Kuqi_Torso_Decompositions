"""The OFFICIAL ESA scorer (official/<problem id>.py, downloaded by `python tasks.py data`).

We do not use it to run experiments (it is slow: an n x n torch matrix and O(n^2) work per vertex).
We use it only in tests, as the referee that our own evaluator must agree with.

It needs numpy, torch and loguru. It also imports `pygmo`, but only uses it in plot() and combine_scores(),
never in fitness(). pygmo has no Windows / Python 3.14 package, so `load_udp` puts an empty stand-in module
in its place: fitness() is then exactly the official code.
"""

from __future__ import annotations

import os
import sys
import types
from pathlib import Path

from vsi.data import udp_path
from vsi.esa import load_module

ROOT = Path(__file__).resolve().parents[2]      # project folder

CHALLENGE = "spoc-3-torso-decompositions"                   # id used in submission files
PROBLEM_IDS = ["small-graph", "medium-graph", "large-graph"]  # official problem ids (docs/PROBLEM.md)


def udp_file(problem_id: str) -> Path:
    return udp_path(problem_id, ROOT)


def load_udp(problem_id: str):
    """The official `udp` object for one problem (SystemExit / ImportError with a clear message otherwise)."""
    path = udp_file(problem_id)
    if not path.exists():
        raise SystemExit(f"Official evaluation code missing ({path.name}): run `python tasks.py data`.")
    try:
        import pygmo  # noqa: F401  (the real one, if installed)
    except ImportError:
        sys.modules["pygmo"] = types.ModuleType("pygmo")   # stand-in, see module docstring
    cwd = os.getcwd()
    os.chdir(ROOT)                    # the official code opens data/... relative to the project root
    try:
        return load_module(path).udp
    finally:
        os.chdir(cwd)
