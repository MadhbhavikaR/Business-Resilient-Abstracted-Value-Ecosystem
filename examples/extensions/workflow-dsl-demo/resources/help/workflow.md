# workflow-dsl-demo

`workflow-dsl-demo` orchestrates multiple example extensions into one guided task.

Command surface:

- `/workflow-dsl-demo:start` — starts an onboarding popup, then composes a workspace summary
- `/workflow-dsl-demo:summary` — reopens the most recent summary from runtime state
- `/workflow-dsl-demo:dsl <workflow-id> [key=value ...]` — executes YAML workflow definitions
- `/workflow-dsl-demo:step-next` — show next step output
- `/workflow-dsl-demo:step-prev` — show previous step output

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
  `src/workflow_screen/components/` and merged with runtime workflow output.
