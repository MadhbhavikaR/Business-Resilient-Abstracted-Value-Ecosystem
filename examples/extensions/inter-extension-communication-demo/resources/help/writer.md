# inter-extension-communication-demo

This extension demonstrates direct extension-to-extension communication by
publishing shared-file capabilities and read/write commands.

Commands:

- `/inter-extension-demo:write` — regenerate the shared file
- `/inter-extension-demo:path` — display path and metadata in the workspace
- `/inter-extension-demo:read` — read and preview the shared file content
- `/inter-extension-demo:screen` — render the workspace screen from per-component BSML files

Capabilities:

- `inter.demo.path` — returns structured metadata (`path`, `bytes`, `sha256`, `message`, `generated_at`)
- `inter.demo.read` — returns structured metadata + preview text for consumers

Service:

- `inter.demo.share` — internal service object used by peer extensions.

Screen composition:

- Workspace page labels and markdown templates are sourced from
  `src/inter_extension_communication_demo/inter_demo_screen/components/*.bsml`.
- Python code is responsible for wiring commands, loading runtime values, and
  binding those values into BSML templates.
