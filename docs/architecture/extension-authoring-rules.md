# Extension Authoring Rules

Practical baseline for new BRAVE extensions. These rules are mandatory for built-in extensions and strongly recommended for external extensions.

## 1. Required Layout

Every extension directory must include:

- `extension.yaml` (manifest, required)
- `config.yaml` (default extension settings, required)
- `src/` (all Python source modules/packages)
- `docs/` (human-readable extension documentation)
- `tests/` (extension test suite)
- `workflows/` (workflow asset boundary; may start empty)
- `resources/help/README.md` (manual index, required)
- `src/<screen_name>/` with screen-local assets and logic:
  - `<screen_name>.bsml` (view contract)
  - `<screen_name>_controller.py` (controller wiring)
  - `<screen_name>_model.py` (screen model types/state)
  - `<screen_name>_cli.py` (screen CLI contract)
- `src/services/` with shared service modules:
  - `<service_name>_service.py` (for shared capabilities consumed by screen controllers/CLI)
- extension code modules/packages with extension-scoped names to avoid import collisions

Use [extensions/auth](../../extensions/auth) as the canonical required layout reference. Mirror its directory shape (`extension.yaml`, `config.yaml`, `src/`, `src/services/`, `resources/help/`, `docs/`, `tests/`, `workflows/`) when creating or refactoring first-party extensions.

## 2. SDK Boundary (Mandatory)

External extension repositories must depend on `brave-core-sdk` and import extension contracts from `brave_core_sdk`.

- Allowed contract imports: `brave_core_sdk.ExtensionContract`, `brave_core_sdk.Output`, `brave_core_sdk.CliExtensionContract`, `brave_core_sdk.CliInvocation`.
- Disallowed for external extension repos: importing contract types from `brave.core.*`.
- If core-only services are required, expose them as explicit SDK contracts first, then consume those contracts in extensions.

## 3. Manifest And Dependencies

`extension.yaml` must follow core manifest contracts in [core-extensions.md](core-extensions.md):

- `name`, `version`, `entry_point` must be present and valid.
- Dependency versions must be exact pins.
- Dependency entries may use:
  - string form: `name==1.2.3`
  - mapping form: `name`, `version`, optional `source`
- Supported `source` schemes: `local:`, `git:`, `pypi:`, `zip:`.

If an extension consumes services from another extension, it must declare that dependency explicitly in `dependencies` and, when applicable, list the consumed capability in `required_capabilities`.

## 4. TUI Integration Contract

When integrating with TUI behavior, extensions must consume the SDK service from `context.services`:

- `tui.sdk`

Do not bind extension business logic directly to Textual widgets or Textual runtime internals.

Use the generated SDK references as the canonical API surface:

- [brave-core-sdk-reference.md](brave-core-sdk-reference.md) for extension/base contracts.
- [tui-sdk-reference.md](tui-sdk-reference.md) for TUI runtime namespaces.

## 5. SDK API References (Generated)

The canonical extension-facing SDK references are generated with Sphinx autodoc
from source type hints and Google-style docstrings:

```bash
uv run --system-certs sphinx-build -b html docs/sphinx docs/sphinx/_build/html
```

`./bin/build.sh` runs this automatically before build targets and also enforces
SDK docstring quality with `ruff check --select D`.
`./bin/build.sh` also validates every extension `.bsml` file against the TUI SDK
BSML schema rules and fails the package build on first violation. Validation
checks supported tags, allowed attributes, parent-child structure, and strict
attribute value contracts for boolean, enum, and date/time fields.
Each component now publishes its own schema contract through
`ComponentSpec.schema()`, so new component registrations can extend validation
without editing validator internals.

## 6. Workflow Configuration Rules

For workflow-driven extensions:

- Keep reusable workflow definitions in extension-owned YAML files (example: [extensions/contract-workflow/workflow.yaml](../../extensions/contract-workflow/workflow.yaml)).
- Step `action` identifiers must map to implemented capability handlers.
- Workflow definitions must remain deterministic and side-effect boundaries must be explicit in extension services.
- UI rendering concerns belong to extension workspace modules; orchestration concerns belong to workflow/runtime modules.

