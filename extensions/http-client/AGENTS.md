# DOX: extensions/http-client

## Purpose
HTTP service-provider extension used by auth and other peer extensions.

## Local Contracts
- Keep manifest metadata in [extension.yaml](./extension.yaml) and defaults in [config.yaml](./config.yaml).
- Keep runtime screen contracts in `src/http_screen/` (`http.bsml`, `http.tcss`, `http_cli.py`, `http_controller.py`, `http_model.py`).
- Keep request/response and redirect behaviors encapsulated in typed modules under `src/`.
- Keep shared provider wiring under `src/services/`.

## Verification
- `uv run --system-certs pytest -q tests/extensions/http_client`

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
