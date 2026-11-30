# auth service

Provides the auth service for token acquisition and authenticated requests.

## Supported Auth Modes

- `device_code` — interactive OAuth device-code flow
- `client_credentials` — OAuth machine-to-machine flow
- `basic` — HTTP Basic authentication (username/password)
- `personal_access_token` — PAT-based authentication
- `authorization_header` — explicitly supplied `Authorization` header value
- `environment` — credentials/token sourced from environment variables
- `capture` — Bearer token captured from the user's own signed-in Edge session (see below)

## Browser Token Capture (`capture`)

Use `capture` when a site issues a Bearer token only inside a browser session.
Set `capture` as the provider's `auth_type` for any site. The auth extension opens
Microsoft Edge on a private profile and reads the `Authorization: Bearer` header of
page requests to the configured origin.

- Before Edge starts, the user sees a consent prompt. Only a yes starts the capture.
- `origin` is required when a `capture` provider is added. A missing origin stops the auth extension at load with a `fix:` message.
- The origin must be in `origin_policy.allowed_origins`. Any other origin stops the auth extension at load.
- The token must match `origin`. When `path_prefix` is set, the request path must also match it. Any other request is ignored.
- A token that expires within 30 seconds is rejected.
- The token is stored encrypted in the auth store under `auth.<provider>.token`.
- Edge closes after the capture. Sign in again when the token expires.
- Nothing is printed or logged.

Set the allowlist under `extensions.brave-auth.origin_policy`:

```yaml
origin_policy:
  allowed_origins:
    - "https://app.example.test"
```

- Capture runs only for an origin in `allowed_origins`. The default list is empty, so every capture is refused until you add an origin.
- Add each origin before you add its provider. The check runs when the auth extension loads.

Add a provider with its origin:

```yaml
providers:
  my-site:
    auth_type: capture
    origin: "https://app.example.test"
    start_path: "/login"
    path_prefix: "/api/"
    timeout_seconds: 300
```

`origin` is required. Set it with a scheme and host only.
Use `http` only for `127.0.0.1` or `localhost`.
`path_prefix` defaults to `/`, which matches any path on the origin.
`start_path` defaults to `/`, the page that Edge opens to start the sign-in.
Set `timeout_seconds` between 1 and 600.

## Marketplace Provider (Device Code)

Use endpoint-based device-code flow for GitHub OAuth apps by setting both
`device_code_url` and `token_url`:

```yaml
extensions:
  brave-auth:
    providers:
      marketplace:
        default: pre
        env:
          pre:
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
  brave-auth:
    providers:
      gateway:
        default: pre
        env:
          pre:
            flow: authorization_header
            authorization_header: "Bearer abc123"
```

The secret store key `auth.<provider>.authorization_header.value` takes priority over the config value.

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
  brave-auth:
    providers:
      marketplace:
        default: pre
        env:
          pre:
            flow: personal_access_token
```

Store the token under:
- `auth.<provider>.personal_access_token.token`

## Credential Popups

The auth extension ships a device-code popup, a capture consent popup, and one credential popup per mode:
`brave_auth_device_popup`, `brave_auth_capture_popup`, `brave_auth_basic_popup`, `brave_auth_personal_access_token_popup`,
`brave_auth_authorization_header_popup`, `brave_auth_environment_popup`, and
`brave_auth_client_credentials_popup`.
