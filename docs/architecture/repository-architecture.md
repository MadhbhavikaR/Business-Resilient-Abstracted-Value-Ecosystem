# Repository architecture

This page describes the folders and packages of the BRAVE repository.

## Layers

BRAVE has four layers:

1. The core runtime in `src/brave/`.
2. The public SDKs in `src/brave_core_sdk/`, `src/brave_tui_sdk/`, `src/brave_tui_devtools_sdk/`, and `src/brave_agents_sdk/`.
3. The first-party extensions in `extensions/`.
4. The examples in `examples/extensions/` and the package definitions in `packaging/`.

## Tree

```text
.
├── src/
│   ├── brave/                     core runtime and the brave command
│   ├── brave_core_sdk/            public core SDK: ExtensionContract, CLI commands, extension CLI
│   ├── brave_tui_sdk/             public TUI SDK
│   ├── brave_tui_devtools_sdk/    TUI development tools
│   └── brave_agents_sdk/          public agents SDK for harness add-ons
├── extensions/
│   ├── brave-harness-copilot/     GitHub Copilot CLI harness
│   ├── brave-auth/                auth token provider using configured identity flows
│   ├── brave-marketplace/         marketplace catalog and extension install manager
│   ├── brave-proxy/               outbound auth preflight and proxy environment policy
│   ├── brave_tui/                 interactive Textual shell runtime
│   ├── brave-http-client/         shared HTTP request provider
│   ├── brave-terminal/            shell bridge for the command center
│   └── brave-workflows/           discovers, runs, and checkpoints workflows
├── examples/extensions/
│   ├── component-playground/
│   ├── inter-extension-communication-demo/
│   ├── minimal-extension/
│   └── workflow-dsl-demo/
├── packaging/
│   ├── brave-agents-sdk/          package of the agents SDK
│   ├── brave-core/                package of the core runtime
│   ├── brave-core-sdk/            package of the core SDK
│   ├── brave-tui-devtools-sdk/    package of the TUI development tools
│   └── brave-tui-sdk/             package of the TUI SDK
├── bin/                           launch, build, install, and uninstall scripts
├── lib/tools/                     internal tools; change only when the owner asks
└── docs/                          human documentation, ADRs, and specs
```

## Packages

| Package | Import name | Purpose |
| --- | --- | --- |
| Core runtime | `brave` | The `brave` command and the engine. |
| Core SDK | `brave_core_sdk` | Public contracts for extensions. |
| TUI SDK | `brave_tui_sdk` | Public contracts for screens. |
| TUI development tools | `brave_tui_devtools_sdk` | Development tools for the TUI. |
| Agents SDK | `brave_agents_sdk` | Public contracts for harness add-ons. |

## Documents

| Topic | Page |
| --- | --- |
| Build an extension | [extension-guide.md](./extension-guide.md) |
| Manifest fields | [core-extensions.md](./core-extensions.md) |
| SDK names | [brave-core-sdk-reference.md](./brave-core-sdk-reference.md) |
| First-party extensions | [foundational-extensions.md](./foundational-extensions.md) |
| Harness contract | [agents-sdk.md](./agents-sdk.md) |
