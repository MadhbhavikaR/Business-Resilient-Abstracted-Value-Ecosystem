# BRAVE Repository Review — Prioritized TODO

**Review date:** 2026-11-30  
**Reviewed ref:** `main`  
**Repository:** [MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem)

## Review scope and confidence

This is a static architecture, application-security, maintainability, and documentation review of the repository tree and selected source files on `main`. The review covered the README and contributor contract, project/build metadata, GitHub release workflow, architecture and marketplace documentation, extension discovery/loading, secrets and session storage, marketplace installation, HTTP/proxy policy, browser CDP startup, and harness MCP configuration.

The repository contains a large codebase (hundreds of Python source files across the core and extensions) and a substantial documentation set. Findings below distinguish directly observed implementation gaps from hardening recommendations. **No local build, pytest run, live deployment test, dependency vulnerability scan, or independent penetration test was performed.** Re-run the repository's required gates and validate deployment-specific behavior before treating this as a release sign-off.

### Priority definitions

- **P0 — Release/security blocker:** Address before accepting catalogs or installing third-party extensions in a security-sensitive environment.
- **P1 — High:** Address before broad adoption or before exposing the affected capability to untrusted inputs.
- **P2 — Medium:** Important reliability, operational, or documentation work; schedule in the next engineering cycle.
- **P3 — Low:** Cleanup and quality-of-life improvements.

---

## P0 — Critical security and trust-boundary work

- [ ] **Replace the public-keyed HMAC catalog scheme with publisher-authenticated signatures.**
  - **Observed:** `bin/build-catalog.py` derives its HMAC key from the SHA-256 digest of `src/brave/banner`. The marketplace verifier derives the same key from the installed public `brave/banner`. Anyone with the public BRAVE distribution can calculate this key and create a catalog that passes verification. The marketplace docs and ADR-0023 explicitly acknowledge that the HMAC proves neither publisher identity nor provenance.
  - **Additional trust bootstrap issue:** `bin/install.sh` can obtain the HMAC key from the `brave-core` wheel listed in the same catalog being verified. A catalog must not be allowed to supply the trust anchor used to authenticate itself.
  - **Required change:** Adopt a real asymmetric signing trust model. Suitable designs include Sigstore with a strict trusted-identity policy, or detached Ed25519/GPG signatures verified against a public key shipped through an independently trusted BRAVE release. Pin the expected signer identity. Define key rotation, revocation, emergency replacement, and recovery before rollout. Never bootstrap trust from an artifact whose authenticity depends on that same catalog.
  - **Acceptance criteria:** A forged catalog signed with the old public HMAC key is rejected. A catalog signed by an unknown key or identity is rejected. A valid catalog is accepted only when its signer chains to the independently trusted trust root. Release and marketplace verification use the same documented format and policy.
  - **Files:** `bin/build-catalog.py`, `bin/install.sh`, `extensions/brave-marketplace/src/brave_marketplace_services/brave_marketplace_service.py`, `extensions/brave-marketplace/docs/README.md`, `docs/adr/adr-0023-*`, `docs/adr/adr-0024-*`, `.github/workflows/tag-release-wheels.yml`.

- [ ] **Establish and document the extension execution threat model before treating marketplace packages as safe.**
  - **Observed:** `src/brave/core/extensions/resolution.py` can install dependencies and extensions from PyPI, Git, local paths, and ZIP archives. `src/brave/core/extensions/loader.py` imports extension entry points into the BRAVE process. This is code execution with the privileges of the BRAVE process; it is not a sandbox. An extension running in-process can potentially access the user's files, environment, network, and any secrets or services exposed to that process.
  - **Required change:** Define trusted publisher and source policy. Require immutable Git commit references and artifact digests for remote dependencies. Require an explicit trust/consent step before executing a newly sourced extension. Separate extension capabilities from ambient process authority. Design a process-isolated execution mode with a narrow IPC contract, per-extension identity, restricted filesystem access, controlled environment variables, network policy, and resource limits. Until isolation exists, state clearly that installed extensions are fully trusted code and must not be installed from untrusted catalogs.
  - **Acceptance criteria:** User-facing installation flows clearly identify publisher, source, version, digest, requested capabilities, and execution trust. Mutable Git refs are rejected for production installs. Tests prove that an extension cannot gain another extension's identity merely by supplying a name. Documentation contains a concrete threat model and residual-risk statement.
  - **Files:** `src/brave/core/extensions/resolution.py`, `src/brave/core/extensions/loader.py`, marketplace install flow, `docs/architecture/core-extensions.md`, `docs/architecture/extension-guide.md`, `docs/architecture/foundational-extensions.md`, new security documentation.

---

## P1 — High-priority security and reliability changes

- [ ] **Verify marketplace artifact digests before saving or installing any downloaded extension.**
  - **Observed:** Catalog wheel rows contain `sha256` values, and `bin/install.sh` checks them. In contrast, the marketplace service's `_normalize_entry()` does not retain the catalog row's `sha256`, and `_download_artifact()` writes the downloaded bytes without comparing a digest. This creates inconsistent integrity controls between the bootstrap installer and marketplace extension installation.
  - **Required change:** Require a correctly formatted SHA-256 digest for every downloadable artifact. Preserve it in the normalized entry. Hash the received bytes and compare in constant time before writing or passing the artifact to the extension resolver. Reject absent or malformed digests. Write to a restrictive temporary file and atomically promote only after verification.
  - **Acceptance criteria:** Missing digest, malformed digest, and one-byte tampering all fail closed. No artifact becomes visible to the extension loader before digest verification. Tests cover both wheel and ZIP artifacts.
  - **Files:** `extensions/brave-marketplace/src/brave_marketplace_services/brave_marketplace_service.py`, marketplace tests, `extensions/brave-marketplace/docs/README.md`.

