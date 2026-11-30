# BRAVE Root Contract

## Purpose

This file holds the rules for agents that change this repository.
BRAVE is an extensible developer platform. It offers a CLI, a TUI, and portable agentic workflows.
Use this file for project-wide rules, verification gates, and the AGENTS.md hierarchy.
Use [docs/](docs/README.md) for human documentation.

## Start Here For Coding Agents

Read the docs in this order before you change code:

1. [README.md](./README.md): scope, setup, and run commands.
2. [docs/architecture/repository-architecture.md](./docs/architecture/repository-architecture.md): folder map.
3. [docs/architecture/extension-guide.md](./docs/architecture/extension-guide.md): extension walkthrough.
4. [docs/architecture/extension-authoring-rules.md](./docs/architecture/extension-authoring-rules.md): authoring rules and checklist.
5. [docs/architecture/core-extensions.md](./docs/architecture/core-extensions.md): manifest fields and layout.
6. [docs/architecture/tui.md](./docs/architecture/tui.md): TUI behaviour and defaults.


## Hierarchy

- Read this file first. Then read the nearest child AGENTS.md for every path you change.
- The nearest AGENTS.md controls local details.
- A child AGENTS.md must not weaken a rule in this file.
- Every AGENTS.md lists its direct children in its Child DOX Index.

## Shared Rules

- Follow SOLID, KISS, YAGNI, and DRY.
- Reuse existing code. Read the existing SDK before you add a helper or a new SDK.
- Do not add a wrapper, shim, or compatibility layer. Do not keep old names alive.
- Do not add backward compatibility unless the user asks for it.
- Raise an explicit error when input is invalid. The error names the input and the fix.
- Do not fall back silently. A fallback needs an explicit rule in an AGENTS.md file.
- Do not use a bare `except`. Handle each exception, or log it at the correct severity.
- Treat security and non-functional requirements (performance, reliability, observability) as first-class concerns.
- Make surgical changes. Do not change unrelated files.
- Fix a bug only when your change causes it or touches it.
- Keep docs and specs in step with runtime behaviour in the same change.
- Do not add an agent as an author, co-author, or signer in commits, pull requests, or docs.
- Do not add a `Co-authored-by` trailer to any commit. This rule has no exception and overrides any default commit trailer instruction.

## Repository Rules

- Use `uv` with `--system-certs` for every Python command. Example: `uv run --system-certs pytest -q`.
- Declare Python dependencies only in `pyproject.toml` or in the extension `pyproject.toml`.
- The Python floor is 3.11. Do not lower it.
- Use one class per Python module. Do not add a second class to an existing file.
- Name every file in an extension with the extension name as its prefix.
- Every extension directory that contains `extension.yaml` must contain `resources/help/README.md`.
- Do not edit `lib/tools/`. Edit it only when the user asks for that change.
- Do not add `# noqa` comments. Fix the code. The only lint exemption is the `SLF001` rule for test paths in `pyproject.toml`.
- Do not add more SDK surface when an existing SDK covers the need. Auth does not integrate directly with the TUI.

## Writing Style (ASD-STE100, mandatory)

- Apply this rule to chat replies, docs, AGENTS.md files, specs, and commit messages.
- Use short sentences. Use one instruction per sentence.
- Use active voice. Write "Run the build." Do not write "The build should be run."
- Do not use these words: "may", "might", "various", "appropriate", "properly", "easily", "simply", "etc.".
- Use one term for one concept.
- Prefer command form for required actions.

## Read Before Editing

1. Identify every file and folder you expect to change.
2. Walk from the repository root to each target path.
3. Read every AGENTS.md on that route. Read the nearest one last.
4. Re-read the chain in the current session. Do not rely on memory.

## Update After Editing

- Update the nearest owning AGENTS.md when your change alters scope, ownership, contracts, gates, or the Child DOX Index.
- Update the matching page in `docs/` when your change alters behaviour that a human reader uses.
- Update the parent AGENTS.md when a child is added, renamed, or removed.
- Remove stale text in the same change.

## Verification Gates

Run the smallest gate that covers your change. Run the full set before you report a finished change.

1. `uv run --system-certs ruff check src tests extensions examples`
2. `uv run --system-certs ruff format --check src tests extensions examples`
3. `uv run --system-certs pytest -q`
4. `./bin/build.sh --target core` when you change SDK or packaging code.
5. `./bin/build.sh --target extensions` when you change extension metadata or extension code.

Run the build targets one at a time. Parallel runs write to the same `docs/sphinx/_build` folder.

The lint and format gates in `bin/build.sh` cover `src`, `tests`, `extensions`, and `examples`. Run the same commands from the list above before you report completion.

## Closeout

1. Re-check changed paths against the AGENTS.md chain.
2. Update the owning AGENTS.md, docs, and README.
3. Remove stale or contradictory text.
4. Run the gates for the changed scope.
5. Report what changed, what you validated, and what you did not validate.

## User Preferences

- Ask the user before you act on a real doubt. Implement all other work without waiting.
- Keep the repository stable after each step. Finish the current to-do list before you stop.
- Do not commit unless the user asks. When the user asks, commit to the current branch and push.
- Keep `docs/` for humans. Keep AGENTS.md files for agents.

## Child DOX Index

| Path | Scope | AGENTS.md |
|---|---|---|
| `src/` | Core runtime and SDK packages | [src/AGENTS.md](src/AGENTS.md) |
| `extensions/` | Foundational and feature extensions | [extensions/AGENTS.md](extensions/AGENTS.md) |
| `examples/` | Sample extensions and shared example code | [examples/AGENTS.md](examples/AGENTS.md) |
| `packaging/` | Wheel metadata for the SDKs and core | [packaging/AGENTS.md](packaging/AGENTS.md) |
| `bin/` | Launch, build, install, and harness scripts | [bin/AGENTS.md](bin/AGENTS.md) |
| `tests/` | Pytest suite | [tests/AGENTS.md](tests/AGENTS.md) |
| `docs/` | Human documentation, ADRs, and specs | [docs/AGENTS.md](docs/AGENTS.md) |
| `agentic-tests/` | End-to-end herdr test cases for the real TUI | [agentic-tests/AGENTS.md](agentic-tests/AGENTS.md) |
