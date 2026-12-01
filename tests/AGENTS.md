# DOX: tests

## Purpose
Pytest suite for the core, the SDKs, the bin scripts, and the repo-wide policy checks.

## Local Contracts
- Each extension and example owns its tests in `<owner>/tests/`. Do not add extension tests here.
- Add each new owner `tests/` folder and its `src/` folder to `testpaths` and `pythonpath` in the root `pyproject.toml`.
- Group tests by owning package. Mirror the layout of `src/brave/core/` under `tests/core/`.
- Do not add `__init__.py` files under `tests/`.
- Use `tests/bin/` for shell scripts. Use fake executables in place of real runtimes.
- Assert documented contracts. Do not assert on private helper output.
- Do not share mutable state between tests. Use fixtures.
- Use fake objects for the TUI runtime, the context, and capability callers. Do not call a live host in unit tests.
- Name each new file `test_<topic>.py`.
- Keep one class per Python file. Put test helper classes (fakes, stubs, test apps) in `tests/doubles/<area>/<class_snake>.py`. Import them as `doubles.<area>.<module>`. The root `pyproject.toml` `pythonpath` adds `tests/` to `sys.path`.
- Keep doubles that one owner uses in `<owner>/tests/doubles/<area>/`. Keep doubles that several owners use in `tests/doubles/`.
- Extension tests use their own `doubles/` folder. That folder follows the same one-class-per-file rule.
- SLF001 (private access) is ignored in test paths by the `[tool.ruff.lint.per-file-ignores]` policy in `pyproject.toml`. This covers `tests/**` and `extensions/**/tests/**`.
- `# noqa` comments are forbidden in test paths. Fix the code instead. Do not add a per-file ignore unless this file gives the reason.

## Verification
- `uv run --system-certs pytest -q`
- `uv run --system-certs --with mcp==2.3.0 --with-editable extensions/brave-mcp pytest -q extensions/brave-mcp/tests`
- `uv run --system-certs ruff check src tests extensions examples`