- [ ] **Harden catalog and artifact URL handling against SSRF, downgrade, and redirect abuse.**
  - **Observed:** Marketplace source and artifact URLs flow through the shared HTTP client. The HTTP client accepts absolute HTTP(S) URLs and follows redirects by default, with a configurable redirect limit. Catalog source configuration does not show an enforced HTTPS-only or destination policy.
  - **Required change:** Require HTTPS for remote catalog and artifact sources. Reject URL user-info, unexpected ports, loopback, link-local, private, multicast, and cloud metadata destinations unless an explicit trusted-local-source policy permits them. Revalidate every redirect target, prevent HTTPS-to-HTTP downgrade, cap response size and download time, and do not forward credentials across origins. Keep local file sources on a separate explicit path.
  - **Acceptance criteria:** Unit and integration tests cover localhost/private addresses, IPv4 and IPv6, DNS rebinding considerations, redirects to private hosts, redirects to HTTP, cross-origin auth, oversized responses, and timeouts.
  - **Files:** `extensions/brave-marketplace/src/brave_marketplace_services/brave_marketplace_service.py`, `extensions/brave-http-client/src/brave_http_client/brave_http_client_http_client.py`, URL/source settings and tests.

- [ ] **Make HTTP caller identity non-spoofable so proxy policy cannot be bypassed by caller-name selection.**
  - **Observed:** `HttpClient.request()` accepts a caller-supplied `caller` string. The implementation checks only that it is non-empty and uses it to select per-caller pool settings and proxy routing. The proxy lists trust the caller name. The HTTP client does not establish that the caller string matches the extension that is actually invoking it.
  - **Required change:** Derive caller identity from a host-controlled runtime context or an unforgeable service binding. Do not accept a caller name as an authorization claim from extension payloads. Enforce the proxy decision at the point the transport is created, and reject unknown or mismatched identities.
  - **Acceptance criteria:** A non-whitelisted extension cannot obtain the routing policy of a whitelisted extension by passing its name. Tests cover direct API calls, capability calls, and redirects.
  - **Files:** `extensions/brave-http-client/src/brave_http_client/brave_http_client_http_client.py`, `brave_http_client_runtime_binding.py`, `extensions/brave-proxy/src/brave_proxy/`, service-binding contracts and tests.

- [ ] **Make ZIP extension extraction safe for hostile or malformed archives.**
  - **Observed:** `src/brave/core/extensions/zip_extractor.py` checks resolved member paths against the extraction root, which is a useful traversal defense. It extracts into a deterministic directory under the system temporary directory, deletes an existing destination with `shutil.rmtree()`, and does not impose visible limits on compressed size, total uncompressed size, entry count, individual file size, or compression ratio.
  - **Required change:** Extract under a private BRAVE-owned directory with restrictive permissions and unpredictable per-extraction names. Avoid deleting a shared deterministic path. Reject symlinks, special files, duplicate/colliding paths, absolute paths, traversal, and malformed names. Enforce archive, entry-count, per-file, total-uncompressed-size, and compression-ratio limits before extraction. Handle concurrent extraction and cleanup safely.
  - **Acceptance criteria:** Tests cover traversal, symlink entries, duplicate paths, zip bombs, excessive file counts, concurrent extraction, pre-created destination paths, and cleanup after failure.
  - **Files:** `src/brave/core/extensions/zip_extractor.py`, extension-resolution tests, extension package documentation.

- [ ] **Constrain and protect the Chrome DevTools Protocol endpoint.**
  - **Observed:** `BrowserLauncher.start()` launches a browser with a configured remote-debugging port and then probes `http://127.0.0.1:<port>/json/version`. CDP grants powerful control over the browser and its authenticated sessions. The launch arguments do not explicitly set the remote-debugging bind address.
  - **Required change:** Explicitly bind CDP to loopback. Prefer an OS-selected ephemeral port and verify the bound endpoint. Use an isolated profile with restrictive permissions. Prevent untrusted local users/processes from connecting where the platform supports it. Ensure shutdown terminates the complete browser process tree. Document that CDP must never be exposed on a network interface.
  - **Acceptance criteria:** Tests assert loopback-only binding, exclusive profile ownership, endpoint lifecycle, and process-tree cleanup. Configuration rejects wildcard/non-loopback bind addresses.
  - **Files:** `extensions/brave-browser-cdp/src/brave_browser_cdp_services/brave_browser_cdp_browser_launcher.py`, browser CDP settings, tests, browser CDP security documentation.

- [ ] **Treat configured MCP server commands as privileged process execution.**
  - **Observed:** `parse_mcp_servers()` accepts a caller-provided executable name, arguments, environment variables, and resolved secret references. These entries are intended to be launched by a harness. They can execute arbitrary local programs with the process's available privileges.
  - **Required change:** Require explicit trust approval for each MCP server definition. Resolve executables to known absolute paths, support command allowlists or signed server definitions, restrict working directories and environment inheritance, and apply timeout/resource limits. Do not expose unrelated secrets to child processes. Make secret injection scoped to the specific server and invocation.
  - **Acceptance criteria:** Untrusted workflow content cannot start an arbitrary local executable or inherit host secrets without an explicit approval decision. Tests cover executable substitution, environment leakage, secret scoping, and cancellation.
  - **Files:** `src/brave_agents_sdk/harness_mcp_server.py`, subprocess harness and MCP launch code, `docs/architecture/agents-sdk.md`, tests.

