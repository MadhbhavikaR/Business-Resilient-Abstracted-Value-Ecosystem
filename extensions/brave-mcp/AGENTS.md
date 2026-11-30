# DOX: brave-mcp

## Purpose
Expose the headless commands of the started extensions as MCP tools over stdio. Read the command list from the `cli.catalog` service only.

## Ownership
- `src/brave_mcp/`: all extension code. One class per module. Prefix every module with `brave_mcp_`.
- `extension.yaml`: manifest. Requires the `cli.catalog` capability.
- `config.yaml`: defaults. It holds no settings today.
- `resources/help/`: user help. Keep it in step with the CLI and the MCP client setup.
- `docs/README.md`: developer and operator notes.

## Local Contracts
- Do not import `brave` internals. Use `brave_core_sdk` only.
- Write only protocol messages to stdout in `mcp:serve`. Send logs and banners to stderr.
- Return an MCP error result for a bad tool call. Do not stop the server.
- Map `:` to `-` in tool names. Fail with `ValueError` when two commands map to one name.
- Keep the MCP server version equal to the manifest version.

## Work Guidance
- Run `brave-core-sdk extension validate extensions/brave-mcp` after a manifest change.
- Update `resources/help/` and `README.md` after a change to the client setup or tool rules.

## Verification
- `uv run --system-certs --with-editable extensions/brave-mcp pytest -q extensions/brave-mcp/tests`
- `uv run --system-certs ruff check extensions/brave-mcp`

## Child DOX Index
- None.
