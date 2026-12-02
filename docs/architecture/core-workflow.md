# Core workflow

Scope: this page explains the BRAVE-supported subset of Serverless Workflow Specification 1.0. The `brave-workflows` extension parses definitions with `serverlessworkflow-sdk==2.0.0`, then executes supported BRAVE tasks. Source: `extensions/brave-workflows/src/brave_workflows/` and `src/brave_core_sdk/workflow.py`.

## Summary

- A workflow is a YAML file with a `document` and an ordered `do` task list.
- `document.name` is the workflow id.
- Each supported task calls one `brave://` operation through its `call` and `with` fields.
- The current BRAVE runner supports sequential task execution. It does not yet implement branching, parallel tasks, loops, or the full Serverless Workflow execution model.
- The `brave-workflows` extension lists, runs, and resumes workflows.
- Workflow defaults and the input schema are stored in `document.metadata`.

## Commands

| Command | Purpose |
| --- | --- |
| `workflow:list` | List workflows with their ids, default inputs, and input schemas. |
| `workflow:run <id> [--inputs JSON]` | Run one workflow. `--inputs` takes a JSON object. |
| `workflow:resume <run_id>` | Resume a stopped run from its checkpoint. |

## Workflow locations

The extension loads workflows from two places:

- The `workflows_dir` folder. Each `.yaml` or `.yml` file is a workflow. Its id is `document.name`.
- The `workflows` list in each extension's `extension.yaml`.

A declared workflow is listed as `<extension>:<id>`. Declared ids must not contain `:`. The extension loads declared workflows at start. A duplicate declared id raises `WorkflowError`.

Each declared path must point to a `.yaml` or `.yml` file directly under `workflows/`.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `workflows_dir` | `workflows` | The folder with workflow files. A relative path resolves against the extension folder. |
| `runs_dir` | `.brave/workflow-runs` | The folder with one sub-folder for each run. A relative path resolves against the current working directory. |

## File format

A workflow uses the Serverless Workflow 1.0 `document` and `do` fields. BRAVE requires:

- `document.dsl`: `1.0.0`.
- `document.namespace`, `document.name`, and `document.version`.
- `document.metadata.brave.inputs`: JSON text containing default input values.
- `document.metadata.brave.inputSchema`: optional JSON text containing the input JSON Schema.
- `do`: one or more named tasks. Each task must use `call: brave://...` and an object-valued `with`.

Example:

```yaml
document:
  dsl: "1.0.0"
  namespace: brave
  name: hello
  version: "1.0.0"
  metadata:
    brave.inputs: '{"who":"World"}'
    brave.inputSchema: '{"type":"object","properties":{"who":{"type":"string"}}}'
do:
  - greet:
      call: brave://command
      with:
        command: "hello ${ .inputs.who }"
      output:
        as: "${ .steps.greet }"
      then: end
```

The SDK parses the document into typed workflow and task objects. The BRAVE catalog checks the runtime contract: document name, non-empty unique task names, and supported `brave://` calls. This is not a claim that BRAVE currently implements every normative schema or runtime rule in the full specification.

## Inputs

The run merges inputs in this order. A later source wins:

1. The `default` key of each property in `brave.inputSchema`.
2. The values of `brave.inputs`.
3. The values of `--inputs`.

The merged inputs must match `brave.inputSchema`. The extension raises `ValueError` with the text `invalid inputs` when they do not match.

## Operations

A task's `call` field uses one of these URIs. Pass arguments in `with`:

| URI | Required arguments | Behaviour |
| --- | --- | --- |
| `brave://capability/<service>:<method>` | Method arguments in `with`. | Calls a public method on the service from the service registry. |
| `brave://command` | `command` (text). Optional: `arguments` (object). | Runs a BRAVE command. |
| `brave://harness/invoke` | `prompt` (text). Optional: `harness` (text), `outputSchema` (object). | Invokes the selected agent harness. |
| `brave://validate/json-schema` | `schema` (object) and `value`. | Validates a value against a JSON Schema. |

Use `output.as` to map a task result into the workflow step scope. For example, `output.as: "${ .steps.draft }"` stores the result under `steps.draft`.

The current runtime follows tasks in their declared order. `then: end` ends the workflow. Other flow directives and task kinds are not yet supported by the BRAVE runner.

## Run records

Each run gets the id `run-<uuid4 hex>`. The run folder is `<runs_dir>/<run_id>`. It holds:

| File | Content |
| --- | --- |
| `checkpoint.json` | The saved task position, run status, inputs, and completed steps. |
| `events.jsonl` | Run events, one JSON object per line. |

`workflow:resume <run_id>` loads the checkpoint and continues from the saved task position. It uses the saved inputs.

## SDK helpers

The `brave_core_sdk` package provides:

| Name | Purpose |
| --- | --- |
| `ServerlessWorkflowCatalog` | Parses workflow files with SDK v2 and checks BRAVE's supported runtime contract. |
| `ServerlessWorkflowDefinition` | One parsed workflow. Fields: `workflow_id`, `workflow`, and `source_path`. Properties: `default_inputs` and `input_schema`. |
| `WorkflowInputResolver` | Resolves run inputs from arguments, standard input, defaults, and prompts. |
| `WorkflowInputError` | The error for invalid workflow inputs. |

See [brave-core-sdk-reference.md](./brave-core-sdk-reference.md).
