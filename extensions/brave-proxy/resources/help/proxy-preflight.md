# Preflight

Use preflight to check that an auth provider can reach its target through the proxy policy.

## Command line

```shell
brave exec --extension ./extensions/brave-proxy proxy:preflight <extension> <provider> [--probe_target PATH] [--purpose external|mcp]
```

| Input | Meaning |
|-------|---------|
| `extension` | Required. The name of the calling extension. |
| `provider` | Required. The auth provider name. Run `brave exec --extension ./extensions/brave-auth auth:providers` to list names. |
| `probe_target` | Optional. The path or URL to probe. Default is `/`. |
| `purpose` | Optional. `external` or `mcp`. Default is `external`. |

The command prints the result. It includes `ok`, `status`, `summary`, and `fix`. `ok` is false when the probe fails. `fix` names the next step.

## Terminal UI

Run `/proxy:preflight`. The form asks for:

- Extension. Choose the calling extension.
- Provider. Choose one of the configured providers.
- Probe target. Default is `/`.
- Purpose. Default is `external`.

## Errors

- No provider given: name the provider with the command.
- Auth service not loaded: load the `auth` extension.
- Unknown provider: check the name with `auth:providers`.
