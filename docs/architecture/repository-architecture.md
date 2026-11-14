# Repository architecture

This page describes the layout of the BRAVE repository.

## Summary

BRAVE has four layers:

1. The core runtime in `src/brave/`.
2. The public SDKs in `src/brave_core_sdk/`, `src/brave_tui_sdk/`, and `src/brave_agents_sdk/`.
3. The first-party extensions in `extensions/`.
4. The examples and the packaging.

## Tree

```text
.
├── src/
│   ├── brave/                  core runtime: engine, bus, config, secrets, sessions, CLI
│   ├── brave_core_sdk/         public core SDK: ExtensionContract, CLI commands, workflows
│   ├── brave_tui_sdk/          public TUI SDK
│   ├── brave_tui_devtools_sdk/ TUI development tools
│   └── brave_agents_sdk/       harness SDK for external coding agents
├── extensions/
│   ├── auth/                   sign-in logic for identity flows
│   ├── http-client/            http.request capability
│   ├── brave_tui/              Textual shell and master key login screen
│   ├── terminal/               command center shell bridge
│   ├── workflows/              workflow runner
│   ├── agents-harness-copilot/ GitHub Copilot CLI harness
│   └── agents-harness-pi/      pi RPC harness
├── examples/extensions/
│   ├── minimal-extension/
│   ├── component-playground/
│   ├── inter-extension-communication-demo/
│   └── workflow-dsl-demo/
├── packaging/
│   ├── brave-core/             package of the core runtime
│   ├── brave-core-sdk/         package of the core SDK
│   ├── brave-agents-sdk/       package of the harness SDK
│   ├── brave-tui-sdk/          package of the TUI SDK
│   └── brave-tui-devtools-sdk/ package of the TUI development tools
├── bin/                        launch, build, install, and uninstall scripts
├── lib/tools/                  internal tools; change only when the owner asks
└── docs/                       the documentation
```

## Packages

| Package | Import name | Purpose |
| --- | --- | --- |
| Core runtime | `brave` | The `brave` command and the engine. |
| Core SDK | `brave_core_sdk` | Public contracts for extensions. |
| TUI SDK | `brave_tui_sdk` | Public contracts for screens. |
| Agents SDK | `brave_agents_sdk` | Public contracts for harnesses. |

## Documents

| Topic | Page |
| --- | --- |
| Build an extension | [extension-guide.md](./extension-guide.md) |
| Manifest fields | [core-extensions.md](./core-extensions.md) |
| SDK names | [brave-core-sdk-reference.md](./brave-core-sdk-reference.md) |
| First-party extensions | [foundational-extensions.md](./foundational-extensions.md) |

## Not verified on a live host

- The tree was read from the repository. The tree can change. Check the folders with `ls` before you rely on this page.
