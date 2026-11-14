# DOX: docs/adr

## Purpose
Architecture Decision Records. Each record captures one decision.

## Local Contracts
- Name each file `adr-NNNN-<slug>.md`. Use four digits and a lowercase slug.
- Use the next free number. Do not reuse a number. `0010` is unused. Do not create it.
- Start each record with front matter: `title`, `status`, `date`, `authors`, `tags`, `supersedes`, `superseded_by`.
- Use these sections in order: Context, Decision, Consequences, Alternatives, Implementation Notes, References.
- In Consequences, label each item `POS-` or `NEG-`. In Alternatives, label each item `ALT-`.
- To change a decision, write a new record. Set the old record to `superseded` and set its `superseded_by` field.
- Keep each record consistent with the code it describes. Update the record in the same change.

## Verification
- Check each `superseded_by` and `supersedes` number exists.
