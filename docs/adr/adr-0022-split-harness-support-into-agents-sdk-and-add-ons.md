---
title: "ADR-0022: Split harness support into one agents SDK and per-harness add-ons"
status: "Accepted"
date: "2026-11-11"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "agents", "sdk", "extensions", "packaging"]
supersedes: ""
superseded_by: ""
---

# ADR-0022: Split harness support into one agents SDK and per-harness add-ons

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

Agentic workflows call an AI harness for each inference step. The harness can be Copilot, pi, or a future runtime. The workflow must not depend on any harness.

Earlier designs placed harness code in the `brave-workflows` extension and in an `agents` provider extension. Both designs mixed generic workflow control with harness protocol code. `brave-workflows` must not depend on LLM agents or on the agents SDK. The thin `agents` provider must go away.

Other extensions must reach a harness only through a capability. They must not import harness code.

## Decision

1. Create one SDK package, `brave-agents-sdk` (`src/brave_agents_sdk`). It holds the harness contract, the invoke facade, the base extension, the check command, and a generic subprocess adapter.
2. Create one add-on per harness. Each add-on is a normal BRAVE extension. The first two are `brave-harness-copilot` and `harness-pi`. `harness-pi` lives in BRAVE-Extensions.
3. Each add-on subclasses `HarnessExtension`, implements `create_adapter`, and registers the capability `agents.invoke.<harness>`.
4. The SDK defines the invoke interface. Each add-on implements it (Strategy). Event delivery uses Observer: the adapter calls an `on_event` callback.
5. The `brave-workflows` extension calls `agents.invoke.<harness>:invoke` through the capability port. It holds no harness code.
6. No `agents` provider extension exists. The `agents.invoke` capability is not owned by one extension.
7. Only add-ons import `brave_agents_sdk`. The import-boundary tests enforce this rule.
8. Add-ons declare `brave-agents-sdk>=0.1.0,<0.2.0` in `dependencies` in `pyproject.toml`. `brave-core-sdk extension validate` requires every imported distribution to be declared. The SDK is a runtime-owned distribution. The managed venv skips it, so the declaration never installs a package.
9. `brave-agents-sdk` declares `brave-core-sdk>=0.1.0,<0.2.0`. Other SDK wheels declare their core dependency the same way.

## Consequences

- POS-001: `brave-workflows` stays generic. It has no LLM dependency. It can run steps with no agent installed.
- POS-002: A new harness needs one add-on. It does not need a change to `brave-workflows` or to other extensions.
- POS-003: Third parties can write a harness by subclassing `HarnessExtension`.
- POS-004: Add-ons can be installed or removed one by one.
- NEG-001: The SDK is one more distribution to build and version.
- NEG-002: The `HarnessService` facade passes in-process values such as callables. This depends on `ServiceCapabilityPort`.

## Alternatives Considered

- ALT-001: Keep a thin `agents` provider extension that owns `agents.invoke`. Rejected. The provider added no value and created a second owner for one capability.
- ALT-002: Put the harness contract in `brave-workflows`. Rejected. `brave-workflows` must stay generic.
- ALT-003: Put the harness contract in `brave-core-sdk`. Rejected. Core contracts must not carry agent-specific types. Other extensions reach harnesses through a capability and need no contract.
- ALT-004: One package with extras, one extra per harness. Rejected. Extras make the install choice depend on the package and not on the extension. Separate add-on wheels match the extension model.

## Implementation Notes

- SDK source: [src/brave_agents_sdk/](../../src/brave_agents_sdk/). Packaging: [packaging/brave-agents-sdk/](../../packaging/brave-agents-sdk/).
- Architecture page: [agents-sdk.md](../architecture/agents-sdk.md).
- Add-ons: [extensions/brave-harness-copilot/](../../extensions/brave-harness-copilot/). The pi add-on, `harness-pi`, lives in BRAVE-Extensions.
- The Copilot add-on uses ACP (`copilot --acp`). It keeps one session for each TUI session.
- Questions and permissions from any harness go to the TUI popups through `HarnessQuestionBridge`. The old `agents` extension (`agents.confirm`, `agents.schema`) is removed.
- Import rules: [tests/extensions/test_import_boundaries.py](../../tests/extensions/test_import_boundaries.py).
- The runtime-owned set in [managed_venv.py](../../src/brave/core/extensions/managed_venv.py) includes `brave-agents-sdk`.
- Build: `bin/build.sh --target core` builds the SDK wheel. `--target extensions` builds the add-ons.

## References

- [ADR-0020](./adr-0020-adopt-serverless-workflow-as-the-only-workflow-format.md): the workflow format.
- [ADR-0021](./adr-0021-install-harness-runtimes-only-through-consent-gated-helper-scripts.md): the consent rule for harness runtimes.
- [ADR-0017](./adr-0017-keep-brave-core-sdk-as-canonical-contract-surface.md): the core SDK as the canonical contract surface.
