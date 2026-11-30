---
title: "ADR-0021: Install harness runtimes only through consent-gated helper scripts"
status: "Accepted"
date: "2026-11-11"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "agents", "install", "security"]
supersedes: ""
superseded_by: ""
---

# ADR-0021: Install harness runtimes only through consent-gated helper scripts

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

Agent harnesses depend on external programs. The Copilot CLI and the pi binary are not Python packages. The `github-copilot-sdk` package does not include the CLI. It downloads the CLI from GitHub Releases on first use, or when a download is forced.

The installer must work with no questions beyond the agreed set. External tools are not installed by default. The Copilot runtime download is a network transfer and changes the local machine. The user must agree to it.

Live testing of the Copilot protocol needs the runtime. A developer who wants that test must be able to fetch the runtime in one step, with consent.

## Decision

1. The BRAVE installer never downloads a harness runtime by default.
2. Each harness has one helper script at `bin/harness/brave-harness-<harness>.sh`.
3. Each helper supports two commands:
   - `check`: reports the runtime path. Downloads nothing. Exits 0 when found and 1 when missing.
   - `install`: downloads the runtime after consent. Exits 2 when consent is missing and stdin is not a terminal.
4. Consent comes from `--yes`, or from a `[y/N]` prompt on a terminal. Without consent, the script does not download.
5. `COPILOT_SKIP_CLI_DOWNLOAD` blocks the download. The helper fails before it asks for consent. `COPILOT_CLI_PATH` marks a manual install. The helper refuses `install` when it is set.
6. The `copilot` helper for Copilot is the first. The pi harness is not in this repository. Its install runs from BRAVE-Extensions.
7. Each helper gets a fix line for every failure.
8. `install.sh` and `local-test.sh` offer the Copilot runtime download as a question. The download runs only after a `[y/N]` yes answer, which is the consent in decision 4. The download is never silent. Without a yes answer, without a terminal, or with `--non-interactive`, nothing downloads and the installer prints the fix line. The installer runs the same SDK download command as `install --yes`, in an isolated `uv run --no-project` environment with the locked `github-copilot-sdk` pin.

## Consequences

- POS-001: The user keeps control over network downloads and disk use.
- POS-002: The same pattern covers every harness. Adding one adds a script and no new rules.
- POS-003: Unit tests use fake executables and never download. CI stays offline.
- NEG-001: A developer must run one extra command before a live run.
- NEG-002: The helper uses the repo `.venv`. It works only from a repo checkout. A packaged install needs the `copilot` SDK dependency declared by the harness add-on (see Implementation Notes, Packaged installs).

## Alternatives Considered

- ALT-001: Download the runtime in the installer by default. Rejected. It breaks the consent rule.
- ALT-002: Require the user to install the CLI by hand. Rejected. The steps are not repeatable, and the docs drift.
- ALT-003: Put the download inside the harness add-on at load time. Rejected. Loading an extension would start a network transfer.
- ALT-004: One generic helper with a `--harness` flag. Rejected for now. Each harness has a different install source, and separate scripts keep each one simple.

## Implementation Notes

- The script lives in [bin/harness/](../../bin/harness/) and its contract is in [bin/harness/AGENTS.md](../../bin/harness/AGENTS.md).
- The lookup order is: `COPILOT_CLI_PATH`, then the SDK cache wrapper (`copilot-runtime` under the pinned version and platform), then `copilot` on PATH. The default download writes the wrapper, not the `copilot` binary that `get_cached_cli_path` checks.
- The download command is `python -m copilot download-runtime`. The SDK pins the CLI version.
- Tests: [tests/bin/test_brave_harness_copilot.py](../../tests/bin/test_brave_harness_copilot.py).
- Live Copilot protocol checks need a developer to run `install --yes` on a test machine.
- Packaged installs: the installer runs the Copilot download in an isolated `uv` environment. It does not need a repository checkout. It needs `uv` on PATH. Without `uv`, it prints the fix line.
- Certificates: the SDK downloader uses `certifi`, which does not trust corporate CAs. The install step runs with `uv --with truststore` and injects it, so downloads trust the same certificates as `uv --system-certs`. `truststore` is not added to the repo manifest.

## References

- [ADR-0020](./adr-0020-adopt-serverless-workflow-as-the-only-workflow-format.md): the workflow format decision that the harness steps use.
- [bin/harness/AGENTS.md](../../bin/harness/AGENTS.md): helper script contract.
