# DOX: docs/specs

## Purpose
Execution specs. Each spec gives an agent a plan, its constraints, and its checklist.

## Local Contracts
- Give each spec a summary first, then constraints, then execution steps.
- Set each task status to one of `planned`, `in_progress`, `done`, or `blocked`.
- Record evidence for each `done` task. Name the test command and its result.
- Mark any step that a live host did not confirm as `unverified`.
- Keep the spec consistent with the code. Update it in the same change.
- Use progressive disclosure. Link to the architecture page instead of copying it.

## Verification
- Check that each task has a status from the list above.