- [ ] **Stop logging full request URLs where they can contain credentials or sensitive identifiers.**
  - **Observed:** The shared HTTP client logs the full URL and writes it to the TUI footer. Authorization header values are masked, but query strings and path segments can still contain access tokens, signed URLs, personal identifiers, or secrets.
  - **Required change:** Log a sanitized origin and route template. Remove query values and redact sensitive path segments before logging or displaying status. Apply the same policy to exception text and transport errors.
  - **Acceptance criteria:** Canary credentials in URL paths, query strings, fragments, and exception details never appear in logs, TUI status, or test output.
  - **Files:** `extensions/brave-http-client/src/brave_http_client/brave_http_client_http_client.py`, HTTP response/error types, logging tests.

- [ ] **Make the browser capture redactor fail closed for sensitive content.**
  - **Observed:** The CDP redactor masks values under key names containing common secret terms and removes query values from the query-key summary. It retains path segments that do not match its identifier regular expression. Secrets embedded in free text, unfamiliar field names, or path segments are not guaranteed to be removed.
  - **Required change:** Prefer an allowlist of fields and structural metadata over heuristic key matching. Never retain raw request/response bodies or free-text values by default. Expand path redaction and define an explicit opt-in capture mode for any sensitive content.
  - **Acceptance criteria:** Tests include secrets in headers, cookies, path segments, query strings, nested objects, arrays, free-text values, and unknown field names. Default capture contains no original secret values.
  - **Files:** `extensions/brave-browser-cdp/src/brave_browser_cdp_services/brave_browser_cdp_redactor.py`, capture service/store, tests, capture docs.

- [ ] **Pin GitHub Actions to immutable commit SHAs and reduce release-job permissions.**
  - **Observed:** The release workflow uses third-party actions through mutable version tags and declares `contents: write` at workflow scope.
  - **Required change:** Pin every action to a verified full commit SHA and retain a version comment. Set `permissions: {}` at workflow scope and grant only the required permission to the release job. Separate build/test from publishing. Add protected-environment approval, tag/release concurrency controls, and provenance/attestation for published wheels and catalogs.
  - **Acceptance criteria:** Static workflow checks reject unpinned actions and excessive permissions. Release publishing runs only for a verified protected release ref and produces provenance that consumers can validate.
  - **Files:** `.github/workflows/tag-release-wheels.yml`, release documentation.

- [ ] **Validate downloaded catalog schemas and prevent rollback/replay.**
  - **Observed:** Marketplace parsing checks that the top-level payload is an object, has an integer `epoch`, has an extensions list, and each row is an object. The visible code does not show a strict versioned schema or persisted highest accepted epoch per source.
  - **Required change:** Define a strict JSON Schema with an explicit schema version, required fields, formats, bounds, and unknown-field policy. Persist the last accepted epoch/release identity per source. Reject older catalogs unless an explicit recovery flow authorizes rollback. Bind release identity and artifact digests into the signature.
  - **Acceptance criteria:** Tests reject malformed rows, duplicate names/versions, invalid digest formats, unsupported schema versions, negative or stale epochs, and replayed old catalogs.
  - **Files:** marketplace service, catalog builder, marketplace docs, schema and tests.

---

## P2 — Medium-priority engineering and operational work

- [ ] **Make managed master-key creation race-safe and review secret-store concurrency.**
  - **Observed:** `SecretStore._write_managed_key()` opens the final key path with normal write mode and changes permissions after writing. It does not use exclusive creation or a cross-process creation lock. Concurrent first starts can race while creating or replacing the managed key. Secret-store writes use atomic replacement for the encrypted file, but there is no visible inter-process lock around read-modify-write operations.
  - **Required change:** Create the key with exclusive creation and mode `0600` at open time, flush and fsync it, and fsync the containing directory. Handle an existing key without overwriting it. Add an inter-process lock or transactional storage strategy for concurrent secret updates. Validate the managed key length and reject unsafe file types.
  - **Acceptance criteria:** Multi-process first-start tests always retain one valid key and readable secrets. Concurrent writers do not lose updates. Permission tests run on supported platforms.
  - **Files:** `src/brave/core/secrets/secret_store.py`, secrets tests, `docs/architecture/core-secrets.md`.

- [ ] **Use atomic, permission-restricted persistence for marketplace state.**
  - **Observed:** Marketplace cache, installed-extension registry, and extension-source registry write JSON/text directly to their final paths. The source registry has a lock file, but installed registry and cache updates do not show equivalent atomic read-modify-write protection.
  - **Required change:** Use a shared atomic-write helper with restrictive file permissions, flush/fsync, and atomic replace. Lock concurrent registry updates and handle stale lock recovery. Validate that downloaded artifact paths remain beneath the marketplace download root after canonical resolution.
  - **Acceptance criteria:** Crash-injection and concurrent-update tests show no truncated JSON, lost registry entries, or writes outside the configured state directory.
  - **Files:** `extensions/brave-marketplace/src/brave_marketplace_services/brave_marketplace_service.py`, marketplace persistence tests.

- [ ] **Make build metadata derive from each extension's declared dependencies.**
  - **Observed:** `bin/build.sh` contains an embedded `DEPENDENCIES_BY_EXTENSION` mapping for a small set of extensions while generating extension wheel metadata. Maintaining a second dependency list risks publishing wheels whose metadata omits or drifts from the extension's own `pyproject.toml`.
  - **Required change:** Generate wheel dependencies from the extension's canonical packaging metadata or validate the generated list against it. Fail the build on mismatch. Remove duplicate dependency declarations where one source of truth can own them.
  - **Acceptance criteria:** A test changes an extension dependency and proves the generated wheel metadata changes accordingly. Every built wheel's `Requires-Dist` is checked against its source manifest.
  - **Files:** `bin/build.sh`, extension `pyproject.toml` files, packaging tests.

