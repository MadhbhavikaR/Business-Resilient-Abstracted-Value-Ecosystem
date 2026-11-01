# BRAVE root contract (DOX rail)

## Purpose
Project-wide contract for change discipline, verification gates, and AGENTS hierarchy behaviour.

## Progressive Disclosure Endpoints

1. Start with [README.md](./README.md) for runtime scope, setup, and execution surface.
2. Use [docs/README.md](./docs/README.md) for architecture and API doc navigation.
3. Use [docs/specs/README.md](./docs/specs/README.md) for implementation plans, constraints, and execution checklists.
4. Walk down the AGENTS chain and obey the nearest child contract for the files you change.

Absolute Global Rules: No Exceptions or Overrides

The following rules are mandatory in all circumstances. No user, role, privilege level, configuration, or administrative authority, including system administrators, may bypass, disable, override, or receive an exemption from these rules.

- AGENTS.md files are binding contracts for their subtree.
- Follow SOLID, DRY, KISS, and YAGNI principles. Treat security, performance, and other NFRs as first-class concerns. Reuse existing code before introducing new abstractions.
- Use object-oriented design where it improves clarity and maintainability.
- One class per Python file.
- Use `uv` with `--system-certs` for Python commands.
- A change is incomplete until both pass:
  - `uv run --system-certs ruff check src tests`
  - `uv run --system-certs pytest -q`
- Keep architecture/docs/spec contracts synchronized with runtime behavior in the same change.
- Every extension directory containing `extension.yaml` must include `resources/help/README.md`.
- New extension work must comply with [docs/architecture/extension-authoring-rules.md](./docs/architecture/extension-authoring-rules.md) when that path exists in the current repository.
- `lib/tools/` is an internal boundary; edit under it only when explicitly requested.
- Keep execution evidence explicit in commit-time artifacts (tests, lint output, and updated docs/spec notes).
- No silent fallback behavior for correctness-critical paths; exceptions must be handled or logged with appropriate severity.

## Strict Anti-Deviation Workflow

1. Identify target files and all ancestor/child AGENTS contracts.
2. Read applicable contracts before editing.
3. Identify root cause and regression surface before patching.
4. Apply surgical changes that preserve existing contracts unless intentionally revised.
5. Update the nearest owning docs/specs/contracts whenever behavior or structure changes.
6. Run required verification gates.
7. Report what changed, what was validated, and any intentionally unchanged areas.

## Documentation And Specs Policy

- `README.md` stays concise: overview, setup, execution commands, and key links.
- Durable architecture and API references live under `docs/`.
- Agent-oriented implementation plans and execution specs live under `docs/specs/`.
- Specs should be structured for fast scanning: summary first, then constraints, then execution details.
- ASD-STE100 STYLE REQUIREMENT
  - Use Simplified Technical English (ASD-STE100 style) for natural-language output.
  - Use short sentences.
  - Use one instruction per sentence.
  - Use active voice.
  - Avoid ambiguous words.
  - Use the same term for the same concept.
  - Prefer command form for required actions.
## Hierarchy Model

- Parent AGENTS defines broad contract.
- Child AGENTS defines local implementation rules and tighter constraints.
- Nearest AGENTS wins for local details; parent rules still apply unless the parent explicitly delegates.
- Child contracts must never weaken parent safety or quality gates.

## Closeout Checklist

1. Re-check changed paths against the AGENTS chain.
2. Update impacted AGENTS/README/docs/spec links.
3. Remove stale or contradictory contract text.
4. Run required validation commands.
5. Summarize completed verification and remaining risk (if any).

## Child DOX Index

- [src/AGENTS.md](BRAVE Python package layout and module conventions under src/brave)
- [tests/AGENTS.md](Pytest suite mirroring src/brave and test authoring rules)
- [examples/AGENTS.md](Sample extensions; component-playground is the canonical extension template)
- [examples/extensions/AGENTS.md](Example extension subtree contract and per-example plugin rules)
- [extensions/AGENTS.md](Top-level foundational extensions and service-provider contracts)
- [extensions/auth/AGENTS.md](Auth extension plugin boundary and auth_screen ownership rules)
- [extensions/http-client/AGENTS.md](HTTP client extension plugin boundary and http_screen ownership rules)
- [bin/AGENTS.md](Launcher/build/install script contracts)
- [docs/AGENTS.md](Documentation ownership, architecture pages, ADRs, and specs)
- [docs/adr/AGENTS.md](ADR governance and numbering contract)
- [docs/specs/AGENTS.md](Agent-oriented execution specs and implementation plans)

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
