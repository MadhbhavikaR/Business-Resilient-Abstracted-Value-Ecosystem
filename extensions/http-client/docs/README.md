# HTTP Client Extension Docs

The http-client extension provides the shared `http.request` capability. Other extensions use it for outgoing HTTP calls, so they do not manage their own clients.

- Help manual: [resources/help/README.md](../resources/help/README.md)
- Service manual: [resources/help/service.md](../resources/help/service.md)
- Foundational contract: [docs/architecture/foundational-extensions.md](../../../docs/architecture/foundational-extensions.md)

## Usage

```python
client = context.services.get("http.client")
response = client.post("/items", json_body={"id": 1}, params={"verbose": "true"})
if response.ok:
    data = response.json
```

## Behavior

- Stdlib-only `urllib` transport.
- Relative paths resolve against `base_url`. Absolute `http(s)` URLs are used as-is.
- `json_body` sends JSON and `form_body` sends form data. They are mutually exclusive.
- Non-2xx responses return `HttpResponse` (inspect `ok` and `status`).
- Timeouts raise `HttpTimeoutError`. Connection failures raise `HttpConnectionError`.
- TLS certificate verification is on by default. Set `verify_ssl: false` only for controlled local testing.
- DEBUG request logging masks bearer tokens in `Authorization` headers.

## Settings (`extensions.http-client.*`)

- `base_url`: default base URL for relative request targets (default: empty).
- `timeout`: request timeout in seconds (default: 10).
- `verify_ssl`: verify TLS certificates for outgoing requests (default: true).

## Capabilities

- Provides: `http.request`.
- Consumed by: `auth` (requires `http.client`).
