# Serverless Workflow Specification 1.0.0 conformance

This document is the acceptance contract for the BRAVE workflow runtime migration. The PR must remain a draft until every applicable requirement below is implemented and verified. A parsed SDK model is not evidence of runtime conformance.

## Normative source of truth

- Specification release: [v1.0.0](https://github.com/open-workflow-specification/specification/tree/v1.0.0)
- Pinned specification commit: `9de4c031fa08023e7a6863a2769910c6654f7df3`
- Normative workflow schema: `src/brave_core_sdk/schemas/serverless-workflow-1.0.0.yaml`
- Conformance Test Kit (CTK): [v1.0.0 CTK](https://github.com/open-workflow-specification/specification/tree/v1.0.0/ctk)

Do not silently move to 1.0.1, 1.0.2, 1.0.3, or 1.1.0 semantics while claiming 1.0.0 conformance. A later specification version requires a separate, explicit compatibility decision.

## Current implementation progress (not conformance sign-off)

The branch now has a recursive task-tree executor wired into `WorkflowRunner`. It currently has execution paths for `call`, nested `do`, `for`, `set`, `switch`, `try`, `raise`, and duration-based `wait`. It also handles task-level `if`, task input mapping, output/export expressions, iteration-local variables, and the basic flow directives `continue`, `exit`, `end`, and named task transitions.

The runner checkpoints completed task paths, shared workflow context, task outputs, and step results. Resume tests cover continuation inside a nested `do` after a completed child task. Loop task results are recorded by iteration path so replay can skip already completed child tasks.

This is deliberately marked as partial. `emit`, `fork`, `listen`, and `run` need runtime ports and semantics; non-HTTP standard call adapters, full runtime-expression semantics, schema validation for transformed data, complete error filters/retry/timeout behavior, and durable event/wait/concurrency recovery are still outstanding. No task row below is marked complete until its full acceptance criteria and CTK coverage pass.

## Conformance gates

### Definition and validation

- [x] Vendor the official 1.0.0 workflow JSON Schema.
- [x] Validate raw YAML against Draft 2020-12 before SDK model construction.
- [ ] Run the schema's full positive and negative validation corpus.
- [ ] Validate all schema-defined reusable components and references.
- [ ] Verify semantic constraints not expressible in JSON Schema.
- [ ] Verify YAML duplicate-key handling and reject ambiguous documents.
- [ ] Verify deterministic, actionable validation diagnostics.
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
| `run` | Container, shell, script and nested workflow processes, arguments/environment/stdin/output, lifecycle | [ ] |
| `set` | Runtime-expression evaluation and context mutation | [ ] |
| `switch` | Ordered conditions, default cases, nested tasks and flow directives | [ ] |
| `try` | Try/catch/finally, error filters, retries, backoff, recovery and propagation | [ ] |
| `wait` | Duration and timestamp waits, suspension/resumption and timeout behavior | [ ] |

### Cross-cutting runtime semantics

- [ ] Implement the specification's runtime-expression language and evaluation modes; the first jq-based evaluator is in place, but full expression context and mode semantics remain incomplete.
- [ ] Implement workflow/task input, output and export transformations and their schemas.
- [ ] Implement workflow context, task input, task output, and iteration/branch scopes.
- [ ] Implement task-level `if`, `timeout`, and `then` directives.
- [ ] Implement all flow directives and their scope/termination behavior.
- [ ] Implement reusable functions, errors, retry policies, timeouts, authentication, secrets, catalogs, and extensions.
- [ ] Implement error types and required status semantics.
- [ ] Implement lifecycle events and event payload contracts.
- [ ] Implement durable suspension/resumption for waits, listens, long-running calls, and nested/parallel work.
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
