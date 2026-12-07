# BRAVE Engineering TODO

**Last reviewed:** 2026-12-07  
**Repository:** [MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem)

This is the canonical engineering backlog. Items are grouped by priority and state, not by the date they were discovered. Historical investigation notes belong in the relevant design/conformance documents or PR discussion—not appended here.

## Current delivery status

| Item | Current state |
|---|---|
| Serverless Workflow migration | PR [#13](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/pull/13), OPEN / DRAFT |
| Branch | `feat/serverless-workflow-v1-migration` |
| Last implementation head reviewed | `2c9c3ad54a6e7bf914c4d6d06725ba9a510ba4e1` — workflow jq evaluation configuration and strict/loose modes |
| Latest inspected CI run | [47815595902](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/actions/runs/47815595902), head `2c9c3ad` |
| Ruff lint + format | PASSED — run 47815595902 |
| Dependency audit + Bandit | RUNNING — run 47815595902 |
| Python 3.13 tests | RUNNING — run 47815595902 |
| Python 3.14 tests | PENDING — waiting for the Python 3.13 test gate |
| Core + extension distributions | PENDING — waiting for the Python 3.13 test gate |
| Official Serverless Workflow CTK | NOT RUN |

**CI evidence note:** Run 47815595902 targets implementation head `2c9c3ad54a6e7bf914c4d6d06725ba9a510ba4e1`. Changed-path classification and Ruff lint/format have passed. Python 3.13 tests and dependency/security scans were still running at last inspection. Python 3.14 and distribution jobs have not yet been scheduled. Do not treat cancelled runs on earlier heads as test results.

**Merge policy:** Keep PR #13 in DRAFT until the current head passes the required lint, tests, security and build gates, and the applicable conformance evidence is recorded.

---

## P0 — Trust and execution boundaries

- [ ] **Replace the public-keyed HMAC catalog mechanism with publisher-authenticated signatures.** The current key is derivable from public BRAVE content and therefore does not establish publisher identity. Define an independently provisioned trust root, signer identity policy, rotation, revocation, emergency recovery and rollback behavior. Reject unknown signers and forged legacy-HMAC catalogs.
- [ ] **Define the extension execution threat model and trust policy.** Extensions are imported and run in-process with BRAVE's privileges; they are not sandboxed. Document that boundary, require explicit trust/consent, prefer immutable source references and artifact digests, and design process isolation with narrow IPC, filesystem/network controls and resource limits before presenting untrusted extensions as safe.

## P1 — High-priority security and reliability

- [ ] **Enforce marketplace artifact integrity.** Preserve and validate catalog SHA-256 values; verify downloaded bytes before exposing artifacts to installation. Fail closed on missing, malformed or mismatched digests; use restrictive temporary files and atomic promotion.
- [ ] **Harden remote catalog/artifact URL handling.** Require HTTPS for remote sources; reject unsafe URL forms and private/loopback/link-local/metadata destinations unless explicitly trusted; revalidate redirects, prevent HTTPS downgrade and cross-origin credential forwarding, and cap response size/time.
- [ ] **Make HTTP caller identity host-controlled.** Do not let extension payloads select a caller name to inherit another extension's proxy or pool policy. Test direct, capability and redirect paths.
- [ ] **Harden ZIP extension extraction.** Use private unpredictable extraction directories; reject traversal, symlinks/special files, duplicate paths and malformed names; enforce compressed/uncompressed size, entry-count and compression-ratio limits; test concurrency and cleanup.
- [ ] **Constrain browser CDP.** Bind remote debugging to loopback, prefer an ephemeral port, isolate the browser profile, verify endpoint lifecycle and terminate the complete process tree. Never expose CDP on a network interface.
- [ ] **Treat MCP server definitions as privileged process execution.** Require approval for executable/arguments/environment, restrict executable paths and inherited environment, scope secrets, and apply timeout/resource controls.
- [ ] **Redact sensitive URL and capture data.** Avoid logging full URLs, query values, sensitive path segments or transport exception secrets. Prefer allowlisted structural capture over heuristic redaction; test nested and free-text secret leakage.
- [ ] **Harden release automation.** Pin third-party Actions to verified full commit SHAs, minimize workflow/job permissions, protect publishing, and produce verifiable provenance/attestations.
- [ ] **Validate catalog schema and rollback protection.** Define a strict versioned schema; reject malformed/duplicate entries, invalid digests, unsupported versions and stale/replayed epochs.

## P1 — Serverless Workflow 1.0.0 migration (PR #13)

- [ ] **Restore complete CI evidence on the current PR head.** Run Python 3.13 and 3.14 full suites, Ruff lint/format, dependency/security scans, core build and extension build. Record run/job IDs and outcomes here.
- [ ] **Investigate failures from complete logs.** Fix only reproducible, evidenced issues; do not infer wheel-build failure from a prerequisite check or infer test success from cancellation.
- [ ] **Resolve normative schema and fixture alignment.** Validate workflow/task input and output schemas, listener fields/timeouts, identifiers and examples against the pinned official 1.0.0 schema. Do not weaken the schema to accommodate invalid fixtures.
- [ ] **Complete runtime-expression semantics.** jq strict/loose modes, typed status-400 failures, context-specific roots and variable allow-lists are wired across workflow input, task input, task conditions/definitions, task output/export and workflow output. Variable allow-lists follow the 1.0.0 context table; secure host injection of `$secrets` and `$authorization`, complete descriptor shapes, and normative CTK coverage remain open.
- [ ] **Complete all 12 task kinds and cross-cutting semantics.** Test input/output/export mappings, `if`, `then`, timeout, failure, cancellation and combinations across task kinds.
- [ ] **Complete error and retry semantics.** Implement typed errors, catch filters, `try/finally`, retry matching/backoff and propagation.
- [ ] **Complete durable duration-wait and timeout behavior.** Verify suspension/resumption, timeout cancellation, expiry, malformed checkpoint handling and nested waits. The pinned 1.0.0 schema defines `wait` as a duration; absolute timestamp waits are not part of this target.
- [ ] **Complete fork semantics and recovery.** Branch-local scopes/completed paths and persisted competing-fork winners now resume across restart; still cover complete race/compete/join semantics, branch error policy, concurrency edge cases and CTK scenarios.
- [ ] **Complete asynchronous run lifecycle.** The engine now checkpoints a stable run/task idempotency key before host start, persists the returned process handle, and reconciles process completion after restart. The host contract now includes run-wide cancellation, deadline-based expiry, and orphan cleanup from checkpointed idempotency keys. Host adapters must enforce a maximum process lifetime and implement these operations. Add a concrete host adapter and full CTK coverage.
- [ ] **Implement concrete standard call adapters.** OpenAPI, gRPC, AsyncAPI, A2A and MCP adapters are not supplied merely by defining a standard call port.
- [ ] **Complete event semantics.** Cover delivery guarantees, filters, correlation, read modes, broker reliability, retry/dead-letter behavior, checkpointing and idempotency.
- [ ] **Complete remaining 1.0.0 features.** Include reusable functions, error definitions/filters, authentication, secrets, catalogs and other applicable features.
- [ ] **Build and execute an official CTK adapter.** The pinned CTK contains 21 scenarios across 11 feature files, but its Gherkin step definitions must be implemented by the project. Review its `1.0.0-alpha5` DSL identifiers against the pinned 1.0.0 schema before treating scenarios as normative 1.0.0 tests. External HTTP scenarios need deterministic controlled adapters or an explicitly opt-in integration environment.
- [ ] **Publish a scenario-level conformance report.** Record pass/fail/skip and rationale for every applicable CTK scenario; supplement CTK with acceptance tests for uncovered `listen`, `run` and `wait` behavior. CTK is not a complete specification test suite.
- [ ] **Keep PR #13 draft until all applicable gates and conformance criteria pass.**

### Known implementation status (partial; not conformance claims)

- Recursive executor exists for 12 task kinds: call, do, emit, for, fork, listen, raise, run, set, switch, try and wait.
- Existing work includes task-scope handling, fork concurrency/isolation, event/checkpoint plumbing, host-controlled run/call ports, JSON Schema validation and a public-step projection that excludes structural containers and `set`.
- Task timeout definitions resolve inline and by `use.timeouts` name. Duration parsing now accepts inline duration objects and ISO 8601 expressions, including calendar years and months. Parent deadlines propagate through nested execution and are checked around task execution and during wait/listen loops. Duration waits persist an absolute deadline before sleeping and resume with the remaining duration. Nested wait recovery and malformed/expired checkpoint handling are covered by regression tests; complete timeout semantics remain open. Blocking adapters still need their own interruptible deadlines.
- Expression mode selection and loose-mode fallback are implemented. Expression-context restrictions, `$secrets` isolation, complete `$authorization`/descriptor values, and the normative expression error type/status remain open. Other known gaps include protocol-specific adapters, concrete host implementation and CTK coverage for asynchronous process cancellation/expiry/orphan cleanup, complete fork race/error/join edge cases, retry/error/timeout/authentication/secrets/catalog semantics and full CTK execution.
- Treat these as implementation observations only; require current tests and spec-level evidence before closing any requirement.

## P2 — Reliability, packaging and documentation

- [ ] **Make managed secret-key creation race-safe.** Use exclusive creation with restrictive permissions, fsync and safe existing-key handling; protect concurrent read-modify-write operations.
- [ ] **Make marketplace persistence atomic and concurrency-safe.** Use restrictive atomic writes, locks/recovery and canonical path checks for downloaded artifacts.
- [ ] **Derive wheel metadata from canonical extension manifests.** Remove duplicated dependency mappings or validate generated metadata against each extension's `pyproject.toml`.
- [ ] **Correct README package/build descriptions and repository tree.** Ensure package counts, command comments and paths match actual build output and maintained source.
- [ ] **Synchronize architecture and extension inventories with manifests.** Include all shipped extensions, versions, capabilities, dependencies and documentation entry points; add a consistency check.
- [ ] **Document actual marketplace trust guarantees.** State plainly that public-keyed HMAC is not publisher authentication and document digest enforcement only when it exists in code.
- [ ] **Document secrets lifecycle and threat boundary.** Explain encryption-at-rest limits, managed-key storage, backup/recovery, lock behavior and platform permissions.
- [ ] **Document privileged capabilities.** Explain extension, harness, MCP process and browser-session privileges, approval points, secret exposure and residual risks.
- [ ] **Improve contributor and operations navigation.** Link setup, contribution, security disclosure, supported Python/platform matrix, release policy and backup/restore guidance from top-level docs.
- [ ] **Keep ADRs aligned with implementation.** Do not accept or supersede catalog-signing ADRs until the chosen design ships with migration, release workflow and tests.

## P3 — Repository hygiene and developer experience

- [ ] **Remove generated artifacts from version control.** Review tracked coverage and Sphinx build output; add appropriate ignore rules for generated files, caches, virtual environments and build artifacts.
- [ ] **Add documentation validation.** Check local Markdown links, command examples, manifest references and Sphinx warnings in CI.
- [ ] **Add reproducible release checks.** Build from clean checkouts, record toolchain/dependency versions, inspect wheel metadata/content and publish a machine-readable artifact inventory.
- [ ] **Add regression coverage for security boundaries.** Include forged signatures, artifact tampering, redirect/SSRF, caller spoofing, malicious ZIPs, CDP binding, MCP command approval, secret-store races and log/capture redaction.

---

## Working agreement for this backlog

1. Keep this file as the single current backlog; do not append dated status snapshots.
2. Close an item only when implementation, regression tests and verification evidence exist.
3. For completed items, add a short evidence link (PR, commit, test report or workflow run).
4. Keep transient CI details in the current delivery table; replace stale results rather than accumulating history.
5. If an item is split, link the child tasks and keep the parent open until all acceptance criteria are met.
# BRAVE Repository Engineering TODO

**Last verified:** 2026-12-07  
**Default branch:** `main`  
**Repository:** [MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem)

This is the active repository-level engineering checklist. Completed work is grouped by its implementing pull request so unrelated PRs are not conflated. An item is checked only when the cited PR is merged or, for an open PR, its relevant CI result has been verified. Open PR work is separated from merged work.

## Current status

- **PR #13 — Serverless Workflow 1.0.0 runtime migration:** open, Draft, not merged.
- Latest BRAVE CI run for PR #13 head `5fd0260b1391537e294ec3fb68e95e553c1861e9`: [run 47813679799](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/actions/runs/47813679799) completed successfully. All seven jobs passed: changed-path classification, security scans, Ruff, Python 3.13 tests, distribution builds, Python 3.14 compatibility, and required aggregate result.
- Green CI is not equivalent to full specification conformance. The conformance matrix and PR description still identify outstanding runtime semantics, host adapters, and official CTK execution. Keep PR #13 Draft; do not mark it complete until those gates are satisfied.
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
**Head verified:** `5fd0260b1391537e294ec3fb68e95e553c1861e9`  
**State:** Open · Draft · not merged

### Completed implementation and CI fixes on PR #13
- [x] Replace the legacy workflow SDK dependency with SDK v2 and migrate workflow documents to the pinned 1.0.0 schema.
- [x] Raise the supported Python floor to 3.13 and add Python 3.14 compatibility validation.
- [x] Validate raw YAML against the vendored JSON Schema before SDK model construction; apply YAML 1.2 boolean resolution and reject duplicate keys.
- [x] Add recursive task-tree execution paths for all twelve task kinds.
- [x] Add explicit host ports for events, process execution, and non-HTTP standard call protocols.
- [x] Add jq runtime-variable bindings, core task/workflow input-output-export mappings, JSON Schema 2020-12 validation, workflow outputs, and basic flow directives.
- [x] Add checkpointing and recovery for completed task paths, workflow context/results, partial listen progress, duration-wait deadlines, fork branch state, and persisted competing-fork winners.
- [x] Fix branch task-path scoping, parent deadline propagation, interrupted-test monkeypatch isolation, task timeout fixtures, MCP parallel test dependencies, and Ruff lint/format issues.
- [x] Verify latest CI run [47813679799](https://github.com/MadhbhavikaR/Business-Resilient-Value-Ecosystem/actions/runs/47813679799): all seven jobs succeeded — changed-path classification, dependency/Python security scans, Ruff lint/format, Python 3.13 tests, distribution builds, Python 3.14 compatibility, and required CI result.

### Still TODO — PR #13 merge blockers
The detailed acceptance contract is `docs/architecture/serverless-workflow-1.0.0-conformance.md`. Do not mark this PR complete or ready for review until each applicable item below is implemented and verified.

- [ ] Implement full Serverless Workflow 1.0.0 runtime-expression contexts, modes, and expression semantics.
- [ ] Complete semantics and cross-product coverage for all task kinds: nested/data-flow combinations, try/catch/finally/retry, timeout behavior, cancellation, and failure propagation.
- [ ] Complete normative schema corpus, reusable component/reference validation, semantic constraints, and deterministic validation diagnostics.
- [ ] Implement concrete OpenAPI, gRPC, AsyncAPI, A2A, and MCP protocol adapters; the host StandardCallPort contract alone is not an adapter implementation.
- [ ] Provide a durable event-broker integration and verify checkpoint-before-ack, delivery, retry, and idempotency semantics against it.
- [ ] Complete host-managed `run.await: false` lifecycle: durable process supervision, maximum lifetime, deadline expiry, run-wide cancellation, orphan cleanup, and restart reconciliation.
- [ ] Complete fork race/compete/join semantics for errors, cancellation, and all required edge cases.
- [ ] Implement remaining applicable 1.0.0 features, including reusable functions, error definitions/filters, authentication, secrets, and catalogs.
- [ ] Complete suspend/resume and idempotency guarantees for every suspendable task and side-effecting recovery path.
- [ ] Import and run every applicable official 1.0.0 Conformance Test Kit (CTK) scenario.
- [ ] Add cross-product, deterministic concurrency, persistence/restart, and fuzz/property tests required by the conformance matrix.
- [ ] Publish a generated Serverless Workflow 1.0.0 conformance report in CI.
- [ ] Re-run the full required Python 3.13/3.14 test, security, lint/format, and distribution-build matrix after final conformance changes.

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
