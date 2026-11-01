# DOX: packaging

## Purpose
Packaging manifests for producing distributable wheels from this monorepo.

## Ownership
Shared between release/build workflows and core architecture maintainers.

## Local Contracts
- `packaging/brave-core-sdk/pyproject.toml` builds the public `brave-core-sdk` wheel from `src/brave_core_sdk` only.
- `packaging/brave-tui-sdk/pyproject.toml` builds the public `brave-tui-sdk` wheel from `src/brave_tui_sdk` only.
- `packaging/brave-core/pyproject.toml` builds the private `brave-core` wheel from `src/brave` and depends on `brave-core-sdk`.
- Build scripts in `bin/` must build `brave-core-sdk`, then `brave-tui-sdk`, then `brave-core`.
- `bin/build.sh --target core` stages sources into `packaging/*/src` before invoking wheel builds so each package builds from a self-contained root.
- Core implementation modules must not be included in the SDK wheel.

## Work Guidance
When package names, versions, dependencies, or included source roots change, update README and architecture docs in the same commit.

## Verification
- `./bin/build.sh --target core` produces `brave-core-sdk`, `brave-tui-sdk`, and `brave-core` wheels.
- `uv run --system-certs pytest -q` and `uv run --system-certs ruff check src tests` pass.

## Child DOX Index
(none)
