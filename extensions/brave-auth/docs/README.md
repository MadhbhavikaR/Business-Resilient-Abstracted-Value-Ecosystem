# brave-auth

The `brave-auth` extension provides authentication services to other extensions. It supports browser-based sign-in, service credentials, personal access tokens, and environment-based credentials.

## Start here

- [Configuration](./configuration.md): define providers, environments, and authentication flows.
- [API reference](./api.md): commands and the authentication service.
- [Service help](../resources/help/service.md): detailed flow behavior and browser token capture.
- [User help](../resources/help/README.md): command-line commands.

## Service example

```python
client = context.services.get("auth")
token = client.get_access_token("copilot")
response = client.request("copilot", "GET", "/v1/me")
```

## Service dependencies

- Provides: `auth`.
- Requires: `http.client`, provided by [brave-http-client](../../brave-http-client/docs/README.md).

## Related platform documentation

- [Core secret storage](../../../docs/architecture/core-secrets.md)
- [First-party extension overview](../../../docs/architecture/foundational-extensions.md)
