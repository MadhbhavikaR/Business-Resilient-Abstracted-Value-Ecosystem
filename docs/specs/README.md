# BRAVE execution specs

This folder holds execution specs for agents and maintainers. Plans that are complete or retired are removed from this folder.

## Progressive disclosure map

### Level 1 — Quick routing (read first)

- [agent-coding-execution-rules.md](./agent-coding-execution-rules.md): coding, packaging, handoff, and validation rules for agent execution.
- [cli-help-schema-tui-spec.md](./cli-help-schema-tui-spec.md): CLI help schema and TUI behaviour spec.
- [data-forge-extension.md](./data-forge-extension.md): data-forge extension plan.
- [data-forge-setup.md](./data-forge-setup.md): data-forge setup steps.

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
