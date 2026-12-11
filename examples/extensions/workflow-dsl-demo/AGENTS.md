# DOX: examples/extensions/workflow-dsl-demo

## Purpose
Shows Serverless Workflow 1.0 task definitions that call peer capabilities.

## Local Contracts
- Keep the screen in `src/workflow_dsl_demo/workflow_screen/`: `workflow.bsml`, `workflow.tcss`, and the controller, model, and CLI modules.
- Keep the DSL runtime in flat `src/workflow_dsl_demo_*.py` modules. Use one class per file.
- Keep workflow definitions under `workflows/`. Keep `lcap_pipeline_reference.yaml` and `sdk-onboarding.yaml` in step with the command behavior.
- Use a `document` with `dsl: "1.0.0"` and a sequential `do` list. Each BRAVE task calls its `brave://` operation directly and passes data in `with`.
- Put BRAVE input defaults and input schema in `document.metadata`.

## Verification
- `uv run --system-certs pytest -q examples/extensions/component-playground/tests/test_hello_world_example.py -k workflow_dsl`
