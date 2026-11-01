# Agent coding execution rules

Status: active  
Scope: all code-editing sessions in this repository

## Purpose

Use this page as the mandatory execution contract for coding agents.  
Pair this page with [../architecture/agent-coding-framework.md](../architecture/agent-coding-framework.md).

## Required read order

1. [../../AGENTS.md](../../AGENTS.md)
2. [../AGENTS.md](../AGENTS.md)
3. [../architecture/core-extensions.md](../architecture/core-extensions.md)
4. nearest child `AGENTS.md` for touched paths

## Mandatory coding rules

- Fix the root cause.
- Keep changes surgical.
- Keep behavior stable unless the task asks for behavior change.
- Keep one class per Python file.
- Reuse existing modules before adding abstractions.
- Keep type hints complete on new and changed Python code.
- Keep extension runtime screen assets in `src/<screen_family>/`.
- Keep extension entry points importable from `src/`.
- Keep error handling explicit; do not add silent fallback behavior.

## Extension and example packaging rules

- Each plugin folder must keep this shape:
  - `extension.yaml`
  - `config.yaml`
  - `src/`
  - `resources/help/README.md`
  - `docs/`
  - `tests/`
  - `workflows/`
- Keep screen family assets bundled with their controller/model/cli modules in `src/<screen_family>/`.

## Mandatory handoff rules

- List every changed file.
- List every command used for verification.
- State behavior guarantees that stayed unchanged.
- State follow-up work explicitly (`none` when there is no follow-up).
- Keep docs and AGENTS text synchronized with any structural or contract changes.

## Mandatory validation rules

Run both before closeout:

- `uv run --system-certs ruff check src tests`
- `uv run --system-certs pytest -q`

Run broader gates when `extensions/` or `examples/` changes:

- `uv run --system-certs ruff check src tests extensions examples`
- `uv run --system-certs pytest -q tests/extensions`

## Closeout checklist

1. Re-check changed paths against AGENTS hierarchy.
2. Re-check extension/example folder layout against [../architecture/core-extensions.md](../architecture/core-extensions.md).
3. Re-check docs and specs links.
4. Run required validations.
5. Report evidence.
