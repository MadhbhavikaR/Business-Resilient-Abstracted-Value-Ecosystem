# brave-site-extender

The brave-site-extender turns a captured web UI flow into a new BRAVE extension. The new extension calls the same APIs that the captured flow called.

This extension has no TUI commands. It supports the CLI only.

## Requirements

- Install the brave-browser-cdp extension. Run `webui:capture` and `webui:analyze` with it first.
- Run `webui:analyze` so that `analysis.yaml` exists.

## Setup

Set the output folder in `config.yaml`:

```yaml
output_directory: "~/.brave/brave-site-extender/generated"
```

The default value is `~/.brave/brave-site-extender/generated`.

## Use

1. Run `webui:capture` to record the web UI flow.
2. Run `webui:analyze` to match the recorded calls to a spec. The command writes `analysis.yaml`.
3. Run `site:generate` to write the new extension:

```text
site:generate analysis=<project-dir>/analysis.yaml base_url=https://api.example.com name=example-orders
```

The command writes the new extension to `<output_directory>/example-orders`.

4. Install the generated extension. Run its tests before you use it.

## Generated files

The generated extension has these parts:

- `extension.yaml` and `config.yaml`: the manifest and settings.
- `src/<package>/`: one operation for each captured API call, with CLI and TUI command files.
- `workflows/`: a replay workflow for the captured flow.
- `tests/`: a runtime test.
- `docs/api.md`: the list of generated operations.

For the command and its arguments, see [api.md](./api.md).
For the help manual, see [resources/help/site-extender.md](../resources/help/site-extender.md).
