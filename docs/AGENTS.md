# DOX: docs

## Purpose
Human documentation for BRAVE. Agents edit these files only when a task changes behavior, structure, or a public name.

## Local Contracts
- Write for humans. Do not write agent rules here. Agent rules belong in `AGENTS.md`.
- Start each page with one H1 title and one line that gives its scope.
- Use the exact names from `src/`. Do not use a short or old name.
- Write each page in ASD-STE100 style. Use short sentences, active voice, one instruction per sentence, and the same term for the same concept.
- Keep `README.md` short. Put detail in `docs/`.
- Put architecture pages in `docs/architecture/`.
- Put decisions in `docs/adr/`. See [adr/AGENTS.md](./adr/AGENTS.md).
- Put execution plans in `docs/specs/`. See [specs/AGENTS.md](./specs/AGENTS.md).
- Keep `docs/sphinx/` as the Sphinx source. Do not edit `docs/sphinx/_build` by hand.
- `docs/sphinx/_build` is tracked in git. Each docs change must commit the regenerated `_build` output with the source change.
- Check links after each change.

## Child DOX Index
- [adr](./adr/AGENTS.md): decision records.
- [specs](./specs/AGENTS.md): execution specs.

## Verification
- Check each relative link in the changed page.
- Run `./bin/build.sh --target core` when you change `docs/sphinx/`, then commit the regenerated `docs/sphinx/_build` with the change.
