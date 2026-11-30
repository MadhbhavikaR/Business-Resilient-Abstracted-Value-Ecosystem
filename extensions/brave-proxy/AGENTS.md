# DOX: brave-proxy

## Purpose
Provide the `proxy.preflight` and `proxy.env` capabilities. Reuse the `auth` service for probes. Own the proxy environment policy.

## Ownership
- `src/brave_proxy/`: all extension code. One class per module. Prefix every module with `brave_proxy_`.
- `config.yaml`: defaults. Must match `brave_proxy_settings.py`.
- `docs/api.md`: capability contract. Keep it in step with the code.
- `resources/help/`: user help. Keep it in step with the CLI and TUI.

## Local Contracts
- Do not add a default auth provider. The consumer names the provider.
- Do not add MCP-specific routing. `purpose` only tags the caller.
- Reject unknown payload keys and unknown purposes with `ValueError`.
- Allow only `http`, `https`, `socks5`, and `socks5h` proxy schemes.
- Keep one execution path. CLI, TUI, and capabilities call `BraveProxyService`.

## Work Guidance
- Run `brave-core-sdk extension validate extensions/brave-proxy` after a manifest change.
- Update `docs/api.md` and the help pages after a contract change.

## Verification
- `brave-core-sdk extension validate extensions/brave-proxy`
- `uv run --system-certs pytest -q extensions/brave-proxy/tests`

## Child DOX Index
- None.
