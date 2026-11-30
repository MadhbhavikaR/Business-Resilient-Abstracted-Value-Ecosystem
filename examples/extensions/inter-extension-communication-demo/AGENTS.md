# DOX: examples/extensions/inter-extension-communication-demo

## Purpose
Shows one extension that calls another extension through a capability.

## Local Contracts
- Keep the Python code in one package: `src/inter_extension_communication_demo/`.
- Keep the screen in `src/inter_extension_communication_demo/inter_demo_screen/`: `inter_demo.bsml`, `inter_demo.tcss`, and the controller, model, and CLI modules.
- Keep the shared service code in `src/inter_extension_communication_demo/services/`.
- Keep the demo modules flat in `src/inter_extension_communication_demo/inter_extension_communication_demo_*.py`. Use one class per file.
- Call the other extension only through a declared capability. Do not import its code.
- Keep command handlers typed and deterministic.

## Verification
- `uv run --system-certs pytest -q examples/extensions/component-playground/tests/test_hello_world_example.py -k inter_extension`
