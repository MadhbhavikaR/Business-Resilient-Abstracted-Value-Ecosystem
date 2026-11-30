# DOX: extensions/brave_tui/src/brave_tui/tui_dashboard

## Purpose
Renders the command center. It has exactly three screen families.

## Local Contracts
- Keep exactly three families: `header/`, `footer/`, and `workspace/`. Do not add a fourth family.
- Start every file name with `brave_tui_`.
- Give each family these layers:
  - `<family>_widget.py` or `<family>_screen.py`: view.
  - `<family>_controller.py`: state flow.
  - `<family>_model.py`: typed state.
  - `<family>_*_service.py`: rules.
  - `<family>_cli.py`: headless command surface.
- Put workspace screens in `workspace/components/<screen_family>/`.
- Name every region manifest `region-manifest-<family>-<slot>`. Set `overflow=scroll_both` and `sizing=fill_slot`.
- Use these root tags only: `<header>`, `<footer>`, `<workspace>`, `<tui>`.

## Verification
- `uv run --system-certs pytest -q extensions/brave_tui/tests`
