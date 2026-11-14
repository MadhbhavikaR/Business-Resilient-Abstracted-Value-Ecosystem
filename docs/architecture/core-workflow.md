# Core workflow

This page explains workflows. It explains the file format, the operations that a workflow can call, how inputs are set, and how runs are stored.

## Summary

- A workflow is a Serverless Workflow 0.8 YAML file.
- The `workflows` extension finds, runs, and resumes workflows.
- A workflow calls operations. The `brave://command` operation runs a command of a started extension.
- A workflow stores its inputs in `metadata`.

## Commands

| Command | Purpose |
| --- | --- |
| `workflow:list` | List the workflows in the workflows folder. |
| `workflow:run <id> [--inputs JSON]` | Run one workflow. `--inputs` takes a JSON object. |
| `workflow:resume <run_id>` | Resume a run that stopped. |

Each command runs through `brave exec`. See [extension-cli.md](./extension-cli.md).

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `workflows_dir` | `workflows` | The folder with the workflow files. A relative path starts in the extension folder. Use an absolute path in an override file. |
| `runs_dir` | `.brave/workflow-runs` | The folder for run records. A relative path starts in the current folder. |

Set an option with an override file:

```yaml
extensions:
  workflows:
    workflows_dir: /absolute/path/to/workflows
```

## File format

A workflow file has these parts:

| Part | Purpose |
| --- | --- |
| `id` | The workflow name. The command `workflow:run` uses it. |
| `specVersion` | Must be `"0.8"`. |
| `start` | The name of the first state. |
| `states` | The states. Each state has an `operation` type and actions. |
| `functions` | The operations that the states call. |
| `metadata.brave.inputs` | The default input values, as a JSON object in text form. |
| `metadata.brave.inputSchema` | The input schema, as a JSON Schema object in text form. |

The guide [extension-guide.md](./extension-guide.md), section 9, shows a complete workflow that runs.

## Inputs

Inputs are set in this order. An earlier source wins:

1. Values given with `--inputs`.
2. Values saved from an earlier run.
3. Values from standard input, when the input is piped.
4. The defaults in `metadata.brave.inputs`.
5. The `default` key of the property in `inputSchema`.
5. The answer to a question, for each required input that is still missing.

Put defaults in `brave.inputs` or in the `default` key of `inputSchema`. A value from `brave.inputs` wins over a schema `default`. A run that has no value for the input fails with `unresolved expression`.

## Operations

| Operation | Status | Purpose |
| --- | --- | --- |
| `brave://command` | Works | Runs a command by name. Pass the command name and its arguments. |
| `brave://capability/<service>:<method>` | Works (not verified on a live host) | Calls a public method on a peer extension service. The service must exist and the method must be public. |
| `brave://harness/invoke` | Not verified on a live host | Calls an agents harness. |
| `brave://validate/json-schema` | Not verified on a live host | Checks a value against a JSON Schema. |

Example of a `brave://command` function:

```yaml
functions:
  - name: greet
    operation: brave://command
```

The state passes the command name and the arguments in `arguments`:

```yaml
arguments:
  command: greet
  arguments:
    who: "${ .inputs.who }"
```

### Note on `brave://capability`

The workflows extension resolves `<service>` in the engine service registry with `get()`. It reads the method with `getattr`. The method must be public and must return a mapping or a dataclass. A missing service or method raises `WorkflowError` at run time. The call is covered by unit tests, but it is not verified on a live host.

## Run records

Each run creates a folder in `runs_dir`. The folder name starts with `run-` and a unique text value. The folder holds the result of each step. Use `workflow:resume <run_id>` to continue a run that stopped.

## SDK helpers

The SDK provides helpers for workflow files:

| Name | Purpose |
| --- | --- |
| `ServerlessWorkflowCatalog` | Loads all workflow files of a folder. Use `load_from_directory(path)`, `get(id)`, and `ids()`. |
| `ServerlessWorkflowDefinition` | One loaded workflow. Fields: `workflow_id`, `workflow`, `source_path`. Properties: `default_inputs`, `input_schema`. |
| `WorkflowInputResolver` | Builds the inputs of a run in the order above. |
| `WorkflowInputError` | The error for a bad input. It is a `ValueError`. |

These names come from `brave_core_sdk`. See [brave-core-sdk-reference.md](./brave-core-sdk-reference.md).

## Not verified on a live host

- `brave://harness/invoke` and `brave://validate/json-schema`.
- Resume after a failed step. The resume command was not run on a live host.
