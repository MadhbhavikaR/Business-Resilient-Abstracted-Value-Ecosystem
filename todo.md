# BRAVE Repository Engineering TODO

**Last verified:** 2026-12-09  
**Default branch:** `main`  
**Repository:** [MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem)

This is the active repository-level engineering checklist. Completed work is grouped by its implementing pull request so unrelated PRs are not conflated. An item is checked only when the cited PR is merged or, for an open PR, its relevant CI result has been verified. Open PR work is separated from merged work.

## Current status

- **PR #13 — Serverless Workflow 1.0.0 runtime migration:** open, Draft, not merged.
- Current PR #13 head and live check state: see [PR #13](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/pull/13); each implementation commit triggers a fresh applicable CI run.
- Earlier passing run 48028827947 predates the latest runtime hardening and is not verification of the current changes. Do not mark the current branch green until its own checks complete.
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
- [ ] Verify the SQLite durable event adapter and integration tests in CI, including restart redelivery, idempotent publish/ack, retry visibility leases, stale-lease settlement fencing, CloudEvent ID collision rejection, and dead-letter handling. SQLite is the selected durable event backend; deployment is explicitly single-host. Connection lifetimes are now explicitly closed, expired delivery tokens cannot acknowledge or reject later claims, and reusing an event ID with a different payload fails closed.

### Still TODO — PR #13 merge blockers
The detailed acceptance contract is `docs/architecture/serverless-workflow-1.0.0-conformance.md`. Do not mark this PR complete or ready for review until each applicable item below is implemented and verified.

- [ ] Complete runtime-expression conformance: host-side secure secret resolution and authorization descriptor policy, complete descriptor semantics, typed-error HTTP mapping in host/API adapters, loose-mode edge cases, and final-1.0.0 scenario coverage remain open. Host request injection, JSON-compatible validation, permitted expression-scope exposure, and checkpoint exclusion are implemented and CI-verified in run 588.
- [ ] Complete semantics and cross-product coverage for all task kinds: nested/data-flow combinations, try/catch error definitions/filters, retry policy edge cases and jitter, timeout behavior, cancellation, and failure propagation.
- [ ] Complete Problem Details error semantics, reusable `use.errors`/`use.retries` references, static `catch.errors.with` matching, catch aliases, retry-policy conditions, count/duration limits, per-attempt duration, constant/linear/exponential backoff, jitter, and cancellation/deadline-aware retry waits. Catch `when` and `exceptWhen` now have regression coverage for true/false conditions against the aliased Problem Details status. Retry count, wall-clock start time, absolute next-retry deadline, and last error are checkpointed/restored. Regression tests cover restored retry deadlines and duration expiry during downtime. Backoff and ISO 8601 duration validation reject invalid values and overflow. Newly raised Problem Details validate HTTP status range and runtime-resolved `instance` JSON Pointers. Event-listen checkpoints retain acknowledged delivery IDs for replay deduplication. SQLite lease settlement uses bound callbacks; tests cover stale leases and CloudEvent ID collisions. JSON Schema format assertions are enabled in the root test environment. Earlier CI run [48051533408](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/actions/runs/48051533408) failed on a listen-recovery fixture and SQLite test formatting; both were corrected in follow-up commits. The current async-run checkpoint test then introduced one excess-blank-line Ruff failure, corrected in the latest formatting commit. The prior head `6cd178df14d2c0ff9e086b3562d6647624919ce7` passed all applicable CI checks. Head `d8b7e482dca8b89fa16b316b2fb038d0d7f7d236` passed tests, compatibility, security, CodeQL, and analysis; Ruff failed on one excess-blank-line formatting issue, attempted in commit `c2a3874` but the formatter still required one additional blank line before the async checkpoint test. Commit `9399535` adds run adapter return/result validation; its CI and the formatting correction in this commit require verification. Full normative edge-case and CTK verification remain pending.
- [ ] Complete normative schema corpus, reusable component/reference validation, and semantic constraints. Runtime data-schema validation now supports Draft 2020-12 composition, unevaluated-property checks, format assertions, and deterministic escaped JSON-pointer diagnostics; the upstream workflow schema still declares an alpha5 `$id`, so final-1.0.0 provenance and corpus coverage remain open.
- [ ] Implement concrete OpenAPI, gRPC, AsyncAPI, A2A, and MCP protocol adapters; the host StandardCallPort contract alone is not an adapter implementation.
- [x] Validate standard protocol adapter inputs and outputs as strict JSON and reject new host calls after run cancellation; actual OpenAPI, gRPC, AsyncAPI, A2A, and MCP transports remain host integrations.
- [x] Define the durable event-delivery deployment scope as single-host and implement SQLiteWorkflowEventPort. Multi-host broker support is an explicit non-goal, not a pending requirement.
- [ ] Complete host-managed `run.await: false` lifecycle: durable process supervision, maximum lifetime, deadline expiry, run-wide cancellation, orphan cleanup, and restart reconciliation. Unexpected host adapter exceptions now fail the workflow through the normal terminal lifecycle and trigger run-wide process cancellation; awaited run-adapter failure regression coverage is added.
- [x] Validate asynchronous run checkpoints against their exact run/task idempotency key, required process handle, and completed-result shape; reject corrupt state before reconciliation. Regression coverage added for malformed completed-process checkpoints.
- [x] Validate `run.return` against the normative enum before any host process side effect; validate host process handles and awaited results at the adapter boundary. Invalid `run.return` values are rejected by the normative schema during workflow loading (the test now asserts this schema boundary); malformed host results fail closed.
- [ ] Complete fork race/compete/join semantics for errors, cancellation, and all required edge cases. Both competing and non-competing forks now prioritize timeout errors, exclude sibling cancellation when a root failure exists, and preserve a single typed Problem Details error; multiple root failures remain aggregated. Competing-fork failure-versus-cancellation regression coverage is added. Current head `da452166` passed runtime tests but Ruff failed on one formatting-only line; the formatting correction is the next commit and awaits CI.
- [ ] Implement remaining applicable 1.0.0 features, including reusable functions, error definitions/filters, authentication, secrets, and catalogs.
- [ ] Complete suspend/resume and idempotency guarantees for every suspendable task and side-effecting recovery path.
- [ ] Establish and run a complete final-1.0.0-aligned conformance scenario suite. Added a reviewed, versioned BRAVE scenario manifest mapped to existing workflow regression tests and a JUnit-backed Markdown/JSON report generator. The manifest is explicitly a partial subset, not an official CTK or full-conformance claim. The pinned upstream CTK feature files declare DSL `1.0.0-alpha5`; do not count them as final 1.0.0 coverage.
- [ ] Add cross-product, deterministic concurrency, persistence/restart, and fuzz/property tests required by the conformance matrix.
- [ ] Publish the complete Serverless Workflow 1.0.0 conformance report in CI. The test pipeline now emits a JUnit-backed partial scenario report at `output/conformance/serverless-workflow-1.0.0.md` and `.json`; artifact publication and full scenario coverage remain open.
- [ ] Re-run the full required Python 3.13/3.14 test, security, lint/format, and distribution-build matrix after final conformance changes. CI run for head `d7fb7e6` exposed Ruff formatting-only failures in the new report generator, timeout executor block, and timeout tests; corrected in the following formatting commit. Runtime tests and security scans are still running; do not infer their result.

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
