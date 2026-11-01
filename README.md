# BRAVE: Business Resilient Abstracted Value Ecosystem

BRAVE is a Python-based, extensible data management platform built around Core, Engine, and CLI foundations. Capabilities are provided by independently developed extensions that communicate through the Core output bus using strongly typed outputs. The Engine discovers extensions, validates prerequisites, resolves dependencies, and executes them in dependency-safe order.

## Project navigation

- Repository contract and quality gates: [AGENTS.md](AGENTS.md)
- Documentation map: [docs/README.md](docs/README.md)
- Execution specs and plans: [docs/specs/README.md](docs/specs/README.md)

## Design Philosophy

- Core: runtime, configuration, logging, extension lifecycle.
- Engine: orchestration, execution, workflows.
- CLI: built into BRAVE and always available.
- Extensions: all capabilities beyond the platform itself.
- Tests mirror source structure for clear ownership.

## Contributor First Step

Before making any change, read [AGENTS.md](./AGENTS.md). It defines the binding development contract, verification gates, and AGENTS hierarchy rules for this repository.

## Getting Started

Requires [uv](https://docs.astral.sh/uv/) on PATH.

```bash
uv sync --system-certs
./bin/brave-cli.sh                                      # start empty platform (no extensions)
./bin/brave.sh                                          # tui-only launcher with foundational stack
./bin/build.sh                                          # build extensions + core/sdk wheels
./bin/build.sh --target extensions                      # extensions only
./bin/build.sh --target core                            # brave-core-sdk + brave-tui-sdk + brave-core only
uv run --system-certs pytest -q
```

`./bin/build.sh` runs prerequisite quality gates before producing wheels:
- `ruff check src tests extensions`
- `ruff format --check src tests extensions`
- `pytest -q`

### Install from GitHub Release Wheels

Use the release installer to fetch and install the foundational/core BRAVE wheels from GitHub Releases:

```bash
./bin/install.sh --tag <release-tag>
```

By default the script uses the latest release and installs these wheel distributions into the selected interpreter:

- `brave-core`
- `brave-core-sdk`
- `brave-tui-sdk`
- `brave-extension-http-client`
- `brave-extension-auth`
- `brave-extension-brave-tui`

To remove those packages later:

```bash
./bin/uninstall.sh
```

You can override the target interpreter for both scripts with `--python /path/to/python`.

### Monorepo Core/SDK Wheels

BRAVE now publishes three distribution wheels from this monorepo:

- `brave-core-sdk`: public extension-facing contracts (`brave_core_sdk`) with no core implementation logic.
- `brave-tui-sdk`: public TUI SDK contracts (`brave_tui_sdk`) for extension integrations.
- `brave-core`: runtime implementation (`brave`) that depends on `brave-core-sdk`.

Extension repositories should depend on `brave-core-sdk` and import contracts from `brave_core_sdk`.

On first run BRAVE creates `~/.brave/` (mode 0700), including encrypted secret storage and managed key material.

Related docs: [config](docs/architecture/core-config.md), [secrets](docs/architecture/core-secrets.md), [workflow](docs/architecture/core-workflow.md), [engine](docs/architecture/engine.md), [foundational extensions](docs/architecture/foundational-extensions.md), [tui runtime](docs/architecture/tui.md), [extension authoring rules](docs/architecture/extension-authoring-rules.md), [brave core sdk reference](docs/architecture/brave-core-sdk-reference.md), [tui sdk reference](docs/architecture/tui-sdk-reference.md).
Documentation map: [docs/README.md](docs/README.md).
Current stabilization plan: [stabilization refactor plan](docs/specs/stabilization-refactor-plan-2026-10-26.md).

## Folder Structure

```txt
Business-Resilient-Abstracted-Value-Ecosystem/
├── README.md, AGENTS.md, pyproject.toml, uv.lock
├── bin/                  # brave.sh, brave-cli.sh, build.sh
├── packaging/            # wheel manifests for brave-core-sdk, brave-tui-sdk, brave-core
├── docs/architecture/    # architecture contracts
├── docs/specs/           # agent-oriented implementation plans and execution specs
├── todo/                 # tool-managed task memory
├── lib/tools/            # edit.py and todo.py
├── src/brave/            # core + engine + run entry point
├── src/brave_core_sdk/        # public SDK contracts for extension repositories
├── extensions/           # foundational extensions (http-client, auth, brave_tui)
├── tests/                # mirrors src/brave + extensions
├── output/               # generated distribution artifacts (extensions + core/sdk wheels)
└── examples/
    ├── README.md
    └── extensions/
        ├── component-playground/
        ├── inter-extension-communication-demo/
        └── workflow-dsl-demo/
```

## Extension Help Manuals

Every extension directory with `extension.yaml` must include `resources/help/README.md` as the manual index. For command-driven extensions, command manuals are markdown pages linked from that index and rendered in the TUI help popup.

Mandatory checks:

- `tests/extensions/test_help_docs.py` enforces help index presence for foundational and example extensions.
- `./bin/build.sh` fails if required help indexes are missing.

## SDK demo extensions for authors

Use the curated example suite in [examples/README.md](examples/README.md) to study:

- one-component-per-page playground patterns with strict validation
- split-pane workspace rendering (rendered UI vs implementation code)
- direct extension-to-extension capability invocation
- workflow DSL orchestration across extension capabilities
- command-driven navigation and user-guidance flows

Quick verification: run the end-to-end command script in [examples/README.md](examples/README.md#end-to-end-walkthrough-script).

## Architectural Boundary

```txt
Core
├── output bus
├── extension lifecycle
├── configuration loading
└── extension registry

Engine
├── dependency resolution
├── prerequisite validation
├── execution planning
└── workflow execution

CLI
└── default user interface

Extensions
├── capabilities
├── dependencies
├── prerequisites
├── workflow configuration
├── accepted input types
└── produced output types
```
