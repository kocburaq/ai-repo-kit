# Testing and operation

## Install or build

- No build is required: `python install.py --target <project>`.
- Optional editable environment: `python -m pip install -e ".[dev,tree-sitter]"`.

## Test

- Standard library: `python -m unittest discover -s tests -v`.
- Optional pytest: `pytest`.
- Current local result (Python 3.14.7, Windows): 34 passed, 1 skipped (symlink privilege).

## Smoke checks

- `python -m compileall -q .`
- Install into a disposable directory, then run `.ai/scripts/index_repo.py`, `.ai/scripts/find_context.py`, `.ai/scripts/sync_context.py`, `.ai/scripts/validate.py`, and `.ai/scripts/doctor.py`.
- Benchmark: `python benchmarks/benchmark.py --repo <project> --query <term> --repeat 3`.
- Manual handoff: follow `docs/MANUAL_ACCEPTANCE.md`.
