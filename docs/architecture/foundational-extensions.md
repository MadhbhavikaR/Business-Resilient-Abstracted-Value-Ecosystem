# Foundational extensions

This page describes the extensions that ship with BRAVE. It lists what each extension owns and what it provides.

## Summary

| Extension | Version | Provides | Depends on |
| --- | --- | --- | --- |
| `auth` | 0.1.0 | `auth` | `http-client` |
| `http-client` | 0.1.0 | `http.request` | none |
| `brave_tui` | 0.1.0 | `tui` | none |
| `terminal` | 0.1.0 | `terminal.shell`, `terminal.output` | `brave_tui` |
| `workflows` | 0.1.0 | `workflow.service`, `interaction.request` | none |
| `agents-harness-copilot` | 1.0.0 | `agents.invoke.copilot` | none |
| `agents-harness-pi` | 1.0.0 | `agents.invoke.pi` | none |

Each extension folder has a `resources/help/README.md` file. Read it for the commands of the extension.

## Ownership rules

- `auth` owns the login logic for every identity flow except the master key.
- `brave_tui` owns the master key login screen. The master key login screen stays in `brave_tui`.
- Each extension owns its own settings under `extensions.<name>`.

## auth

`auth` provides the token of each configured identity flow. It owns all sign-in logic except the master key.

- It uses `http-client` to send HTTP requests.
- It reads and writes credentials through the `secrets.store` service.
- It blocks its work with `secrets.locked` while the store is locked. See [core-bus.md](./core-bus.md).

## http-client

`http-client` provides the `http.request` capability. Other extensions send HTTP requests through it.

## brave_tui

`brave_tui` provides the interactive shell. It owns:

- The Textual shell and its layout.
- The master key login screen. The user types the master key on this screen.

It provides the capability `tui`.

## terminal

`terminal` connects the command center to the shell.

- `!<command>` runs a shell command and replaces the output of the command center.
- `!!<command>` runs a shell command and blocks the command center until the command ends.

It depends on `brave_tui`.

## workflows

`workflows` finds, runs, and resumes workflows. See [core-workflow.md](./core-workflow.md).

It provides:

- `workflow.service`: the workflow service.
- `interaction.request`: the question service. See [core-interaction.md](./core-interaction.md).

## Agents harnesses

A harness runs an external coding agent. Each harness is an extension.

| Extension | Capability | Runs |
| --- | --- | --- |
| `agents-harness-copilot` | `agents.invoke.copilot` | The GitHub Copilot CLI. |
| `agents-harness-pi` | `agents.invoke.pi` | The pi RPC agent. |

A harness uses the package `brave_agents_sdk`. Its base class is `HarnessExtension`. Its service class is `HarnessService`.

## Not verified on a live host

- The behavior of each harness. This page lists only the capabilities in the manifests.
- The login flows in `auth`. These were read in code only.
- The `terminal` prefix rules on a live terminal.
