# DOX: bin

## Purpose
Launch, build, install, and run focused CI tasks for BRAVE.

## Local Contracts
- Start every Bash script with `set -euo pipefail`.
- Give every script `-h` and `--help`. Exit with code 2 for an unknown argument.
- Keep one operational responsibility per script. Compose tasks from a higher-level script or workflow.
- `bin/ci/lint.sh` runs Ruff lint and format checks. It does not run tests.
- `bin/ci/test.sh` runs the main pytest suite once. It runs MCP tests only with `--mcp`.
- `bin/ci/security.sh` runs pip-audit and Bandit. Run it for Python and dependency changes or full validation.
- `bin/ci/compatibility.sh` runs the test suite under the selected Python runtime. CI selects Python 3.13 for this job.
- `bin/ci/build.sh` composes distribution builds. Keep core and extension build targets sequential because their Sphinx and output paths are shared.
- `bin/build.sh` builds core or extension distributions. It does not run lint, formatting, tests, or security checks.
- `bin/build-catalog.sh` writes signed catalogs from the wheels in `output/`. Pass `--epoch` and `--base-url` for release catalogs.
- `bin/ci/release-validate.sh` requires a timestamped release tag, verifies its commit is on main, and requires successful BRAVE CI with the Required CI result job for the exact SHA.
- Keep workflow YAML as orchestration only. Call the task scripts for shell operations.
- Use `uv` with `--system-certs` for every Python command.
- `build.sh` builds core wheels in this order: `brave-core-sdk`, `brave-tui-sdk`, `brave-tui-devtools-sdk`, `brave-agents-sdk`, `brave-core`.
- `build.sh` copies root `AGENTS.md` and `docs/` (without `docs/sphinx/_build`) into the core wheel as `agent_docs/`.
- Each extension wheel carries its `AGENTS.md` and `docs/` in `brave_ext_meta_<name>/agent_docs/`.
- `install.sh` asks the agentic and harness questions. It saves answers in `$BRAVE_HOME/install-profile.json`. It downloads the Copilot runtime only after consent (ADR-0021).
- `local-test.sh` installs from the index for a new venv. It installs only missing wheels offline for an existing venv.
- Do not run build targets in parallel.

## Child DOX Index
- [ci](./ci/AGENTS.md): focused CI and release-validation tasks.
- [ci](./ci/AGENTS.md): focused CI and release-validation tasks.
- [harness](./harness/AGENTS.md): consent-gated harness install scripts.

## Verification
- `bash -n bin/*.sh bin/ci/*.sh bin/harness/*.sh`
- Check each task script with `--help`.
- `uv run --system-certs pytest -q tests/bin`
