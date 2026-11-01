# DOX: extensions/auth

## Purpose
Auth provider extension that exposes token acquisition flows to peer extensions.

## Local Contracts
- Keep manifest metadata in [extension.yaml](./extension.yaml) and defaults in [config.yaml](./config.yaml).
- Keep runtime screen contracts in `src/auth_screen/` (`auth.bsml`, `auth.tcss`, `auth_mode_forms.bsml`, `auth_mode_forms.tcss`).
- Keep service-provider logic under `src/services/` and return service objects through `provide_services`.
- Keep auth mode popup literals sourced from `src/auth_screen/`.

## Verification
- `uv run --system-certs pytest -q tests/extensions/auth`

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