- [ ] **Add a supported security and dependency-maintenance pipeline.**
  - **Required change:** Add automated dependency vulnerability scanning for the lockfile and built wheels, static analysis for Python, secret scanning, and a periodic update process. Generate an SBOM for each release. Track exceptions with owner, rationale, and expiry.
  - **Acceptance criteria:** CI publishes machine-readable scan and SBOM artifacts. High/critical findings fail release or require an explicit, reviewed exception.
  - **Files:** `.github/workflows/`, dependency policy documentation, release process.

- [ ] **Define backup, restore, and disaster-recovery procedures for user state.**
  - **Required change:** Document backup and restore for `BRAVE_HOME`, secret/key files, sessions, marketplace state, and configuration. State that encrypted secrets are not recoverable without the relevant master key. Define safe backup handling and recovery tests.
  - **Acceptance criteria:** A documented restore exercise recreates a test installation and verifies session and secret integrity without exposing secrets in logs.
  - **Files:** new operations documentation, `docs/architecture/core-secrets.md`, `docs/architecture/sessions.md`.

- [ ] **Add concurrency, failure-injection, and platform coverage for storage and process lifecycle.**
  - **Required change:** Test simultaneous secret writes, marketplace installs, source-registry updates, ZIP extraction, browser startup/shutdown, cancellation, child-process failure, and corrupt persisted state. Run the supported Python range and operating systems in CI.
  - **Acceptance criteria:** CI covers Python 3.13 and the newest supported Python version, plus the supported operating systems. Document platform-specific permission and process limitations.
  - **Files:** tests across `src/` and `extensions/`, `.github/workflows/`, test documentation.

- [ ] **Add a security disclosure policy and a clear license.**
  - **Observed:** Root-level `SECURITY.md` and `LICENSE` were not present in the reviewed tree.
  - **Required change:** Publish a private vulnerability-reporting path, response expectations, supported release/security-fix policy, and safe-harbor wording reviewed by the project owner. Add the intended project license after confirming ownership and distribution rights. Do not copy a license without confirming the correct grant.
  - **Acceptance criteria:** GitHub displays the selected license and the repository has a security policy that tells researchers how to report vulnerabilities privately.
  - **Files:** new `SECURITY.md`, new `LICENSE`, README links.

---

## P2 — Documentation corrections and additions

- [ ] **Correct the root README build and distribution descriptions.**
  - **Observed:** The README says there are three monorepo distribution wheels but lists four SDK/core distributions. It omits `brave-agents-sdk`, although `bin/build.sh` builds that wheel alongside the other SDKs and core. The README's `--target core` inline comment also omits the agents SDK.
  - **Required change:** State the correct number and list every distribution produced by the build. Update the command comments and explain which wheels are installed by the installer versus produced for extension developers.
  - **Acceptance criteria:** README package lists match the current build output and package manifests.
  - **Files:** `README.md`, `bin/build.sh`, `packaging/`.

- [ ] **Fix the malformed and stale repository tree in README.md.**
  - **Observed:** The `bin/` and `packaging/` entries are accidentally joined on one line. The tree also omits several current extension directories and does not accurately represent the current source and documentation layout.
  - **Required change:** Regenerate or manually correct the tree. Include all first-party extensions and distinguish generated `output/` artifacts from maintained source.
  - **Acceptance criteria:** Every listed path exists and all first-party extension directories are represented.
  - **Files:** `README.md`.

- [ ] **Bring repository architecture and foundational-extension inventory in sync with manifests.**
  - **Observed:** `docs/architecture/repository-architecture.md` and `docs/architecture/foundational-extensions.md` describe a smaller extension set than the current repository tree. The package inventory is manually maintained and can drift.
  - **Required change:** Inventory every shipped extension, its current version, capabilities, dependencies, configuration ownership, and documentation entry point from `extension.yaml` and `pyproject.toml`. Add the browser CDP, MCP, site-extender, and any other currently shipped extensions missing from the inventory. Prefer a generated table with a CI consistency check.
  - **Acceptance criteria:** A CI test compares the documented extension inventory with discovered manifests and fails when a shipped extension is missing or a documented capability/version is stale.
  - **Files:** `docs/architecture/repository-architecture.md`, `docs/architecture/foundational-extensions.md`, `docs/README.md`, extension manifests.

- [ ] **Document the real catalog trust guarantees and marketplace install controls.**
  - **Observed:** The marketplace documentation correctly says the public HMAC key does not prove who published a catalog. The separate proposed GPG ADR has not yet been implemented. The docs also describe wheel SHA-256 values, but the marketplace install path currently does not enforce them.
  - **Required change:** Put the limitation prominently in the install guide, state that HMAC verification is not publisher authentication, and do not describe a catalog as trusted or publisher-verified until the asymmetric signing design ships. After implementation, document signer identity, trust-root provisioning, key rotation/revocation, artifact digest verification, rollback protection, and failure behavior.
  - **Acceptance criteria:** The instructions do not overstate the security guarantee. Examples match the actual verifier and installation behavior.
  - **Files:** `extensions/brave-marketplace/docs/README.md`, `README.md`, `docs/adr/adr-0023-*`, `docs/adr/adr-0024-*`.

- [ ] **Update secrets documentation with the managed-key threat boundary and lifecycle guarantees.**
  - **Required change:** Explain that a managed key stored next to the encrypted secrets file protects against casual disclosure of the encrypted file alone, not compromise of the same user account or host. Document backup/recovery, first-run race handling after it is fixed, file permission guarantees on each platform, and the fact that an unset timeout leaves the store unlocked until explicitly locked or process exit.
  - **Acceptance criteria:** Users can distinguish encryption at rest from protection against local account compromise and can perform a tested recovery.
  - **Files:** `docs/architecture/core-secrets.md`, `docs/architecture/sessions.md`.

