# HTTP Client Manual Index

Index of markdown help content for the brave-http-client extension.

## Pages

- [Service Manual](service.md)

## Command line

Run these without the TUI. Add `--json` for a machine-readable envelope.

```shell
brave exec --extension ./extensions/brave-http-client http:get <path>
brave exec --extension ./extensions/brave-http-client http:request <method> <path> [--body TEXT] [--content_type TYPE]
```

| Command | Purpose |
|---------|---------|
| `http:get <path>` | Send a GET request through the shared `http.client` service. |
| `http:request <method> <path>` | Send any supported method. `--body` sets the raw body. |

A non-2xx response exits with code 1.
