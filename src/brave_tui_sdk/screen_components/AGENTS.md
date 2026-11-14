# DOX: src/brave_tui_sdk/screen_components

## Purpose
Reusable BSML component folders. Each folder is one component that any extension can mount.

## Local Contracts
- Give each component a folder named after it, for example `table/`, `form_field/`, `dialog/`.
- Put these files in every component folder, each prefixed with the component name:
  - `<component>.bsml`: widget structure.
  - `<component>.tcss`: styles.
  - `<component>_screen.py`: view.
  - `<component>_controller.py`: state flow.
  - `<component>_model.py`: typed state.
  - `<component>_cli.py`: headless command surface.
  - Service modules for rules, for example `<component>_service.py`.
- Use semantic BSML tags such as `table`, `progress`, `accordion`, and `form_field`. Do not use `screen`, `section`, or `text` as the root tag.
- Set the default sizing to `fill_slot` and the default overflow to `scroll_both`.
- Keep component-specific rules in that component. Do not add rules to `component_validation_catalog.py` for one component.

## Work Guidance
- Read [tui-component-catalog.md](../../../docs/architecture/tui-component-catalog.md) before you write BSML. Use only the attributes it lists.
- Check the result with the `tui-screenshot` skill when layout matters.

## Verification
- `uv run --system-certs pytest -q tests/brave_tui_sdk`
