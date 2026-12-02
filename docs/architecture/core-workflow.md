# Core workflow

This page describes the BRAVE workflow runtime and its Serverless Workflow Specification 1.0.0 conformance target.

**Conformance status:** work in progress. The catalog now validates workflow documents against the official 1.0.0 JSON Schema. The existing execution runner is still a sequential BRAVE-task implementation and is not yet a conformant 1.0.0 runtime. The migration PR remains draft until the [conformance gate](./serverless-workflow-1.0.0-conformance.md) is complete.

## Normative contract

- Specification release: [v1.0.0](https://github.com/open-workflow-specification/specification/tree/v1.0.0).
- Pinned specification commit: `9de4c031fa08023e7a6863a2769910c6654f7df3`.
- Vendored schema: `src/brave_core_sdk/schemas/serverless-workflow-1.0.0.yaml`.
- Conformance scenarios: official [v1.0.0 CTK](https://github.com/open-workflow-specification/specification/tree/v1.0.0/ctk).

The catalog validates the raw YAML with the normative Draft 2020-12 schema before constructing SDK objects. It does not impose a BRAVE-only task vocabulary or require every `call` target to use `brave://`. Semantic rules and runtime behavior are separate conformance obligations.

## Runtime architecture

The target runtime is task-tree based, not a flat state/action walker:

- A dispatcher selects an executor for each of the twelve standard task kinds.
- Composite tasks execute nested task lists with their defined scoping and control-flow behavior.
- Runtime expressions, input/output/export transformations, and workflow context are handled consistently across task kinds.
- Standard call targets are implemented through adapters and explicit ports. BRAVE capability, command, harness, and validation operations are registered extension targets.
- Event, process, clock, and persistence integrations are isolated behind ports.
- Checkpoints preserve nested execution, suspension, and parallel branch state.

See the [full conformance matrix](./serverless-workflow-1.0.0-conformance.md) for the task-by-task acceptance criteria.

## Commands

| Command | Purpose |
| --- | --- |
| `workflow:list` | List workflows with their ids, default inputs, and input schemas. |
| `workflow:run <id> [--inputs JSON]` | Run one workflow. `--inputs` takes a JSON object. |
| `workflow:resume <run_id>` | Resume a suspended or stopped run from its checkpoint. |

## Workflow locations

The extension loads workflows from two places:

- The `workflows_dir` folder. Each `.yaml` or `.yml` file is a workflow. Its id is `document.name`.
- The `workflows` list in each extension's `extension.yaml`.

A declared workflow is listed as `<extension>:<id>`. Declared ids must not contain `:`. Each declared path must point to a `.yaml` or `.yml` file directly under `workflows/`.

## BRAVE metadata

BRAVE-specific input defaults and input schema remain in `document.metadata`:

- `brave.inputs`: JSON text containing default input values.
- `brave.inputSchema`: optional JSON text containing the input JSON Schema.

These keys are BRAVE extension metadata; they do not replace or redefine standard workflow `input`, `output`, `export`, or runtime-expression semantics.

## BRAVE call extension

BRAVE operations are extension call targets, for example:

- `brave://capability/<service>:<method>`
- `brave://command`
- `brave://harness/invoke`
- `brave://validate/json-schema`

Their operation-specific arguments are passed through the extension's `with` mapping. They must participate in the standard task input/output/export and error lifecycle.

## Run records

Each run gets the id `run-<uuid4 hex>`. The run folder is `<runs_dir>/<run_id>`. It holds checkpoint and event records. Checkpoints must evolve to preserve all state required for durable nested execution, event waits, time waits, and fork/join recovery.

## SDK helpers

| Name | Purpose |
| --- | --- |
| `ServerlessWorkflowCatalog` | Validates raw YAML against the normative 1.0.0 schema and constructs SDK-backed definitions. |
| `ServerlessWorkflowDefinition` | One loaded workflow. Fields: `workflow_id`, `workflow`, `source_path`, and the validated `raw_document` used by the task execution engine. |
| `WorkflowInputResolver` | Resolves run inputs from arguments, standard input, defaults, and prompts. |
| `WorkflowInputError` | The error for invalid workflow inputs. |

The catalog's schema validation is not a substitute for the runtime conformance tests. Do not describe the runtime as fully conformant until every gate passes.
