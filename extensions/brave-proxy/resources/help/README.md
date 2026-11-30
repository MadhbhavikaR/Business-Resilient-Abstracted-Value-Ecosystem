# brave-proxy Manual Index

Index of markdown help content for the brave-proxy extension.

## Pages

- [Preflight](proxy-preflight.md)
- [Proxy environment](proxy-env.md)

## Command line

Run these without the TUI.

```shell
brave exec --extension ./extensions/brave-proxy proxy:preflight <extension> <provider>
brave exec --extension ./extensions/brave-proxy proxy:env <extension>
```

| Command | Purpose |
|---------|---------|
| `proxy:preflight` | Probe an auth provider through the proxy policy. Returns `ok` and `status`. |
| `proxy:env` | Print `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, and `NO_PROXY` for the extension. Prints nothing for a blacklisted extension. |

`<extension>` is the name of the calling extension.

## Whitelist and blacklist

- Blacklist: the extension is not proxied. This is the default.
- Whitelist: all requests from the extension are proxied.

Open `/proxy:settings` to move names between the two lists.

## Terminal UI

- `/proxy:preflight` opens a form. Choose an extension, a provider, and a purpose.
- `/proxy:env <extension>` shows the proxy variables in the bottom panel.
- `/proxy:settings` opens the whitelist and blacklist page.
