# Foundational Extensions

Top-level extensions under extensions/ provide shared services and orchestrated capabilities for other plugins. Extension layout is enforced to match [extensions/auth](../../extensions/auth): each extension directory includes `extension.yaml`, `config.yaml`, `src/`, `src/services/`, `resources/help/README.md`, `docs/`, `tests/`, and `workflows/` (may start empty). TUI view assets are organized under purpose-named screen packages inside `src/` (for example `src/auth_screen/auth.bsml` and `src/auth_screen/auth_controller.py`).

This page is intended to be copy-ready for other repositories: it documents the foundational extension contracts and capabilities an extension author or agent can rely on when building new extensions.

## Distribution as Wheels

Foundational extensions can be packaged independently as installable wheels.

### Build command

```bash
./bin/build.sh
```

Default output directory is ./output; override with --output-dir <path>. The builder scans foundational extensions under `extensions/` and example extensions under `examples/extensions/`, syncs [tool.brave.extension_wheels] in pyproject.toml, and emits one wheel per discovered extension.

### Installation examples

```bash
uv pip install output/brave_extension_http_client-0.1.0-py3-none-any.whl
uv pip install output/brave_extension_brave_tui-0.1.0-py3-none-any.whl
uv pip install output/brave_extension_auth-0.1.0-py3-none-any.whl
```

For release consumers, use `./bin/install.sh --tag <release-tag>` to download wheel assets from GitHub Releases and install the foundational/core BRAVE package set in one step.

Wheel payload contract:
- Python modules/packages required by the extension entry point.
- Extension manifest/config metadata bundled as package files discoverable by BRAVE source resolution.
- Markdown help manuals from resources/help/ for in-product and author-facing documentation.

## Foundational Capability Map

| Extension | Manifest Capability | Published Service | Required Capabilities | Primary Responsibility |
| --- | --- | --- | --- | --- |
| http-client | http.request | http.client | (none) | Shared HTTP transport using urllib with JSON/form helpers and timeout/TLS controls. |
| auth | auth | auth | http.client | Provider-based auth orchestration for device-code, client-credentials, basic, personal_access_token, authorization_header, and environment modes. |
| brave_tui | tui | tui.sdk | (none) | Textual runtime shell, command system, workflow UX primitives, notifications, status, surfaces, and popup APIs. |

## Slash Command Contract

Use namespaced slash commands where available so operators know ownership at a glance.

- Workflow lifecycle commands use `/workflow:<command>`.
- TUI runtime commands use `/tui:<command>`.
- Extension management commands use `/extensions:<command>` and `/extension:<command>`.

Current canonical commands:

- Workflow:
  - `/workflow:cancel`
  - `/workflow:resume`
  - `/workflow:resume:list`
  - `/workflow:discard <workflow-id> confirm`
- Runtime:
  - `/status`
  - `/logs`
  - `/help`
  - `/quit`
  - `/notifications`
  - `/reload confirm`
  - `/retry`
  - `/tui:status`
  - `/tui:help`
  - `/tui:quit`
  - `/tui:logs`
  - `/tui:notifications`
- Auth:
  - `/login <provider>`
- Extensions:
  - `/extensions:list`
  - `/extension:settings <name>`
  - `/extension:install <source>`
  - `/extension:disable <name>`
  - `/extension:enable <name>`
  - `/extension:remove <name> <keep-settings|purge>`
  - `/updates:install <cli|extension> ...`

Both namespaced and short forms are part of the runtime contract where registered (for example `/status` + `/tui:status`).

## TUI Interaction Defaults

The TUI runtime defaults to hybrid interaction mode: keyboard and mouse together.

- Keyboard: command lane shortcuts, suggestions, slash command execution, workflow actions.
- Keyboard clipboard parity: editable fields support copy/cut/paste shortcuts for both control and super modifier keys.
- Mouse: popup interaction, table navigation, notification/read toggles, clickable surfaces.
- Modal and popup surfaces are bounded implicitly by the TUI runtime theme (responsive width/height with scrolling) and must remain within workspace viewport limits.
- Extension-rendered pages shown through the TUI SDK runtime API are mounted inside the workspace container with responsive scrolling and cannot exceed workspace viewport bounds.
- Runtime-loaded extension TCSS must target extension-prefixed `#id`/`.class` tokens only (`<extension-name>-*`); type selectors are rejected by the stylesheet contract.
- Workspace activity pages (for example logs, notifications, and extension list) must keep bordered content in an inner viewport pane and expose overflow using scrollbars when content exceeds the workspace height.

