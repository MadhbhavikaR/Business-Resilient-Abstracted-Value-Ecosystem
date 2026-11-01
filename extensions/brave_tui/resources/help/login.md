# /login

## Synopsis

`/login <provider>`

## Description

Runs provider login using the auth extension service.

Provider names are taken from configured auth providers (for example `copilot`) and are matched case-insensitively.

## Arguments

- `provider`: auth provider name from `extensions.auth.providers.<name>`.

## Examples

- `/login copilot`

## See Also

[`/workflow:resume:list`](resume-list.md), [`/tui:status`](status.md)
