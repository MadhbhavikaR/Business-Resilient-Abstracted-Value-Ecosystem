# canvas:validate

## Synopsis

`brave exec --extension extensions/brave_tui canvas:validate --file <path> [--encoding <codec>] [--json]`

## Description

Check a supported Mermaid diagram without rendering it. The command prints the node, edge, and subgraph counts. It prints a `warning:` line for each non-fatal notice.

Pass `--file <path>`. The command reads only from this file. The flag is required.

## Inputs

| Flag | Type | Default | Choices | Required |
|---|---|---|---|---|
| `--file` | text | none | file path | yes |
| `--encoding` | text | `utf-8` | any Python codec name | no |
| `--json` | flag | off | none | no |

## Valid Combinations

| Source | Result | Exit code |
|---|---|---|
| Valid graph-style diagram (`flowchart`, `graph`, `stateDiagram-v2`, `erDiagram`, `classDiagram`, `mindmap`, `architecture-beta`, or `block-beta`) | `Valid flowchart: N nodes, M edges, K subgraphs.` | 0 |
| Valid render-only `timeline`, `gantt`, or `kanban` | `Valid <type> diagram: N items.` | 0 |
| Valid `sequenceDiagram` | `Valid sequence diagram: P participants, M messages.` | 0 |
| Valid source with a notice | The same line, plus a `warning:` line | 0 |
| Syntax error | Error text with line and column | 2 |
| Unsupported statement or diagram type | Error text with the cause | 3 |
| File is missing or unreadable | Error text with the path | 5 |
| File is not valid for `--encoding` | Error text with the encoding | 5 |

## Examples

1. Validate a file.
   `brave exec --extension extensions/brave_tui canvas:validate --file architecture.mmd`
   Result: `Valid flowchart: 3 nodes, 2 edges, 0 subgraphs.`

2. Validate a file with a non-UTF-8 encoding.
   `brave exec --extension extensions/brave_tui canvas:validate --file legacy.mmd --encoding cp1252`
   Result: the same summary line.

## Errors

| Cause | Error text | Fix | Exit code |
|---|---|---|---|
| `--file` is not set | `error: missing required input(s) for canvas:validate: file. fix: brave exec canvas:validate --file <value>` | Pass `--file <path>`. | 2 |
| Mermaid syntax error | `MermaidParseError: ... line N, column M` | Fix the line shown. | 2 |
| Unsupported diagram type | `UnsupportedSyntaxError: diagram type 'x' is not supported` | Use a supported declaration: `flowchart`, `graph`, `stateDiagram-v2`, `erDiagram`, `classDiagram`, `sequenceDiagram`, `mindmap`, `architecture-beta`, `block-beta`, `timeline`, `gantt`, or `kanban`. | 3 |
| File is missing or unreadable | `InputError: Cannot read <path>: ...` `fix: Pass the path of an existing, readable Mermaid file.` | Pass the path of an existing, readable file. | 5 |

## See Also

[canvas:render](canvas-render.md)