Extension authors should keep keyboard parity for all mouse-driven actions.

## Extension Authoring Baseline

New extension work (developer or agent) must follow:

- extension-authoring-rules.md
- brave-core-sdk-reference.md
- tui-sdk-reference.md

Regenerate SDK references whenever src/brave_core_sdk/ or src/brave_tui_sdk/ changes:

```bash
uv run --system-certs sphinx-build -b html docs/sphinx docs/sphinx/_build/html
```

## Minimal Consumer Template (Copy To New Repo)

1. Declare dependencies in extension.yaml:

```yaml
dependencies:
  - name: http-client
    version: "1.0"
    source: pypi:brave-extension-http-client
  - name: auth
    version: "1.0"
    source: pypi:brave-extension-auth
required_capabilities:
  - http.client
  - auth
```

2. Resolve services in run(context):

```python
http = context.services.get("http.client")
auth = context.services.get("auth")
_token = auth.get_access_token("copilot")
response = auth.request("copilot", "GET", "https://api.github.com/user")
```

3. For TUI-integrated extensions, consume tui.sdk rather than direct Textual APIs:

```python
sdk = context.services.get("tui.sdk")
if sdk is not None:
    sdk.commands.register(
        "/example:run",
        description="Run example workflow",
        handler=lambda app, args: "ok",
        allow_when_locked=True,
    )
```

## Manual Index Contract

- Every foundational extension must provide resources/help/README.md.
- The README acts as the manual index and must link to at least one markdown help page.
- Command-capable extensions should provide command-specific markdown manuals that can be rendered by runtime UIs.

## http-client Details

Stdlib-only urllib HTTP client.

### Usage

```python
client = context.services.get("http.client")
response = client.post("/items", json_body={"id": 1}, params={"verbose": "true"})
if response.ok:
    data = response.json
```

### Behavior

- Relative paths resolve against configured base_url; absolute http(s) URLs are used as-is.
- json_body sends JSON and form_body sends form data; they are mutually exclusive.
- Non-2xx responses are returned as HttpResponse (inspect ok and status).
- Timeouts raise HttpTimeoutError; connection failures raise HttpConnectionError.
- TLS certificate verification is enabled by default; set verify_ssl: false only for controlled local testing.
- DEBUG request logging masks bearer tokens in Authorization headers.

### Configuration (extensions.http-client.*)

- base_url default origin for relative paths.
- timeout request timeout in seconds (default: 10).
- verify_ssl verify server TLS certificates (default: true).

## auth Details

Depends on stdlib plus msal for Microsoft device-code flow; endpoint-based device-code flow is also supported for providers such as GitHub OAuth apps.

### Usage

```python
client = context.services.get("auth")
token = client.get_access_token("copilot")
response = client.request("copilot", "GET", "/v1/me")
```

### Behavior

- Per-provider flow via providers.<name>.flow:
  - device_code
  - client_credentials
  - basic
  - personal_access_token
  - authorization_header
  - environment
- Device-code mode chooses:
  - MSAL mode when tenant_id is configured.
  - Endpoint mode when device_code_url is configured.
- Both device-code modes use the same popup lifecycle contract when a TUI host is present:
  - open popup with sign-in guidance and verification URL when available
  - keep popup visible during polling/auth wait
  - close popup in all terminal paths (success, cancellation, or failure)
- Tokens are persisted encrypted under auth.<provider>.token.
- PAT values are persisted encrypted under auth.<provider>.personal_access_token.token.
- Missing client secret for client-credentials raises a configuration error.
- Cancellation and auth recovery surface user-facing warnings and `/login <provider>` recovery guidance through the runtime notification channel.

### Configuration (extensions.auth.*)

- providers.<name>.flow
- providers.<name>.auth_type
- providers.<name>.client_id
- providers.<name>.client_secret (via secret store or env)
- providers.<name>.tenant_id
- providers.<name>.scope
- providers.<name>.token_url
- providers.<name>.device_code_url
- providers.<name>.open_browser
- providers.<name>.verify_ssl
- refresh_skew_seconds

## tui Details

Interactive Textual shell runtime.

### Published Services

- tui.sdk: namespaced extension SDK (commands, capabilities, events, surfaces, status, notifications, artifacts, state, breadcrumbs, workflow, runtime).

### Core Extension Author Flows

- Register slash commands and manuals through sdk.commands.register.
- Open schema-driven input forms through sdk.runtime.open_input_form_popup.
- Publish status and notifications through sdk.status and sdk.notifications.
- Run workflow definitions through sdk.workflow.run.
