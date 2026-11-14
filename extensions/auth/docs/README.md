# Auth Extension Docs

The auth extension provides bearer tokens for other extensions. It supports several identity flows per provider and environment.

- Help manual: [resources/help/README.md](../resources/help/README.md)
- Service manual: [resources/help/service.md](../resources/help/service.md)
- Foundational contract: [docs/architecture/foundational-extensions.md](../../../docs/architecture/foundational-extensions.md)

## Settings (`extensions.auth.*`)

- `refresh_skew_seconds`: seconds of early refresh before token expiry (default: 30).
- `providers.<name>.default`: default environment for the provider (`build`, `int`, `pre`, or `prod`).
- `providers.<name>.auth_type`: explicit auth mode override for the provider. Same values as `flow`.
- `providers.<name>.env.<env>.flow`: auth flow (`device_code`, `client_credentials`, `basic`, `personal_access_token`, `authorization_header`, or `environment`).
- `providers.<name>.env.<env>.client_id`, `scope`, `tenant_id`, `token_url`, `device_code_url`: OAuth parameters for the flow.
- `providers.<name>.open_browser`: open the verification URL automatically.
- `providers.<name>.verify_ssl`: verify TLS certificates for auth HTTP calls.

Secrets are never stored in config. Use `*_env` settings to name an environment variable that holds the token, password, or header value.

## Usage

```python
client = context.services.get("auth")
token = client.get_access_token("copilot")
response = client.request("copilot", "GET", "/v1/me")
```

## Behavior

- Each provider selects one flow with `providers.<name>.env.<env>.flow`.
- Device-code mode chooses:
  - MSAL mode when `tenant_id` is configured.
  - Endpoint mode when `device_code_url` is configured.
- Both device-code modes use the same popup lifecycle when a TUI host is present. The popup shows sign-in guidance and the verification URL when available. It stays visible while polling. It closes on every terminal path (success, cancellation, or failure).
- Tokens are stored encrypted under `auth.<provider>.token`. PAT values are stored encrypted under `auth.<provider>.personal_access_token.token`.
- A missing client secret for `client_credentials` raises a configuration error.
- Cancellation and recovery issues show a warning and `/login <provider>` guidance through the runtime notification channel.
- While the secret store is locked, auth opens a `secrets.locked` blocking event on the `blocking.events` channel. The TUI refuses to apply settings changes until the event resolves. A wrong master key keeps the event open. A correct master key closes it. Auth only opens the event. The TUI resolves it.

## Dependencies

- `http-client`: all token requests use the shared HTTP capability (`http.request`).
- Endpoint-based device-code flow needs only the Python standard library. The Microsoft device-code flow needs `msal`, which is the optional `auth` extra (`uv sync --extra auth`).

## Capabilities

- Provides: `auth`.
- Requires: `http.client`.
