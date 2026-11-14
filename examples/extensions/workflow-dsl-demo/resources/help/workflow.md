# workflow-dsl-demo

`workflow-dsl-demo` orchestrates multiple example extensions into one guided task.

Command surface:

- `/workflow-dsl-demo:start` — starts an onboarding popup, then composes a workspace summary
- `/workflow-dsl-demo:summary` — reopens the most recent summary from runtime state
- `/workflow-dsl-demo:dsl <workflow-id> [key=value ...]` — executes YAML workflow definitions. Each token after the id must be `key=value`. Tokens without `=` are rejected. Missing required inputs open a popup.
- `/workflow-dsl-demo:step-next` — show next step output
- `/workflow-dsl-demo:step-prev` — show previous step output
- `/workflow-dsl-demo:usecases` — opens the accordion showcase of validated BSML components (required, pattern, choice, length)

Headless CLI:

Run the commands without the TUI with `brave exec`. Load the extension with
`--extension` once for each extension listed under "Dependencies used at runtime".

```shell
brave exec --extension examples/extensions/workflow-dsl-demo \
  --extension examples/extensions/component-playground \
  --extension examples/extensions/inter-extension-communication-demo \
  workflow-dsl-demo:workflows
```

- `workflow-dsl-demo:workflows` — list workflows and their input names.
- `workflow-dsl-demo:inputs [WORKFLOW_ID] [--input-json JSON|PATH]` — resolve and print
  the workflow inputs. `--input-json` takes inline JSON or the path of a JSON file.

Add `--json` before the command to print a JSON envelope for piping. Use
`--log-level` to change the stderr log level (default: `warning`).

Exit codes: `0` success, `1` handler crash, a missing required input, or an unreadable input
file, `2` usage or invalid input error.

Input resolution order: supplied JSON, then saved values, then workflow defaults. The CLI never
prompts. A missing required input exits with `1` and names each missing input. Invalid values
exit with `2`. Problems are reported together.

Dependencies used at runtime:

- `component-playground` capability `component.playground.preview`
- `inter-extension-communication-demo` capability `inter.demo.path`
- `inter-extension-communication-demo` capability `inter.demo.read`

This extension demonstrates how a workflow layer can coordinate capability providers
without importing their internal modules.

Step-by-step mode:

- `/workflow-dsl-demo:start` or `/workflow-dsl-demo:dsl ...` executes the workflow.
- The extension opens **step 1** output first.
- Use `n` / `p` (or the step commands) to move through outcomes one step at a time.
- Final `next` opens `/workflow-dsl-demo:summary`.

DSL location:

- `workflows/*.yaml` in this extension

The DSL supports:

- Serverless Workflow SDK definitions (`specVersion: "0.8"`)
- `operation` states, `functionRef` calls, and `actionDataFilter.results` output mapping
- `${ .inputs.* }` and `${ .steps.* }` interpolation inside arguments
- BRAVE operation adapters:
  - `brave://capability/<capability-id>`
  - `brave://command`

Validation:

- All workflow files are parsed and validated by `serverlessworkflow.sdk` through `brave_core_sdk.workflow.ServerlessWorkflowCatalog`.

Screen composition:

- Summary and step headings are sourced from per-component BSML files in
  `src/workflow_dsl_demo/workflow_screen/components/` and merged with runtime workflow output.
