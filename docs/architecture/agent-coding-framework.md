# BRAVE agent coding framework

This page defines the reference map that an agent must follow before code edits.

## Purpose

Use this page to find the required architecture and coding-rule documents in one path.

## Required reading order

1. Read [../../AGENTS.md](../../AGENTS.md).
2. Read [../AGENTS.md](../AGENTS.md).
3. Read [./core-extensions.md](./core-extensions.md).
4. Read [./engine.md](./engine.md).
5. Read [./tui.md](./tui.md).
6. Read [./foundational-extensions.md](./foundational-extensions.md).
7. Read [./extension-authoring-rules.md](./extension-authoring-rules.md).
8. Read [../specs/agent-coding-execution-rules.md](../specs/agent-coding-execution-rules.md).
9. If touching examples, read [../../examples/extensions/AGENTS.md](../../examples/extensions/AGENTS.md).

## Mandatory implementation checks

- Keep one class per Python file.
- Keep extension view assets in `src/<screen_family>/`.
- Keep plugin directory shape aligned with [./core-extensions.md](./core-extensions.md).
- Keep service-provider extensions output-free during normal startup.
- Keep shell-owned UI chrome in TUI runtime ownership.

## Mandatory validation gates

- `uv run --system-certs ruff check src tests`
- `uv run --system-certs pytest -q`

Run broader gates when extension/example paths change:

- `uv run --system-certs ruff check src tests extensions examples`
