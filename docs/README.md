# BRAVE documentation

Use this index to find the guide or reference for your task. The pages explain how to install, use, configure, and extend BRAVE.

## Start here

| Your task | Page |
|---|---|
| Install BRAVE from a release | [Installation guide](./installing.md) |
| Run BRAVE from a repository checkout | [Quick start](./quick-start.md) |
| Publish a release | [Release guide](./releases.md) |
| Find a first-party extension | [Extension catalogue](../extensions/README.md) |

## Build extensions

| Topic | Page |
|---|---|
| Build an extension from a starter project | [Extension development guide](./architecture/extension-guide.md) |
| Check the rules before release | [Extension authoring rules](./architecture/extension-authoring-rules.md) |
| Manifest fields and folder layout | [Extension manifest and layout](./architecture/core-extensions.md) |
| Create, validate, test, and package an extension | [Extension CLI](./architecture/extension-cli.md) |
| Public core SDK types | [Core SDK reference](./architecture/brave-core-sdk-reference.md) |

## Understand the platform

| Topic | Page |
|---|---|
| Repository folders and packages | [Repository architecture](./architecture/repository-architecture.md) |
| Start, run, and stop extensions | [Engine](./architecture/engine.md) |
| Configuration and setting priority | [Configuration](./architecture/core-config.md) |
| Encrypted secret storage | [Secrets](./architecture/core-secrets.md) |
| Messages between extensions | [Message bus](./architecture/core-bus.md) |
| Questions and user input | [Interaction](./architecture/core-interaction.md) |
| Workflows | [Workflow runtime](./architecture/core-workflow.md) |
| Named sessions | [Sessions](./architecture/sessions.md) |

## Terminal interface and screens

| Topic | Page |
|---|---|
| Terminal interface behavior | [TUI overview](./architecture/tui.md) |
| TUI SDK types | [TUI SDK reference](./architecture/tui-sdk-reference.md) |
| Built-in screen components | [TUI component catalogue](./architecture/tui-component-catalog.md) |
| Screen markup | [BSML guide](./bsml.md) |
| TUI development tools | [TUI devtools](./architecture/tui-devtools.md) |

## Agent and harness integration

| Topic | Page |
|---|---|
| Harness integration and public SDK | [Agents SDK](./architecture/agents-sdk.md) |
| Coding agent framework | [Coding framework](./architecture/agent-coding-framework.md) |

## Decisions and technical plans

- [Architecture decision records](./adr/): decisions and their reasons.
- [Technical specifications](./specs/): detailed implementation plans and contracts.

## Terms used in these guides

- **Extension:** a package that adds a feature or service to BRAVE.
- **Manifest:** the `extension.yaml` file that describes an extension.
- **Service:** a named function that another extension can call.
- **API:** the commands and services that a package makes available.
- **Catalog:** a JSON file that lists downloadable packages and their versions.
- **CLI:** the command-line interface.
- **TUI:** the terminal user interface.

## Documentation conventions

- This folder is for people who use or develop BRAVE.
- The root and nested `AGENTS.md` files are instructions for coding agents. They are not user guides.
- The `resources/help/` folder inside each extension contains help pages shown by BRAVE.
