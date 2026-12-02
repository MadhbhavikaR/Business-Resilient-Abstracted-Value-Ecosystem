# brave-http-client

The `brave-http-client` extension provides a shared HTTP service. Other extensions use it to send requests without managing separate HTTP clients.

## Start here

- [API reference](./api.md): service and command contracts.
- [Configuration](./configuration.md): base URL, timeout, TLS verification, and connection pool options.
- [Service help](../resources/help/service.md): request options and response behavior.
- [User help](../resources/help/README.md): command-line commands.

## Service example

```python
client = context.services.get("http.client")
response = client.post(
    "/items",
    caller="<extension>",
    json_body={"id": 1},
    params={"verbose": "true"},
)
if response.ok:
    data = response.json
```

## Service dependencies

- Provides manifest capability: `http.request`.
- Exposes service key: `http.client`.
- Used by: [brave-auth](../../brave-auth/docs/README.md).
- Proxy routing uses [brave-proxy](../../brave-proxy/docs/README.md) when the caller is on its allowlist.
