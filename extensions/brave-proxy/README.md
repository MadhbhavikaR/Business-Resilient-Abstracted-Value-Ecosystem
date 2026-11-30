# brave-proxy

Outbound auth preflight and proxy environment policy for BRAVE consumers.

brave-proxy gives other extensions two capabilities:

- `proxy.preflight`: probe an auth provider through the shared `auth` service.
- `proxy.env`: build the proxy environment variables for a child process or an MCP server launch.

The consumer names the auth provider. brave-proxy has no default provider.

## Commands

```shell
brave exec --extension extensions/brave-proxy proxy:preflight <extension> <provider> [--probe_target PATH] [--purpose external|mcp]
brave exec --extension extensions/brave-proxy proxy:env <extension> [--proxy_url URL] [--no_proxy HOSTS] [--purpose external|mcp]
```

`<extension>` is the name of the calling extension. It selects the whitelist or blacklist entry.

In the TUI, run `/proxy:preflight` (opens a form), `/proxy:env <extension>` (shows the variables in the bottom panel), or `/proxy:settings` (opens the whitelist and blacklist page).

## Whitelist and blacklist

brave-proxy keeps one list per extension name.

- Blacklist: requests from the extension are not proxied. This is the default.
- Whitelist: all requests from the extension are proxied.

The framework adds a name when an extension installs. It removes the name when the extension uninstalls.

Open `/proxy:settings`. The page shows the two lists side by side. Select a name. Use the `>` and `<` buttons to move it to the other list.

The lists persist in `$BRAVE_HOME/brave-proxy/extension-lists.json`. The installed names persist in `$BRAVE_HOME/extension-names.json`.

Whitelisted extensions need a proxy URL. Set `extensions.brave-proxy.proxy_url` or the request fails.

## Settings

Set the defaults under `extensions.brave-proxy.*`:

- `proxy_url`: outbound proxy URL. Allowed schemes: `http`, `https`, `socks5`, `socks5h`.
- `no_proxy`: comma-separated hosts that skip the proxy. Default: `localhost,127.0.0.1`.

A value passed on the command line or in the payload wins over the setting.

## Development

- Run `brave-core-sdk extension validate extensions/brave-proxy`.
- Run `uv run --system-certs pytest -q extensions/brave-proxy/tests`.
- Read [docs/api.md](docs/api.md) for the capability contract.

## Layout

- `extension.yaml`: manifest.
- `config.yaml`: default settings and their descriptions.
- `src/brave_proxy/`: extension code. One class per module.
- `resources/help/`: help pages shown to users.
- `docs/`: developer documentation.
- `workflows/`: workflow folder. Empty.
- Tests live in `extensions/brave-proxy/tests/`.
