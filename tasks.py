"""Project commands (run from the project folder, with .venv activated).

    python tasks.py app        open the app (GUI)
    python tasks.py setup      install the packages in requirements.txt
    python tasks.py data       download the three official graphs + the official ESA scorer
    python tasks.py test       run all tests (must stay green)
    python tasks.py run        all algorithms on all graphs -> results/ (options: --budget 30 --seed 1 ...)
    python tasks.py plots      charts from results/ -> results/*.png
    python tasks.py report     copy charts to docs/figures and refresh the results table in README.md
    python tasks.py check      progress of docs/REQUIREMENTS.md + next step
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]     # our code + the VSI helper library
os.chdir(ROOT)
for stream in (sys.stdout, sys.stderr):                       # ✅ and progress bars in Windows terminals
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def app(_):
    from gui.app import main
    main()


def setup(_):
    sys.exit(subprocess.call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"]))


def data(_):
    from vsi import data as d
    for path in d.download(ROOT):
        print(path.relative_to(ROOT))


def test(args):
    sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q", *args]))


def run(args):
    from run import main
    main(args)


def plots(_):
    """Only the charts that mean something for this problem (the library can draw many more)."""
    from vsi import plots as p
    for old in p.RESULTS.glob("*.png"):
        old.unlink()
    outs = [p.metric_bars("hypervolume_pct"), p.scaling("seconds"), *p.pareto_fronts()]
    for path in outs:
        print(path)


def report(_):
    from vsi import progress, report as r
    progress.auto_tick("docs/REQUIREMENTS.md", progress.facts(ROOT))
    print(r.update(ROOT))


def check(_):
    from vsi.check import check as run_check
    run_check("docs/REQUIREMENTS.md")


COMMANDS = {f.__name__: f for f in (app, setup, data, test, run, plots, report, check)}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(1)
    COMMANDS[sys.argv[1]](sys.argv[2:])
