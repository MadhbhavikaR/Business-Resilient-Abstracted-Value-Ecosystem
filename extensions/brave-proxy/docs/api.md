# brave-proxy API

This page lists the capability contract of brave-proxy. Other extensions read it.

## Capabilities

| Capability | Provided by | Use |
|------------|-------------|-----|
| `proxy.preflight` | `brave-proxy` | Probe an auth provider through the proxy policy. |
| `proxy.env` | `brave-proxy` | Build the proxy environment for a child process or MCP server launch. |

brave-proxy requires the `auth` and `http.client` capabilities. The `auth` service sends each probe.

## proxy.preflight

`preflight(payload)` returns a mapping.

Payload keys:

| Key | Required | Meaning |
|-----|----------|---------|
| `extension` | Yes | Name of the calling extension. |
| `provider` | Yes | Name of an auth provider. |
| `probe_target` | No | Path or URL to probe. Default `/`. |
| `purpose` | No | `external` or `mcp`. Default `external`. |
| `proxy_url` | No | Overrides the setting. |
| `no_proxy` | No | Overrides the setting. |

An empty value counts as absent. Any other unknown key fails with `ValueError`.

Result keys: `ok`, `status`, `provider`, `purpose`, `probe_target`, `summary`, `fix`. `fix` is empty when `ok` is true.

Errors:

- `RuntimeError`: the `auth` service is not loaded.
- `ValueError`: `extension` is blank, the provider is blank or unknown, or `purpose` is not allowed.

## proxy.env

`env(payload)` returns a mapping.

Payload keys: `extension`, `proxy_url`, `no_proxy`, `purpose`. The same rules apply as for preflight.

Result keys:

- `env`: a mapping with `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, and `NO_PROXY`. Empty when `proxied` is false.
- `purpose`: the caller purpose.
- `extension`: the caller name.
- `proxied`: true when the caller is on the whitelist.

The `env` mapping sets every proxy variable to the same `proxy_url`. `NO_PROXY` gets the `no_proxy` value.

A blacklisted caller gets an empty `env` and `proxied: false`. No proxy URL is needed for a blacklisted caller.

Errors:

- `ValueError`: `extension` is blank, no proxy URL is set for a whitelisted caller, or the scheme is not allowed.

## Whitelist and blacklist

Each extension name is on one list:

- Blacklist (default): requests are not proxied.
- Whitelist: requests are proxied.

The framework adds a name on install and removes it on uninstall. The `/proxy:settings` page moves names between lists.

The `http.client` capability reads `proxied` for each request. Every request names its caller, so routing follows the list entry of that caller.

## Purpose

`purpose` tags the caller. Allowed values are `external` and `mcp`. Default is `external`.

The proxy environment does not depend on `purpose`. Both values get the same variables.

## Settings

| Setting | Default | Meaning |
|---------|---------|---------|
| `extensions.brave-proxy.proxy_url` | `""` | Outbound proxy URL. |
| `extensions.brave-proxy.no_proxy` | `localhost,127.0.0.1` | Hosts that skip the proxy. |

The payload value wins over the setting.
