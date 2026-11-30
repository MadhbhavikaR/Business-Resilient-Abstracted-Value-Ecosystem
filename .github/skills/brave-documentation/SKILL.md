---
name: brave-documentation
description: "Create, review, and maintain BRAVE documentation and help manuals in one workflow. This skill merges local documentation rules from dox, brave-extension-build, brave-extension-review, and learnings-spec."
metadata:
  intents: "[\"documentation update\", \"docs cleanup\", \"help manual update\", \"asd ste100 docs\", \"documentation governance\", \"extension docs review\", \"documentation style\", \"docs and help sync\"]"
---

# BRAVE Documentation

Use this skill for documentation work in this repository.
Use this skill for extension docs and help manuals.
Use this skill for architecture docs that extension authors read.

This skill merges documentation process rules from:

- [dox](../dox/SKILL.md)
- [brave-extension-build](../brave-extension-build/SKILL.md)
- [brave-extension-review](../brave-extension-review/SKILL.md)
- [learnings-spec](../learnings-spec/SKILL.md)

## Scope

Apply this skill to:

- `docs/`
- `extensions/**/docs/`
- `extensions/**/resources/help/`
- `.github/skills/` when documentation rules change

Apply root and nearest `AGENTS.md` rules first.
Keep this skill aligned with those rules.

## Mandatory writing standard

Use ASD-STE100 style.

1. Use short sentences.
2. Use one instruction per sentence.
3. Use active voice.
4. Use one term for one concept.
5. Use command form for required actions.
6. Do not use these words: `may`, `might`, `various`, `appropriate`, `properly`, `easily`, `simply`, `etc.`

## Mandatory documentation rules

1. Write for humans first.
2. Keep a professional technical tone.
3. Remove jargon and robotic wording.
4. Merge content into existing docs when possible.
5. Do not split docs without a clear need.
6. Keep extension docs focused on supported behavior.
7. Do not keep gap notes in extension-facing docs.
8. Keep workflow DSL guidance with real examples.
9. Keep docs in sync with scaffold and SDK behavior.
10. State the TUI and CLI rule clearly:
    - TUI extension must support CLI.
    - CLI-only extension can omit TUI.
11. Use relative paths only in docs, links, and examples.
    - Link to other files with a path relative to the doc file, such as `[README](./README.md)`.
    - Do not write absolute paths, such as `/Users/...`, `C:/...`, or `file://` URIs.
    - Use a placeholder such as `<project-dir>` when a user-specific path is needed.

## Forbidden wording in extension-facing docs

Do not keep these in extension-facing docs or help manuals:

- `known gaps`
- `unverified`
- `not tested`
- `not verified`
- `not working`
- TODO narratives about missing behavior

Track open gaps in `specs/` through the learnings workflow.
Do not track open gaps in `docs/` or `resources/help/`.

## Process

1. Run the router through `vikram-skill`.
2. Read the root `AGENTS.md`.
3. Read the nearest child `AGENTS.md` for each target path.
4. Identify ownership for each finding:
   - framework or SDK
   - extensions repo
5. Read extension source before writing behavior claims.
6. Read the DataForge source when DataForge docs are in scope: `extensions/dataforge/src/`.
7. Edit docs and help manuals.
8. Enforce ASD-STE100 style.
9. Remove forbidden wording from extension-facing docs and help pages.
10. Add or update workflow DSL examples when missing.
11. Keep command docs aligned with code behavior.
12. Move open gaps and opportunities to learnings spec files.
13. Re-scan and validate before handoff.

## Validation commands

Run targeted scans for changed paths.

```bash
rg -n -i "known gaps|unverified|not tested|not verified|not working" docs extensions examples --glob "*.md"
```

```bash
rg -n -i "TODO|FIXME" docs extensions examples --glob "*.md"
```

Run the smallest repo gate that covers the change.

## Output contract

Report:

1. Files changed.
2. Rules enforced.
3. Validation commands run.
4. Remaining open findings in learnings specs.
5. Owner for each open finding.
