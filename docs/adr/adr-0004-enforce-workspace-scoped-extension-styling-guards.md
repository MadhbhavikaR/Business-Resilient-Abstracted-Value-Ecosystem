---
title: "ADR-0004: Enforce workspace-scoped extension styling guards"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "tui", "styling"]
supersedes: ""
superseded_by: ""
---

# ADR-0004: Enforce workspace-scoped extension styling guards

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE TUI hosts multiple extensions in one shell. Unrestricted extension CSS risks accidental or malicious modification of shell-owned controls (header/footer/command lane/workspace container). The runtime already exposes a style contract and validates selectors before loading extension `.tcss` files.

To preserve shell integrity while still allowing extension theming, this guardrail must be explicit as an accepted decision.

## Decision

Adopt runtime-enforced extension stylesheet constraints:

- styles load only from extension resource paths matching `resources/**/*.tcss`,
- loaded extension styles are scoped to the workspace widget (`WorkspaceWidget`),
- selectors must use extension-prefixed id/class tokens (`<extension-name>-...`),
- selectors targeting shell-restricted tokens are rejected.

Rejected stylesheets must not be loaded; violations are logged and surfaced as runtime warnings.

## Consequences

### Positive

- **POS-001**: Shell-owned UI regions are protected from extension-level CSS collisions.
- **POS-002**: Prefix rules create predictable namespace isolation across extensions.
- **POS-003**: Runtime notifications/logging make style-policy violations observable and actionable.

### Negative

- **NEG-001**: Extension authors must follow stricter naming conventions for all style selectors.
- **NEG-002**: Some advanced cross-surface visual patterns become intentionally unavailable.
- **NEG-003**: Guard violations can increase support traffic for first-time extension authors.

## Alternatives Considered

### Fully unrestricted extension CSS

- **ALT-001**: **Description**: Allow any selector and any shell token usage.
- **ALT-002**: **Rejection Reason**: Rejected because it allows style bleed and destabilizes shell UX contracts.

### Pure convention without runtime enforcement

- **ALT-003**: **Description**: Document prefix/scope rules but do not validate at runtime.
- **ALT-004**: **Rejection Reason**: Rejected because policy drift is inevitable without technical enforcement.

### Hard-block all extension CSS

- **ALT-005**: **Description**: Disallow extension styles entirely and use only shell defaults.
- **ALT-006**: **Rejection Reason**: Rejected because extensions still need bounded visual customization for usable domain UIs.

## Implementation Notes

- **IMP-001**: Keep style contract APIs in [sdk_runtime.py](../../src/brave_tui_sdk/sdk_runtime.py) (`style_contract`, `validate_stylesheet`).
- **IMP-002**: Preserve runtime checks and restricted token policy in [brave_tui_tui_runtime.py](../../extensions/brave_tui/src/brave_tui/tui_runtime_pkg/brave_tui_tui_runtime.py).
- **IMP-003**: Maintain warning-level log + notification behavior for rejected stylesheets.

## References

- **REF-001**: [tui-sdk-reference.md](../../docs/architecture/tui-sdk-reference.md)
- **REF-002**: [sdk_runtime.py](../../src/brave_tui_sdk/sdk_runtime.py)
- **REF-003**: [brave_tui_tui_runtime.py](../../extensions/brave_tui/src/brave_tui/tui_runtime_pkg/brave_tui_tui_runtime.py)
