# DOX: src

## Purpose
Owns the BRAVE core runtime and the public SDK packages.

## Ownership
- `src/brave/`: core runtime, engine, bootstrap, CLI entry points, session and workflow services.
- `src/brave_core_sdk/`: public core contract. External repositories depend on it.
- `src/brave_tui_sdk/`: public TUI contract. Extensions reach the TUI only through it.
- `src/brave_agents_sdk/`: agent harness contract and subprocess harness adapter.

## Local Contracts
- Write one class per Python file. Name the file after the class in `snake_case`.
- Start every file name in an SDK or extension component folder with that folder's name.
- Use full package paths in imports.
- Treat `brave_core_sdk` as the only contract for external repositories. Do not add a second contract for the same concept.
- Reuse an existing SDK class before you add a new one. Read `src/brave_core_sdk/` and `src/brave_tui_sdk/` first.
- Keep the core bus pull-based and synchronous.
- Put demo and domain code under `examples/`. Do not put it in `src/`.
- Do not add re-export helper modules for first-party internals.
- Do not raise a silent fallback. Raise an explicit error with a `fix:` line.

## Work Guidance
- Add a test in the mirrored path under `tests/` for every new core service.
- Read [docs/architecture/repository-architecture.md](../docs/architecture/repository-architecture.md) before you move code between packages.

## Known Gaps
- `src/brave_tui_sdk/` still has layers that differ from the component pattern in [screen_components](./brave_tui_sdk/screen_components/AGENTS.md). Follow that child contract for new components.

## Verification
- `uv run --system-certs ruff check src tests extensions examples`
- `uv run --system-certs pytest -q`
- `./bin/build.sh --target core` when you change SDK or packaging code.

## Child DOX Index
- [brave_tui_sdk](./brave_tui_sdk/AGENTS.md): TUI SDK namespaces and stability rules.
- [screen_components](./brave_tui_sdk/screen_components/AGENTS.md): reusable BSML component layout.