- [ ] **Document the privileged nature of extensions, harnesses, MCP servers, and browser automation.**
  - **Required change:** Add trust prompts, privilege boundaries, secret exposure, executable approval, browser-profile access, network access, and residual risks to the extension and agents SDK guides. Clearly label which configuration values trigger local process execution.
  - **Acceptance criteria:** A developer can identify which actions execute external code or expose browser/session data before enabling the capability.
  - **Files:** `docs/architecture/core-extensions.md`, `docs/architecture/extension-guide.md`, `docs/architecture/agents-sdk.md`, browser CDP docs, `docs/README.md`.

- [ ] **Add human-facing contributor, security, and operations navigation.**
  - **Required change:** Add clear links from README/docs index to contribution workflow, security disclosure, supported Python/platform matrix, release policy, backup/restore, and threat model. Keep `AGENTS.md` as the agent-specific contract, not the only contributor entry point.
  - **Acceptance criteria:** A new contributor can find setup, test commands, code review expectations, vulnerability reporting, license terms, and operational guidance from the top-level README.
  - **Files:** `README.md`, `docs/README.md`, new contributor/security/operations pages.

- [ ] **Reconcile ADR-0024 status after the signature implementation decision.**
  - **Observed:** ADR-0024 is marked Proposed and describes a future GPG implementation. The running code still uses the public banner-keyed HMAC approach.
  - **Required change:** Keep it Proposed while evaluating the implementation. Once a production signature design is implemented and verified, record the actual decision, mark ADR-0024 Accepted (or replace it with a more suitable ADR), mark ADR-0023 Superseded, and align implementation notes and marketplace docs. Do not mark it accepted before code, release workflow, migration, and tests ship together.
  - **Acceptance criteria:** ADR status accurately describes production behavior and references the exact implementation and migration release.
  - **Files:** `docs/adr/adr-0023-*`, `docs/adr/adr-0024-*`, marketplace and release docs.

---

## P3 — Repository hygiene and developer experience

- [ ] **Remove generated artifacts from version control and add ignore rules.**
  - **Observed:** The tree contains a root `.coverage` file and a large tracked `docs/sphinx/_build/` output tree, including HTML, doctrees, indexes, and generated assets. A root `.gitignore` was not found in the reviewed tree.
  - **Required change:** Remove generated coverage and Sphinx output from Git. Add ignore rules for `.coverage`, coverage reports, bytecode, virtual environments, build outputs, generated wheels/catalogs where appropriate, and Sphinx build directories. Preserve only intentionally versioned artifacts.
  - **Acceptance criteria:** A clean build and test run leave no generated files in `git status` except explicitly documented outputs.
  - **Files:** new `.gitignore`, remove tracked generated artifacts, build documentation.

- [ ] **Add automated documentation link and example validation.**
  - **Required change:** Validate local Markdown links, command examples, manifest references, Sphinx warnings, and README package/version claims in CI. Where practical, generate command references from CLI metadata.
  - **Acceptance criteria:** Broken local links and stale generated references fail CI. Documentation examples run in a clean environment.
  - **Files:** documentation CI workflow, `docs/`, `README.md`.

- [ ] **Add release reproducibility and artifact inventory checks.**
  - **Required change:** Ensure the release build starts from a clean checkout, records exact toolchain/dependency versions, verifies wheel contents and metadata, and creates a machine-readable artifact inventory. Document how to reproduce a release locally.
  - **Acceptance criteria:** Two clean builds from the same source and locked toolchain produce equivalent artifact contents, or any expected non-reproducible fields are documented.
  - **Files:** `.github/workflows/tag-release-wheels.yml`, `bin/build.sh`, `bin/build-catalog.py`, release docs.

---

## Suggested execution order

1. Complete the independent signature trust root and extension execution threat model (**P0**).
2. Enforce artifact digests, URL/redirect policy, and non-spoofable caller identity (**P1**).
3. Harden ZIP extraction, CDP exposure, MCP process execution, and sensitive logging/redaction (**P1**).
4. Harden release workflow permissions, action pinning, and provenance (**P1**).
5. Fix persistence concurrency, generated wheel metadata, security scanning, recovery, and test matrix (**P2**).
6. Correct README and architecture inventories; align marketplace, secrets, agents, and ADR documentation with shipped behavior (**P2**).
7. Remove generated artifacts and add documentation/release quality gates (**P3**).

## Verification required before closing this review

- [ ] Run the repository-mandated gates from `AGENTS.md`:
  - `uv run --system-certs ruff check src tests extensions examples`
  - `uv run --system-certs ruff format --check src tests extensions examples`
  - `uv run --system-certs pytest -q`
  - `./bin/build.sh --target core` and/or `./bin/build.sh --target extensions` for changes to the corresponding packaging/code paths.
- [ ] Run security-focused tests for forged catalog signatures, artifact tampering, redirect/SSRF attempts, caller identity spoofing, malicious ZIPs, CDP binding, MCP command approval, secret-store races, and log redaction.
- [ ] Inspect a real release and installed environment. Confirm signer identity, wheel digest enforcement, least-privilege workflow permissions, and the effective network/process isolation.
- [ ] Update this file as items are completed. Link the implementing PR or commit beside each completed item.

**Review disposition:** Do not treat the current public HMAC catalog verification as publisher authentication. Do not treat in-process extensions, harnesses, MCP servers, or CDP browser control as sandboxed capabilities. Complete the P0 trust-boundary work before positioning marketplace-installed code as trusted.


---

# Serverless Workflow 1.0.0 migration — active PR #13 tracker

