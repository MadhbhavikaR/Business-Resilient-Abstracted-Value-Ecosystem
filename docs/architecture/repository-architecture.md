# BRAVE Repository Architecture

This page defines the end-to-end repository architecture and runtime flow.

Interactive companion: [repository-architecture.html](./repository-architecture.html)

| Module | Class / function | Responsibility |
| --- | --- | --- |
| `src/brave/` | `run.AppRunner.run_platform` | Bootstraps core services, engine, and selected extensions. |
| `src/brave/core/extensions/` | extension loader + lifecycle | Discovers, validates, and activates extension contracts. |
| `src/brave/engine/` | engine runtime | Resolves extension dependencies and executes capabilities/workflows. |
| `src/brave/core/bus/` | output bus contracts | Carries typed outputs from extensions to runtime consumers. |
| `src/brave/core/config/` | config resolver | Merges config layers and exposes typed settings. |
| `src/brave/core/secrets/` | secret store + session wrapper | Handles encrypted secret persistence and session unlock boundaries. |
| `src/brave_core_sdk/` | SDK contracts | Public extension-facing core contracts. |
| `src/brave_tui_sdk/` | TUI SDK contracts | Public TUI interaction and BSML contracts. |
| `extensions/http-client/` | HTTP provider services | Provides shared HTTP execution capability. |
| `extensions/auth/` | auth provider services | Provides token acquisition and provider login flow. |
| `extensions/brave_tui/` | `tui_ext.TuiExtension` | Provides shell UI, command runtime, workflow bridge, and user surfaces. |

## 1. System context

BRAVE is an extension-first platform.  
Core and Engine provide deterministic runtime boundaries.  
Extensions provide business capabilities.  
The TUI extension provides the interactive shell.

```mermaid
flowchart LR
    User[User] --> CLI[CLI launch scripts]
    CLI --> Core[Core runtime]
    Core --> Engine[Execution engine]
    Engine --> Exts[Loaded extensions]
    Exts --> Bus[Core output bus]
    Bus --> TUI[brave_tui extension]
    TUI --> User
```

## 2. Repository layer map

The repository has three code product layers and one extension layer.

```mermaid
flowchart TB
    subgraph PublicSDKs[Public SDK wheels]
        CoreSDK[src/brave_core_sdk]
        TuiSDK[src/brave_tui_sdk]
    end

    subgraph Runtime[Runtime wheel]
        Core[src/brave]
    end

    subgraph FoundationalExtensions[Foundational extensions]
        Http[extensions/http-client]
        Auth[extensions/auth]
        Tui[extensions/brave_tui]
    end

    Core --> CoreSDK
    Tui --> TuiSDK
    Auth --> CoreSDK
    Http --> CoreSDK
    Tui --> CoreSDK
    Tui --> EngineBridge[Engine + workflow bridge]
```

## 3. Startup and activation sequence

Runtime startup is ordered and dependency-safe.

```mermaid
sequenceDiagram
    participant L as Launcher
    participant R as AppRunner.run_platform
    participant B as BootstrapCompositionRoot
    participant G as ExtensionRegistry
    participant C as Core services
    participant E as Engine
    participant X as Extensions
    participant T as brave_tui

    L->>R: start with config + extension paths
    R->>B: build extension registry + config
    B->>G: load extension manifests
    R->>C: initialize secrets + service registry
    R->>E: build engine
    E->>X: resolve dependencies + prerequisites
    E->>X: load and initialize extensions
    X->>T: activate TUI extension
    T->>L: shell ready
```

## 4. Extension architecture contract

Each extension is isolated in its own folder.  
Each extension owns `extension.yaml`, `config.yaml`, and `src/`.  
Each extension publishes capabilities and optional services.

```mermaid
flowchart LR
    Manifest[extension.yaml] --> Loader[Core extension loader]
    Config[config.yaml] --> Resolver[Config resolver]
    Source[src/] --> Runtime[Extension runtime]
    Loader --> Runtime
    Resolver --> Runtime
    Runtime --> Capabilities[Capability handlers]
    Runtime --> Services[Service providers]
```

## 5. TUI architecture

`extensions/brave_tui` is the interactive shell extension.  
It is split into runtime, shell, shared components, and state models.

```mermaid
flowchart TB
    subgraph BraveTui[extensions/brave_tui/src]
        Ext[tui_ext.py]
        RuntimePkg[tui_runtime_pkg/]
        Shell[tui_shell/]
        Components[tui_components/]
        State[tui_state/]
        Surfaces[tui_surfaces/]
        Workflows[tui_workflows/]
        Models[tui_models/]
        Notifications[tui_notifications/]
        Dashboard[tui_dashboard/ BSML + TCSS]
    end

    Ext --> RuntimePkg
    RuntimePkg --> Shell
    Shell --> Components
    Shell --> Surfaces
    RuntimePkg --> Workflows
    RuntimePkg --> State
    RuntimePkg --> Notifications
    Shell --> Dashboard
```

## 6. BSML rendering and validation architecture

BSML contracts live in `src/brave_tui_sdk`.  
Each component registration now exposes a schema via `ComponentSpec.schema()`.  
Validator logic consumes component schemas instead of hardcoded tag maps.

```mermaid
flowchart LR
    BSML[.bsml file] --> Parser[MarkupParser]
    Parser --> Registry[ComponentRegistry]
    Registry --> Spec[ComponentSpec]
    Spec --> Schema[ComponentSpec.schema()]
    Schema --> Validator[BsmlSchemaValidator]
    Validator --> BuildGate[bin/build.sh fail-fast gate]
```

Validation includes:
- allowed tags and attributes
- parent/ancestor constraints
- typed value constraints
- enum value constraints
- event contract checks

## 7. Runtime data and event flow

Core output bus is pull-based and synchronous.  
TUI runtime maps extension/runtime events to visible shell state.

```mermaid
flowchart LR
    Capability[Extension capability result] --> Output[Typed Output]
    Output --> CoreBus[Core output bus]
    CoreBus --> TuiRuntime[tui_runtime_pkg]
    TuiRuntime --> ShellState[tui_state + tui_notifications]
    ShellState --> Render[tui_shell + BSML surfaces]
```

## 8. Configuration and secrets boundaries

Configuration is layered.  
User-home config is merged with extension defaults and runtime overrides.  
Secrets are encrypted at rest and session-unlocked for runtime access.

- Config architecture: [core-config.md](./core-config.md)
- Secrets architecture: [core-secrets.md](./core-secrets.md)

## 9. Packaging and quality gates

`bin/build.sh` is the packaging gate for core and extensions.  
It runs lint, formatting checks, and tests as hard prerequisites.  
It also regenerates Sphinx API docs and validates BSML contracts before packaging.

Primary gates:
- `ruff check src tests extensions`
- `ruff format --check src tests extensions`
- `pytest -q`
- BSML schema validation for extension assets

## 10. Operational design constraints

- Keep extension boundaries explicit.  
- Keep service contracts typed.  
- Keep workflow definitions deterministic.  
- Keep shell rendering in `brave_tui` and domain logic in owning extensions.  
- Keep SDK contracts stable and re-exported through package `__init__` modules.
