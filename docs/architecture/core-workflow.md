# Core workflow

This page describes the BRAVE workflow runtime and its Serverless Workflow Specification 1.0.0 conformance target.

**Conformance status:** work in progress. The catalog validates workflow documents against the official 1.0.0 JSON Schema. A recursive task-tree executor is now wired into the runner for a subset of task kinds and persists completed task paths, task outputs, and workflow context. This is a foundation, not a claim of complete 1.0.0 conformance. The migration PR remains draft until the [conformance gate](./serverless-workflow-1.0.0-conformance.md) is complete.

## Normative contract

- Specification release: [v1.0.0](https://github.com/open-workflow-specification/specification/tree/v1.0.0).
- Pinned specification commit: `9de4c031fa08023e7a6863a2769910c6654f7df3`.
- Vendored schema: `src/brave_core_sdk/schemas/serverless-workflow-1.0.0.yaml`.
- Conformance scenarios: official [v1.0.0 CTK](https://github.com/open-workflow-specification/specification/tree/v1.0.0/ctk).

The catalog validates raw YAML with the normative Draft 2020-12 schema before constructing SDK objects. It does not impose a BRAVE-only task vocabulary or require every `call` target to use `brave://`. Semantic rules and runtime behavior are separate conformance obligations.

## Runtime architecture

The runtime is task-tree based:

- `WorkflowTaskExecutor` traverses named task lists recursively. The runner delegates operation calls through the existing `StepHandlerRegistry`.
- The recursive executor has paths for `call`, nested `do`, `for`, `fork`, `emit`, `listen`, `run`, `set`, `switch`, `try`, `raise`, and duration-based `wait`, plus task-level `if`, task input mapping, workflow/task output and export mapping, and the `continue`, `exit`, `end`, and task-name transition forms. The 1.0.0 schema defines `wait` as a duration; absolute timestamp waits are not part of this task form. Task timeouts resolve inline definitions and named `use.timeouts` references. Parent task deadlines flow into nested task lists, loop iterations, fork branches, and listen waits.
- Loop variables are scoped to an iteration. Fork branches execute concurrently with isolated scopes; their outputs are merged in declaration order and conflicting step outputs fail the fork. Branch-local checkpoints preserve completed paths and scope across restart; competing forks persist the winning branch.
- Event emission and consumption use an injected `WorkflowEventPort`. Listen supports `one`, `any`, and `all` filters, correlation, read modes, timeouts, cancellation, checkpoint-before-ack, and nested `foreach` tasks. A durable broker implementation must honor the acknowledgement contract.
- Run tasks use an injected `RunPort`; the host adapter owns sandboxing, process lifecycle, cancellation, and resource policy. For `await: false`, the host starts a process with a stable run/task idempotency key and resolves its handle after restart. The workflow checkpoints the handle and reconciles its result on resume. The host must make start idempotent and retain process records. The host must enforce a maximum process lifetime. The workflow can shorten that lifetime to its task deadline. On resume, the engine asks the host to terminate orphan processes that are not in the checkpoint. On cancellation, timeout, or failure, the engine asks the host to cancel every process for the run. The engine does not directly invoke arbitrary shell commands or containers.
- Non-HTTP standard calls can be routed through an injected `StandardCallPort` for OpenAPI, gRPC, AsyncAPI, A2A, and MCP. Protocol-specific clients are host implementations; HTTP has its own handler. BRAVE capability, command, harness, and validation operations remain extension targets.
- Checkpoints include completed task paths, prior task input/output, step outputs, workflow context, task results/transitions, partial listen progress, asynchronous process handles, and absolute deadlines for in-progress duration waits. Resume skips completed paths, restores wait deadlines, and waits only for the remaining duration. Side-effecting adapters must deduplicate using stable task/run identifiers; checkpoints alone do not guarantee exactly-once execution.
- Full specification runtime-expression contexts/modes, complete retry semantics, typed error filters, full protocol implementations, host-specific process sandboxing and maximum-lifetime policy, and complete fork race/error/join edge-case conformance remains outstanding. Task deadlines are checked between executor operations and during built-in wait/listen loops. A synchronous external adapter cannot be interrupted by the engine; it must enforce its own transport/process deadline and return control for the engine to report a timeout.

Workflow expression evaluation uses the `evaluate` configuration. The runtime supports the required `jq` language and the `strict` and `loose` modes. Strict mode evaluates `${ ... }` expressions and leaves ordinary strings unchanged. Loose mode also attempts to evaluate an unwrapped string as a jq expression; if that value is not a valid jq expression, the runtime preserves it as text. Unsupported expression languages and invalid modes fail the workflow instead of silently selecting another evaluator. Expression variables are supplied from the active workflow scope. Secret scoping and the full expression-availability matrix remain separate conformance requirements.\n\nSee the [full conformance matrix](./serverless-workflow-1.0.0-conformance.md) for task-by-task acceptance criteria. The matrix remains authoritative; a task is not complete merely because its dispatch path exists.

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

Each run gets the id `run-<uuid4 hex>`. The run folder is `<runs_dir>/<run_id>`. Checkpoints include the run status, workflow inputs, completed step outputs, current task paths, shared context, task results, and in-progress duration-wait deadlines. Resume uses the saved absolute deadline rather than restarting the full duration. Completed task paths provide at-least-once replay protection after a checkpoint has been committed. External side effects still require idempotency keys or adapter-level deduplication; the checkpoint alone cannot guarantee exactly-once execution if a process fails between a side effect and its checkpoint.

## SDK helpers

| Name | Purpose |
| --- | --- |
| `ServerlessWorkflowCatalog` | Validates raw YAML against the normative 1.0.0 schema and constructs SDK-backed definitions. |
| `ServerlessWorkflowDefinition` | One loaded workflow. Fields: `workflow_id`, `workflow`, `source_path`, and the validated `raw_document` used by the task execution engine. |
| `WorkflowInputResolver` | Resolves run inputs from arguments, standard input, defaults, and prompts. |
| `WorkflowInputError` | The error for invalid workflow inputs. |

The catalog's schema validation is not a substitute for runtime conformance tests. Do not describe the runtime as fully conformant until every gate passes.
