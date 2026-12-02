# Configure brave-http-client

This page describes the shared HTTP client settings and connection pools.

## Extension settings

Set these keys under `extensions.brave-http-client`:

| Setting | Default | Purpose |
|---|---:|---|
| `base_url` | empty | Base URL for relative request paths. |
| `timeout` | `10` seconds | Request timeout. |
| `verify_ssl` | `true` | Verify TLS certificates. Keep this enabled outside controlled local testing. |

## Connection pools

Each calling extension has its own connection pool. Set these keys under `extensions.<caller>`, where `<caller>` is the extension name:

| Setting | Default | Purpose |
|---|---:|---|
| `http_pool_enabled` | `true` | Reuse connections for that caller. |
| `http_pool_max_connections` | `10` | Maximum simultaneous connections per host for that caller. |
| `http_pool_idle_timeout_seconds` | `60` seconds | Close an unused pool after this interval. |

The connection limit applies to each host. It is not a total limit across all hosts.

## Related pages

- [Extension overview](./README.md)
- [Service help](../resources/help/service.md)
- [Core configuration](../../../docs/architecture/core-config.md)
