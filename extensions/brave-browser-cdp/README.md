# brave-browser-cdp

Capture a web page in Edge, Chrome, or Brave over the Chrome DevTools Protocol (CDP). Rebuild its UI flow and API calls as screen specs.

The extension never reads or stores tokens. Tokens flow only through the `brave-auth` extension.

## Workflow

1. `webui:capture`: start the browser with CDP, open the page, record screens, element metadata, and API call shapes. Writes `capture.json` and screenshots.
2. `webui:analyze`: read the capture. Match each API call to an OpenAPI or Swagger spec (optional, YAML or JSON file or https URL). Writes `flow.mmd`, `analysis.yaml`, and `screens/*.yaml`.

Without a spec, the output is flow only. Every API call is listed under `unmatched_calls`.

## Commands

```shell
brave-core-sdk extension validate   # check manifest, SDK range, entry point, layout, config
brave-core-sdk extension test       # run tests in tests/
brave extension run                 # run the extension locally (needs the BRAVE platform)
brave-core-sdk extension package    # build dist/brave-browser-cdp-1.0.0.zip
```

## Headless CLI

Run extension commands without the TUI:

```shell
brave exec --extension . --list
brave exec --extension . webui:capture --url https://example.test/login --output ./capture
brave exec --extension . webui:analyze --capture ./capture --swagger ./openapi.yaml --output ./analysis
brave exec --extension . webui:analyze --capture ./capture --output ./analysis   # no spec
```

Commands are declared in `src/brave_browser_cdp/brave_browser_cdp_cli_commands.py`. Exit code 2 means invalid input. Exit code 1 means a runtime failure.

## Layout

- `extension.yaml`: manifest
- `config.yaml`: default settings (browser, CDP port, profile folder, timeout, auth provider)
- `src/brave_browser_cdp/`: extension entry point and CLI commands
- `src/brave_browser_cdp_services/`: capture and analysis services (CDP launcher, recorder, spec loader, route matcher, writers)
- `tests/`: pytest tests
- `tests/`: pytest tests
- `resources/help/README.md`: help index shown to users
