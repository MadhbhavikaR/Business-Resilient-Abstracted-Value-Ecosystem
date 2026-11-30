# Proxy environment

Use the proxy environment to send outbound traffic of a child process or an MCP server through the proxy.

## Command line

```shell
brave exec --extension ./extensions/brave-proxy proxy:env <extension> [--proxy_url URL] [--no_proxy HOSTS] [--purpose external|mcp]
```

| Input | Meaning |
|-------|---------|
| `extension` | Required. The name of the calling extension. |
| `proxy_url` | Optional. Overrides `extensions.brave-proxy.proxy_url`. |
| `no_proxy` | Optional. Overrides `extensions.brave-proxy.no_proxy`. |
| `purpose` | Optional. `external` or `mcp`. Default is `external`. |

The command prints these variables: `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, and `NO_PROXY`.

## Allowed proxy URLs

The URL scheme must be `http`, `https`, `socks5`, or `socks5h`. Any other scheme fails.

## Terminal UI

Run `/proxy:env <extension>`. The variables appear in the bottom panel.

A blacklisted extension gets no proxy variables.

## Errors

- No extension name: pass the name of the calling extension.
- No proxy URL for a whitelisted extension: set `extensions.brave-proxy.proxy_url` or pass `--proxy_url`.
- Unsupported scheme: change the URL to an allowed scheme.
