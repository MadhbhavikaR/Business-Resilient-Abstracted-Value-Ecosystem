# BRAVE Repository Engineering TODO

**Last verified:** 2026-12-09  
**Default branch:** `main`  
**Repository:** [MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem)

This is the active repository-level engineering checklist. Completed work is grouped by its implementing pull request so unrelated PRs are not conflated. An item is checked only when the cited PR is merged or, for an open PR, its relevant CI result has been verified. Open PR work is separated from merged work.

## Current status

- **PR #13 — Serverless Workflow 1.0.0 runtime migration:** open, Draft, not merged.
- Current PR #13 head before this slice: `147b989a6ee91cf0284050fc27b34df2114040e0`; the prior exact-head CI result is not yet visible. The loop-while regression slice below is being committed now; verify CI on its exact new head before claiming it green.
- Earlier passing run 48028827947 predates the latest runtime hardening and is not verification of the current changes.
- The earlier PR #13 head `6cd178df14d2c0ff9e086b3562d6647624919ce7` had a fully completed green CI matrix. It does not verify subsequent runtime changes. See the current-head run above.
- Host-injected `$secrets` and `$authorization` descriptors are validated, exposed only in permitted expression contexts, and excluded from checkpoints; regression coverage passed in run 588.
- CI green is not equivalent to specification conformance. Runtime semantics, host adapters, and valid final-1.0.0 conformance-suite execution remain open. The pinned upstream CTK feature files target `1.0.0-alpha5`, not final `1.0.0`; see the explicit caveat in the conformance contract. Keep PR #13 Draft.
- PR #14 and PR #15 are merged. Their work is recorded under their own PR headings.

---

## Completed work by pull request

### [PR #3 — harness test formatting](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/3)
- [x] Correct harness test formatting.

### [PR #4 — MIT license](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/4)
- [x] Add the repository MIT license.

### [PR #5 — semantic-tag wheel release](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/5)
- [x] Publish core, SDK, and extension wheels from semantic-version tags.
- [x] Validate that release tags point to commits on `main`.
- [x] Generate release catalogs and attach release artifacts.

### [PR #6 — TUI radio submission test](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/6)
- [x] Select the radio option through Textual user interaction rather than direct widget-state mutation.

### [PR #7 — MCP build/test dependency](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/7)
- [x] Install the pinned MCP test dependency in the MCP test environment.
- [x] Align repository verification commands with the build script.

### [PR #8 — restore green test and distribution build workflows](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/8)
- [x] Correct horizontal radio-group keyboard navigation in the form integration test.
- [x] Restore the test and distribution-build pipeline.

### [PR #9 — upload assets to existing release](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/9)
- [x] Upload wheels and framework/marketplace catalogs to an existing GitHub Release.
- [x] Make retries replace same-named assets safely and verify expected release assets.

### [PR #10 — installer release-catalog defaults](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/10)
- [x] Resolve the newest release containing both catalogs by default.
- [x] Support pinning a release tag and standardize timestamped release-tag handling.
- [x] Preserve explicit PyPI, Git, and local installation source selection.

### [PR #11 — documentation reorganization](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/11)
- [x] Reorganize human-facing guides and task-oriented documentation navigation.
- [x] Split the BSML and Agents SDK guides into focused references and guides.
- [x] Align extension documentation and catalogue with current extension structure.
- [x] Review ADR status and correct documentation claims against implementation.

### [PR #12 — installer PyYAML resolution](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/12)
- [x] Apply the repository PyYAML version override to both installer dependency-resolution paths.

### [PR #14 — Mermaid renderer improvements](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/14)
- [x] Improve terminal-cell text measurement, Unicode grapheme handling, identifier-aware wrapping, and wide-glyph placement.
- [x] Add adaptive fit-to-width and semantic rendering themes.
- [x] Add configurable arrowhead styles and ASCII glyph handling.
- [x] Add interactive mindmap, architecture-beta, and block-beta subsets.
- [x] Add documented render-only timeline, gantt, and kanban subsets.
- [x] Add opt-in partial flowchart rendering for incomplete streamed input.
- [x] Add SDK detail-provider contract, activation, breadcrumbs, drill-down, and parent viewport restoration.
- [x] Expand parser, rendering, Unicode, and widget regression coverage.
- [x] Verify CI run [47081199060](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/actions/runs/47081199060): applicable tests, Ruff, security scans, distribution builds, and required result passed. Python 3.13 compatibility was skipped by that workflow's conditions, not failed.

### [PR #15 — change-aware CI and release gates](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/15)
- [x] Classify changed paths and run only relevant validation jobs.
- [x] Add a required aggregate CI result that reflects the applicable validation scope.
- [x] Gate release publishing on successful CI for the exact tagged commit.
- [x] Move release publishing behind the protected release environment.
- [x] Remove validation work from the build-only script and keep CI responsible for tests/lint/security checks.

---

## Active work — [PR #13 — Serverless Workflow 1.0.0 runtime migration](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/13)

