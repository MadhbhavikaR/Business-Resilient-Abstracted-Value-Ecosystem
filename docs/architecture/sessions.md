# Sessions

Scope: the `brave session` commands, the session record, and where session data is stored.

This page explains sessions. A session has a name, a working folder, and a payload. The payload holds the saved state of the session.

## Summary

- A session has an id, a name, a working folder, and timestamps.
- One session is active at a time. `brave session new` makes the new session active.
- The session index is a SQLite file. The payload is stored in the secret store.
- `show --payload` and `delete` unlock the secret store with the master key.

## Where the data is

| Item | Location |
| --- | --- |
| Session data folder | `<BRAVE_HOME>/sessions` |
| Session index | `<BRAVE_HOME>/sessions/sessions.db` |
| Payloads | The secret store, under the key `session.<session_id>`. See [core-secrets.md](./core-secrets.md). |

## Commands

| Command | Purpose |
| --- | --- |
| `brave session list [--json]` | List all sessions. The active session has `*`. |
| `brave session new [name] [--cwd PATH]` | Create a session and make it active. |
| `brave session current [--json]` | Show the active session. |
| `brave session use <ref>` | Make a session active. |
| `brave session rename <ref> <new_name>` | Rename a session. |
| `brave session show <ref> [--payload] [--json]` | Show one session. `--payload` adds the payload. Environment values in the payload are redacted. |
| `brave session delete <ref> --yes` | Delete a session and its payload. The command fails without `--yes`. |

A `<ref>` is the session id, the session name, or a unique prefix of the id.

Every command accepts `--json`. Use it to read the output in a script.

## Example

```bash
brave session new alpha --cwd ~/project
brave session list
brave session rename alpha beta
brave session delete beta --yes
```

The commands print the result of each step.

## Payload access

`show --payload` and `delete` unlock the secret store before they run. Set `BRAVE_MASTER_KEY` and `BRAVE_MASTER_KEY_MODE=env` to run them in a script. See [core-secrets.md](./core-secrets.md) for the master key modes.

## Record fields

Each session record has these fields:

| Field | Meaning |
| --- | --- |
| `session_id` | The unique id. |
| `name` | The name. |
| `cwd` | The working folder. |
| `created_at` | The creation time. |
| `updated_at` | The last change time. |

The `list` command marks the active session with `*`.
