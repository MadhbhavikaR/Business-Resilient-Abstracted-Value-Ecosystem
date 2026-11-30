# brave-browser-cdp

Capture a web page in Edge, Chrome, or Brave. Rebuild its screens, UI flow, and API calls.

## Manuals

- [webui:capture](webui-capture.md): open a page in the browser and record its UI and API calls.
- [webui:analyze](webui-analyze.md): match the calls to an OpenAPI or Swagger spec and write screen specs.

## Workflow

1. Run `webui:capture` to record the page.
2. Run `webui:analyze` on the capture directory. Pass a spec file or URL when you have one.

## Tokens

This extension never reads or stores tokens. A swagger URL that needs a token uses the `brave-auth` extension.
Set `auth_provider` and `auth_env` in the extension settings.

## Usage

```shell
brave exec --extension . --list
brave exec --extension . webui:capture --url https://example.test/login --output ./capture
brave exec --extension . webui:analyze --capture ./capture --swagger ./openapi.yaml --output ./analysis
```
