# webui:analyze

Read a capture directory. Match its API calls to an OpenAPI or Swagger spec. Write the UI flow and screen specs.

## Inputs

| Input | Required | Default | Meaning |
|---|---|---|---|
| `capture` | yes | none | Capture directory from `webui:capture`. |
| `swagger` | no | empty | Spec file path (YAML or JSON) or `https://` URL. Empty runs flow-only analysis. |
| `output` | yes | none | Output directory. |

## Output

- `flow.mmd`: Mermaid state diagram of the pages and transitions.
- `analysis.yaml`: pages, transitions, matched calls, and unmatched calls.
- `screens/<page>.yaml`: one screen spec per page. Fields, actions, and bound API calls.

## Spec rules

- OpenAPI 3.x and Swagger 2.0 are accepted.
- Only internal `$ref` values (`#/...`) are resolved. External `$ref` values fail.
- A URL must use `https://`. Set `auth_provider` when the URL needs a token.
- An HTML page is rejected. Pass the spec URL, not the web page.

## Without a spec

The command still writes the flow. Every API call is listed under `unmatched_calls` with its method, path, and captured JSON shape.

## Capability

The capability `webui.analyze` runs the same analysis. Its payload keys are `capture`, `swagger`, and `output`.

## Errors

- `spec must be OpenAPI 3.x or Swagger 2.0`. Fix: pass a supported spec.
- `external $ref ... is not supported`. Fix: bundle the spec into one file.
- `swagger URL must use https`. Fix: use an `https://` URL.
- `capture.json not found in <dir>`. Fix: run `webui:capture` first.

## Example

```shell
brave exec --extension . webui:analyze --capture ./capture --swagger ./openapi.yaml --output ./analysis
```
