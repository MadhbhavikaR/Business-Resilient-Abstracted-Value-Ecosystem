# Core workflow

Scope: this page explains workflows. A workflow is a Serverless Workflow YAML file that the `brave-workflows` extension runs. Source: `extensions/brave-workflows/src/brave_workflows/` and `src/brave_core_sdk/workflow*.py`.

## Summary

- A workflow is a YAML file with `states` and `functions`.
- The `brave-workflows` extension lists, runs, and resumes workflows.
- A `brave://` operation calls a capability, a command, a harness, or a JSON Schema check.
- A workflow declares its input defaults and input schema in `metadata`.

## Commands

| Command | Purpose |
| --- | --- |
| `workflow:list` | List the workflows. Each entry has the id, the default inputs, and the input schema. |
| `workflow:run <id> [--inputs JSON]` | Run one workflow. `--inputs` takes a JSON object. |
| `workflow:resume <run_id>` | Resume a stopped run from its checkpoint. |

## Workflow locations

The extension loads workflows from two places:

- The folder `workflows_dir`. Each `.yaml` or `.yml` file in the folder is a workflow. The workflow id is the `id` field of the file. The extension raises `ValueError` when the folder does not exist, when it has no YAML file, or when a file has no `id`.
- The `workflows` list in the `extension.yaml` of each extension. See [core-extensions.md](./core-extensions.md).

A declared workflow is listed as `<extension>:<id>`. Declared ids must not contain `:`. The extension loads declared workflows at start. A declared workflow id that already exists raises `WorkflowError` with the text `declared twice`.

The extension registers each declared workflow as a TUI slash command, `/<extension>:<id>`. The slash command reads arguments as `key=value` tokens. A value that is valid JSON keeps its JSON type. Any other value is text.

Each declared path must point to a `.yaml` or `.yml` file directly under `workflows/`.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `workflows_dir` | `workflows` | The folder with the workflow files. A relative path resolves against the extension folder. |
| `runs_dir` | `.brave/workflow-runs` | The folder with one sub-folder for each run. A relative path resolves against the current working directory. |

Set an option in an override file. See [core-config.md](./core-config.md):

```yaml
extensions:
  workflows:
    workflows_dir: /absolute/path/to/workflows
```

## File format

A workflow file has these parts:

| Part | Purpose |
| --- | --- |
| `id` | The workflow id. |
| `specVersion` | The Serverless Workflow version. The example files use `"0.8"`. |
| `start` | The name of the first state. |
| `states` | The states. Each state has a `name`, a `type`, `actions`, and a `transition`. |
| `functions` | The operations. Each function has a `name` and an `operation` URI. |
| `metadata` | The keys `brave.inputs` and `brave.inputSchema`. Each key holds JSON text. |

`brave.inputs` holds a JSON object with the default input values. `brave.inputSchema` holds a JSON Schema object for the inputs. The extension raises an error when either value is not a JSON object.

This example sets the input defaults and the input schema. It omits the other parts of the file:

```yaml
id: sdk_onboarding
specVersion: "0.8"
metadata:
  brave.inputs: '{"developer":"Extension developer"}'
  brave.inputSchema: '{"type":"object","properties":{"developer":{"type":"string","default":"Extension developer"}}}'
```

This example defines a function. A state calls it through `functionRef`:

```yaml
functions:
  - name: writerMetadata
    operation: brave://capability/inter.demo.path
```

## Inputs

The run merges inputs in this order. A later source wins:

1. The `default` key of each property in `brave.inputSchema`.
2. The values of `brave.inputs`.
3. The values of `--inputs`.

The merged inputs must match `brave.inputSchema`. The extension raises `ValueError` with the text `invalid inputs` when they do not match.

## Operations

A function `operation` uses one of these URIs:

| URI | Required arguments | Behaviour |
| --- | --- | --- |
| `brave://capability/<service>:<method>` | None in the URI. Pass the method arguments in `arguments`. | Calls a public method (a name that does not start with `_`) on the service `<service>` from the service registry. A missing service or method raises `WorkflowError`. |
| `brave://command` | `command` (text). Optional: `arguments` (object). | Runs the command `command` with `arguments`. |
| `brave://harness/invoke` | `prompt` (text). Optional: `harness` (text), `outputSchema` (object). | Calls the service `agents.invoke.<harness>:invoke`. It runs the prompt again only when the output does not match `outputSchema`. |
| `brave://validate/json-schema` | `schema` (object). `value` is the value to check. | Returns `valid: true` when `value` matches `schema`. Otherwise it fails the step and lists every error. |

A URI that does not start with `brave://` raises `WorkflowError`. A URI that the parser does not know also raises `WorkflowError`.

This function calls a command. Pass the command name in `command` and the arguments in `arguments`:

```yaml
functions:
  - name: greet
    operation: brave://command
```

```yaml
arguments:
  command: greet
  arguments:
    who: "${ .inputs.who }"
```

## Run records

Each run gets the id `run-<uuid4 hex>`. The run folder is `<runs_dir>/<run_id>`. The folder holds these files:

| File | Content |
| --- | --- |
| `checkpoint.json` | The saved state of the run, including its inputs. |
| `events.jsonl` | The run events, one JSON object for each line. |

`workflow:resume <run_id>` loads `checkpoint.json` and runs the workflow again from the saved position. The command uses the saved inputs. It raises an error when the checkpoint does not exist or when the run already succeeded.

## SDK helpers

The SDK in `brave_core_sdk` provides these workflow types:

| Name | Purpose |
| --- | --- |
| `ServerlessWorkflowCatalog` | Loads workflow files. Use `load_from_directory(path)`, `load_from_files(paths)`, `get(id)`, and `ids()`. |
| `ServerlessWorkflowDefinition` | One loaded workflow. Fields: `workflow_id`, `workflow`, and `source_path`. Properties: `default_inputs` and `input_schema`. |
| `WorkflowInputResolver` | Resolves run inputs. It reads arguments, standard input, defaults, and prompts. |
| `WorkflowInputError` | The error for a bad input. It is a subclass of `ValueError`. |

See [brave-core-sdk-reference.md](./brave-core-sdk-reference.md).
