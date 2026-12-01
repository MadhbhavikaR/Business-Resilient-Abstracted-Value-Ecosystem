# Configure brave-auth

This page describes the settings for authentication providers.

## Where settings live

Set provider configuration under `extensions.brave-auth`.

Each provider has a default environment and one or more environment definitions. Each environment selects one authentication flow.

## Provider settings

| Setting | Purpose |
|---|---|
| `providers.<name>.default` | Selects the default environment. |
| `providers.<name>.env.<env>.flow` | Selects the authentication flow. |
| `providers.<name>.env.<env>.auth_type` | Alias for `flow`. When both are set, `auth_type` takes precedence. |
| `client_id`, `scope`, `tenant_id` | OAuth application settings. |
| `token_url`, `device_code_url` | Endpoints for device-code login. |
| `open_browser` | Opens the verification page during device-code login. |
| `verify_ssl` | Controls TLS certificate verification for authentication requests. |

The full setting path is `providers.<name>.env.<env>.<setting>`.

## Supported flows

| Flow | Use |
|---|---|
| `device_code` | Sign in through a browser using a one-time code. |
| `client_credentials` | Authenticate a service without a person signing in. |
| `basic` | Send a username and password using HTTP Basic authentication. |
| `personal_access_token` | Use an existing personal access token. |
| `authorization_header` | Send a complete Authorization header value. |
| `environment` | Read credentials from environment variables. |
| `capture` | Capture a bearer token from the user's own signed-in Edge session after consent. |

## Store secrets outside configuration

Do not put passwords, tokens, or private keys in `config.yaml`. Store them in the encrypted secret store. Use the `*_env` settings to name environment variables when a flow reads credentials from the environment.

See [Core secrets](../../../docs/architecture/core-secrets.md).

## Browser capture security

The `capture` flow requires an explicit origin and an allowlist entry. Configure `origin_policy.allowed_origins` before you add a capture provider.

See the [capture service guide](../resources/help/service.md#browser-token-capture-capture) for the consent and origin checks.

## Related pages

- [Extension overview](./README.md)
- [API reference](./api.md)
- [User help](../resources/help/README.md)
