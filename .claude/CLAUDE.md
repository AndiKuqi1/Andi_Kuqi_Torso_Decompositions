# Torso Decompositions — instructions for AI agents

University project (Algorithm Design & Analysis) by Andi Kuqi. Reply in Albanian unless asked otherwise.
The student must be able to explain every line at the defense: keep code simple and commented.

## Layout
- `src/torso/` the problem: graph loader, evaluator (reference + fast bitset version), lower bounds, official scorer loader
- `src/algorithms/` one file per algorithm; register in `src/algorithms/__init__.py` (ALGORITHMS + DESCRIPTIONS)
- `src/gui/` Tkinter app (`python app.py`); `src/run.py` experiments; `tests/` pytest
- `tools/vsi/` helper library (measuring, experiments, plots, report) — do not edit, import from it
- `docs/PROBLEM.md`, `docs/REQUIREMENTS.md` (definition of done), `docs/DECISIONS.md` (design log)

## Commands (activate .venv first)
`python tasks.py test | run | plots | report | check | app`

## Rules
1. Core algorithms are implemented here, not imported from solver libraries.
2. Every algorithm: `fn(problem, budget, meter, rng) -> <= 20 vectors`; `meter.count()` per order built,
   `improved(meter, archive)` on improvement, loop while `keep_going(deadline, meter)`.
3. Every evaluator / algorithm change needs a correctness test; `python tasks.py test` must stay green.
4. New or changed algorithm: entry in docs/DECISIONS.md + README section (idea, pseudocode, complexity).
5. Tick docs/REQUIREMENTS.md only when done and verified. Never commit data/, official/, results/, .venv/.
6. Keep the README "Mjetet e përdorura" (tools used) section true.
