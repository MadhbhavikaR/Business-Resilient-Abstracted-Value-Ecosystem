# DOX: bin/harness

## Purpose
Install and check the agent harness runtimes. Each script is one harness.

## Local Contracts
- Name each script `brave-harness-<harness>.sh`. Support the commands `check` and `install`.
- `check` downloads nothing. It exits 0 when the runtime exists and 1 when it does not.
- `install` requires consent. Accept `--yes` or a `[y/N]` answer on a TTY. Without either, exit 2 and print `fix: rerun with --yes`.
- Refuse `install` when `COPILOT_CLI_PATH` is set.
- Find the Copilot runtime in this order: `COPILOT_CLI_PATH`, the SDK cache, then `PATH`.
- Pi uses `PI_CLI_PATH`. Pi installs the Homebrew `pi-coding-agent` package.
- Exit 2 for an unknown argument.
- Record the decision in [ADR-0021](../../docs/adr/adr-0021-install-harness-runtimes-only-through-consent-gated-helper-scripts.md).

## Verification
- `uv run --system-certs pytest -q tests/bin`
