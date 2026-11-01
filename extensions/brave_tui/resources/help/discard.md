# /discard

## Synopsis

`/workflow:discard <workflow-id> confirm`

Alias:
- `/discard <workflow-id> confirm`

## Description

Removes an interrupted workflow record after explicit confirmation.

## Arguments

- `workflow-id`: target resumable workflow identifier.
- `confirm`: required confirmation token.

## Example

`/workflow:discard wf-42 confirm`

## See Also

[`/workflow:resume:list`](resume-list.md)
