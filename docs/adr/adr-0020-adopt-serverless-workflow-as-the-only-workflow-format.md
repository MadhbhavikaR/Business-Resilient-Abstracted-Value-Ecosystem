---
title: "ADR-0020: Adopt Serverless Workflow 0.8 as the only workflow format"
status: "Accepted"
date: "2026-11-05"
authors: "Prasad Madhbhavikar"
tags: ["architecture", "decision", "workflow", "serverless-workflow"]
supersedes: "ADR-0010"
superseded_by: ""
---

# ADR-0020: Adopt Serverless Workflow 0.8 as the only workflow format

## Status

Proposed | **Accepted** | Rejected | Superseded | Deprecated

## Context

BRAVE has two workflow formats:

- A custom `steps:` / `action:` format run by `WorkflowDslEngine` in core (ADR-0010, now deleted). It is synchronous and has no branching, retries, or typed outputs. No code outside its own test imported it.
- Serverless Workflow 0.8 YAML, validated by `ServerlessWorkflowCatalog` in core. Its only executor is the demo runner in `examples/extensions/workflow-dsl-demo/`. That runner supports `transition`, `end`, and a 100-transition safety cap.

Two formats create drift. The planned agentic workflow runtime needs control flow, so it needs the richer format.

## Decision

- Serverless Workflow 0.8 is the only workflow file format in BRAVE.
- Remove `WorkflowDslEngine` and its export and test.
- Agent-specific and BRAVE-specific step semantics use a `brave.*` metadata namespace. Standard fields keep their 0.8 meaning.
- Core owns the format contract and validation only. Extensions own execution.

## Consequences

### Positive

- **POS-001**: One workflow format. One validator. Authors learn one syntax.
- **POS-002**: Control flow (`transition`, `end`) exists before the agentic runtime is built.
- **POS-003**: The format is an open standard. Other tools can read the same files.

### Negative

- **NEG-001**: Existing custom `steps:` workflows, if any exist outside this repo, stop working. This repo has no such workflows.
- **NEG-002**: Serverless Workflow 0.8 cannot express every agent concept. Each gap needs a `brave.*` extension, which adds a maintenance cost.
- **NEG-003**: The current runner has known gaps (no retries, no checkpoints, a `pipe` value that is echoed but not forwarded). These gaps must be fixed in the runtime work before agent steps are added.

## Alternatives Considered

### Keep both formats

- **ALT-001**: **Description**: Keep `WorkflowDslEngine` next to Serverless Workflow.
- **ALT-002**: **Rejection Reason**: Rejected. Two executors and two formats drift. Authors must choose a format with no clear rule.

### BRAVE-owned workflow format

- **ALT-003**: **Description**: Define a new BRAVE workflow schema for agent steps.
- **ALT-004**: **Rejection Reason**: Rejected for now. It duplicates spec work and removes interop. Revisit only if the `brave.*` namespace cannot express required agent steps.

### Move the state-machine runner into core now

- **ALT-005**: **Description**: Move `ServerlessWorkflowRunner` into `brave.core.workflow` in this change.
- **ALT-006**: **Rejection Reason**: Deferred. The runner needs the kernel and run-state work in phase 1 of the spec first. Moving it now would copy gaps into core.

## Implementation Notes

- **IMP-001**: Contract: [core-workflow.md](../architecture/core-workflow.md).
- **IMP-002**: Runtime code and tests: [extensions/workflows](../../extensions/workflows). The phased plan that used to live in `docs/specs/` is no longer in the repo.
- **IMP-003**: Removed files: `src/brave/core/workflow/workflow_dsl_engine.py` and `tests/core/workflow/test_workflow_dsl_engine.py`.

## References

- **REF-001**: ADR-0010, "Use fail-fast declarative workflow dispatch with shared context". Deleted. Superseded by this ADR.
- **REF-002**: [core-workflow.md](../architecture/core-workflow.md)
- **REF-003**: [extensions/workflows/AGENTS.md](../../extensions/workflows/AGENTS.md)
