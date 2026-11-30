# DOX: src/brave_tui_sdk

## Purpose
Public TUI contract. Extensions use it to add commands, surfaces, events, state, and workflow steps to the command center.

## Local Contracts
- Keep these namespaces stable: `commands`, `capabilities`, `events`, `surfaces`, `status`, `notifications`, `artifacts`, `canvas`, `state`, `workflow`, `runtime`. Do not rename or remove them without a new ADR.
- Expose the namespaces through `TuiExtensionSdk` (`extension_sdk.py`). Extensions read them from `context.services["tui.sdk"]`.
- Call each `runtime.*` method on `.runtime`. Calling it on another namespace fails at load time.
- Keep Textual imports out of extensions. The SDK owns the Textual boundary.
- Reusable widgets live in `screen_components/`. Do not copy a widget into an extension.

## Work Guidance
- Read [tui-sdk-reference.md](../../docs/architecture/tui-sdk-reference.md) before you change a public name.
- Update the reference page in the same change when a public name changes.

## Verification
- `uv run --system-certs pytest -q tests/brave_tui_sdk`
- `./bin/build.sh --target core`

## Child DOX Index
- [screen_components](./screen_components/AGENTS.md): reusable BSML component folders.
