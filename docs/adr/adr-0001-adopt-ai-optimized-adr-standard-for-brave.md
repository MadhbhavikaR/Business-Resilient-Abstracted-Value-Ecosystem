---
title: "ADR-0001: Adopt AI-optimized ADR standard for BRAVE"
status: "Accepted"
date: "2026-10-27"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "documentation", "adr"]
supersedes: ""
superseded_by: ""
---

# ADR-0001: Adopt AI-optimized ADR standard for BRAVE

## Status

**Accepted**
## Context

Before this decision, BRAVE kept much of its architecture rationale in component documentation and project discussions. A dedicated ADR registry makes each decision easier to find, review, and link to from code and guides. The registry uses structured metadata and consistent sections so maintainers and tools can read the records.

- decision rationale can be hard to trace over time when architecture evolves,
- automated tooling and AI assistants cannot reliably discover decision lineage from free-form documents alone,
- onboarding and change reviews require manual reconstruction of why specific patterns were chosen.

The project already enforces DOX governance through AGENTS.md contracts, so introducing ADRs should align with the existing documentation hierarchy and naming standards.

## Decision

Adopt a standardized ADR practice for BRAVE under `docs/adr` using:

- sequential filenames `adr-NNNN-[title-slug].md`,
- required YAML front matter for machine parsing and indexing,
- explicit sections for context, decision, consequences, alternatives, implementation notes, and references,
- coded bullets in multi-item sections to support deterministic parsing and review automation.

This decision establishes a durable decision history. Keep each record focused on one decision and update its status and supersession fields when the decision changes.

## Consequences

### Positive

- **POS-001**: Architectural decisions become discoverable in a single ordered registry, reducing ambiguity during reviews and incident retrospectives.
- **POS-002**: Structured metadata (status/date/authors/tags/supersession) enables automation for indexing, traceability checks, and governance workflows.
- **POS-003**: Explicit alternatives and trade-offs improve decision quality and reduce repeated debates on previously evaluated options.

### Negative

- **NEG-001**: Maintainers incur additional documentation overhead for each cross-cutting technical decision.
- **NEG-002**: ADR quality can drift without regular enforcement, causing inconsistent rationale depth across records.
- **NEG-003**: Early ADRs can require periodic refactoring to maintain supersession integrity as the architecture matures.

## Alternatives Considered

### Keep architecture decisions embedded only in component docs

- **ALT-001**: **Description**: Continue documenting decisions ad hoc inside `docs/architecture` pages without a dedicated ADR registry.
- **ALT-002**: **Rejection Reason**: Rejected because decisions remain fragmented and difficult to query or audit chronologically.

### Store decisions only in issue/PR discussions

- **ALT-003**: **Description**: Use pull requests and issue threads as the sole system of record for architectural decisions.
- **ALT-004**: **Rejection Reason**: Rejected because conversational threads are noisy, mutable, and not optimized for stable long-term decision retrieval.

### Adopt an external ADR tool/repository

- **ALT-005**: **Description**: Maintain ADRs outside the BRAVE repository in a separate tooling platform.
- **ALT-006**: **Rejection Reason**: Rejected because it weakens locality, increases context-switch cost, and complicates DOX-chain consistency.

## Implementation Notes

- **IMP-001**: Add `docs/adr/AGENTS.md` to define ADR lifecycle and formatting contracts.
- **IMP-002**: Link `docs/adr/AGENTS.md` in root and docs-level DOX indexes to make ADR governance discoverable from entry points.
- **IMP-003**: For each new architectural decision, assign the next sequential ADR number and update supersession metadata when applicable.

## References

- **REF-001**: [AGENTS.md](../../AGENTS.md)
- **REF-002**: [docs/AGENTS.md](../../docs/AGENTS.md)
- **REF-003**: [tui-sdk-reference.md](../../docs/architecture/tui-sdk-reference.md)
