---
name: tui-screenshot
description: "Capture real screenshots of the BRAVE Textual TUI (workspace, component playground, command center) headlessly, as SVG and PNG. Use when a task needs to see or verify how the terminal UI renders, such as layout, scrollbar, or width checks."
---

# TUI Screenshot

Use this skill to render the BRAVE TUI without a real terminal and save a PNG.

## When To Use

- A layout, scrollbar, or width fix needs visual proof.
- The user asks for a screenshot of a TUI page.
- A numeric check is not enough and the rendered output must be seen.

Do not use this skill for web pages. Use a browser tool for those.

## Prerequisites

- `uv` with `--system-certs`.
- `rsvg-convert` for SVG to PNG. On macOS: `/opt/homebrew/bin/rsvg-convert`.

## Procedure

1. Write a probe script in a temporary directory outside the repo, for example `/tmp/tui-shot/shot.py`.
2. Build the app the same way the live runtime does:
   - `TuiApp(CommandRegistry(), EventBus())` from `tui_dashboard.workspace.workspace_app`.
   - Load extension stylesheets with `scope="WorkspaceWidget"`, as `TuiRuntime._apply_extension_styles` does.
3. Open the page under test, for example `WorkspaceWidget.show_layout_page(...)` or the playground page.
4. Run inside `app.run_test(size=(205, 70))`.
5. Call `await pilot.pause()` after each navigation. Textual needs a settled frame. Otherwise the capture shows the previous page.
6. Call `app.save_screenshot(filename="shot.svg", path="/tmp/tui-shot")`.
7. Convert: `/opt/homebrew/bin/rsvg-convert shot.svg -o shot.png`.
8. Read the PNG with the `view` tool.

Run with the source roots on `PYTHONPATH`:

```
PYTHONPATH=extensions/brave_tui/src:src:examples/shared/src:examples/extensions/inter-extension-communication-demo/src:examples/extensions/component-playground/src \
  uv run --system-certs python /tmp/tui-shot/shot.py
```

## Verification

- Check numbers next to the image. Read `scrollable_content_region`, `max_scroll_y`, and `show_vertical_scrollbar` from the widgets. A picture alone can mislead.
- Compare the screenshot against the expected layout before you report it.

## Cleanup

- Delete the temporary directory when finished, for example `rm -rf /tmp/tui-shot`.
- Do not commit screenshots or probe scripts unless the user asks.
