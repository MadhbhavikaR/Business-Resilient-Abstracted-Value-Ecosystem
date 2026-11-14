# DOX: extensions/auth

## Purpose
Owns all credential and authentication logic, except the master-key login screen.

## Ownership
- `src/auth/`: extension entry, CLI commands, client, device flow, HTTP gateway, secret lock gate, record types, and the popup factory.
- `src/auth_services/`: shared service logic used by every popup.
- `src/auth_<kind>_popup/`: one folder for each popup kind, for example `auth_basic_popup/`.

## Local Contracts
- Keep all auth logic in this extension. Do not move it to `brave_tui` or any other extension.
- Keep the master-key login prompt, its services, and its files in `brave_tui`. Do not move them here.
- Name every popup folder `src/auth_<kind>_popup/`. Each folder contains:
  - `auth_<kind>_popup.bsml`
  - `auth_<kind>_popup.tcss`
  - `auth_<kind>_popup_controller.py`
  - `auth_<kind>_popup_model.py`
  - `auth_<kind>_popup_cli.py`
- Put validation in each `_model.py`.
- Put logic shared by several popups in `src/auth_services/`.
- Raise `ValueError` with a `fix:` line for an unknown input kind. Do not fall back to another kind.
- Import only `brave_tui_sdk` for TUI access. Do not import Textual. Do not import `brave_tui`.
- Open each screen through `brave_tui_sdk`.

## Work Guidance
- Test each popup factory branch, including the unknown-kind error.
- Keep secrets out of logs and out of error text.

## Verification
- `uv run --system-certs pytest -q tests/extensions/auth`
- `brave-core-sdk extension validate extensions/auth`
