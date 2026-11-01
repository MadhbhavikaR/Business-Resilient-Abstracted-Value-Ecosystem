# DOX: docs/adr

## Purpose
Own architectural decision records (ADRs) for BRAVE in a durable, auditable sequence.

## Ownership
Shared by maintainers making architectural or cross-cutting technical decisions.

## Local Contracts
- ADR files must use `adr-NNNN-[title-slug].md` with the next available 4-digit sequence.
- ADR front matter is required and must include title, status, date, authors, tags, supersedes, and superseded_by.
- ADR sections must include Context, Decision, Consequences (positive and negative), Alternatives Considered, Implementation Notes, and References.
- Multi-item ADR sections must use coded bullets with 3-4 letter prefixes and 3-digit numbers (for example `POS-001`, `NEG-001`, `ALT-001`).

## Work Guidance
- Keep rationale explicit and testable where possible.
- Document both adoption benefits and operational costs.
- If a decision changes prior ADRs, update supersedes/superseded_by fields in both directions.

## Verification
- Ensure ADR numbering has no duplicates.
- Ensure links referenced from AGENTS and documentation resolve.

## Child DOX Index
(none)

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
