# DOX: bin

## Purpose
Launch, build, install, and test scripts for BRAVE.

## Local Contracts
- Start every bash script with `set -euo pipefail`.
- Give every script `-h` and `--help`. Exit with code 2 for an unknown argument.
- `brave.sh` starts `http-client`, `auth`, and `brave_tui`.
- `build.sh` builds the core wheels in this order: `brave-core-sdk`, `brave-tui-sdk`, `brave-tui-devtools-sdk`, `brave-agents-sdk`, `brave-core`.
- `build.sh` copies the root `AGENTS.md` and `docs/` (without `docs/sphinx/_build`) into the `brave-core` wheel as `agent_docs/`.
- Each extension wheel carries its `AGENTS.md` and `docs/` in `brave_ext_meta_<name>/agent_docs/`.
- `install.sh` asks the agentic and harness questions. It saves the answers in `$BRAVE_HOME/install-profile.json`. It accepts `--agentic`, `--harness`, and `--non-interactive`. It never runs helper scripts.
- `local-test.sh` clears `~/.brave`. It keeps `config.yaml` and `.venv`.
- Do not run `build.sh` targets in parallel. A parallel Sphinx run gives a false failure.

## Child DOX Index
- [harness](./harness/AGENTS.md): consent-gated harness install scripts.

## Verification
- `bash -n bin/*.sh bin/harness/*.sh`
- `uv run --system-certs pytest -q tests/bin`
