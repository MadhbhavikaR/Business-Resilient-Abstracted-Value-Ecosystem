# /login

## Synopsis

`/login <provider>`

## Description

Runs provider login using the auth extension service.

Provider names are taken from configured auth providers (for example `copilot`) and are matched case-insensitively. In the command center, typing `/login ` lists the configured providers.

## Arguments

- `provider`: auth provider name from `extensions.auth.providers.<name>`.

## Examples

- `/login copilot`

## See Also

[`/session:list`](session-list.md), [`/tui:status`](status.md)
