# workflow-dsl-demo manual

Reference docs for the `workflow-dsl-demo` composite wizard extension.

## Pages

- [Composite onboarding wizard](workflow.md)

## Quick command walkthrough

```text
/workflow-dsl-demo:start
/workflow-dsl-demo:step-next
/workflow-dsl-demo:step-next
/workflow-dsl-demo:summary
/workflow-dsl-demo:dsl sdk_onboarding developer="Your Name" track=integration
```

Screen composition:

- Summary and step page copy/templates are sourced from
  `src/workflow_screen/components/*.bsml`.
- Python code handles workflow execution, navigation wiring, and data binding.
