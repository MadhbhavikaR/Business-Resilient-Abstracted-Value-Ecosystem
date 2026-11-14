# Auth Manual Index

Index of markdown help content for the auth extension.

## Pages

- [Service Manual](service.md)

## Command line

Run these without the TUI. Add `--json` for a machine-readable envelope.

```shell
brave exec --extension ./extensions/auth auth:providers
brave exec --extension ./extensions/auth auth:check <provider> [--env ENV]
```

| Command | Purpose |
|---------|---------|
| `auth:providers` | List configured provider names. |
| `auth:check <provider>` | Acquire a token and print only its length. The token is never printed. |

Note: `auth:check` may prompt for input when a provider uses an interactive flow. Confirm this with a real provider before you use it in scripts.
