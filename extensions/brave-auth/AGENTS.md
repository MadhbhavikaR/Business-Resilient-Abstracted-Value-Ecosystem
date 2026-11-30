# DOX: extensions/brave-auth

## Purpose
Owns all credential and authentication logic, except the master-key login screen.

## Ownership
- `src/brave_auth/`: extension entry, CLI commands, client, device flow, HTTP gateway, secret lock gate, record types, the popup factory, and the browser token capture (`brave_auth_capture_*.py`).
- `src/brave_auth_services/`: shared service logic used by every popup.
- `src/brave_auth_<kind>_popup/`: one folder for each popup kind, for example `brave_auth_basic_popup/`.

## Local Contracts
- Keep all auth logic in this extension. Do not move it to `brave_tui` or any other extension.
- Keep the master-key login prompt, its services, and its files in `brave_tui`. Do not move them here.
- Name every popup folder `src/brave_auth_<kind>_popup/`. Each folder contains:
  - `brave_auth_<kind>_popup.bsml`
  - `brave_auth_<kind>_popup.tcss`
  - `brave_auth_<kind>_popup_controller.py`
  - `brave_auth_<kind>_popup_model.py`
  - `brave_auth_<kind>_popup_cli.py`
- Put validation in each `_model.py`.
- Put logic shared by several popups in `src/brave_auth_services/`.
- Raise `ValueError` with a `fix:` line for an unknown input kind. Do not fall back to another kind.
- Import only `brave_tui_sdk` for TUI access. Do not import Textual. Do not import `brave_tui`.
- Open each screen through `brave_tui_sdk`.

## Work Guidance
- Test each popup factory branch, including the unknown-kind error.
- Keep secrets out of logs and out of error text.
- Ask the user before any browser token capture. Run `AuthCaptureConsent` first. Start Edge only after the user answers yes.
- Do not capture a token for another origin or path than the provider config names.
- Keep the Edge launch in `brave_auth_capture_browser.py`. Do not import `brave-browser-cdp` from brave-auth.
- Check every capture origin against `origin_policy` (`brave_auth_capture_origin_policy.py`) when the provider loads. Refuse a capture provider without `origin`.

## Verification
- `uv run --system-certs pytest -q extensions/brave-auth/tests`
- `brave-core-sdk extension validate extensions/brave-auth`
