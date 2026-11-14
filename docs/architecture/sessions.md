# Sessions

This page explains sessions. A session keeps a name, a working folder, and a payload. The payload holds the transcript and the command history.

## Summary

- A session has an id, a name, a working folder, and timestamps.
- One session is active at a time.
- The session list is plain text. The payload is encrypted in the secret store.
- Reading a payload needs the master key.

## Where the data is

| Item | Location |
| --- | --- |
| Session data folder | `<BRAVE_HOME>/sessions` |
| Session index | `<BRAVE_HOME>/sessions/sessions.db` |
| Payloads | The secret store. See [core-secrets.md](./core-secrets.md). |

## Commands

| Command | Purpose |
| --- | --- |
| `brave session list [--json]` | List all sessions. The active session has `*`. |
| `brave session new [name] [--cwd PATH]` | Create a session and make it active. |
| `brave session current [--json]` | Show the active session. |
| `brave session use <ref>` | Make a session active. |
| `brave session rename <ref> <new_name>` | Rename a session. |
| `brave session show <ref> [--payload]` | Show one session. `--payload` adds the encrypted payload and the saved state of each provider. |
| `brave session delete <ref> --yes` | Delete a session and its payload. The `--yes` option is required. |

A `<ref>` is the session id, the session name, or a unique prefix of the id.

## Example

```bash
brave session new alpha --cwd ~/project
brave session list
brave session rename alpha beta
brave session delete beta --yes
```

The commands print the result of each step. The `new` command prints the new session id and name.

## Payload access

Reading or writing a payload needs the master key. Set `BRAVE_MASTER_KEY` before you run the command. Or run the command in a terminal. The terminal asks for the key.

## Record fields

Each session record has these fields:

| Field | Meaning |
| --- | --- |
| `session_id` | The unique id. |
| `name` | The name. |
| `cwd` | The working folder. |
| `created_at` | The creation time. |
| `updated_at` | The last change time. |
| `active` | `True` for the active session. |

## Not verified on a live host

- The payload commands with the master key in a terminal. This page was not checked with a live terminal.
- The session state that the shell restores. This was read in code only.