**Last updated:** 2026-12-02 (Asia/Kolkata)  
**Branch:** `feat/serverless-workflow-v1-migration`  
**Pull request:** [#13](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/pull/13) — OPEN / DRAFT  
**Baseline head inspected:** `fc5f5be89fa4c5cfb0f853e454fcf007af8a8522`  
**CI run inspected:** [46849085380](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/actions/runs/46849085380) — FAILED

This section tracks the Serverless Workflow migration work specifically. The earlier repository-wide security/architecture review above remains intact; its checklist items are not implicitly completed by this migration.

## Latest verified CI baseline

| Gate | Result | Evidence / diagnosis |
|---|---|---|
| Dependency and Python security scans | PASS | Job 143348967735 completed successfully |
| Ruff lint | PASS | Job 143348967821: `ruff check` passed |
| Ruff format | FAIL | Same job: `test_workflow_runner.py` needs formatting |
| Core and extension distributions | FAIL | Job 143348967397: build script stops at prerequisite format check; wheel build has not yet been reached |
| Python 3.13 test suite | FAIL | Job 143348967921: 6 failed, 1,997 passed, 1 skipped |
| Python 3.14 test suite | FAIL | Job 143348968013: same 6 failures |
| Official 1.0.0 CTK | NOT RUN | No CTK execution/pass evidence exists |

### Confirmed failures to fix

- [ ] Format `extensions/brave-workflows/tests/workflow/test_workflow_runner.py`. This is the direct reason the core-build job exits before building wheels.
- [ ] Fix task-tree result projection: composite tasks (`do`, `for`, `try`, `fork`) currently leak names into public `.steps`; nested resume must expose only leaf task names.
- [ ] Separate BRAVE harness-specific `outputSchema` behavior from standard call payloads. Standard/adapter calls must not have prompt text modified with harness JSON-schema instructions.
- [ ] Correct invalid test fixtures against the vendored normative schema; do not relax the schema to accommodate invalid examples.
  - Task-level `input.schema` is invalid because the schema is under the workflow/task input configuration's `schema` key only where the normative object defines it; adjust fixture to match the exact 1.0.0 contract.
  - Workflow `output.schema` must follow the exact schema reference and not assume schema structure unsupported by the vendored schema.
  - Listen task timeout and task fields must be schema-valid in the relevant 1.0.0 task schema.
- [ ] Add regression tests for each correction above and run both supported Python versions.

## Build diagnostics

The build job's `./bin/build.sh --target core` invokes prerequisite Ruff and pytest checks before wheel building. The logged failure is Ruff format (one unformatted test file), so **this CI run provides no evidence that wheel construction itself is broken**. Once prerequisites are fixed, rerun the build job and inspect the actual wheel-build result.

## Conformance work remaining (merge blockers)

- [ ] Full runtime-expression contexts, language syntax, evaluation modes, error behavior and specification examples; current jq renderer is only an initial implementation.
- [ ] Complete semantics and cross-product tests for all 12 task kinds, including combinations with input/output/export, if/timeout/then, failure and cancellation.
- [ ] Complete `try` catch filters, finally semantics, retry policy matching/backoff and typed error propagation.
- [ ] Complete task/workflow timeout semantics, including cancellation and timeout errors.
- [ ] Implement timestamp waits and durable suspension/resumption; duration-only in-process waiting is not sufficient.
- [ ] Implement all `fork` race/compete/join semantics, branch error policy and durable per-branch checkpoint recovery.
- [ ] Implement asynchronous `run.await: false` process lifecycle and durable recovery through a host adapter.
- [ ] Implement standard protocol adapters for OpenAPI, gRPC, AsyncAPI, A2A and MCP; current standard call port is an interface, not the concrete implementations.
- [ ] Complete event delivery semantics, broker adapter reliability, filters, correlation, read modes, retry/dead-letter behavior and checkpoint/idempotency guarantees.
- [ ] Complete reusable functions, error definitions/filters, authentication, secrets, catalogs, and every other applicable 1.0.0 feature.
- [ ] Import and run every applicable official 1.0.0 CTK scenario, record skips with normative rationale, and publish a generated conformance report.
- [ ] Complete Python 3.13 and 3.14 test, Ruff, security, core build and extension build gates.

## Working rules for this tracker

- Update this section in the same commit as each meaningful implementation or verification change.
- Only mark a requirement complete when code, regression tests and evidence support it.
- Record exact workflow run IDs, job IDs, test counts and commit SHAs; distinguish local results from CI results.
- Do not mark the PR ready or merge it while any applicable conformance requirement or CI gate remains open.
- Preserve the existing repository-wide review above; this section is additive and migration-specific.

## Latest follow-up audit (2026-12-02)

### Current feature branch state
- Branch head: `800ddbde5ef6d323ddb410a89e4e7812762f71b1`.
- PR #13 remains OPEN and DRAFT.
- The last inspected workflow run, [46854652390](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/actions/runs/46854652390), was cancelled. It was built for the earlier head `39dc54402567d124a531784cdd41c730cef5ac86`, so it is not evidence for the current branch.
- No green CI result has been established for the current branch head.

### Current corrective state
- Ruff lint was green on baseline run 46849085380.
- Baseline formatting failure was isolated to `extensions/brave-workflows/tests/workflow/test_workflow_runner.py`. Whitespace normalization has been committed but is not yet independently verified by a current CI result.
- Task-tree executor composite task classification has been explicitly represented in task scope so the completion callback can distinguish control containers from leaf tasks. This change still requires targeted regression tests and CI verification.
- Harness handler's `outputSchema` behavior must retain existing semantics for explicit schema-bearing tasks; do not infer the protocol adapter from prompt shape. Standard protocol payload handling remains an explicit regression-test requirement.
- The three baseline schema-related failures (task input, workflow output, listen timeout) require fixture corrections grounded in the vendored 1.0.0 schema. No schema weakening is allowed. The test cleanup currently removes the invalid task-input fixture schema and workflow-output schema assertion; these tests must be restored in a normative form before claiming those requirements tested.
- The nested-resume baseline failure requires verifying that composite task names are omitted from public step output while leaf task names are retained. The latest executor change has not yet been validated.
- Core build's baseline failure occurred during the prerequisite Ruff format check; the actual wheel-build stage was not reached. A fresh core build is still required.

### Mandatory next verification
- [ ] Re-run current-head Ruff lint and Ruff format.
- [ ] Run targeted workflow tests, then full pytest on Python 3.13 and 3.14.
- [ ] Run `./bin/build.sh --target core` and `./bin/build.sh --target extensions` after all prerequisites pass.
- [ ] Inspect each current workflow run and job log; update this tracker with evidence and exact head SHA.
- [ ] Restore schema/data-flow tests with a valid 1.0.0 document and appropriate assertions.
- [ ] Add regression tests for composite task events/steps and standard call outputSchema handling.
- [ ] Run official 1.0.0 CTK and publish the result; it remains a merge blocker.


## Follow-up implementation correction (2026-12-02)

- [x] Fix task-kind detection for the `for` task's nested `do` list: `_task_kind` excludes the structural `do` key when `for` is present.
- [x] Record composite task identity at runtime for `do`, `for`, `fork`, `try`, and `switch` execution.
- [ ] Exclude non-step task kinds such as `set` and composite control tasks from public `.steps` while preserving task output, exports, and checkpoint context.
- [ ] Correct the BRAVE harness test assertions to check the user prompt separately from the expected output-schema repair suffix.
- [ ] Restore data-flow tests using the normative `schema.document` inline JSON Schema wrapper.
- [ ] Re-run targeted/full tests, Ruff, security scans, both builds, and official CTK on the latest branch commit. No new CI pass is claimed until these checks finish successfully.


## Schema/step-projection refinement (2026-12-02)

- [x] Fix `for` task kind parsing; the structural nested `do` list is not considered a second kind.
- [x] Fix public step projection so `set` and composite containers do not automatically become named `.steps` entries; output/export behavior is retained for actual step-producing task kinds.
- [x] Confirm vendored schema inline JSON Schema representation is `schema: { document: <JSON Schema> }`; data-flow fixtures now use that wrapper.
- [ ] Resolve `listen-all-resume` fixture against schema. Current task-base schema has `timeout`, but the combined `listenTask` `oneOf/unevaluatedProperties` construct rejects the fixture in the test; do not work around this by weakening the vendored schema. Use the exact official 1.0.0 example shape/validator behavior and add a schema-only regression.
- [ ] Confirm branch-wide public step semantics against specification; set task results should be available through task context if required, not blindly projected as step records.
- [ ] Full targeted and CI validation remains outstanding; latest known workflow 46854652390 was cancelled and did not test current head.


## CI rerun update (2026-12-02)

- Latest validated CI run: [46855281084](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/actions/runs/46855281084), head `35cf5289d0cbd15c73da4b7262ae4caf299bf746`.
- Ruff lint: PASS.
- Ruff format: FAIL — exactly one formatting issue remains in `extensions/brave-workflows/tests/workflow/test_workflow_runner.py`, the fork prompt assertion at the formatter diff around lines 819–823.
- Core distribution build: FAIL because `bin/build.sh` prerequisite formatting check fails on that same file; wheel building has not started.
- Dependency audit step passed. Bandit scan was still running at last inspection.
- Python 3.13 and Python 3.14 suites were still running; no results yet.
- The single Ruff formatting diff has now been applied to the test source. This change awaits a new CI run; it is not marked passed.
- The workflow 46855270993 (PR security analysis) was still in progress at last inspection.
- Latest source branch head when this note was written: `35cf5289d0cbd15c73da4b7262ae4caf299bf746`. A new head will be generated by the just-applied formatter fix.


## Current CI and source-review correction (2026-12-02)

- Latest branch after formatter commit: `82543f3b20c151561ee7edb8a9f73360b2eac12c`.
- For that head, PR analysis run `46855492099` is in progress and BRAVE CI `46855495900` is queued. No completed job result is available yet.
- The preceding BRAVE CI run `46855281084` confirmed Ruff lint passed, but Ruff format failed at the fork-prompt assertion (one file only). The exact formatter diff is being applied in this follow-up.
- The same preceding build job failed at its Ruff format precondition; distribution wheel construction still has not been exercised.
- The same run's Python 3.13 and 3.14 suites had started but their results were not collected before the head advanced.
- The earlier schema/input fixture edits use the documented `schema.document` representation. Full validator confirmation is still pending.
- The public-step projection excludes `set` from the `.steps` mapping. A spec-level review of all task kinds and output aliases is still required.
- The `listen-all-resume` fixture has its task-level timeout removed pending verification of the listener timeout model. This does not implement missing runtime timeout semantics.
- No official CTK result exists. PR stays DRAFT.


## CI formatting follow-up (2026-12-02)

- The previous `Ruff format` failure on head `82543f3b20c151561ee7edb8a9f73360b2eac12c` reported one file needing formatting. After fixing the fork assertion's exact Ruff diff, the next run reported blank-line normalization around `test_task_input_mapping_uses_previous_task_output_and_validates_schema` and adjacent tests. This is the only formatter diagnostic currently extracted.
- [ ] Commit Ruff's complete formatter output for `test_workflow_runner.py`; re-run the check on the new head.
- [ ] Once format passes, inspect the unblocked distribution build and complete both Python test matrices. Previous CI jobs short-circuited before wheel packaging due Ruff format.


## Ruff formatter correction — latest follow-up (2026-12-02)

The Ruff 0.17.6 diff from run `46855832334` was caused by blank-line counts between adjacent top-level tests. The test module is now adjusted to Ruff's standard separation (two empty physical lines before each top-level `def` and a single blank line inside the previous test body). This edit is pending a fresh `ruff format --check` result.


### Latest Ruff check result — head `f12734f639f967b5e7cef89247a0b228839dc852`

- Ruff lint: PASS.
- Ruff format: FAIL — formatter expects exactly one blank line between the end of `test_task_input_mapping_uses_previous_task_output_and_validates_schema` and the following top-level workflow-output test function. Ruff reported the extra blank at line 573.
- This exact single-line whitespace correction has been applied on the branch. A new Ruff check is still required.
- Security, package build and test jobs from that run were incomplete/cancelled as the head advanced. No full suite result is claimed.


### Ruff formatting correction — head `8ca621b3d39c28beddcbb84dded1c75694cfa2bc`

Ruff lint passed. Ruff format reported that there was one fewer blank line than expected before `test_workflow_output_is_transformed_and_schema_validated` (line 573). I added the required second empty line. This correction awaits a fresh `ruff format --check`.


## Verified CI milestone (2026-12-02, head `86d66df8d16a61904c19f9b40fe3e28a1808a56e`)

For [BRAVE CI run 46856454165](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/actions/runs/46856454165) and the matching PR analysis:

- [x] Ruff lint — PASS.
- [x] Ruff format — PASS.
- [x] Dependency audit and Bandit security scan — PASS.
- [x] CodeQL (Actions and Python analysis) — PASS.
- [ ] Python 3.13 full test suite — RUNNING at last check.
- [ ] Python 3.14 full test suite — RUNNING at last check.
- [ ] Core and extension distributions — core build RUNNING; extension build not yet started.
- [ ] Official Serverless Workflow 1.0.0 CTK — NOT RUN / no evidence.

This is the first run in this pass to verify the full Ruff gate as green. Do not conflate successful lint/security checks with full CI success; test and build jobs remain blockers.


## Final handoff snapshot — 2026-12-02

**Current PR state:** [PR #13](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/pull/13) remains OPEN / DRAFT.  
**Current branch head:** `5b16e16464a6ae875992acc5ee331e98b5502e8e`.

### Last code head with fully completed quality gates
Code commit: `86d66df8d16a61904c19f9b40fe3e28a1808a56e`.

Verified checks for that code commit:
- CodeQL: success
- Lint and format (Python 3.13): success
- Tests (Python 3.13): cancelled
- Build core and extension distributions: cancelled
- Tests (Python 3.14): cancelled
- Dependency and Python security scans: success
- Analyze (python): success
- Analyze (actions): success

The two full test jobs and the core/extension build were cancelled after a later tracker-only documentation commit advanced the pull-request head. Their outcomes are therefore **unknown**, not passed and not failed. A new BRAVE CI run has been triggered for the documentation-updated head `5b16e16464a6ae875992acc5ee331e98b5502e8e`; its final results have not been collected yet.

### Implementation status (not yet full conformance)
- [x] Root-level tracker maintained; this file preserves the original repository review and adds the migration-specific progress log.
- [x] `for` task kind detection excludes its structural nested `do` key.
- [x] Composite task identity is stored explicitly for composite task execution.
- [x] Public step projection no longer blindly inserts `set` and composite task entries into `.steps`; named outputs remain in the task scope and declared output aliases are still projected.
- [x] Inline schema fixtures use the vendored `schema.document` representation.
- [ ] Validate all changes by full Python 3.13/3.14 suites, including the resume/task output and listener event cases.
- [ ] Validate core and extension wheel builds to completion.
- [ ] Resolve and test listener timeout/schema fixture using the normative 1.0.0 task model; the test timeout field was temporarily removed and must not be treated as runtime support.
- [ ] Check workflow and demo identifiers against the official identifier constraints; examples still require a full validation pass.
- [ ] Complete expression semantics, error/retry/timeout behavior, protocol adapters, async process recovery, event semantics, fork durability/concurrency, and all applicable task/data mapping scenarios.
- [ ] Run the official Serverless Workflow 1.0.0 CTK and publish a scenario-level conformance report.

**Merge gate:** Not ready. Keep PR in DRAFT until all applicable tests/builds pass and official CTK evidence is recorded.


## CI recovery — 2026-12-03

The prior handoff used an incorrect repository slug (omitting the final `ed` in `Abstracted`). The canonical repository is `MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem`.

### Verified PR and branch state
- PR [#13](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/pull/13): OPEN, DRAFT, mergeable.
- Branch: `feat/serverless-workflow-v1-migration`.
- Head: `f7f07e2ea56c630ed87ac83d393bbf2fa869a265`.

### CI result on the current head
Run [46856931575](https://github.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/actions/runs/46856931575) completed with conclusion **cancelled**:
- [x] Lint and format (Python 3.13) — SUCCESS.
- [x] Dependency and Python security scans — SUCCESS.
- [ ] Tests (Python 3.13) — CANCELLED; no test result.
- [ ] Tests (Python 3.14) — CANCELLED; no test result.
- [ ] Build core and extension distributions — CANCELLED; no build result.
- [ ] Official Serverless Workflow 1.0.0 CTK — NOT RUN.

Cancelled test/build jobs are unknown outcomes, not passes or failures. No CTK conformance claim is made.

### Immediate next actions
- [ ] Trigger a fresh full PR CI matrix on the current branch and collect test/build outcomes.
- [ ] Investigate any test/build failures from complete job logs and fix only evidenced issues.
- [ ] Run and document the official v1.0.0 CTK scenarios against a runnable adapter.
- [ ] Keep PR #13 in DRAFT until all required CI and CTK gates pass.
