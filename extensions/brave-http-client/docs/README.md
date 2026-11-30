# HTTP Client Extension Docs

The brave-http-client extension provides the shared `http.request` capability. Other extensions use it for outgoing HTTP calls, so they do not manage their own clients.

- Help manual: [resources/help/README.md](../resources/help/README.md)
- Service manual: [resources/help/service.md](../resources/help/service.md)
- Foundational contract: [docs/architecture/foundational-extensions.md](../../../docs/architecture/foundational-extensions.md)

## Usage

```python
client = context.services.get("http.client")
response = client.post("/items", caller="<extension>", json_body={"id": 1}, params={"verbose": "true"})
if response.ok:
    data = response.json
```

## Behavior

- Transport uses `urllib3`.
- Relative paths resolve against `base_url`. Absolute `http(s)` URLs are used as-is.
- Each request names its caller. The caller name selects the pool and the proxy route.
- Requests from a caller in the brave-proxy whitelist go through the proxy. Other requests go direct. A whitelisted caller with no proxy URL fails with `HttpConnectionError`.
- `json_body` sends JSON and `form_body` sends form data. They are mutually exclusive.
- Non-2xx responses return `HttpResponse` (inspect `ok` and `status`).
- Timeouts raise `HttpTimeoutError`. Connection failures raise `HttpConnectionError`.
- TLS certificate verification is on by default. Set `verify_ssl: false` only for controlled local testing.
- DEBUG request logging masks bearer tokens in `Authorization` headers.

## Settings (`extensions.brave-http-client.*`)

- `base_url`: default base URL for relative request targets (default: empty).
- `timeout`: request timeout in seconds (default: 10).
- `verify_ssl`: verify TLS certificates for outgoing requests (default: true).

## Connection pooling

Each calling extension has its own pool. Set these keys under `extensions.<caller>.*`, where `<caller>` is the caller name:

- `http_pool_enabled`: reuse connections (default: true). When false, each request opens a new connection.
- `http_pool_max_connections`: connections per host for that caller (default: 10). Requests wait when all connections are busy.
- `http_pool_idle_timeout_seconds`: seconds an unused pool stays open (default: 60).

`http_pool_max_connections` applies per host. It does not cap the total for a caller across all hosts.

## Capabilities

- Provides: `http.request`.
- Consumed by: `brave_auth` (requires `http.client`).
