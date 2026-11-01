# DOX: docs/specs

## Purpose
Agent-oriented execution-spec boundary for implementation plans, stabilization slices, and migration playbooks.

## Ownership
Shared with the runtime surfaces the plan touches. Any contract change in code must be reflected in the corresponding spec in the same commit.

## Local Contracts

- Specs are execution documents, not design essays.
- Every spec must follow progressive disclosure:
  1. **Quick start** (goal, status, scope, required checks)
  2. **Mandatory constraints** (must/must-not rules)
  3. **Execution detail** (tasks, risks, rollback notes, evidence)
- Each task section must carry explicit status (`planned|in_progress|done|blocked`).
- Every completed task must include verification evidence (command + outcome).
- If a spec references runtime commands, those commands must match repository scripts/contracts exactly.
- Specs must link to authoritative contracts in `docs/architecture/` and `AGENTS.md` when behavior constraints are inherited.
- Agent-runtime rule updates must include `agent-coding-execution-rules.md` updates when coding/handoff/validation policy changes.

## Work Guidance

- Keep top sections short and scannable; put deep rationale below the checklist.
- Prefer checklists and tables over long narrative for operational steps.
- Update spec filenames only when introducing a new plan; append updates inside the same file for continuity.

## Verification

- Ensure links resolve: `rg -n "docs/specs|specs/" README.md AGENTS.md docs`.
- If commands are documented or changed, run the documented command and record pass/fail in the spec.

## Child DOX Index
(none)

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
