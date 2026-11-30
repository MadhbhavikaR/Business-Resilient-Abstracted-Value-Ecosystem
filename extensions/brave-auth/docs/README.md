# Auth Extension Docs

The auth extension provides bearer tokens for other extensions. It supports several identity flows per provider and environment.

- Help manual: [resources/help/README.md](../resources/help/README.md)
- Service manual: [resources/help/service.md](../resources/help/service.md)
- Foundational contract: [docs/architecture/foundational-extensions.md](../../../docs/architecture/foundational-extensions.md)

## Settings (`extensions.brave-auth.*`)

- `refresh_skew_seconds`: seconds of early refresh before token expiry (default: 30).
- `providers.<name>.default`: default environment for the provider (`build`, `int`, `pre`, or `prod`).
- `providers.<name>.env.<env>.auth_type`: alias for `flow`. When both keys are set, `auth_type` wins.
- `providers.<name>.env.<env>.flow`: auth flow (`device_code`, `client_credentials`, `basic`, `personal_access_token`, `authorization_header`, `environment`, or `capture`).
- `providers.<name>.env.<env>.client_id`, `scope`, `tenant_id`, `token_url`, `device_code_url`: OAuth parameters for the flow.
- `providers.<name>.env.<env>.open_browser`: open the verification URL automatically.
- `providers.<name>.env.<env>.verify_ssl`: verify TLS certificates for auth HTTP calls.
- `origin_policy.allowed_origins`: which origins `capture` can use. The default list is empty, so add origins before use. `providers.<name>.origin` is required for a `capture` provider. See the service manual.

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
- With a TUI, the device popup shows the code. Headless runs print the code and URL.
- Tokens are stored encrypted under `auth.<provider>.token`. PAT values are stored encrypted under `auth.<provider>.personal_access_token.token`.
- A missing client secret for `client_credentials` raises an error. Store it under `auth.<provider>.client_secret` or set `BRAVE_AUTH__<PROVIDER>__CLIENT_SECRET`.
- A cancelled device-code flow shows a warning with `/login <provider>` as the action.
- While the secret store is locked, auth opens a `secrets.locked` blocking event on the `blocking.events` channel.

## Dependencies

- `brave-http-client`: brave-auth requires the `http.client` service for token requests.
- Endpoint-based device-code flow needs only the Python standard library. The Microsoft device-code flow needs `msal`, which is the optional `auth` extra (`uv sync --extra auth`).

## Capabilities

- Provides: `auth`.
- Requires: `http.client`.
