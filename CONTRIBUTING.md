# Contributing

Create a Python 3.11+ virtual environment and install the checkout with `python -m pip install -e ".[dev]"`. Run `python -m pytest -q` before submitting a change. For reader or writer changes, also run `python examples/benchmark.py --per-sheet 25000` and record the environment, row count, elapsed time and peak RSS.

Use synthetic data for fixtures. Include a small regression case when changing reconciliation, alias priorities, formula handling, file admission or temporary file cleanup. Schema changes should explain the business meaning of each alias and show how competing headers are handled.

Before staging, inspect `git status --short --untracked-files=all`. After staging, inspect `git diff --cached --name-only` and `git diff --cached`. Keep passwords, workbook binaries and private logs local. Submit changes on a branch against main.
