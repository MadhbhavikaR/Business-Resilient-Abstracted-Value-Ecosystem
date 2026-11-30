# Workflow DSL Demo Docs

This example is a composite onboarding wizard. It runs as a step-by-step workflow over peer extension capabilities, using the workflow DSL.

- Help manual: [resources/help/README.md](../resources/help/README.md)
- Page: [composite onboarding wizard](../resources/help/workflow.md)

## Walkthrough

```text
/workflow-dsl-demo:start
/workflow-dsl-demo:step-next
/workflow-dsl-demo:step-next
/workflow-dsl-demo:summary
```

## Settings (`extensions.workflow-dsl-demo.*`)

- `default_track`: onboarding track shown first (`full`, `ui`, or `integration`; default: `full`).

## Dependencies

- `component-playground==3.1.0`
- `inter-extension-communication-demo==1.0.0`

## Capabilities

- Provides: `workflow.dsl.onboarding`.
- Publishes output type: `workflow.dsl.summary`.

The workflow definitions live in `workflows/`. The DSL runtime lives in modules `src/workflow_dsl_demo/workflow_dsl_demo_*.py`: settings, request, execution, context, JSON interpolation, function dispatch, and the Serverless runner. The entry point is `src/workflow_dsl_demo/workflow_dsl_demo_ext.py`. Tests for the DSL steps are in `examples/extensions/workflow-dsl-demo/tests/test_workflow_demo_usecases.py`.
