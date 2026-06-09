# Repository Guidelines

## Project Structure & Module Organization
Core package code lives in `src/ai_text_analyzer/` and is split by responsibility (`cli.py`, `analyzer.py`, `normalizer.py`, `tokenizer.py`, `exporters.py`, `batch.py`, etc.).  
Tests are in `tests/` with fixtures under `tests/fixtures/`.  
Default stopword lists are in `stopwords/` (`fa.txt`, `en.txt`).  
Operational and deployment docs are in `docs/`, with release notes in `CHANGELOG.md`.

## Build, Test, and Development Commands
- `python3 -m pip install -e .` — install package in editable mode.
- `python3 -m pip install -e ".[dev]"` — install lint/type/coverage tooling.
- `PYTHONPATH=src python3 -m ai_text_analyzer.cli <input> --output <file>` — run CLI locally.
- `PYTHONPATH=src python3 -m unittest discover -s tests -v` — run test suite.
- `ruff check .` — run lint checks.
- `mypy` — run strict static type checks.
- `coverage run -m unittest discover -s tests -v && coverage report` — measure coverage (target: 80%+).
- `PYTHONPATH=src python3 scripts/benchmark.py tests/fixtures/mixed_fa_en.txt` — run benchmark.

## Coding Style & Naming Conventions
Use Python 3.10+ and keep code compatible with strict typing (`mypy` strict mode).  
Follow `ruff` defaults configured in `pyproject.toml` (`line-length = 88`, lint sets `E,F,I,B`).  
Use 4-space indentation, `snake_case` for functions/variables/modules, and clear module boundaries by feature.  
Keep CLI-facing behavior in `cli.py` and reusable logic in dedicated modules.

## Testing Guidelines
Testing uses built-in `unittest`; place tests in `tests/test_*.py`.  
Name test methods to describe behavior (for example, `test_batch_continues_on_file_error`).  
Use fixtures from `tests/fixtures/` for reproducible bilingual input cases.  
Before opening a PR, run unit tests, `ruff`, `mypy`, and coverage locally.

## Commit & Pull Request Guidelines
This workspace snapshot does not include `.git` history, so no enforceable local commit pattern can be derived here.  
Use clear, imperative commit messages (recommended: Conventional Commits, e.g., `feat(cli): add json log flag`).  
PRs should include: scope summary, testing evidence (commands + results), linked issue/ticket, and sample output when CLI behavior changes.

## Security & Configuration Tips
Do not commit sensitive text data or credentials; use `config.example.json` as the template for runtime config.  
For large or unknown inputs, prefer streaming mode (default), set `--max-input-bytes`, and log batch failures via `--batch-error-log`.