## 7. Settings Schema And Overrides

Each `config.yaml` must include `settings_schema.descriptions` for setting-level descriptions shown in `/extensions:settings`.

Required shape:

```yaml
settings_schema:
  descriptions:
    exact:
      timeout: "Request timeout in seconds"
    regex:
      '^providers\.[^.]+\.flow$': "Auth flow for provider"
```

Rules:

- `exact` targets one flattened dotted key.
- `regex` targets repeated key families and is matched with full regular-expression matching.
- Every flattened leaf setting key should resolve to a description through `exact` or `regex`.

Override precedence for extension settings is inherited from core config rules in [core-config.md](core-config.md):

1. extension-local defaults (`ext:<plugin>` layer; lowest)
2. central config files (`file:<stem>`)
3. BRAVE home config (`home`)
4. environment (`env`; highest)

## 8. Validation Gates

A change is incomplete until both pass:

```bash
uv run --system-certs ruff check src tests extensions
uv run --system-certs pytest -q
```

Targeted tests should be added/updated for:

- command registration and invocation paths
- workflow/capability behavior
- TUI SDK integration paths
- settings schema coverage when new config keys are introduced

## 9. Non-Negotiable Authoring Checklist

Before merging a new extension or extension refactor:

- manifest contracts are valid and dependency pins are exact
- help index exists and links to real pages
- config defaults are namespaced and include `settings_schema.descriptions`
- extension consumes TUI capabilities via `tui.sdk` APIs (no direct Textual coupling)
- workflows/capabilities are mapped and tested
- lint and full tests pass

## 10. Extension CSS Contract (Mandatory)

Extension styles must be extension-owned and loaded from the extension resource tree:

- Allowed location: `resources/**/*.tcss` under the extension root.
- Runtime scope: styles are loaded with workspace scope (`#workspace`) only.
- Selector naming mandate: every extension selector token must use an extension-name prefix:
  - Example extension name: `odcs-contracts`
  - Valid: `#odcs-contracts-panel`, `.odcs-contracts-grid`, `.odcs-contracts-status-pill`
  - Invalid: `#panel`, `.table`, `.status`
- Restricted shell tokens may not be targeted:
  - `header`, `footer`, `command-center`, `command-input`, `command-suggestions`, `workspace`
- Non-compliant stylesheets are rejected and surfaced as warnings (notification + runtime log).

## 11. BSML Screen Contract (Mandatory)

BSML files are not documentation-only placeholders. They are part of runtime UI contracts.

- If an extension owns popup or workspace rendering flows, its code should read
  screen-local BSML files in `src/<screen_name>/<screen_name>.bsml` and use those
  literals for default titles, hints, labels, or placeholders.
- Keep widget ids in code aligned with ids declared in BSML.
- Keep BSML and TCSS in the same ownership boundary as the extension code that
  renders those widgets.
- Keep Python focused on behavior and orchestration, not widget layout:
  - put structure, labels, placeholders, and control defaults in BSML
  - keep extension visual style in TCSS
  - keep Python for event wiring, validation, capability calls, and state transitions

Recommended flow:

1. define UI contract in `src/<screen_name>/<screen_name>.bsml`
2. define screen styles in `src/<screen_name>/*.tcss` when needed
3. load BSML/TCSS in extension runtime and bind events in Python
4. keep business logic outside screen construction code

Extensions can introspect and pre-validate this contract through SDK runtime APIs:

- `tui.sdk.runtime.style_contract()`
- `tui.sdk.runtime.validate_stylesheet(extension_name, css_text)`

### BSML authoring notes for form controls

Prefer BSML controls over ad-hoc shell prompts when collecting user input:

- standard controls: `input`, `textarea`, `checkbox`, `switch`, `select`, `radio-group`
- date/time controls: `date-picker`, `time-picker`, `calendar-picker`
- use `name` for form payload keys and `id` for event targeting and style hooks
- use `required`, and for picker controls optionally `min` / `max`
