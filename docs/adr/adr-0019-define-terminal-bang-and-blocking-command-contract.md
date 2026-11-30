---
title: "ADR-0019: Define terminal bang and blocking command contract"
status: "Accepted"
date: "2026-11-02"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "terminal", "command-center", "core-bus"]
supersedes: ""
superseded_by: ""
---

# ADR-0019: Define terminal bang and blocking command contract

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

The command center needs shell access without an agent. Users type `!<command>` to insert command output into their input. They type `!!<command>` to run a command and watch its output in the workspace. The brave-terminal extension (`extensions/brave-terminal`) implements this. This ADR records these rules. Without a written contract, later changes can break the input contract silently.

Constraints:

- No agent consumes the output. The output must stay in the command center or the workspace.
- Inserted output must not run again. It must stay plain text in the input.
- A long-running `!!` command must not leave the command center stuck.
- The bus must not keep stale output. Expired entries must leave the bus.
- Extensions start before the TUI event loop exists. Tasks can start only after the loop runs.

## Decision

The brave-terminal extension owns the `!` and `!!` contract. It uses these rules:

- **Input prefix `!`**: the command center runs the command and replaces the typed `!<command>` with the output on one line. Whitespace is collapsed. The output is also published on the `terminal.output` bus channel.
- **Inline `!`**: `!<command>` after whitespace anywhere in a line is expanded the same way. Text before the `!` is kept. The line is not run after the expansion.
- **Input prefix `!!`**: the command runs only when its program is allowed. An allowed program runs in a live terminal in the bottom panel and the command center is hidden. The command center returns when the program exits. A command that is not allowed shows a notice and does not run. Nothing locks.
- **Allowed programs**: a program is allowed when it is in `interactive_commands` or in the list that `/terminal:allow` writes to `BRAVE_HOME`. The list is read on every `!!` command. Changes apply without a restart.
- **Live terminal**: `ctrl+q` ends the view. Live terminals need Linux or macOS.
- **TTL purge**: `!` bus entries expire after `ttl_seconds`. A managed worker purges them. The worker starts on the first `!` or `!!` input, from inside the running event loop.
- **Shell**: `shell` sets the argv prefix. The default is `/bin/sh -c` on POSIX and `powershell -NoProfile -Command` on Windows.
- **Settings**: all timing and shell values are read from `extensions.terminal.*` with the defaults in `config.yaml`. Invalid values fail with a clear error.

## Consequences

### Positive

- **POS-001**: Users get shell output without an agent. The command center stays the single input surface.
- **POS-002**: Inline expansion works in any position. For example, `/command !date` becomes `/command <date output>`.
- **POS-003**: Only allowed programs lock the command center. A notice explains each refused command. No command can lock the command center without the user's permission.
- **POS-004**: TTL purge keeps the bus bounded. Expired output cannot be read again.
- **POS-005**: Settings are visible in the extension settings schema with descriptions.

### Negative

- **NEG-001**: Expansion runs shell commands from typed text. Users must trust what they type.
- **NEG-002**: `!` output is replaced as text. The original command is lost from the input after expansion.
- **NEG-003**: Live terminals work on POSIX only. Windows does not run them.
- **NEG-004**: The purge worker adds a background task and a start-up rule that must be kept.

## Alternatives Considered

### Send `!` output to an agent

- **ALT-001**: **Description**: Send the output to an agent as context, as the pi agent does.
- **ALT-002**: **Rejection Reason**: Rejected because no agent exists in this platform. The output must stay local to the user.

### Make `!!` non-blocking

- **ALT-003**: **Description**: Run `!!` in the background and leave the command center editable.
- **ALT-004**: **Rejection Reason**: Rejected because the command center must stay read-only until the command ends or times out.

### Run captured `!!` commands

- **ALT-005**: **Description**: Run any `!!` command captured with a timeout and lock the command center until it ends.
- **ALT-006**: **Rejection Reason**: Rejected because full-screen programs such as `copilot` cannot run captured. The command center stayed locked and the TUI hung. Only live terminals are allowed.

### Purge bus entries with a core timer

- **ALT-007**: **Description**: Use a core-level timer to purge channel entries for all extensions.
- **ALT-008**: **Rejection Reason**: Rejected because the purge rule is local to the `!` output. A terminal-owned worker keeps the rule in one extension.

## Implementation Notes

- **IMP-001**: Prefix handlers are registered in `extensions/brave-terminal/src/brave_terminal/brave_terminal_ext.py`. Handlers are wrapped by `TtlPurgeScheduler.guard`, so the purge worker starts on the first input.
- **IMP-002**: Settings are typed in `extensions/brave-terminal/src/brave_terminal/brave_terminal_settings.py`. Defaults are in `extensions/brave-terminal/config.yaml`.
- **IMP-003**: The user-facing contract is in `extensions/brave-terminal/docs/README.md`. Keep that file in sync with this ADR.
- **IMP-004**: Migration: none. This ADR records the current behaviour.
- **IMP-005**: Success criteria: `!` output is inserted with no agent call. `!!` runs only allowed programs and hides the command center until they exit. Expired `terminal.output` entries are removed by the purge worker.

## References

- **REF-001**: [ADR-0006](./adr-0006-use-explicit-channel-creation-and-typed-pull-bus-semantics.md): explicit channel creation and typed pull-bus semantics used by `terminal.output`.
- **REF-002**: [ADR-0018](./adr-0018-standardize-bsml-xml-to-textual-abstraction-and-event-contracts.md): BSML and event contracts used by the workspace panels.
- **REF-003**: [ADR-0017](./adr-0017-keep-brave-core-sdk-as-canonical-contract-surface.md): SDK surface used to register input prefixes.
- **REF-004**: [brave-terminal extension docs](../../extensions/brave-terminal/docs/README.md): user-facing behaviour and settings.
