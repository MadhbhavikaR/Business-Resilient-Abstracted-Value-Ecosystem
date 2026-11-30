# brave-site-extender manual

The brave-site-extender reads a captured web UI flow. It uses the same API calls to build a new BRAVE extension.

## Output

The generated extension is written to the folder set by `output_directory` in `config.yaml`.
The default is `~/.brave/brave-site-extender/generated`.

## Input

Run the capture first with `webui:capture` from the brave-browser-cdp extension.
Then run `webui:analyze` to match the calls to a spec.
The brave-site-extender reads that analysis.

## Command

Run `site:generate` to write the extension:

```text
site:generate analysis=<analysis.yaml> base_url=<api-base-url> name=<extension-name>
```

- `analysis`: the `analysis.yaml` file that `webui:analyze` writes.
- `base_url`: the base URL of the captured API. It must start with `http://` or `https://`.
- `name`: the name of the new extension. The command writes it to `<output_directory>/<name>`.
- The target folder must be empty or absent. The command stops when it is not.
