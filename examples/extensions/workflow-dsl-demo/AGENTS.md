# DOX: examples/extensions/workflow-dsl-demo

## Purpose
Shows a Serverless Workflow 0.8 definition that calls peer capabilities.

## Local Contracts
- Keep the screen in `src/workflow_dsl_demo/workflow_screen/`: `workflow.bsml`, `workflow.tcss`, and the controller, model, and CLI modules.
- Keep the DSL runtime in flat `src/workflow_dsl_demo_*.py` modules. Use one class per file.
- Keep workflow definitions under `workflows/`. Keep `lcap_pipeline_reference.yaml` and `sdk_onboarding.yaml` in step with the command behavior.
- Call peer capabilities through `refName` in `functionRef`. Do not add `capability` or `payload` keys under an action. The loader rejects them.

## Verification
- `uv run --system-certs pytest -q examples/extensions/component-playground/tests/test_hello_world_example.py -k workflow_dsl`
