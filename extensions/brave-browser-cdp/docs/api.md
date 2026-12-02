# brave-browser-cdp API

This page describes the browser capture and analysis commands.

## Commands

| Command | Required inputs | Optional inputs | Result |
|---|---|---|---|
| `webui:capture` | `url`, `output` | `flow` | Writes `capture.json` and a `screenshots/` folder. |
| `webui:analyze` | `capture`, `output` | `swagger` | Writes `flow.mmd`, `analysis.yaml`, and `screens/` page files. |

Run the capture command:

```bash
brave exec --extension ./extensions/brave-browser-cdp webui:capture --url https://example.test/login --output ./capture
```

Analyze the capture with an API specification:

```bash
brave exec --extension ./extensions/brave-browser-cdp webui:analyze --capture ./capture --swagger ./openapi.yaml --output ./analysis
```

The `swagger` input accepts an OpenAPI 3.x or Swagger 2.0 YAML or JSON file, or an HTTPS URL. The command also supports analysis without a specification.

## Settings

The capture command reads browser selection, executable path, CDP port, profile directory, and timeout settings from the extension configuration.

The analysis command reads `auth_provider` and `auth_env` when the specification URL needs authentication.

## Capabilities

- Provides: `webui.analyze`.
- Requires: `http.client` and `auth`.

## Related pages

- [Overview](./README.md)
- [Capture help](../resources/help/webui-capture.md)
- [Analysis help](../resources/help/webui-analyze.md)
