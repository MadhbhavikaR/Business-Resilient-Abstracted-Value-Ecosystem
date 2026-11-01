# BRAVE execution specs

This folder contains implementation plans and stabilization specs used during execution work.

## Progressive disclosure map

### Level 1 — Quick routing (read first)

- [stabilization-refactor-plan-2026-10-26.md](./stabilization-refactor-plan-2026-10-26.md): active stabilization slices, what is done, and what remains.
- [tui-core-sdk-merge-plan.md](./tui-core-sdk-merge-plan.md): SDK migration target map and staged rollout order.
- [agent-coding-execution-rules.md](./agent-coding-execution-rules.md): mandatory coding, packaging, handoff, and validation rules for agent execution.

### Level 2 — Constraint scan

For each spec, review:

1. scope and non-goals
2. mandatory validation gates
3. safety constraints and transition notes

### Level 3 — Execution detail

Use task-level sections for:

- ordered steps
- risk controls
- verification evidence
- follow-up backlog

## Global execution rules for specs

- Do not treat a task as done without command-backed evidence.
- Keep status labels current.
- Keep command examples copy-paste valid with repository tooling (`uv ... --system-certs` where applicable).
- Keep extension and example packaging rules synchronized with [../architecture/core-extensions.md](../architecture/core-extensions.md).
