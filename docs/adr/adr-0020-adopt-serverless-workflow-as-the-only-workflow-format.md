---
title: "ADR-0020: Adopt Serverless Workflow as the only workflow format"
status: "Accepted"
date: "2026-11-05"
authors: "Prasad Madhbhavikar"
supersedes: "adr-0010"
tags: ["architecture", "decision", "workflow", "serverless-workflow"]
superseded_by: ""
---

# ADR-0020: Adopt Serverless Workflow as the only workflow format

## Status

**Accepted**

## Context

BRAVE previously had two workflow formats:

- A custom `steps:` / `action:` format run by `WorkflowDslEngine` in core.
- Serverless Workflow 0.8 YAML, parsed by the legacy SDK and executed by BRAVE's workflow extension.

The 0.8 SDK pinned PyYAML 6.0, conflicting with BRAVE's minimum supported PyYAML version. Its API and workflow model also limited BRAVE to the legacy `states` / `functions` representation. The maintained SDK fork publishes a v2.0.0 wheel that models Serverless Workflow Specification 1.0 as a `document` and ordered `do` task list, with PyYAML `>=6,<7`.

## Decision

- Serverless Workflow Specification 1.0 is the only workflow file format in BRAVE.
- BRAVE uses the SDK v2.0.0 wheel published by [sdk-pythonopen-workflow-specification-sdk-python](https://github.com/MadhbhavikaR/sdk-pythonopen-workflow-specification-sdk-python).
- The `brave-core-sdk` catalog validates raw workflow YAML against the normative Serverless Workflow 1.0.0 schema before constructing SDK v2 objects.
- The BRAVE runtime must implement the complete 1.0.0 task, control-flow, data-flow, error, event, and lifecycle contract. BRAVE operations are extension call targets, not a restriction on standard call types.
- The initial runner is not yet fully conformant. The migration remains in draft until the [1.0.0 conformance matrix](../architecture/serverless-workflow-1.0.0-conformance.md) and official CTK scenarios pass.
- Workflow ids come from `document.name`. BRAVE defaults and input schemas live in `document.metadata` under `brave.inputs` and `brave.inputSchema`.
- Agent-specific and BRAVE-specific step semantics use the `brave.*` metadata namespace and `brave://` call operations.
- Core owns the parsing and BRAVE contract surface. Extensions own execution.

## Consequences

### Positive

- **POS-001**: One workflow format. One authoring model.
- **POS-002**: The workflow document and task model align with Specification 1.0.
- **POS-003**: The SDK dependency no longer requires an incompatible exact PyYAML 6.0 pin.
- **POS-004**: The core SDK exposes one BRAVE catalog contract for both built-in and extension-declared workflows.

### Negative

- **NEG-001**: Existing 0.8 `id`, `states`, and `functions` documents must be migrated to the 1.0 `document` and `do` model.
- **NEG-002**: Full conformance requires a substantial task-engine redesign and complete CTK coverage; schema validation alone does not establish runtime conformance.
- **NEG-003**: The core SDK and workflow-consuming extension packages require coordinated version bumps.

## Alternatives Considered

### Keep both SDK versions

- **ALT-001**: **Description**: Keep the old 0.8 SDK and add the 1.0 SDK side by side.
- **ALT-002**: **Rejection Reason**: Rejected. It would retain the dependency conflict and force BRAVE to maintain two workflow models.

### Keep Serverless Workflow 0.8

- **ALT-003**: **Description**: Continue using the legacy 0.8 SDK with a PyYAML resolver override.
- **ALT-004**: **Rejection Reason**: Rejected. The override only masks the dependency conflict; it does not move BRAVE to the current document/task model.

### Implement a BRAVE-owned workflow format

- **ALT-005**: **Description**: Define a new BRAVE workflow schema for agent steps.
- **ALT-006**: **Rejection Reason**: Rejected. It duplicates specification work and reduces interoperability.

## Implementation Notes

- **IMP-001**: Runtime contract: [core-workflow.md](../architecture/core-workflow.md); conformance gate: [serverless-workflow-1.0.0-conformance.md](../architecture/serverless-workflow-1.0.0-conformance.md).
- **IMP-002**: Runtime code and tests: [extensions/brave-workflows](../../extensions/brave-workflows).
- **IMP-003**: SDK source and release wheel: [Serverless Workflow Python SDK v2.0.0](https://github.com/MadhbhavikaR/sdk-pythonopen-workflow-specification-sdk-python/releases/tag/v2.0.0).

## References

- **REF-001**: [core-workflow.md](../architecture/core-workflow.md)
- **REF-002**: [extensions/brave-workflows/AGENTS.md](../../extensions/brave-workflows/AGENTS.md)
- **REF-003**: [SDK v2.0.0 release](https://github.com/MadhbhavikaR/sdk-pythonopen-workflow-specification-sdk-python/releases/tag/v2.0.0)
