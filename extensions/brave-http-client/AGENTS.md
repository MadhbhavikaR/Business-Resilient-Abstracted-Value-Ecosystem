# DOX: extensions/brave-http-client

## Purpose
HTTP client service, CLI commands, and the HTTP screen.

## Ownership
- `src/brave_http_client/services/`: the HTTP client service.
- `src/brave_http_client/http_screen/`: the screen. Files are `brave_http_client_http.bsml`, `.tcss`, `_controller.py`, `_model.py`, and `_cli.py`.
- `src/brave_http_client/`: connection pool, proxy route, request, and response types. Each class is in its own file.

## Local Contracts
- Keep redirects bounded. `urllib3.Retry` caps the count at `max_redirects`. Connect and read errors are never retried. Do not follow redirects without a limit.
- Keep connection pools per caller. Each caller reads `extensions.<caller>.http_pool_*` settings. Pool keys include the caller, the proxy URL, and TLS verification.
- Route a call through `brave-proxy` only when the payload says `proxied`. Fail closed when the proxy URL is empty.
- Raise `RuntimeError` with a `fix:` line for a failed request. Raise `ValueError` for bad input.
- Keep the screen state in `_model.py`. Keep the controller free of direct HTTP calls.

## Verification
- `uv run --system-certs pytest -q extensions/brave-http-client/tests`
- `brave-core-sdk extension validate extensions/brave-http-client`
