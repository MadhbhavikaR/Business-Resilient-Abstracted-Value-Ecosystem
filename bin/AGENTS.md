# DOX: bin

## Purpose
Executable entry points for the platform: `brave-cli.sh` (CLI-only runner), `brave.sh` (TUI-only launcher), `build.sh` (centralized build entrypoint for extension and core/sdk wheels), `install.sh` (release-wheel installer), and `uninstall.sh` (release-wheel uninstall helper).

## Ownership
Owned by this folder. Behavior contracts are documented in [README.md](../README.md), [docs/architecture/](../docs/architecture), and [docs/specs/](../docs/specs).

## Local Contracts
- Bash scripts use `set -euo pipefail` and run from a clean checkout through `uv run --system-certs`.
- `brave-cli.sh` forwards all arguments to `uv run --system-certs brave`.
- `brave.sh` always launches TUI stack (`extensions/http-client`, `extensions/auth`, `extensions/brave_tui`) and passes through extra arguments.
- `build.sh --target extensions` syncs `[tool.brave.extension_wheels]` in `pyproject.toml` and builds one wheel per foundational + example extension.
- `build.sh --target core` builds three monorepo wheels in order: `brave-core-sdk`, `brave-tui-sdk`, and `brave-core`.
- `build.sh --target all` runs extension and core build flows (default).
- `build.sh` regenerates API docs with Sphinx autodoc into `docs/sphinx/_build/html` before any target build.
- `build.sh` enforces lint + format + test gates before packaging:
  - `uv run --system-certs ruff check src tests extensions`
  - `uv run --system-certs ruff format --check src tests extensions`
  - `uv run --system-certs pytest -q`
- `install.sh` downloads foundational/core BRAVE wheels from GitHub Release assets and installs them into a selected Python interpreter.
- `uninstall.sh` removes foundational/core BRAVE wheel packages from a selected Python interpreter and can purge foundational source entries from `~/.brave/extensions.sources`.
- `build.sh` enforces SDK docstring quality with `ruff check src/brave_core_sdk src/brave_tui_sdk --select D`.
- `build.sh` enforces mandatory help indexes: every foundational and example extension must include `resources/help/README.md`.

## Work Guidance
When launcher or packaging behavior changes, update this file plus linked docs/specs and README in the same commit.

## Verification
- `./bin/brave-cli.sh` exits successfully with no extension paths.
- `./bin/brave.sh` exits successfully and launches the foundational TUI stack.
- `./bin/build.sh --target extensions` updates pyproject extension-wheel metadata and produces one wheel per foundational + example extension.
- `./bin/build.sh --target core` produces `brave-core-sdk`, `brave-tui-sdk`, and `brave-core` wheels.
- `./bin/install.sh --tag <release-tag>` installs `brave-core`, `brave-core-sdk`, `brave-tui-sdk`, and foundational extension wheels from release assets.
- `./bin/uninstall.sh` removes those wheel packages from the selected Python interpreter.

## Child DOX Index
(none)

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
