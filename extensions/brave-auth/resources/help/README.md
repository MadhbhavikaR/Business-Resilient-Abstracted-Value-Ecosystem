# Auth Manual Index

Index of markdown help content for the brave-auth extension.

## Pages

- [Service Manual](service.md)

## Command line

Run these without the TUI. Add `--json` for a machine-readable envelope.

```shell
brave exec --extension ./extensions/brave-auth auth:providers
brave exec --extension ./extensions/brave-auth auth:check <provider> [--env ENV]
```

| Command | Purpose |
|---------|---------|
| `auth:providers` | List configured provider names. |
| `auth:check <provider>` | Acquire a token and print only its length. The token is never printed. |
