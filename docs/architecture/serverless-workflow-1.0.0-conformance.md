# Serverless Workflow Specification 1.0.0 conformance

This document is the acceptance contract for the BRAVE workflow runtime migration. The PR must remain a draft until every applicable requirement below is implemented and verified. A parsed SDK model is not evidence of runtime conformance.

## Normative source of truth

- Specification release: [v1.0.0](https://github.com/open-workflow-specification/specification/tree/v1.0.0)
- Pinned specification commit: `9de4c031fa08023e7a6863a2769910c6654f7df3`
- Normative workflow schema: `src/brave_core_sdk/schemas/serverless-workflow-1.0.0.yaml`
- Pinned upstream CTK source: [CTK directory at the pinned specification commit](https://github.com/open-workflow-specification/specification/tree/9de4c031fa08023e7a6863a2769910c6654f7df3/ctk)

### CTK version caveat

The CTK files present at the pinned repository commit are **not a verified Serverless Workflow 1.0.0 conformance suite**. Inspection of the feature files (including `branch.feature`, `call.feature`, `data-flow.feature`, `do.feature`, `emit.feature`, `flow.feature`, `for.feature`, `raise.feature`, `set.feature`, `switch.feature`, and `try.feature`) shows their feature declarations target DSL `1.0.0-alpha5`. Consequently, those scenarios must not be reported as passing 1.0.0 conformance, and the CTK directory link above is a source reference only—not a 1.0.0 test-suite certification.

Until the upstream project publishes a CTK explicitly aligned with the final 1.0.0 release, BRAVE must maintain a versioned 1.0.0 scenario suite derived from the final normative specification and schema. A reviewed partial scenario manifest now maps existing regression tests to runtime requirements; the test pipeline generates a JUnit-backed Markdown and JSON report. This report intentionally states that the suite is partial and cannot establish complete conformance. Each scenario must trace to a normative requirement, include expected outcomes, and be run in CI. Alpha5 scenarios may be adapted only after reviewing their behavior against the final 1.0.0 text; carry-over must not be assumed. The conformance report must state this limitation and distinguish adapted BRAVE tests from official upstream CTK tests.

Do not silently move to 1.0.1, 1.0.2, 1.0.3, or 1.1.0 semantics while claiming 1.0.0 conformance. A later specification version requires a separate, explicit compatibility decision.

### Workflow schema provenance caveat

The workflow schema at the upstream `v1.0.0/schema/workflow.yaml` path currently declares its `$id` as `https://serverlessworkflow.io/schemas/1.0.0-alpha5/workflow.yaml`. The vendored `src/brave_core_sdk/schemas/serverless-workflow-1.0.0.yaml` carries the same identifier. The schema is Draft 2020-12 and is used for structural validation, but its release identifier does not establish final-1.0.0 schema provenance. Do not mark the final schema corpus gate complete until the upstream release artifact or normative specification explicitly resolves this mismatch. Runtime task data schemas now use the full Draft 2020-12 validator, including composition, unevaluated properties, and asserted formats (with jsonschema format extras installed). Duration parsing also rejects mixed week units, non-terminal fractional components, and calendar overflow. These runtime improvements do not certify the vendored workflow schema itself as final 1.0.0.

## Current implementation progress (not conformance sign-off)


Standard non-HTTP protocol calls now validate resolved arguments and host results as strict JSON values (string object keys, finite numbers, no cycles or arbitrary Python objects), and refuse to begin a host call after run cancellation has been requested. This hardens the adapter boundary but does not implement the OpenAPI, gRPC, AsyncAPI, A2A, or MCP transports; those remain host-provided integrations.

The event port now requires stable non-empty delivery IDs and a stable subscription ID derived from the workflow run and listen task path. For each matched delivery, listen checkpoints the payload, filter/correlation progress, and broker delivery ID before acknowledging it. Completed listen progress retains its delivery IDs in the run checkpoint, so replay after an interrupted completion remains deduplicated. When the broker redelivers an ID already present in the checkpoint, the executor acknowledges it without appending the payload again. Unmatched deliveries are released rather than acknowledged by this listener. Restored event progress validates delivery IDs, duplicate IDs, matched-filter indexes, and the completion flag. This provides engine-side idempotent recovery across the checkpoint/ack uncertainty window, assuming a host broker implements durable at-least-once redelivery and idempotent settlement. A concrete SQLiteWorkflowEventPort is now available for single-host deployments. It uses SQLite WAL and transactional per-subscription queues, stable CloudEvent IDs, idempotent publish and acknowledgement, a visibility lease with per-claim fencing tokens (so stale workers cannot settle a later claim), deterministic connection cleanup, restart redelivery, delayed retries, and a bounded dead-letter queue. Reusing an event ID with a different payload is rejected rather than silently treated as a duplicate. The supported deployment scope is explicitly single-host. Do not place its database on shared network storage or treat SQLite as a distributed consensus/replication system. Multi-host deployment is out of scope and is not a conformance or merge requirement.

The branch has a recursive task-tree executor wired into `WorkflowRunner`. Implemented paths now include `call`, nested `do`, `for`, `fork`, `emit`, `listen`, `run`, `set`, `switch`, `try`, `raise`, and duration-based `wait`. Event, process, and non-HTTP standard-call integrations are explicit host ports; no arbitrary shell/container execution is performed by the engine itself. The runner also handles task-level `if`, task input mapping, workflow/task output and export mapping, JSON Schema 2020-12 validation for these data mappings, iteration-local variables, and the basic flow directives `continue`, `exit`, `end`, and named task transitions.

Task timeout definitions resolve inline or by name through `use.timeouts`. Workflow-level timeout deadlines are checkpointed as absolute wall-clock timestamps and restored as process-local monotonic deadlines, so a restart does not reset the workflow timeout budget. Duration parsing accepts the schema's inline duration object and ISO 8601 duration expression, including calendar years and months. The normative 1.0.0 `wait` schema accepts durations, not absolute timestamps; timestamp waits are not a missing 1.0.0 feature. Parent deadlines are inherited by nested task lists, loop iterations, fork branches, and listen waits. The executor checks deadlines before and after task execution and during built-in wait/listen loops. A synchronous host adapter remains responsible for interrupting its own in-flight operation; timeout checks cannot pre-empt a blocking adapter. This is partial timeout enforcement, not full lifecycle conformance.

Fork branches execute concurrently with isolated scopes and deterministic result ordering; competing forks select the first successful branch. Branch-local checkpoints preserve partial progress and a competing fork's winner across restart. Event emission creates CloudEvent envelopes with deterministic per-run/task IDs. Listen supports `one`, `any`, and `all` filters, correlation values, read modes, timeout/cancellation, checkpoint-before-ack with stable delivery IDs and redelivery deduplication, and a `foreach` task list. Run tasks delegate to a host-controlled `RunPort`. For `await: false`, the adapter starts processes with stable run/task idempotency keys, returns durable process handles, and resolves completed results after restart. The workflow checkpoints handles and reconciles process completion on resume. Hosts must enforce a maximum process lifetime, apply task-deadline expiry, terminate orphan processes that are absent from checkpointed idempotency keys, and cancel all processes for a failed or cancelled run. These host operations must be idempotent. Restored asynchronous run checkpoints are checked against the exact run/task idempotency key; running/completed states require a process handle, and completed states require a structurally valid stdout/stderr/code result. Corrupt state fails closed before host reconciliation. The runtime validates the `run.return` enum before starting a host process, requires a non-empty string process handle, and validates awaited process results as string stdout/stderr plus an integer exit code. The engine cannot guarantee host-side process supervision, maximum lifetime, or termination guarantees. Standard OpenAPI, gRPC, AsyncAPI, A2A, and MCP calls can be routed through a host `StandardCallPort`; protocol-specific adapters are not included yet.

Checkpoints preserve completed task paths, the previous task output/input, workflow context, task results/transitions, partial listen progress, asynchronous process handles, absolute deadlines for in-progress duration waits, and retry counters/start timestamps/absolute next-retry deadlines. Duration waits and retry delays checkpoint their deadlines before sleeping; resume restores those deadlines and waits only for the remaining time. Retry-state checkpoints do not mark the enclosing try task complete. A restart regression test interrupts after a retry deadline is persisted, then verifies resume honors that deadline before re-invoking the failed task. Restored retry checkpoints validate non-negative integer counters, finite timestamps/deadlines, and structurally valid persisted Problem Details before any retry is resumed. Persisted and newly raised Problem Details require a non-empty type and an integer HTTP status in the 100–599 range; runtime-resolved `instance` values must be valid JSON Pointers. Malformed state fails closed instead of being defaulted or replayed. Full retry-policy and final-1.0.0 scenario verification remain required. Tests cover duration-wait recovery, nested-task resume, named transitions, concurrent fork execution, event emission, listen recovery after an acknowledged event, task input/output mapping, and workflow output. Workflow-level `evaluate.language` and `evaluate.mode` now select the required jq evaluator and strict/loose behavior; loose mode evaluates unwrapped jq values and preserves values that are not valid expressions. Renderer and workflow integration tests cover both modes. `WorkflowRunRequest` now accepts host-resolved `$secrets` and `$authorization` descriptor mappings, validates string keys and JSON-compatible values, detaches them from caller-owned mappings, and the runner exposes them to the expression contexts allowed by the 1.0.0 context table. Runtime descriptors are deliberately excluded from persisted checkpoints and a regression test verifies both expression access and non-persistence. This remains partial: host-side secret resolution and authorization descriptor policy, CTK validation, host/API mapping of typed expression failures to HTTP 400, retry jitter and complete retry-policy edge cases, all task semantics and combinations, reusable functions/timeouts/authentication/secrets/catalogs, non-blocking run lifecycle, complete fork race/error/join edge cases, full protocol implementations, and official CTK execution remain outstanding. Serverless Workflow 1.0.0's pinned `tryTask` schema defines `try` and `catch`; it does not define a `finally` property. No task row below is marked complete until its full acceptance criteria and CTK coverage pass.

## Conformance gates

### Definition and validation

- [x] Vendor the official 1.0.0 workflow JSON Schema.
- [x] Validate raw YAML against Draft 2020-12 before SDK model construction.
- [ ] Run the schema's full positive and negative validation corpus (the runtime validator now supports Draft 2020-12; the upstream schema's `$id` remains alpha5 and final-release provenance is unresolved).
- [ ] Validate all schema-defined reusable components and references against a verified final-1.0.0 schema artifact.
- [ ] Verify semantic constraints not expressible in JSON Schema.
- [ ] Verify YAML duplicate-key handling and reject ambiguous documents.
- [x] Provide deterministic, actionable JSON Schema Draft 2020-12 data-validation diagnostics with escaped JSON-pointer paths; final workflow-schema provenance and corpus coverage remain open.
- [ ] Preserve unknown extension metadata where the specification permits it.

### Required task kinds

Every task kind below must be executable at top level and when nested wherever the specification permits. Each must have success, failure, cancellation/timeout where applicable, input/output/export, conditional skip, and flow-directive tests.

| Task kind | Required coverage | Status |
|---|---|---|
| `call` | HTTP, OpenAPI, gRPC, AsyncAPI, A2A and registered extension calls; request/response mapping; authentication; errors | [ ] |
| `do` | Nested ordered task lists and task scoping | [ ] |
| `emit` | CloudEvent construction, metadata, payload, dispatch failures | [ ] |
| `for` | Collection expressions, item/index variables, sequential iteration, loop output/export | [ ] |
| `fork` | Concurrent branches, compete/non-compete semantics, joins, branch errors | [ ] |
| `listen` | Event subscriptions, filters, consumption policies, correlation, timeout/cancellation | [ ] |
| `raise` | Standard and custom errors, data, propagation and catch behavior | [ ] |
| `run` | Container, shell, script and nested workflow processes, arguments/environment/stdin/output, awaited and non-awaited lifecycle recovery | [ ] |
| `set` | Runtime-expression evaluation and context mutation | [ ] |
| `switch` | Ordered conditions, default cases, nested tasks and flow directives | [ ] |
| `try` | Try/catch, structured error filters, retries, backoff, recovery and propagation | [ ] |
| `wait` | Duration waits, suspension/resumption and timeout behavior | [ ] |

### Cross-cutting runtime semantics

- [ ] Complete runtime-expression conformance. jq strict/loose modes, typed status-400 failures, context-specific roots and variable allow-lists are wired for workflow input, task input, task conditions/definitions, task output/export, and workflow output. Task input mapping now precedes task `if` evaluation. The variable allow-lists follow the 1.0.0 expression-context table, including `$secrets` in the contexts where the specification permits it and `$authorization` only in task-definition/output/export contexts. Secure host injection of secrets and authorization, complete descriptor shape validation, and CTK validation remain open.
- [ ] Complete workflow/task input, output and export transformations and their schemas across every task kind and runtime-expression mode (the core mappings and JSON Schema 2020-12 validation paths are present).
- [ ] Implement workflow context, task input, task output, and iteration/branch scopes.
- [ ] Implement task-level `if`, `timeout`, and `then` directives. Inline and named task deadlines now propagate through nested execution and are checked at executor boundaries; interruptible adapter deadlines, complete workflow-level timeout semantics, and durable timeout recovery remain open.
- [ ] Implement all flow directives and their scope/termination behavior.
- [ ] Implement reusable functions, errors, retry policies, timeouts, authentication, secrets, catalogs, and extensions.
- [ ] Implement error types and required status semantics.
- [ ] Implement lifecycle events and event payload contracts.
- [ ] Complete durable suspension/resumption for waits, listens, long-running calls, and nested/parallel work (listen progress is checkpointed; fork branch-level recovery and host-specific asynchronous process execution and cancellation policy remain outstanding).
- [ ] Define and test at-least-once/idempotency behavior for side-effecting tasks and checkpoint recovery.
- [ ] Enforce cancellation, execution budgets, timeouts, and resource limits without changing specification semantics.
- [ ] Keep BRAVE `brave://` operations as an extension call target; do not require every standard call to use it.

### Conformance tests

- [ ] Import and run every applicable 1.0.0 CTK feature scenario.
- [ ] Add BRAVE integration tests for each extension call target.
- [ ] Add cross-product tests for nested tasks, data flow, errors, and flow directives.
- [ ] Add deterministic concurrency tests for fork/join and event consumption.
- [ ] Add persistence/restart tests for every suspendable task kind.
- [ ] Add fuzz/property tests for expression evaluation, schema validation, and task-tree traversal.
- [ ] Run the complete suite on Python 3.13 and 3.14.
- [ ] Publish a generated conformance report in CI.

## Merge policy

The PR remains draft until all checkboxes are complete, all applicable CTK scenarios pass, and CI is green. If a feature is optional or explicitly implementation-defined in 1.0.0, document the exact normative basis and test the selected behavior. Do not label a task kind unsupported and do not silently ignore valid specification fields.
