# DOX: docs

## Purpose
Durable documentation boundary for architecture contracts, ADRs, SDK API reference sources, and agent-oriented execution specs.

## Ownership
Shared ownership with the code they describe: any task that changes a module contract updates its page in the same commit.

## Local Contracts
- Page shape: H1 title, one-line scope sentence, Components table (`Module | Class / function | Responsibility`), then behavior sections.
- Module paths, class/function names and config keys must match `src/brave` exactly; no long-form examples here (those live in `examples/`).
- `docs/architecture/extension-authoring-rules.md` is the mandatory policy baseline for new extension work.
- `docs/sphinx/` is the canonical API doc source tree for Sphinx autodoc.
- API docs must derive from source type hints and Google-style docstrings.
- ADR files must live under `docs/adr` and follow `adr-NNNN-[title-slug].md` naming with zero-padded sequential IDs.
- `docs/specs/` owns implementation plans and execution specs; keep them progressive-disclosure friendly (summary -> constraints -> deep detail).
- The coding-rule entrypoint for agent sessions is `docs/architecture/agent-coding-framework.md`, which links to `docs/specs/agent-coding-execution-rules.md`.

## Work Guidance
Add a new page when a new durable component lands under `src/brave`; keep tables current whenever exports change (`__all__` is the source of truth).
Keep language direct and operational, with concrete examples and explicit contracts.
For ADRs, keep decision language explicit, include trade-offs, and preserve sequence integrity when assigning new ADR numbers.

## Verification
- Names cross-check against the src tree: `rg -n "<name>" src`.
- Every README link into docs resolves to an existing file.
- Regenerate SDK API docs after SDK changes:
	- `uv run --system-certs sphinx-build -b html docs/sphinx docs/sphinx/_build/html`

## Child DOX Index
- [docs/adr/AGENTS.md](ADR lifecycle, formatting, and numbering contract for architectural decisions)
- [docs/specs/AGENTS.md](Agent-oriented implementation plans, execution constraints, and progressive-disclosure spec structure)

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
