# Foundational extensions

This page describes the extensions that ship with BRAVE. It lists what each extension owns and what it provides.

## Summary

| Extension | Version | Provides | Depends on |
| --- | --- | --- | --- |
| `brave-auth` | 0.1.0 | `auth` | `brave-http-client` |
| `brave-http-client` | 0.1.0 | `http.request` | none |
| `brave-proxy` | 0.1.0 | `proxy.preflight`, `proxy.env` | `brave-auth`, `brave-http-client` |
| `brave_tui` | 0.1.0 | `tui` | none |
| `brave-terminal` | 0.1.0 | `terminal.shell`, `terminal.output` | `brave_tui` |
| `brave-workflows` | 0.1.0 | `workflow.service`, `interaction.request` | none |
| `brave-marketplace` | 1.0.0 | `brave_marketplace.catalog.pull`, `brave_marketplace.extension.install`, `brave_marketplace.extension.uninstall` | none |
| `brave-harness-copilot` | 1.0.0 | `agents.invoke.copilot` | none |

Each extension folder has a `resources/help/README.md` file. Read it for the commands of the extension.

## Ownership rules

- Each extension owns its own settings under `extensions.<name>`.
- A TUI extension must support CLI. A CLI-only extension can omit TUI.
- `brave_tui` provides the master key login screen.

## brave-auth

`brave-auth` provides the `auth` capability. It uses the `secrets.store` service to read and write credentials.

- It requires `brave-http-client` for HTTP requests.
- It blocks its work with `secrets.locked` while the store is locked. See [core-bus.md](./core-bus.md).

## brave-http-client

`brave-http-client` provides the `http.request` capability. Other extensions send HTTP requests through it.

- Each request names its caller. The caller gets its own connection pool, configured under `extensions.<caller>.http_pool_*`.
- Requests from a whitelisted caller go through the brave-proxy proxy. See [brave-http-client docs](../../extensions/brave-http-client/docs/README.md).

## brave-proxy

`brave-proxy` provides `proxy.preflight` and `proxy.env`. It owns the outbound proxy policy.

- It keeps a whitelist and a blacklist of extension names. A new name starts in the blacklist. Whitelisted extensions are proxied.
- Settings live under `extensions.brave-proxy.*`. See [api.md](../../extensions/brave-proxy/docs/api.md).

## brave_tui

`brave_tui` provides the `tui` capability. It owns:

- The Textual shell and its layout.
- The master key login screen.

## brave-terminal

`brave-terminal` connects the command center to the shell.

- `!<command>` runs a shell command.
- `!!<command>` runs an allowed program in a live terminal. Other commands are refused with a notice. Use `/terminal:allow` to allow more programs.

It depends on `brave_tui`.

## brave-workflows

`brave-workflows` discovers, runs, and checkpoints workflows. See [core-workflow.md](./core-workflow.md).

It provides:

- `workflow.service`: the workflow service.
- `interaction.request`: the question service. See [core-interaction.md](./core-interaction.md).

## brave-marketplace

`brave-marketplace` provides these capabilities:

- `brave_marketplace.catalog.pull`: pulls the marketplace catalogs.
- `brave_marketplace.extension.install`: installs one extension from the catalog.
- `brave_marketplace.extension.uninstall`: uninstalls one extension.

## Agents harnesses

A harness runs an external coding agent. Each harness is an extension.

| Extension | Capability | Runs |
| --- | --- | --- |
| `brave-harness-copilot` | `agents.invoke.copilot` | The GitHub Copilot CLI. |

The pi harness (`harness-pi`) is not in this repository. It is installed from the BRAVE-Extensions repository.

A harness uses the package `brave_agents_sdk`. Its base class is `HarnessExtension`. Its service class is `HarnessService`.
