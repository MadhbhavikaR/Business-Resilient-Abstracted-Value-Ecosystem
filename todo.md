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
