# /session:list

## Synopsis

`/session:list`

Shortcut:
- `Ctrl+R`

## Description

Opens the sessions sidebar on the right side of the workspace. The sidebar stays open until you hide it. It is a permanent part of the screen. Each session is a card that shows the name, the session id, and the folder. The active session is always first. The other sessions are sorted by last modified, newest first. The active session is marked with `*`. The list reloads after any session command, such as `/session:switch`, so it always shows the current state.

- `Ctrl+R` shows or hides the sidebar.
- Type in the search box to filter by name, session id, or folder.
- `Up` and `Down` move the highlight. The highlight follows the search box.
- `Enter` saves the active session and switches to the highlighted session. Click a card to do the same.
- `F2` renames the highlighted session. `F2` works while the command input has focus too. The search box becomes a name prompt. `Enter` saves the new name. `Escape` cancels the rename.
- `Ctrl+D` deletes the highlighted session. Press `Ctrl+D` again to confirm. You can also click the `X` on a card. The active session cannot be deleted. Switch to another session first.
- `Escape` moves the focus back to the command input. The sidebar stays open.

The sidebar needs an unlocked secret store. Use `/session:current` to check the active session without opening the sidebar.

## See Also

[`/session:current`](session-current.md), [`/session:switch`](session-switch.md), [`/session:rename`](session-rename.md)
