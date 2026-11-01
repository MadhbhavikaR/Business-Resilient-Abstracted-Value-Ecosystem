# auth service

Provides the auth service for token acquisition and authenticated requests.

## Supported Auth Modes

- `device_code` — interactive OAuth device-code flow
- `client_credentials` — OAuth machine-to-machine flow
- `basic` — HTTP Basic authentication (username/password)
- `personal_access_token` — PAT-based authentication
- `authorization_header` — explicitly supplied `Authorization` header value
- `environment` — credentials/token sourced from environment variables

## Marketplace Provider (Device Code)

Use endpoint-based device-code flow for GitHub OAuth apps by setting both
`device_code_url` and `token_url`:

```yaml
extensions:
  auth:
    providers:
      marketplace:
        flow: device_code
        client_id: xxxxxxx
        scope: "read:user read:org repo gist codespace"
        device_code_url: "https://github.com/login/device/code"
        token_url: "https://github.com/login/oauth/access_token"
        open_browser: true
        verify_ssl: false
```

Behavior:
- Starts device-code flow via `device_code_url`.
- Polls `token_url` using grant type `urn:ietf:params:oauth:grant-type:device_code`.
- Honors `interval` / `slow_down` semantics from provider responses.
- Stores token records encrypted under `auth.<provider>.token`.

## Authorization Header Mode

Use this mode when callers already provide a complete `Authorization` header
format and auth should forward it as-is:

```yaml
extensions:
  auth:
    providers:
      gateway:
        flow: authorization_header
        authorization_header: "Bearer abc123"
```

## Environment Mode

Use this mode when credentials must come from environment variables at runtime.
By default, auth resolves in this order:

1. `BRAVE_AUTH__<PROVIDER>__AUTHORIZATION_HEADER`
2. `BRAVE_AUTH__<PROVIDER>__TOKEN` (sent as `Bearer <token>`)
3. `BRAVE_AUTH__<PROVIDER>__USERNAME` + `BRAVE_AUTH__<PROVIDER>__PASSWORD` (sent as Basic)

You can override variable names using config keys such as
`authorization_header_env`, `token_env`, `username_env`, and `password_env`.

## Personal Access Token Mode

Use PAT mode when you already have a token and do not need OAuth exchange:

```yaml
extensions:
  auth:
    providers:
      marketplace:
        flow: personal_access_token
```

Store the token under:
- `auth.<provider>.personal_access_token.token`

## Auth-owned TUI screens

The auth extension publishes runtime popup screen contracts for each auth mode:

- Device flow popup (`auth-device-popup`) using [`auth.bsml`](../../src/auth_screen/auth.bsml) / [`auth.tcss`](../../src/auth_screen/auth.tcss)
- Mode popup family (`auth-mode-screens`) using [`auth_mode_forms.bsml`](../../src/auth_screen/auth_mode_forms.bsml) / [`auth_mode_forms.tcss`](../../src/auth_screen/auth_mode_forms.tcss)
  - basic
  - personal_access_token
  - authorization_header
  - environment
  - client_credentials

`auth_popup_screens.py` loads these BCML literals at runtime and applies them
as widget defaults (titles, hints, placeholders, and status text).
