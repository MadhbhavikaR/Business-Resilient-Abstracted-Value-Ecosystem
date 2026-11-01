# Core Workflow

Framework-level workflow DSL execution engine used by extensions to run ordered declarative steps.

| Module | Class / function | Responsibility |
| --- | --- | --- |
| `brave.core.workflow.workflow_dsl_engine` | `WorkflowDslEngine` | Validates workflow shape, executes ordered steps, dispatches action handlers. |

## Behavior

- Workflows are mappings with non-empty `steps`.
- Each step may declare `action`; blank actions are ignored.
- The engine delegates each action to a caller-provided handler map.
- Unknown actions fail fast with `ValueError`.
- The runner is synchronous and mutates a shared context dictionary returned to the caller.

## Extension Model

- Core owns orchestration semantics only.
- Each extension owns its own action handlers and domain logic.
- This keeps extensions self-contained while sharing one framework DSL executor.
