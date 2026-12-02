# brave-auth API

This page lists the commands and service contract provided by `brave-auth`.

## Commands

| Command | Inputs | Result |
|---|---|---|
| `auth:providers` | None | Lists configured provider names. |
| `auth:check <provider>` | Provider name; optional `--env ENV` | Acquires a token and reports its length. It does not print the token. |

Run a command without the terminal interface:

```bash
brave exec --extension ./extensions/brave-auth auth:providers
brave exec --extension ./extensions/brave-auth auth:check copilot
```

## Service

The extension provides the `auth` service.

| Method | Purpose |
|---|---|
| `get_access_token(provider)` | Gets a token for the named provider. |
| `request(provider, method, path, ...)` | Sends an authenticated request for the provider. |

The service supports the flows listed in [Configuration](./configuration.md). It stores credentials in the encrypted BRAVE secret store.

## Dependencies

- Provides: `auth`.
- Requires: `http.client`, provided by brave-http-client.

## Related pages

- [Overview](./README.md)
- [Configuration](./configuration.md)
- [Service behavior and authentication flows](../resources/help/service.md)
