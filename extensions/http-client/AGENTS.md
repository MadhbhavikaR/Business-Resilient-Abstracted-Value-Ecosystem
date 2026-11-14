# DOX: extensions/http-client

## Purpose
HTTP client service, CLI commands, and the HTTP screen.

## Ownership
- `src/http_client/services/`: the HTTP client service.
- `src/http_client/http_screen/`: the screen. Files are `http_client_http.bsml`, `.tcss`, `_controller.py`, `_model.py`, and `_cli.py`.
- `src/http_client/`: connection, redirect, request, and response types. Each class is in its own file.

## Local Contracts
- Keep redirects bounded. Use the bounded redirect handler. Do not follow redirects without a limit.
- Raise `RuntimeError` with a `fix:` line for a failed request. Raise `ValueError` for bad input.
- Keep the screen state in `_model.py`. Keep the controller free of direct HTTP calls.

## Verification
- `uv run --system-certs pytest -q tests/extensions/http_client`
- `brave-core-sdk extension validate extensions/http-client`