**Branch:** `feat/serverless-workflow-v1-migration`  
**Head:** `feat/serverless-workflow-v1-migration` (PR #13; see PR metadata for the exact tip SHA)  
**State:** Open · Draft · not merged

### Completed implementation and CI fixes on PR #13
- [x] Replace the legacy workflow SDK dependency with SDK v2 and migrate workflow documents to the pinned 1.0.0 schema.
- [x] Raise the supported Python floor to 3.13 and add Python 3.14 compatibility validation.
- [x] Validate raw YAML against the vendored JSON Schema before SDK model construction; apply YAML 1.2 boolean resolution and reject duplicate keys.
- [x] Add recursive task-tree execution paths for all twelve task kinds.
- [x] Add explicit host ports for events, process execution, and non-HTTP standard call protocols.
- [x] Add jq strict/loose evaluation, context-specific roots and variable allow-lists for workflow/task input, task conditions/definitions, task output/export, and workflow output; add typed expression failures with status 400.
- [x] Add core task/workflow input-output-export mappings, JSON Schema 2020-12 validation, workflow outputs, and basic flow directives.
- [x] Add checkpointing and recovery for completed task paths, workflow context/results, partial listen progress, duration-wait deadlines, fork branch state, persisted competing-fork winners, and failed fork branches without replaying completed side effects.
- [x] Restore a persisted competing-fork winner when its root task completed before checkpoint interruption; reject a persisted winner whose branch is not resumable.
- [x] Persist retry error state and deadline; on restart, route retry-duration expiry into the configured catch path without launching another attempt.
- [x] Validate restored retry checkpoint counters, finite timestamps/deadlines, and required Problem Details fields before resuming; reject corrupt state without silently defaulting or replaying a task.
- [x] Preserve concrete timeout error type when restoring persisted retry and failed-fork Problem Details.
- [x] Add host-injected secrets and authorization runtime descriptors with JSON-compatible input validation, permitted expression-context exposure, and checkpoint non-persistence regression coverage (verified in run 588).
- [x] Fix branch task-path scoping, parent deadline propagation, interrupted-test monkeypatch isolation, task timeout fixtures, MCP parallel test dependencies, strict persisted fork-winner validation (including rejecting boolean indices and malformed completed-path lists), and Ruff lint/format issues.
- [x] Verify the full applicable CI matrix on documentation head `201b3fde` in run [48028827947](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/actions/runs/48028827947): Python 3.13 tests, Python 3.14 compatibility, Ruff, security scans, distribution builds, and required aggregate check all passed. Subsequent runtime-hardening commits require their own CI run.

### Completed implementation and CI fixes on PR #13
- [x] Define the durable event adapter settlement contract: stable delivery IDs, stable run/task subscription identity, at-least-once redelivery, and idempotent acknowledgement requirements.
- [x] Persist matched event delivery IDs with listen progress before acknowledgement; skip/deduplicate redelivery after checkpoint recovery and release unmatched deliveries without consuming them.
- [x] Add listen tests for checkpoint-before-ack, stable subscription identity, and redelivery after an uncertain acknowledgement; validate restored delivery IDs, filter indexes, and completion state.
- [x] Verify the SQLite durable event adapter and integration tests in CI, including restart redelivery, idempotent publish/ack, retry visibility leases, stale-lease settlement fencing, CloudEvent ID collision rejection, and dead-letter handling. Verified on exact PR head `197498afb2a0709b43a79efae862bfa6083c8ef6` in [BRAVE CI run 48241080174](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/actions/runs/48241080174): all seven `test_sqlite_event_port.py` tests passed, including restart redelivery, idempotent publish/ack, lease expiry/stale-token fencing, collision rejection, retries, and dead-letter handling. The full Python 3.13 suite passed (2,183 passed, 1 skipped); Ruff, security scans, Python 3.14 compatibility, distribution builds, CodeQL, and required aggregate checks passed. SQLite is the selected durable event backend; deployment is explicitly single-host.

### Open and in-progress work — PR #13

The following list is the detailed implementation backlog. “In progress” means a foundation exists but the acceptance criteria below are not all satisfied. No item is complete merely because an interface, schema, unit test, or partial implementation exists.

#### 1. Task semantics, expressions, and cross-task data flow

**Implementation progress (CI pending):** The first `call: http` lifecycle slice propagates the effective task/workflow deadline into `StepCall`, bounds the HTTP timeout by the remaining budget, rejects cancelled/expired calls before dispatch, rechecks runtime state after response, and maps transport/status failures to typed communication Problem Details. The next slice adds HTTP endpoint authentication selection: inline and reusable Basic/Bearer policies, Digest authentication, Basic credentials resolved from host-injected secrets, fail-closed validation for missing/ambiguous/unsupported policies, and conflict rejection when an explicit Authorization header is combined with endpoint authentication. Credentials are passed through the HTTP client's auth mechanism or request header; Authorization values are redacted from the HTTP response request projection and host-injected secret values are not copied into workflow checkpoints. Focused tests cover supported policies, failure cases, and bearer-token output redaction. Authentication implementation is in `47b8a6a4de5cbbbccfacd89c71194ecd6cbb07a6`, with output redaction and endpoint-auth dispatch enabled in `e7b7f381eccb8bc891bb38cba23de3c64ab6d064`; Basic/Digest Authorization-header conflict handling and Digest coverage are in `d1707ed7d003b9d7b03f65623dd2d7666e0386c6`. CI for the latest code and tracking-doc head is pending. A further task-tree slice fixes forward named transitions: the target path is now computed for both forward and backward jumps, avoiding an unbound target-path failure on forward jumps. Regression tests cover top-level and nested `do` transitions, skipped intermediate side effects, and stable nested task paths. The forward-transition fix is in `e150ca8559de9de00874a4d3e23bcb22b71fceec`. The previous CI run also exposed an HTTP-auth bug (the resolver received the normalized URI instead of the raw endpoint object) and Ruff line-length failures; the raw endpoint and Ruff line-length fixes are in `3a574843675d0524eaeafde1b3076cebddd9743f`, and the remaining formatter diffs in the HTTP auth regression tests are fixed in `7f860ef08e4755050f3c6134468398b333ec74ad` and `18aa34f7cd4ccf706039c44dbe9f87ae6c79d2cc`. CI for the current branch head is pending. The next HTTP security slice rejects endpoint-embedded username/password userinfo for all HTTP calls and requires HTTPS whenever endpoint authentication is configured; both checks fail before network dispatch and have focused regression tests. Implemented in `8140b844cef03f74e5517d30d4509fbb6ca27763`. OAuth2, OIDC, certificate auth, credential refresh/scope/audience, configurable TLS policy, redirect-origin isolation, SSRF/private-network protections, and complete request/response mapping remain open. The subsequent HTTP transport slice disables automatic redirects whenever endpoint authentication or an explicit Authorization header is present; a 3xx response is rejected as a communication error rather than following a destination without per-hop credential-origin validation. Focused tests cover both credential sources. Cross-origin redirect support remains open pending an explicit per-hop policy.

**Status: In progress — recursive execution and core mappings exist; normative edge cases and cross-products remain open.** The exact-head CI run `48250967863` exposed a flaky 150 ms persisted-wait test deadline; its fixture was extended to one second. On `1dcfe31c91fc555a271d968068fba3350fb5d4cd`, Python 3.13 tests passed (2,210 passed, 1 skipped) and dependency/Python security scans passed, but Ruff format flagged the changed assignment. The formatting correction is now applied; verify the next exact-head run before calling the matrix green. A focused expression/data-flow correction exposes configured `for.each`/`for.at` and `listen.foreach.item`/`.at` variables as jq variables within their iteration scopes. Regression coverage verifies `$item` and `$index` in loop task arguments. A further loop slice adds runner coverage proving the `while` predicate is evaluated against each current item before that iteration's nested tasks run; the first item failing the predicate and all later items must not dispatch side effects. Commit: `35818ccb929e6cd1029f488fdbd53fadf4a49687`. This is a targeted acceptance case, not completion of loop scope/export/recovery semantics. Added a parameterized regression for task input mapping preceding `if` evaluation, covering both mapped-true execution and mapped-false skip behavior. This closes only these specific ordering/scope cases; the remaining task-kind and cross-product conformance matrix stays open.

- [ ] **Complete each task kind against the final 1.0.0 semantics.**
  - `call`: implement the standard call modes and extension target dispatch; request construction, argument evaluation, authentication selection, response mapping, error mapping, timeout/cancellation, and output projection.
  - `do`: verify ordered nested execution, empty lists, nested scopes, task path stability, named transitions, early termination, and checkpoint/restart in every nesting position.
  - `emit`: verify CloudEvent source/type/id/time/subject/data/content-type/extensions, deterministic IDs, event payload expression context, publication failure, duplicate publication after crash, and side-effect idempotency.
  - `for`: verify collection expression evaluation, empty collections, item/index variables, iteration ordering, iteration-local scope isolation, nested task execution, per-iteration failures, loop output/export, cancellation, and restart at every iteration boundary.
  - `fork`: verify concurrent execution, branch-local scope, deterministic result ordering, compete winner selection, non-compete join, branch failure aggregation, cancellation propagation, timeout precedence, restart during branch execution, and winner persistence.
  - `listen`: verify one/any/all filter behavior, filter ordering, correlation, read modes, event matching, unmatched-event release, timeout, cancellation, foreach execution, partial progress, checkpoint-before-ack, duplicate redelivery, and restart after each settlement boundary.
  - `raise`: verify standard/custom error type, status, title/detail/instance, data, expression resolution, malformed values, and propagation into every applicable catch location.
  - `run`: verify host execution contract, arguments/environment/stdin, result projection, awaited/non-awaited lifecycle, idempotency, process-handle validation, timeout, cancellation, and restart.
  - `set`: verify assignment and deletion/merge behavior where specified, multiple assignments, expression evaluation order, context mutation, and invalid target handling.
  - `switch`: verify ordered case evaluation, first-match behavior, default/no-match behavior, nested tasks, scope, and all flow directives.
  - `try`: verify try task ordering, matching catch clauses, error filters, catch conditions, retry selection, retry exhaustion, catch output, and propagation of unmatched errors.
  - `wait`: verify duration parsing, zero/expired durations, deadline behavior, checkpoint-before-sleep, cancellation, restart, and nested workflow/task deadlines.
  - Every task kind must be tested both at top level and in each permitted nesting context, with success, failure, conditional skip, input/output/export, flow-directive, timeout, cancellation, and recovery cases where applicable.
- [ ] **Complete data-flow semantics across task boundaries.**
  - Verify workflow input, context, task input, task output, task results, task transitions, workflow output, and export transformations in the normative evaluation order.
  - Verify that task input mapping occurs before task-level `if`, and that skipped tasks do not accidentally execute side effects or leak stale output.
  - Verify output/export mapping after success, error, catch, retry, fork join, loop completion, and resumed execution.
  - Verify JSON Schema validation at every specified workflow/task input/output boundary, including composition, references, unevaluated properties, asserted formats, defaults/annotations where relevant, and deterministic pointer diagnostics.
  - Add cross-product cases combining nested `do`, `for`, `fork`, `try`, `switch`, `listen`, and `run` with mappings and flow directives.
- [ ] **Finish expression conformance.**
  - Verify jq strict and loose modes for strings, numbers, booleans, null, arrays, objects, invalid expressions, empty results, multi-result expressions, and expression-looking literal strings.
  - Verify every expression context's permitted root variables and allow-list, including `$workflow`, `$input`, `$context`, `$task`, `$secrets`, and `$authorization` only where the final 1.0.0 context table allows them.
  - Verify missing variables, wrong types, malformed descriptors, expression evaluation failures, and status-400 typed error propagation through CLI, API, and host boundaries.
  - Preserve permitted extension metadata and ensure unknown metadata is neither silently discarded nor interpreted as executable behavior.
- [ ] **Finish flow directives and transitions.**
  - Verify `continue`, `exit`, `end`, and named task transitions in nested task lists, switch branches, loops, fork branches, try/catch, and after resumed execution.
  - Verify invalid, ambiguous, missing, and cyclic transition targets are rejected or handled exactly as specified.
  - Verify scope unwinding and task-result visibility after each transition.

#### 2. Retry, timeout, cancellation, fork/join, and error lifecycle

**Status: In progress — core retry checkpoints, deadline propagation, fork recovery, and typed errors exist; full policy and lifecycle semantics remain open.**

- [ ] **Complete Problem Details and error definitions.**
  - Verify standard and custom error types, required fields, HTTP status range, title/detail/data semantics, URI/JSON Pointer constraints, and error serialization.
  - Complete reusable `use.errors` resolution, duplicate/unknown references, invalid definitions, and reference validation before execution.
  - Verify `catch.errors.with` static matching, multiple error filters, aliases, status/type matching, catch `when`, `exceptWhen`, and unmatched-error propagation.
  - Preserve typed errors through nested tasks, retries, forks, cancellation, checkpoints, and host/API translation; define deterministic aggregation when multiple independent root failures occur.
  - Map expression failures and host protocol failures to the documented typed errors and HTTP status at API boundaries without leaking secrets or internal exception details.
- [ ] **Complete reusable retry policy semantics.**
  - Verify inline retry configuration and named `use.retries` references, including unknown names, duplicate definitions, malformed policies, and policy precedence.
  - Verify retry condition evaluation and the exact attempt-count semantics, including whether the initial invocation is included in the configured count.
  - Verify elapsed-duration limits, per-attempt duration, retry wait duration, and the interaction between attempt limit, overall duration, task timeout, workflow timeout, and cancellation.
  - Verify constant, linear, and exponential backoff, minimum/maximum delay, jitter bounds, deterministic/random source injection for tests, overflow handling, and invalid combinations of strategies.
  - Verify cancellation/deadline-aware retry waits do not launch another attempt after the effective deadline.
  - Verify catch runs only after retry policy exhaustion or when the error is not retryable, as specified.
  - Verify retry checkpoint schema, error payload, attempt counter, start timestamp, absolute next-attempt deadline, and recovery from corrupt, expired, future, or partially persisted state.
- [ ] **Complete timeout semantics.**
  - Verify workflow timeout and inline/named task timeouts from the final schema, including duration units, calendar units, zero duration, overflow, invalid values, and precedence between inherited and local deadlines.
  - [x] Persist and restore task-level deadlines as well as workflow-level deadlines. Task deadlines are checkpointed as absolute wall-clock timestamps before task execution, restored without resetting the remaining budget, validated fail-closed, and removed after completion. Unit regressions cover restart restoration and malformed checkpoint values. Verified on exact commit `40b6301710d1e41ef3d8d6a590f89787b04bec7c`: the applicable CI matrix passed in [BRAVE CI run 48244880191](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/actions/runs/48244880191).
  - Verify deadline propagation through nested `do`, `for` iterations, fork branches, try/catch, listen waits, call adapters, and run processes.
  - Ensure synchronous and asynchronous host adapters receive a deadline/cancellation contract and can interrupt in-flight work; executor checks before/after a blocking adapter are not sufficient to pre-empt it.
  - Verify timed-out runs/tasks receive the correct terminal status and typed timeout error, and do not get mislabeled as generic failures.
  - Verify restart after deadline expiry terminates or routes through catch without replaying expired side effects.
- [ ] **Complete cancellation and resource-budget enforcement.**
  - Define cancellation propagation from workflow to nested task, fork branches, event subscriptions, calls, and child processes.
  - Verify cancellation races against task completion, competing-fork success, retry wake-up, event acknowledgement, and process completion.
  - Verify cancellation is idempotent, terminal states are immutable, and no new host side effect starts after cancellation is observed.
  - Enforce execution budgets and resource limits at the host boundary: duration, process count/lifetime, event lease, payload size, concurrency, and any applicable memory/CPU limits.
  - Add deterministic tests for cancellation before dispatch, during adapter execution, after side effect but before checkpoint, and during recovery.
- [ ] **Complete fork/join race and error semantics.**
  - Verify first-success winner selection under deterministic scheduling, simultaneous successes, no-success cases, and persisted winner restoration.
  - Verify non-competing join waits for all branches and handles multiple failures consistently.
  - Verify losing branches are cancelled and fully settled without masking a root failure with sibling cancellation.
  - Verify timeout, external cancellation, branch error, and successful winner races; define precedence from the normative specification.
  - Verify branch-local checkpoints, completed-path validation, winner index validation, branch output isolation, deterministic output order, and restart after each branch transition.
  - Add stress/property tests with controlled scheduling rather than timing-sensitive sleeps.

#### 3. Concrete standard protocol adapters

**Status: Open — a validated `StandardCallPort` boundary exists; protocol transports are not implemented.**

- [ ] **OpenAPI/HTTP adapter.**
  - Define operation/catalog registration and operation-ID resolution, including API document loading, schema/reference validation, version pinning, and cache policy.
  - Construct HTTP method, URL/path parameters, query, headers, cookies, and request body from workflow expressions with strict type and encoding rules.
  - Implement response status/header/body projection, content negotiation, declared response validation, error mapping, and bounded response handling.
  - Implement authentication binding, secret injection, TLS verification, timeout/deadline, cancellation, retry policy interaction, and safe redirect policy.
  - Prevent SSRF, private-network access, credential forwarding across origins, HTTPS downgrade, unbounded redirects, and oversized responses.
  - Add deterministic mock-server integration tests for success, malformed response, timeout, cancellation, auth failure, redirects, and network errors.
- [ ] **gRPC adapter.**
  - Define service/method resolution, protobuf descriptor or generated-stub registration, request/response mapping, metadata, deadlines, cancellation, and status-to-Problem-Details mapping.
  - Define TLS/mTLS and authentication integration, reflection policy, message-size limits, and retry behavior.
  - Test unary and any supported streaming modes; explicitly document unsupported modes if the 1.0.0 runtime contract allows them to be implementation-defined.
- [ ] **AsyncAPI adapter.**
  - Define channel/operation resolution, protocol binding, message schema, correlation ID, publish/subscribe behavior, acknowledgement and offset/lease semantics.
  - Define authentication, reconnect, backpressure, delivery guarantees, duplicate handling, and durable consumer identity.
  - Add broker integration tests for publish, subscribe, filter/correlation, restart, redelivery, acknowledgement uncertainty, and connection failure.
- [ ] **A2A adapter.**
  - Define agent/card discovery and registration, task/message request and response mapping, authentication/authorization, task-state polling/streaming, cancellation, and error mapping.
  - Enforce destination allow-lists, identity validation, request limits, and deadlines.
  - Add contract tests against a deterministic local A2A test server.
- [ ] **MCP adapter.**
  - Define server registration and trust approval, tool/resource/prompt discovery, tool invocation mapping, JSON input/output validation, protocol error mapping, and connection lifecycle.
  - Treat server commands as privileged process execution; apply executable allow-lists, consent, scoped credentials, environment filtering, resource limits, and process-tree termination.
  - Add tests for tool discovery, invocation, malformed results, server disconnect, cancellation, restart, and untrusted server rejection.
- [ ] **Common adapter contract.**
  - Specify adapter capability discovery, configuration validation, authentication injection, secret redaction, idempotency, deadlines, cancellation, typed errors, observability, and test doubles.
  - Ensure all adapters reject dispatch after cancellation, validate strict JSON at boundaries where applicable, and never expose credentials in logs or checkpoints.
  - Keep `brave://` operations as an extension target; do not make it a prerequisite for standard call support.
  - Multi-host event broker/deployment support is explicitly out of scope. The supported durable event implementation is single-host SQLite; do not add multi-host work to this backlog.

#### 4. Reusable components, authentication, secrets, and catalogs

**Status: In progress — host-injected runtime descriptors and some reference mechanisms exist; reusable component resolution and security policy remain incomplete.**

- [ ] **Reusable workflow components and references.**
  - Implement and validate every final-1.0.0 reusable component category supported by the schema, including functions, errors, retries, timeouts, authentication, secrets, catalogs, and extension definitions.
  - Resolve `use` references deterministically; reject missing, duplicate, ambiguous, cyclic, wrong-kind, or invalid references before executing side effects.
  - Define local-vs-referenced override/merge rules exactly as specified and test collision precedence.
  - Validate reusable function inputs, outputs, parameter binding, expression contexts, recursion/recursion limits, and error propagation.
  - Add nested/reference graph tests, invalid-reference fixtures, and checkpoint/restart tests for referenced components.
- [ ] **Authentication.**
  - Implement authentication scheme definitions and reference resolution for supported HTTP/OpenAPI and protocol adapters.
  - Define host-owned credential acquisition, token refresh/expiry, scope/audience, identity binding, TLS/mTLS, and authorization failure behavior.
  - Never accept caller-controlled identity fields as trusted authorization claims.
  - Ensure credentials are not copied into task outputs, logs, event payloads, error messages, or persisted checkpoints.
  - Test missing credentials, expired credentials, refresh failure, wrong audience/scope, forbidden access, and cancellation during refresh.
- [ ] **Secrets.**
  - Keep secret resolution host-controlled; the engine must not read arbitrary environment variables, files, or secret stores on its own.
  - Define descriptor schema, supported value types, expression-context allow-list, lifetime, redaction, and rotation semantics.
  - Validate that secrets are available only in permitted expression contexts and are excluded from checkpoints, serialized run results, debug traces, and conformance artifacts.
  - Test aliasing/mutation isolation, nested values, malformed descriptors, missing secrets, rotation during execution, and exception/log redaction.
  - Current implementation accepts host-resolved `$secrets` descriptors, validates JSON-compatible values, exposes them in permitted contexts, and excludes them from checkpoints; secure host resolver/policy and complete descriptor semantics remain open.
- [ ] **Authorization descriptors.**
  - Define issuer/subject/audience/scope/claims semantics and permitted task-definition/output/export contexts from the final specification.
  - Validate descriptor shape and ensure caller input cannot forge host authorization assertions.
  - Test exposure boundaries, mutation isolation, checkpoint exclusion, missing/expired authorization, and redaction.
  - Current implementation supports host-injected JSON-compatible `$authorization` descriptors in selected expression contexts; host-side policy and full normative semantics remain open.
- [ ] **Catalogs and extensions.**
  - Define catalog source trust, version pinning, integrity verification, cache/refresh, offline behavior, rollback protection, and failure policy.
  - Validate catalog schemas and referenced definitions before workflow execution.
  - Define extension metadata preservation and extension target dispatch without allowing arbitrary metadata to execute.
  - Test stale catalog, tampered catalog, invalid references, unavailable catalog, cache corruption, and extension compatibility.
- [ ] **Host/API error mapping.**
  - Map typed expression, validation, authentication, protocol, timeout, cancellation, and adapter failures to stable API/HTTP responses.
  - Redact credentials, secret values, authorization claims, private URLs, and internal adapter exception details from responses and logs.

#### 5. Durable suspension, recovery, and idempotency

**Latest implementation slice (CI pending):** Standard `call` tasks now persist an operation-progress record before dispatch (`dispatching`) and persist the validated result immediately after adapter success (`completed`), before ordinary task completion. A restart reuses a completed result without redispatch; a `dispatching` record retries with the same stable `runId:task-path` idempotency key. The runner does not mistake these intermediate journal checkpoints for completed task paths. This narrows the result/checkpoint crash window; safety after an uncertain remote success still depends on the host adapter atomically deduplicating the idempotency key. Focused executor regressions cover recovery from both the completed-result and dispatching states. Implemented in `f1f6dd6e11e275b35aa2f8c306c3c3e48aa7dec7` with fixture correction in `51c51eccdbf1f13856a34a58c94dac8fdf838afb`; exact-head CI verification is pending.

**Status: In progress — checkpoints cover several task types; task-wide crash-window guarantees and host-owned process supervision remain open.**

- [ ] **Define checkpoint contract and versioning.**
  - Specify checkpoint schema/version, run identity, workflow identity/version, task path, task status, previous output, task results/transitions, scope state, and per-task progress structures.
  - Validate all restored values strictly: types, required fields, finite timestamps, valid indexes, stable IDs, and cross-field consistency.
  - Define forward/backward compatibility and migration policy; reject unknown incompatible versions rather than silently defaulting.
  - Ensure runtime-only secrets, authorization, credentials, open handles, and unserializable host objects never enter checkpoints.
- [ ] **Close side-effect/checkpoint crash windows.**
  - For each side-effecting task (`call`, `emit`, `run`, listen settlement, and extension calls), define idempotency key, dispatch state, result persistence, and recovery behavior when the process crashes before or after the side effect but before checkpoint commit.
  - Require host adapters to provide idempotent operation semantics or explicitly document at-least-once behavior and duplicate risk.
  - Add failure injection immediately before dispatch, after dispatch, after remote success, before result checkpoint, and after checkpoint.
- [ ] **Complete durable wait/listen recovery.**
  - Verify wait and retry deadlines are persisted before suspension and restored without resetting elapsed time.
  - Verify listen subscriptions can be reconstructed with stable identity and filters; acknowledged delivery IDs remain deduplicated, unmatched events are released, and uncertain acknowledgements are safely replayed.
  - Verify lease expiry, stale-token fencing, retry visibility, dead-letter behavior, broker restart, SQLite crash recovery, and database corruption handling.
  - SQLite durable event storage is implemented for single-host use; CI verification of the complete adapter integration matrix remains open.
- [ ] **Complete asynchronous run process supervision.**
  - Define durable process registry semantics keyed by run/task idempotency key, process ownership, handle validity, status transitions, result retention, and cleanup.
  - Enforce maximum process lifetime and effective workflow/task deadline at the host.
  - On restart, reconcile every checkpointed process handle against the host registry; distinguish running, completed, failed, expired, and missing processes.
  - Detect and terminate orphan processes not represented by a live checkpoint; handle stale checkpoints and host registry corruption safely.
  - Cancel all owned processes on run cancellation, timeout, failure, or shutdown; make cancellation and cleanup idempotent.
  - Define output capture limits, stdout/stderr truncation policy, exit-code validation, process-tree termination, and secret/environment redaction.
  - Current engine validates idempotency keys, process handles, restored result shapes, and awaited results; actual durable host supervisor, orphan cleanup, maximum lifetime, and end-to-end process recovery remain open.
  - Recovery ordering hardening: restored asynchronous process journal state is now reconciled and strictly validated before the host's orphan cleanup hook is invoked. This prevents malformed checkpoint entries from influencing which host processes are terminated. A regression asserts that an invalid completed record fails before cleanup; this is an engine safety correction, not a durable host registry implementation.
  - Added an explicit `ProcessStatus` lifecycle snapshot contract and `RunPort.get_status()`: adapters can now distinguish `running`, `completed`, `failed`, `expired`, and `missing`. Reconciliation persists completed results and fails explicitly for terminal failure, expiry, or missing handles. The compatibility fallback supports legacy adapters but can only infer running/completed; production hosts must override it with durable registry state.
- [ ] **Complete fork/loop/retry recovery.**
  - Verify branch/iteration identity remains stable across restart and cannot collide across repeated task paths.
  - Restore only validated branch/iteration progress and avoid replaying completed side effects.
  - Verify winner/branch/task result consistency and retry deadline behavior after downtime.
- [ ] **Test recovery exhaustively.**
  - Add restart tests for every suspendable task and nested combination, not only the current selected regression scenarios.
  - Add crash/restart tests with corrupt, partial, stale, duplicated, reordered, and incompatible checkpoint data.
  - Add concurrent resume tests proving only one worker can own a run/task lease where the host contract requires exclusivity.
  - Add deterministic failure injection and property tests for exactly-once claims; do not claim exactly-once delivery unless both engine and host adapter can prove it.

#### 6. Final 1.0.0 conformance, CI, and release readiness

**Status: In progress — partial scenario manifest/report exists; final schema provenance, full traceability, and verified current-head CI remain open.**

- [ ] **Resolve specification and schema provenance.**
  - Use pinned specification release v1.0.0 and commit `9de4c031fa08023e7a6863a2769910c6654f7df3` as the normative baseline.
  - Resolve the mismatch where the vendored workflow schema's `$id` still identifies `1.0.0-alpha5`; obtain a verified final-1.0.0 schema artifact or document an explicit upstream normative resolution.
  - Do not silently adopt 1.0.1+ semantics. Record each implementation-defined or inapplicable feature with exact normative justification.
  - Verify all schema-defined reusable components/references and add positive/negative fixtures for every discriminant, required property, enum, bound, and cross-field constraint.
- [ ] **Build a complete traceable BRAVE scenario suite.**
  - Expand `extensions/brave-workflows/conformance/scenarios.json` so every normative requirement maps to one or more named tests, expected result, task kind, and source section/schema path.
  - Include positive, negative, boundary, nested, cross-product, error, timeout, cancellation, and restart scenarios.
  - Review any upstream CTK alpha5 scenario individually against final 1.0.0 text before adapting; never report alpha5 CTK as final-1.0.0 conformance.
  - Record unimplemented requirements as explicit failures/open coverage, not silently omit them from the manifest.
  - Add scenarios for each standard protocol adapter and BRAVE extension target once those adapters exist.
- [ ] **Improve report correctness and usefulness.**
  - Ensure JUnit case names, parameterized tests, duplicate test names, skipped tests, xfails, and missing tests are represented without false passes.
  - Report per-requirement traceability, source references, test IDs, result, skip reason, and implementation status.
  - Distinguish scenario-suite completeness from test pass rate and state the alpha5 CTK caveat.
  - Publish both machine-readable JSON and human-readable Markdown; preserve report provenance (commit SHA, schema/specification version, Python version, and CI run).
  - Current generator uses `defusedxml.ElementTree` and emits partial Markdown/JSON reports; artifact publication and full traceability remain open.
- [ ] **Add test classes missing from current coverage.**
  - Cross-product tests for nested task types, data-flow mappings, expressions, errors, retries, flow directives, and cancellation.
  - Deterministic concurrency tests for competing/non-competing forks, event subscriptions, duplicate deliveries, and process ownership.
  - Persistence/restart tests for every suspendable task kind and each side-effect/checkpoint crash window.
  - Fuzz/property tests for YAML parsing, JSON Schema validation, JSON Pointer handling, jq expressions, duration parsing, checkpoint validation, and task-tree traversal.
  - Protocol adapter contract/integration tests using deterministic local servers/brokers.
- [ ] **Verify the exact final PR head.**
  - Run Python 3.13 and 3.14 tests, Ruff lint and format, dependency/Python security scans, CodeQL, distribution builds, and the required aggregate CI result whenever applicable to changed paths.
  - A skipped job due to change-aware CI is not a failure, but must be recorded as skipped and its applicability understood.
  - Do not carry forward green status from an older SHA; every final implementation commit requires verification on its own head.
  - Latest observed run for head `6e6d59b` is **failed**: Python 3.13 tests reported 2,182 passed, 1 skipped, and one new workflow-timeout test assertion mismatch (`TIMED_OUT` is the actual status, not `FAILED`); Ruff reported one formatting-only blank-line issue in `test_workflow_runner.py`. Security scans, CodeQL, and analysis passed. Python 3.14 compatibility and distribution build were skipped by change-aware CI. Fix the test's expected terminal status and Ruff formatting, then rerun CI on the new head.
  - Publish the final conformance artifacts and attach/link them from PR #13 only after the suite and all required gates pass.
- [ ] **Keep PR #13 Draft until acceptance.**
  - Every applicable requirement in `docs/architecture/serverless-workflow-1.0.0-conformance.md` must be implemented and tested or documented as inapplicable/implementation-defined with normative basis.
  - All applicable conformance scenarios and required CI/security/build checks must pass on the final head SHA.
  - Convert to Ready for Review only after the acceptance criteria are satisfied; merge only with explicit project approval.

### PR #13 acceptance rule
- [ ] Every applicable item in `docs/architecture/serverless-workflow-1.0.0-conformance.md` is complete or documented with a normative justification for being inapplicable/implementation-defined.
- [ ] Official CTK is green and the conformance report is published.
- [ ] All required CI/security/build gates pass on the final PR head SHA.
- [ ] Only then convert PR #13 from Draft to Ready for Review; merge only with explicit project approval.

---

## Repository-wide TODO — pending revalidation

These findings are carried forward from an earlier static security and architecture review. They are not marked complete merely because PR #13 CI is green. Re-validate each against current `main` before implementation because the original review was performed against an earlier repository snapshot.

### P0 — trust boundaries
- [ ] Replace the public banner-derived HMAC catalog scheme with publisher-authenticated signatures and an independently provisioned trust root; define identity policy, rotation, revocation, and recovery.
- [ ] Establish and document the extension execution threat model. In-process extensions are privileged code, not a sandbox. Define trust/consent policy and a process-isolation roadmap.

### P1 — security and reliability
- [ ] Preserve and verify marketplace artifact SHA-256 digests before downloaded artifacts are written or installed.
- [ ] Harden catalog/artifact URL policy against SSRF, redirects to private destinations, HTTPS downgrade, cross-origin credential forwarding, and oversized responses.
- [ ] Make HTTP caller identity host-controlled and non-spoofable; do not use caller-supplied names as authorization claims.
- [ ] Harden ZIP extraction against traversal, symlinks, duplicate paths, zip bombs, concurrent extraction, and unsafe temporary paths.
- [ ] Explicitly bind Chrome CDP to loopback, use an isolated profile, and reliably terminate the browser process tree.
- [ ] Treat configured MCP server commands as privileged process execution; require trust approval, executable policy, scoped secrets, and resource limits.
- [ ] Redact sensitive URL paths/query values from logs, TUI status, and exception output.
- [ ] Make browser capture redaction fail closed for unknown/free-text values and sensitive path segments.
- [ ] Pin GitHub Actions to immutable commit SHAs, minimize workflow/job permissions, and publish verifiable release provenance.
- [ ] Validate catalog schemas strictly and prevent rollback/replay of stale catalog epochs.

### P2 — operations and maintainability
- [ ] Make managed master-key creation race-safe and protect secret-store read-modify-write operations across processes.
- [ ] Use atomic, permission-restricted persistence for marketplace cache and registries; test crash recovery and concurrent updates.
- [ ] Generate distribution dependency metadata from canonical package manifests or enforce a consistency check.
- [ ] Add SBOM generation and a dependency/security maintenance policy with reviewed, expiring exceptions.
- [ ] Document and test backup, restore, and disaster recovery for user state and secret keys.
- [ ] Add failure-injection and concurrency coverage for storage, marketplace installation, ZIP extraction, browser lifecycle, process cancellation, and corrupt persisted state.
- [ ] Reconcile README and architecture inventories with shipped distributions/extensions and add CI consistency checks.
- [ ] Re-validate marketplace, secret-store, extension, harness, MCP, and browser security documentation against current code.
- [ ] Add contributor, vulnerability disclosure, supported-platform, release, and operations navigation where still missing.

### P3 — repository hygiene
- [ ] Remove generated coverage/Sphinx/build artifacts from version control where they are not intentionally maintained; add appropriate ignore rules.
- [ ] Add automated Markdown-link, documentation-example, manifest-reference, and Sphinx warning validation.
- [ ] Add release reproducibility checks and a machine-readable artifact inventory.

---

## Maintenance rules

1. Keep completed work grouped under its actual PR number. Never attribute one PR's work to another.
2. For open PRs, distinguish implemented/CI-verified work from remaining requirements; CI green alone does not imply feature or specification completeness.
3. Link each completed item to its implementing PR. Add commit or workflow-run links where useful.
4. Re-check old repository-wide findings against current `main` before closing them; retain historical context if they no longer apply.
5. Update this file in the same PR as the work it tracks whenever practical.


### Latest PR #13 implementation slice — for-loop while predicate
- Added a runner regression using four input items and a predicate that accepts only the first two. It asserts the predicate sees the current `$item`/ `$index` and that later iterations do not dispatch nested calls.
- This validates the existing pre-iteration predicate behavior; broader iteration-local scope, output/export, cancellation, and restart acceptance remains open.
- Exact-head CI must be checked on the new commit; do not carry forward CI status from earlier SHAs.


### Latest PR #13 implementation slice — loop output and export
- Added an end-to-end runner regression that maps three ordered loop iterations into an array of task outputs, validates the loop output schema, exports that array into workflow context with an export schema, and consumes the exported value from the following task.
- The test asserts the second iteration's value is preserved and accessible after loop completion. This covers successful ordered output/export flow only; error, catch, cancellation, and restart boundaries remain open.
- Implementation/test commit: `196b88944e4b63e873eaf225fb53de9fc75f1ad7`; the prompt projection is explicitly stringified for the harness call.

### Latest PR #13 implementation slice — for-loop interruption and resume
- Added a runner regression that cancels immediately after the first loop iteration's nested call is checkpointed, restores from the persisted checkpoint, and resumes the remaining iterations.
- The acceptance assertion verifies the first iteration's side effect is not replayed and the aggregate invocation sequence remains exactly `1, 2, 3`. This covers interruption between iterations with a completed nested task; crash windows inside an adapter call and broader loop/retry/fork recovery remain open.
- Exact-head CI must validate this regression; no completion claim is made for the wider durable-recovery requirement.

### PR #13 follow-up — nested checkpoint input isolation
- The loop restart regression exposed that merging a nested task snapshot into the runner's root scope could replace the workflow-level `input` with an iteration-local value. The runner now preserves the workflow input for nested task checkpoints; top-level task checkpoints retain their existing merge behavior.
- Regression coverage uses the workflow input's `items` array during resumed loop evaluation, so restoration fails if the nested input leaks into the root scope.
- Fix commit: `5000ad394f842bf2cebf77ca6302029cc545028f`. Exact-head CI remains the acceptance gate.


### Latest PR #13 implementation slice — standard-call idempotency key propagation
- Added a stable `<runId>:<task-path>` key to task-tree call dispatches and propagated it through `StepCall` to the host `StandardCallPort.invoke_idempotent` entry point.
- Existing adapters remain source-compatible: the default keyed method delegates to `invoke`. Such adapters remain **at-least-once** across a crash after remote success and before checkpoint commit; hosts must override the keyed method and atomically deduplicate to close that window.
- Added handler tests for keyed dispatch and blank-key rejection. This is interface/key propagation only, not proof of exactly-once behavior or a complete crash-recovery journal. Adapter-specific failure-injection/restart tests and broader `emit`/extension/listen settlement coverage remain open.
- Implementation commit: `fe65deeb50d7604f2f61d0658fdda49c84197458`. Exact-head CI verification is pending.



### Latest PR #13 implementation slice — CloudEvent emit recovery
- `emit` now checkpoints the fully rendered CloudEvent envelope and stable `runId:task-path` key before publication, then checkpoints `completed` immediately after adapter success. Restart after the result checkpoint reuses the saved envelope without publishing again; restart from `dispatching` republishes the identical CloudEvent ID.
- The runner excludes these intermediate emit journal checkpoints from completed task paths, so a restart cannot skip the emit task before its task result is committed.
- Duplicate suppression after an uncertain publish remains a host-adapter responsibility: the event port must atomically deduplicate CloudEvent IDs. This engine behavior is at-least-once if the adapter does not enforce that contract. Focused executor recovery tests were added; tests and exact-head CI have not yet been run.
- Implementation commit: `e105fa8132c7d7f2c2b52b33f963013820a7dfc9`; test import correction: `68253908ce18c534a3416f696a4708a3ba813aa7`.


### Latest PR #13 implementation slice — awaited run dispatch/result journal
- Synchronous run tasks now persist an awaited/dispatching record with the stable runId:task-path key before execution, then persist the complete ProcessResult as completed before ordinary task completion. Recovery reuses a completed result or retries a dispatching operation with the same key.
- Added additive RunPort.execute_idempotent; the default delegates to legacy execute for compatibility and therefore remains at-least-once. Hosts must override it and atomically deduplicate keys to close the uncertain-success crash window.
- Runner checkpoint classification now keeps intermediate awaited-run journal entries from being treated as completed task paths. Focused executor tests cover completed-result reuse and dispatching recovery. Async process supervision, host registry guarantees, and exact-head CI remain open. Restored awaited-run journal entries are now validated separately from asynchronous process handles and are excluded from host orphan-process key sets.
- Implementation commit: `b32275c542d115b3dfa5b8696b6c1642c6341c67`; recovery validation/orphan-registry correction: `020a77c45ef75fb52e609dc063cc094d23f5fb3d`.

### Latest PR #13 implementation slice — durable RunPort adapter
- Added `DurableRunPort`, which coordinates the SQLite process registry with an injected `HostProcessBackend`: keyed start/recovery, durable lifecycle reconciliation, awaited idempotent dispatch, expiry shortening, orphan cleanup, and run cancellation.
- Added fake-backend tests for repeated starts across adapter recreation, refusal to duplicate an ambiguous launch, persisted completion, expiry shortening, orphan/cancel termination delegation, and awaited idempotency delegation.
- The embedding host still must provide a compliant concrete backend. This repository has no approved process/container runtime or execution policy, so no arbitrary OS launcher was added. Backend requirements include atomic launch identity recovery, process ownership validation, process-tree termination, bounded output capture/redaction, and durable deadline enforcement.
- Tests have not been run locally; verify exact-head CI before treating this slice as accepted.
